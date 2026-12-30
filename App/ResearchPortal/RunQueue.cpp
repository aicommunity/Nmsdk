#include "RunQueue.h"
#include "PortalBridge.h"
#include "DesignerSource.h"

#include <QDateTime>
#include <QDir>
#include <QRandomGenerator>
#include <QSet>
#include <QUuid>
#include <utility>

namespace NMSDK::portal {
namespace {
constexpr int maxQueueBytes = 16 * 1024 * 1024;
constexpr int maxRuns = 2000; // Bound the list to a single local IPC response.
constexpr int startTimeout = 30000;
constexpr int heartbeatTimeout = 15000;

QString newId()
{
    auto id = QRandomGenerator::system()->generate64();
    while (!id) id = QRandomGenerator::system()->generate64();
    return QString::number(id);
}

QString now()
{
    return QDateTime::currentDateTimeUtc().toString(Qt::ISODateWithMs);
}

bool validId(const QString& id)
{
    return id.toULongLong() && id == QString::number(id.toULongLong());
}

// Version 1 queues predate the window client. An absent marker denotes a
// browser command. The marker is part of the journal, never a request field.
Interface originOf(const QJsonObject& entry)
{
    return entry.value("initiatedBy") == "window" ? Interface::Window : Interface::Browser;
}

bool validRequest(const QJsonObject& request, Interface origin)
{
    // Both clients use the same flat schema. Only the browser can request
    // the publication directly, without capturing a Designer revision.
    if (origin == Interface::Window && request.value("action") == "submit")
        return designer::validSubmission(request);
    return !runCommand(true,"/api/runs",compact(request)).isEmpty();
}

QJsonObject reject(const QString& reason)
{
    return {{"ok", false}, {"error", reason.left(300)}};
}

QJsonObject acknowledged(const QString& id)
{
    return {{"ok", true}, {"id", id}};
}

bool fail(QString& error, const QString& reason)
{
    error = reason;
    return false;
}

void failed(QJsonObject& row, const QString& reason)
{
    row.insert("state", "failed");
    row.insert("diagnostic", reason.left(250));
}

bool finalState(const QString& state)
{
    return state == "completed" || state == "cancelled" || state == "failed";
}

bool activeState(const QString& state)
{
    static const QSet<QString> active = {"checking","starting","running","paused","pausing",
                                         "resuming","cancelling","disconnected"};
    return active.contains(state);
}

bool ended(QJsonObject& row, const RunResult& result, QString& error)
{
    const int ticks = int(result.channels.at(0).completedTicks);
    if (ticks < row.value("ticks").toInt()) return fail(error, "Final counter regressed");
    const auto state = result.outcome == Outcome::Completed ? "completed" :
                       result.outcome == Outcome::Cancelled ? "cancelled" : "failed";
    row.insert("state", state);
    row.insert("ticks", ticks);
    row.insert("diagnostic", result.diagnostic.left(250));
    return true;
}
} // namespace

RunQueue::RunQueue(QString workspace, QString executable, QString fig5, QJsonArray reference)
    : workspace_(std::move(workspace)), executable_(std::move(executable)), fig5_(std::move(fig5)),
      reference_(std::move(reference)), lock_(workspace_ + "/dispatcher.lock")
{
    lock_.setStaleLockTime(0);
    connect(&timer_, &QTimer::timeout, this, &RunQueue::tick);
}

QString RunQueue::folder(const QJsonObject& row) const
{
    return workspace_ + "/runs/" + row.value("id").toString();
}

bool RunQueue::open(QString& error)
{
    if (!lock_.tryLock(0)) return fail(error, "Workspace already in use or not writable");
    const QString runs = workspace_ + "/runs";
    if (!QDir().mkpath(runs) || QFileInfo(runs).isSymLink() || QFileInfo(runs).isJunction())
        return fail(error, "Invalid run root");
    const QString path = workspace_ + "/queue.json";
    if (!QFileInfo::exists(path)) {
        if (!QDir(runs).isEmpty()) return fail(error, "Missing queue index, retained run folders");
        owner_ = newId();
        machine_ = newId();
        if (!persist({}, {}, error)) return false;
    } else {
        const auto queue = readObject(path, maxQueueBytes);
        rows_ = queue.value("runs").toArray();
        commands_ = queue.value("commands").toObject();
        owner_ = queue.value("owner").toString();
        machine_ = queue.value("machine").toString();
        if (queue.value("version") != 1 || !queue.value("runs").isArray() ||
            !queue.value("commands").isObject() || !validId(owner_) || !validId(machine_) ||
            rows_.size() > maxRuns)
            return fail(error, "Cannot read queue index");
        QSet<QString> ids;
        QSet<QString> submissions;
        int active = 0;
        for (const auto& value : std::as_const(rows_)) {
            const auto row = value.toObject();
            const auto id = row.value("id").toString();
            const auto state = row.value("state").toString();
            const auto desired = row.value("desired").toString();
            const int ticks = row.value("ticks").toInt(-1);
            if (!validId(id) || ids.contains(id) || ticks < 0 || ticks > 3200 ||
                (desired != "pause" && desired != "run" && desired != "cancel") ||
                (!finalState(state) && state != "queued" && !activeState(state)) ||
                commands_.value(row.value("command").toString()).toObject().value("id") != id ||
                commands_.value(row.value("submission").toString()).toObject().value("id") != id)
                return fail(error, "Inconsistent run index");
            const auto submission = commands_.value(row.value("submission").toString()).toObject();
            const auto submitted = submission.value("request").toObject();
            const auto current = commands_.value(row.value("command").toString())
                                     .toObject().value("request").toObject();
            const auto action = current.value("action").toString();
            const auto expected = action == "submit" ? (current.value("paused").toBool() ? "pause" : "run") :
                                  (action == "resume" ? QStringLiteral("run") : action);
            if (submitted.value("action") != "submit" || submitted.value("experiment") != row.value("experiment") ||
                desired != expected || row.value("targetTicks") != 3200 ||
                (state == "completed" && ticks != 3200) ||
                (state == "cancelled" && desired != "cancel") ||
                (activeState(state) && state != "checking" && !row.contains("issued")))
                return fail(error, "Command does not match run");
            if (designer::validSubmission(submitted)
                    ? !designer::matchesSource(submitted,row.value("source").toObject())
                    : row.contains("source"))
                return fail(error,"Inconsistent Designer source");
            if (row.value("initiatedBy") != submission.value("initiatedBy"))
                return fail(error,"Inconsistent submission origin");
            if (row.contains("source")) {
                // Failed and waiting runs may be skipped by tick(). Check the
                // origin of their frozen request too. A missing file still
                // follows the usual per-run recovery path for an active worker.
                const auto frozen = readObject(folder(row) + "/request.json");
                const auto expectedOrigin = originOf(row) == Interface::Window ? "window" : "browser";
                if (!frozen.isEmpty() && frozen.value("run").toObject().value("initiatedBy") != expectedOrigin)
                    return fail(error,"Request origin changed");
            }
            submissions.insert(row.value("submission").toString());
            ids.insert(id);
            if (activeState(state)) ++active;
        }
        if (active > 1) return fail(error, "More than one active worker in a single-slot queue");
        for (auto it = commands_.constBegin(); it != commands_.constEnd(); ++it) {
            const auto event = it.value().toObject();
            const auto request = event.value("request").toObject();
            const auto id = event.value("id").toString();
            if (!ids.contains(id) || request.value("command") != it.key() ||
                (request.value("action") == "submit" ? !submissions.contains(it.key()) : request.value("id") != id) ||
                (event.contains("initiatedBy") && event.value("initiatedBy") != "window") ||
                !validRequest(request,originOf(event)))
                return fail(error, "Invalid command history");
        }
    }
    tick();
    timer_.start(75);
    return true;
}

bool RunQueue::persist(const QJsonArray& rows, const QJsonObject& commands, QString& error)
{
    const auto bytes = compact({{"version",1}, {"runs",rows}, {"commands",commands},
                                {"owner",owner_}, {"machine",machine_}});
    if (bytes.size() > maxQueueBytes) return fail(error, "Queue index size limit");
    if (!atomicWrite(workspace_ + "/queue.json", bytes, error)) return false;
    rows_ = rows;
    commands_ = commands;
    return true;
}

bool RunQueue::replace(int index, const QJsonObject& row, QString& error)
{
    if (rows_.at(index) == row) return true;
    auto next = rows_;
    next.replace(index, row);
    return persist(next, commands_, error);
}

bool RunQueue::readRequest(const QJsonObject& row, ExperimentRecord& job, QString& error) const
{
    const auto dir = folder(row);
    if (!loadJob(dir, job, error)) return false;
    if (row.value("requestSha256").toString() != fileDigest(dir + "/request.json") ||
        QString::number(job.run.runId) != row.value("id").toString() || job.initial.experiment != row.value("experiment").toString() ||
        job.run.initiatedBy != originOf(row) ||
        !designer::sameSource(job.initial.source,row.value("source").toObject()) ||
        job.run.ownerId != owner_.toULongLong() || job.run.instance.machineId != machine_.toULongLong())
        return fail(error, "Request identity changed");
    return true;
}

QJsonObject RunQueue::list() const
{
    QJsonArray runs;
    for (const auto& value : rows_) {
        const auto row = value.toObject();
        QJsonObject item;
        for (const auto* key : {"id","experiment","state","created","ticks","targetTicks","diagnostic","initiatedBy"})
            item.insert(key, row.value(key));
        if (row.contains("source"))
            item.insert("source",designer::publicSource(row.value("source").toObject()));
        runs.append(item);
    }
    return {{"ok",true},{"runs",runs}};
}

void RunQueue::handle(DesktopDirectory& desktops, const QJsonObject& command, DesktopDirectory::Reply reply)
{
    const auto action = command.value("action").toString();
    if ((action == "list" || action == "windowList") && command.size() == 1) {
        if (!storageError_.isEmpty()) return reply(reject(storageError_));
        auto response = list();
        if (action == "windowList") {
            response.insert("owner",owner_);
            response.insert("machine",machine_);
        }
        return reply(response);
    }
    if (action == "result" && command.size() == 2) {
        if (!storageError_.isEmpty()) return reply(reject(storageError_));
        for (int i = 0; i < rows_.size(); ++i)
            if (rows_.at(i).toObject().value("id") == command.value("id")) return reply(result(i));
        return reply(reject("unknown_run"));
    }
    const auto origin = action == "window" ? Interface::Window : Interface::Browser;
    const auto request = origin == Interface::Window ? command.value("request").toObject() : command;
    if (!validRequest(request,origin)) return reply(reject("invalid_command"));
    if (origin == Interface::Window) {
        if (command.size() != 4 || !validId(command.value("owner").toString()) ||
            !validId(command.value("machine").toString())) return reply(reject("invalid_command"));
        // Check before looking up an existing command or contacting the GUI.
        if (command.value("owner") != owner_ || command.value("machine") != machine_)
            return reply(reject("workspace_changed"));
    }
    if (designer::validSubmission(request))
        return submitDesigner(desktops,request,origin,std::move(reply));
    reply(change(request,origin));
}

void RunQueue::submitDesigner(DesktopDirectory& desktops, const QJsonObject& request, Interface origin,
                              DesktopDirectory::Reply reply)
{
    const auto command = request.value("command").toString();
    // A retry can recover a durable acknowledgement even after the GUI has
    // closed, without consulting the current revision or exporting it again.
    if (commands_.contains(command)) return reply(change(request,origin));
    auto pending = captures_.find(command);
    if (pending != captures_.end()) {
        if (pending->origin != origin || !designer::sameSource(pending->request,request))
            return reply(reject("command_conflict"));
        if (pending->replies.size() >= 16) return reply(reject("submission_pending"));
        pending->replies.push_back(std::move(reply));
        return;
    }
    QString error;
    if (!FixedFig5Stimulus{request.value("amplitude").toDouble()}.valid(error))
        return reply(reject("invalid_amplitude"));
    if (captures_.size() >= 32) return reply(reject("busy"));
    captures_.insert(command,Pending{request,origin,{std::move(reply)}});
    // The operation belongs to the queue. Closing a tab only loses its reply.
    desktops.request(this,designer::captureRequest(request),[this,command](QJsonObject source) {
        const auto pending = captures_.take(command);
        const auto ok = source.take("ok").toBool();
        source.remove("version");
        const auto result = ok ? change(pending.request,pending.origin,source)
                               : reject(source.value("error").toString("instance_unavailable"));
        for (const auto& respond : pending.replies) respond(result);
    });
}

QJsonObject RunQueue::change(const QJsonObject& request, Interface origin, const QJsonObject& source)
{
    const auto action = request.value("action").toString();
    const auto command = request.value("command").toString();
    if (commands_.contains(command)) {
        const auto prior = commands_.value(command).toObject();
        if (originOf(prior) != origin || !designer::sameSource(prior.value("request").toObject(),request))
            return reject("command_conflict");
        return acknowledged(prior.value("id").toString());
    }
    if (captures_.contains(command)) return reject("command_conflict");
    if (designer::validSubmission(request) && !designer::matchesSource(request,source))
        return reject("verification_failed");
    if (!storageError_.isEmpty()) return reject(source.isEmpty() ? storageError_ : QStringLiteral("queue_write_failed"));
    QString error;
    auto next = rows_;
    auto id = request.value("id").toString();
    if (action == "submit") {
        if (next.size() >= maxRuns) return reject("queue_full");
        id = newId();
        ExperimentRecord job;
        job.run = {id.toULongLong(), owner_.toULongLong(), {5, 1},
                   {machine_.toULongLong(), newId().toULongLong()},
                   origin, Execution::Background, ExperimentMode::Fixed, {}};
        job.initial.experiment = request.value("experiment").toString();
        job.channels = {{1,8000.0,{},3200}};
        if (source.isEmpty()) {
            job.initial.publication = "neuron:publication:2022";
        } else {
            job.initial.source = source;
            job.run.project = {designer::sourceId(source,"project"),designer::sourceId(source,"revision")};
            job.channels.front().channelId = designer::sourceId(source,"channel");
        }
        QJsonObject row{{"id",id}, {"created",now()}, {"experiment",job.initial.experiment},
                        {"submission",command}, {"command",command}, {"state","queued"},
                        {"desired",request.value("paused").toBool() ? "pause" : "run"},
                        {"ticks",0}, {"targetTicks",3200}, {"diagnostic",QString()}};
        if (!source.isEmpty()) row.insert("source",source);
        if (origin == Interface::Window) row.insert("initiatedBy","window");
        const auto dir = folder(row);
        if (!createJob(dir, fig5_, executable_, job, error))
            return reject(source.isEmpty() ? error : QStringLiteral("snapshot_failed"));
        row.insert("requestSha256", fileDigest(dir + "/request.json"));
        next.append(row);
    } else {
        int i = 0;
        while (i < next.size() && next.at(i).toObject().value("id") != id) ++i;
        if (i == next.size()) return reject("unknown_run");
        auto row = next.at(i).toObject();
        const auto state = row.value("state").toString();
        if (finalState(state) || row.value("desired") == "cancel") {
            if (action != "cancel")
                return reject(finalState(state) ? "run_already_finished" : "cancellation_pending");
            // A late cancellation is a no-op, but still consumes its command ID.
        } else {
            if ((action == "pause" && state != "running") || (action == "resume" && state != "paused"))
                return reject("invalid_transition");
            row.insert("desired", action == "resume" ? "run" : action);
            row.insert("command",command);
            next.replace(i,row);
        }
    }
    auto commands = commands_;
    QJsonObject event{{"request",request},{"id",id}};
    if (origin == Interface::Window) event.insert("initiatedBy","window");
    commands.insert(command,event);
    // A confirmed command and its run are one durable change. Recovery never issues
    // a second job for a delivered command, even when the response was lost.
    if (!persist(next,commands,error))
        return reject(source.isEmpty() ? error : QStringLiteral("queue_write_failed"));
    QTimer::singleShot(0,this,&RunQueue::tick);
    return acknowledged(id);
}

bool RunQueue::acceptReceipt(QJsonObject& row, const ExperimentRecord& job, QByteArray& trace, QString& error)
{
    RunResult end;
    const auto dir = folder(row);
    if (!loadResult(dir, job, end, trace, error)) return false;
    if (end.outcome == Outcome::Cancelled && row.value("desired") != "cancel")
        return fail(error, "Unexpected cancellation");
    const auto receipt = fileDigest(dir + "/receipt.json");
    if (receipt.isEmpty() || (row.contains("receiptSha256") && row.value("receiptSha256") != receipt))
        return fail(error, "Changed terminal receipt");
    if (!ended(row,end,error)) return false;
    row.insert("receiptSha256", receipt);
    return true;
}

QJsonObject RunQueue::result(int index)
{
    auto row = rows_.at(index).toObject();
    if (row.value("state") != "completed") return reject("result_unavailable");
    ExperimentRecord job;
    QString error;
    QByteArray trace;
    QJsonObject data;
    bool matches = false;
    if (!readRequest(row,job,error) || !acceptReceipt(row,job,trace,error) ||
        !browserResult(trace, reference_, data, matches, error, stimulusFor(job))) {
        failed(row,error);
        replace(index,row,storageError_);
        return reject(error);
    }
    QJsonObject response{{"ok",true},{"id",row.value("id")},{"experiment",job.initial.experiment},
                         {"data",data},{"matchesArchive",matches}};
    if (!job.initial.source.isEmpty()) response.insert("source",designer::publicSource(job.initial.source));
    if (job.run.initiatedBy == Interface::Window) response.insert("initiatedBy","window");
    return response;
}

// Configuration validation is a short-lived child. It never writes to the
// immutable snapshot or to the console's future working directory.
void RunQueue::validate(QJsonObject& row, const ExperimentRecord& job, QString& error)
{
    const auto dir = folder(row);
    if (fileDigest(executable_) != job.initial.engineSha256) {
        error = "Console changed after submission";
        return;
    }
    const auto validation = "validation-" + QUuid::createUuid().toString(QUuid::WithoutBraces);
    if (!makeWorkingCopy(dir,job,validation,error)) return;
    const auto copy = dir + "/" + validation;
    row.insert("state","checking");
    row.insert("validation", validation);
    validator_.setWorkingDirectory(copy);
    validator_.setStandardInputFile(QProcess::nullDevice());
    validator_.setStandardOutputFile(copy + "/validation.log");
    validator_.setProcessChannelMode(QProcess::MergedChannels);
    checking_.start();
    validator_.start(executable_,{"--check-config",copy + "/project.ini"});
}

void RunQueue::launch(QJsonObject& row, const ExperimentRecord& job, QString& error)
{
    if (validator_.state() != QProcess::NotRunning) {
        if (checking_.elapsed() > 60000) {
            validator_.kill();
            error = "Configuration check timed out";
        }
        return;
    }
    const auto dir = folder(row);
    const auto log = readLimited(dir + "/" + row.value("validation").toString() + "/validation.log", 262144);
    if (validator_.exitStatus() != QProcess::NormalExit || validator_.exitCode() != 0 ||
        !log.contains("Configuration is VALID") || !log.contains("Channels loaded: 1/1")) {
        error = "Console rejected the configuration; see validation.log";
        return;
    }
    if (row.value("desired") == "cancel") {
        row.insert("state","queued"); // Cancelled by the dispatcher before a worker can run.
        return;
    }
    if (fileDigest(executable_) != job.initial.engineSha256) {
        error = "Console changed during validation";
        return;
    }
    if (!makeWorkingCopy(dir,job,"work",error) ||
        !saveControl(dir,job,row.value("desired").toString(),row.value("command").toString(),error)) return;
    row.insert("delivered",row.value("command"));
    row.insert("validationSha256",digest(log));
    row.insert("state","starting");
    row.insert("issued",now());
}

void RunQueue::inspect(QJsonObject& row, QString& error)
{
    ExperimentRecord job;
    if (!readRequest(row,job,error)) return;
    const auto dir = folder(row);
    const auto state = row.value("state").toString();
    const auto action = row.value("desired").toString();
    const auto command = row.value("command").toString();
    QByteArray trace;
    if (state == "checking") {
        if (recheck_) {
            // Validation produces no calculation. An interrupted validator can
            // finish in its own copy while we validate a different fresh copy.
            row.insert("state","queued");
            return;
        }
        launch(row,job,error);
        return;
    }
    if (state == "queued") {
        if (action == "cancel") {
            if (!QFileInfo::exists(dir + "/receipt.json") &&
                !saveResult(dir,job,Outcome::Cancelled,{},QString(),error)) return;
            acceptReceipt(row,job,trace,error);
        } else {
            validate(row,job,error);
        }
        return;
    }
    if (QFileInfo::exists(dir + "/receipt.json")) {
        acceptReceipt(row,job,trace,error);
        return;
    }
    if (finalState(state)) {
        error = "Missing terminal receipt";
        return;
    }
    if (row.value("delivered") != command) {
        if (!saveControl(dir,job,action,command,error)) {
            // Keep the slot occupied: a failed control write does not stop the console.
            row.insert("diagnostic",error.left(250));
            row.insert("state","disconnected");
            error.clear();
            return;
        }
        row.insert("delivered",command);
    }
    const auto issued = QDateTime::fromString(row.value("issued").toString(),Qt::ISODateWithMs);
    const auto current = QDateTime::currentDateTimeUtc();
    const bool overdue = !issued.isValid() || issued.msecsTo(current) > startTimeout;
    if (QFileInfo::exists(dir + "/started") || overdue) {
        QLockFile lock(dir + "/worker.lock");
        lock.setStaleLockTime(0);
        if (lock.tryLock(0)) {
            // The console could have published between the first check and the lock.
            if (QFileInfo::exists(dir + "/receipt.json")) {
                acceptReceipt(row,job,trace,error);
            } else {
                // Refuse a late worker after the launch deadline. Never reissue this ID.
                QFile marker(dir + "/started");
                if (!marker.exists() && !marker.open(QIODevice::WriteOnly | QIODevice::NewOnly)) {
                    row.insert("state","disconnected");
                    row.insert("diagnostic","Unable to establish worker status");
                    return;
                }
                error = "Console ended or could not start without a verified receipt";
            }
            return;
        }
    }
    const QString progressPath = dir + "/progress.json";
    const auto progress = readObject(progressPath);
    const int ticks = progress.value("ticks").toInt(-1);
    const auto actual = progress.value("state").toString();
    if (progress.isEmpty() && !overdue && !QFileInfo::exists(progressPath)) return;
    if (progress.value("version") != 1 || progress.value("runId") != row.value("id") ||
        progress.value("instanceId") != QString::number(job.run.instance.instanceId) ||
        progress.value("channelId") != QString::number(job.channels[0].channelId) ||
        ticks < row.value("ticks").toInt() || ticks > 3200 ||
        progress.value("seconds").toDouble(-1) != ticks/8000.0 ||
        (actual != "running" && actual != "paused") ||
        QFileInfo(progressPath).lastModified().msecsTo(current) > heartbeatTimeout) {
        row.insert("state","disconnected");
        row.insert("diagnostic","Waiting for confirmed worker progress");
        return;
    }
    row.insert("ticks",ticks);
    row.insert("diagnostic",QString());
    if (action == "cancel") row.insert("state","cancelling");
    else if (action == "pause" && actual != "paused") row.insert("state","pausing");
    else if (action == "run" && actual == "paused") row.insert("state","resuming");
    else row.insert("state",actual);
}

void RunQueue::recordError(QJsonObject& row, const QString& error)
{
    const auto state = row.value("state").toString();
    if (!activeState(state) || state == "checking" || !row.contains("issued")) {
        failed(row,error);
        return;
    }
    // A bad snapshot or a temporarily unreadable receipt is not evidence that
    // the console has exited. Retain the slot, including across restarts.
    const auto dir = folder(row);
    QLockFile lock(dir + "/worker.lock");
    lock.setStaleLockTime(0);
    if (lock.tryLock(0)) {
        QFile marker(dir + "/started");
        const auto issued = QDateTime::fromString(row.value("issued").toString(),Qt::ISODateWithMs);
        if (marker.exists() || (issued.isValid() && issued.msecsTo(QDateTime::currentDateTimeUtc()) > startTimeout &&
                                marker.open(QIODevice::WriteOnly | QIODevice::NewOnly))) {
            failed(row,error);
            return;
        }
    }
    row.insert("state","disconnected");
    row.insert("diagnostic",error.left(250));
    // A cancellation remains possible when only the frozen input files are
    // unavailable. Never run or resume with an unverified snapshot.
    if (row.value("desired") == "cancel" && row.value("delivered") != row.value("command")) {
        const auto bytes = readLimited(dir + "/request.json",65536);
        ExperimentRecord job;
        QString writeError;
        if (digest(bytes) == row.value("requestSha256").toString() &&
            readRecord(bytes,job) == RecordError::None && !job.channels.empty() &&
            job.run.initiatedBy == originOf(row) &&
            QString::number(job.run.runId) == row.value("id").toString() &&
            saveControl(dir,job,"cancel",row.value("command").toString(),writeError))
            row.insert("delivered",row.value("command"));
    }
}

void RunQueue::tick()
{
    if (!storageError_.isEmpty()) return;
    bool busy = validator_.state() != QProcess::NotRunning;
    for (const auto& value : std::as_const(rows_))
        if (activeState(value.toObject().value("state").toString())) busy = true;
    for (int i = 0; i < rows_.size(); ++i) {
        auto row = rows_.at(i).toObject();
        const auto state = row.value("state").toString();
        if (finalState(state) && (!recheck_ || state == "failed")) continue;
        if (state == "queued" && busy && row.value("desired") != "cancel") continue;
        if (state == "queued" && row.value("desired") != "cancel") busy = true;
        QString error;
        inspect(row,error);
        if (!error.isEmpty()) recordError(row,error);
        if (!replace(i,row,storageError_)) return;

        if (state == "checking" && row.value("state") == "starting") {
            // The launch intent above must be durable before starting the process.
            // A restart sees "starting" and reconciles this run, never launching it again.
            const auto dir = folder(row);
            QProcess worker;
            worker.setProgram(executable_);
            worker.setArguments({"--portal-run",dir});
            worker.setWorkingDirectory(dir);
            worker.setStandardInputFile(QProcess::nullDevice());
            worker.setStandardOutputFile(dir + "/worker.log");
            worker.setStandardErrorFile(dir + "/worker-error.log");
            if (!worker.startDetached()) {
                failed(row,"Failed to start console");
                if (!replace(i,row,storageError_)) return;
            }
        }
    }
    recheck_ = false;
}

} // namespace NMSDK::portal

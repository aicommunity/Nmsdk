#include "RunQueue.h"
#include "PortalBridge.h"
#include "DesignerSource.h"
#include "Fig5Segments.h"
#include "Fig5Portable.h"

#include <QDateTime>
#include <QDir>
#include <QJsonDocument>
#include <algorithm>
#include <cstdlib>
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

bool nestedSubmission(const QJsonObject& request)
{
    const auto hash = fig5FileDigest(request.value("ns").toInt(),true);
    return !hash.isEmpty() && request.value("filesSha256") == hash;
}

bool validSharedChange(const QJsonObject& request)
{
    const auto action = request.value("action");
    if (!designer::validUuid(request.value("command"))) return false;
    if (action != "submit")
        return (action == "pause" || action == "resume" || action == "cancel") &&
               request.size() == 3 && validId(request.value("id").toString());
    const auto owner = request.value("parentOwner");
    const auto run = request.value("parentRun");
    const auto receipt = request.value("parentReceiptSha256");
    const auto ns = request.value("ns").toInt();
    const bool transfer = request.contains("filesSha256");
    return request.size() == (transfer ? 9 : 8) &&
           (!transfer || request.value("filesSha256") == fig5FileDigest(ns) || nestedSubmission(request)) &&
           request.value("experiment") == "project:variant:Fig5Segments" &&
           request.value("paused").isBool() && (ns == 2 || ns == 3) &&
           ((owner == "" && run == "" && receipt == "") ||
            (validId(owner.toString()) && validId(run.toString()) && designer::validDigest(receipt.toString())));
}

QJsonObject sharedIdentity(const SharedFig5& peer)
{
    return {{"projectSha256",peer.projectSha256},{"profileSha256",peer.profileSha256},
            {"engineSha256",peer.engineSha256}};
}

// Keep the full authenticated submission (including the parent receipt) next
// to the frozen request. A later control must never become its provenance.
QByteArray sharedOrigin(const QJsonObject& row, const QJsonObject& submitted)
{
    return compact({{"version",1},{"id",row.value("id")},{"requestSha256",row.value("requestSha256")},
                    {"submission",submitted}});
}

// Version 1 queues predate the window client. An absent marker denotes a
// browser command. The marker is part of the journal, never a request field.
Interface originOf(const QJsonObject& entry)
{
    return entry.value("initiatedBy") == "window" ? Interface::Window : Interface::Browser;
}

// A run's initiator alone does not identify who resumed it. Only a
// single resume from the initial pause has an unambiguous boundary.
QString initialWindowResume(const QJsonObject& row, const QJsonObject& journal)
{
    if (row.value("experiment") != "neuron:variant:Fig5" || row.contains("mode") ||
        row.contains("replayOf") || originOf(row) != Interface::Browser)
        return {};
    const auto submit = row.value("submission").toString();
    const auto resume = row.value("command").toString();
    const auto accepted = journal.value(submit).toObject();
    const auto continued = journal.value(resume).toObject();
    const auto request = accepted.value("request").toObject();
    const auto action = continued.value("request").toObject();
    const auto id = row.value("id");
    if (submit == resume || accepted.value("id") != id || continued.value("id") != id ||
        request.value("action") != "submit" || request.value("command") != submit ||
        request.value("experiment") != row.value("experiment") || request.value("paused") != true ||
        request.contains("mode") || originOf(accepted) != Interface::Browser ||
        action.value("action") != "resume" || action.value("command") != resume ||
        action.value("id") != id || originOf(continued) != Interface::Window)
        return {};
    for (auto it = journal.constBegin(); it != journal.constEnd(); ++it) {
        if (it.key() != submit && it.key() != resume && it.value().toObject().value("id") == id)
            return {};
    }
    return digest(resume.toUtf8());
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

// The durable queue retains the full client UUID. A compact, per-run
// ordinal is enough for the native journal. Neither is a tick number.
bool interactive(const QJsonObject& row)
{
    return row.value("mode") == "interactive";
}

bool replaying(const QJsonObject& row)
{
    return row.contains("replayOf");
}

bool submissionAction(const QJsonValue& value)
{
    return value == "submit" || value == "replay";
}

void addComparison(const QJsonObject& row, QJsonObject& out)
{
    const auto state = row.value("state");
    if (state=="completed") out.insert("receiptSha256",row.value("receiptSha256"));
    if (!replaying(row)) return;
    out.insert("replayOf",row.value("replayOf"));
    out.insert("originalReceiptSha256",row.value("originalReceiptSha256"));
    const auto completed=state=="completed";
    const auto terminal=state=="failed" || state=="cancelled";
    out.insert("comparison",completed ? row.value("comparison").toString() :
               terminal ? QStringLiteral("unavailable") : QStringLiteral("pending"));
    out.insert("firstDifference",completed ? row.value("firstDifference").toString() : QString());
}

bool schedulePending(const QJsonObject& row)
{
    return interactive(row) && row.value("confirmed").toInt() != row.value("scheduled").toInt();
}

bool readSchedule(const QJsonObject& row, const QJsonObject& commands, Id channel,
                  Fig5Schedule& schedule, QString& error)
{
    const auto ids = row.value("events").toArray();
    const int confirmed = row.value("confirmed").toInt(-1);
    const int applied = row.value("applied").toInt(-1);
    if (!interactive(row)) {
        if (row.contains("mode") || row.contains("events") || row.contains("scheduled") ||
            row.contains("confirmed") || row.contains("applied") || row.contains("unconfirmed"))
            return fail(error, "Unexpected interactive controls in fixed request");
        return true;
    }
    if (!row.value("events").isArray() || ids.size() > int(Fig5Journal::capacity) ||
        ids.size() != row.value("scheduled").toInt(-1) || applied < 0 || applied > confirmed ||
        confirmed > ids.size() || ids.size() - confirmed > 1)
        return fail(error, "Inconsistent scheduled event counts");
    if (row.contains("unconfirmed")) {
        const auto key = row.value("unconfirmed").toString();
        if (row.value("state") != "failed" || !validId(key) || key.toULongLong() > quint64(ids.size()))
            return fail(error, "Invalid uncertain stimulus");
    }
    const auto id = row.value("id").toString();
    for (const auto& key : ids) {
        const auto entry = commands.value(key.toString()).toObject();
        const auto request = entry.value("request").toObject();
        const auto ordinal = schedule.size() + 1;
        if (entry.value("id") != id || request.value("action") != "stimulate" ||
            request.value("command") != key || request.value("id") != id ||
            entry.value("ordinal").toInt(-1) != int(ordinal))
            return fail(error, "Schedule does not match command history");
        schedule.push_back({Id(ordinal), id.toULongLong(), channel,
                            originOf(entry) == Interface::Window ? Actor::Window : Actor::Browser,
                            {"PGenerator", "Amplitude", "1"}, quint64(request.value("tick").toInt()),
                            request.value("amplitude").toDouble()});
    }
    return true;
}

bool control(const QString& dir, const QJsonObject& row, const QJsonObject& commands,
             const ExperimentRecord& job, QString& error)
{
    if (replaying(row))
        return saveReplayControl(dir,job,row.value("desired").toString(),row.value("command").toString(),error);
    Fig5Schedule schedule;
    if (!readSchedule(row, commands, job.channels.front().channelId, schedule, error)) return false;
    return saveControl(dir, job, row.value("desired").toString(), row.value("command").toString(),
                       error, interactive(row) ? &schedule : nullptr);
}

// Reconstruct the expected receipt prefix independently of the console.
// A previous progress report may still be visible while the next immutable
// command is in transit. Acknowledgement requires the exact schedule digest.
bool validProgress(QJsonObject& row, const QJsonObject& commands, const ExperimentRecord& job,
                   const QJsonObject& progress, int ticks)
{
    if (!interactive(row)) return true;
    Fig5Schedule scheduled;
    QString error;
    if (!readSchedule(row, commands, job.channels.front().channelId, scheduled, error)) return false;
    const auto count = progress.value("scheduled").toInt(-1);
    if (count < row.value("confirmed").toInt() || count > int(scheduled.size())) return false;
    scheduled.resize(count);
    const auto bytes = QJsonDocument(encodeSchedule(scheduled)).toJson(QJsonDocument::Compact);
    if (progress.value("scheduleSha256") != digest(bytes)) return false;
    std::stable_sort(scheduled.begin(), scheduled.end(), [](const auto& a, const auto& b) { return a.tick < b.tick; });
    auto applied = job;
    auto previous = stimulusFor(job).amplitude;
    for (const auto& c : scheduled) {
        if (c.tick >= quint64(ticks)) break;
        const auto& changes = applied.changes;
        const auto order = changes.empty() || changes.back().completedTicks != c.tick ? 0 : changes.back().order + 1;
        applied.changes.push_back({c.commandId, c.runId, c.channelId, c.actor, c.target, previous, c.value,
                                   c.tick, order, c.tick / 8000.});
        previous = c.value;
    }
    QByteArray journal;
    const auto size = int(applied.changes.size());
    if (size < row.value("applied").toInt() || progress.value("applied").toInt(-1) != size ||
        writeRecord(applied, journal) != RecordError::None || progress.value("journalSha256") != digest(journal))
        return false;
    row.insert("confirmed", count);
    row.insert("applied", size);
    return true;
}

bool confirmedProgress(QJsonObject& row, const QJsonObject& commands, const ExperimentRecord& job,
                       const QString& progressPath, const QJsonObject& progress, const QDateTime& current,
                       const BackgroundReplay* replay = nullptr)
{
    const int ticks = progress.value("ticks").toInt(-1);
    const auto actual = progress.value("state").toString();
    if (progress.value("version") != 1 || progress.value("runId") != row.value("id") ||
        progress.value("instanceId") != QString::number(job.run.instance.instanceId) ||
        progress.value("channelId") != QString::number(job.channels[0].channelId) ||
        ticks < row.value("ticks").toInt() || ticks > 3200 ||
        progress.value("seconds").toDouble(-1) != ticks/8000.0 ||
        (actual != "running" && actual != "paused") ||
        std::abs(QFileInfo(progressPath).lastModified().msecsTo(current)) > heartbeatTimeout ||
        (!replay && !validProgress(row,commands,job,progress,ticks))) return false;
    if (replay) {
        QString error;
        if (!validReplayProgress(*replay,progress,error)) return false;
        if (interactive(row)) {
            if (progress.value("scheduled")!=row.value("scheduled") ||
                progress.value("applied").toInt()<row.value("applied").toInt()) return false;
            row.insert("applied",progress.value("applied"));
        }
    }
    return true;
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

RunQueue::RunQueue(QString workspace, QString executable, QString fig5, QJsonArray reference,
                   std::optional<SharedFig5> shared)
    : workspace_(std::move(workspace)), executable_(std::move(executable)), fig5_(std::move(fig5)),
      reference_(std::move(reference)), shared_(std::move(shared)), lock_(workspace_ + "/dispatcher.lock")
{
    lock_.setStaleLockTime(0);
    connect(&timer_, &QTimer::timeout, this, &RunQueue::tick);
}

QString RunQueue::folder(const QJsonObject& row) const
{
    return workspace_ + "/runs/" + row.value("id").toString();
}

bool RunQueue::safeToClose() const
{
    if (!captures_.isEmpty() || validator_.state()!=QProcess::NotRunning) return false;
    for (const auto& value:rows_)
        if (!finalState(value.toObject().value("state").toString())) return false;
    return true;
}

bool RunQueue::open(QString& error, bool requireManualResume)
{
    if (shared_ && (!validId(shared_->member) || !validId(shared_->machine) ||
                    !designer::validDigest(shared_->profileSha256) ||
                    !designer::validDigest(shared_->projectSha256) ||
                    !designer::validDigest(shared_->engineSha256) ||
                    fileDigest(executable_) != shared_->engineSha256))
        return fail(error,"Invalid compute queue identity or changed console");
    if (!lock_.tryLock(0)) return fail(error, "Workspace already in use or not writable");
    const QString runs = workspace_ + "/runs";
    if (!QDir().mkpath(runs) || QFileInfo(runs).isSymLink() || QFileInfo(runs).isJunction())
        return fail(error, "Invalid run root");
    const QString path = workspace_ + "/queue.json";
    if (!QFileInfo::exists(path)) {
        if (!QDir(runs).isEmpty()) return fail(error, "Missing queue index, retained run folders");
        owner_ = shared_ ? shared_->member : newId();
        machine_ = shared_ ? shared_->machine : newId();
        if (!persist({}, {}, error)) return false;
    } else {
        const auto bytes = readLimited(path, maxQueueBytes);
        auto queue = QJsonDocument::fromJson(bytes).object();
        rows_ = queue.value("runs").toArray();
        commands_ = queue.value("commands").toObject();
        owner_ = queue.value("owner").toString();
        machine_ = queue.value("machine").toString();
        if (queue.value("version") != (shared_ ? 2 : 1) || !queue.value("runs").isArray() ||
            !queue.value("commands").isObject() || !validId(owner_) || !validId(machine_) ||
            rows_.size() > maxRuns || queue.contains("shared") != bool(shared_))
            return fail(error, "Cannot read queue index");
        if (shared_) {
            if (queue.size() != 7 || compact(queue) != bytes || owner_ != shared_->member ||
                machine_ != shared_->machine || queue.value("shared").toObject() != sharedIdentity(*shared_))
                return fail(error,"Compute queue identity changed");
            // Detect accidental loss of older UUIDs, including superseded
            // controls that are no longer referenced by the latest row.
            const auto checksum = queue.take("indexSha256");
            if (checksum != digest(compact(queue))) return fail(error,"Compute queue index changed");
        }
        QSet<QString> ids;
        QSet<QString> submissions, stimuli;
        QMap<QString,QJsonObject> originals;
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
            const auto expected = submissionAction(action) ? (current.value("paused").toBool() ? "pause" : "run") :
                                  action == "stimulate" ? QStringLiteral("pause") :
                                  (action == "resume" ? QStringLiteral("run") : action);
            if (replaying(row)) {
                const auto primary = originals.value(row.value("replayOf").toString());
                const auto token = row.value("originalReceiptSha256");
                if (primary.isEmpty() || submitted.value("action")!="replay" ||
                    submitted.value("replayOf")!=row.value("replayOf") ||
                    submitted.value("originalReceiptSha256")!=token || primary.value("receiptSha256")!=token ||
                    primary.value("experiment")!=row.value("experiment") ||
                    primary.value("mode")!=row.value("mode") || primary.value("source")!=row.value("source") ||
                    !validId(row.value("instanceId").toString()) ||
                    !designer::validDigest(row.value("approvalSha256").toString()) ||
                    action=="stimulate" || row.contains("events"))
                    return fail(error, "Inconsistent replay reference");
                if (interactive(row)) {
                    const auto applied=row.value("applied").toInt(-1);
                    const auto total=primary.value("scheduled").toInt(-1);
                    if (total<0 || row.value("scheduled")!=total || row.value("confirmed")!=total ||
                        applied<0 || applied>total || (state=="completed" && applied!=total) ||
                        (row.contains("unconfirmed") && (state!="failed" ||
                         !validId(row.value("unconfirmed").toString()) ||
                         row.value("unconfirmed").toString().toULongLong()>quint64(total))))
                        return fail(error,"Invalid replay counts");
                } else if (row.contains("scheduled") || row.contains("applied") ||
                           row.contains("confirmed") || row.contains("unconfirmed"))
                    return fail(error,"Unexpected replay counts");
            } else {
                Fig5Schedule events;
                if (submitted.value("action")!="submit" ||
                    submitted.value("experiment")!=row.value("experiment") ||
                    submitted.value("mode")!=row.value("mode") || !readSchedule(row,commands_,1,events,error))
                    return fail(error, "Inconsistent experiment mode or schedule");
                originals.insert(id,row);
            }
            const auto keys = row.value("events").toArray();
            if ((schedulePending(row) && (action != "stimulate" || desired != "pause")) ||
                (action == "stimulate" && (keys.isEmpty() || keys.last() != row.value("command"))))
                return fail(error, "Incorrect last stimulus");
            for (const auto& key : keys) stimuli.insert(key.toString());
            if (desired != expected || row.value("targetTicks") != 3200 ||
                (state == "completed" && ticks != 3200) ||
                (state == "cancelled" && desired != "cancel") ||
                (activeState(state) && state != "checking" && !row.contains("issued")))
                return fail(error, "Command does not match run");
            if (shared_) {
                ExperimentRecord frozen;
                const auto directory = folder(row);
                const auto request = readLimited(directory + "/request.json",65536);
                if (!validSharedChange(submitted) || submitted.value("action") != "submit" ||
                    replaying(row) || row.contains("initiatedBy") || submitted.value("parentRun") == id ||
                    row.value("source").toObject().value("ns") != submitted.value("ns") ||
                    (row.value("source").toObject().value("layout") == "nested") != nestedSubmission(submitted) ||
                    !QDateTime::fromString(row.value("created").toString(),Qt::ISODateWithMs).isValid() ||
                    (state == "completed" && !designer::validDigest(row.value("receiptSha256").toString())) ||
                    readRecord(request,frozen) != RecordError::None || frozen.result ||
                    !sameRequest(row,frozen,digest(request)) ||
                    readLimited(directory + "/submission.json",65536) != sharedOrigin(row,submitted))
                    return fail(error,"Inconsistent shared Fig5 submission");
            } else if (!replaying(row) && (designer::validSubmission(submitted)
                    ? !designer::matchesSource(submitted,row.value("source").toObject())
                    : row.contains("source")))
                return fail(error,"Inconsistent Designer source");
            if (row.value("initiatedBy") != submission.value("initiatedBy"))
                return fail(error,"Inconsistent submission origin");
            if (!shared_ && row.contains("source")) {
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
                (submissionAction(request.value("action")) ? !submissions.contains(it.key()) : request.value("id") != id) ||
                (event.contains("initiatedBy") && event.value("initiatedBy") != "window") ||
                (request.value("action") == "stimulate") != stimuli.contains(it.key()) ||
                (shared_ ? (event.size() != 2 || !validSharedChange(request)) : !validRequest(request,originOf(event))))
                return fail(error, "Invalid command history");
        }
    }
    // Check under dispatcher.lock before the first tick can validate or start work.
    if (requireManualResume) {
        for (const auto& value:std::as_const(rows_)) {
            const auto state=value.toObject().value("state").toString();
            if (state=="queued" || state=="checking")
                return fail(error,"Manual dispatcher start required");
        }
    }
    tick();
    if (shared_ && !storageError_.isEmpty()) return fail(error,"Cannot restore compute queue");
    timer_.start(75);
    return true;
}

bool RunQueue::persist(const QJsonArray& rows, const QJsonObject& commands, QString& error)
{
    QJsonObject queue{{"version",shared_ ? 2 : 1}, {"runs",rows}, {"commands",commands},
                      {"owner",owner_}, {"machine",machine_}};
    if (shared_) {
        queue.insert("shared",sharedIdentity(*shared_));
        const auto checksum = digest(compact(queue));
        queue.insert("indexSha256",checksum);
    }
    const auto bytes = compact(queue);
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

// Rebuild the approval from the original queue, including the UUID-to-ordinal
// mapping. Never use a worker's output schedule to approve that worker.
bool RunQueue::approvalFor(const QJsonObject& row, QJsonObject& approval, QString& error) const
{
    QJsonObject primary;
    for (const auto& entry : rows_) {
        if (entry.toObject().value("id")==row.value("replayOf")) {
            primary=entry.toObject();
            break;
        }
    }
    if (primary.isEmpty() || replaying(primary) || primary.value("state")!="completed" ||
        row.value("originalReceiptSha256")!=primary.value("receiptSha256") ||
        !designer::sameSource(primary.value("source").toObject(),row.value("source").toObject()) ||
        primary.value("mode")!=row.value("mode") || row.value("experiment")!=primary.value("experiment"))
        return fail(error,"Primary replay reference changed");
    const auto origin=originOf(row)==Interface::Window ? "window":"browser";
    approval={{"version",2},{"runId",row.value("id")},{"instanceId",row.value("instanceId")},
              {"replayOf",row.value("replayOf")},{"initiatedBy",origin},
              {"requestSha256",primary.value("requestSha256")},{"receiptSha256",primary.value("receiptSha256")}};
    if (interactive(row)) {
        const auto source=primary.value("source").toObject();
        const auto channel=source.isEmpty() ? Id(1) : designer::sourceId(source,"channel");
        Fig5Schedule events;
        if (!readSchedule(primary,commands_,channel,events,error) ||
            primary.value("scheduled")!=row.value("scheduled") ||
            primary.value("confirmed")!=row.value("scheduled") ||
            primary.value("applied")!=row.value("scheduled"))
            return fail(error,"Primary schedule is incomplete");
        approval.insert("schedule",encodeSchedule(events));
    }
    return !row.contains("approvalSha256") || row.value("approvalSha256")==digest(compact(approval)) ||
           fail(error,"Replay approval changed");
}

bool RunQueue::readRequest(const QJsonObject& row, ExperimentRecord& job, QString& error,
                           BackgroundReplay* replay) const
{
    const auto dir = folder(row);
    if (shared_) {
        const auto submission = commands_.value(row.value("submission").toString()).toObject();
        if (readLimited(dir + "/submission.json",65536) != sharedOrigin(row,submission.value("request").toObject()))
            return fail(error,"Shared submission changed");
    }
    if (replaying(row)) {
        QJsonObject approval;
        BackgroundReplay other;
        auto& context=replay ? *replay : other;
        if (!approvalFor(row,approval,error) ||
            !loadQueuedReplay(dir,approval,row.value("engineSha256").toString(),context,error)) return false;
        job=context.job;
    } else if (!loadJob(dir, job, error)) return false;
    return sameRequest(row, job, fileDigest(dir + "/request.json")) || fail(error, "Request identity changed");
}

bool RunQueue::sameRequest(const QJsonObject& row, const ExperimentRecord& job, const QString& sha) const
{
    if (shared_ && (!validFig5Segments(job) || job.run.project.revision != job.run.runId ||
                    job.initial.engineSha256 != shared_->engineSha256 ||
                    job.initial.source != fig5SegmentsSource(job.initial.source.value("ns").toInt(),
                        job.run.runId,shared_->projectSha256,shared_->profileSha256,
                        job.initial.source.value("layout") == "nested"))) return false;
    const auto prior=job.run.replayOf;
    return bool(prior)==replaying(row) &&
           (!prior || (row.value("replayOf")==QString::number(*prior) &&
                       row.value("instanceId")==QString::number(job.run.instance.instanceId) &&
                       row.value("engineSha256")==job.initial.engineSha256)) &&
           !sha.isEmpty() && row.value("requestSha256").toString() == sha &&
           QString::number(job.run.runId) == row.value("id").toString() &&
           job.initial.experiment == row.value("experiment").toString() &&
           job.run.initiatedBy == originOf(row) &&
           (job.run.mode == ExperimentMode::Interactive) == interactive(row) &&
           designer::sameSource(job.initial.source,row.value("source").toObject()) &&
           job.run.ownerId == owner_.toULongLong() && job.run.instance.machineId == machine_.toULongLong();
}

QString RunQueue::queueId() const
{
    // An identity for optimistic concurrency, not a credential. A copied
    // workspace at a new path is a distinct destination for pending retries.
    QJsonObject identity{{"owner",owner_},{"machine",machine_},{"workspace",workspace_}};
    if (shared_) identity.insert("shared",sharedIdentity(*shared_));
    return digest(compact(identity));
}

QJsonObject RunQueue::sharedCommand(const QJsonObject& request, const QJsonObject& files)
{
    if (!shared_) return reject("access_denied");
    if (!timer_.isActive() || !lock_.isLocked() || !storageError_.isEmpty()) return reject("storage_failed");
    const auto action = request.value("action");
    if (action == "list" && request.size() == 1) {
        QJsonArray rows;
        for (const auto& value : rows_) {
            const auto row = value.toObject();
            const auto entry = commands_.value(row.value("submission").toString()).toObject();
            const auto submitted = entry.value("request").toObject();
            QJsonObject item;
            for (const auto* key : {"id","created","submission","command","state","ticks","desired"})
                item.insert(key,row.value(key));
            for (const auto* key : {"ns","parentOwner","parentRun","parentReceiptSha256"})
                item.insert(key,submitted.value(key));
            item.insert("receiptSha256",row.value("state") == "completed"
                ? row.value("receiptSha256").toString() : QString());
            rows.append(item);
        }
        return {{"ok",true},{"runs",rows}};
    }
    if (action == "lookup" && request.size() == 2 && designer::validUuid(request.value("command"))) {
        const auto prior = commands_.value(request.value("command").toString()).toObject();
        return prior.isEmpty() ? reject("unknown_command") : acknowledged(prior.value("id").toString());
    }
    if ((action == "result" || action == "snapshot") && request.size() == 2 &&
        validId(request.value("id").toString())) {
        for (int i = 0; i < rows_.size(); ++i) {
            const auto row = rows_.at(i).toObject();
            if (row.value("id") != request.value("id")) continue;
            auto reply = result(i); // Check the saved request and completed receipt first.
            if (action == "result" || reply.value("ok") != true) return reply;
            const auto ns = reply.value("ns").toInt();
            const auto nested = row.value("source").toObject().value("layout") == "nested";
            const auto snapshot = readFig5Snapshot(folder(row) + "/snapshot",ns,nested);
            if (snapshot.isEmpty()) return reject("result_unavailable");
            reply.remove("trace");
            reply.remove("traceSha256");
            reply.insert("files",snapshot);
            reply.insert("filesSha256",fig5FileDigest(ns,nested));
            return reply;
        }
        return reject("unknown_run");
    }
    if (!validSharedChange(request) || request.contains("filesSha256") != !files.isEmpty() ||
        (!files.isEmpty() && !approvedFig5Files(files,request.value("ns").toInt(),nestedSubmission(request))))
        return reject("invalid_command");
    return change(request,Interface::Browser,{},files);
}

QJsonObject RunQueue::list() const
{
    QJsonArray runs;
    for (const auto& value : rows_) {
        const auto row = value.toObject();
        QJsonObject item;
        for (const auto* key : {"id","experiment","state","created","ticks","targetTicks","diagnostic","initiatedBy",
                                "mode","scheduled","confirmed","applied","unconfirmed"})
            item.insert(key, row.value(key));
        if (row.contains("source"))
            item.insert("source",designer::publicSource(row.value("source").toObject()));
        addComparison(row,item);
        runs.append(item);
    }
    return {{"ok",true},{"runs",runs}};
}

void RunQueue::handle(DesktopDirectory& desktops, const QJsonObject& command, DesktopDirectory::Reply reply)
{
    if (shared_) return reply(reject("access_denied"));
    if (!timer_.isActive() || !lock_.isLocked()) return reply(reject("storage_failed"));
    const auto action = command.value("action").toString();
    if ((action == "list" || action == "windowList") && command.size() == 1) {
        if (!storageError_.isEmpty()) return reply(reject(storageError_));
        auto response = list();
        if (action == "windowList") {
            response.insert("owner",owner_);
            response.insert("machine",machine_);
        } else {
            response.insert("queue",queueId());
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
    auto request = origin == Interface::Window ? command.value("request").toObject() : command;
    if (origin==Interface::Browser && action=="replay" && !request.contains("queue"))
        return reply(reject("workspace_changed"));
    if (request.contains("queue")) {
        if (origin != Interface::Browser) return reply(reject("invalid_command"));
        if (request.take("queue") != queueId()) return reply(reject("workspace_changed"));
    }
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

QJsonObject RunQueue::prepareReplay(const QJsonObject& request, Interface origin, QJsonObject& row) const
{
    QJsonObject primary;
    for (const auto& item:rows_) {
        if (item.toObject().value("id")==request.value("replayOf")) {
            primary=item.toObject();
            break;
        }
    }
    if (primary.value("state")!="completed" || replaying(primary)) return reject("replay_unavailable");
    if (primary.value("receiptSha256")!=request.value("originalReceiptSha256")) return reject("replay_changed");
    const auto command=request.value("command");
    row={{"id",newId()},{"instanceId",newId()},{"created",now()},{"experiment",primary.value("experiment")},
         {"submission",command},{"command",command},{"state","queued"},{"ticks",0},{"targetTicks",3200},
         {"diagnostic",QString()},{"desired",request.value("paused").toBool()?"pause":"run"},
         {"replayOf",primary.value("id")},{"originalReceiptSha256",primary.value("receiptSha256")}};
    if (origin==Interface::Window) row.insert("initiatedBy","window");
    if (primary.contains("source")) row.insert("source",primary.value("source"));
    if (interactive(primary)) {
        row.insert("mode","interactive");
        row.insert("scheduled",primary.value("scheduled"));
        row.insert("confirmed",primary.value("scheduled"));
        row.insert("applied",0);
    }
    QString error;
    ExperimentRecord first;
    QJsonObject approval;
    if (!readRequest(primary,first,error) || !approvalFor(row,approval,error)) return reject("replay_unavailable");
    const auto engine=fileDigest(executable_);
    if (first.initial.engineSha256!=engine) return reject("replay_changed");
    BackgroundReplay replay;
    if (!createQueuedReplay(folder(row),approval,engine,replay,error)) return reject("replay_unavailable");
    row.insert("engineSha256",engine);
    row.insert("requestSha256",fileDigest(folder(row)+"/request.json"));
    row.insert("approvalSha256",digest(compact(approval)));
    if (!sameRequest(row,replay.job,row.value("requestSha256").toString())) return reject("replay_unavailable");
    return {};
}

QJsonObject RunQueue::change(const QJsonObject& request, Interface origin, const QJsonObject& source,
                             const QJsonObject& files)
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
    int ordinal = 0;
    if (submissionAction(action) && next.size() >= maxRuns) return reject("queue_full");
    if (action=="replay") {
        QJsonObject row;
        const auto failure=prepareReplay(request,origin,row);
        if (!failure.isEmpty()) return failure;
        id=row.value("id").toString();
        next.append(row);
    } else if (action == "submit") {
        id = newId();
        while (shared_ && request.value("parentRun") == id) id = newId();
        ExperimentRecord job;
        job.run = {id.toULongLong(), owner_.toULongLong(), {5, 1},
                   {machine_.toULongLong(), newId().toULongLong()},
                   origin, Execution::Background, ExperimentMode::Fixed, {}};
        job.initial.experiment = request.value("experiment").toString();
        job.channels = {{1,8000.0,{},3200}};
        if (shared_) {
            job.run.project.revision = job.run.runId;
            job.initial.source = fig5SegmentsSource(request.value("ns").toInt(),job.run.project.revision,
                                                    shared_->projectSha256,shared_->profileSha256,nestedSubmission(request));
        } else if (source.isEmpty()) {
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
        if (request.value("mode") == "interactive") {
            job.run.mode = ExperimentMode::Interactive;
            job.channels.front().controls = {{"PGenerator", "Amplitude", "1"}};
            row.insert("mode","interactive");
            row.insert("events", QJsonArray{});
            row.insert("scheduled",0);
            row.insert("confirmed",0);
            row.insert("applied",0);
        }
        if (!job.initial.source.isEmpty()) row.insert("source",job.initial.source);
        if (origin == Interface::Window) row.insert("initiatedBy","window");
        const auto dir = folder(row);
        if (!createJob(dir, fig5_, executable_, job, error, files))
            return reject(job.initial.source.isEmpty() ? error : QStringLiteral("snapshot_failed"));
        row.insert("requestSha256", fileDigest(dir + "/request.json"));
        if (shared_) {
            if (job.initial.engineSha256 != shared_->engineSha256) return reject("server_changed");
            QByteArray bytes;
            if (writeRecord(job,bytes) != RecordError::None || row.value("requestSha256") != digest(bytes) ||
                !atomicWrite(dir + "/submission.json",sharedOrigin(row,request),error))
                return reject("storage_failed");
        }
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
            if (schedulePending(row)) return reject("schedule_pending");
            if (action == "stimulate") {
                if (replaying(row)) return reject("replay_read_only");
                if (!interactive(row)) return reject("interactive_only");
                if (state != "paused" || row.value("desired") != "pause") return reject("invalid_transition");
                if (request.value("tick").toInt() < row.value("ticks").toInt()) return reject("schedule_late");
                auto events = row.value("events").toArray();
                if (events.size() >= int(Fig5Journal::capacity)) return reject("schedule_full");
                events.append(command);
                ordinal = int(events.size());
                row.insert("events", events);
                row.insert("scheduled", ordinal);
            } else {
                // Until the next tick, state still describes the last observed progress.
                // A different UUID may not replace an already accepted transition.
                if ((action == "pause" && (state != "running" || row.value("desired") != "run")) ||
                    (action == "resume" && (state != "paused" || row.value("desired") != "pause")))
                    return reject("invalid_transition");
                row.insert("desired", action == "resume" ? "run" : action);
            }
            row.insert("command",command);
            next.replace(i,row);
        }
    }
    auto commands = commands_;
    QJsonObject event{{"request",request},{"id",id}};
    if (origin == Interface::Window) event.insert("initiatedBy","window");
    if (ordinal) event.insert("ordinal",ordinal);
    commands.insert(command,event);
    // A confirmed command and its run are one durable change. Recovery never issues
    // a second job for a delivered command, even when the response was lost.
    if (!persist(next,commands,error))
        return reject(shared_ ? QStringLiteral("storage_failed") :
                      (source.isEmpty() ? error : QStringLiteral("queue_write_failed")));
    QTimer::singleShot(0,this,&RunQueue::tick);
    return acknowledged(id);
}

bool RunQueue::acceptReceipt(QJsonObject& row, const ExperimentRecord& job, QByteArray& trace, QString& error,
                             ExperimentRecord* verified)
{
    RunResult end;
    const auto dir = folder(row);
    Fig5Schedule schedule;
    ExperimentRecord record;
    Id uncertain = 0;
    if (replaying(row)) {
        QJsonObject approval;
        BackgroundReplayResult result;
        if (!approvalFor(row,approval,error) ||
            !loadQueuedReplayResult(dir,approval,job.initial.engineSha256,result,error)) return false;
        trace=std::move(result.trace);
        record=std::move(result.record);
        uncertain=result.unconfirmed;
        if (!record.result) return fail(error,"Missing replay result");
        end=*record.result;
        if (end.outcome==Outcome::Completed) {
            row.insert("comparison",result.matches?"match":"different");
            row.insert("firstDifference",result.matches ? QString() : result.firstDifference.message());
        }
    } else if (!readSchedule(row, commands_, job.channels.front().channelId, schedule, error) ||
               !loadResult(dir, job, end, trace, error, interactive(row) ? &schedule : nullptr, &record, &uncertain))
        return false;
    if (end.outcome == Outcome::Cancelled && row.value("desired") != "cancel")
        return fail(error, "Unexpected cancellation");
    const auto receipt = fileDigest(dir + "/receipt.json");
    if (receipt.isEmpty() || (row.contains("receiptSha256") && row.value("receiptSha256") != receipt))
        return fail(error, "Changed terminal receipt");
    if (!ended(row,end,error)) return false;
    if (interactive(row)) {
        row.insert("confirmed", replaying(row)?row.value("scheduled").toInt():int(schedule.size()));
        row.insert("applied", int(record.changes.size()));
        if (uncertain) row.insert("unconfirmed", QString::number(uncertain));
        else row.remove("unconfirmed");
    }
    if (verified) *verified = std::move(record);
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
    ExperimentRecord verified;
    if (!readRequest(row,job,error) || !acceptReceipt(row,job,trace,error,&verified) ||
        (shared_ ? row.value("state") != "completed" :
         !browserResult(trace, reference_, data, matches, error, stimulusFor(job),
                        interactive(row) ? &verified : nullptr))) {
        failed(row,error);
        replace(index,row,storageError_);
        return reject(shared_ ? QStringLiteral("result_unavailable") : error);
    }
    if (shared_)
        return {{"ok",true},{"id",row.value("id")},{"ns",job.initial.source.value("ns")},
                {"receiptSha256",row.value("receiptSha256")},{"traceSha256",digest(trace)},
                {"trace",QString::fromLatin1(trace.toBase64())}};
    QJsonObject response{{"ok",true},{"id",row.value("id")},{"experiment",job.initial.experiment},
                         {"data",data},{"matchesArchive",matches}};
    if (interactive(row)) {
        QByteArray encoded;
        if (writeRecord(verified,encoded) != RecordError::None) return reject("result_unavailable");
        response.insert("mode","interactive");
        response.insert("changes", QJsonDocument::fromJson(encoded).object().value("changes"));
    }
    if (!job.initial.source.isEmpty()) response.insert("source",designer::publicSource(job.initial.source));
    if (job.run.initiatedBy == Interface::Window) response.insert("initiatedBy","window");
    if (matches) {
        const auto resume = initialWindowResume(row,commands_);
        if (!resume.isEmpty()) response.insert("windowResume",resume);
    }
    addComparison(row,response);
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
    if ((!replaying(row) && !makeWorkingCopy(dir,job,"work",error)) ||
        !control(dir,row,commands_,job,error)) return;
    row.insert("delivered",row.value("command"));
    row.insert("validationSha256",digest(log));
    row.insert("state","starting");
    row.insert("issued",now());
}

void RunQueue::inspect(QJsonObject& row, QString& error)
{
    ExperimentRecord job;
    BackgroundReplay replay;
    if (!readRequest(row,job,error,&replay)) return;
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
            if (replaying(row)) {
                if (!QFileInfo::exists(dir+"/receipt.json") &&
                    !cancelQueuedReplay(dir,replay.approval,job.initial.engineSha256,error)) return;
            } else if (!QFileInfo::exists(dir + "/receipt.json")) {
                std::optional<Fig5Journal> journal;
                if (interactive(row)) {
                    journal = Fig5Journal::begin(job,stimulusFor(job).amplitude,error);
                    if (!journal) return;
                    journal->cancel();
                }
                if (!saveResult(dir,job,Outcome::Cancelled,{},QString(),error,journal ? &*journal : nullptr)) return;
            }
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
    // A restart may occur after a durable acceptance but before the worker
    // has seen the pause. Reissuing the same schedule is idempotent.
    if (row.value("delivered") != command || (recheck_ && schedulePending(row))) {
        if (!control(dir,row,commands_,job,error)) {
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
    if (!confirmedProgress(row,commands_,job,progressPath,progress,current,replaying(row)?&replay:nullptr)) {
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
    // Missing input files must not leave the console paused forever. The
    // original request must still be intact. Only re-deliver an already
    // accepted pause or cancellation. Never resume or accept a new schedule.
    const bool pending = row.value("desired") == "pause" && schedulePending(row);
    if (!pending && row.value("desired") != "cancel") return;
    const auto bytes = readLimited(dir + "/request.json",65536);
    ExperimentRecord job;
    QString ignored;
    if (readRecord(bytes,job) != RecordError::None || !sameRequest(row,job,digest(bytes)) ||
        !validFig5Conditions(job,stimulusFor(job).amplitude,ignored)) return;
    if (row.value("delivered") != row.value("command") || (pending && recheck_)) {
        if (!control(dir,row,commands_,job,ignored)) return;
        row.insert("delivered",row.value("command"));
    }
    if (pending) {
        const auto path = dir + "/progress.json";
        const auto progress = readObject(path);
        if (progress.value("state") == "paused" && progress.value("ticks") == row.value("ticks"))
            confirmedProgress(row,commands_,job,path,progress,QDateTime::currentDateTimeUtc());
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
            if (replaying(row))
                worker.setArguments({"--portal-replay-ready",dir,row.value("approvalSha256").toString()});
            else worker.setArguments({"--portal-run",dir});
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

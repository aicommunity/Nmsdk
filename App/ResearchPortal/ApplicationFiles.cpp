#include "ApplicationFiles.h"
#include "DesignerSource.h"
#include "RunFiles.h"

#include <QCoreApplication>
#include <QDir>
#include <QFile>
#include <QJsonDocument>
#include <QLockFile>
#include <QRandomGenerator>
#include <QSet>
#include <QStandardPaths>
#include <QtEndian>
#include <algorithm>
#include <cmath>
#include <cstring>
#include <limits>
#include <utility>

namespace NMSDK::portal {
namespace {
constexpr int ticks = 3200, rowBytes = 9 * 8, maxXml = 1024 * 1024;
static_assert(sizeof(double) == 8 && std::numeric_limits<double>::is_iec559);

bool fail(QString& error, const QString& reason)
{
    error = reason;
    return false;
}

bool linked(const QFileInfo& entry)
{
    return entry.isSymbolicLink() || entry.isJunction() || entry.isShortcut();
}

// Check ancestors before creating even the first missing directory. A
// redirected parent can otherwise put the result inside the open project.
bool plainPath(QString path, const QString& excluded = {})
{
    if (path.isEmpty() || !QDir::isAbsolutePath(path) || path.startsWith("//") ||
        path.contains(QChar::Null) || path.startsWith(':')) return false;
    for (;;) {
        const QFileInfo entry(path);
        if (linked(entry) || (entry.exists() && !entry.isDir()) ||
            (!excluded.isEmpty() && entry == QFileInfo(excluded))) return false;
        const auto parent = entry.absolutePath();
        if (path == parent) return true;
        path = parent;
    }
}

QString storageRoot()
{
    const auto variable = "NMSDK_PORTAL_APPLICATION_RUNS";
    if (qEnvironmentVariableIsSet(variable))
        return QDir::cleanPath(QDir::fromNativeSeparators(qEnvironmentVariable(variable)));
    const auto documents = QStandardPaths::writableLocation(QStandardPaths::DocumentsLocation);
    return documents.isEmpty() ? QString() : QDir(documents).filePath("NeuroModeler/ApplicationRuns");
}

QString newId()
{
    quint64 id;
    do { id = QRandomGenerator::system()->generate64(); } while (!id);
    return QString::number(id);
}

bool matches(const QString& path, const QByteArray& bytes)
{
    // readLimited alone cannot distinguish an unreadable file from a
    // genuine zero-tick trace. A cancellation at zero is a valid result.
    const QFileInfo info(path);
    QFile file(path);
    return !linked(info) && info.isFile() && info.size() == bytes.size() &&
           file.open(QIODevice::ReadOnly) && file.read(bytes.size()+1) == bytes &&
           file.error() == QFileDevice::NoError;
}

bool publish(const QString& path, const QByteArray& bytes, QString& error)
{
    if (!plainPath(QFileInfo(path).absolutePath()) || QFileInfo::exists(path) || linked(QFileInfo(path)))
        return fail(error,"Existing application run file");
    if (!atomicWrite(path,bytes,error)) return false;
    return matches(path,bytes) || fail(error,"Application run file readback failed");
}

bool identity(const QString& root, bool create, QJsonObject& ids, QString& error)
{
    const auto file = root + "/identity.json";
    QLockFile lock(root + "/identity.lock");
    if (create && !QFileInfo::exists(file)) {
        if (!lock.tryLock(0)) return fail(error,"Application run directory is busy");
        if (!QFileInfo::exists(file)) {
            // Never silently reassign existing runs to new identities.
            if (QDir(root).entryList(QDir::AllEntries | QDir::Hidden | QDir::System |
                                     QDir::NoDotAndDotDot) != QStringList{"identity.lock"})
                return fail(error,"Missing application run identities");
            if (!publish(file,compact({{"version",1},{"owner",newId()},{"machine",newId()}}),error))
                return false;
        }
    }
    const auto bytes = readLimited(file,1024);
    ids = QJsonDocument::fromJson(bytes).object();
    return (ids.size() == 3 && ids.value("version").toInt() == 1 && compact(ids) == bytes &&
            designer::validId(ids.value("owner").toString()) &&
            designer::validId(ids.value("machine").toString())) ||
           fail(error,"Invalid application run identities");
}

bool hasAmplitude(const QByteArray& xml, double amplitude)
{
    if (xml.isEmpty() || xml.size() > maxXml || xml.contains('\0')) return false;
    const auto generator = xml.indexOf("<PGenerator Class=\"NPGenerator\">");
    const auto field = xml.indexOf("<Amplitude ");
    const auto start = xml.indexOf('>',field);
    const auto end = xml.indexOf("</Amplitude>",start);
    if (generator < 0 || field < generator || xml.count("<Amplitude ") != 1 ||
        start < field || end <= start || xml.indexOf("</PGenerator>",generator) <= end)
        return false;
    bool ok = false;
    return xml.mid(start+1,end-start-1).toDouble(&ok) == amplitude && ok;
}

QByteArray inputs(const QJsonObject& source, const QString& version,
                  const QByteArray& model, const QByteArray& parameters)
{
    const double amplitude = source.value("amplitude").toDouble();
    if (!designer::validSource(source) || version.trimmed().isEmpty() || version.size() > 512 ||
        !hasAmplitude(model,amplitude) || !hasAmplitude(parameters,amplitude) ||
        digest(model + '\0' + parameters) != source.value("modelSha256").toString()) return {};
    const auto file = [](const QString& name, const QByteArray& bytes) {
        return QJsonObject{{"path",name},{"bytes",int(bytes.size())},{"sha256",digest(bytes)}};
    };
    const QJsonArray files{file("Model_00.xml",model),file("Parameters_00.xml",parameters)};
    return compact({{"version",1},{"applicationVersion",version},{"source",source},{"files",files},
                    {"experiment","project:variant:Fig5"},{"channelIndex",0},{"reset",true},
                    {"frequencyHz",8000},{"targetTicks",ticks},{"startTimeSeconds",0},
                    {"generator",QJsonObject{{"frequencyHz",5},{"delaySeconds",0.1},
                                             {"pulseSeconds",0.001},{"amplitude",amplitude}}}});
}

ExperimentRecord request(const QJsonObject& source, Interface origin, const QJsonObject& ids,
                         const QString& id, const QString& engine, const QByteArray& snapshot,
                         ExperimentMode mode)
{
    ExperimentRecord item;
    item.run = {id.toULongLong(),ids.value("owner").toString().toULongLong(),
                {designer::sourceId(source,"project"),designer::sourceId(source,"revision")},
                {ids.value("machine").toString().toULongLong(),source.value("id").toString().toULongLong()},
                origin,Execution::Application,mode,{}};
    item.initial.experiment = "project:variant:Fig5";
    item.initial.engineSha256 = engine;
    item.initial.snapshotSha256 = digest(snapshot);
    item.initial.source = source;
    item.channels = {{designer::sourceId(source,"channel"),8000,{},ticks}};
    if (mode == ExperimentMode::Interactive)
        item.channels.front().controls = {{"PGenerator","Amplitude","1"}};
    return item;
}

QByteArray encode(const ExperimentRecord& record)
{
    QByteArray bytes;
    if (writeRecord(record,bytes) != RecordError::None || bytes.size() > 65536) return {};
    return bytes;
}

bool checkSnapshot(const QString& dir, const ExperimentRecord& item, QByteArray& descriptor, QString& error)
{
    const auto id = QFileInfo(dir).fileName();
    const auto snapshot = dir + "/snapshot";
    if (!designer::validId(id) || !plainPath(snapshot) ||
        QDir(snapshot).entryList(QDir::AllEntries | QDir::Hidden | QDir::System |
                                 QDir::NoDotAndDotDot).size() != 2)
        return fail(error,"Invalid application snapshot directory");
    descriptor = readLimited(dir + "/inputs.json",65536);
    const auto version = QJsonDocument::fromJson(descriptor).object().value("applicationVersion").toString();
    const auto& source = item.initial.source;
    if (descriptor.isEmpty() || digest(descriptor) != item.initial.snapshotSha256 || descriptor != inputs(source,version,
            readLimited(snapshot + "/Model_00.xml",maxXml),readLimited(snapshot + "/Parameters_00.xml",maxXml)))
        return fail(error,"Application inputs changed");
    return true;
}

bool checkRequest(const QString& dir, const ExperimentRecord& item, QString& error)
{
    const auto id = QFileInfo(dir).fileName();
    QByteArray descriptor;
    QJsonObject ids;
    if (!checkSnapshot(dir,item,descriptor,error) ||
        !identity(QFileInfo(dir).absolutePath(),false,ids,error)) return false;
    const auto& source = item.initial.source;
    const auto bytes = encode(request(source,item.run.initiatedBy,ids,id,item.initial.engineSha256,descriptor,
                                      item.run.mode));
    return (!bytes.isEmpty() && bytes == encode(item) && matches(dir + "/request.json",bytes)) ||
           fail(error,"Application request changed");
}

QByteArray scheduleBytes(const Fig5Schedule& schedule)
{
    return QJsonDocument(encodeSchedule(schedule)).toJson(QJsonDocument::Compact);
}

bool submitted(const ExperimentRecord& request, const Fig5Journal& journal,
               Fig5Schedule& schedule, QString& error)
{
    auto initial = journal.record();
    initial.changes.clear();
    if (encode(initial) != encode(request))
        return fail(error,"Application journal belongs to another request");
    for (std::size_t n = 0; n < journal.commandCount(); ++n)
        schedule.push_back(*journal.submitted(n));
    return true;
}

// Retain the client UUIDs in submission order, paired by position with
// the numerical commands. The applied journal instead uses model order.
QByteArray approvalBytes(const ExperimentRecord& request, const Fig5Schedule& schedule,
                         const QJsonArray& commands)
{
    return compact({{"version",1},{"runId",QString::number(request.run.runId)},
                    {"requestSha256",digest(encode(request))},{"schedule",encodeSchedule(schedule)},
                    {"commands",commands}});
}

QByteArray bindingBytes(const ExperimentRecord& request, const QByteArray& approval,
                        const QByteArray& receipt)
{
    QJsonObject binding{{"version",1},{"runId",QString::number(request.run.runId)},
                        {"requestSha256",digest(encode(request))},{"receiptSha256",digest(receipt)}};
    if (!approval.isEmpty()) binding.insert("approvedSha256",digest(approval));
    return compact(binding);
}

bool approvalMatches(const QString& dir, const QByteArray& approval)
{
    const auto path = dir + "/approved.json";
    if (approval.isEmpty()) return !linked(QFileInfo(path)) && !QFileInfo::exists(path);
    return matches(path,approval);
}

bool readApproval(const QString& dir, const ExperimentRecord& initial,
                  QByteArray& approval, Fig5Schedule& list, QString& error)
{
    if (initial.run.mode == ExperimentMode::Fixed)
        return approvalMatches(dir,{}) || fail(error,"Unexpected approval in a fixed application run");
    approval = readLimited(dir + "/approved.json",65536);
    const auto object = QJsonDocument::fromJson(approval).object();
    const auto commands = object.value("commands").toArray();
    const auto rows = object.value("schedule").toArray();
    if (commands.size() != rows.size() || commands.size() > int(Fig5Journal::capacity))
        return fail(error,"Incorrect application command count");
    QSet<QString> ids{initial.initial.source.value("command").toString()};
    for (const auto& uuid : commands) {
        if (!designer::validUuid(uuid) || ids.contains(uuid.toString()))
            return fail(error,"Invalid or duplicate application command UUID");
        ids.insert(uuid.toString());
    }
    if (!decodeSchedule(initial,rows,list,error)) return false;
    return approval == approvalBytes(initial,list,commands) || fail(error,"Invalid application approval");
}

bool checkOutput(const ExperimentRecord& item, const QByteArray& trace, const Fig5Schedule* expected,
                 Id uncertain, QString& error, const ExperimentRecord* original = nullptr,
                 const QByteArray& replayPlan = {})
{
    if (!item.result || item.run.replayOf.has_value() != (original != nullptr) ||
        (item.run.mode == ExperimentMode::Interactive) != (expected != nullptr))
        return fail(error,"Application mode or approved schedule mismatch");
    const int count = int(trace.size()/rowBytes);
    const auto outcome = item.result->outcome;
    if (trace.size() % rowBytes || trace.size() > rowBytes*ticks ||
        item.result->channels.front().completedTicks != quint64(count) ||
        (outcome == Outcome::Completed && count != ticks) ||
        (outcome == Outcome::Cancelled && count == ticks))
        return fail(error,"Invalid application trace length");
    if (original) {
        if (!matchReplaySchedule(*original,item,replayPlan,error)) return false;
    } else if (expected && !matchSchedule(item,*expected,error)) return false;
    if (uncertain) {
        // A failed boundary may have applied a prefix of the writes at this
        // tick. Only the next write, in stable execution order, can be in doubt.
        if (!expected || outcome != Outcome::Failed || item.changes.size() >= expected->size())
            return fail(error,"Unexpected unconfirmed application command");
        auto ordered = *expected;
        std::stable_sort(ordered.begin(),ordered.end(),[](const auto& a, const auto& b){ return a.tick < b.tick; });
        const auto& next = ordered[item.changes.size()];
        if (next.tick != quint64(count) || next.commandId != uncertain)
            return fail(error,"Unconfirmed application command outside failed boundary");
    }
    const auto pulse = Fig5PulseTrace::from(stimulusFor(item).amplitude,item,error);
    if (!pulse) return false;
    double previous = 0;
    for (int i = 0; i < count; ++i) {
        double spike = 0;
        for (int col = 0; col < 9; ++col) {
            const auto bits = qFromLittleEndian<quint64>(trace.constData()+i*rowBytes+col*8);
            double value;
            std::memcpy(&value,&bits,sizeof(value));
            if (!std::isfinite(value) || (col == 0 && value != previous) ||
                (col == 1 && std::abs(value - (i+1)/8000.) > 1e-12))
                return fail(error,"Invalid application time or signal at tick " + QString::number(i));
            if (col == 1) previous = value;
            // NArticleNeuron assigns Output[1] directly from the sign of
            // Output[2] (cell.first). Both receivers use this representation.
            if (col == 3 || col == 6) spike = value;
            if ((col == 4 || col == 7) && spike != (value >= 0. ? 1. : 0.))
                return fail(error,"Inconsistent neuron output at tick " + QString::number(i));
            if (col == 8 && !pulse->check(i,value,error)) return false;
        }
    }
    return true;
}

QByteArray manifest(const ExperimentRecord& item, const QByteArray& trace, const ExperimentRecord& applied,
                    const QByteArray& schedule, Id uncertain, Outcome outcome, const QString& diagnostic,
                    const ApplicationReplayResult* replay = nullptr, const QByteArray& approval = {})
{
    const QJsonArray columns{"t0","t1","CSNM.Output[0]","CSNM.Output[1]","CSNM.Output[2]",
                             "IaF.Output[0]","IaF.Output[1]","IaF.Output[2]","PGenerator.Output"};
    QJsonObject metadata{{"version",1},{"runId",QString::number(item.run.runId)},
                    {"instanceId",QString::number(item.run.instance.instanceId)},
                    {"channelId",QString::number(item.channels.at(0).channelId)},
                    {"requestSha256",digest(encode(item))},{"encoding","binary64-le"},
                    {"columns",columns},{"timeUnit","s"},{"potentialUnit","1"},{"frequencyHz",8000},
                    {"ticks",int(trace.size()/rowBytes)},{"bytes",int(trace.size())},
                    {"traceSha256",digest(trace)}};
    if (item.run.mode == ExperimentMode::Interactive || replay) {
        metadata.insert("version",2);
        metadata.insert("scheduleSha256",digest(schedule));
        metadata.insert("journalSha256",digest(encode(applied)));
        metadata.insert("outcome",outcome == Outcome::Completed ? "completed" :
                                  outcome == Outcome::Cancelled ? "cancelled" : "failed");
        metadata.insert("diagnosticSha256",digest(diagnostic.toUtf8()));
        if (uncertain) metadata.insert("unconfirmed",QString::number(uncertain));
    }
    if (replay) {
        metadata.insert("version",3);
        metadata.insert("approvalSha256",digest(approval));
        metadata.insert("matches",replay->matches);
        metadata.insert("firstDifference",replay->firstDifference.message());
    }
    return compact(metadata);
}

struct ReplayContext {
    ExperimentRecord original;
    QByteArray trace, plan, approval;
    Fig5Schedule events;
    QJsonArray stimuli;
};

ExperimentRecord replayRequest(const ExperimentRecord& original, Id run, Id instance, Interface origin)
{
    auto next = original;
    next.result.reset();
    next.changes.clear();
    next.run.replayOf = original.run.runId;
    next.run.runId = run;
    next.run.instance.instanceId = instance;
    next.run.initiatedBy = origin;
    return next;
}

// The original binding also pins the ordered client UUIDs. The replay plan
// is derived from the verified applied journal and has no live commands.
bool planReplay(const QString& primary, const ExperimentRecord& job, ReplayContext& ctx, QString& error)
{
    if (!replaySchedule(ctx.original,job,ctx.events,error,&ctx.plan)) return false;
    auto initial = ctx.original;
    initial.changes.clear();
    initial.result.reset();
    QByteArray signedOff;
    Fig5Schedule list;
    if (!readApproval(primary,initial,signedOff,list,error)) return false;
    const auto receipt = encode(ctx.original);
    const auto binding = bindingBytes(initial,signedOff,receipt);
    if (!matches(primary+"/binding.json",binding) || !matches(primary+"/receipt.json",receipt))
        return fail(error,"Original changed while reading application approvals");
    if (initial.run.mode == ExperimentMode::Interactive) {
        if (!matchSchedule(ctx.original,list,error)) return false;
        const auto ids = QJsonDocument::fromJson(signedOff).object().value("commands").toArray();
        for (std::size_t n = 0; n < list.size(); ++n) {
            const auto& c = list[n];
            if (c.commandId != n+1) return fail(error,"Original command ID differs from submission position");
            ctx.stimuli.append(QJsonObject{{"command",ids.at(int(n))},
                {"actor",c.actor == Actor::Window ? "window" : "browser"},
                {"tick",int(c.tick)},{"amplitude",c.value}});
        }
    }
    ctx.approval = compact({{"version",1},{"runId",QString::number(job.run.runId)},
        {"instanceId",QString::number(job.run.instance.instanceId)},
        {"replayOf",QString::number(ctx.original.run.runId)},{"requestSha256",digest(encode(job))},
        {"originalReceiptSha256",digest(receipt)},{"originalBindingSha256",digest(binding)},
        {"scheduleSha256",digest(ctx.plan)}});
    return true;
}

// Re-establish every link on save and on reopening. Only an original run
// in this store can serve as the source, never the replay's own output.
bool frozenReplay(const QString& dir, const ExperimentRecord& job, const QString& engine,
                  ReplayContext& ctx, QString& error)
{
    const auto root = QFileInfo(dir).absolutePath();
    if (!plainPath(dir) || QFileInfo(root) != QFileInfo(storageRoot()) || !job.run.replayOf ||
        QString::number(job.run.runId) != QFileInfo(dir).fileName() || !approvalMatches(dir,{}))
        return fail(error,"Invalid application replay directory");
    const auto primary = QDir(root).filePath(QString::number(*job.run.replayOf));
    Fig5Schedule accepted;
    if (!ApplicationFiles::verifyArchive(primary,engine,ctx.original,ctx.trace,accepted,error)) return false;
    const auto expected = replayRequest(ctx.original,job.run.runId,job.run.instance.instanceId,job.run.initiatedBy);
    const auto bytes = encode(expected);
    if (bytes.isEmpty() || bytes != encode(job) || !matches(dir+"/request.json",bytes))
        return fail(error,"Application replay request changed");
    QByteArray descriptor;
    if (!checkSnapshot(dir,job,descriptor,error) || !planReplay(primary,job,ctx,error)) return false;
    if (!matches(dir+"/approval.json",ctx.approval))
        return fail(error,"Application replay approval changed");
    return true;
}

QByteArray replayBinding(const QByteArray& approval, const ExperimentRecord& job, const QByteArray& receipt)
{
    return compact({{"version",1},{"runId",QString::number(job.run.runId)},
                    {"approvalSha256",digest(approval)},{"receiptSha256",digest(receipt)}});
}

bool replayManifest(const ReplayContext& ctx, const ExperimentRecord& job,
                    ApplicationReplayResult& result, QByteArray& bytes, QString& error)
{
    const auto& record = result.record;
    const auto* expected = job.run.mode == ExperimentMode::Interactive ? &ctx.events : nullptr;
    if (validateRecord(record) != RecordError::None || !record.result ||
        (record.result->outcome == Outcome::Completed && !record.result->diagnostic.isEmpty()))
        return fail(error,"Invalid application replay outcome");
    if (!checkOutput(record,result.trace,expected,result.unconfirmed,error,&ctx.original,ctx.plan)) return false;
    const auto& end = *record.result;
    result.matches = end.outcome == Outcome::Completed &&
                     compareFig5Replay(ctx.original,ctx.trace,record,result.trace,result.firstDifference);
    auto applied = record;
    applied.result.reset();
    bytes = manifest(job,result.trace,applied,ctx.plan,result.unconfirmed,end.outcome,end.diagnostic,
                     &result,ctx.approval);
    return true;
}
} // namespace

ApplicationFiles::ApplicationFiles(QByteArray model, QByteArray parameters)
    : model_(std::move(model)), parameters_(std::move(parameters)) {}

QString ApplicationFiles::runId() const
{
    return directory_.isEmpty() ? QString() : QString::number(request_.run.runId);
}

bool ApplicationFiles::inspectOriginal(const QString& originalRunId, ExperimentRecord& record,
                                       QString& receiptSha256, QString& error)
{
    const auto root = storageRoot();
    if (!designer::validId(originalRunId) || !plainPath(root))
        return fail(error,"Invalid original application ID or storage");
    const auto primary = QDir(root).filePath(originalRunId);
    ExperimentRecord item;
    QByteArray data;
    Fig5Schedule accepted;
    if (!verifyArchive(primary,fileDigest(QCoreApplication::applicationFilePath()),item,data,accepted,error))
        return false;
    receiptSha256 = digest(encode(item));
    record = std::move(item);
    return true;
}

bool ApplicationFiles::beginReplay(const QString& originalRunId, const QString& originalReceiptSha256,
                                   const QString& instanceId, Interface initiatedBy,
                                   const QString& projectDir, QString& error, const QString& startCommand)
{
    error.clear();
    const auto root = storageRoot();
    const auto project = QDir::cleanPath(QDir::fromNativeSeparators(projectDir));
    if (!directory_.isEmpty() || !designer::validId(originalRunId) ||
        !designer::validDigest(originalReceiptSha256) || !designer::validId(instanceId) ||
        !QFileInfo(project).isDir() || !plainPath(project,root) || !plainPath(root,project))
        return fail(error,"Invalid original selection, instance or replay storage");
    const auto primary = QDir(root).filePath(originalRunId);
    const auto engine = fileDigest(QCoreApplication::applicationFilePath());
    ReplayContext ctx;
    Fig5Schedule accepted;
    if (!verifyArchive(primary,engine,ctx.original,ctx.trace,accepted,error)) return false;
    if (digest(encode(ctx.original)) != originalReceiptSha256)
        return fail(error,"Original application receipt changed after review");
    // The historical PID, UUIDs, revision and dirty flag describe the
    // archived input. The current live project is checked byte for byte.
    const auto descriptor = readLimited(primary+"/inputs.json",65536);
    if (digest(descriptor) != ctx.original.initial.snapshotSha256 ||
        !matches(primary+"/snapshot/Model_00.xml",model_) ||
        !matches(primary+"/snapshot/Parameters_00.xml",parameters_))
        return fail(error,"Open Designer model or parameters differ from the original application snapshot");
    const auto id = newId();
    const auto job = replayRequest(ctx.original,id.toULongLong(),instanceId.toULongLong(),initiatedBy);
    if (!planReplay(primary,job,ctx,error)) return false;
    for (const auto& entry : ctx.stimuli)
        if (entry.toObject().value("command") == startCommand) return fail(error,"command_conflict");
    const auto dir = QDir(root).filePath(id);
    if (!QDir(root).mkdir(id) || !QDir(dir).mkdir("snapshot"))
        return fail(error,"Cannot reserve a new application replay directory");
    if (!publish(dir+"/snapshot/Model_00.xml",model_,error) ||
        !publish(dir+"/snapshot/Parameters_00.xml",parameters_,error) ||
        !publish(dir+"/inputs.json",descriptor,error) || !publish(dir+"/approval.json",ctx.approval,error) ||
        !publish(dir+"/request.json",encode(job),error)) return false;
    ReplayContext reread;
    if (!frozenReplay(dir,job,engine,reread,error)) return false;
    if (reread.approval != ctx.approval) return fail(error,"Original changed during replay preparation");
    original_ = std::move(ctx.original);
    originalStimuli_ = ctx.stimuli;
    request_ = job;
    approval_ = ctx.approval;
    directory_ = dir;
    project_ = project;
    return true;
}

bool ApplicationFiles::begin(const QJsonObject& source, Interface initiatedBy,
                             const QString& projectDir, QString& error, ExperimentMode mode)
{
    error.clear();
    if (!directory_.isEmpty() || source.value("pid") != QString::number(QCoreApplication::applicationPid()))
        return fail(error,"Invalid application run owner");
    const auto descriptor = inputs(source,QCoreApplication::applicationVersion(),model_,parameters_);
    if (descriptor.isEmpty()) return fail(error,"Invalid live Fig5 snapshot");
    const auto root = storageRoot();
    const auto project = QDir::cleanPath(QDir::fromNativeSeparators(projectDir));
    if (!QFileInfo(project).isDir() || !plainPath(project,root) || !plainPath(root,project) ||
        !QDir().mkpath(root) || !plainPath(root,project))
        return fail(error,"Application runs need a separate local directory outside the project");
    QJsonObject ids;
    if (!identity(root,true,ids,error)) return false;
    // A single immutable executable runs all sessions in this process.
    static const QString engine = fileDigest(QCoreApplication::applicationFilePath());
    const auto id = newId();
    const auto item = request(source,initiatedBy,ids,id,engine,descriptor,mode);
    const auto bytes = encode(item);
    ExperimentRecord reread;
    if (bytes.isEmpty() || readRecord(bytes,reread) != RecordError::None ||
        !designer::sameSource(source,reread.initial.source))
        return fail(error,"Cannot encode application request");
    const auto dir = QDir(root).filePath(id);
    if (!QDir(root).mkdir(id) || !QDir(dir).mkdir("snapshot"))
        return fail(error,"Cannot reserve application run directory");
    if (!publish(dir + "/snapshot/Model_00.xml",model_,error) ||
        !publish(dir + "/snapshot/Parameters_00.xml",parameters_,error) ||
        !publish(dir + "/inputs.json",descriptor,error) ||
        !publish(dir + "/request.json",bytes,error) ||
        !checkRequest(dir,item,error)) return false;
    if (mode == ExperimentMode::Interactive) {
        const auto empty = approvalBytes(item,{},{});
        if (!publish(dir + "/approved.json",empty,error)) return false;
        approval_ = empty;
    }
    request_ = item;
    directory_ = dir;
    project_ = project;
    return true;
}

bool ApplicationFiles::saveSchedule(const Fig5Journal& journal, const QString& uuid, QString& error)
{
    error.clear();
    if (request_.run.replayOf || approval_.isEmpty() || approvalFailed_ || !artifact_.isEmpty() || journal.closed() ||
        !journal.commandCount() || !designer::validUuid(uuid))
        return fail(error,"No active interactive application command");
    Fig5Schedule list;
    if (!submitted(request_,journal,list,error)) return false;
    const auto previous = std::size_t(commands_.size());
    const bool repeat = list.size() == previous;
    if (repeat ? commands_.last().toString() != uuid
               : list.size() != previous + 1 || commands_.contains(uuid) ||
                 uuid == request_.initial.source.value("command").toString())
        return fail(error,"Incorrect application command UUID or submission count");
    const Fig5Schedule prefix(list.begin(),list.begin()+previous);
    if (approvalBytes(request_,prefix,commands_) != approval_)
        return fail(error,"Application command prefix changed");

    // Never repair a changed or missing approval from the live journal. If
    // durability is uncertain, no subsequent finish may endorse this session.
    approvalFailed_ = true;
    if (!plainPath(directory_,project_) || !approvalMatches(directory_,approval_))
        return fail(error,"Stored application approval changed");
    if (!checkRequest(directory_,request_,error)) return false;
    if (!repeat) {
        auto ids = commands_;
        ids.append(uuid);
        const auto next = approvalBytes(request_,list,ids);
        if (!atomicWrite(directory_ + "/approved.json",next,error)) return false;
        if (!approvalMatches(directory_,next)) return fail(error,"Application approval readback failed");
        commands_ = ids;
        approval_ = next;
    }
    approvalFailed_ = false;
    return true;
}

bool ApplicationFiles::preparationFailed(QString& error)
{
    if ((request_.run.mode != ExperimentMode::Interactive && !original_) || directory_.isEmpty())
        return fail(error,"No interactive preparation in progress");
    const double level = stimulusFor(request_).amplitude;
    auto empty = original_ ? Fig5Journal::beginReplay(*original_,request_,level,error)
                           : Fig5Journal::begin(request_,level,error);
    if (!empty) return false;
    empty->cancel();
    return finish(Outcome::Failed,{},QStringLiteral("calculation_failed"),error,&*empty);
}

bool ApplicationFiles::finish(Outcome outcome, const QByteArray& trace, const QString& diagnostic,
                              QString& error, const Fig5Journal* journal)
{
    error.clear();
    if (directory_.isEmpty() || !artifact_.isEmpty() || approvalFailed_ || !plainPath(directory_,project_))
        return fail(error,"No active application run");
    if (original_) {
        if (!journal) return fail(error,"Missing replay journal");
        return finishReplay(outcome,trace,diagnostic,error,*journal);
    }
    if ((request_.run.mode == ExperimentMode::Interactive) != (journal != nullptr))
        return fail(error,"Application mode or journal mismatch");
    const auto count = quint64(trace.size()/rowBytes);
    auto completed = request_;
    Fig5Schedule accepted;
    if (journal) {
        if (journal->completedTicks() != count ||
            (outcome != Outcome::Failed && (journal->failed() || !journal->closed())))
            return fail(error,"Application journal outcome or length differs from trace");
        if (!submitted(request_,*journal,accepted,error)) return false;
        if (approvalBytes(request_,accepted,commands_) != approval_)
            return fail(error,"Application schedule was not approved");
        completed.changes = journal->record().changes;
    }
    const auto* expected = journal ? &accepted : nullptr;
    const auto schedule = journal ? scheduleBytes(accepted) : QByteArray{};
    const auto uncertain = journal ? journal->unconfirmed() : Id{0};
    const auto metadata = manifest(request_,trace,completed,schedule,uncertain,outcome,diagnostic);
    completed.result = RunResult{request_.run.runId,outcome,
        {{request_.channels.front().channelId,count}},digest(metadata),diagnostic};
    const auto receipt = encode(completed);
    if (receipt.isEmpty()) return fail(error,"Invalid application outcome or diagnostic");
    const auto pin = digest(receipt);
    if (!checkOutput(completed,trace,expected,uncertain,error)) return false;
    if (!checkRequest(directory_,request_,error)) return false;
    if (!approvalMatches(directory_,approval_)) return fail(error,"Stored application approval changed");
    const auto binding = bindingBytes(request_,approval_,receipt);
    const auto anchor = directory_ + "/binding.json";
    const auto output = directory_ + "/output";
    const auto terminal = directory_ + "/receipt.json";
    if (QFileInfo::exists(terminal) || linked(QFileInfo(terminal)) ||
        QFileInfo::exists(anchor) || linked(QFileInfo(anchor)) || !QDir(directory_).mkdir("output"))
        return fail(error,"Application result already reserved or unavailable");
    // The receipt is the only commit point. If interrupted before then,
    // partial output can never be accepted as a completed run.
    if ((journal && !publish(output + "/schedule.json",schedule,error)) ||
        !publish(output + "/trace.bin",trace,error) ||
        !publish(output + "/manifest.json",metadata,error) ||
        !checkRequest(directory_,request_,error) || !publish(anchor,binding,error)) return false;
    if (!approvalMatches(directory_,approval_)) return fail(error,"Stored application approval changed");
    if (!publish(terminal,receipt,error)) return false;
    ExperimentRecord verified;
    QByteArray stored;
    if (!verify(directory_,verified,stored,error,expected)) return false;
    if (encode(verified) != receipt || trace != stored || !matches(anchor,binding) ||
        !approvalMatches(directory_,approval_))
        return fail(error,"Application result changed during publication");
    artifact_ = completed.result->artifactSha256;
    receiptSha_ = pin;
    return true;
}

bool ApplicationFiles::finishReplay(Outcome outcome, const QByteArray& trace, const QString& diagnostic,
                                    QString& error, const Fig5Journal& journal)
{
    const auto engine = fileDigest(QCoreApplication::applicationFilePath());
    ReplayContext ctx;
    if (!frozenReplay(directory_,request_,engine,ctx,error)) return false;
    if (ctx.approval != approval_ || encode(ctx.original) != encode(*original_))
        return fail(error,"Original changed during application replay");
    auto job = journal.record();
    job.changes.clear();
    if (encode(job) != encode(request_) || journal.completedTicks() != quint64(trace.size()/rowBytes) ||
        (outcome != Outcome::Failed && (journal.failed() || !journal.closed())) ||
        journal.commandCount() != ctx.events.size())
        return fail(error,"Wrong or incomplete application replay journal");
    // On cancellation, future commands are not in record.changes. Check
    // those pending commands too before committing a partial result.
    for (std::size_t n = 0; n < ctx.events.size(); ++n) {
        const auto& c = ctx.events[n];
        const auto* event = journal.submitted(n);
        if (!event || event->actor != Actor::Replay || !fig5AmplitudeControl(event->target) ||
            event->commandId != c.commandId || event->runId != c.runId ||
            event->channelId != c.channelId || event->tick != c.tick || event->value != c.value)
            return fail(error,"Application replay plan differs from the original");
    }

    ApplicationReplayResult observed;
    observed.record = journal.record();
    observed.trace = trace;
    observed.unconfirmed = journal.unconfirmed();
    // Validate the complete record before deriving its manifest digest.
    // The placeholder is replaced before serializing the actual receipt.
    observed.record.result = RunResult{request_.run.runId,outcome,
        {{request_.channels.front().channelId,journal.completedTicks()}},QString(64,'0'),diagnostic};
    QByteArray metadata;
    if (!replayManifest(ctx,request_,observed,metadata,error)) return false;
    observed.record.result->artifactSha256 = digest(metadata);
    const auto receipt = encode(observed.record);
    if (receipt.isEmpty()) return fail(error,"Invalid application replay receipt");
    const auto pin = digest(receipt);
    const auto output = directory_+"/output";
    const auto terminal = directory_+"/receipt.json";
    const auto anchor = directory_+"/binding.json";
    if (QFileInfo::exists(terminal) || linked(QFileInfo(terminal)) ||
        QFileInfo::exists(anchor) || linked(QFileInfo(anchor)) || !QDir(directory_).mkdir("output"))
        return fail(error,"Application replay result already reserved or unavailable");
    if (!publish(output+"/schedule.json",ctx.plan,error) ||
        !publish(output+"/trace.bin",trace,error) ||
        !publish(output+"/manifest.json",metadata,error) ||
        !publish(anchor,replayBinding(approval_,request_,receipt),error)) return false;
    ReplayContext frozen;
    if (!frozenReplay(directory_,request_,engine,frozen,error)) return false;
    if (frozen.approval != approval_) return fail(error,"Application replay changed before publication");
    if (!publish(terminal,receipt,error)) return false;
    ApplicationReplayResult stored;
    if (!verifyReplay(directory_,engine,stored,error)) return false;
    if (encode(stored.record) != receipt || stored.trace != trace)
        return fail(error,"Application replay result changed during publication");
    artifact_ = stored.record.result->artifactSha256;
    receiptSha_ = pin;
    replayResult_ = std::move(stored);
    return true;
}

bool ApplicationFiles::verify(const QString& directory, ExperimentRecord& record,
                              QByteArray& trace, QString& error, const Fig5Schedule* expected,
                              Id* unconfirmed)
{
    error.clear();
    const auto dir = QDir::cleanPath(QDir::fromNativeSeparators(directory));
    const auto output = dir + "/output";
    if (!plainPath(output) || QDir(output).entryList(QDir::AllEntries | QDir::Hidden |
                                                   QDir::System | QDir::NoDotAndDotDot).size() != (expected ? 3 : 2))
        return fail(error,"Invalid application output directory");
    const auto bytes = readLimited(dir + "/receipt.json",65536);
    ExperimentRecord item;
    if (readRecord(bytes,item) != RecordError::None || !item.result || encode(item) != bytes)
        return fail(error,"Missing or invalid application receipt");
    auto applied = item;
    applied.result.reset();
    auto initial = applied;
    initial.changes.clear();
    if (!checkRequest(dir,initial,error)) return false;
    const auto file = output + "/trace.bin";
    const auto data = readLimited(file,ticks*rowBytes);
    if (!matches(file,data)) return fail(error,"Incomplete application trace");
    const auto manifestFile = output + "/manifest.json";
    const auto uncertain = readObject(manifestFile).value("unconfirmed").toString().toULongLong();
    if (!checkOutput(item,data,expected,uncertain,error)) return false;
    const auto schedule = expected ? scheduleBytes(*expected) : QByteArray{};
    if (expected && !matches(output + "/schedule.json",schedule))
        return fail(error,"Application schedule differs from approved commands");
    const auto metadata = manifest(initial,data,applied,schedule,uncertain,item.result->outcome,
                                   item.result->diagnostic);
    if (!matches(manifestFile,metadata) || item.result->artifactSha256 != digest(metadata))
        return fail(error,"Application result manifest mismatch");
    if (unconfirmed) *unconfirmed = uncertain;
    record = std::move(item);
    trace = data;
    return true;
}

bool ApplicationFiles::verifyArchive(const QString& directory, const QString& engineSha256,
                                     ExperimentRecord& record, QByteArray& trace,
                                     Fig5Schedule& approved, QString& error)
{
    error.clear();
    const auto dir = QDir::cleanPath(QDir::fromNativeSeparators(directory));
    if (!plainPath(dir)) return fail(error,"Invalid application archive directory");
    const auto requestBytes = readLimited(dir + "/request.json",65536);
    ExperimentRecord initial;
    if (readRecord(requestBytes,initial) != RecordError::None || encode(initial) != requestBytes ||
        initial.result || !initial.changes.empty() || initial.run.execution != Execution::Application ||
        initial.run.replayOf)
        return fail(error,"Invalid original application request");
    if (initial.initial.engineSha256 != engineSha256)
        return fail(error,"Application engine SHA-256 differs from the original");

    QByteArray approval, data;
    Fig5Schedule list;
    if (!readApproval(dir,initial,approval,list,error)) return false;
    ExperimentRecord item;
    const auto* expected = initial.run.mode == ExperimentMode::Interactive ? &list : nullptr;
    if (!verify(dir,item,data,error,expected)) return false;
    if (item.result->outcome != Outcome::Completed)
        return fail(error,"Application replay requires a completed experiment");
    const auto receipt = encode(item);
    auto source = item;
    source.result.reset();
    source.changes.clear();
    if (encode(source) != requestBytes || !approvalMatches(dir,approval) ||
        !matches(dir + "/binding.json",bindingBytes(initial,approval,receipt)) ||
        !matches(dir + "/receipt.json",receipt))
        return fail(error,"Application archive binding mismatch");
    approved.swap(list);
    record = std::move(item);
    trace = data;
    return true;
}

bool ApplicationFiles::verifyReplay(const QString& directory, const QString& engineSha256,
                                    ApplicationReplayResult& result, QString& error)
{
    error.clear();
    const auto dir = QDir::cleanPath(QDir::fromNativeSeparators(directory));
    const auto output = dir+"/output";
    if (!plainPath(output) || QDir(output).entryList(QDir::AllEntries | QDir::Hidden |
                                                   QDir::System | QDir::NoDotAndDotDot).size() != 3)
        return fail(error,"Invalid application replay output directory");
    const auto receipt = readLimited(dir+"/receipt.json",65536);
    ApplicationReplayResult observed;
    if (readRecord(receipt,observed.record) != RecordError::None || !observed.record.result ||
        !observed.record.run.replayOf || encode(observed.record) != receipt)
        return fail(error,"Missing or invalid application replay receipt");
    auto job = observed.record;
    job.result.reset();
    job.changes.clear();
    ReplayContext ctx;
    if (!frozenReplay(dir,job,engineSha256,ctx,error)) return false;
    if (!matches(dir+"/binding.json",replayBinding(ctx.approval,job,receipt)))
        return fail(error,"Application replay binding mismatch");
    if (!matches(output+"/schedule.json",ctx.plan)) return fail(error,"Application replay schedule changed");
    const auto file = output+"/trace.bin";
    observed.trace = readLimited(file,ticks*rowBytes);
    if (!matches(file,observed.trace)) return fail(error,"Incomplete application replay trace");
    const auto path = output+"/manifest.json";
    observed.unconfirmed = readObject(path).value("unconfirmed").toString().toULongLong();
    QByteArray metadata;
    if (!replayManifest(ctx,job,observed,metadata,error)) return false;
    if (digest(metadata) != observed.record.result->artifactSha256 || !matches(path,metadata))
        return fail(error,"Application replay manifest mismatch");
    result = std::move(observed);
    return true;
}

} // namespace NMSDK::portal

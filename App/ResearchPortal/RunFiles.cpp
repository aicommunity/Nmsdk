#include "RunFiles.h"
#include "DesignerSource.h"
#include "Fig5Segments.h"
#include "Fig5Portable.h"
#include "LocalEndpoint.h"

#include <QCoreApplication>
#include <QCryptographicHash>
#include <QDir>
#include <QFile>
#include <QJsonDocument>
#include <QLockFile>
#include <QSaveFile>
#include <QThread>
#include <QUuid>
#include <QtEndian>
#include <algorithm>
#include <cmath>
#include <cstring>
#include <iterator>
#include <utility>

namespace NMSDK::portal {
namespace {
constexpr int tickCount = 3200;
constexpr int width = 9;
constexpr int rowBytes = width * sizeof(double);
static_assert(sizeof(double) == 8);
struct Input {
    const char* name;
    const char* normalizedSha;
    const char* subfolder = nullptr;
    QString path(bool nested) const
    {
        return nested && subfolder ? QString::fromLatin1(subfolder) + '/' + name : QString::fromLatin1(name);
    }
};
// Pilot configuration from Bin. Preserve original bytes, accepting either Git line ending.
const Input inputs[] = {
    {"Interface.xml", "02c12ba466c76c0cd91cd1e73074b1ffeaa3ae9f6b7b4204feda852d5a3daeb2", "View"},
    {"Model_00.xml", "a41e9ee5f19b0098d21891133a9e58e51ff6ed29882f2c07fd512c39a93afbf0", "Data"},
    {"Parameters_00.xml", "6a864bd44bb11fc09742d236416d34c43aacd3950765088ca1b55cc5ece1fbc1", "Data"},
    {"README.md", "83187fc1ef983dbef507c9e434c7792755f4f55c69dde6aae4625a4b22495213"},
    {"project.ini", "8259fda32d15566671c135374a268e6afbe65b67f92f4c1c6023289a76b83ad7"}
};

QJsonArray columns()
{
    return {"t0", "t1", "CSNM.Output[0]", "CSNM.Output[1]", "CSNM.Output[2]",
            "IaF.Output[0]", "IaF.Output[1]", "IaF.Output[2]", "PGenerator.Output"};
}

bool fail(QString& error, const QString& reason)
{
    error = reason;
    return false;
}

bool link(const QFileInfo& info)
{
    return info.isSymbolicLink() || info.isJunction() || info.isShortcut();
}

bool directory(const QString& path)
{
    const QFileInfo info(path);
    return info.isDir() && !link(info);
}

// Only compiled names enter filesystem operations. Check every level with its
// on-disk spelling, including on case-insensitive Windows volumes.
bool exactEntries(const QString& path, const QStringList& expected)
{
    if (!directory(path)) return false;
    const auto entries = QDir(path).entryList(QDir::AllEntries | QDir::Hidden |
                                                QDir::System | QDir::NoDotAndDotDot);
    if (entries.size() != expected.size()) return false;
    for (const auto& name : expected)
        if (!entries.contains(name,Qt::CaseSensitive)) return false;
    return true;
}

bool inputTree(const QString& path, bool nested)
{
    if (nested)
        return exactEntries(path,{"Data","View","README.md","project.ini"}) &&
               exactEntries(path + "/Data",{"Model_00.xml","Parameters_00.xml"}) &&
               exactEntries(path + "/View",{"Interface.xml"});
    QStringList names;
    for (const auto& input : inputs) names.append(QString::fromLatin1(input.name));
    return exactEntries(path,names);
}

bool newTree(const QString& path, bool nested)
{
    return QDir().mkdir(path) && (!nested || (QDir(path).mkdir("Data") && QDir(path).mkdir("View")));
}

bool rewriteReferences(QByteArray& ini, bool toNested)
{
    for (const auto& input : inputs) {
        if (!input.subfolder) continue;
        const auto flat = QByteArray(">") + input.name + "</";
        const auto nested = QByteArray(">") + input.path(true).toLatin1() + "</";
        const auto& from = toNested ? flat : nested;
        if (ini.count(from) != 1) return false;
        ini.replace(from,toNested ? nested : flat);
    }
    return true;
}

bool copyInputs(const QString& src, const QString& dest, QByteArray& manifest, QString& error,
                bool strict, const QJsonObject& source)
{
    if (!directory(src)) return fail(error, "Missing input folder");
    const bool segments = source.contains("ns");
    const bool nested = segments && source.value("layout") == "nested";
    if (nested && !strict) return fail(error, "Nested inputs require a verified transfer");
    if (strict && !inputTree(src,nested)) return fail(error, "Unexpected input set");
    if (!dest.isEmpty() && !newTree(dest,nested)) return fail(error, "Cannot create isolated directory");
    QJsonArray files;
    for (const auto& input : inputs) {
        const auto name = QString::fromLatin1(input.name);
        const auto path = input.path(nested);
        auto bytes = readLimited(src + "/" + path, 1024 * 1024);
        // The portable snapshot has LF on both systems. Do not silently
        // normalize a changed snapshot or working copy on subsequent reads.
        if (segments) {
            if (!strict) bytes.replace("\r\n","\n");
            if (bytes.contains('\r')) return fail(error,"Noncanonical line ending in " + name);
        }
        auto base = bytes;
        // Undo only the approved edits before comparing with the original fixture.
        if (nested && name == "project.ini" && !rewriteReferences(base,false))
            return fail(error,"Incorrect nested Fig5 references");
        const bool model = name == "Model_00.xml" || name == "Parameters_00.xml";
        if (segments && model) {
            const auto ns = source.value("ns").toInt();
            if (!(strict ? replaceFig5SomaCount(base,ns,1) : replaceFig5SomaCount(bytes,1,ns)))
                return fail(error,"Incorrect Fig5 CSNM.Ns in " + name);
        } else if (!source.isEmpty() && model) {
            const QByteArray prefix = "<Amplitude Type=\"d\" PType=\"257\" IoType=\"17\">";
            const auto original = prefix + "1</Amplitude>";
            const auto value = QByteArray::number(source.value("amplitude").toDouble(),'g',17);
            const auto selected = prefix + value + "</Amplitude>";
            if (bytes.count(strict ? selected : original) != 1)
                return fail(error,"Incorrect Fig5 amplitude in " + name);
            if (strict) base.replace(selected,original);
            else bytes.replace(original,selected);
        }
        if (bytes.isEmpty() || digest(base.replace("\r\n","\n")) != input.normalizedSha)
            return fail(error, "Unrecognized Fig5 input: " + name);
        files.append(QJsonObject{{"path", path}, {"bytes", int(bytes.size())}, {"sha256", digest(bytes)}});
        if (!dest.isEmpty() && !atomicWrite(dest + "/" + path, bytes, error)) return false;
    }
    QJsonObject descriptor{{"version", nested ? 4 : segments ? 3 : source.isEmpty() ? 1 : 2}, {"files", files}};
    if (!source.isEmpty()) descriptor.insert("source",source);
    manifest = compact(descriptor);
    return true;
}

QJsonObject identity(const ExperimentRecord& job)
{
    return {{"version", 1}, {"runId", QString::number(job.run.runId)},
            {"instanceId", QString::number(job.run.instance.instanceId)},
            {"channelId", QString::number(job.channels.at(0).channelId)}};
}

QByteArray requestBytes(const ExperimentRecord& record)
{
    QByteArray bytes;
    if (writeRecord(record, bytes) != RecordError::None) return {};
    return bytes;
}

QByteArray scheduleBytes(const Fig5Schedule& schedule)
{
    return QJsonDocument(encodeSchedule(schedule)).toJson(QJsonDocument::Compact);
}

Fig5Schedule submissions(const Fig5Journal& journal)
{
    Fig5Schedule schedule;
    for (std::size_t n = 0; n < journal.commandCount(); ++n)
        schedule.push_back(*journal.submitted(n));
    return schedule;
}

QJsonObject resultMetadata(const ExperimentRecord& job, const QByteArray& trace,
                           const ExperimentRecord& applied, const QByteArray& schedule, Id uncertain,
                           Outcome outcome, const QString& diagnostic)
{
    auto m = identity(job);
    if (job.run.mode == ExperimentMode::Interactive || job.run.replayOf) {
        m.insert("version", 2);
        m.insert("scheduleSha256", digest(schedule));
        m.insert("journalSha256", digest(requestBytes(applied)));
        m.insert("outcome", outcome == Outcome::Completed ? "completed" :
                            outcome == Outcome::Cancelled ? "cancelled" : "failed");
        m.insert("diagnosticSha256", digest(diagnostic.toUtf8()));
        if (uncertain) m.insert("unconfirmed", QString::number(uncertain));
    }
    m.insert("requestSha256", digest(requestBytes(job)));
    m.insert("encoding", "binary64-le");
    m.insert("columns", columns());
    m.insert("timeUnit", "s");
    m.insert("potentialUnit", "1");
    m.insert("frequencyHz", 8000);
    m.insert("ticks", int(trace.size()/rowBytes));
    m.insert("bytes", int(trace.size()));
    m.insert("traceSha256", digest(trace));
    return m;
}

QByteArray resultManifest(const ExperimentRecord& job, const QByteArray& trace,
                          const ExperimentRecord& applied, const Fig5Schedule& schedule, Id uncertain,
                          Outcome outcome, const QString& diagnostic)
{
    return compact(resultMetadata(job, trace, applied, scheduleBytes(schedule), uncertain, outcome, diagnostic));
}

template<class Stimulus>
bool traceRows(const QByteArray& trace, QString& error, const Stimulus& stimulus, QJsonArray* samples = nullptr)
{
    if (trace.size() % rowBytes || trace.size() > tickCount * rowBytes)
        return fail(error, "Unexpected trace size");
    for (int i = 0; i < trace.size()/rowBytes; ++i) {
        QJsonArray row;
        for (int c = 0; c < width; ++c) {
            const auto bits = qFromLittleEndian<quint64>(trace.constData() + i*rowBytes + c*8);
            double value;
            std::memcpy(&value, &bits, sizeof(value));
            if (c == width - 1 && !stimulus.check(i, value, error)) return false;
            if (!std::isfinite(value) || (c < 2 && std::abs(value - (i + c)/8000.0) > 1e-12))
                return fail(error, "Invalid time or signal at tick " + QString::number(i));
            if (samples) row.append(value);
        }
        if (samples) samples->append(row);
    }
    return true;
}

bool pilot(const ExperimentRecord& job)
{
    const auto& in = job.initial;
    const bool archive = in.experiment == "neuron:variant:Fig5" && in.source.isEmpty();
    const bool variant = in.experiment == "project:variant:Fig5" && in.publication.isEmpty() &&
                         designer::validSource(in.source);
    if (job.result || !job.changes.empty() || !(archive || variant || validFig5Segments(job)) ||
        job.run.execution != Execution::Background || job.run.replayOf || job.initial.seed ||
        job.channels.size() != 1 || job.channels[0].frequencyHz != 8000 || job.channels[0].targetTicks != tickCount)
        return false;
    const auto& targets = job.channels.front().controls;
    if (job.run.mode == ExperimentMode::Fixed) return targets.empty();
    return job.run.mode == ExperimentMode::Interactive &&
           targets.size() == 1 && fig5AmplitudeControl(targets.front());
}

bool sameInitial(const ExperimentRecord& job, ExperimentRecord actual)
{
    actual.result.reset();
    actual.changes.clear();
    const auto bytes = requestBytes(job);
    return !bytes.isEmpty() && bytes == requestBytes(actual);
}

bool verifyOutput(const ExperimentRecord& job, const ExperimentRecord& record,
                  const QByteArray& trace, const Fig5Schedule& schedule, Id uncertain, QString& error)
{
    if (!sameInitial(job, record) || !record.result)
        return fail(error, "Result belongs to another request");
    if (job.run.mode == ExperimentMode::Fixed) {
        if (!record.changes.empty() || !schedule.empty() || uncertain)
            return fail(error, "Unexpected commands in fixed run");
        return traceRows(trace, error, stimulusFor(job));
    }
    if (record.result->outcome == Outcome::Cancelled &&
        record.result->channels.front().completedTicks == tickCount)
        return fail(error, "Cannot cancel an already completed Fig5 experiment");
    if (!matchSchedule(record, schedule, error)) return false;
    if (uncertain) {
        // Only the first outstanding write on a failed boundary can be ambiguous.
        auto ordered = schedule;
        std::stable_sort(ordered.begin(), ordered.end(), [](const auto& a, const auto& b) { return a.tick < b.tick; });
        const auto n = record.changes.size();
        if (record.result->outcome != Outcome::Failed || ordered.size() <= n ||
            ordered[n].tick != record.result->channels.front().completedTicks || ordered[n].commandId != uncertain)
            return fail(error, "Unconfirmed command is outside the failed boundary");
    }
    const auto stimulus = Fig5PulseTrace::from(stimulusFor(job).amplitude, record, error);
    return stimulus && traceRows(trace, error, *stimulus);
}
} // namespace

bool verifyOriginalFig5(const QString& folder)
{
    QString error;
    QByteArray manifest;
    return copyInputs(folder,{},manifest,error,true,{});
}

QJsonObject portableFig5(const QString& folder)
{
    // Do not enumerate or upload other files in a researcher's working copy.
    if (!directory(folder)) return {};
    QJsonObject files;
    for (const auto& input : inputs) {
        const auto name = QString::fromLatin1(input.name);
        auto data = readLimited(folder + '/' + name, 1024 * 1024);
        data.replace("\r\n","\n");
        if (digest(data) != input.normalizedSha) return {};
        files.insert(name, QString::fromLatin1(data.toBase64()));
    }
    return files;
}

QJsonObject selectedFig5Files(QJsonObject original, int ns, bool nested)
{
    if (ns != 2 && ns != 3) return {};
    for (const auto* key : {"Model_00.xml", "Parameters_00.xml"}) {
        auto xml = QByteArray::fromBase64(original.value(key).toString().toLatin1(),
                                          QByteArray::AbortOnBase64DecodingErrors);
        if (!replaceFig5SomaCount(xml,1,ns)) return {};
        original.insert(key,QString::fromLatin1(xml.toBase64()));
    }
    if (!approvedFig5Files(original,ns)) return {};
    if (!nested) return original;
    auto ini = QByteArray::fromBase64(original.value("project.ini").toString().toLatin1(),
                                      QByteArray::AbortOnBase64DecodingErrors);
    if (!rewriteReferences(ini,true)) return {};
    QJsonObject moved;
    for (const auto& input : inputs) moved.insert(input.path(true),original.value(input.name));
    moved.insert("project.ini",QString::fromLatin1(ini.toBase64()));
    return approvedFig5Files(moved,ns,true) ? moved : QJsonObject{};
}

QJsonObject readFig5Snapshot(const QString& folder, int ns, bool nested)
{
    if (!inputTree(folder,nested)) return {};
    QJsonObject files;
    for (const auto& input : inputs) {
        const auto path = input.path(nested);
        const auto bytes = readLimited(folder + '/' + path, 1024 * 1024);
        if (bytes.isEmpty()) return {};
        files.insert(path,QString::fromLatin1(bytes.toBase64()));
    }
    return approvedFig5Files(files,ns,nested) ? files : QJsonObject{};
}

bool copyOriginalFig5(const QString& source, const QString& destination, QString& error)
{
    // The source may contain old charts and logs. A new copy must contain
    // exactly the five approved files, with identical bytes on readback.
    QByteArray original, written, checked;
    if (!copyInputs(source,{},original,error,false,{})) return fail(error,"invalid_source");
    if (destination.isEmpty() || !copyInputs(source,destination,written,error,false,{}) ||
        !copyInputs(destination,{},checked,error,true,{}) || written!=original || checked!=original)
        return fail(error,"storage_failed");
    return true;
}

QString dispatcherName(const QString& workspace)
{
    auto path = QDir(workspace).canonicalPath();
#ifdef Q_OS_WIN
    path = path.toCaseFolded();
#endif
    return localEndpoint("NeuroModeler-" + digest(path.toUtf8()).left(32));
}

QString digest(const QByteArray& bytes)
{
    return QString::fromLatin1(QCryptographicHash::hash(bytes, QCryptographicHash::Sha256).toHex());
}

QString fileDigest(const QString& path)
{
    QFile file(path);
    QCryptographicHash hash(QCryptographicHash::Sha256);
    if (!file.open(QIODevice::ReadOnly) || !hash.addData(&file) || file.error() != QFileDevice::NoError)
        return {};
    return QString::fromLatin1(hash.result().toHex());
}

QByteArray compact(const QJsonObject& value)
{
    return QJsonDocument(value).toJson(QJsonDocument::Compact);
}

QByteArray readLimited(const QString& path, qint64 limit)
{
    QFileInfo info(path);
    if (link(info) || !info.isFile() || info.size() > limit) return {};
    QFile file(path);
    if (!file.open(QIODevice::ReadOnly)) return {};
    const auto size = file.size();
    if (size > limit) return {};
    const auto bytes = file.read(limit + 1);
    if (bytes.size() != size || file.error() != QFileDevice::NoError) return {};
    return bytes;
}

QJsonObject readObject(const QString& path, qint64 limit)
{
    return QJsonDocument::fromJson(readLimited(path, limit)).object();
}

bool atomicWrite(const QString& path, const QByteArray& bytes, QString& error)
{
    if (link(QFileInfo(path))) return fail(error, "Linked destination");
    for (int attempt = 0; ; ++attempt) {
        QSaveFile file(path);
        file.setDirectWriteFallback(false);
        if (!file.open(QIODevice::WriteOnly) || file.write(bytes) != bytes.size())
            return fail(error, "Cannot write " + QFileInfo(path).fileName() + ": " + file.errorString());
        if (file.commit()) return true;
#ifdef Q_OS_WIN
        // A Qt reader on Windows can temporarily hold the previous file without
        // FILE_SHARE_DELETE. Retry a fresh atomic replacement, never truncate in place.
        if (attempt < 8 && QFileInfo(path).isFile() && !link(QFileInfo(path))) {
            QThread::msleep(5u * (attempt + 1));
            continue;
        }
#endif
        return fail(error, "Cannot commit " + QFileInfo(path).fileName() + ": " + file.errorString());
    }
}

bool createJob(const QString& dir, const QString& source, const QString& engine,
               ExperimentRecord& job, QString& error, const QJsonObject& received)
{
    if (!pilot(job)) return fail(error, "Unsupported job definition");
    job.initial.engineSha256 = fileDigest(engine);
    if (job.initial.engineSha256.isEmpty()) return fail(error, "Cannot read console binary");
    if (!QDir().mkdir(dir) || !QDir(dir).mkdir("output")) return fail(error, "Cannot create run folder");
    QByteArray manifest;
    const auto snapshot = dir + "/snapshot";
    if (received.isEmpty()) {
        if (!copyInputs(source, snapshot, manifest, error, false, job.initial.source)) return false;
    } else {
        const int ns = job.initial.source.value("ns").toInt();
        const bool nested = job.initial.source.value("layout") == "nested";
        if (!validFig5Segments(job) || !approvedFig5Files(received,ns,nested))
            return fail(error,"Invalid Fig5 transfer");
        if (selectedFig5Files(portableFig5(source),ns,nested) != received)
            return fail(error,"Fig5 transfer does not match the approved project");
        if (!newTree(snapshot,nested)) return fail(error,"Cannot create Fig5 snapshot folders");
        // Use the received bytes. Disk names always come from the compiled input list.
        for (const auto& input : inputs) {
            const auto path = input.path(nested);
            const auto bytes = QByteArray::fromBase64(received.value(path).toString().toLatin1(),
                                                       QByteArray::AbortOnBase64DecodingErrors);
            if (bytes.isEmpty() || !atomicWrite(snapshot + '/' + path,bytes,error)) return false;
        }
        if (!copyInputs(snapshot,{},manifest,error,true,job.initial.source) ||
            readFig5Snapshot(snapshot,ns,nested) != received) return fail(error,"Fig5 readback failed");
    }
    job.initial.snapshotSha256 = digest(manifest);
    if (!validFig5Conditions(job, stimulusFor(job).amplitude, error)) return false;
    const auto request = requestBytes(job);
    if (request.isEmpty()) return fail(error, "Invalid experiment request");
    return atomicWrite(dir + "/inputs.json", manifest, error) &&
           atomicWrite(dir + "/request.json", request, error);
}

bool loadJob(const QString& dir, ExperimentRecord& job, QString& error)
{
    const auto bytes = readLimited(dir + "/request.json", 65536);
    ExperimentRecord request;
    if (!directory(dir) || readRecord(bytes, request) != RecordError::None || !pilot(request)
        || bytes != requestBytes(request) || QString::number(request.run.runId) != QFileInfo(dir).fileName())
        return fail(error, "Invalid or foreign request");
    QByteArray manifest;
    if (!copyInputs(dir + "/snapshot", {}, manifest, error, true, request.initial.source)) return false;
    if (manifest != readLimited(dir + "/inputs.json", 65536) || digest(manifest) != request.initial.snapshotSha256)
        return fail(error, "Snapshot mismatch");
    job = std::move(request);
    return true;
}

bool makeWorkingCopy(const QString& dir, const ExperimentRecord& job, const QString& name, QString& error)
{
    const auto uuid = QUuid(name.mid(11));
    if (name != "work" && (uuid.isNull() || name != "validation-" + uuid.toString(QUuid::WithoutBraces)))
        return fail(error, "Unexpected destination");
    QByteArray manifest;
    if (!copyInputs(dir + "/snapshot", dir + "/" + name, manifest, error, true, job.initial.source)) return false;
    return digest(manifest) == job.initial.snapshotSha256 || fail(error, "Input changed before execution");
}

bool readJob(const QString& dir, ExperimentRecord& job, QString& error)
{
    if (!loadJob(dir, job, error)) return false;
    QByteArray manifest;
    if (!copyInputs(dir + "/work", {}, manifest, error, true, job.initial.source)) return false;
    if (digest(manifest) != job.initial.snapshotSha256) return fail(error, "Working copy changed");
    if (fileDigest(QCoreApplication::applicationFilePath()) != job.initial.engineSha256)
        return fail(error, "Console binary changed");
    return true;
}

bool saveControl(const QString& dir, const ExperimentRecord& job, const QString& action,
                 const QString& command, QString& error, const Fig5Schedule* schedule)
{
    if (job.run.replayOf) return fail(error, "A replay does not accept live controls");
    auto obj = identity(job);
    if (job.run.mode == ExperimentMode::Interactive) {
        if (!schedule || schedule->size() > Fig5Journal::capacity || command.isEmpty() || (action != "run" && action != "pause" && action != "cancel"))
            return fail(error, "Missing interactive control");
        const auto array = encodeSchedule(*schedule);
        Fig5Schedule checked;
        if (!decodeSchedule(job, array, checked, error)) return false;
        obj.insert("version", 2);
        obj.insert("requestSha256", digest(requestBytes(job)));
        obj.insert("schedule", array);
    } else if (schedule) return fail(error, "Fixed run cannot take scheduled commands");
    obj.insert("action", action);
    obj.insert("command", command);
    const auto bytes = compact(obj);
    if (bytes.size() > 65536) return fail(error, "Control exceeds worker limit");
    return atomicWrite(dir + "/control.json", bytes, error);
}

static QByteArray controlBytes(const QString& dir)
{
    const auto path = dir + "/control.json";
    auto bytes = readLimited(path, 65536);
#ifdef Q_OS_WIN
    // An overlapping lock can also deny a reader access to the previous
    // complete file during replacement. Hold the model at this boundary.
    // Retry only unreadable bytes, never reuse the previous action. Any
    // readable invalid command still fails validation immediately.
    for (unsigned attempt = 1; bytes.isEmpty() && attempt <= 8; ++attempt) {
        const QFileInfo info(path);
        if (!info.isFile() || link(info) || info.size() <= 0 || info.size() > 65536) break;
        QThread::msleep(5u * attempt);
        bytes = readLimited(path, 65536);
    }
#endif
    return bytes;
}

QString requestedAction(const QString& dir, const ExperimentRecord& job, QString& error, Fig5Schedule* schedule)
{
    if (job.run.replayOf) {
        error = "A replay does not accept live controls";
        return {};
    }
    const auto bytes = controlBytes(dir);
    auto obj = QJsonDocument::fromJson(bytes).object();
    const auto invalid = [&]() -> QString {
        error = "Missing or invalid control record";
        return {};
    };
    QJsonArray rows;
    auto expected = identity(job);
    if (job.run.mode == ExperimentMode::Interactive) {
        if (!schedule || bytes != compact(obj) || !obj.value("schedule").isArray()) return invalid();
        expected.insert("version", 2);
        expected.insert("requestSha256", digest(requestBytes(job)));
        rows = obj.take("schedule").toArray();
    } else if (schedule) return invalid();
    const auto command = obj.take("command").toString();
    const auto action = obj.take("action").toString();
    if (obj != expected || command.isEmpty() ||
        (action != "run" && action != "pause" && action != "cancel")) return invalid();
    if (schedule && !decodeSchedule(job, rows, *schedule, error)) return {};
    return action;
}

bool saveProgress(const QString& dir, const ExperimentRecord& job, quint64 ticks,
                  const QString& state, QString& error, const Fig5Journal* journal)
{
    if (job.run.replayOf) return fail(error, "A replay does not use worker progress");
    if (ticks > tickCount || (state != "running" && state != "paused"))
        return fail(error, "Invalid worker progress");
    auto obj = identity(job);
    if (job.run.mode == ExperimentMode::Interactive) {
        if (!journal || !sameInitial(job, journal->record()) || ticks != journal->completedTicks())
            return fail(error, "Worker progress differs from journal");
        obj.insert("scheduled", int(journal->commandCount()));
        obj.insert("applied", int(journal->record().changes.size()));
        obj.insert("journalSha256", digest(requestBytes(journal->record())));
        obj.insert("scheduleSha256", digest(scheduleBytes(submissions(*journal))));
    } else if (journal) return fail(error, "Fixed run cannot take a journal");
    obj.insert("ticks", int(ticks));
    obj.insert("state", state);
    obj.insert("seconds", ticks / 8000.0);
    return atomicWrite(dir + "/progress.json", compact(obj), error);
}

bool saveResult(const QString& dir, const ExperimentRecord& job, Outcome outcome,
                const QByteArray& trace, const QString& diagnostic, QString& error, const Fig5Journal* journal)
{
    if (QFileInfo::exists(dir + "/receipt.json") || !directory(dir + "/output"))
        return fail(error, "Cannot replace a terminal result or use missing output folder");
    if (!pilot(job) || (job.run.mode == ExperimentMode::Interactive) != (journal != nullptr))
        return fail(error, "Unsupported job definition or missing journal");
    const quint64 count = quint64(trace.size()/rowBytes);
    if (journal && (journal->completedTicks() != count ||
                    (journal->failed() && outcome != Outcome::Failed) ||
                    (!journal->closed() && outcome != Outcome::Failed)))
        return fail(error, "Journal outcome or length differs from trace");
    const auto schedule = journal ? submissions(*journal) : Fig5Schedule{};
    const auto uncertain = journal ? journal->unconfirmed() : Id{0};
    ExperimentRecord completed = journal ? journal->record() : job;
    const auto manifest = resultManifest(job, trace, completed, schedule, uncertain, outcome, diagnostic);
    completed.result = RunResult{job.run.runId, outcome, {{job.channels.at(0).channelId, count}},
                                 digest(manifest), diagnostic};
    if (!verifyOutput(job, completed, trace, schedule, uncertain, error)) return false;
    const auto receipt = requestBytes(completed);
    if (receipt.isEmpty() || receipt.size() > 65536) return fail(error, "Invalid terminal result");
    if (journal && !atomicWrite(dir + "/output/schedule.json", scheduleBytes(schedule), error)) return false;
    return atomicWrite(dir + "/output/trace.bin", trace, error) &&
           atomicWrite(dir + "/output/manifest.json", manifest, error) &&
           atomicWrite(dir + "/receipt.json", receipt, error);
}

bool loadResult(const QString& dir, const ExperimentRecord& job, RunResult& result,
                QByteArray& trace, QString& error, const Fig5Schedule* expected,
                ExperimentRecord* verified, Id* unconfirmed)
{
    // Do not infer the approved schedule from the worker's own output.
    if (!pilot(job) || (job.run.mode == ExperimentMode::Interactive) != (expected != nullptr))
        return fail(error, "Unsupported job definition or missing approved schedule");
    const auto bytes = readLimited(dir + "/receipt.json", 65536);
    ExperimentRecord record;
    if (readRecord(bytes, record) != RecordError::None || !record.result ||
        requestBytes(record) != bytes || !directory(dir + "/output"))
        return fail(error, "Invalid worker receipt");
    const auto end = *record.result;
    const auto path = dir + "/output/trace.bin";
    const auto rows = readLimited(path, tickCount * rowBytes);
    const auto count = end.channels.at(0).completedTicks;
    if (!QFileInfo(path).isFile() || link(QFileInfo(path)) || QFileInfo(path).size() != rows.size()
        || quint64(rows.size()) != count * rowBytes)
        return fail(error, "Invalid or incomplete trace");
    const auto manifest = readLimited(dir + "/output/manifest.json", 65536);
    const auto uncertain = QJsonDocument::fromJson(manifest).object().value("unconfirmed").toString().toULongLong();
    if (expected && expected->size() > Fig5Journal::capacity)
        return fail(error, "Approved command count exceeds pilot limit");
    const auto schedule = expected ? *expected : Fig5Schedule{};
    if (expected && readLimited(dir + "/output/schedule.json", 65536) != scheduleBytes(schedule))
        return fail(error, "Worker schedule differs from approved commands");
    if (!verifyOutput(job, record, rows, schedule, uncertain, error)) return false;
    auto applied = record;
    applied.result.reset();
    if (digest(manifest) != end.artifactSha256 ||
        manifest != resultManifest(job, rows, applied, schedule, uncertain, end.outcome, end.diagnostic))
        return fail(error, "Result manifest mismatch");
    result = end;
    trace = rows;
    if (verified) *verified = std::move(record);
    if (unconfirmed) *unconfirmed = uncertain;
    return true;
}

namespace {
bool vacant(const QString& path)
{
    const QFileInfo info(path);
    return !info.exists() && !link(info);
}

bool containsFiles(const QString& path, int count)
{
    return directory(path) && QDir(path).entryList(QDir::AllEntries | QDir::Hidden | QDir::System |
                                                 QDir::NoDotAndDotDot).size() == count;
}

bool replayAddress(const QString& dir, const QJsonObject& approval, int version)
{
    const auto path = QDir::fromNativeSeparators(dir);
    if (!QDir::isAbsolutePath(path) || path.startsWith("//") || path.startsWith(':') ||
        path.contains(QChar::Null) || path != QDir::cleanPath(path)) return false;
    const auto id = approval.value("runId").toString();
    const auto original = approval.value("replayOf").toString();
    const auto origin = approval.value("initiatedBy");
    if (approval.value("version").toInt() != version || !designer::validId(id) ||
        !designer::validId(original) || original == id || QFileInfo(path).fileName() != id ||
        !designer::validId(approval.value("instanceId").toString()) ||
        (origin != "window" && origin != "browser") ||
        !designer::validDigest(approval.value("requestSha256").toString()) ||
        !designer::validDigest(approval.value("receiptSha256").toString()) ||
        approval.size() != (approval.contains("schedule") ? 8 : 7) ||
        compact(approval).size() > 65536) return false;
    // The only path selected by the approval is a numeric sibling.
    auto parent = QFileInfo(path).absolutePath();
    for (;;) {
        if (!directory(parent)) return false;
        const auto next = QFileInfo(parent).absolutePath();
        if (parent == next) return true;
        parent = next;
    }
}

QString originalDir(const QString& dir, const QJsonObject& approval)
{
    return QFileInfo(dir).dir().filePath(approval.value("replayOf").toString());
}

// Never use the archived worker's own output as the list of approved inputs.
// Reopen and authenticate it also on save and on every subsequent comparison.
struct ReplayEngine {
    int version; // 1: stand-alone, 2: dispatcher-controlled
    QString sha;
};

ReplayEngine localEngine(int version)
{
    return {version, fileDigest(QCoreApplication::applicationFilePath())};
}

bool originalForReplay(const QString& dir, const QJsonObject& approval, const ReplayEngine& engine,
                       BackgroundReplay& replay, QString& error)
{
    error.clear();
    if (!replayAddress(dir, approval, engine.version)) return fail(error, "Invalid Fig5 replay address or approval");
    const auto from = originalDir(dir, approval);
    ExperimentRecord primary;
    if (!loadJob(from, primary, error)) return false;
    if (primary.initial.experiment == "project:variant:Fig5Segments")
        return fail(error, "A shared Fig5 version requires an independent new run");
    if (digest(requestBytes(primary)) != approval.value("requestSha256").toString() ||
        primary.initial.engineSha256 != engine.sha)
        return fail(error, "Original request or console binary changed");

    const bool interactive = primary.run.mode == ExperimentMode::Interactive;
    if (approval.contains("schedule") != interactive ||
        (interactive && !approval.value("schedule").isArray()) ||
        !containsFiles(from + "/output", interactive ? 3 : 2))
        return fail(error, "Original Fig5 mode or schedule differs from approval");
    Fig5Schedule accepted;
    if (interactive && !decodeSchedule(primary, approval.value("schedule").toArray(), accepted, error))
        return false;
    if (interactive) {
        const auto raw = readLimited(from + "/output/schedule.json", 65536);
        if (raw != scheduleBytes(accepted)) {
            Fig5Schedule archived;
            if (!decodeSchedule(primary, QJsonDocument::fromJson(raw).array(), archived, error)) return false;
            // Each list is in submission order. Compare in stable execution
            // order for the diagnosis, while still requiring identical bytes.
            const auto byTick = [](const auto& a, const auto& b){ return a.tick < b.tick; };
            std::stable_sort(archived.begin(), archived.end(), byTick);
            std::stable_sort(accepted.begin(), accepted.end(), byTick);
            for (std::size_t n=0; n<std::max(archived.size(),accepted.size()); ++n) {
                if (n<archived.size() && n<accepted.size() &&
                    scheduleBytes({archived[n]}) == scheduleBytes({accepted[n]})) continue;
                const auto& event = n==archived.size() || (n<accepted.size() && byTick(accepted[n],archived[n]))
                    ? accepted[n] : archived[n];
                return fail(error, QStringLiteral("PGenerator.Amplitude at tick %1, commandId=%2: approval and archive differ")
                                   .arg(event.tick).arg(event.commandId));
            }
            return fail(error, "Original schedule encoding or submission order changed");
        }
    }
    RunResult end;
    if (!loadResult(from, primary, end, replay.originalTrace, error,
                    interactive ? &accepted : nullptr, &replay.original)) return false;
    if (end.outcome != Outcome::Completed ||
        digest(requestBytes(replay.original)) != approval.value("receiptSha256").toString())
        return fail(error, "Expected the approved completed original receipt");

    const auto instance = approval.value("instanceId").toString().toULongLong();
    if (instance == primary.run.instance.instanceId) return fail(error, "A replay needs a fresh instance");
    replay.approval = approval;
    replay.job = primary;
    auto& run = replay.job.run;
    run.replayOf = primary.run.runId;
    run.runId = approval.value("runId").toString().toULongLong();
    run.instance.instanceId = instance;
    run.initiatedBy = approval.value("initiatedBy") == "window" ? Interface::Window : Interface::Browser;
    Fig5Schedule plan;
    return replaySchedule(replay.original, replay.job, plan, error);
}

bool frozenReplay(const QString& dir, const BackgroundReplay& replay, QString& error)
{
    QByteArray manifest;
    const auto& job = replay.job;
    if (!directory(dir) || (replay.approval.value("version") == 1 && !vacant(dir + "/control.json")) ||
        readLimited(dir + "/approval.json", 65536) != compact(replay.approval) ||
        readLimited(dir + "/request.json", 65536) != requestBytes(job))
        return fail(error, "Replay approval or request changed");
    if (!copyInputs(dir + "/snapshot", {}, manifest, error, true, job.initial.source)) return false;
    return (manifest == readLimited(dir + "/inputs.json", 65536) && digest(manifest) == job.initial.snapshotSha256)
        || fail(error, "Replay snapshot changed");
}

QByteArray replayBinding(const BackgroundReplay& replay, const QByteArray& receipt)
{
    // Keep an independent reference to the issued result outside output.
    return compact({{"version",1}, {"runId",QString::number(replay.job.run.runId)},
                    {"approvalSha256",digest(compact(replay.approval))}, {"receiptSha256",digest(receipt)}});
}

bool replayMarkersAbsent(const QString& dir)
{
    return vacant(dir + "/receipt.json") && vacant(dir + "/binding.json");
}

bool readyForOutput(const QString& dir)
{
    return replayMarkersAbsent(dir) && containsFiles(dir + "/output", 0);
}

// Unlike replaceable control/progress files, a terminal marker must never
// replace one that appeared while the result was being written.
bool publishReplayMarker(const QString& path, const QByteArray& bytes, QString& error)
{
    const auto pending = path + "." + QUuid::createUuid().toString(QUuid::WithoutBraces);
    if (!atomicWrite(pending,bytes,error)) return false;
    if (vacant(path) && QFile::rename(pending,path)) return true;
    QFile::remove(pending);
    return fail(error,"Cannot publish replay marker " + QFileInfo(path).fileName());
}

// Derive the entire manifest from the verified inputs and recorded
// observations. A finite, structurally valid but different response is useful
// evidence: keep it and report the first difference separately from I/O errors.
bool replayManifest(const BackgroundReplay& replay, BackgroundReplayResult& result,
                    const QByteArray& schedule, Id uncertain, QByteArray& manifest, QString& error)
{
    const auto& record = result.record;
    const auto& trace = result.trace;
    if (!record.result || !sameInitial(replay.job, record) ||
        (record.result->outcome == Outcome::Cancelled && replay.approval.value("version") != 2) ||
        (record.result->outcome != Outcome::Failed && !record.result->diagnostic.isEmpty()) ||
        record.result->channels.size() != 1 ||
        record.result->channels.front().completedTicks != quint64(trace.size()/rowBytes))
        return fail(error, "Replay result does not match the request");
    if (!matchReplaySchedule(replay.original, record, schedule, error)) return false;
    const auto& end = *record.result;
    if (uncertain) {
        const auto next = record.changes.size();
        if (end.outcome != Outcome::Failed || next >= replay.original.changes.size() ||
            replay.original.changes[next].commandId != uncertain ||
            replay.original.changes[next].completedTicks != end.channels.front().completedTicks)
            return fail(error, "Unconfirmed replay command outside failed boundary");
    }
    const auto pulse = Fig5PulseTrace::from(stimulusFor(record).amplitude, record, error);
    if (!pulse || !traceRows(trace, error, *pulse)) return false;
    result.matches = end.outcome == Outcome::Completed &&
        compareFig5Replay(replay.original, replay.originalTrace, record, trace, result.firstDifference);
    auto applied = record;
    applied.result.reset();
    auto metadata = resultMetadata(replay.job, trace, applied, schedule, uncertain, end.outcome, end.diagnostic);
    metadata.insert("version", 3);
    metadata.insert("approvalSha256", digest(compact(replay.approval)));
    metadata.insert("matches", result.matches);
    metadata.insert("firstDifference", result.firstDifference.message());
    manifest = compact(metadata);
    return true;
}

bool prepareFiles(const QString& dir, const QJsonObject& approval, const ReplayEngine& engine,
                  BackgroundReplay& replay, QString& error)
{
    BackgroundReplay prepared;
    if (!originalForReplay(dir, approval, engine, prepared, error)) return false;
    if (!vacant(dir) || !QDir().mkdir(dir) || !QDir(dir).mkdir("output"))
        return fail(error, "Cannot reserve a new replay directory");
    const auto& job = prepared.job;
    QByteArray manifest;
    // Strict mode preserves the archived amplitude and even the original line endings.
    if (!copyInputs(originalDir(dir, approval) + "/snapshot", dir + "/snapshot",
                    manifest, error, true, job.initial.source)) return false;
    if (digest(manifest) != job.initial.snapshotSha256) return fail(error, "Original snapshot changed");
    if (!atomicWrite(dir + "/approval.json", compact(approval), error) ||
        !atomicWrite(dir + "/inputs.json", manifest, error) ||
        !atomicWrite(dir + "/request.json", requestBytes(job), error) ||
        !makeWorkingCopy(dir, job, "work", error) || !frozenReplay(dir, prepared, error)) return false;
    replay = std::move(prepared);
    return true;
}

bool loadFiles(const QString& dir, const QJsonObject& approval, const ReplayEngine& engine,
               BackgroundReplay& replay, QString& error, bool beforeStart)
{
    BackgroundReplay prepared;
    if (!originalForReplay(dir, approval, engine, prepared, error) || !frozenReplay(dir, prepared, error))
        return false;
    if (beforeStart) {
        if (!vacant(dir + "/started") || !readyForOutput(dir) ||
            (engine.version == 2 && !vacant(dir + "/progress.json")))
            return fail(error, "Replay already started");
        QByteArray manifest;
        if (!copyInputs(dir + "/work", {}, manifest, error, true, prepared.job.initial.source)) return false;
        if (digest(manifest) != prepared.job.initial.snapshotSha256) return fail(error, "Replay working copy changed");
    }
    replay = std::move(prepared);
    return true;
}

bool loadOutput(const QString& dir, const QJsonObject& approval, const ReplayEngine& engine,
                BackgroundReplayResult& result, QString& error);

bool publishReplay(const QString& dir, const BackgroundReplay& replay, const ReplayEngine& engine,
                   Outcome outcome, const QByteArray& trace, const QString& diagnostic,
                   const Fig5Journal& journal, BackgroundReplayResult& result, QString& error, bool beforeStart)
{
    BackgroundReplay current;
    if (!loadFiles(dir, replay.approval, engine, current, error, false))
        return false;
    // The dispatcher may only seal an unissued job at tick zero under
    // worker.lock. Once started, only the owning console can publish.
    const bool owner = beforeStart
        ? engine.version == 2 && outcome == Outcome::Cancelled && trace.isEmpty() && vacant(dir + "/started")
        : readLimited(dir + "/started", 64) == QByteArray::number(QCoreApplication::applicationPid()) + '\n';
    if (!readyForOutput(dir) ||
        !owner ||
        requestBytes(current.job) != requestBytes(replay.job) ||
        requestBytes(current.original) != requestBytes(replay.original) ||
        current.originalTrace != replay.originalTrace || !sameInitial(current.job, journal.record()) ||
        journal.completedTicks() != quint64(trace.size()/rowBytes) ||
        (outcome != Outcome::Failed && (!journal.closed() || journal.failed())))
        return fail(error, "Replay not owned, inputs changed or journal incomplete");

    Fig5Schedule plan;
    QByteArray schedule;
    if (!replaySchedule(current.original, current.job, plan, error, &schedule)) return false;
    BackgroundReplayResult observed;
    observed.trace = trace;
    observed.record = journal.record();
    // The comparison validates the result structure, but the result hash
    // itself depends on the comparison. Replace this placeholder before I/O.
    observed.record.result = RunResult{current.job.run.runId, outcome,
        {{current.job.channels.front().channelId, journal.completedTicks()}}, QString(64, '0'), diagnostic};
    QByteArray manifest;
    if (!replayManifest(current, observed, schedule, journal.unconfirmed(), manifest, error)) return false;
    observed.record.result->artifactSha256 = digest(manifest);
    const auto receipt = requestBytes(observed.record);
    if (receipt.isEmpty() || receipt.size() > 65536) return fail(error, "Invalid replay receipt");
    if (!atomicWrite(dir + "/output/schedule.json", schedule, error) ||
        !atomicWrite(dir + "/output/trace.bin", trace, error) ||
        !atomicWrite(dir + "/output/manifest.json", manifest, error) ||
        !frozenReplay(dir, current, error) ||
        !publishReplayMarker(dir + "/binding.json", replayBinding(current, receipt), error) ||
        !publishReplayMarker(dir + "/receipt.json", receipt, error)) return false;
    BackgroundReplayResult verified;
    if (!loadOutput(dir, replay.approval, engine, verified, error)) return false;
    if (requestBytes(verified.record) != receipt || verified.trace != trace)
        return fail(error, "Replay changed during publication");
    result = std::move(verified);
    return true;
}

bool loadOutput(const QString& dir, const QJsonObject& approval, const ReplayEngine& engine,
                BackgroundReplayResult& result, QString& error)
{
    BackgroundReplay current;
    if (!loadFiles(dir, approval, engine, current, error, false))
        return false;
    BackgroundReplayResult verified;
    const auto bytes = readLimited(dir + "/receipt.json", 65536);
    const auto out = dir + "/output/";
    if (!containsFiles(dir + "/output", 3) || readRecord(bytes, verified.record) != RecordError::None ||
        !verified.record.result || requestBytes(verified.record) != bytes)
        return fail(error, "Missing or invalid replay receipt");
    if (readLimited(dir + "/binding.json", 1024) != replayBinding(current, bytes))
        return fail(error, "Replay receipt differs from the issued result");
    QFile file(out + "trace.bin");
    const QFileInfo info(file);
    if (link(info) || !info.isFile() || !file.open(QIODevice::ReadOnly))
        return fail(error, "Missing replay trace");
    verified.trace = file.read(tickCount * rowBytes + 1);
    if (file.error() != QFileDevice::NoError || file.size() != verified.trace.size())
        return fail(error, "Incomplete replay trace");
    const auto manifest = readLimited(out + "manifest.json", 65536);
    const auto uncertain = QJsonDocument::fromJson(manifest).object().value("unconfirmed").toString().toULongLong();
    QByteArray computed;
    if (!replayManifest(current, verified, readLimited(out + "schedule.json", 65536),
                        uncertain, computed, error)) return false;
    if (computed != manifest || digest(manifest) != verified.record.result->artifactSha256)
        return fail(error, "Replay manifest mismatch");
    verified.unconfirmed = uncertain;
    result = std::move(verified);
    return true;
}

QByteArray replayControl(const ExperimentRecord& job, const QString& action, const QString& command)
{
    if (!job.run.replayOf || job.result || !job.changes.empty() || !designer::validUuid(command) ||
        (action != "run" && action != "pause" && action != "cancel")) return {};
    const auto request = requestBytes(job);
    if (request.isEmpty() || job.channels.size() != 1) return {};
    auto fields = identity(job);
    fields.insert("version",3);
    fields.insert("requestSha256",digest(request));
    fields.insert("action",action);
    fields.insert("command",command);
    return compact(fields);
}

// The dispatcher and the console both derive the same prefix at a model
// boundary. The primary receipt is already in execution order. In particular,
// equal writes and same-tick changes must not be coalesced.
bool progressAt(const BackgroundReplay& replay, int ticks, const QString& state,
                QJsonObject& fields, QString& error, const Fig5Journal* actual = nullptr)
{
    const auto& job = replay.job;
    if (replay.approval.value("version") != 2 || ticks < 0 || ticks > tickCount ||
        (state != "running" && state != "paused") || (state == "paused" && ticks == tickCount))
        return fail(error,"Invalid queued replay boundary");
    Fig5Schedule events;
    QByteArray plan;
    if (!replaySchedule(replay.original,job,events,error,&plan)) return false;
    auto prefix = job;
    for (auto event : replay.original.changes) {
        if (event.completedTicks >= quint64(ticks)) break;
        event.actor = Actor::Replay;
        event.runId = job.run.runId;
        prefix.changes.push_back(event);
    }
    const auto bytes = requestBytes(prefix);
    if (bytes.isEmpty() || (actual && (actual->failed() || (actual->closed() && ticks < tickCount) ||
        actual->completedTicks() != quint64(ticks) ||
        actual->commandCount() != events.size() || requestBytes(actual->record()) != bytes)))
        return fail(error,"Queued replay progress differs from its journal");
    fields = identity(job);
    fields.insert("ticks",ticks);
    fields.insert("state",state);
    fields.insert("seconds",ticks / 8000.);
    if (job.run.mode == ExperimentMode::Interactive) {
        fields.insert("scheduled",int(events.size()));
        fields.insert("applied",int(prefix.changes.size()));
        fields.insert("scheduleSha256",digest(plan));
        fields.insert("journalSha256",digest(bytes));
    }
    return true;
}

} // namespace

bool createReplay(const QString& dir, const QJsonObject& approval, BackgroundReplay& replay, QString& error)
{
    return prepareFiles(dir,approval,localEngine(1),replay,error);
}

bool readReplay(const QString& dir, const QJsonObject& approval, BackgroundReplay& replay, QString& error)
{
    return loadFiles(dir,approval,localEngine(1),replay,error,true);
}

bool loadReplayResult(const QString& dir, const QJsonObject& approval, BackgroundReplayResult& result, QString& error)
{
    return loadOutput(dir,approval,localEngine(1),result,error);
}

bool saveReplayResult(const QString& dir, const BackgroundReplay& replay, Outcome outcome,
                      const QByteArray& trace, const QString& diagnostic,
                      const Fig5Journal& journal, BackgroundReplayResult& result, QString& error)
{
    const auto engine = localEngine(replay.approval.value("version") == 2 ? 2 : 1);
    return publishReplay(dir,replay,engine,outcome,trace,diagnostic,journal,result,error,false);
}

bool createQueuedReplay(const QString& dir, const QJsonObject& approval, const QString& engineSha256,
                        BackgroundReplay& replay, QString& error)
{
    return prepareFiles(dir,approval,{2,engineSha256},replay,error);
}

bool loadQueuedReplay(const QString& dir, const QJsonObject& approval, const QString& engineSha256,
                      BackgroundReplay& replay, QString& error)
{
    return loadFiles(dir,approval,{2,engineSha256},replay,error,false);
}

bool loadQueuedReplayResult(const QString& dir, const QJsonObject& approval, const QString& engineSha256,
                            BackgroundReplayResult& result, QString& error)
{
    return loadOutput(dir,approval,{2,engineSha256},result,error);
}

bool cancelQueuedReplay(const QString& dir, const QJsonObject& approval, const QString& engineSha256, QString& error)
{
    if (!replayAddress(dir,approval,2) || !directory(dir)) return fail(error,"Invalid queued replay directory");
    QLockFile lock(dir + "/worker.lock");
    lock.setStaleLockTime(0);
    if (!lock.tryLock(0)) return fail(error,"Queued replay is busy");
    const ReplayEngine engine{2,engineSha256};
    BackgroundReplay replay;
    if (!loadFiles(dir,approval,engine,replay,error,true)) return false;
    auto journal = Fig5Journal::beginReplay(replay.original,replay.job,stimulusFor(replay.job).amplitude,error);
    if (!journal) return false;
    journal->cancel();
    BackgroundReplayResult result;
    return publishReplay(dir,replay,engine,Outcome::Cancelled,{},{},*journal,result,error,true);
}

bool saveReplayControl(const QString& dir, const ExperimentRecord& job, const QString& action,
                       const QString& command, QString& error)
{
    const auto bytes = replayControl(job,action,command);
    const auto approval = readObject(dir + "/approval.json");
    if (bytes.isEmpty() || !directory(dir) || !replayAddress(dir,approval,2) ||
        approval.value("runId") != QString::number(job.run.runId) ||
        approval.value("replayOf") != QString::number(*job.run.replayOf) ||
        approval.value("instanceId") != QString::number(job.run.instance.instanceId) ||
        readLimited(dir + "/request.json",65536) != requestBytes(job) || !replayMarkersAbsent(dir))
        return fail(error,"Invalid queued replay control or address");
    return atomicWrite(dir + "/control.json",bytes,error);
}

QString replayAction(const QString& dir, const BackgroundReplay& replay, QString& error)
{
    // Only the worker publishes these markers, after leaving the control
    // loop. Seeing either one here must end even an indefinite pause.
    if (!replayMarkersAbsent(dir)) {
        error = "Unexpected terminal marker during queued replay";
        return {};
    }
    // Missing addressing files could otherwise strand a paused console:
    // the dispatcher must refuse to send even cancellation to a foreign job.
    if (replay.approval.value("version") != 2 || !directory(dir) ||
        readLimited(dir + "/approval.json",65536) != compact(replay.approval) ||
        readLimited(dir + "/request.json",65536) != requestBytes(replay.job)) {
        error = "Queued replay address changed";
        return {};
    }
    const auto bytes = controlBytes(dir);
    const auto fields = QJsonDocument::fromJson(bytes).object();
    const auto action = fields.value("action").toString();
    if (bytes.isEmpty() || bytes != replayControl(replay.job,action,fields.value("command").toString())) {
        error = "Missing or invalid queued replay control";
        return {};
    }
    return action;
}

bool readPreparedReplay(const QString& dir, const QString& approvalSha256, BackgroundReplay& replay, QString& error)
{
    const auto bytes = readLimited(dir + "/approval.json",65536);
    if (bytes.isEmpty() || approvalSha256 != digest(bytes))
        return fail(error,"Queued replay approval changed");
    BackgroundReplay prepared;
    if (!loadFiles(dir,QJsonDocument::fromJson(bytes).object(),localEngine(2),prepared,error,true) ||
        replayAction(dir,prepared,error).isEmpty()) return false;
    replay = std::move(prepared);
    return true;
}

bool saveReplayProgress(const QString& dir, const BackgroundReplay& replay, quint64 ticks,
                        const QString& state, const Fig5Journal& journal, QString& error)
{
    if (ticks > tickCount) return fail(error,"Invalid queued replay tick");
    QJsonObject fields;
    if (!progressAt(replay,int(ticks),state,fields,error,&journal)) return false;
    return atomicWrite(dir + "/progress.json",compact(fields),error);
}

bool validReplayProgress(const BackgroundReplay& replay, const QJsonObject& progress, QString& error)
{
    QJsonObject expected;
    if (!progressAt(replay,progress.value("ticks").toInt(-1),progress.value("state").toString(),expected,error))
        return false;
    return compact(progress) == compact(expected) || fail(error,"Incorrect queued replay progress");
}

bool browserResult(const QByteArray& trace, const QJsonArray& reference,
                   QJsonObject& data, bool& matchesArchive, QString& error, FixedFig5Stimulus stimulus,
                   const ExperimentRecord* interactive)
{
    if (trace.size() != tickCount * rowBytes || reference.size() != tickCount)
        return fail(error, "Incomplete comparison");
    QJsonArray samples;
    if (interactive) {
        if (interactive->run.mode != ExperimentMode::Interactive || !interactive->result ||
            interactive->result->outcome != Outcome::Completed)
            return fail(error, "Missing completed interactive result");
        const auto pulses = Fig5PulseTrace::from(stimulus.amplitude, *interactive, error);
        if (!pulses || !traceRows(trace, error, *pulses, &samples)) return false;
    } else if (!traceRows(trace, error, stimulus, &samples)) return false;
    matchesArchive = true;
    for (int i = 0; i < tickCount; ++i) {
        const auto row = samples.at(i).toArray();
        const auto expected = reference.at(i).toArray();
        if (expected.size() != width) return fail(error, "Invalid archive");
        for (int c = 0; c < width; ++c) {
            if (!expected.at(c).isDouble() || !std::isfinite(expected.at(c).toDouble()))
                return fail(error, "Non-numeric archive sample");
            const double tolerance = (c == 3 || c == 6 || c == 8) ? 0.0 : 1e-12;
            if (std::abs(row.at(c).toDouble() - expected.at(c).toDouble()) > tolerance)
                matchesArchive = false;
        }
    }
    data = {{"kind", "run"}, {"version", 1}, {"hz", 8000}, {"rows", tickCount},
            {"columns", columns()}, {"samples", samples}};
    return true;
}
} // namespace NMSDK::portal

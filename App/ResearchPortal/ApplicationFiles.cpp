#include "ApplicationFiles.h"
#include "DesignerSource.h"
#include "RunFiles.h"

#include <QCoreApplication>
#include <QDir>
#include <QFile>
#include <QJsonDocument>
#include <QLockFile>
#include <QRandomGenerator>
#include <QStandardPaths>
#include <QtEndian>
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
                         const QString& id, const QString& engine, const QByteArray& snapshot)
{
    ExperimentRecord item;
    item.run = {id.toULongLong(),ids.value("owner").toString().toULongLong(),
                {designer::sourceId(source,"project"),designer::sourceId(source,"revision")},
                {ids.value("machine").toString().toULongLong(),source.value("id").toString().toULongLong()},
                origin,Execution::Application,ExperimentMode::Fixed,{}};
    item.initial.experiment = "project:variant:Fig5";
    item.initial.engineSha256 = engine;
    item.initial.snapshotSha256 = digest(snapshot);
    item.initial.source = source;
    item.channels = {{designer::sourceId(source,"channel"),8000,{},ticks}};
    return item;
}

QByteArray encode(const ExperimentRecord& record)
{
    QByteArray bytes;
    if (writeRecord(record,bytes) != RecordError::None || bytes.size() > 65536) return {};
    return bytes;
}

bool checkRequest(const QString& dir, const ExperimentRecord& item, QString& error)
{
    const auto id = QFileInfo(dir).fileName();
    const auto snapshot = dir + "/snapshot";
    if (!designer::validId(id) || !plainPath(snapshot) ||
        QDir(snapshot).entryList(QDir::AllEntries | QDir::Hidden | QDir::System |
                                 QDir::NoDotAndDotDot).size() != 2)
        return fail(error,"Invalid application snapshot directory");
    QJsonObject ids;
    if (!identity(QFileInfo(dir).absolutePath(),false,ids,error)) return false;
    const auto descriptor = readLimited(dir + "/inputs.json",65536);
    const auto version = QJsonDocument::fromJson(descriptor).object().value("applicationVersion").toString();
    const auto& source = item.initial.source;
    if (descriptor.isEmpty() || descriptor != inputs(source,version,
            readLimited(snapshot + "/Model_00.xml",maxXml),readLimited(snapshot + "/Parameters_00.xml",maxXml)))
        return fail(error,"Application inputs changed");
    const auto bytes = encode(request(source,item.run.initiatedBy,ids,id,item.initial.engineSha256,descriptor));
    return (!bytes.isEmpty() && bytes == encode(item) && matches(dir + "/request.json",bytes)) ||
           fail(error,"Application request changed");
}

bool checkTrace(const QByteArray& trace, Outcome outcome, FixedFig5Stimulus stimulus, QString& error)
{
    const int count = int(trace.size()/rowBytes);
    if (trace.size() % rowBytes || trace.size() > rowBytes*ticks ||
        (outcome == Outcome::Completed && count != ticks) ||
        (outcome == Outcome::Cancelled && count == ticks))
        return fail(error,"Invalid application trace length");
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
            if (col == 8 && !stimulus.check(i,value,error)) return false;
        }
    }
    return true;
}

QByteArray manifest(const ExperimentRecord& item, const QByteArray& trace)
{
    const QJsonArray columns{"t0","t1","CSNM.Output[0]","CSNM.Output[1]","CSNM.Output[2]",
                             "IaF.Output[0]","IaF.Output[1]","IaF.Output[2]","PGenerator.Output"};
    return compact({{"version",1},{"runId",QString::number(item.run.runId)},
                    {"instanceId",QString::number(item.run.instance.instanceId)},
                    {"channelId",QString::number(item.channels.at(0).channelId)},
                    {"requestSha256",digest(encode(item))},{"encoding","binary64-le"},
                    {"columns",columns},{"timeUnit","s"},{"potentialUnit","1"},{"frequencyHz",8000},
                    {"ticks",int(trace.size()/rowBytes)},{"bytes",int(trace.size())},
                    {"traceSha256",digest(trace)}});
}
} // namespace

ApplicationFiles::ApplicationFiles(QByteArray model, QByteArray parameters)
    : model_(std::move(model)), parameters_(std::move(parameters)) {}

QString ApplicationFiles::runId() const
{
    return directory_.isEmpty() ? QString() : QString::number(request_.run.runId);
}

bool ApplicationFiles::begin(const QJsonObject& source, Interface initiatedBy,
                             const QString& projectDir, QString& error)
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
    const auto item = request(source,initiatedBy,ids,id,engine,descriptor);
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
    request_ = item;
    directory_ = dir;
    project_ = project;
    return true;
}

bool ApplicationFiles::finish(Outcome outcome, const QByteArray& trace, const QString& diagnostic,
                              QString& error)
{
    error.clear();
    if (directory_.isEmpty() || !artifact_.isEmpty() || !plainPath(directory_,project_))
        return fail(error,"No active application run");
    if (!checkTrace(trace,outcome,stimulusFor(request_),error)) return false;
    const auto metadata = manifest(request_,trace);
    auto completed = request_;
    completed.result = RunResult{request_.run.runId,outcome,
        {{request_.channels.front().channelId,quint64(trace.size()/rowBytes)}},digest(metadata),diagnostic};
    const auto receipt = encode(completed);
    if (receipt.isEmpty()) return fail(error,"Invalid application outcome or diagnostic");
    if (!checkRequest(directory_,request_,error)) return false;
    const auto output = directory_ + "/output";
    const auto terminal = directory_ + "/receipt.json";
    if (QFileInfo::exists(terminal) || linked(QFileInfo(terminal)) || !QDir(directory_).mkdir("output"))
        return fail(error,"Application result already reserved or unavailable");
    // The receipt is the only commit point. If interrupted before then,
    // partial output can never be accepted as a completed run.
    if (!publish(output + "/trace.bin",trace,error) ||
        !publish(output + "/manifest.json",metadata,error) ||
        !checkRequest(directory_,request_,error) || !publish(terminal,receipt,error)) return false;
    ExperimentRecord verified;
    QByteArray stored;
    if (!verify(directory_,verified,stored,error)) return false;
    if (encode(verified) != receipt || trace != stored)
        return fail(error,"Application result changed during publication");
    artifact_ = completed.result->artifactSha256;
    return true;
}

bool ApplicationFiles::verify(const QString& directory, ExperimentRecord& record,
                              QByteArray& trace, QString& error)
{
    error.clear();
    const auto dir = QDir::cleanPath(QDir::fromNativeSeparators(directory));
    const auto output = dir + "/output";
    if (!plainPath(output) || QDir(output).entryList(QDir::AllEntries | QDir::Hidden |
                                                   QDir::System | QDir::NoDotAndDotDot).size() != 2)
        return fail(error,"Invalid application output directory");
    const auto bytes = readLimited(dir + "/receipt.json",65536);
    ExperimentRecord item;
    if (readRecord(bytes,item) != RecordError::None || !item.result || encode(item) != bytes)
        return fail(error,"Missing or invalid application receipt");
    const auto result = *item.result;
    item.result.reset();
    if (!checkRequest(dir,item,error)) return false;
    const auto file = output + "/trace.bin";
    const auto data = readLimited(file,ticks*rowBytes);
    if (!matches(file,data) || result.channels.front().completedTicks != quint64(data.size()/rowBytes))
        return fail(error,"Incomplete application trace");
    if (!checkTrace(data,result.outcome,stimulusFor(item),error)) return false;
    const auto expected = manifest(item,data);
    if (!matches(output + "/manifest.json",expected) || result.artifactSha256 != digest(expected))
        return fail(error,"Application result manifest mismatch");
    item.result = result;
    record = std::move(item);
    trace = data;
    return true;
}

} // namespace NMSDK::portal

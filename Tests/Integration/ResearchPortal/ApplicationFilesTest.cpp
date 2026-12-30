#include "ApplicationFiles.h"
#include "DesignerSource.h"
#include "RunFiles.h"

#include <QCoreApplication>
#include <QDir>
#include <QFile>
#include <QTemporaryDir>
#include <QUuid>
#include <QtEndian>
#include <cstdio>
#include <cstring>
#include <limits>
#include <stdexcept>

namespace {
using namespace NMSDK::portal;
constexpr int row = 72;
const QByteArray model = "<PGenerator Class=\"NPGenerator\"><Amplitude Type=\"d\">0.5</Amplitude></PGenerator>";
const QByteArray parameters = "<Parameters>" + model + "</Parameters>";

void check(bool value, const char* text, int line, const QString& error = {})
{
    if (!value) {
        std::fprintf(stderr,"ApplicationFilesTest.cpp:%d %s (%s)\n",line,text,error.toUtf8().constData());
        throw std::runtime_error("Application run check failed");
    }
}
#define CHECK(expr) check(bool(expr), #expr, __LINE__)
#define OK(expr) do { error.clear(); const bool ok = (expr); check(ok && error.isEmpty(), #expr, __LINE__,error); } while (false)
#define REJECT(expr) do { error.clear(); const bool ok = (expr); check(!ok && !error.isEmpty(), "reject " #expr, __LINE__,error); } while (false)

QJsonObject descriptor()
{
    const auto uuid = [] { return QUuid::createUuid().toString(QUuid::WithoutBraces); };
    return {{"id","18446744073709551615"},{"pid",QString::number(QCoreApplication::applicationPid())},
            {"command",uuid()},{"project",uuid()},{"revision",uuid()},{"channel",uuid()},
            {"amplitude",0.5},{"dirty",true},{"modelSha256",digest(model + '\0' + parameters)}};
}

void put(QByteArray& trace, int i, int col, double value)
{
    quint64 bits;
    std::memcpy(&bits,&value,8);
    qToLittleEndian(bits,trace.data()+i*row+col*8);
}

QByteArray sample()
{
    QByteArray data(3200*row,'\0');
    for (int i = 0; i < 3200; ++i) {
        put(data,i,0,i/8000.);
        put(data,i,1,(i+1)/8000.);
        for (int c = 2; c <= 7; ++c) put(data,i,c,c+i/3200.);
        put(data,i,3,1.);
        put(data,i,6,0.);
        put(data,i,7,-1.);
        if ((i>=800 && i<808) || (i>=2400 && i<2408)) put(data,i,8,.5);
    }
    return data;
}

void storage(const QString& path)
{
    // On Windows an empty qputenv value unsets the override entirely.
    CHECK(!path.isEmpty());
    CHECK(qputenv("NMSDK_PORTAL_APPLICATION_RUNS",QFile::encodeName(path)));
    CHECK(qEnvironmentVariable("NMSDK_PORTAL_APPLICATION_RUNS") == path);
}

void replace(const QString& path, const QByteArray& data)
{
    QFile f(path);
    CHECK(f.open(QIODevice::WriteOnly | QIODevice::Truncate));
    CHECK(f.write(data) == data.size() && f.flush());
}

void unpublished(const QString& dir)
{
    QString error;
    ExperimentRecord item;
    item.run.runId = 99;
    QByteArray data("unchanged");
    REJECT(ApplicationFiles::verify(dir,item,data,error));
    CHECK(item.run.runId == 99 && data == "unchanged");
}

void invalidInputs(const QString& root, const QString& project)
{
    QString error;
    const auto source = descriptor();
    ApplicationFiles files(model,parameters);
    const auto begin = [&](const QJsonObject& s) { return files.begin(s,Interface::Window,project,error); };
    REJECT(files.finish(Outcome::Cancelled,{}, {},error));
    for (const QString key : source.keys()) {
        auto missing = source;
        missing.remove(key);
        REJECT(begin(missing));
    }
    for (auto item : {QJsonObject{{"path","foreign"}},QJsonObject{{"amplitude",1.}},
                      QJsonObject{{"amplitude","0.5"}},QJsonObject{{"amplitude",-1}},
                      QJsonObject{{"pid","18446744073709551615"}},QJsonObject{{"id","02"}},
                      QJsonObject{{"modelSha256",digest("other")}}}) {
        auto changed = source;
        changed.insert(item.keys().first(),item.begin().value());
        REJECT(begin(changed));
    }
    auto other = source;
    other.insert("modelSha256",digest(model + '\0' + model));
    REJECT(begin(other));
    ApplicationFiles missing(model,{});
    REJECT(missing.begin(source,Interface::Window,project,error));
    CHECK(files.runId().isEmpty() && files.directory().isEmpty() && files.artifactSha256().isEmpty());
    CHECK(!QFileInfo::exists(root));
    for (const QString& bad : QStringList{"relative",project,project + "/nested",QFileInfo(project).absolutePath()}) {
        storage(bad);
        REJECT(begin(source));
    }
    CHECK(!QFileInfo::exists(project + "/nested") && !QFileInfo::exists(project + "/identity.json"));
#ifndef Q_OS_WIN
    const auto alias = root + "-alias";
    CHECK(QFile::link(project,alias));
    storage(alias + "/external");
    REJECT(begin(source));
    CHECK(!QFileInfo::exists(project + "/external"));
#endif
    storage(root);
}

ExperimentRecord completed(const QString& root, const QString& project, const QByteArray& data)
{
    QString error;
    const auto source = descriptor();
    ApplicationFiles files(model,parameters);
    OK(files.begin(source,Interface::Window,project,error));
    const auto dir = files.directory();
    CHECK(designer::validId(files.runId()) && dir == root + "/" + files.runId());
    REJECT(files.begin(source,Interface::Browser,project,error));
    CHECK(dir == files.directory());
    ExperimentRecord initial;
    CHECK(readRecord(readLimited(dir+"/request.json",65536),initial) == RecordError::None);
    CHECK(!initial.result && initial.run.instance.instanceId == (std::numeric_limits<Id>::max)());
    CHECK(initial.run.execution == Execution::Application && initial.run.initiatedBy == Interface::Window);
    CHECK(initial.run.mode == ExperimentMode::Fixed && initial.initial.source == source);
    CHECK(initial.initial.engineSha256 == fileDigest(QCoreApplication::applicationFilePath()));
    CHECK(initial.initial.snapshotSha256 == fileDigest(dir+"/inputs.json"));
    CHECK(readObject(dir+"/inputs.json").value("applicationVersion") == QCoreApplication::applicationVersion());
    CHECK(readLimited(dir+"/snapshot/Model_00.xml",1024) == model);
    CHECK(readLimited(dir+"/snapshot/Parameters_00.xml",1024) == parameters);
    unpublished(dir);
    // Neither the worker entry path nor its output API may adopt an application request.
    ExperimentRecord worker;
    REJECT(loadJob(dir,worker,error));
    REJECT(createJob(dir + "/other",project,QCoreApplication::applicationFilePath(),initial,error));
    CHECK(!QFileInfo::exists(dir + "/other"));
    REJECT(files.finish(Outcome::Failed,{},"  ",error));
    REJECT(files.finish(Outcome::Completed,data.left(data.size()-row),{},error));
    REJECT(files.finish(Outcome::Completed,data + data.left(row),{},error));
    REJECT(files.finish(Outcome::Cancelled,data,{},error));
    REJECT(files.finish(Outcome::Cancelled,data.left(row+1),{},error));
    auto bad = data;
    put(bad,5,0,5/8000.+1e-14);
    REJECT(files.finish(Outcome::Completed,bad,{},error));
    put(bad,5,0,5/8000.);
    put(bad,5,1,7/8000.);
    REJECT(files.finish(Outcome::Cancelled,bad.left(6*row),{},error));
    for (int col = 0; col < 9; ++col) {
        bad = data;
        put(bad,131,col,(std::numeric_limits<double>::quiet_NaN)());
        REJECT(files.finish(Outcome::Completed,bad,{},error));
    }
    for (int col : {3,6}) {
        bad = data;
        put(bad,18,col,.5);
        REJECT(files.finish(Outcome::Completed,bad,{},error));
    }
    for (const int tick : {799,800,807,808,2399,2400,2407,2408}) {
        bad = data;
        put(bad,tick,8,.25);
        REJECT(files.finish(Outcome::Failed,bad.left((tick+1)*row),"partial",error));
    }
    CHECK(files.artifactSha256().isEmpty() && !QFileInfo::exists(dir+"/receipt.json"));
    OK(files.finish(Outcome::Completed,data,{},error));
    CHECK(files.artifactSha256() == fileDigest(dir+"/output/manifest.json"));
    const auto metadata = readObject(dir+"/output/manifest.json");
    CHECK(metadata.value("requestSha256") == fileDigest(dir+"/request.json"));
    CHECK(metadata.value("traceSha256") == digest(data) && metadata.value("ticks") == 3200);
    const auto receipt = readLimited(dir+"/receipt.json",65536);
    REJECT(files.finish(Outcome::Cancelled,{}, {},error));
    REJECT(saveResult(dir,initial,Outcome::Completed,data,{},error));
    CHECK(readLimited(dir+"/receipt.json",65536) == receipt);
    replace(dir+"/snapshot/foreign.xml","foreign");
    unpublished(dir);
    CHECK(QFile::remove(dir+"/snapshot/foreign.xml"));
    for (const QString name : {"snapshot/Model_00.xml","snapshot/Parameters_00.xml","request.json","inputs.json",
                              "output/trace.bin","output/manifest.json","receipt.json"}) {
        const auto file = dir + "/" + name;
        const auto original = readLimited(file,1024*1024);
        CHECK(!original.isEmpty());
        bad = original;
        bad[0] = char(bad.at(0)^1);
        replace(file,bad);
        unpublished(dir);
        replace(file,original);
    }
    ExperimentRecord verified;
    QByteArray stored;
    OK(ApplicationFiles::verify(dir,verified,stored,error));
    CHECK(stored == data && verified.result && verified.result->artifactSha256 == files.artifactSha256());
    CHECK(verified.result->channels[0].completedTicks == 3200 && verified.result->outcome == Outcome::Completed);
    return verified;
}

void interruption(const QString& project, const QByteArray& data, const ExperimentRecord& first)
{
    QString error;
    const auto source = descriptor();
    for (int count : {0,801,3199,3200}) {
        const auto outcome = count<3200 ? Outcome::Cancelled : Outcome::Failed;
        ApplicationFiles files(model,parameters);
        OK(files.begin(source,Interface::Browser,project,error));
        OK(files.finish(outcome,data.left(count*row),"interrupted",error));
        ExperimentRecord reread;
        QByteArray stored;
        OK(ApplicationFiles::verify(files.directory(),reread,stored,error));
        CHECK(reread.run.initiatedBy == Interface::Browser && reread.run.runId != first.run.runId);
        CHECK(reread.run.ownerId == first.run.ownerId && reread.run.instance.machineId == first.run.instance.machineId);
        CHECK(reread.result->outcome == outcome && reread.result->channels[0].completedTicks == quint64(count));
        CHECK(stored == data.left(count*row) && reread.result->diagnostic == "interrupted");
        CHECK(QFile::remove(files.directory()+"/output/trace.bin"));
        unpublished(files.directory());
    }
    for (const QString name : {"inputs.json","snapshot/Model_00.xml","request.json","receipt.json"}) {
        ApplicationFiles files(model,parameters);
        OK(files.begin(source,Interface::Window,project,error));
        const auto file = files.directory()+"/"+name;
        replace(file,"other data");
        REJECT(files.finish(Outcome::Completed,data,{},error));
        CHECK(readLimited(file,128) == "other data" && files.artifactSha256().isEmpty());
        unpublished(files.directory());
    }
    ApplicationFiles files(model,parameters);
    OK(files.begin(source,Interface::Window,project,error));
    CHECK(QDir(files.directory()).mkdir("output"));
    replace(files.directory()+"/output/trace.bin",data);
    REJECT(files.finish(Outcome::Completed,data,{},error));
    unpublished(files.directory());
    const auto identity = QFileInfo(files.directory()).absolutePath()+"/identity.json";
    replace(identity,"broken");
    ApplicationFiles more(model,parameters);
    REJECT(more.begin(source,Interface::Window,project,error));
    CHECK(readLimited(identity,128) == "broken" && QFile::remove(identity));
    REJECT(more.begin(source,Interface::Window,project,error));
    CHECK(!QFileInfo::exists(identity));
}
} // namespace

int main(int argc, char** argv)
{
    QCoreApplication app(argc,argv);
    QCoreApplication::setApplicationVersion("test-01");
    QTemporaryDir temporary;
    try {
        CHECK(temporary.isValid());
        const auto root = temporary.filePath("runs");
        const auto project = temporary.filePath("project");
        CHECK(QDir().mkdir(project));
        replace(project + "/Model_00.xml","unsaved changes are only in memory");
        storage(root);
        invalidInputs(root,project);
        const auto data = sample();
        const auto first = completed(root,project,data);
        interruption(project,data,first);
        CHECK(QDir(project).entryList(QDir::AllEntries|QDir::NoDotAndDotDot) == QStringList{"Model_00.xml"});
        CHECK(readLimited(project + "/Model_00.xml",256) == "unsaved changes are only in memory");
        std::printf("ApplicationFilesTest passed (Qt %s)\n",qVersion());
        return 0;
    } catch (const std::exception& e) {
        std::fprintf(stderr,"%s\n",e.what());
        return 1;
    }
}

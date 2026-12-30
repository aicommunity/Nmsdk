#include "ApplicationFiles.h"
#include "DesignerSource.h"
#include "RunFiles.h"

#include <QCoreApplication>
#include <QDir>
#include <QFile>
#include <QJsonDocument>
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

void unpublished(const QString& dir, const Fig5Schedule* expected = nullptr)
{
    QString error;
    ExperimentRecord item;
    item.run.runId = 99;
    QByteArray data("unchanged");
    Id uncertain = 42;
    REJECT(ApplicationFiles::verify(dir,item,data,error,expected,&uncertain));
    CHECK(item.run.runId == 99 && data == "unchanged" && uncertain == 42);
}

QString engineDigest()
{
    static const QString sha = fileDigest(QCoreApplication::applicationFilePath());
    CHECK(!sha.isEmpty());
    return sha;
}

void refuseArchive(const QString& dir, const QString& engine = engineDigest())
{
    ExperimentRecord item;
    item.run.runId = 99;
    QByteArray data("unchanged");
    Fig5Schedule list(1);
    list.front().commandId = 42;
    QString error;
    REJECT(ApplicationFiles::verifyArchive(dir,engine,item,data,list,error));
    CHECK(item.run.runId == 99 && data == "unchanged" && list.size() == 1 && list.front().commandId == 42);
}

QString newCommand()
{
    return QUuid::createUuid().toString(QUuid::WithoutBraces);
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
    CHECK(!files.original() && files.originalStimuli().isEmpty() && files.receiptSha256().isEmpty());
    REJECT(files.begin(source,Interface::Browser,project,error));
    CHECK(dir == files.directory());
    ExperimentRecord initial;
    CHECK(readRecord(readLimited(dir+"/request.json",65536),initial) == RecordError::None);
    CHECK(!initial.result && initial.run.instance.instanceId == (std::numeric_limits<Id>::max)());
    CHECK(initial.run.execution == Execution::Application && initial.run.initiatedBy == Interface::Window);
    CHECK(initial.run.mode == ExperimentMode::Fixed && initial.initial.source == source);
    CHECK(initial.channels.front().controls.empty());
    auto other = Fig5Journal::begin(initial,.5,error);
    CHECK(other);
    REJECT(files.saveSchedule(*other,newCommand(),error));
    other->cancel();
    REJECT(files.finish(Outcome::Cancelled,{},{},error,&*other));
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
    CHECK(files.receiptSha256() == fileDigest(dir+"/receipt.json"));
    CHECK(files.artifactSha256() == fileDigest(dir+"/output/manifest.json"));
    const auto metadata = readObject(dir+"/output/manifest.json");
    CHECK(metadata.value("version") == 1 && !metadata.contains("journalSha256") &&
          !metadata.contains("scheduleSha256") && !QFileInfo::exists(dir+"/output/schedule.json"));
    const Fig5Schedule empty;
    unpublished(dir,&empty);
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

Fig5Schedule commands(const ExperimentRecord& initial)
{
    const auto run = initial.run.runId;
    const auto channel = initial.channels.front().channelId;
    const Control control{"PGenerator","Amplitude","1"};
    // Both same-tick order and the ineffective assignment at 802 matter.
    return {{94,run,channel,Actor::Window,control,800,.25},
            {91,run,channel,Actor::Browser,control,800,.75},
            {92,run,channel,Actor::Browser,control,801,.5},
            {93,run,channel,Actor::Window,control,802,.5}};
}

Fig5Schedule uiCommands(const ExperimentRecord& initial)
{
    const auto list = commands(initial);
    // The last physical write was requested first. Application command
    // numbers identify the UUID in submission order, even after sorting.
    Fig5Schedule ui{list[3],list[0],list[1],list[2]};
    for (std::size_t n = 0; n < ui.size(); ++n) ui[n].commandId = n+1;
    return ui;
}

QByteArray encoded(const ExperimentRecord& item)
{
    QByteArray bytes;
    CHECK(writeRecord(item,bytes) == RecordError::None);
    return bytes;
}

void approve(ApplicationFiles& files, Fig5Journal& journal, const Fig5Schedule& list)
{
    QString error;
    const auto path = files.directory()+"/approved.json";
    QJsonArray ids;
    Fig5Schedule prefix;
    const auto stored = [&] {
        const QJsonObject expected{{"version",1},{"runId",files.runId()},
           {"requestSha256",fileDigest(files.directory()+"/request.json")},
           {"commands",ids},{"schedule",encodeSchedule(prefix)}};
        CHECK(readLimited(path,65536) == compact(expected));
        CHECK(!QFileInfo::exists(files.directory()+"/output") &&
              !QFileInfo::exists(files.directory()+"/binding.json") &&
              !QFileInfo::exists(files.directory()+"/receipt.json"));
    };
    stored();
    REJECT(files.saveSchedule(journal,newCommand(),error));
    for (const auto& c : list) {
        CHECK(journal.submit(c) == Fig5Decision::Queued);
        const auto uuid = newCommand();
        REJECT(files.saveSchedule(journal,"bad",error));
        REJECT(files.saveSchedule(journal,files.initial().initial.source.value("command").toString(),error));
        if (!ids.isEmpty()) REJECT(files.saveSchedule(journal,ids.first().toString(),error));
        stored();
        OK(files.saveSchedule(journal,uuid,error));
        ids.append(uuid);
        prefix.push_back(c);
        stored();
        OK(files.saveSchedule(journal,uuid,error));
        REJECT(files.saveSchedule(journal,newCommand(),error));
        stored();
    }
}

// Neither the owner object nor the journal is alive when this reader opens the archive.
void reopened(const QString& dir, const ExperimentRecord& original, const QByteArray& trace, bool ui = false)
{
    const bool interactive = original.run.mode == ExperimentMode::Interactive;
    const auto expected = ui ? uiCommands(original) : interactive ? commands(original) : Fig5Schedule{};
    const auto path = dir+"/approved.json";
    const auto anchor = dir+"/binding.json";
    const auto bound = readLimited(anchor,1024);
    QJsonObject binding{{"version",1},{"runId",QString::number(original.run.runId)},
                        {"requestSha256",fileDigest(dir+"/request.json")},
                        {"receiptSha256",fileDigest(dir+"/receipt.json")}};
    if (interactive) binding.insert("approvedSha256",fileDigest(path));
    CHECK(bound == compact(binding));
    const auto accept = [&] {
        ExperimentRecord item;
        QByteArray data;
        Fig5Schedule list(1);
        QString error;
        OK(ApplicationFiles::verifyArchive(dir,engineDigest(),item,data,list,error));
        CHECK(encoded(item) == encoded(original) && data == trace);
        CHECK(QJsonDocument(encodeSchedule(list)).toJson() == QJsonDocument(encodeSchedule(expected)).toJson());
    };
    accept();
    refuseArchive(dir,digest("different executable"));
    refuseArchive(dir,{});
    CHECK(QFile::remove(anchor));
    refuseArchive(dir);
    // Earlier runs can still be checked with the original trusted list.
    QString error;
    QByteArray data;
    ExperimentRecord item;
    OK(ApplicationFiles::verify(dir,item,data,error,interactive ? &expected : nullptr));
    replace(anchor,bound);
    if (interactive) {
        const auto approval = readObject(path);
        CHECK(QFile::remove(path));
        refuseArchive(dir);
        const auto ids = approval.value("commands").toArray();
        CHECK(ids.size() == 4);
        const auto tamper = [&](QJsonArray changed, bool rehash) {
            auto doc = approval;
            doc.insert("commands",changed);
            replace(path,compact(doc));
            if (rehash) {
                auto modified = binding;
                modified.insert("approvedSha256",fileDigest(path));
                replace(anchor,compact(modified));
            }
            refuseArchive(dir);
            replace(anchor,bound);
        };
        auto modified = ids;
        modified.removeLast();
        tamper(modified,true);
        modified = ids;
        modified.replace(0,ids.at(1));
        tamper(modified,true);
        modified.replace(1,ids.at(0));
        tamper(modified,false); // Distinct valid UUIDs, reordered after publication.
        modified = ids;
        modified.replace(0,original.initial.source.value("command"));
        tamper(modified,true);
        replace(path,compact(approval));
    } else {
        CHECK(!QFileInfo::exists(path));
        replace(path,"{}");
        refuseArchive(dir);
        CHECK(QFile::remove(path));
        // A v1 fixed manifest does not cover this field. The independent
        // binding must still identify the exact receipt that was issued.
        auto fake = original;
        fake.result->diagnostic = "other receipt";
        replace(dir+"/receipt.json",encoded(fake));
        OK(ApplicationFiles::verify(dir,item,data,error));
        refuseArchive(dir);
        replace(dir+"/receipt.json",encoded(original));
    }
    accept();
}

void tampering(const QString& dir, const Fig5Schedule& approved, const ExperimentRecord& original,
               const QByteArray& trace)
{
    const auto output = dir + "/output/";
    const auto metadata = readObject(output+"manifest.json");
    auto rewrite = [&](ExperimentRecord item, const Fig5Schedule& list, const QByteArray& data) {
        const auto schedule = QJsonDocument(encodeSchedule(list)).toJson(QJsonDocument::Compact);
        auto applied = item;
        applied.result.reset();
        auto manifest = metadata;
        manifest.insert("traceSha256",digest(data));
        manifest.insert("journalSha256",digest(encoded(applied)));
        manifest.insert("scheduleSha256",digest(schedule));
        item.result->artifactSha256 = digest(compact(manifest));
        replace(output+"schedule.json",schedule);
        replace(output+"trace.bin",data);
        replace(output+"manifest.json",compact(manifest));
        replace(dir+"/receipt.json",encoded(item));
    };
    // Even internally consistent replacements must match the independent
    // approvals. Neither change below is visible in the nine output signals.
    auto fake = original;
    auto list = approved;
    fake.changes.pop_back();
    list.pop_back();
    rewrite(fake,list,trace);
    unpublished(dir,&approved);
    refuseArchive(dir);
    fake = original;
    list = approved;
    fake.changes.front().actor = list.front().actor = Actor::Browser;
    rewrite(fake,list,trace);
    unpublished(dir,&approved);
    refuseArchive(dir);
    auto wrong = trace;
    put(wrong,801,8,.5);
    rewrite(original,approved,wrong);
    unpublished(dir,&approved);
    refuseArchive(dir);
    wrong = trace;
    put(wrong,131,2,-0.75); // Plausible output, all downstream hashes recomputed.
    rewrite(original,approved,wrong);
    refuseArchive(dir);
    rewrite(original,approved,trace);
    QString error;
    ExperimentRecord restored;
    QByteArray data;
    OK(ApplicationFiles::verify(dir,restored,data,error,&approved));
    CHECK(data == trace && encoded(restored) == encoded(original));
    CHECK(QFile::remove(output+"schedule.json"));
    unpublished(dir,&approved);
}

ExperimentRecord interactive(const QString& project, const QByteArray& trace, bool ui = false)
{
    QString error;
    {
        ApplicationFiles pending(model,parameters);
        REJECT(pending.preparationFailed(error));
        OK(pending.begin(descriptor(),Interface::Browser,project,error,ExperimentMode::Interactive));
        OK(pending.preparationFailed(error));
        ExperimentRecord reread;
        QByteArray stored;
        const Fig5Schedule empty;
        OK(ApplicationFiles::verify(pending.directory(),reread,stored,error,&empty));
        refuseArchive(pending.directory());
        CHECK(reread.result && reread.result->outcome == Outcome::Failed &&
              reread.result->diagnostic == "calculation_failed" && reread.changes.empty() && stored.isEmpty());
        REJECT(pending.preparationFailed(error));
    }
    ApplicationFiles files(model,parameters);
    OK(files.begin(descriptor(),Interface::Browser,project,error,ExperimentMode::Interactive));
    const auto& initial = files.initial();
    const auto dir = files.directory();
    CHECK(initial.run.mode == ExperimentMode::Interactive && initial.run.execution == Execution::Application);
    CHECK(initial.channels.front().controls.size() == 1 && fig5AmplitudeControl(initial.channels.front().controls[0]));
    CHECK(encoded(initial) == readLimited(dir+"/request.json",65536));
    const auto expected = ui ? uiCommands(initial) : commands(initial);
    auto journal = Fig5Journal::begin(initial,.5,error);
    CHECK(journal);
    approve(files,*journal,expected);
    REJECT(files.finish(Outcome::Cancelled,{},{},error));
    REJECT(files.finish(Outcome::Cancelled,{},{},error,&*journal));
    auto foreign = initial;
    foreign.initial.engineSha256 = digest("another engine");
    auto other = Fig5Journal::begin(foreign,.5,error);
    CHECK(other);
    other->cancel();
    REJECT(files.finish(Outcome::Cancelled,{},{},error,&*other));
    double amplitude = .5;
    for (quint64 tick=0; tick<3200; ++tick)
        OK(journal->advance(tick,[&]{return amplitude;},[&](double v){amplitude=v; return true;},
                            []{return true;},error));
    REJECT(files.finish(Outcome::Completed,sample(),{},error,&*journal));
    CHECK(error.contains("PGenerator.Output at tick 800"));
    REJECT(files.finish(Outcome::Cancelled,trace.left(801*row),{},error,&*journal));
    CHECK(!QFileInfo::exists(dir+"/output") && !QFileInfo::exists(dir+"/receipt.json"));
    OK(files.finish(Outcome::Completed,trace,{},error,&*journal));
    CHECK(files.receiptSha256() == fileDigest(dir+"/receipt.json") && files.originalStimuli().isEmpty());
    const auto manifest = readObject(dir+"/output/manifest.json");
    CHECK(manifest.value("version") == 2 && manifest.value("outcome") == "completed" &&
          manifest.value("journalSha256") == digest(encoded(journal->record())) &&
          manifest.value("requestSha256") == digest(encoded(initial)) &&
          manifest.value("scheduleSha256") == fileDigest(dir+"/output/schedule.json") &&
          manifest.value("diagnosticSha256") == digest({}) && !manifest.contains("unconfirmed"));
    unpublished(dir);
    ExperimentRecord verified;
    QByteArray stored;
    Id uncertain = 42;
    OK(ApplicationFiles::verify(dir,verified,stored,error,&expected,&uncertain));
    CHECK(!uncertain && stored == trace && verified.result->artifactSha256 == files.artifactSha256());
    CHECK(verified.changes.size() == 4 && verified.changes[0].commandId == (ui ? 2u : 94u) &&
          verified.changes[1].commandId == (ui ? 3u : 91u) && verified.changes[3].previous == verified.changes[3].accepted);
    REJECT(files.finish(Outcome::Completed,trace,{},error,&*journal));
    return verified;
}

void boundaries(const QString& project, const QByteArray& data)
{
    QString error;
    enum Stop { Empty, Cancel, Readback, Step };
    for (auto stop : {Empty,Cancel,Readback,Step}) {
        ApplicationFiles files(model,parameters);
        OK(files.begin(descriptor(),Interface::Window,project,error,ExperimentMode::Interactive));
        const auto& initial = files.initial();
        const auto list = stop == Empty ? Fig5Schedule{} : commands(initial);
        auto journal = Fig5Journal::begin(initial,.5,error);
        CHECK(journal);
        approve(files,*journal,list);
        double amplitude = .5;
        const auto advance = [&] {
            const auto tick = journal->completedTicks();
            return journal->advance(tick,[&]{return amplitude;},[&](double v){
                if (stop != Readback || v != .75) amplitude = v;
                return true;
            },[&]{return stop != Step || tick != 800;},error);
        };
        const int count = stop == Empty ? 0 : stop == Cancel ? 801 : 800;
        for (int i=0; i<count; ++i) OK(advance());
        const auto outcome = stop == Readback || stop == Step ? Outcome::Failed : Outcome::Cancelled;
        auto trace = data.left(count*row);
        if (count > 800) put(trace,800,8,.75);
        QString diagnostic;
        if (outcome == Outcome::Failed) {
            REJECT(advance());
            diagnostic = error;
            REJECT(files.finish(Outcome::Cancelled,trace,{},error,&*journal));
        } else journal->cancel();
        OK(files.finish(outcome,trace,diagnostic,error,&*journal));
        ExperimentRecord reread;
        QByteArray bytes;
        Id uncertain = 42;
        const auto dir = files.directory();
        OK(ApplicationFiles::verify(dir,reread,bytes,error,&list,&uncertain));
        refuseArchive(dir);
        CHECK(bytes == trace && reread.result->channels.front().completedTicks == quint64(count));
        CHECK(reread.result->outcome == outcome && reread.result->diagnostic == diagnostic);
        CHECK(uncertain == (stop == Readback ? 91u : 0u));
        CHECK(reread.changes.size() == (stop == Empty ? 0u : stop == Readback ? 1u : 2u));
        const auto path = dir+"/output/manifest.json";
        auto manifest = readObject(path);
        CHECK(manifest.value("diagnosticSha256") == digest(diagnostic.toUtf8()));
        CHECK(manifest.contains("unconfirmed") == (stop == Readback));
        if (stop == Readback) {
            CHECK(manifest.value("unconfirmed") == "91");
            manifest.insert("unconfirmed","94"); // Already confirmed on the same boundary.
            reread.result->artifactSha256 = digest(compact(manifest));
            replace(path,compact(manifest));
            replace(dir+"/receipt.json",encoded(reread));
            unpublished(dir,&list);
        }
    }
}

void interruptedApproval(const QString& project)
{
    QString error;
    for (bool lost : {false,true}) {
        ApplicationFiles files(model,parameters);
        OK(files.begin(descriptor(),Interface::Browser,project,error,ExperimentMode::Interactive));
        const auto dir = files.directory();
        const auto path = dir+"/approved.json";
        const auto list = commands(files.initial());
        auto journal = Fig5Journal::begin(files.initial(),.5,error);
        CHECK(journal);
        const auto first = newCommand();
        CHECK(journal->submit(list[0]) == Fig5Decision::Queued);
        OK(files.saveSchedule(*journal,first,error));
        const auto before = readLimited(path,65536);

        auto changed = Fig5Journal::begin(files.initial(),.5,error);
        CHECK(changed);
        auto wrong = list.front();
        wrong.actor = Actor::Browser;
        CHECK(changed->submit(wrong) == Fig5Decision::Queued);
        REJECT(files.saveSchedule(*changed,first,error));
        CHECK(changed->submit(list[1]) == Fig5Decision::Queued);
        REJECT(files.saveSchedule(*changed,newCommand(),error));
        CHECK(readLimited(path,65536) == before);

        CHECK(journal->submit(list[1]) == Fig5Decision::Queued);
        if (lost) {
            const auto uuid = newCommand();
            CHECK(QFile::remove(path) && QDir().mkdir(path));
            REJECT(files.saveSchedule(*journal,uuid,error));
            CHECK(QDir().rmdir(path));
            replace(path,before);
            REJECT(files.saveSchedule(*journal,uuid,error)); // A restored file cannot undo the failed write.
        } else {
            CHECK(journal->submit(list[2]) == Fig5Decision::Queued);
            REJECT(files.saveSchedule(*journal,newCommand(),error)); // Skipped an acknowledgement.
        }
        journal->cancel();
        REJECT(files.finish(Outcome::Cancelled,{},{},error,&*journal));
        REJECT(files.finish(Outcome::Failed,{},"storage_failed",error,&*journal));
        CHECK(readLimited(path,65536) == before && files.artifactSha256().isEmpty() &&
              !QFileInfo::exists(dir+"/receipt.json") && !QFileInfo::exists(dir+"/binding.json") &&
              !QFileInfo::exists(dir+"/output"));
        refuseArchive(dir);
    }
}

void rejectReplay(const QString& dir, const QString& engine = engineDigest())
{
    QString error;
    ApplicationReplayResult result;
    result.record.run.runId = 99;
    result.trace = "unchanged";
    result.unconfirmed = 42;
    REJECT(ApplicationFiles::verifyReplay(dir,engine,result,error));
    CHECK(result.record.run.runId == 99 && result.trace == "unchanged" && result.unconfirmed == 42);
}

void replaySelection(const QString& root, const QString& project, const ExperimentRecord& first)
{
    QString error, pin;
    ExperimentRecord item;
    const auto id = QString::number(first.run.runId);
    const auto dir = root+"/"+id;
    const auto absent = root+"-absent";
    storage(absent);
    REJECT(ApplicationFiles::inspectOriginal(id,item,pin,error));
    CHECK(!QFileInfo::exists(absent));
    storage(root);
    OK(ApplicationFiles::inspectOriginal(id,item,pin,error));
    CHECK(pin == digest(encoded(first)) && encoded(item) == encoded(first));
    REJECT(ApplicationFiles::inspectOriginal("../"+id,item,pin,error));
    CHECK(pin == digest(encoded(first)) && encoded(item) == encoded(first));
    const auto contents = QDir(root).entryList();
    ApplicationFiles invalid(model,parameters);
    REJECT(invalid.beginReplay(id,digest("wrong"),"33",Interface::Browser,project,error));
    REJECT(invalid.beginReplay(id,pin,"0",Interface::Browser,project,error));
    REJECT(invalid.beginReplay(id,pin,"33",Interface::Browser,dir,error));
    REJECT(invalid.beginReplay("0"+id,pin,"33",Interface::Browser,project,error));
    ApplicationFiles changedModel(model+" ",parameters), changedParameters(model,parameters+" ");
    REJECT(changedModel.beginReplay(id,pin,"33",Interface::Browser,project,error));
    REJECT(changedParameters.beginReplay(id,pin,"33",Interface::Browser,project,error));

    // Simulate a different valid receipt between review and execution in
    // this disposable fixture. A fixed v1 artifact digest would not notice.
    const auto bound = readObject(dir+"/binding.json");
    auto other = first;
    other.result->diagnostic = "other original";
    auto rebound = bound;
    rebound.insert("receiptSha256",digest(encoded(other)));
    replace(dir+"/receipt.json",encoded(other));
    replace(dir+"/binding.json",compact(rebound));
    QString newPin;
    OK(ApplicationFiles::inspectOriginal(id,item,newPin,error));
    CHECK(newPin != pin && item.result->artifactSha256 == first.result->artifactSha256);
    REJECT(invalid.beginReplay(id,pin,"33",Interface::Browser,project,error));
    CHECK(error.contains("after review") && invalid.directory().isEmpty() && !invalid.original());
    replace(dir+"/receipt.json",encoded(first));
    replace(dir+"/binding.json",compact(bound));
    CHECK(QDir(root).entryList() == contents);
    rejectReplay(dir);
}

void replayRuns(const QString& root, const QString& project, const ExperimentRecord& first,
                const QByteArray& trace)
{
    const auto id = QString::number(first.run.runId);
    const auto primary = root+"/"+id;
    const auto interactive = first.run.mode == ExperimentMode::Interactive;
    QString pin, error;
    ExperimentRecord reviewed;
    OK(ApplicationFiles::inspectOriginal(id,reviewed,pin,error));
    CHECK(encoded(reviewed) == encoded(first) && pin == fileDigest(primary+"/receipt.json"));
    QJsonArray stimuli;
    if (interactive) {
        const auto ids = readObject(primary+"/approved.json").value("commands").toArray();
        for (const auto& c : uiCommands(first))
            stimuli.append(QJsonObject{{"command",ids.at(int(c.commandId)-1)},
                {"actor",c.actor == Actor::Window ? "window" : "browser"},{"tick",int(c.tick)},{"amplitude",c.value}});
        CHECK(stimuli.first().toObject().value("tick") == 802 && first.changes.front().completedTicks == 800);
        ApplicationFiles conflict(model,parameters);
        const auto before = QDir(root).entryList();
        REJECT(conflict.beginReplay(id,pin,"27",Interface::Browser,project,error,ids.first().toString()));
        CHECK(error == "command_conflict" && conflict.directory().isEmpty() && before == QDir(root).entryList());
    }

    enum Case { Same, Different, Cancelled, Preparation, WriteFailure };
    for (auto test : {Same,Different,Cancelled,Preparation,WriteFailure}) {
        if (test == WriteFailure && !interactive) continue;
        const auto instance = test == Same ? QString::number(first.run.instance.instanceId) : QStringLiteral("27");
        const auto count = test == Preparation ? 0 : test == WriteFailure ? 800 : test == Cancelled ? 801 : 3200;
        const auto outcome = test == Cancelled ? Outcome::Cancelled :
            count < 3200 ? Outcome::Failed : Outcome::Completed;
        auto data = trace.left(count*row);
        if (test == Different) {
            put(data,23,2,.75);
            put(data,123,5,.25);
        }
        QString dir, newId;
        ApplicationReplayResult issued;
        {
            ApplicationFiles files(model,parameters);
            OK(files.beginReplay(id,pin,instance,Interface::Browser,project,error));
            dir = files.directory();
            newId = files.runId();
            CHECK(files.original() && encoded(*files.original()) == encoded(first) && !files.replayResult());
            CHECK(files.receiptSha256().isEmpty() && files.originalStimuli() == stimuli);
            REJECT(files.beginReplay(id,pin,instance,Interface::Browser,project,error));
            const auto& job = files.initial();
            CHECK(newId != id && designer::validId(newId) && dir == root+"/"+newId);
            CHECK(job.run.replayOf == first.run.runId && job.run.instance.instanceId == instance.toULongLong());
            CHECK(job.run.mode == first.run.mode && job.run.execution == Execution::Application &&
                  job.run.initiatedBy == Interface::Browser && job.changes.empty() && !job.result);
            CHECK(designer::sameSource(job.initial.source,first.initial.source) &&
                  job.initial.snapshotSha256 == first.initial.snapshotSha256 && job.initial.engineSha256 == engineDigest());
            for (const QString name : {"/inputs.json","/snapshot/Model_00.xml","/snapshot/Parameters_00.xml"})
                CHECK(fileDigest(dir+name) == fileDigest(primary+name));
            CHECK(readLimited(dir+"/request.json",65536) == encoded(job));
            CHECK(readObject(dir+"/approval.json").value("originalReceiptSha256") == pin);
            CHECK(!QFileInfo::exists(dir+"/receipt.json") && !QFileInfo::exists(dir+"/binding.json"));
            CHECK(!Fig5Journal::begin(job,.5,error));
            REJECT(files.finish(Outcome::Cancelled,{},{},error));
            if (test == Preparation) {
                OK(files.preparationFailed(error));
            } else {
                auto journal = Fig5Journal::beginReplay(*files.original(),job,.5,error);
                CHECK(journal && journal->commandCount() == first.changes.size());
                CHECK(journal->submit(commands(job).front()) == Fig5Decision::Forbidden);
                REJECT(files.saveSchedule(*journal,newCommand(),error));
                if (interactive && test == Cancelled) {
                    // Pending, so the applied prefix cannot reveal this swap.
                    auto wrong = first;
                    wrong.changes.back().commandId = 52;
                    auto foreign = Fig5Journal::beginReplay(wrong,job,.5,error);
                    CHECK(foreign);
                    foreign->cancel();
                    REJECT(files.finish(Outcome::Cancelled,{},{},error,&*foreign));
                }
                double level = .5;
                const auto advance = [&] {
                    return journal->advance(journal->completedTicks(),[&]{return level;},
                        [&](double v){level = v; return test != WriteFailure || v != .75;},
                        []{return true;},error);
                };
                for (int i = 0; i < count; ++i) OK(advance());
                if (test == Cancelled) journal->cancel();
                if (test == WriteFailure) REJECT(advance());
                const auto diagnostic = test == WriteFailure ? QStringLiteral("write not confirmed") : QString{};
                if (test == Same) {
                    const auto path = dir+"/approval.json";
                    const auto old = readLimited(path,65536);
                    replace(path,old+" ");
                    REJECT(files.finish(outcome,data,diagnostic,error,&*journal));
                    CHECK(!QFileInfo::exists(dir+"/receipt.json") && !files.replayResult());
                    replace(path,old);
                }
                OK(files.finish(outcome,data,diagnostic,error,&*journal));
                REJECT(files.finish(outcome,data,diagnostic,error,&*journal));
            }
            CHECK(files.replayResult());
            CHECK(files.receiptSha256() == fileDigest(dir+"/receipt.json") && files.originalStimuli() == stimuli);
            issued = *files.replayResult();
            CHECK(issued.record.result && issued.record.result->outcome == outcome && issued.trace == data);
            CHECK(issued.record.result->artifactSha256 == files.artifactSha256() &&
                  files.artifactSha256() == fileDigest(dir+"/output/manifest.json"));
            CHECK(issued.matches == (test == Same) &&
                  issued.unconfirmed == (test == WriteFailure ? first.changes[1].commandId : 0u));
            CHECK(issued.firstDifference.message().isEmpty() == (test != Different));
            if (test == Different) CHECK(issued.firstDifference.tick == 23 &&
                                         issued.firstDifference.signal == "CSNM.Output[0]");
            const auto n = !interactive || test == Preparation ? 0u : test == WriteFailure ? 1u :
                           test == Cancelled ? 2u : 4u;
            CHECK(issued.record.changes.size() == n);
            for (std::size_t i = 0; i < n; ++i) {
                const auto& event = issued.record.changes[i];
                CHECK(event.actor == Actor::Replay && event.runId == job.run.runId &&
                      event.commandId == first.changes[i].commandId);
            }
        }
        ApplicationReplayResult opened;
        OK(ApplicationFiles::verifyReplay(dir,engineDigest(),opened,error));
        CHECK(opened.matches == issued.matches && opened.trace == data && opened.unconfirmed == issued.unconfirmed);
        CHECK(opened.firstDifference.message() == issued.firstDifference.message() &&
              encoded(opened.record) == encoded(issued.record));
        const auto metadata = readObject(dir+"/output/manifest.json");
        CHECK(metadata.value("version") == 3 && metadata.value("matches") == issued.matches &&
              metadata.value("firstDifference") == issued.firstDifference.message() &&
              metadata.value("approvalSha256") == fileDigest(dir+"/approval.json"));
        CHECK(readObject(dir+"/binding.json").value("receiptSha256") == fileDigest(dir+"/receipt.json"));
        refuseArchive(dir);
        unpublished(dir);
        QString ignored;
        REJECT(ApplicationFiles::inspectOriginal(newId,reviewed,ignored,error));
        rejectReplay(dir,digest("another engine"));
        if (test == Different) {
            // Even a coherent but false positive written to all three result
            // documents must fail an independent comparison on reopening.
            auto fake = metadata;
            fake.insert("matches",true);
            fake.insert("firstDifference","");
            auto changed = issued.record;
            changed.result->artifactSha256 = digest(compact(fake));
            const auto binding = readObject(dir+"/binding.json");
            auto rebound = binding;
            rebound.insert("receiptSha256",digest(encoded(changed)));
            replace(dir+"/output/manifest.json",compact(fake));
            replace(dir+"/receipt.json",encoded(changed));
            rejectReplay(dir);
            replace(dir+"/binding.json",compact(rebound));
            rejectReplay(dir);
            replace(dir+"/output/manifest.json",compact(metadata));
            replace(dir+"/receipt.json",encoded(issued.record));
            replace(dir+"/binding.json",compact(binding));
            OK(ApplicationFiles::verifyReplay(dir,engineDigest(),opened,error));
            CHECK(!opened.matches && opened.firstDifference.tick == 23);
        }
        if (test != Same) continue;
        for (const auto& path : {dir+"/approval.json",dir+"/request.json",dir+"/inputs.json",
                                 dir+"/snapshot/Model_00.xml",dir+"/snapshot/Parameters_00.xml",
                                 dir+"/output/trace.bin",dir+"/output/schedule.json",dir+"/output/manifest.json",
                                 dir+"/binding.json",dir+"/receipt.json",primary+"/binding.json"}) {
            const auto bytes = readLimited(path,1024*1024);
            CHECK(!bytes.isEmpty());
            replace(path,bytes+" ");
            rejectReplay(dir);
            replace(path,bytes);
        }
        OK(ApplicationFiles::verifyReplay(dir,engineDigest(),opened,error));
        CHECK(opened.matches);
    }
    reopened(primary,first,trace,interactive);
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
    for (const QString name : {"inputs.json","snapshot/Model_00.xml","request.json","receipt.json","binding.json"}) {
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
        reopened(root+"/"+QString::number(first.run.runId),first,data);
        auto trace = data;
        for (int tick=800; tick<808; ++tick) put(trace,tick,8,.75);
        const auto second = interactive(project,trace);
        const auto dir = root+"/"+QString::number(second.run.runId);
        reopened(dir,second,trace);
        // The low-level historical test has non-ordinal IDs. The archive is
        // readable, but exposing them as GUI positions would mislabel actions.
        ApplicationFiles nonOrdinal(model,parameters);
        QString error;
        REJECT(nonOrdinal.beginReplay(QString::number(second.run.runId),digest(encoded(second)),
                                      "27",Interface::Browser,project,error));
        CHECK(error.contains("submission position") && nonOrdinal.directory().isEmpty());
        replaySelection(root,project,first);
        replayRuns(root,project,first,data);
        replayRuns(root,project,interactive(project,trace,true),trace);
        tampering(dir,commands(second),second,trace);
        boundaries(project,data);
        interruptedApproval(project);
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

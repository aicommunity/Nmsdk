#include "Fig5Segments.h"
#include "Fig5Portable.h"
#include "RunFiles.h"

#include <QCoreApplication>
#include <QDir>
#include <QFile>
#include <QFileInfo>
#include <QProcess>
#include <QTemporaryDir>
#include <QtEndian>
#include <algorithm>
#include <cmath>
#include <cstdio>
#include <cstring>
#include <stdexcept>

namespace {
using namespace NMSDK::portal;

void check(bool ok, const QString& why)
{
    if (!ok) throw std::runtime_error(why.toStdString());
}

void invoke(const QString& engine, const QString& dir, const QStringList& arguments, int code)
{
    QProcess process;
    process.setWorkingDirectory(dir);
    process.setStandardInputFile(QProcess::nullDevice());
    process.setProcessChannelMode(QProcess::MergedChannels);
    process.start(engine,arguments);
    if (!process.waitForStarted(10000) || !process.waitForFinished(60000)) {
        process.kill();
        process.waitForFinished(5000);
        check(false,process.errorString() + ": " + QString::fromLocal8Bit(process.readAll()));
    }
    check(process.exitStatus() == QProcess::NormalExit && process.exitCode() == code,
          arguments.first() + " exit " + QString::number(process.exitCode()) + ": " +
          QString::fromLocal8Bit(process.readAll()));
}

void capabilities(const QString& dir, const QString& engine, bool missing)
{
    check(QDir().mkdir(dir),"Cannot create probe directory");
    const QStringList args{"--portal-capabilities",dir};
    invoke(engine,dir,args + QStringList{"--help"},2);
    invoke(engine,dir,{"--portal-capabilities","."},2);
    invoke(engine,dir,args,0);
    const auto report = dir + "/capabilities.json";
    const QJsonObject classes{{"NPGenerator",true},{"NArticleNeuron",!missing},{"UStatisticDoubleMatrix",true}};
    const QJsonObject expected{{"version",1},{"engineSha256",fileDigest(engine)},{"classes",classes}};
    check(readLimited(report,4096) == compact(expected),"Wrong registry or executable digest");
    invoke(engine,dir,args,2);
    check(readLimited(report,4096) == compact(expected),"Probe overwrote a previous response");
}

void rejectMutations(const ExperimentRecord& job)
{
    const auto invalid = [&](auto mutate) {
        auto copy = job;
        mutate(copy);
        check(validateRecord(copy) != RecordError::None,"Unexpectedly accepted a foreign or incomplete profile");
    };
    for (const int ns : {0,1,4}) invalid([&](auto& r){ r.initial.source["ns"] = ns; });
    invalid([](auto& r){ r.initial.source["ns"] = 2.5; });
    invalid([](auto& r){ r.initial.source["ns"] = "2"; });
    invalid([](auto& r){ r.initial.source["amplitude"] = std::nextafter(1.,0.); });
    invalid([](auto& r){ r.initial.source["revision"] = "09007199254740993"; });
    invalid([](auto& r){ r.initial.source["channel"] = "1"; });
    invalid([](auto& r){ r.initial.source.remove("projectSha256"); });
    invalid([](auto& r){ r.initial.source["profileSha256"] = QString(64,'A'); });
    invalid([](auto& r){ r.initial.publication = "neuron:publication:2022"; });
    invalid([](auto& r){ r.initial.experiment = "project:variant:Fig5"; });
    invalid([](auto& r){ r.initial.seed = 0; });
    invalid([](auto& r){ ++r.run.project.revision; });
    invalid([](auto& r){ ++r.run.project.projectId; });
    invalid([](auto& r){ r.run.replayOf = 71; });
    invalid([](auto& r){ r.run.mode = ExperimentMode::Interactive; });
    invalid([](auto& r){ r.run.execution = Execution::Application; });
    invalid([](auto& r){ r.channels[0].channelId = 2; });
    invalid([](auto& r){ r.channels[0].frequencyHz = 4000; });
    invalid([](auto& r){ --r.channels[0].targetTicks; });
    invalid([](auto& r){ r.channels[0].controls.push_back({"PGenerator","Amplitude","1"}); });
}

QByteArray exercise(const QTemporaryDir& workspace, const QString& input,
                    const QString& engine, int ns, bool missing)
{
    const auto dir = workspace.filePath(QString::number(ns));
    const quint64 revision = 9007199254740991ULL + quint64(ns);
    ExperimentRecord job;
    job.run = {Id(ns),Id(10+ns),{5,revision},{32,Id(40+ns)},Interface::Browser,
               Execution::Background,ExperimentMode::Fixed,{}};
    job.initial.experiment = "project:variant:Fig5Segments";
    job.initial.source = fig5SegmentsSource(ns,revision,digest(QByteArray::number(ns)),digest("server"));
    job.channels = {{1,8000.,{},3200}};
    QString error;
    check(createJob(dir,input,engine,job,error),error);
    rejectMutations(job);
    const auto base = portableFig5(input);
    const auto selected = selectedFig5Files(base,ns);
    const auto otherNs = selectedFig5Files(base,5-ns);
    check(approvedFig5Files(selected,ns) && approvedFig5Files(otherNs,5-ns) &&
          selectedFig5Files(base,4).isEmpty() && selectedFig5Files(selected,ns).isEmpty(),
          "Invalid transfer choice");
    check(readFig5Snapshot(dir + "/snapshot",ns) == selected,"Client and server selected different inputs");
    const auto area = dir + "/received";
    check(QDir().mkdir(area),"Cannot create separate test folder");
    auto transferred = job;
    const auto copy = area + '/' + QString::number(ns);
    check(createJob(copy,input,engine,transferred,error,selected),error);
    check(transferred.initial.snapshotSha256 == job.initial.snapshotSha256 &&
          readFig5Snapshot(copy + "/snapshot",ns) == selected,"Different snapshot after transfer");
    auto mixed = selected;
    mixed.insert("Parameters_00.xml",otherNs.value("Parameters_00.xml"));
    auto extra = selected;
    extra.insert("additional.txt",QStringLiteral("unrelated"));
    int index = 0;
    for (const auto& invalid : {base, otherNs, mixed, extra}) {
        const auto bad = area + "/refused" + QString::number(++index);
        check(!approvedFig5Files(invalid,ns) && !createJob(bad,input,engine,transferred,error,invalid) &&
              !QFileInfo::exists(bad + "/snapshot") && !QFileInfo::exists(bad + "/request.json"),
              "Created snapshot from a different model");
    }
    ExperimentRecord reread;
    check(loadJob(dir,reread,error),error);
    check(reread.initial.source == job.initial.source && reread.run.project.revision == revision &&
          reread.initial.engineSha256 == fileDigest(engine),"Lost source binding");
    check(makeWorkingCopy(dir,job,"work",error),error);
    check(saveControl(dir,job,"run","test",error),error);
    for (const auto* name : {"Model_00.xml","Parameters_00.xml"}) {
        const auto path = dir + "/snapshot/" + name;
        const auto xml = readLimited(path,1048576);
        auto expected = readLimited(input + '/' + name,1048576);
        expected.replace("\r\n","\n");
        const auto section = expected.indexOf("<CSNM ");
        const auto count = expected.indexOf(">1</Ns>",section);
        check(section > 0 && count > section && count < expected.indexOf("</CSNM>",section),"Missing CSNM.Ns");
        expected[count+1] = char('0'+ns);
        check(xml == expected,"Unexpected XML edit");
        auto wrong = xml;
        wrong[count+1] = '1';
        check(atomicWrite(path,wrong,error),error);
        check(!loadJob(dir,reread,error) && error.contains("CSNM.Ns"),"Missing count mutation accepted");
        check(readFig5Snapshot(dir + "/snapshot",ns).isEmpty(),"Exported changed model");
        check(atomicWrite(path,xml,error),error);
    }
    const auto work = dir + "/work/Parameters_00.xml";
    auto tampered = readLimited(work,1048576);
    const auto original = tampered;
    tampered.replace(">1</Ns>",">2</Ns>"); // IaF must remain unchanged.
    check(atomicWrite(work,tampered,error),error);
    invoke(engine,dir,{"--portal-run",dir},64);
    check(!QFileInfo::exists(dir + "/started"),"Accepted altered working copy");
    check(atomicWrite(work,original,error),error);
    invoke(engine,dir,{"--portal-run",dir},missing ? 66 : 0);
    check(loadJob(dir,reread,error),error);
    RunResult end;
    QByteArray trace;
    check(loadResult(dir,job,end,trace,error),error);
    if (missing) {
        check(end.outcome == Outcome::Failed && end.channels.front().completedTicks == 0 &&
              trace.isEmpty() && end.diagnostic.contains("NArticleNeuron") &&
              !QFileInfo::exists(dir + "/progress.json"),"Missing class reached execution");
    } else {
        check(end.outcome == Outcome::Completed && trace.size() == 3200*9*8,"Incomplete run");
        auto other = job;
        other.initial.source["profileSha256"] = digest("another server");
        QByteArray unused;
        check(!loadResult(dir,other,end,unused,error),"Accepted receipt for another server profile");
    }
    return trace;
}

void nestedRun(const QTemporaryDir& workspace, const QString& input,
               const QString& engine, int ns, const QByteArray& reference)
{
    const quint64 id = 100 + ns;
    const auto dir = workspace.filePath(QString::number(id));
    const auto base = portableFig5(input);
    const auto files = selectedFig5Files(base,ns,true);
    const auto flat = selectedFig5Files(base,ns);
    check(files.size() == 5 && files.keys() == QStringList{"Data/Model_00.xml","Data/Parameters_00.xml",
           "README.md","View/Interface.xml","project.ini"} && approvedFig5Files(files,ns,true) &&
           !approvedFig5Files(files,ns) && !approvedFig5Files(flat,ns,true),"Wrong nested selection");
    ExperimentRecord job;
    job.run = {id,Id(10+ns),{5,id},{32,Id(40+ns)},Interface::Browser,
               Execution::Background,ExperimentMode::Fixed,{}};
    job.initial.experiment = "project:variant:Fig5Segments";
    job.initial.source = fig5SegmentsSource(ns,id,digest("project"),digest("server"),true);
    job.channels = {{1,8000.,{},3200}};
    QString error;
    auto wrong = job;
    wrong.initial.source["layout"] = "other";
    check(!validFig5Segments(wrong),"Unexpected layout accepted");
    QJsonObject misplaced;
    for (auto it = files.constBegin(); it != files.constEnd(); ++it)
        misplaced.insert(it.key() == "Data/Model_00.xml" ? QStringLiteral("Data/model_00.xml") : it.key(),it.value());
    for (const auto& invalid : {flat,misplaced,selectedFig5Files(base,5-ns,true)}) {
        const auto bad = workspace.filePath("bad-" + digest(compact(invalid)));
        auto copy = job;
        check(!createJob(bad,input,engine,copy,error,invalid) && !QFileInfo::exists(bad + "/snapshot"),
              "Created snapshot with mismatched layout or Ns");
    }
    error.clear();
    check(validFig5Segments(job) && job.initial.source.value("layout") == "nested","Lost nested request");
    check(approvedFig5Files(files,ns,true),"Corrupt selection");
    if (!createJob(dir,input,engine,job,error,files)) check(false,"Create nested job: " + error);
    const auto snapshot = dir + "/snapshot";
    const auto descriptor = readObject(dir + "/inputs.json",65536);
    check(descriptor.value("version") == 4 && descriptor.value("source").toObject() == job.initial.source &&
          readFig5Snapshot(snapshot,ns,true) == files && readFig5Snapshot(snapshot,ns).isEmpty(),
          "Nested manifest missing or layout lost");
    ExperimentRecord reread;
    if (!loadJob(dir,reread,error)) check(false,"Reload: " + error);
    check(reread.initial.source == job.initial.source,"Lost source");
    const auto reject = [&] {
        check(!loadJob(dir,reread,error) && readFig5Snapshot(snapshot,ns,true).isEmpty(),
              "Accepted inconsistent folder or filename");
    };
    // Two renames force an actual case change on both Windows and Linux.
    for (const auto& name : {QString("Data"),QString("View/Interface.xml")}) {
        const auto from = snapshot + '/' + name;
        const auto lower = snapshot + '/' + (name == "Data" ? "data" : "View/interface.xml");
        const auto temp = dir + "/held";
        check(QDir().rename(from,temp),"Cannot move test input");
        reject();
        check(QDir().rename(temp,lower),"Cannot change test name");
        reject();
        check(QDir().rename(lower,temp) && QDir().rename(temp,from),"Cannot restore test input");
    }
    const auto extra = snapshot + "/Data/other.xml";
    check(atomicWrite(extra,"extra",error),error);
    reject();
    check(QFile::rename(extra,dir + "/unused.xml"),"Cannot isolate extra file");
    for (const auto& name : {"project.ini","Data/Parameters_00.xml"}) {
        const auto path = snapshot + "/" + name;
        const auto original = readLimited(path,1048576);
        auto changed = original;
        if (changed.contains("Data/Model_00.xml")) changed.replace("Data/Model_00.xml","Model_00.xml");
        else changed.append(' ');
        check(changed != original && atomicWrite(path,changed,error),error);
        reject();
        check(atomicWrite(path,original,error),error);
    }
    error.clear();
    const auto validation = QStringLiteral("validation-2f917f3e-d90c-4c12-8d16-64a4496002ce");
    check(makeWorkingCopy(dir,job,validation,error) &&
          readFig5Snapshot(dir + '/' + validation,ns,true) == files,error);
    invoke(engine,dir,{"--check-config",validation + "/project.ini"},0);
    check(makeWorkingCopy(dir,job,"work",error) && readFig5Snapshot(dir + "/work",ns,true) == files,error);
    check(saveControl(dir,job,"run","test",error),error);
    invoke(engine,dir,{"--portal-run",dir},0);
    RunResult end;
    QByteArray trace;
    check(loadResult(dir,job,end,trace,error) && end.outcome == Outcome::Completed &&
          trace == reference && readFig5Snapshot(snapshot,ns,true) == files,
          "Nested project changed the experiment or inputs: " + error);
    std::printf("Nested Fig5 Ns=%d files=%s result=%s\n",ns,qPrintable(digest(compact(files))),qPrintable(digest(trace)));
}

void compare(const QByteArray& a, const QByteArray& b)
{
    const auto sample = [](const QByteArray& data, int t, int c) {
        const auto bits = qFromLittleEndian<quint64>(data.constData() + (t*9+c)*8);
        double x;
        std::memcpy(&x,&bits,sizeof(x));
        return x;
    };
    double difference = 0.;
    for (int t = 0; t < 3200; ++t) {
        for (int c : {0,1,5,6,7,8})
            check(sample(a,t,c) == sample(b,t,c),"Clock, IaF or stimulus changed between copies");
        const double pulse = (t >= 800 && t < 808) || (t >= 2400 && t < 2408) ? 1. : 0.;
        check(sample(a,t,8) == pulse,"Wrong input pulse");
        difference = (std::max)(difference,std::abs(sample(a,t,2)-sample(b,t,2)));
    }
    check(difference > 1e-10,"Changing CSNM.Ns had no measurable effect");
    std::printf("Ns=2 SHA256=%s Ns=3 SHA256=%s max |CSNM[0] delta|=%.12g\n",
                qPrintable(digest(a)),qPrintable(digest(b)),difference);
}
} // namespace

int main(int argc, char** argv)
{
    QCoreApplication app(argc,argv);
    const auto args = app.arguments();
    const bool missing = args.size() == 4 && args.last() == "--missing-article";
    if ((!missing && args.size() != 3) || !QDir::isAbsolutePath(args[1]) || !QDir::isAbsolutePath(args[2])) return 2;
    try {
        QTemporaryDir workspace;
        check(workspace.isValid() && verifyOriginalFig5(args[1]),"Missing workspace or Fig5");
        capabilities(workspace.filePath("probe"),args[2],missing);
        const auto a = exercise(workspace,args[1],args[2],2,missing);
        if (!missing) {
            const auto b = exercise(workspace,args[1],args[2],3,false);
            compare(a,b);
            nestedRun(workspace,args[1],args[2],2,a);
            nestedRun(workspace,args[1],args[2],3,b);
        }
        check(verifyOriginalFig5(args[1]),"Original inputs changed");
        std::printf("Fig5SegmentsTest passed, missing article class=%d\n",int(missing));
        return 0;
    } catch (const std::exception& e) {
        std::fprintf(stderr,"Fig5SegmentsTest: %s\n",e.what());
        return 1;
    }
}

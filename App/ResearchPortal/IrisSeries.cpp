#include "IrisSeries.h"
#include "IrisProtocol.h"
#include "RunFiles.h"

#include <QCoreApplication>
#include <QDateTime>
#include <QDir>
#include <QFileInfo>
#include <QLockFile>
#include <QProcess>
#include <QProcessEnvironment>
#include <QRegularExpression>
#include <QRunnable>
#include <QTemporaryDir>
#include <QThread>
#include <utility>

namespace NMSDK::portal {
namespace {

const QStringList inputs={"input_data.txt","Interface.xml","Model_00.xml",
                          "Parameters_00.xml","project.ini","README.md"};

QJsonObject reject(const QString& code)
{
    return {{"ok",false},{"error",code}};
}

bool regularDirectory(const QString& path)
{
    const QFileInfo f(path);
    return f.isDir() && f.isNativePath() && !f.isSymLink() && !f.isRoot() &&
           !path.startsWith("//") && f.canonicalFilePath()==path;
}

bool store(const QString& path,const QJsonObject& value)
{
    QString message;
    return atomicWrite(path,compact(value),message);
}

// The exact template covers both compatibility settings, the order of the
// input vectors, the two patterns and the contents of all six input files.
// Preserve the original bytes in the working copy and its per-file hashes.
QJsonObject readProfile(const QString& folder,bool clean,const QString& copy={})
{
    if (!regularDirectory(folder)) return {};
    if (clean && QDir(folder).entryList(QDir::AllEntries|QDir::NoDotAndDotDot|QDir::Hidden|QDir::System).size()
                 != inputs.size()) return {};
    QByteArray canonical;
    QJsonObject hashes;
    for (const auto& file : inputs) {
        auto bytes=readLimited(folder+"/"+file,65536);
        if (bytes.isEmpty()) return {};
        if (!copy.isEmpty()) {
            QString error;
            if (!atomicWrite(copy+"/"+file,bytes,error)) return {};
        }
        hashes.insert(file,digest(bytes));
        if (!canonical.isEmpty()) canonical.append('\0');
        canonical.append(bytes.replace("\r\n","\n"));
    }
    return digest(canonical)==iris::profileHash ? hashes : QJsonObject{};
}

bool validStart(const QString& dir,const QString& hash)
{
    return readLimited(dir+"/started.json",1024)==compact(QJsonObject{{"requestSha256",hash}});
}

struct Observation {
    QJsonArray stages;
    QJsonObject files;
    int partial=0;
};

// Files are written incrementally by NNeuronLearner::PatternRecognition.
// Only terminated lines are visible during an active run. A partial set of
// responses is counted, never filled with zeroes or used as a stage.
bool observe(const QString& folder,bool complete,Observation& out)
{
    if (!regularDirectory(folder)) return false;
    const auto files=QDir(folder).entryList({"output_data*.txt"},
        QDir::Files|QDir::Dirs|QDir::Hidden|QDir::System|QDir::NoDotAndDotDot);
    if (files.size()>14 || (complete && files.size()!=14)) return false;
    for (int n=1;n<=files.size();++n) {
        const auto name=QString("output_data%1.txt").arg(n);
        if (!files.contains(name)) return false;
        const auto path=folder+"/"+name;
        const bool last=!complete && n==files.size();
        auto bytes=readLimited(path,4096);
        // A writer may have appended a response between size() and read().
        // Never translate a failed read of a nonempty file into zero progress.
        for (int attempt=0; last && bytes.isEmpty() && attempt<4; ++attempt) {
            if (QFileInfo(path).size()==0) break;
            QThread::msleep(3);
            bytes=readLimited(path,4096);
        }
        if (bytes.isEmpty()) return last && QFileInfo(path).isFile() &&
                                    !QFileInfo(path).isSymLink() && QFileInfo(path).size()==0;
        if (!last && !bytes.endsWith('\n')) return false;
        auto raw=bytes.left(bytes.lastIndexOf('\n')+1);
        auto lines=raw.replace("\r\n","\n").split('\n');
        lines.removeLast();
        if (lines.size()<3) return last;
        if (lines.size()>153 ||
            lines[0]!=QString::fromUtf8("Структура нейрона, при которой происходит распознавание:").toUtf8() ||
            lines[2]!=QString::fromUtf8("Результаты распознавания:").toUtf8()) return false;
        auto numbers=lines[1].split('\t');
        if (numbers.size()!=11 || !numbers.takeLast().isEmpty()) return false;
        QJsonArray lengths,synapses;
        for (int j=0;j<10;++j) {
            const int v=numbers[j].toInt();
            if (v<=0 || QByteArray::number(v)!=numbers[j]) return false;
            (j<5 ? lengths : synapses).append(v);
        }
        QByteArray bits;
        for (int j=3;j<lines.size();++j) {
            if (lines[j]!="0" && lines[j]!="1") return false;
            bits.append(lines[j]);
        }
        if (bits.size()!=150) {
            out.partial=bits.size();
            return last;
        }
        out.stages.append(QJsonObject{{"D",lengths},{"S",synapses},{"bits",QString::fromLatin1(bits)}});
        out.files.insert(name,digest(bytes));
    }
    return true;
}

QJsonObject result(const QString& id,const QString& state,const QString& hash,const Observation& observed)
{
    return {{"version",1},{"id",id},{"state",state},{"requestSha256",hash},
            {"files",observed.files},{"stages",observed.stages},{"partial",observed.partial}};
}

bool recordTerminal(const QString& dir,const QString& id,const QString& state,const QString& hash,
                    const Observation& observed={})
{
    const auto name=dir+"/receipt.json";
    return !QFileInfo::exists(name) && store(name,result(id,state,hash,observed));
}

bool validJob(const QJsonObject& job,const QString& id)
{
    const auto command=job.value("command").toObject();
    return job.size()==8 && job.value("version")==1 && job.value("seconds")==1462 &&
           job.value("actor")=="browser" && job.value("profileSha256")==iris::profileHash &&
           job.value("inputs").toObject().size()==6 && designer::validDigest(job.value("engineSha256").toString()) &&
           job.value("createdMs").toString().toLongLong()>0 && iris::request(command) &&
           command.value("action")=="irisStart" && command.value("command")==id;
}

// A prepared command is durable before moving the folder. The supervisor
// can only start after the final two-field anchor has been committed.
// Recovery never executes a request merely because someone reads status.
bool publish(const QString& root,const QJsonObject& pending,const QString& queue,bool recovering)
{
    const auto id=pending.value("id").toString();
    const auto hash=pending.value("requestSha256").toString();
    const auto name=pending.value("preparing").toString();
    static const QRegularExpression preparedName(QStringLiteral("\\A\\.iris-prepare-[a-zA-Z0-9]{6}\\z"));
    if (pending.size()!=3 || !designer::validUuid(pending.value("id")) ||
        !designer::validDigest(hash) || !preparedName.match(name).hasMatch()) return false;
    const auto source=QFileInfo(root).absolutePath()+"/"+name;
    const auto dest=root+"/"+id;
    const bool ready=QFileInfo::exists(dest);
    if (QFileInfo(source).isSymLink() || QFileInfo(dest).isSymLink() ||
        ready==QFileInfo::exists(source)) return false;
    const auto folder=ready ? dest : source;
    if (!regularDirectory(folder)) return false;
    const auto job=readObject(folder+"/request.json",4096);
    if (!validJob(job,id) || digest(compact(job))!=hash ||
        job.value("command").toObject().value("queue")!=queue ||
        readProfile(folder+"/Iris2022",true)!=job.value("inputs").toObject()) return false;
    const auto files=QDir(folder).entryList(QDir::AllEntries|QDir::NoDotAndDotDot|QDir::Hidden|QDir::System);
    const bool receipt=files.contains("receipt.json");
    if (files.size()!=(receipt ? 3 : 2) || !files.contains("Iris2022") || !files.contains("request.json") ||
        (receipt && (!recovering || !ready || readObject(folder+"/receipt.json")!=result(id,"failed",hash,{}))))
        return false;
    if (!ready && !QDir().rename(source,dest)) return false;
    if (!regularDirectory(dest)) return false;
    if (recovering && !receipt && !recordTerminal(dest,id,"failed",hash)) return false;
    return store(root+"/latest.json",{{"id",id},{"requestSha256",hash}});
}

} // namespace

IrisSeries::IrisSeries(const QString& workspace,const QString& executable,const QString& profile,
                       const QString& queue)
    : root_(workspace+"/iris2022"),executable_(executable),profile_(profile),queue_(queue)
{
    pool_.setMaxThreadCount(1);
}

void IrisSeries::process(const QJsonObject& request,std::function<void(const QJsonObject&)> reply)
{
    // One writer, including status reads. Slow flushes cannot block the
    // dispatcher's event loop or cause a second client to see a half-copy.
    if (outstanding_ >= 16) return reply(reject("iris_busy"));
    ++outstanding_;
    pool_.start(QRunnable::create([this,request,reply=std::move(reply)] {
        const auto result=handle(request);
        QMetaObject::invokeMethod(this,[this,result,reply] {
            --outstanding_;
            reply(result);
        },Qt::QueuedConnection);
    }));
}

QJsonObject IrisSeries::latest() const
{
    const auto path=root_+"/latest.json";
    if (QFileInfo::exists(root_) && !regularDirectory(root_)) return reject("iris_storage");
    QJsonObject status{{"ok",true},{"queue",queue_},{"enabled",!profile_.isEmpty()},{"run",QJsonValue::Null}};
    if (!QFileInfo::exists(path)) {
        const auto entries=QDir(root_).entryList(QDir::AllEntries|QDir::NoDotAndDotDot|QDir::Hidden|QDir::System);
        return entries.isEmpty() && !QFileInfo(path).isSymLink() ? status : reject("iris_storage");
    }
    auto handle=readObject(path,1024);
    if (handle.contains("preparing")) {
        if (!publish(root_,handle,queue_,true)) return reject("iris_storage");
        handle=readObject(path,1024);
    }
    if (handle.size()!=2 || !designer::validUuid(handle.value("id"))) return reject("iris_storage");
    const auto id=handle.value("id").toString();
    const auto dir=root_+"/"+id;
    const auto hash=handle.value("requestSha256").toString();
    if (!regularDirectory(dir) || !designer::validDigest(hash)) return reject("iris_storage");
    const auto job=readObject(dir+"/request.json",4096);
    if (digest(compact(job))!=hash || !validJob(job,id) ||
        job.value("command").toObject().value("queue")!=queue_) return reject("iris_storage");
    const auto project=dir+"/Iris2022";
    const auto receiptPath=dir+"/receipt.json";
    QJsonValue receiptSha(QJsonValue::Null);
    QString state;
    Observation observed;
    if (QFileInfo::exists(receiptPath)) {
        const auto payload=readLimited(receiptPath,32768);
        const auto receipt=readObject(receiptPath,32768);
        state=receipt.value("state").toString();
        if (payload!=compact(receipt)) return reject("iris_storage");
        if (state=="completed") {
            if (!validStart(dir,hash) || job.value("inputs").toObject()!=readProfile(project,false) ||
                !observe(project,true,observed)) return reject("iris_storage");
            receiptSha=digest(payload);
        } else if (state!="failed" && state!="cancelled") return reject("iris_storage");
        if (receipt!=result(id,state,hash,observed)) return reject("iris_storage");
    } else {
        const bool started=QFileInfo::exists(dir+"/started.json");
        if (started && !validStart(dir,hash)) return reject("iris_storage");
        state=QFileInfo::exists(dir+"/cancel.json") ? "cancelling" : started ? "running" : "starting";
        if (!observe(project,false,observed)) return reject("iris_storage");
        const auto age=QDateTime::currentMSecsSinceEpoch()-job.value("createdMs").toString().toLongLong();
        if (age>60000 && !QFileInfo::exists(receiptPath)) {
            QLockFile lock(dir+"/supervisor.lock");
            lock.setStaleLockTime(0);
            if (lock.tryLock(0) && !QFileInfo::exists(receiptPath)) state="interrupted";
        }
    }
    status.insert("run",QJsonObject{{"id",id},{"actor","browser"},{"state",state},
                  {"profileSha256",iris::profileHash},{"engineSha256",job.value("engineSha256")},
                  {"receiptSha256",receiptSha},{"stages",observed.stages},{"partial",observed.partial}});
    return status;
}

QJsonObject IrisSeries::submit(const QJsonObject& request)
{
    const auto id=request.value("command").toString();
    const auto dir=root_+"/"+id;
    const auto status=latest();
    if (status.value("ok")!=true) return status;
    const auto previous=status.value("run").toObject();
    const QJsonObject ack{{"ok",true},{"queue",queue_},{"id",id}};
    if (previous.value("id")==id) {
        if (readObject(dir+"/request.json").value("command").toObject()!=request) return reject("iris_conflict");
        return ack;
    }
    if (request.value("after")!=previous.value("id").toString()) return reject("iris_changed");
    if (iris::active(previous.value("state").toString())) return reject("iris_busy");
    if (previous.value("state")=="interrupted") {
        // A detached console can outlive a crashed supervisor. Do not start a
        // second series until its process-owned lock is demonstrably free.
        QLockFile console(root_+"/"+previous.value("id").toString()+"/console.lock");
        console.setStaleLockTime(0);
        if (!console.tryLock(0)) return reject("iris_busy");
    }
    if (profile_.isEmpty()) return reject("iris_disabled");
    const auto hashes=readProfile(profile_,true);
    if (hashes.isEmpty()) return reject("iris_source");
    if (!QDir().mkpath(root_) || !regularDirectory(root_)) return reject("iris_storage");
    if (QFileInfo::exists(dir)) return reject("iris_conflict");
    // Prepare outside the published job tree, on the same filesystem.
    // If the dispatcher exits halfway through a copy, a new dispatcher
    // must not mistake the unfinished files for a lost history pointer.
    QTemporaryDir preparing(QFileInfo(root_).absolutePath()+"/.iris-prepare-XXXXXX");
    if (!preparing.isValid() || !regularDirectory(preparing.path())) return reject("iris_storage");
    const auto project=preparing.path()+"/Iris2022";
    if (!QDir(preparing.path()).mkdir("Iris2022") ||
        !regularDirectory(project) || readProfile(profile_,true,project)!=hashes ||
        readProfile(project,true)!=hashes) return reject("iris_storage");
    const auto engine=fileDigest(executable_);
    if (!designer::validDigest(engine)) return reject("iris_source");
    const QJsonObject job{{"version",1},{"command",request},{"actor","browser"},{"seconds",1462},
                     {"createdMs",QString::number(QDateTime::currentMSecsSinceEpoch())},{"inputs",hashes},
                     {"profileSha256",iris::profileHash},{"engineSha256",engine}};
    const auto hash=digest(compact(job));
    const QJsonObject pending{{"id",id},{"requestSha256",hash},
                              {"preparing",QFileInfo(preparing.path()).fileName()}};
    if (!store(preparing.path()+"/request.json",job) ||
        !store(root_+"/latest.json",pending)) return reject("iris_storage");
    preparing.setAutoRemove(false);
    if (!publish(root_,pending,queue_,false)) return reject("iris_storage");
    QProcess worker;
    worker.setProgram(QCoreApplication::applicationFilePath());
    worker.setArguments({"--supervise-iris2022",dir,executable_,hash});
    worker.setWorkingDirectory(dir);
    worker.setStandardInputFile(QProcess::nullDevice());
    worker.setStandardOutputFile(QProcess::nullDevice());
    worker.setStandardErrorFile(QProcess::nullDevice());
    if (!worker.startDetached() && !recordTerminal(dir,id,"failed",hash)) return reject("iris_storage");
    return ack;
}

QJsonObject IrisSeries::cancel(const QJsonObject& request)
{
    const auto status=latest();
    if (status.value("ok")!=true) return status;
    const auto run=status.value("run").toObject();
    const auto id=request.value("id").toString();
    if (id!=run.value("id").toString()) return reject("iris_changed");
    const auto path=root_+"/"+id+"/cancel.json";
    if (QFileInfo::exists(path)) {
        if (readObject(path)!=request) return reject("iris_conflict");
    } else {
        if (!iris::active(run.value("state").toString())) return reject("iris_finished");
        if (!store(path,request)) return reject("iris_storage");
    }
    // Acknowledges the request, never claims the console has already stopped.
    return {{"ok",true},{"queue",queue_},{"id",id}};
}

QJsonObject IrisSeries::handle(const QJsonObject& request)
{
    if (!iris::request(request)) return reject("iris_invalid");
    if (request.value("action")=="irisStatus") return latest();
    if (request.value("queue")!=queue_) return reject("iris_changed");
    return request.value("action")=="irisStart" ? submit(request) : cancel(request);
}

int IrisSeries::supervise(const QString& dir,const QString& executable,const QString& hash)
{
    const auto id=QFileInfo(dir).fileName();
    if (!regularDirectory(dir) || !designer::validUuid(id) || !designer::validDigest(hash) ||
        !QFileInfo(executable).isAbsolute() || !QFileInfo(executable).isExecutable()) return 64;
    QLockFile lock(dir+"/supervisor.lock");
    lock.setStaleLockTime(0);
    if (!lock.tryLock(0) || QFileInfo::exists(dir+"/receipt.json")) return 65;
    const auto request=readObject(dir+"/request.json",4096);
    if (!validJob(request,id) || digest(compact(request))!=hash) return 65;
    const auto project=dir+"/Iris2022";
    const auto cancelPath=dir+"/cancel.json";
    const auto terminate=[&](const QString& state) {
        return recordTerminal(dir,id,state,hash) ? (state=="cancelled" ? 0 : 66) : 67;
    };
    const auto cancelled=[&] {
        const auto cmd=readObject(cancelPath,1024);
        return iris::request(cmd) && cmd.value("action")=="irisCancel" && cmd.value("id")==id &&
               cmd.value("queue")==request.value("command").toObject().value("queue");
    };
    if (QFileInfo::exists(dir+"/started.json")) return 65;
    if (fileDigest(executable)!=request.value("engineSha256").toString() ||
        readProfile(project,true)!=request.value("inputs").toObject() ||
        !store(dir+"/started.json",{{"requestSha256",hash}})) return terminate("failed");
    if (cancelled()) return terminate("cancelled");

    // Own only this child. Never locate a process by a PID from persisted data.
    QProcess console;
    console.setProgram(executable);
    console.setArguments({"--portal-iris2022","--config",project+"/project.ini","--start-calc","--calc-time","1462","--exit-after-calc"});
    console.setWorkingDirectory(dir);
    console.setStandardInputFile(QProcess::nullDevice());
    console.setStandardOutputFile(dir+"/console.log");
    console.setProcessChannelMode(QProcess::MergedChannels);
    auto env=QProcessEnvironment::systemEnvironment();
    env.insert("NMSDK_LLM_ENABLE","0");
    console.setProcessEnvironment(env);
    console.start();
    if (!console.waitForStarted(15000)) return terminate("failed");
    while (console.state()!=QProcess::NotRunning) {
        if (console.waitForFinished(300)) break;
        if (cancelled()) {
            console.kill();
            if (!console.waitForFinished(10000) && console.state()!=QProcess::NotRunning) return terminate("failed");
            return terminate("cancelled");
        }
    }
    Observation observed;
    if (console.exitStatus()!=QProcess::NormalExit || console.exitCode()!=0 ||
        fileDigest(executable)!=request.value("engineSha256").toString() ||
        !validStart(dir,hash) || readObject(dir+"/request.json")!=request ||
        readProfile(project,false)!=request.value("inputs").toObject() ||
        !observe(project,true,observed)) return terminate("failed");
    return recordTerminal(dir,id,"completed",hash,observed) ? 0 : 67;
}

} // namespace NMSDK::portal

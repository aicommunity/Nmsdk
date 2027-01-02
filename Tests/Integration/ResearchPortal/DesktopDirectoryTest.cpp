#include "DesktopDirectory.h"
#include "DesktopPresence.h"
#include "DesktopPresence.protocol.h"
#include "LabCommands.h"
#include "PortalBridge.h"
#ifdef Q_OS_LINUX
#include "RunFiles.h"
#include <QFile>
#endif

#include <QCoreApplication>
#include <QElapsedTimer>
#include <QEventLoop>
#include <QJsonArray>
#include <QJsonDocument>
#include <QLocalServer>
#include <QLocalSocket>
#include <QLockFile>
#include <QTemporaryDir>
#include <QThread>
#include <cmath>
#include <cstdio>
#include <stdexcept>

using namespace NMSDK::portal;

namespace {
#define VERIFY(expr) do { if (!(expr)) throw std::runtime_error(#expr); } while (false)

QJsonObject state()
{
    const QJsonArray windows{
        QJsonObject{{"scenario","neuron-lab"},{"visible",false},{"minimized",false}},
        QJsonObject{{"scenario","designer"},{"visible",true},{"minimized",true}}
    };
    return {{"active","designer"},{"switching",false},{"windows",windows},
            {"project",QJsonObject{{"open",true},{"label","Fig5"},{"channels",1}}}};
}

template<class Predicate>
void waitFor(Predicate predicate, const char* message)
{
    QElapsedTimer clock;
    clock.start();
    while (!predicate()) {
        if (clock.elapsed() > 9000) throw std::runtime_error(message);
        QCoreApplication::processEvents(QEventLoop::AllEvents,20);
        QThread::msleep(5);
    }
}

QJsonObject lookup(const DesktopDirectory& dir, const QString& id)
{
    const auto list = dir.list().value("instances").toArray();
    for (const auto& value : list)
        if (value.toObject().value("id") == id) return value.toObject();
    return {};
}

QJsonObject edit(const QString& id)
{
    return {{"action","edit"},{"id",id},{"command","a1234567-89ab-4cde-8fed-0123456789ab"},
            {"project","b1234567-89ab-4cde-8fed-0123456789ab"},{"revision","c1234567-89ab-4cde-8fed-0123456789ab"},
            {"channel","d1234567-89ab-4cde-8fed-0123456789ab"},{"component","PGenerator"},
            {"property","Amplitude"},{"value",0.5}};
}

QJsonObject disk(const QString& id, const QString& pid, const QString& operation, bool lookup = false)
{
    const auto sample = edit(id);
    QJsonObject request{{"action",operation},{"id",id},{"pid",pid},{"command",sample.value("command")},
                        {"project",sample.value("project")},{"revision",sample.value("revision")}};
    if (lookup) {
        request.insert("action","receipt");
        request.insert("operation",operation);
    }
    return request;
}

QJsonObject submission(const QString& id, const QString& pid)
{
    const auto sample = edit(id);
    return {{"action","submit"},{"experiment","project:variant:Fig5"},{"paused",true},
            {"id",id},{"pid",pid},{"command",sample.value("command")},{"project",sample.value("project")},
            {"revision",sample.value("revision")},{"channel",sample.value("channel")},{"amplitude",0.5}};
}

QJsonObject result(const QJsonObject& request)
{
    const auto sample = edit(request.value("id").toString());
    const auto row = QJsonObject{{"channel",sample.value("channel")},{"index",0},{"amplitude",0.5}};
    if (request.value("action") == "capture")
        return {{"ok",true},{"command",sample.value("command")},{"project",sample.value("project")},
                {"revision",sample.value("revision")},{"channel",sample.value("channel")},
                {"amplitude",0.5},{"dirty",true},{"modelSha256",QString(64,'a')}};
    if (request.contains("pid")) {
        const bool lookup = request.value("action") == "receipt";
        const auto operation = request.value(lookup ? "operation" : "action");
        const auto destination = operation == "save" ? QStringLiteral("original") :
                                 QStringLiteral("NM-") + sample.value("command").toString();
        return {{"ok",true},{"operation",operation},{"command",sample.value("command")},
                {"project",sample.value("project")},{"revision",sample.value("revision")},
                {"destination",destination},{"sha256",QString(64,'a')},{"files",5},
                {"channels",QJsonArray{row}},{"replayed",lookup}};
    }
    QJsonObject reply{{"ok",true},{"project",sample.value("project")},{"label","Fig5"},
                      {"revision","e1234567-89ab-4cde-8fed-0123456789ab"},{"dirty",true},
                      {"channels",QJsonArray{row}}};
    if (request.value("action") == "edit") {
        reply.insert("command",sample.value("command"));
        reply.insert("applied",0.5);
        reply.insert("replayed",false);
    }
    return reply;
}

void captureSchema()
{
    const auto job = submission("7","51");
    const auto capture = designer::captureRequest(job);
    VERIFY(designer::validSubmission(job) && !designer::validCommand(job));
    VERIFY(capture.size() == 8 && capture.value("action") == "capture");
    VERIFY(!capture.contains("paused") && !capture.contains("experiment"));
    VERIFY(designer::validCommand(capture) && !designer::mutates(capture));
    VERIFY(!designer::validSubmission(capture) && designer::captureRequest(capture).isEmpty());
    for (const auto& key : job.keys()) {
        auto missing = job;
        missing.remove(key);
        VERIFY(!designer::validSubmission(missing) && designer::captureRequest(missing).isEmpty());
    }
    for (const auto& key : capture.keys()) {
        if (key != "action") VERIFY(capture.value(key) == job.value(key));
        auto missing = capture;
        missing.remove(key);
        VERIFY(!designer::validCommand(missing));
    }
    for (const auto* key : {"paused","experiment","path","modelSha256"}) {
        auto extra = capture;
        extra.insert(key,"private");
        VERIFY(!designer::validCommand(extra));
    }
    auto other = job;
    other.insert("paused",false);
    VERIFY(designer::captureRequest(other) == capture);
    other.insert("amplitude",-1.0e120);
    VERIFY(designer::validSubmission(other) && designer::validCommand(designer::captureRequest(other)));

    auto reply = result(capture);
    reply.insert("version",1);
    reply.insert("id","7");
    reply.insert("pid","51");
    VERIFY(designer::validReply(capture,reply,"51"));
    VERIFY(!designer::validReply(job,reply,"51") && !designer::validReply(capture,reply,"52"));
    for (const auto& key : reply.keys()) {
        auto missing = reply;
        missing.remove(key);
        VERIFY(!designer::validReply(capture,missing));
    }
    const auto reject = [&](const QString& name, const QJsonValue& value) {
        auto bad = reply;
        bad.insert(name,value);
        VERIFY(!designer::validReply(capture,bad));
    };
    for (const auto* key : {"command","project","revision","channel"})
        reject(key,"e1234567-89ab-4cde-8fed-0123456789ab");
    reject("id","8");
    reject("pid","52");
    reject("dirty",1);
    reject("replayed",false);
    reject("amplitude",std::nextafter(0.5,1.0));
    reject("amplitude","0.5");
    reject("modelSha256",QString(64,'A'));
    reject("modelSha256",QString(63,'a'));
    reject("modelSha256",QString(64,'g'));
    for (const auto* error : {"unsupported_model","invalid_amplitude","revision_conflict"}) {
        const QJsonObject refusal{{"ok",false},{"version",1},{"id","7"},{"pid","51"},{"error",error}};
        VERIFY(designer::validReply(capture,refusal));
        if (refusal.value("error") != "revision_conflict")
            VERIFY(!designer::validReply(edit("7"),refusal));
    }
}

void diskSchema()
{
    const auto rejected = [](const QJsonObject& request, QJsonObject reply,
                             const QString& key, const QJsonValue& value) {
        reply.insert(key,value);
        VERIFY(!designer::validReply(request,reply));
    };
    for (const auto* operation : {"save","copy"}) {
        const auto write = disk("7","51",operation);
        const auto lookup = disk("7","51",operation,true);
        for (const auto& request : {write,lookup}) {
            VERIFY(designer::validCommand(request));
            VERIFY(designer::mutates(request) == (request == write));
            for (const auto& key : request.keys()) {
                auto missing = request;
                missing.remove(key);
                VERIFY(!designer::validCommand(missing));
            }
            auto extra = request;
            extra.insert("destination","original");
            VERIFY(!designer::validCommand(extra));
        }
        auto reply = result(write);
        reply.insert("version",1);
        reply.insert("id","7");
        reply.insert("pid","51");
        VERIFY(designer::validReply(write,reply,"51"));
        VERIFY(!designer::validReply(write,reply,"52"));
        VERIFY(!designer::validReply(lookup,reply)); // Must acknowledge an earlier write.
        reply.insert("replayed",true);
        VERIFY(designer::validReply(lookup,reply));
        VERIFY(designer::validReply(write,reply));
        for (const auto& key : reply.keys()) {
            auto missing = reply;
            missing.remove(key);
            VERIFY(!designer::validReply(lookup,missing));
        }
        for (const auto* key : {"command","project","revision"})
            rejected(lookup,reply,key,"e1234567-89ab-4cde-8fed-0123456789ab");
        rejected(lookup,reply,"id","8");
        rejected(lookup,reply,"pid","52");
        rejected(lookup,reply,"operation",reply.value("operation") == "copy" ? "save" : "copy");
        rejected(lookup,reply,"destination","NM-e1234567-89ab-4cde-8fed-0123456789ab");
        rejected(lookup,reply,"replayed",1);
        rejected(lookup,reply,"path","private");
        for (const auto& value : QJsonArray{0,-1,1.5,true,"1",QJsonValue::Null})
            rejected(write,reply,"files",value);
        for (const auto& value : {QString(63,'a'),QString(65,'1'),QString(64,'A'),QString(64,'g')})
            rejected(write,reply,"sha256",value);
        rejected(write,reply,"channels",QJsonArray{});
        auto row = reply.value("channels").toArray().at(0).toObject();
        rejected(write,reply,"channels",QJsonArray{row,row});
        auto rows = QJsonArray{row};
        row.insert("index",1);
        rejected(write,reply,"channels",QJsonArray{row});
        rejected(write,reply,"channels",QJsonArray{rows.at(0),row});
        for (int i = 1; i <= 128; ++i) {
            rows.append(QJsonObject{{"channel",QUuid::createUuid().toString(QUuid::WithoutBraces)},
                                    {"index",i},{"amplitude",QJsonValue::Null}});
            if (i < 127) continue;
            reply.insert("channels",rows);
            VERIFY(designer::validReply(lookup,reply) == (i == 127));
        }
        for (const auto* error : {"disk_conflict","busy","save_failed","receipt_missing","copy_unavailable"}) {
            const QJsonObject failure{{"ok",false},{"version",1},{"id","7"},{"pid","51"},{"error",error}};
            VERIFY(designer::validReply(lookup,failure));
            VERIFY(!designer::validReply(edit("7"),failure));
            rejected(lookup,failure,"pid","52");
            rejected(lookup,failure,"error","private");
        }
    }
}

void designerSchema()
{
    const auto command = edit("7");
    const QJsonObject inspect{{"action","inspect"},{"id","7"}};
    VERIFY(designer::validCommand(command));
    auto wide = command;
    wide.insert("value",-1.0e120);
    VERIFY(designer::validCommand(wide));
    auto reply = result(command);
    reply.insert("id","7");
    reply.insert("pid","51");
    reply.insert("version",1);
    VERIFY(designer::validReply(command,reply,"51"));
    VERIFY(!designer::validReply(command,reply,"52"));
    auto different = command;
    different.insert("value",0.125);
    VERIFY(!designer::validReply(different,reply,"51"));
    VERIFY(!designer::validReply(inspect,reply));
    for (const auto& key : reply.keys()) {
        auto missing = reply;
        missing.remove(key);
        VERIFY(!designer::validReply(command,missing));
    }
    for (const auto& key : {"command","project","revision","applied","dirty","pid","replayed"}) {
        auto wrong = reply;
        wrong.insert(key,"private");
        VERIFY(!designer::validReply(command,wrong));
    }
    auto bad = reply;
    bad.insert("label","C:\\private");
    VERIFY(!designer::validReply(command,bad));
    bad = reply;
    bad.insert("applied",1);
    VERIFY(!designer::validReply(command,bad));
    const auto row = reply.value("channels").toArray().at(0).toObject();
    auto duplicate = row;
    duplicate.insert("index",1);
    reply.insert("channels",QJsonArray{row,duplicate});
    VERIFY(!designer::validReply(command,reply));
    QJsonArray rows{row};
    for (int index = 1; index <= 128; ++index) {
        rows.append(QJsonObject{{"channel",QUuid::createUuid().toString(QUuid::WithoutBraces)},
                                {"index",index},{"amplitude",QJsonValue::Null}});
        reply.insert("channels",rows);
        VERIFY(designer::validReply(command,reply) == (index < 128));
    }
    auto wrong = row;
    wrong.insert("channel",QUuid::createUuid().toString(QUuid::WithoutBraces));
    reply.insert("channels",QJsonArray{wrong});
    VERIFY(!designer::validReply(command,reply));
    for (const auto& key : {"channel","index","amplitude","path"}) {
        wrong = row;
        wrong.insert(key,"private");
        reply.insert("channels",QJsonArray{wrong});
        VERIFY(!designer::validReply(command,reply));
    }
    wrong = row;
    wrong.insert("index",1);
    reply.insert("channels",QJsonArray{wrong});
    VERIFY(!designer::validReply(command,reply));
    const QJsonObject conflict{{"ok",false},{"version",1},{"id","7"},{"pid","51"},{"error","editor_busy"}};
    VERIFY(designer::validReply(command,conflict));
    VERIFY(designer::validReply(inspect,conflict));
}

void schema()
{
    designerSchema();
    diskSchema();
    captureSchema();
    auto obj = state();
    VERIFY(validDesktopState(obj));
    obj.insert("path","/private");
    VERIFY(!validDesktopState(obj));
    obj.remove("path");
    obj.insert("active","structural-training");
    VERIFY(!validDesktopState(obj)); // No activated window of that type.
    obj = state();
    auto windows = obj.value("windows").toArray();
    windows.append(windows.at(0));
    obj.insert("windows",windows);
    VERIFY(!validDesktopState(obj));
    obj = state();
    auto project = obj.value("project").toObject();
    for (const auto& name : {QString("../project"),QString("a\\file"),QString("A\nB"),QString(101,'x')}) {
        project.insert("label",name);
        obj.insert("project",project);
        VERIFY(!validDesktopState(obj));
    }
    project.insert("label","Fig5");
    project.insert("open",false);
    obj.insert("project",project);
    VERIFY(!validDesktopState(obj));
    project.insert("channels",0);
    project.insert("label","");
    obj.insert("project",project);
    VERIFY(validDesktopState(obj));
}

QJsonObject send(const DesktopDirectory& dir, const QJsonObject& request)
{
    QObject client;
    QJsonObject reply;
    dir.request(&client,request,[&](const QJsonObject& value){ reply = value; });
    waitFor([&]{return !reply.isEmpty();},"no reply from selected instance");
    return reply;
}

void routing()
{
    QTemporaryDir root;
    VERIFY(root.isValid());
    qputenv("NMSDK_PORTAL_INSTANCES",root.path().toUtf8());
    DesktopPresence first,second,legacy;
    int calls = 0, others = 0;
    auto snapshot = state();
    QJsonObject forced;
    VERIFY(first.start([&]{return snapshot;},[&](const QJsonObject& command) {
        ++calls;
        return forced.isEmpty() ? result(command) : forced;
    }));
    VERIFY(second.start(state,[&](const QJsonObject& command) {
        ++others;
        return result(command);
    }));
    VERIFY(legacy.start(state));
    const auto id = first.id();
    const auto pid = QString::number(QCoreApplication::applicationPid());
    const QJsonObject inspect{{"action","inspect"},{"id",id}};
    const auto command = edit(id);
    DesktopDirectory dir;
    waitFor([&]{return dir.list().value("instances").toArray().size() == 3;},"routing setup");
    auto view = send(dir,inspect);
    VERIFY(designer::validReply(inspect,view,pid) && view.value("ok").toBool());
    VERIFY(calls == 1 && others == 0);
    view = send(dir,command);
    VERIFY(designer::validReply(command,view,pid) && view.value("applied").toDouble() == 0.5);
    VERIFY(calls == 2 && others == 0);
    VERIFY(send(dir,edit(legacy.id())).value("error") == "unavailable");
    VERIFY(send(dir,edit("0")).value("error") == "instance_unavailable");
    // Address and exact command schema are checked at the GUI endpoint too.
    auto extra = command;
    extra.insert("path","private");
    const auto wrongPid = disk(id,pid + "1","save");
    VERIFY(send(dir,wrongPid).value("error") == "instance_unavailable");
    const auto staleCapture = designer::captureRequest(submission(id,pid + "1"));
    VERIFY(send(dir,staleCapture).value("error") == "instance_unavailable");
    VERIFY(send(dir,submission(id,pid)).value("error") == "instance_unavailable");
    for (const auto& wrong : {edit(second.id()),extra,wrongPid,disk(second.id(),pid,"copy"),
                              disk(id,pid + "1","copy",true),staleCapture}) {
        QObject client;
        QByteArray response;
        dispatch(&client,presenceName(presenceFolder(),id),QJsonDocument(wrong).toJson(QJsonDocument::Compact),
                 [&](const QByteArray& status,const QByteArray&){ response=status; },pid);
        waitFor([&]{return !response.isEmpty();},"missing GUI rejection");
        VERIFY(response != "200 OK" && calls == 2 && others == 0);
    }
    forced = {{"ok",false},{"error","revision_conflict"}};
    view = send(dir,command);
    VERIFY(designer::validReply(command,view,pid) && view.value("error") == "revision_conflict");
    forced.insert("path","private");
    view = send(dir,command);
    VERIFY(view.value("error") == "outcome_unknown");
    VERIFY(!QJsonDocument(view).toJson().contains("private"));
    VERIFY(calls == 4 && others == 0);
    snapshot.insert("unknown",true);
    waitFor([&]{return lookup(dir,id).value("connection") == "disconnected";},"missing disconnect");
    VERIFY(send(dir,command).value("error") == "instance_unavailable");
    VERIFY(calls == 4 && others == 0);

    // A confirmed peer accepts writes but never replies. A separate instance
    // stays usable in the same event loop. Each command is delivered only once.
    const QString slowId = "18446744073709551615";
    QLockFile marker(root.filePath(slowId + ".lock"));
    VERIFY(marker.tryLock(0));
    QLocalServer slow;
    VERIFY(slow.listen(presenceName(presenceFolder(),slowId)));
    QList<QJsonObject> deliveries;
    QObject::connect(&slow,&QLocalServer::newConnection,&slow,[&] {
        auto* peer = slow.nextPendingConnection();
        QObject::connect(peer,&QLocalSocket::disconnected,peer,&QObject::deleteLater);
        const auto receive = [&,peer] {
            if (!peer->canReadLine()) return;
            const auto request = QJsonDocument::fromJson(peer->readLine()).object();
            const auto action = request.value("action");
            if (action == "edit" || action == "save" || action == "copy") {
                deliveries.append(request);
                return;
            }
            QJsonObject reply = action == "snapshot"
                ? QJsonObject{{"ok",true},{"state",state()}} : result(request);
            reply.insert("version",1);
            reply.insert("id",slowId);
            reply.insert("pid",action == "snapshot" || action == "receipt" ? pid : pid + "1");
            peer->write(QJsonDocument(reply).toJson(QJsonDocument::Compact) + '\n');
        };
        QObject::connect(peer,&QLocalSocket::readyRead,peer,receive);
        receive();
    });
    waitFor([&]{return lookup(dir,slowId).value("connection") == "online";},"slow setup");
    VERIFY(send(dir,{{"action","inspect"},{"id",slowId}}).value("error") == "instance_unavailable");
    const auto forged = designer::captureRequest(submission(slowId,pid));
    VERIFY(send(dir,forged).value("error") == "instance_unavailable");
    for (const auto& write : {edit(slowId),disk(slowId,pid,"save"),disk(slowId,pid,"copy")}) {
        QObject client;
        QJsonObject unanswered;
        dir.request(&client,write,[&](const QJsonObject& value){unanswered = value;});
        waitFor([&]{return !deliveries.isEmpty();},"write not delivered");
        auto other = write;
        other.insert("id",second.id());
        const auto applied = send(dir,other);
        VERIFY(designer::validReply(other,applied,pid) && applied.value("ok").toBool());
        VERIFY(unanswered.isEmpty());
        waitFor([&]{return !unanswered.isEmpty();},"no timeout");
        VERIFY(unanswered.value("error") == "outcome_unknown");
        if (write.contains("pid")) {
            const auto receipt = disk(slowId,pid,write.value("action").toString(),true);
            const auto answer = send(dir,receipt);
            VERIFY(designer::validReply(receipt,answer,pid) && answer.value("replayed").toBool());
        }
        VERIFY(deliveries.size() == 1 && deliveries.takeFirst() == write);
    }
    VERIFY(others == 3 && calls == 4);
    const auto capture = designer::captureRequest(submission(second.id(),pid));
    const auto answer = send(dir,capture);
    VERIFY(answer.value("ok") == true && designer::validReply(capture,answer,pid));
    VERIFY(others == 4 && calls == 4);
}

#ifdef Q_OS_LINUX
void longSocketPath()
{
    const auto saved=qgetenv("TMPDIR");
    QTemporaryDir root("/tmp/nmsdk-XXXXXX");
    VERIFY(root.isValid());
    const auto maximum=QStringLiteral("18446744073709551615");
    // Old desktop path of exactly 107 bytes with a 20-digit id. Exercise
    // the dispatcher fallback too, including a non-ASCII directory name.
    for (int length : {55,67}) {
        const auto prefix=root.path()+QString::fromUtf8("/т");
        const auto dir=prefix+QString(length-QFile::encodeName(prefix).size(),'x');
        VERIFY(QDir().mkpath(dir) && qputenv("TMPDIR",QFile::encodeName(dir)));
        VERIFY(QDir::tempPath()==dir);
        const auto desktop=presenceName(dir,maximum), manager=dispatcherName(dir);
        VERIFY(desktop!=manager && desktop!=presenceName(dir,"18446744073709551614"));
        for (const auto& name : {desktop,manager}) {
            QLocalServer server;
            server.setSocketOptions(QLocalServer::UserAccessOption);
            VERIFY(server.listen(name));
            VERIFY(QFileInfo(server.fullServerName()).absolutePath()==dir);
            QLocalSocket client;
            client.connectToServer(name);
            VERIFY(client.waitForConnected(1000) && server.waitForNewConnection(1000));
        }
    }
    if (saved.isNull()) qunsetenv("TMPDIR");
    else qputenv("TMPDIR",saved);
}
#endif

void labControl()
{
    const QString id="18446744073709551615", pid="407";
    const auto fresh=[] { return QUuid::createUuid().toString(QUuid::WithoutBraces); };
    const QJsonObject read{{"action","labStatus"},{"id",id},{"pid",pid},
                           {"project",fresh()},{"runId",fresh()}};
    auto request=read;
    request.insert("action","labStep");
    request.insert("control",fresh());
    request.insert("command",fresh());
    const auto receipt=[](QJsonObject original){
        original.insert("operation",original.value("action"));
        original.insert("action","labReceipt");
        return original;
    };
    const auto wire=[&](QJsonObject result){
        result.insert("id",id);
        result.insert("pid",pid);
        result.insert("version",1);
        return result;
    };
    VERIFY(!designer::validCommand(request));
    VERIFY(!desktop::mutates(read) && desktop::mutates(request) && !desktop::mutates(receipt(request)));
    VERIFY(desktop::validCommand(read) && desktop::validCommand(request) && desktop::validCommand(receipt(request)));
    for (const auto& k : request.keys()) {
        auto wrong=request;
        wrong.remove(k);
        VERIFY(!desktop::validCommand(wrong));
        wrong.insert(k,17);
        VERIFY(!desktop::validCommand(wrong));
    }
    for (const auto& k : {"path","childPid","phase","actor","amplitude","revision","channel","replayed"}) {
        auto wrong=request;
        wrong.insert(k,fresh());
        VERIFY(!desktop::validCommand(wrong));
    }
    const QJsonObject actual{{"ok",true},{"project",read.value("project")},{"runId",read.value("runId")},
        {"control",fresh()},{"actor","desktop"},{"command",""},{"phase","paused"},{"hz",8000},
        {"ticks",1},{"childPid","408"}};
    LabCommands history;
    {
        const QJsonObject view{{"action","labEvidence"},{"id",id},{"pid",pid},{"nonce",fresh()}};
        VERIFY(!designer::validCommand(view) && desktop::validCommand(view) && !desktop::mutates(view));
        for (const auto& key:view.keys()) {
            auto bad=view;
            bad.remove(key);
            VERIFY(!desktop::validCommand(bad));
            bad.insert(key,7);
            VERIFY(!desktop::validCommand(bad));
        }
        for (const auto& key:{"path","project","command","runId","control","actor","evidence"}) {
            auto bad=view;
            bad.insert(key,fresh());
            VERIFY(!desktop::validCommand(bad));
        }
        const QJsonObject row{{"topic","01"},{"action","first-step"},{"skill","desktop"},{"interface","window"},
                              {"runKey",QString(64,'a')},{"proofKey",QString(64,'b')},{"completedAt",10}};
        int reads=0;
        const auto response=[&](QJsonArray rows) {
            return wire(history.handle(view,[&]{
                ++reads;
                return QJsonObject{{"ok",true},{"evidence",rows}};
            }));
        };
        const auto empty=response({});
        const auto first=response({row});
        VERIFY(reads==2 && desktop::validReply(view,empty,pid) && desktop::validReply(view,first,pid));
        VERIFY(!desktop::validReply(view,first,"408"));
        auto another=view;
        {
            auto training=view;
            training.insert("action","trainingEvidence");
            VERIFY(desktop::validCommand(training) && !desktop::mutates(training));
            auto proof=row;
            proof.insert("topic","05");
            proof.insert("action","iris-stage");
            const auto loaded=wire(history.handle(training,[&]{
                return QJsonObject{{"ok",true},{"evidence",QJsonArray{proof}}};
            }));
            VERIFY(desktop::validReply(training,loaded,pid));
            VERIFY(!desktop::validReply(view,loaded,pid));
            auto wrong=loaded;
            wrong.insert("nonce",fresh());
            VERIFY(!desktop::validReply(training,wrong,pid));
            wrong=loaded;
            wrong.insert("evidence",QJsonArray{row});
            VERIFY(!desktop::validReply(training,wrong,pid));
            auto duplicate=proof;
            duplicate.insert("runKey",QString(64,'c'));
            duplicate.insert("proofKey",QString(64,'d'));
            wrong.insert("evidence",QJsonArray{proof,duplicate});
            VERIFY(!desktop::validReply(training,wrong,pid));
        }
        {
            auto inspect=view;
            inspect.insert("action","designerEvidence");
            VERIFY(designer::validCommand(inspect) && !desktop::mutates(inspect));
            for (const auto& key:inspect.keys()) {
                auto bad=inspect;
                bad.remove(key);
                VERIFY(!desktop::validCommand(bad));
            }
            auto proof=row;
            proof.insert("topic","03");
            proof.insert("action","reopen-diagram");
            auto displayed=empty;
            displayed.insert("operation","designerEvidence");
            VERIFY(desktop::validReply(inspect,displayed,pid));
            displayed.insert("evidence",QJsonArray{proof});
            VERIFY(desktop::validReply(inspect,displayed,pid));
            VERIFY(!desktop::validReply(inspect,displayed,"408"));
            auto second=proof;
            second.insert("runKey",QString(64,'f'));
            second.insert("proofKey",QString(64,'e'));
            displayed.insert("evidence",QJsonArray{proof,second});
            VERIFY(!desktop::validReply(inspect,displayed,pid));
            displayed.insert("evidence",QJsonArray{row});
            VERIFY(!desktop::validReply(inspect,displayed,pid));
            auto wrongWindow=first;
            wrongWindow.insert("evidence",QJsonArray{proof});
            VERIFY(!desktop::validReply(view,wrongWindow,pid));
        }
        another.insert("nonce",fresh());
        VERIFY(!desktop::validReply(another,first,pid));
        VERIFY(!desktop::validReply(view,response({row,row}),pid));
        for (const auto& field:{"topic","skill","interface","action","runKey","proofKey","completedAt","cmd"}) {
            auto bad=row;
            bad.insert(field,"foreign");
            VERIFY(!desktop::validReply(view,response({bad}),pid));
        }
        auto second=row;
        second.insert("proofKey",QString(64,'c'));
        VERIFY(!desktop::validReply(view,response({row,second}),pid));
        second.insert("runKey",QString(64,'d'));
        second.insert("completedAt",8);
        VERIFY(!desktop::validReply(view,response({row,second}),pid));
        second.insert("completedAt",10);
        VERIFY(desktop::validReply(view,response({row,second}),pid));
        for (const auto& time : {0.,1.5,double(QDateTime::currentMSecsSinceEpoch())+600000.}) {
            second.insert("completedAt",time);
            VERIFY(!desktop::validReply(view,response({second}),pid));
        }
        QJsonArray rows;
        for (int i=1;i<=33;++i) {
            auto item=row;
            item.insert("proofKey",QString::number(i,16).rightJustified(64,'c'));
            item.insert("runKey",QString::number(i,16).rightJustified(64,'a'));
            rows.append(item);
            VERIFY(desktop::validReply(view,response(rows),pid)==(i<=32));
        }
    }
    bool unintended=false;
    const auto missing=[&]{ unintended=true; return QJsonObject{{"ok",false},{"error","unavailable"}}; };
    const auto initial=wire(history.handle(read,[&]{return actual;}));
    VERIFY(desktop::validReply(read,initial,pid));
    VERIFY(!desktop::validReply(read,initial,"408"));
    const auto unknown=wire(history.handle(receipt(request),missing));
    VERIFY(unknown.value("error")=="receipt_missing");
    VERIFY(desktop::validReply(receipt(request),unknown,pid));
    VERIFY(!desktop::validReply(request,unknown,pid));

    // Feed the GUI cache a realistic acceptance boundary for each operation.
    int executed=0;
    for (const auto& op : {"labStep","labPause","labResume","labCancel"}) {
        request.insert("action",op);
        request.insert("command",fresh());
        auto reply=actual;
        reply.insert("actor","portal");
        reply.insert("command",request.value("command"));
        reply.insert("control",fresh());
        const auto phase=request.value("action")=="labPause" ? "pausing" :
                         request.value("action")=="labCancel" ? "stopping" : "running";
        reply.insert("phase",phase);
        if (request.value("action")=="labCancel") reply.insert("childPid","");
        auto first=wire(history.handle(request,[&]{ ++executed;return reply; }));
        VERIFY(desktop::validReply(request,first,pid));
        VERIFY(first.value("replayed")==false);
        VERIFY(!desktop::validReply(receipt(request),first,pid));
        const auto again=wire(history.handle(request,missing));
        first.insert("replayed",true);
        VERIFY(first==again && desktop::validReply(request,again,pid));
        VERIFY(wire(history.handle(receipt(request),missing))==again);
        VERIFY(desktop::validReply(receipt(request),again,pid));
        for (const auto& k : {"project","runId","control","action","pid","id"}) {
            auto different=request;
            if (QString(k)=="id" || QString(k)=="pid") different.insert(k,"17");
            else if (QString(k)=="action") different.insert(k,request.value("action")=="labStep"?"labPause":"labStep");
            else different.insert(k,fresh());
            VERIFY(history.handle(different,missing).value("error")=="command_conflict");
            VERIFY(history.handle(receipt(different),missing).value("error")=="command_conflict");
        }
        for (const auto& k : again.keys()) {
            auto invalid=again;
            invalid.remove(k);
            VERIFY(!desktop::validReply(request,invalid,pid));
        }
        const QJsonObject corrupt{{"childPid",pid},{"control",request.value("control")},
                {"project",fresh()},{"runId",fresh()},{"command",fresh()},{"replayed",1},
                {"ticks",1.5},{"hz",0},{"phase","completed"},{"actor","desktop"},{"operation","labStatus"},
                {"extra",true}};
        for (auto it=corrupt.constBegin();it!=corrupt.constEnd();++it) {
            auto invalid=again;
            invalid.insert(it.key(),it.value());
            VERIFY(!desktop::validReply(request,invalid,pid));
        }
    }
    VERIFY(executed==4);
    // Expiration never re-executes a receipt lookup. Old control tokens
    // are independently invalidated by the live workspace.
    const auto oldest=receipt(request);
    for (int i=0;i<LabCommands::capacity;++i) {
        request.insert("command",fresh());
        const auto accepted=history.handle(request,[&]{
            auto reply=actual;
            reply.insert("actor","portal");
            reply.insert("command",request.value("command"));
            reply.insert("phase","stopping");
            reply.insert("childPid","");
            return reply;
        });
        VERIFY(accepted.value("replayed")==false);
    }
    VERIFY(history.handle(oldest,missing).value("error")=="receipt_missing");
    VERIFY(history.handle(receipt(request),missing).value("replayed")==true);
    VERIFY(!unintended);
}

void labSession()
{
    QTemporaryDir root;
    VERIFY(root.isValid() && qputenv("NMSDK_PORTAL_INSTANCES",root.path().toUtf8()));
    const auto parent=QString::number(QCoreApplication::applicationPid());
    const auto child=QString::number(QCoreApplication::applicationPid()+1);
    const auto uuid=[] {return QUuid::createUuid().toString(QUuid::WithoutBraces);};
    const auto project=uuid();
    QJsonObject lab{{"view","catalog"},{"project",""},{"label",""},{"run",QJsonValue::Null}};
    auto snapshot=state();
    const auto valid=[&](const QJsonObject& value) {
        auto row=snapshot;
        row.insert("lab",value);
        return validDesktopState(row,parent);
    };
    VERIFY(valid(lab));
    lab["project"]=project;
    VERIFY(!valid(lab));
    lab["view"]="record";
    VERIFY(valid(lab));
    lab["label"]="Fig5";
    VERIFY(!valid(lab));
    lab["view"]="project";
    VERIFY(valid(lab));
    auto bad=lab;
    bad["notes"]="private";
    VERIFY(!valid(bad));
    bad=lab;
    bad.remove("run");
    VERIFY(!valid(bad));
    for (const auto& text:QStringList{"../Fig5","C:Fig5","user project",QString(65,'A')}) {
        bad=lab;
        bad["label"]=text;
        VERIFY(!valid(bad));
    }
    QJsonObject run{{"id",uuid()},{"pid",child},{"phase","paused"},{"ticks",1},
                    {"hz",8000},{"point",0},{"points",0}};
    const auto accept=[&](const QJsonObject& value) {
        auto view=lab;
        view.insert("run",value);
        return valid(view);
    };
    VERIFY(accept(run));
    for (const auto* phase:{"running","pausing","paused","starting","stopping","cancelled","failed","completed"}) {
        const QString name=phase;
        const bool live=name=="running" || name=="paused" || name=="pausing";
        auto next=run;
        next["phase"]=name;
        next["ticks"]=name=="starting" ? 0 : 1;
        next["pid"]=live ? child : QString();
        VERIFY(accept(next));
        next["pid"]=live ? QString() : child;
        VERIFY(!accept(next));
    }
    auto zero=run;
    zero["phase"]="cancelled";
    zero["pid"]="";
    zero["ticks"]=0;
    VERIFY(accept(zero));
    zero["phase"]="completed";
    VERIFY(!accept(zero));
    auto series=run;
    series["point"]=1;
    series["points"]=2;
    VERIFY(accept(series));
    series["point"]=2;
    VERIFY(accept(series));
    const auto reject=[&](const QString& name,const QJsonValue& value) {
        auto modified=run;
        modified.insert(name,value);
        VERIFY(!accept(modified));
    };
    reject("pid",parent);
    reject("pid","001");
    reject("pid",123);
    reject("id",project);
    reject("id","private");
    reject("output","private");
    reject("phase","ready");
    reject("ticks",0.5);
    reject("ticks",-1);
    reject("hz",0);
    reject("hz","8000");
    reject("point",1);
    reject("points",1);
    reject("points",-1);
    lab["run"]=run;
    bad=lab;
    bad["view"]="record";
    bad["label"]="";
    VERIFY(!valid(bad));

    // The active Designer and a hidden lab deliberately have the same title.
    // Losing only the child must leave the parent and its project intact.
    snapshot["lab"]=lab;
    auto detached=snapshot;
    detached["windows"]=QJsonArray{snapshot.value("windows").toArray().at(1)};
    VERIFY(!validDesktopState(detached,parent));
    DesktopPresence app;
    VERIFY(app.start([&]{return snapshot;}));
    DesktopDirectory dir;
    const auto row=[&]{return lookup(dir,app.id());};
    waitFor([&]{return row().value("lab")==lab;},"no hidden lab");
    VERIFY(row().value("pid")==parent && row().value("active")=="designer");
    const auto list=dir.list();
    const auto original=QJsonDocument(list).toJson();
    VERIFY(validDesktopList(list));
    VERIFY(original==QJsonDocument(list).toJson());
    const QJsonArray duplicate{row(),row()};
    const QJsonObject repeated{{"ok",true},{"instances",duplicate}};
    VERIFY(!validDesktopList(repeated));
    bad=lab;
    bad["private"]="private";
    snapshot["lab"]=bad;
    waitFor([&]{return row().value("connection")=="disconnected";},"invalid lab remained online");
    VERIFY(row().value("lab")==lab && !QJsonDocument(dir.list()).toJson().contains("private"));
    run["pid"]="";
    run["phase"]="completed";
    run["ticks"]=3200;
    lab["run"]=run;
    snapshot["lab"]=lab;
    waitFor([&]{return row().value("connection")=="online" && row().value("lab")==lab;},"no lab result");
    VERIFY(row().value("pid")==parent && row().value("project")==snapshot.value("project"));
}

void openingLifecycle()
{
    QTemporaryDir root;
    VERIFY(root.isValid() && qputenv("NMSDK_PORTAL_INSTANCES",root.path().toUtf8()));
    const auto key=QUuid::createUuid().toString(QUuid::WithoutBraces);
    const auto pid=QString::number(QCoreApplication::applicationPid());
    auto marker=key;
    auto snapshot=state();
    int reads=0;
    DesktopPresence launched,ordinary;
    VERIFY(launched.start([&]{++reads;return snapshot;},{},[&]{return marker;}));
    VERIFY(ordinary.start([&]{return snapshot;}));
    DesktopDirectory dir;
    waitFor([&]{return dir.list().value("instances").toArray().size()==2;},"no distinct windows");
    const auto confirm=[&](const QString& target,const QString& nonce) {
        QObject client;
        bool answered=false;
        QString id;
        dir.confirmOpening(&client,target,nonce,[&](const QString& result){
            id=result;
            answered=true;
        });
        waitFor([&]{return answered;},"opening not checked");
        return id;
    };
    VERIFY(!QJsonDocument(dir.list()).toJson().contains(key.toUtf8()));
    VERIFY(confirm(pid,key).isEmpty()); // minimized
    auto rows=snapshot.value("windows").toArray();
    auto w=rows.at(1).toObject();
    w["minimized"]=false;
    rows.replace(1,w);
    snapshot["windows"]=rows;
    const auto earlier=reads;
    VERIFY(confirm(pid,key)==launched.id() && reads>earlier);
    VERIFY(confirm(pid+"1",key).isEmpty());
    VERIFY(confirm(pid,QUuid::createUuid().toString(QUuid::WithoutBraces)).isEmpty());
    snapshot["switching"]=true;
    VERIFY(confirm(pid,key).isEmpty());
    snapshot["switching"]=false;
    snapshot["active"]="neuron-lab";
    VERIFY(confirm(pid,key).isEmpty());
    snapshot["active"]="designer";
    auto project=snapshot.value("project").toObject();
    project["channels"]=2;
    snapshot["project"]=project;
    VERIFY(confirm(pid,key).isEmpty());
    project["channels"]=1;
    snapshot["project"]=project;
    w["visible"]=false;
    rows.replace(1,w);
    snapshot["windows"]=rows;
    VERIFY(confirm(pid,key).isEmpty());
    w["visible"]=true;
    rows.replace(1,w);
    snapshot["windows"]=rows;
    VERIFY(confirm(pid,key)==launched.id());

    // A close and reopen can leave the public state identical. A cached
    // opening must no longer confirm this newly opened document.
    marker.clear();
    VERIFY(confirm(pid,key).isEmpty());
    VERIFY(!QJsonDocument(dir.list()).toJson().contains("opening"));
    launched.stop();
    VERIFY(confirm(pid,key).isEmpty());
    VERIFY(lookup(dir,ordinary.id()).value("connection")=="online");
}

void lifecycle()
{
#ifdef Q_OS_LINUX
    longSocketPath();
#endif
    routing();
    QTemporaryDir root;
    VERIFY(root.isValid());
    qputenv("NMSDK_PORTAL_INSTANCES",root.path().toUtf8());
    DesktopPresence first,second;
    QJsonObject one = state(),two = state();
    int reads = 0;
    VERIFY(first.start([&]{++reads;return one;}));
    VERIFY(!first.start(state));
    const auto id = first.id();
    const auto name = presenceName(presenceFolder(),id);
    // Neither an incorrect target nor an arbitrary local command may read the model.
    for (const auto& bad : {snapshotRequest(id+"1"),QByteArray(R"({"action":"quit"})")}) {
        QObject client;
        QByteArray response;
        dispatch(&client,name,bad,[&](const QByteArray& status,const QByteArray&){ response=status; });
        waitFor([&]{return !response.isEmpty();},"no reply to malformed request");
        VERIFY(response != "200 OK" && reads == 0);
    }
    {
        DesktopDirectory observer;
        waitFor([&]{return lookup(observer,id).value("connection") == "online";},"first instance absent");
        VERIFY(lookup(observer,id).value("windows") == one.value("windows"));
        VERIFY(second.start([&]{return two;}));
        VERIFY(id != second.id());
        waitFor([&]{return observer.list().value("instances").toArray().size() == 2;},"second instance absent");
        one.insert("switching",true);
        waitFor([&]{return lookup(observer,id).value("switching").toBool();},"transition not reported");
        VERIFY(!lookup(observer,second.id()).value("switching").toBool());
        one = state();
        auto windows = one.value("windows").toArray();
        auto designer = windows.at(1).toObject();
        designer.insert("visible",false);
        designer.insert("minimized",false);
        windows.replace(1,designer);
        auto lab = windows.at(0).toObject();
        lab.insert("visible",true);
        windows.replace(0,lab);
        one.insert("windows",windows);
        one.insert("active","neuron-lab");
        waitFor([&]{return lookup(observer,id).value("active") == "neuron-lab";},"new scenario not visible");
        VERIFY(lookup(observer,id).value("windows") == windows);
        // Missing or malformed snapshots must never be treated as fresh.
        one.insert("unknown","private");
        waitFor([&]{return lookup(observer,id).value("connection") == "disconnected";},"stale GUI remains online");
        VERIFY(lookup(observer,second.id()).value("connection") == "online");
        VERIFY(!QJsonDocument(observer.list()).toJson().contains("private"));
        one.remove("unknown");
        waitFor([&]{return lookup(observer,id).value("connection") == "online";},"GUI did not recover");
    }
    DesktopDirectory restarted;
    waitFor([&]{return restarted.list().value("instances").toArray().size() == 2;},"lost instances on restart");
    second.stop();
    waitFor([&]{return restarted.list().value("instances").toArray().size() == 1;},"stale marker after stop");
    VERIFY(lookup(restarted,id).value("connection") == "online");
    first.stop();
    waitFor([&]{return restarted.list().value("instances").toArray().isEmpty();},"phantom instance");
    VERIFY(QDir(root.path()).isEmpty());
}
} // namespace

int main(int argc, char** argv)
{
    QCoreApplication app(argc,argv);
    try {
        if (argc != 2) return 2;
        if (app.arguments().at(1) == "Schema") schema();
        else if (app.arguments().at(1) == "Lifecycle") lifecycle();
        else if (app.arguments().at(1) == "Opening") openingLifecycle();
        else if (app.arguments().at(1) == "Lab") labSession();
        else if (app.arguments().at(1) == "LabControl") labControl();
        else return 2;
        std::printf("%s OK (Qt %s)\n",argv[1],qVersion());
        return 0;
    } catch (const std::exception& e) {
        std::fprintf(stderr,"%s\n",e.what());
        return 1;
    }
}

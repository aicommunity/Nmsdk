#include "DesktopDirectory.h"
#include "DesktopPresence.h"
#include "DesktopPresence.protocol.h"
#include "PortalBridge.h"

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

QJsonObject result(const QJsonObject& request)
{
    const auto sample = edit(request.value("id").toString());
    const auto row = QJsonObject{{"channel",sample.value("channel")},{"index",0},{"amplitude",0.5}};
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
    for (const auto& wrong : {edit(second.id()),extra}) {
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

    // A confirmed peer accepts an edit but never replies. A separate instance
    // is still usable in the same event loop. There is exactly one delivery.
    const QString slowId = "18446744073709551615";
    QLockFile marker(root.filePath(slowId + ".lock"));
    VERIFY(marker.tryLock(0));
    QLocalServer slow;
    VERIFY(slow.listen(presenceName(presenceFolder(),slowId)));
    int deliveries = 0;
    QObject::connect(&slow,&QLocalServer::newConnection,&slow,[&] {
        auto* peer = slow.nextPendingConnection();
        QObject::connect(peer,&QLocalSocket::disconnected,peer,&QObject::deleteLater);
        const auto receive = [&,peer] {
            if (!peer->canReadLine()) return;
            const auto request = QJsonDocument::fromJson(peer->readLine()).object();
            const auto action = request.value("action");
            if (action == "edit") {++deliveries; return;}
            QJsonObject reply = action == "snapshot"
                ? QJsonObject{{"ok",true},{"state",state()}} : result(request);
            reply.insert("version",1);
            reply.insert("id",slowId);
            reply.insert("pid",action == "snapshot" ? pid : pid + "1");
            peer->write(QJsonDocument(reply).toJson(QJsonDocument::Compact) + '\n');
        };
        QObject::connect(peer,&QLocalSocket::readyRead,peer,receive);
        receive();
    });
    waitFor([&]{return lookup(dir,slowId).value("connection") == "online";},"slow setup");
    VERIFY(send(dir,{{"action","inspect"},{"id",slowId}}).value("error") == "instance_unavailable");
    QObject client;
    QJsonObject unanswered;
    dir.request(&client,edit(slowId),[&](const QJsonObject& value){unanswered = value;});
    waitFor([&]{return deliveries == 1;},"edit not delivered");
    VERIFY(send(dir,edit(second.id())).value("ok").toBool());
    VERIFY(others == 1 && calls == 4 && unanswered.isEmpty());
    waitFor([&]{return !unanswered.isEmpty();},"no timeout");
    VERIFY(unanswered.value("error") == "outcome_unknown" && deliveries == 1);
}

void lifecycle()
{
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
        else return 2;
        std::printf("%s OK (Qt %s)\n",argv[1],qVersion());
        return 0;
    } catch (const std::exception& e) {
        std::fprintf(stderr,"%s\n",e.what());
        return 1;
    }
}

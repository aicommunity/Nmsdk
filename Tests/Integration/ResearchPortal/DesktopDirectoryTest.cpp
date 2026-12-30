#include "DesktopDirectory.h"
#include "DesktopPresence.h"
#include "PortalBridge.h"

#include <QCoreApplication>
#include <QElapsedTimer>
#include <QEventLoop>
#include <QJsonArray>
#include <QJsonDocument>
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

void schema()
{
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

void lifecycle()
{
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

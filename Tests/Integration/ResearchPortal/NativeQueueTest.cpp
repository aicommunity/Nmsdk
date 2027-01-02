#include "RunQueue.h"
#include "DesktopPresence.h"
#include "DesktopPresence.protocol.h"

#include <QCoreApplication>
#include <QDateTime>
#include <QEventLoop>
#include <QTemporaryDir>
#include <QThread>
#include <QUuid>
#include <cmath>
#include <cstdio>
#include <cstdlib>

using namespace NMSDK::portal;

namespace {
#define CHECK(condition) do { if (!(condition)) { \
    std::fprintf(stderr, "%s:%d: %s\n", __FILE__, __LINE__, #condition); std::exit(1); } } while (false)

QString uuid() { return QUuid::createUuid().toString(QUuid::WithoutBraces); }

template<class Ready>
void waitFor(Ready ready)
{
    QElapsedTimer timer;
    timer.start();
    while (!ready()) {
        CHECK(timer.elapsed() < 8000);
        QCoreApplication::processEvents(QEventLoop::AllEvents,20);
        QThread::msleep(5);
    }
}

QJsonObject state()
{
    const QJsonObject designer{{"scenario","designer"},{"visible",true},{"minimized",false}};
    return {{"active","designer"},{"switching",false},{"windows",QJsonArray{designer}},
            {"project",QJsonObject{{"open",true},{"label","Fig5"},{"channels",1}}}};
}

QJsonObject window(const QJsonObject& identity, const QJsonObject& request)
{
    return {{"action","window"},{"owner",identity.value("owner")},
            {"machine",identity.value("machine")},{"request",request}};
}

// Only a fresh Designer submission should have an asynchronous reply.
QJsonObject immediate(RunQueue& queue, DesktopDirectory& desktops, const QJsonObject& request)
{
    QJsonObject response;
    queue.handle(desktops,request,[&](const QJsonObject& value) {
        CHECK(response.isEmpty());
        response = value;
    });
    CHECK(response.value("ok").isBool());
    return response;
}

void refused(const QJsonObject& response, const QString& error)
{
    CHECK(response.size() == 2 && response.value("ok") == false && response.value("error") == error);
}

QJsonObject submission(const QString& id)
{
    return {{"action","submit"},{"experiment","project:variant:Fig5"},{"paused",true},
            {"id",id},{"pid",QString::number(QCoreApplication::applicationPid())},{"command",uuid()},
            {"project",uuid()},{"revision",uuid()},{"channel",uuid()},{"amplitude",0.5}};
}

void invalid(RunQueue& queue, DesktopDirectory& desktops, const QJsonObject& identity,
             const QJsonObject& request)
{
    const auto reject = [&](const QJsonObject& command) {
        refused(immediate(queue,desktops,command),"invalid_command");
    };
    const auto envelope = window(identity,request);
    reject({{"action","windowList"},{"request",request}});
    for (const auto& key : envelope.keys()) {
        auto missing = envelope;
        missing.remove(key);
        reject(missing);
    }
    for (const auto* key : {"owner","machine"}) {
        for (const auto& value : {QJsonValue(1),QJsonValue(""),QJsonValue("0"),
                                  QJsonValue("01"),QJsonValue("18446744073709551616")}) {
            auto bad = envelope;
            bad.insert(key,value);
            reject(bad);
        }
        auto wrong = envelope;
        wrong.insert(key,identity.value(key) == "1" ? "2" : "1");
        refused(immediate(queue,desktops,wrong),"workspace_changed");
    }
    auto extra = envelope;
    extra.insert("path","unknown");
    reject(extra);
    auto forged = request;
    forged.insert("initiatedBy","window");
    reject(forged);
    const QJsonObject paper{{"action","submit"},{"experiment","neuron:variant:Fig5"},
                            {"command",uuid()},{"paused",false}};
    for (const auto& inner : {paper,forged,envelope,QJsonObject{},designer::captureRequest(request),
                              QJsonObject{{"action","unknown"}},QJsonObject{{"action","windowList"}},
                              QJsonObject{{"action","result"},{"id","1"}}})
        reject(window(identity,inner));
    for (const auto* action : {"pause","resume","cancel"}) {
        QJsonObject control{{"action",action},{"id","1"},{"command",uuid()}};
        refused(immediate(queue,desktops,window(identity,control)),"unknown_run");
        control.insert("extra","x");
        reject(window(identity,control));
    }
    CHECK(immediate(queue,desktops,{{"action","windowList"}}) == identity);
}

// Send both copies before processing the capture on the local event loop.
// Cancel from the other interface synchronously, before any worker can start.
QJsonObject duplicate(RunQueue& queue, DesktopDirectory& desktops, const QJsonObject& identity,
                      const QJsonObject& request, bool native)
{
    const auto command = native ? window(identity,request) : request;
    const auto other = native ? request : window(identity,request);
    QJsonObject accepted;
    int replies = 0;
    const auto receive = [&](const QJsonObject& response) {
        if (response.value("ok") != true)
            std::fprintf(stderr, "Unexpected submission response: %s\n", compact(response).constData());
        CHECK(response.size() == 2 && response.value("ok") == true);
        CHECK(designer::validId(response.value("id").toString()));
        if (++replies == 1) {
            accepted = response;
            const QJsonObject cancel{{"action","cancel"},{"command",uuid()},{"id",accepted.value("id")}};
            auto stale = window(identity,cancel);
            stale.insert("owner",identity.value("owner") == "1" ? "2" : "1");
            refused(immediate(queue,desktops,stale),"workspace_changed");
            const auto stop = native ? cancel : window(identity,cancel);
            CHECK(immediate(queue,desktops,stop) == accepted);
            CHECK(immediate(queue,desktops,stop) == accepted);
        } else CHECK(response == accepted);
    };
    queue.handle(desktops,command,receive);
    queue.handle(desktops,command,receive);
    CHECK(replies == 0);
    auto changed = request;
    changed.insert("amplitude",std::nextafter(0.5,1.0));
    const auto conflict = native ? window(identity,changed) : changed;
    refused(immediate(queue,desktops,conflict),"command_conflict");
    refused(immediate(queue,desktops,other),"command_conflict");
    waitFor([&] { return replies == 2; });
    CHECK(immediate(queue,desktops,command) == accepted);
    refused(immediate(queue,desktops,other),"command_conflict");
    refused(immediate(queue,desktops,conflict),"command_conflict");
    waitFor([&] {
        const auto runs = immediate(queue,desktops,{{"action","list"}}).value("runs").toArray();
        return !runs.isEmpty() && runs.last().toObject().value("state") == "cancelled";
    });
    return accepted;
}

// Deterministic dispatcher test. Only the worker boundary is simulated. No
// event-loop turn, child process or wall-clock race between the two senders.
void competingControls(DesktopDirectory& desktops, const QString& executable, const QString& fig5,
                       bool startPaused, bool windowFirst)
{
    QTemporaryDir root;
    CHECK(root.isValid());
    const auto path = root.filePath("queue.json");
    const auto initial = startPaused ? QStringLiteral("paused") : QStringLiteral("running");
    const auto desired = startPaused ? QStringLiteral("pause") : QStringLiteral("run");
    const auto action = startPaused ? QStringLiteral("resume") : QStringLiteral("pause");
    const auto inverse = startPaused ? QStringLiteral("pause") : QStringLiteral("resume");
    const auto pending = startPaused ? QStringLiteral("resuming") : QStringLiteral("pausing");
    const auto submitId = uuid(), first = uuid(), second = uuid();
    const QJsonObject query{{"action","windowList"}};
    QString error;
    QJsonObject identity, ack;
    {
        RunQueue queue(root.path(),executable,fig5,{});
        CHECK(queue.open(error));
        identity = immediate(queue,desktops,query);
        ack = immediate(queue,desktops,{{"action","submit"},{"experiment","neuron:variant:Fig5"},
                                       {"paused",startPaused},{"command",submitId}});
        CHECK(ack.value("ok") == true && designer::validId(ack.value("id").toString()));
    }
    const auto id = ack.value("id").toString();
    const auto dir = root.filePath("runs/" + id);
    const auto request = [&](const QString& op, const QString& key, bool native) {
        const QJsonObject body{{"id",id},{"action",op},{"command",key}};
        return native ? window(identity,body) : body;
    };
    const auto current = [&](RunQueue& queue) {
        const auto runs = immediate(queue,desktops,query).value("runs").toArray();
        CHECK(runs.size() == 1 && runs.first().toObject().value("id") == id);
        return runs.first().toObject().value("state").toString();
    };
    // Persist the launch intent normally written by launch(). The first
    // open() will reconcile the actual state from the fixture's progress.
    ExperimentRecord job;
    CHECK(loadJob(dir,job,error));
    CHECK(saveControl(dir,job,desired,submitId,error));
    CHECK(saveProgress(dir,job,startPaused ? 0 : 64,initial,error));
    auto index = readObject(path);
    auto row = index.value("runs").toArray().first().toObject();
    CHECK(row.value("state") == "queued" && row.value("desired") == desired);
    row.insert("issued",QDateTime::currentDateTimeUtc().toString(Qt::ISODateWithMs));
    row.insert("delivered",submitId);
    row.insert("state","starting");
    index.insert("runs",QJsonArray{row});
    CHECK(atomicWrite(path,compact(index),error));

    const auto accepted = request(action,first,windowFirst);
    const auto competing = request(action,second,!windowFirst);
    {
        RunQueue queue(root.path(),executable,fig5,{});
        CHECK(queue.open(error));
        CHECK(current(queue) == initial);
        CHECK(immediate(queue,desktops,accepted) == ack);
        const auto saved = readLimited(path,65536);
        CHECK(!saved.isEmpty() && current(queue) == initial);
        refused(immediate(queue,desktops,competing),"invalid_transition");
        refused(immediate(queue,desktops,request(action,uuid(),windowFirst)),"invalid_transition");
        refused(immediate(queue,desktops,request(inverse,uuid(),!windowFirst)),"invalid_transition");
        CHECK(immediate(queue,desktops,accepted) == ack);
        refused(immediate(queue,desktops,request(action,first,!windowFirst)),"command_conflict");
        refused(immediate(queue,desktops,request(inverse,first,windowFirst)),"command_conflict");
        CHECK(readLimited(path,65536) == saved);
        const auto persisted = readObject(path);
        const auto journal = persisted.value("commands").toObject();
        CHECK(journal.size() == 2 && journal.contains(first) && !journal.contains(second));
        CHECK((journal.value(first).toObject().value("initiatedBy") == "window") == windowFirst);
        CHECK(persisted.value("runs").toArray().first().toObject().value("command") == first);
        CHECK(readObject(dir+"/control.json").value("command") == submitId);
    }
    {
        // Reopening publishes the saved control. Old progress must not yet
        // count as the worker reaching the requested state.
        RunQueue queue(root.path(),executable,fig5,{});
        CHECK(queue.open(error));
        CHECK(current(queue) == pending);
        const auto delivery = readObject(dir+"/control.json");
        CHECK(delivery.value("command") == first);
        CHECK(delivery.value("action") == (startPaused ? "run" : "pause"));
        CHECK(immediate(queue,desktops,accepted) == ack);
        refused(immediate(queue,desktops,competing),"invalid_transition");
    }
    CHECK(saveProgress(dir,job,64,startPaused ? "running" : "paused",error));
    {
        RunQueue queue(root.path(),executable,fig5,{});
        CHECK(queue.open(error));
        CHECK(current(queue) == (startPaused ? "running" : "paused"));
        CHECK(immediate(queue,desktops,request(inverse,uuid(),!windowFirst)) == ack);
        const auto saved = readLimited(path,65536);
        CHECK(immediate(queue,desktops,accepted) == ack);
        CHECK(!saved.isEmpty() && readLimited(path,65536) == saved);
        const auto cancel = request("cancel",uuid(),windowFirst);
        CHECK(immediate(queue,desktops,cancel) == ack);
        CHECK(immediate(queue,desktops,cancel) == ack);
        refused(immediate(queue,desktops,request(inverse,uuid(),!windowFirst)),"cancellation_pending");
    }
}
} // namespace

int main(int argc, char** argv)
{
    QCoreApplication app(argc,argv);
    CHECK(app.arguments().size() == 2);
    const auto fig5 = app.arguments().at(1);
    const auto executable = app.applicationFilePath();
    QTemporaryDir base;
    CHECK(base.isValid());
    CHECK(qputenv("NMSDK_PORTAL_INSTANCES",base.filePath("instances").toLocal8Bit()));
    DesktopPresence desktop;
    int captures = 0;
    CHECK(desktop.start(state,[&](QJsonObject request) {
        const auto original=request;
        // Keep the received action available to Qt's reply validator.
        // On Qt 5.15.2 take() can clear a value in another shared copy.
        CHECK(request.value("action") == "capture");
        request.remove("action");
        ++captures;
        request.remove("id");
        request.remove("pid");
        request.insert("ok",true);
        request.insert("dirty",true);
        request.insert("modelSha256",QString(64,'a'));
        auto check=request;
        check.insert("id",original.value("id"));
        check.insert("pid",original.value("pid"));
        check.insert("version",1);
        CHECK(designer::validReply(original,check,original.value("pid").toString()));
        return request;
    }));
    DesktopDirectory desktops;
    waitFor([&] { return desktops.list().value("instances").toArray().size() == 1; });
    const auto first = submission(desktop.id());
    const auto second = submission(desktop.id());
    QJsonObject identity, native, browser, saved;
    const QJsonObject query{{"action","windowList"}};
    QString error;
    {
        RunQueue queue(base.path(),executable,fig5,{});
        CHECK(queue.open(error));
        identity = immediate(queue,desktops,query);
        CHECK(identity.size() == 4 && identity.value("ok") == true && identity.value("runs") == QJsonArray{});
        CHECK(designer::validId(identity.value("owner").toString()));
        CHECK(designer::validId(identity.value("machine").toString()));
        invalid(queue,desktops,identity,first);
        native = duplicate(queue,desktops,identity,first,true);
        browser = duplicate(queue,desktops,identity,second,false);
        CHECK(captures == 2 && native != browser);
        saved = immediate(queue,desktops,query);
        const auto web = immediate(queue,desktops,{{"action","list"}});
        CHECK(web.size() == 3 && web.value("runs") == saved.value("runs"));
        CHECK(designer::validDigest(web.value("queue").toString()));
        auto stale = second;
        stale.insert("queue",QString(64,'b'));
        refused(immediate(queue,desktops,stale),"workspace_changed");
        stale.insert("queue",web.value("queue"));
        CHECK(immediate(queue,desktops,stale) == browser);
        const auto runs = web.value("runs").toArray();
        CHECK(runs.size() == 2 && runs.first().toObject().value("initiatedBy") == "window");
        CHECK(!runs.last().toObject().contains("initiatedBy"));
        for (int i = 0; i < runs.size(); ++i) {
            const auto dir = base.filePath("runs/" + runs.at(i).toObject().value("id").toString());
            ExperimentRecord job;
            CHECK(loadJob(dir,job,error));
            CHECK(job.run.initiatedBy == (i == 0 ? Interface::Window : Interface::Browser));
        }
    }
    desktop.stop();
    for (bool startPaused : {true,false})
        for (bool windowFirst : {true,false})
            competingControls(desktops,executable,fig5,startPaused,windowFirst);
    {
        RunQueue queue(base.path(),executable,fig5,{});
        CHECK(queue.open(error));
        CHECK(immediate(queue,desktops,query) == saved);
        CHECK(immediate(queue,desktops,window(identity,first)) == native);
        CHECK(immediate(queue,desktops,second) == browser);
        refused(immediate(queue,desktops,first),"command_conflict");
        refused(immediate(queue,desktops,window(identity,second)),"command_conflict");
        auto moved = window(identity,first);
        moved.insert("machine",identity.value("machine") == "1" ? "2" : "1");
        refused(immediate(queue,desktops,moved),"workspace_changed");
        CHECK(captures == 2);
    }
    // Neither editing just the index nor also relabelling the journal can
    // turn the persisted native request into a browser submission.
    const auto path = base.filePath("queue.json");
    auto index = readObject(path);
    auto rows = index.value("runs").toArray();
    auto row = rows.first().toObject();
    row.remove("initiatedBy");
    rows.replace(0,row);
    index.insert("runs",rows);
    for (int attempt = 0; attempt < 2; ++attempt) {
        CHECK(atomicWrite(path,compact(index),error));
        RunQueue corrupt(base.path(),executable,fig5,{});
        error.clear();
        CHECK(!corrupt.open(error) && error.contains("origin"));
        const auto key = first.value("command").toString();
        auto journal = index.value("commands").toObject();
        auto entry = journal.value(key).toObject();
        entry.remove("initiatedBy");
        journal.insert(key,entry);
        index.insert("commands",journal);
    }
    std::printf("NativeQueueTest passed (Qt %s)\n",qVersion());
    return 0;
}

#include "PortalServer.h"
#include "PortalBridge.h"
#include "RunFiles.h"

#include <QCoreApplication>
#include <QElapsedTimer>
#include <QEventLoop>
#include <QHostAddress>
#include <QJsonArray>
#include <QJsonDocument>
#include <QJsonObject>
#include <QLocalServer>
#include <QLocalSocket>
#include <QNetworkProxy>
#include <QTcpSocket>
#include <QTemporaryDir>
#include <QTimer>
#include <cstdio>
#include <cstdlib>

using namespace NMSDK::portal;

namespace {
#define CHECK(condition) do { if (!(condition)) { \
    std::fprintf(stderr, "%s:%d: %s\n", __FILE__, __LINE__, #condition); std::exit(1); } } while (false)

const QByteArray indexPage =
    "<!doctype html><link rel=\"stylesheet\" href=\"/assets/site.css\">"
    "<a href=\"https://example.invalid/paper\" rel=\"noopener noreferrer\">Publication</a>"
    "<script src=\"/assets/app.js\"></script>";

QByteArray host(const PortalServer& server)
{
    return "127.0.0.1:" + QByteArray::number(server.port());
}

QByteArray request(const PortalServer& server, const QByteArray& target, const QByteArray& method = "GET")
{
    return method + " " + target + " HTTP/1.1\r\nHost: " + host(server) + "\r\n\r\n";
}

// The test and server use the same event loop. Only the numeric IPv4 loopback is contacted.
QByteArray exchange(const PortalServer& server, const QByteArray& first,
                    const QByteArray& rest = {}, int deadlineMs = 2000)
{
    QEventLoop loop;
    QTcpSocket client;
    client.setProxy(QNetworkProxy::NoProxy);
    bool connected = false, closed = false;
    QObject::connect(&client, &QTcpSocket::connected, &loop, [&] {
        connected = true;
        CHECK(client.peerAddress() == QHostAddress::LocalHost);
        client.write(first);
        if (!rest.isEmpty())
            QTimer::singleShot(20, &client, [&] { client.write(rest); });
    });
    QObject::connect(&client, &QTcpSocket::disconnected, &loop, [&] {
        closed = true;
        loop.quit();
    });
    QTimer::singleShot(deadlineMs, &loop, &QEventLoop::quit);
    client.connectToHost(QHostAddress::LocalHost, server.port());
    loop.exec();
    CHECK(connected && closed);
    return client.readAll();
}

void status(const QByteArray& response, int code)
{
    if (!response.startsWith("HTTP/1.1 " + QByteArray::number(code) + " ")) {
        std::fprintf(stderr, "Expected HTTP %d, received %s\n", code, response.left(64).constData());
        std::exit(1);
    }
    CHECK(response.contains("\r\nConnection: close\r\n"));
    CHECK(response.contains("\r\nCache-Control: no-store\r\n"));
    CHECK(response.contains("\r\nContent-Security-Policy: default-src 'self';"));
    CHECK(!response.contains("unsafe-inline"));
    CHECK(!response.toLower().contains("access-control-allow-"));
}

void resources(PortalServer& server)
{
    const auto get = request(server, "/");
    const auto response = exchange(server, get.left(10), get.mid(10));
    status(response, 200);
    CHECK(response.endsWith("\r\n\r\n" + indexPage));
    CHECK(response.contains("Content-Type: text/html; charset=utf-8\r\n"));
    CHECK(response.contains("Referrer-Policy: no-referrer\r\n"));
    CHECK(response.contains("X-Content-Type-Options: nosniff\r\n"));
    CHECK(exchange(server, request(server, "/index.html")) == response);
    const auto head = exchange(server, request(server, "/", "HEAD"));
    status(head, 200);
    CHECK(head + indexPage == response);
    CHECK(head.contains("Content-Length: " + QByteArray::number(indexPage.size()) + "\r\n"));
    CHECK(exchange(server, request(server, "/assets/app.js")).endsWith("\r\n\r\n'use strict';"));
    CHECK(exchange(server, request(server, "/assets/site.css")).contains("Content-Type: text/css;"));
    const auto json = exchange(server, request(server, "/data.json"));
    CHECK(json.contains("Content-Type: application/json\r\n"));
    CHECK(json.endsWith("\r\n\r\n{\"ok\":true}"));
    status(exchange(server, request(server, "/absent.txt")), 404);
    status(exchange(server, "GET / HTTP/1.1\r\nhOsT: " + host(server) + "\r\nContent-Length: 0\r\n\r\n"), 200);
}

void boundaries(PortalServer& server)
{
    const QByteArray base = "GET / HTTP/1.1\r\n";
    const auto local = base + "Host: " + host(server) + "\r\n";
    status(exchange(server, base + "\r\n"), 400);
    status(exchange(server, base + "Host: localhost:" + QByteArray::number(server.port()) + "\r\n\r\n"), 400);
    status(exchange(server, base + "Host: 127.0.0.1\r\n\r\n"), 400);
    status(exchange(server, local + "Host: " + host(server) + "\r\n\r\n"), 400);
    status(exchange(server, local + "Content-Length: 1\r\n\r\n"), 400);
    status(exchange(server, local + "Transfer-Encoding: chunked\r\n\r\n"), 400);
    status(exchange(server, local + "Invalid Name: value\r\n\r\n"), 400);
    const auto post = exchange(server, request(server, "/", "POST"));
    status(post, 405);
    CHECK(post.contains("\r\nAllow: GET, HEAD\r\n"));
    for (const auto* path : {"/../model", "/a/../data.json", "/%2E%2E/file", "//files", "/x\\y", "/?file=x"})
        status(exchange(server, request(server, path)), 400);
    status(exchange(server, request(server, "/" + QByteArray(2048, 'a'))), 414);
    status(exchange(server, local + "X-Long: " + QByteArray(16384, 'x')), 431);
    status(exchange(server, request(server, "/")), 200);
}

void lifecycle(PortalServer& server)
{
    const auto previous = server.port();
    CHECK(!server.listen() && !server.errorString().isEmpty());
    CHECK(previous == server.port());
    server.close();
    CHECK(server.port() == 0 && server.url().isEmpty());
    CHECK(server.listen(previous));
    CHECK(server.port() == previous && server.errorString().isEmpty());
    status(exchange(server, request(server, "/")), 200);
    PortalServer badPath({{"/../index.html", {"text/html", "not served"}}});
    CHECK(!badPath.listen() && badPath.port() == 0);
    PortalServer badType({{"/", {"text/html\r\nOther: value", "not served"}}});
    CHECK(!badType.listen() && !badType.errorString().isEmpty());
    PortalServer oversized({{"/", {"text/html", QByteArray(16 * 1024 * 1024 + 1, 'x')}}});
    CHECK(!oversized.listen());
}

void timeout(PortalServer& server)
{
    QElapsedTimer clock;
    clock.start();
    CHECK(exchange(server, "GET / HTTP/1.1\r\nHo", {}, 8000).isEmpty());
    CHECK(clock.elapsed() >= 4000 && clock.elapsed() < 8000);
    status(exchange(server, request(server, "/")), 200);
}

void bridge(PortalServer& server, bool irisOnly=false)
{
    QTemporaryDir workspace;
    CHECK(workspace.isValid());
    status(exchange(server, request(server, "/api/runs")), 404);
    status(exchange(server, request(server, "/api/instances")), 404);
    status(exchange(server, request(server, "/api/designer")), 404);
    server.close();
    CHECK(!server.listen(0, "."));
    CHECK(!server.listen(0, workspace.filePath("missing")));
    CHECK(server.listen(0, workspace.path()));

    const QByteArray tag = "X-NeuroModeler: portal\r\n";
    const QByteArray origin = "Origin: http://" + host(server) + "\r\n";
    const QByteArray type = "Content-Type: application/json\r\n";
    const auto get = [&](const QByteArray& path) {
        return "GET " + path + " HTTP/1.1\r\nHost: " + host(server) + "\r\n" + tag + "\r\n";
    };
    const auto post = [&](const QByteArray& body) {
        return "POST /api/runs HTTP/1.1\r\nHost: " + host(server) + "\r\n" + tag + origin + type +
               "Content-Length: " + QByteArray::number(body.size()) + "\r\n\r\n" + body;
    };
    const auto designerPost = [&](const QByteArray& body) {
        return post(body).replace("POST /api/runs ", "POST /api/designer ");
    };
    const QByteArray inspect = R"({"action":"inspect","id":"18446744073709551615"})";
    const QByteArray edit = R"({"action":"edit","id":"18446744073709551615","command":"a1234567-89ab-4cde-8fed-0123456789ab","project":"b1234567-89ab-4cde-8fed-0123456789ab","revision":"c1234567-89ab-4cde-8fed-0123456789ab","channel":"d1234567-89ab-4cde-8fed-0123456789ab","component":"PGenerator","property":"Amplitude","value":-0.5})";
    const QByteArray save = R"({"action":"save","id":"18446744073709551615","pid":"51","command":"a1234567-89ab-4cde-8fed-0123456789ab","project":"b1234567-89ab-4cde-8fed-0123456789ab","revision":"c1234567-89ab-4cde-8fed-0123456789ab"})";
    const QByteArray copy = QByteArray(save).replace("save","copy");
    const QByteArray lookup = QByteArray(copy).replace("\"action\":\"copy\"","\"action\":\"receipt\",\"operation\":\"copy\"");
    status(exchange(server, designerPost(edit)), 503);
    const QByteArray list = get("/api/runs");
    const auto unavailable = exchange(server, list);
    status(unavailable, 503);
    CHECK(unavailable.contains("Content-Type: application/json\r\n"));
    CHECK(unavailable.contains("\"ok\":false") && !unavailable.contains(workspace.path().toUtf8()));

    QLocalServer dispatcher;
    CHECK(dispatcher.listen(dispatcherName(workspace.path())));
    QList<QByteArray> received;
    int tailDelayMs = 10;
    const auto queueField = QByteArray("\"queue\":\"") + QByteArray(64,'a') + "\",";
    QByteArray reply = "{" + queueField + R"("ok":true,"runs":[]})";
    QObject::connect(&dispatcher, &QLocalServer::newConnection, &dispatcher, [&] {
        auto* peer = dispatcher.nextPendingConnection();
        CHECK(peer);
        QObject::connect(peer, &QLocalSocket::disconnected, peer, &QObject::deleteLater);
        const auto read = [&, peer] {
            if (!peer->canReadLine()) return;
            received.append(peer->readLine());
            CHECK(!peer->bytesAvailable());
            if (reply.isEmpty()) return;
            peer->write(reply.left(4));
            QTimer::singleShot(tailDelayMs, peer, [peer, tail = reply.mid(4)] {
                peer->write(tail + '\n');
                // The client closes the pipe after consuming the complete frame.
            });
        };
        QObject::connect(peer, &QLocalSocket::readyRead, peer, read);
        read();
    });

    if (irisOnly) {
        const auto id=QStringLiteral("a1234567-89ab-4cde-8fed-0123456789ab");
        const QString queue(64, 'a');
        const auto start=compact({{"action","irisStart"},{"after",""},{"command",id},{"queue",queue}});
        const auto body=post(start).replace("POST /api/runs ", "POST /api/iris2022 ");
        status(exchange(server,QByteArray(body).replace(tag,"")),403);
        status(exchange(server,QByteArray(body).replace(origin,"")),403);
        status(exchange(server,post(start)),400);
        CHECK(received.isEmpty());
        // Emulate six slow durable writes, including the case where a status
        // read has to wait for the pending copy. The short deadline for
        // incomplete HTTP headers is exercised independently in Timeout.
        tailDelayMs=5500;
        reply=compact({{"ok",true},{"id",id},{"queue",queue}});
        const auto accepted=exchange(server,body,{},9500);
        status(accepted,200);
        CHECK(accepted.endsWith("\r\n\r\n"+reply) && received.size()==1);
        CHECK(received.takeFirst()==start+'\n');
        reply=compact({{"ok",true},{"enabled",true},{"run",QJsonValue::Null},{"queue",queue}});
        const auto statusReply=exchange(server,get("/api/iris2022"),{},9500);
        status(statusReply,200);
        CHECK(statusReply.endsWith("\r\n\r\n"+reply) && received.size()==1);
        CHECK(received.takeFirst()=="{\"action\":\"irisStatus\"}\n");
        tailDelayMs=10;
        reply=compact({{"ok",true},{"id",id},{"queue",QString(64,'b')}});
        const auto changed=exchange(server,body);
        status(changed,503);
        CHECK(changed.contains("outcome_unknown") && received.size()==1);
        return;
    }
    const QByteArray submit = R"({"action":"submit","command":"a1234567-89ab-4cde-8fed-0123456789ab","experiment":"neuron:variant:Fig5","paused":false})";
    const QByteArray capture = R"({"action":"capture","id":"18446744073709551615","pid":"18446744073709551615","command":"a1234567-89ab-4cde-8fed-0123456789ab","project":"b1234567-89ab-4cde-8fed-0123456789ab","revision":"c1234567-89ab-4cde-8fed-0123456789ab","channel":"d1234567-89ab-4cde-8fed-0123456789ab","amplitude":0.5})";
    const auto projectSubmit = QByteArray(capture).replace("\"capture\"",
        R"("submit","experiment":"project:variant:Fig5","paused":false)");
    const QByteArray pause = R"({"action":"pause","command":"a1234567-89ab-4cde-8fed-0123456789ab","id":"17"})";
    const auto replayQueue = compact({{"action","replay"},{"command","a1234567-89ab-4cde-8fed-0123456789ab"},
        {"replayOf","17"},{"originalReceiptSha256",QString(64,'b')},{"paused",true},{"queue",QString(64,'a')}});
    const QByteArray windowList = R"({"action":"windowList"})";
    const auto window = [](const QByteArray& inner) {
        return compact({{"action","window"},{"owner","1"},{"machine","2"},
                        {"request",QJsonDocument::fromJson(inner).object()}});
    };
    for (const auto& internal : {windowList,window(projectSubmit),window(pause),
                                 QByteArray(projectSubmit).replace("}",",\"initiatedBy\":\"window\"}")}) {
        status(exchange(server,post(internal)),400);
        status(exchange(server,designerPost(internal)),400);
    }
    status(exchange(server, request(server, "/api/runs")), 403);
    status(exchange(server, request(server, "/api/runs", "OPTIONS")), 405);
    status(exchange(server, QByteArray(list).replace(tag, tag + "Origin: null\r\n")), 403);
    status(exchange(server, post(submit).replace(origin, "")), 403);
    status(exchange(server, post(submit).replace(origin, "Origin: http://127.0.0.1:0\r\n")), 403);
    status(exchange(server, post(submit).replace(tag, "")), 403);
    status(exchange(server, post(submit).replace(tag, tag + tag)), 400);
    status(exchange(server, post(submit).replace(origin, origin + origin)), 400);
    status(exchange(server, post(submit).replace(type, "Content-Type: text/plain\r\n")), 415);
    status(exchange(server, post(submit).replace(type, type + type)), 400);
    status(exchange(server, post(submit).replace(type, type + "Content-Length: 0\r\n")), 400);
    status(exchange(server, post(submit) + post(submit)), 400);
    status(exchange(server, post(QByteArray(1025, ' '))), 400);
    status(exchange(server, designerPost(capture)), 400);
    status(exchange(server, designerPost(projectSubmit)), 400);
    status(exchange(server, post(projectSubmit).replace(tag, "")), 403);
    status(exchange(server, post(projectSubmit).replace(origin, "")), 403);
    for (const auto& invalid : {capture,
            QByteArray(submit).replace("neuron:", "project:"),
            QByteArray(projectSubmit).replace("project:", "neuron:"),
            QByteArray(projectSubmit).replace("Fig5","Iris"),
            QByteArray(projectSubmit).replace("false","0"),
            QByteArray(projectSubmit).replace("a123","A123"),
            QByteArray(projectSubmit).replace("b123","B123"),
            QByteArray(projectSubmit).replace("c123","C123"),
            QByteArray(projectSubmit).replace("d123","D123"),
            QByteArray(projectSubmit).replace("\"pid\":\"18446744073709551615\"","\"pid\":1"),
            QByteArray(projectSubmit).replace("\"id\":\"18446744073709551615\"","\"id\":\"01\""),
            QByteArray(projectSubmit).replace("0.5","false"),
            QByteArray(projectSubmit).replace("0.5","\"0.5\""),
            QByteArray(projectSubmit).replace("0.5","1e9999"),
            QByteArray(projectSubmit).replace("0.5","0,\"amplitude\":1"),
            QByteArray(projectSubmit).replace("}",",\"path\":\"private\"}"),
            QByteArray(projectSubmit).replace("}",",\"dirty\":false}")})
        status(exchange(server, post(invalid)), 400);
    for (const auto& invalid : {QByteArray(replayQueue).replace("\"17\"","17"),
            QByteArray(replayQueue).replace("\"17\"","\"017\""),QByteArray(replayQueue).replace("true","0"),
            QByteArray(replayQueue).replace(QByteArray(64,'b'),QByteArray(64,'B')),
            QByteArray(replayQueue).replace("}",",\"mode\":\"interactive\"}"),
            QByteArray(replayQueue).replace("}",",\"replayOf\":\"17\"}"),
            QByteArray(replayQueue).replace("originalReceiptSha256","receiptSha256")})
        status(exchange(server,post(invalid)),400);
    for (const auto* path : {"/api/runs/0/result", "/api/runs/01/result", "/api/runs/-1/result",
                             "/api/runs/18446744073709551616/result", "/api/runs/17/file"})
        status(exchange(server, get(path)), 404);
    for (const auto& invalid : {QByteArray("{}"), QByteArray(submit).replace("Fig5", "Iris2022"),
            QByteArray(submit).replace("false", "0"), QByteArray(submit).replace("a123", "A123"),
            QByteArray(submit).replace("false", "false,\"path\":\"x\""),
            QByteArray(submit).replace("false", "false,\"paused\":true"),
            QByteArray(pause).replace("pause", "list"), QByteArray(pause).replace("pause", "run"),
            QByteArray(pause).replace("\"17\"", "17"), QByteArray(pause).replace("17", "00")})
        status(exchange(server, post(invalid)), 400);
    const auto noGet = exchange(server, get("/api/designer"));
    status(noGet, 405);
    CHECK(noGet.contains("\r\nAllow: POST\r\n"));
    status(exchange(server, designerPost(inspect).replace(origin, "")), 403);
    status(exchange(server, designerPost(edit).replace(origin, "Origin: null\r\n")), 403);
    status(exchange(server, designerPost(inspect).replace(tag, "")), 403);
    status(exchange(server, designerPost(edit).replace(type, "Content-Type: text/plain\r\n")), 415);
    status(exchange(server, post(inspect)), 400);
    status(exchange(server, designerPost(save).replace(origin, "")), 403);
    status(exchange(server, designerPost(copy).replace(tag, "")), 403);
    status(exchange(server, designerPost(lookup).replace(origin, "Origin: null\r\n")), 403);
    status(exchange(server, post(save)), 400);
    for (const auto& invalid : {pause, submit,
            QByteArray(save).replace("\"51\"","51"),
            QByteArray(save).replace("\"51\"","\"051\""),
            QByteArray(save).replace("\"51\"","\"0\""),
            QByteArray(save).replace("\"51\"","\"18446744073709551616\""),
            QByteArray(save).replace("}",",\"pid\":\"51\"}"),
            QByteArray(save).replace("}",",\"operation\":\"save\"}"),
            QByteArray(copy).replace("}",",\"path\":\"private\"}"),
            QByteArray(copy).replace("}",",\"destination\":\"original\"}"),
            QByteArray(copy).replace("a123","A123"),
            QByteArray(save).replace("b123","B123"),
            QByteArray(lookup).replace("c123","C123"),
            QByteArray(lookup).replace("copy","edit"),
            QByteArray(lookup).replace("}",",\"replayed\":true}"),
            QByteArray(save).replace("save","receipt"),
            QByteArray(inspect).replace("18446744073709551615","18446744073709551616"),
            QByteArray(inspect).replace("18446744073709551615","01"),
            QByteArray(inspect).replace("18446744073709551615","0"),
            QByteArray(inspect).replace("\"18446744073709551615\"","1"),
            QByteArray(inspect).replace("}",",\"id\":\"17\"}"),
            QByteArray(inspect).replace("}",",\"path\":\"private\"}"),
            QByteArray(edit).replace("PGenerator","Generator"),
            QByteArray(edit).replace("Amplitude","Gain"),
            QByteArray(edit).replace("a123","A123"),
            QByteArray(edit).replace("b1234567-89ab-4cde-8fed-0123456789ab","00000000-0000-0000-0000-000000000000"),
            QByteArray(edit).replace("c1234567-89ab-4cde-8fed-0123456789ab","{c1234567-89ab-4cde-8fed-0123456789ab}"),
            QByteArray(edit).replace("d123","d"),
            QByteArray(edit).replace("-0.5","false"),
            QByteArray(edit).replace("-0.5","null"),
            QByteArray(edit).replace("-0.5","1e9999"),
            QByteArray(edit).replace("-0.5","\"0.5\""),
            QByteArray(edit).replace("-0.5","0,\"value\":1")})
        status(exchange(server, designerPost(invalid)), 400);
    CHECK(received.isEmpty());

    const auto response = exchange(server, list);
    status(response, 200);
    CHECK(response.endsWith("\r\n\r\n" + reply));
    CHECK(received.takeFirst() == "{\"action\":\"list\"}\n");
    status(exchange(server, request(server, "/api/instances")), 403);
    const auto previousReply = reply;
    reply=R"({"instances":[],"ok":true})";
    status(exchange(server, get("/api/instances")), 200);
    CHECK(received.takeFirst() == "{\"action\":\"instances\"}\n");
    const QByteArray lab = R"({"view":"project","project":"a1234567-89ab-4cde-8fed-0123456789ab","label":"Fig5","run":{"id":"b1234567-89ab-4cde-8fed-0123456789ab","pid":"97","phase":"paused","ticks":1,"hz":8000,"point":0,"points":0}})";
    const auto labListing = QByteArray(R"({"ok":true,"instances":[{"id":"72","pid":"51","connection":"online","active":"neuron-lab","switching":false,"windows":[{"scenario":"neuron-lab","visible":true,"minimized":false}],"project":{"open":false,"label":"","channels":0},"lab":)") + lab + "}]}";
    reply=labListing;
    const auto listed=exchange(server, get("/api/instances"));
    status(listed,200);
    const auto bodyOffset=listed.indexOf("\r\n\r\n");
    CHECK(bodyOffset>0);
    const auto bodyJson=listed.mid(bodyOffset+4);
    if(QJsonDocument::fromJson(bodyJson)!=QJsonDocument::fromJson(reply))
        std::fprintf(stderr,"Unexpected public list %s\n",bodyJson.constData());
    CHECK(QJsonDocument::fromJson(bodyJson)==QJsonDocument::fromJson(reply));
    CHECK(received.takeFirst()=="{\"action\":\"instances\"}\n");
    for (const auto& corrupt : {QByteArray(labListing).replace("Fig5","private/path"),
                                QByteArray(labListing).replace("97","51"),
                                QByteArray(labListing).replace("paused","completed"),
                                QByteArray(labListing).replace("\"hz\":8000","\"hz\":0"),
                                QByteArray(labListing).replace("\"ticks\":1","\"ticks\":-1"),
                                QByteArray(labListing).replace("\"points\":0","\"notes\":\"private\""),
                                QByteArray(labListing).replace("neuron-lab","designer"),
                                QByteArray(R"({"ok":true,"runs":[]})")}) {
        reply=corrupt;
        const auto invalid=exchange(server, get("/api/instances"));
        status(invalid,502);
        CHECK(!invalid.contains("private") && !invalid.contains("Fig5"));
        CHECK(received.takeFirst()=="{\"action\":\"instances\"}\n");
    }
    reply=previousReply;
    status(exchange(server, get("/api/runs/17/result")), 200);
    CHECK(received.takeFirst() == "{\"action\":\"result\",\"id\":\"17\"}\n");
    for (const auto& body : {submit, QByteArray(submit).replace("false", "true"), pause,
                             QByteArray(pause).replace("pause", "resume"), QByteArray(pause).replace("pause", "cancel")}) {
        const auto raw = post(body);
        status(exchange(server, raw.left(raw.size() - 3), raw.right(3)), 200);
        CHECK(received.size() == 1);
        CHECK(received.takeFirst() == QJsonDocument::fromJson(body).toJson(QJsonDocument::Compact) + '\n');
    }

    reply=R"({"ok":true,"id":"18"})";
    status(exchange(server,post(replayQueue)),200);
    CHECK(received.takeFirst()==replayQueue+'\n');
    reply=R"({"ok":false,"error":"replay_changed"})";
    status(exchange(server,post(replayQueue)),409);
    CHECK(received.takeFirst()==replayQueue+'\n');
    reply=R"({"ok":true,"id":"19","private":true})";
    status(exchange(server,post(replayQueue)),502);
    CHECK(received.takeFirst()==replayQueue+'\n');
    reply=previousReply;
    const auto editObject = QJsonDocument::fromJson(edit).object();
    const auto id = editObject.value("id");
    const auto encode = [](const QJsonObject& value) {
        return QJsonDocument(value).toJson(QJsonDocument::Compact);
    };
    const auto instancePost = [&](const QByteArray& body) {
        return post(body).replace("POST /api/runs ", "POST /api/instances ");
    };
    {
        const auto labPost = [&](const QByteArray& body) {
            return post(body).replace("POST /api/runs ", "POST /api/lab ");
        };
        QJsonObject labRead{{"action","labStatus"},{"id",id},{"pid","51"},
            {"project",editObject.value("project")},{"runId",editObject.value("channel")}};
        auto labStep=labRead;
        labStep.insert("action","labStep");
        labStep.insert("control",editObject.value("revision"));
        labStep.insert("command",editObject.value("command"));
        auto receipt=labStep;
        receipt.insert("action","labReceipt");
        receipt.insert("operation","labStep");
        const auto stepBody=encode(labStep);
        const auto noLabRead=exchange(server,get("/api/lab"));
        status(noLabRead,405);
        CHECK(noLabRead.contains("\r\nAllow: POST\r\n"));
        for (const auto& data : {encode(labRead),stepBody,encode(receipt)}) {
            status(exchange(server,labPost(data).replace(origin,"")),403);
            status(exchange(server,labPost(data).replace(tag,"")),403);
            status(exchange(server,labPost(data).replace(type,"Content-Type: text/plain\r\n")),415);
            status(exchange(server,designerPost(data)),400);
            status(exchange(server,instancePost(data)),400);
            status(exchange(server,post(data)),400);
        }
        for (const auto& bad : {edit,submit,inspect,
                QByteArray(stepBody).replace("labStep","labStart"),
                QByteArray(stepBody).replace("labStep","labStatus"),
                QByteArray(stepBody).replace("}",",\"runId\":\"17\"}"),
                QByteArray(stepBody).replace("}",",\"childPid\":\"52\"}"),
                QByteArray(stepBody).replace("}",",\"path\":\"private\"}"),
                QByteArray(stepBody).replace("c123","C123"),
                QByteArray(stepBody).replace("d123","D123"),
                QByteArray(stepBody).replace("\"pid\":\"51\"","\"pid\":51"),
                QByteArray(encode(receipt)).replace("labStep","labStatus")})
            status(exchange(server,labPost(bad)),400);
        CHECK(received.isEmpty());
        const auto labExchange=[&](const QJsonObject& req,const QJsonObject& response,int expected){
            reply=encode(response);
            const auto body=encode(req);
            const auto http=exchange(server,labPost(body));
            status(http,expected);
            CHECK(received.size()==1 && received.takeFirst()==body+'\n');
            if (expected==200 || expected==409) CHECK(http.endsWith(reply));
            return http;
        };
        QJsonObject sample{{"ok",true},{"version",1},{"id",id},{"pid","51"},
            {"project",labRead.value("project")},{"runId",labRead.value("runId")},
            {"operation","labStatus"},{"control",labStep.value("control")},{"replayed",false},
            {"actor","desktop"},{"command",""},{"phase","paused"},{"childPid","52"},{"ticks",1},{"hz",8000}};
        labExchange(labRead,sample,200);
        sample.insert("operation","labStep");
        sample.insert("command",labStep.value("command"));
        sample.insert("actor","portal");
        sample.insert("phase","running");
        sample.insert("control","e1234567-89ab-4cde-8fed-0123456789ab");
        labExchange(labStep,sample,200);
        const auto badReplay=labExchange(receipt,sample,502);
        CHECK(!badReplay.contains("outcome_unknown"));
        sample.insert("replayed",true);
        labExchange(receipt,sample,200);
        labExchange(labStep,sample,200);
        for (const auto& field : {"control","command","project","runId","childPid","id","pid","version","private"}) {
            auto bad=sample;
            bad.insert(field,"not-public");
            auto unknown=labExchange(labStep,bad,503);
            CHECK(unknown.contains("outcome_unknown") && !unknown.contains("not-public"));
        }
        const QJsonObject conflict{{"ok",false},{"version",1},{"id",id},{"pid","51"},{"error","revision_conflict"}};
        labExchange(labStep,conflict,409);
        auto missingReceipt=conflict;
        missingReceipt.insert("error","receipt_missing");
        labExchange(receipt,missingReceipt,409);
        labExchange(labRead,missingReceipt,502);
        const QJsonObject view{{"action","labEvidence"},{"id",id},{"pid","51"},{"nonce",labStep.value("command")}};
        const auto viewBody=encode(view);
        for (const auto& route : {designerPost(viewBody),instancePost(viewBody),post(viewBody),
                post(viewBody).replace("POST /api/runs ","POST /api/servers ")})
            status(exchange(server,route),400);
        status(exchange(server,labPost(viewBody).replace(origin,"")),403);
        status(exchange(server,labPost(viewBody).replace(tag,"")),403);
        for (const auto& bad : {QByteArray(viewBody).replace("}",",\"id\":\"17\"}"),
                QByteArray(viewBody).replace("}",",\"file\":\"private\"}"),
                QByteArray(viewBody).replace("\"pid\":\"51\"","\"pid\":51"),
                QByteArray(viewBody).replace("\"nonce\"","\"command\""),
                QByteArray(viewBody).replace("labEvidence","labStatus")})
            status(exchange(server,labPost(bad)),400);
        CHECK(received.isEmpty());
        const QJsonObject row{{"topic","01"},{"skill","desktop"},{"action","first-step"},{"interface","window"},
                              {"runKey",QString(64,'a')},{"proofKey",QString(64,'b')},{"completedAt",1234}};
        const QJsonObject snapshot{{"ok",true},{"id",id},{"pid","51"},{"version",1},{"operation","labEvidence"},
                                   {"nonce",view.value("nonce")},{"evidence",QJsonArray{row}}};
        labExchange(view,snapshot,200);
        for (const auto& field:{"pid","id","operation","nonce","version","private"}) {
            auto bad=snapshot;
            bad.insert(field,"not-public");
            auto response=labExchange(view,bad,502);
            CHECK(!response.contains("not-public") && !response.contains("outcome_unknown"));
        }
        auto altered=row;
        altered.insert("path","not-public");
        auto invalid=snapshot;
        invalid.insert("evidence",QJsonArray{row,altered});
        CHECK(!labExchange(view,invalid,502).contains("not-public"));
        labExchange(labRead,snapshot,502);
        labExchange(view,sample,502);
        auto noLab=conflict;
        noLab.insert("error","lab_unavailable");
        labExchange(view,noLab,409);
        labExchange(view,missingReceipt,502);
        {
            auto trainingView=view;
            trainingView.insert("action","trainingEvidence");
            const auto body=encode(trainingView);
            for (const auto& route : {designerPost(body),instancePost(body),post(body),
                    post(body).replace("POST /api/runs ","POST /api/servers ")})
                status(exchange(server,route),400);
            status(exchange(server,labPost(body).replace(tag,"")),403);
            status(exchange(server,labPost(body).replace(origin,"")),403);
            CHECK(received.isEmpty());
            auto proof=row;
            proof.insert("topic","05");
            proof.insert("action","iris-stage");
            auto trainingSnapshot=snapshot;
            trainingSnapshot.insert("operation","trainingEvidence");
            labExchange(trainingView,trainingSnapshot,502);
            trainingSnapshot.insert("evidence",QJsonArray{proof});
            labExchange(trainingView,trainingSnapshot,200);
            labExchange(view,trainingSnapshot,502);
            labExchange(trainingView,snapshot,502);
            auto invalidSource=proof;
            invalidSource.insert("interface","browser");
            trainingSnapshot.insert("evidence",QJsonArray{invalidSource});
            labExchange(trainingView,trainingSnapshot,502);
        }
        // Same address, distinct allowed skills and local API routes.
        {
            auto designerView=view;
            designerView.insert("action","designerEvidence");
            const auto body=encode(designerView);
            for (const auto& route : {labPost(body),instancePost(body),post(body),
                    post(body).replace("POST /api/runs ","POST /api/servers ")})
                status(exchange(server,route),400);
            status(exchange(server,designerPost(body).replace(origin,"")),403);
            status(exchange(server,designerPost(body).replace(tag,"")),403);
            for (const auto& bad : {QByteArray(body).replace("}",",\"id\":\"17\"}"),
                    QByteArray(body).replace("}",",\"file\":\"private\"}"),
                    QByteArray(body).replace("\"nonce\"","\"command\"")})
                status(exchange(server,designerPost(bad)),400);
            CHECK(received.isEmpty());
            const auto checkEvidence=[&](QJsonObject response,int expected) {
                reply=encode(response);
                const auto http=exchange(server,designerPost(body));
                status(http,expected);
                CHECK(received.size()==1 && received.takeFirst()==body+'\n');
                if (expected==200 || expected==409) CHECK(http.endsWith(reply));
                else CHECK(!http.contains("not-public") && !http.contains("outcome_unknown"));
            };
            auto proof=row;
            proof.insert("topic","03");
            proof.insert("action","reopen-diagram");
            auto designerSnapshot=snapshot;
            designerSnapshot.insert("operation","designerEvidence");
            checkEvidence(designerSnapshot,502);
            designerSnapshot.insert("evidence",QJsonArray{proof});
            checkEvidence(designerSnapshot,200);
            checkEvidence(snapshot,502);
            labExchange(view,designerSnapshot,502);
            for (const auto& field:{"pid","id","operation","nonce","version","private"}) {
                auto bad=designerSnapshot;
                bad.insert(field,"not-public");
                checkEvidence(bad,502);
            }
            auto notActive=conflict;
            notActive.insert("error","designer_unavailable");
            checkEvidence(notActive,409);
            checkEvidence(noLab,502);
        }
    }
    const QJsonObject newWindow{{"action","openFig5"},{"command",editObject.value("command")}};
    const QJsonObject pollWindow{{"action","openStatus"},{"command",editObject.value("command")}};
    const auto opening=encode(newWindow);
    status(exchange(server,instancePost(opening).replace(origin,"")),403);
    status(exchange(server,instancePost(opening).replace(tag,"")),403);
    status(exchange(server,instancePost(opening).replace(type,"Content-Type: text/plain\r\n")),415);
    status(exchange(server,post(opening)),400);
    status(exchange(server,designerPost(opening)),400);
    for (const auto& bad:{QByteArray(opening).replace("a123","A123"),
                         QByteArray(opening).replace("}",",\"path\":\"private\"}"),
                         QByteArray(opening).replace("}",",\"action\":\"openStatus\"}"),
                         QByteArray(opening).replace("openFig5","open"),
                         edit,submit,inspect})
        status(exchange(server,instancePost(bad)),400);
    CHECK(received.isEmpty());
    const QJsonObject started{{"ok",true},{"phase","starting"},{"command",newWindow.value("command")}};
    auto ready=started;
    ready.insert("phase","ready");
    ready.insert("id","1234");
    ready.insert("pid","5678");
    auto notConfirmed=started;
    notConfirmed.insert("phase","unconfirmed");
    const auto verifyOpening=[&](const QJsonObject& request,const QByteArray& response,int expected) {
        reply=response;
        const auto result=exchange(server,instancePost(encode(request)));
        status(result,expected);
        CHECK(received.size()==1 && received.takeFirst()==encode(request)+'\n');
        if (expected==200 || expected==409) CHECK(result.endsWith("\r\n\r\n"+response));
        else CHECK(!result.contains("private") && !result.contains("5678") &&
                   result.contains(expected==503 ? "outcome_unknown" : "invalid_dispatcher_reply"));
    };
    for (const auto& req:{newWindow,pollWindow}) {
        for (const auto& good:{started,notConfirmed,ready}) verifyOpening(req,encode(good),200);
        verifyOpening(req,encode({{"ok",false},{"error","invalid_source"}}),409);
        const int reject=req==newWindow ? 503 : 502;
        for (const auto& bad:{encode(ready).replace("\"5678\"","5678"),
                             encode(ready).replace("1234\"","01234\""),
                             encode(ready).replace("ready","starting"),
                             encode(ready).replace("a123","b123"),
                             encode(ready).replace("}",",\"opening\":\"private\"}"),
                             encode(started).replace("starting","ready"),
                             encode(ready).replace("}",",\"id\":\"1234\"}"),
                             encode({{"ok",false},{"error","private"}})})
            verifyOpening(req,bad,reject);
    }
    const auto missing=encode({{"ok",false},{"error","open_missing"}});
    verifyOpening(pollWindow,missing,409);
    verifyOpening(newWindow,missing,503);
    for (const auto& body : {projectSubmit,QByteArray(projectSubmit).replace("false","true")}) {
        reply = encode({{"ok",true},{"id","17"}});
        const auto request = post(body);
        const auto accepted = exchange(server,request.left(request.size()-4),request.right(4));
        status(accepted, 200);
        CHECK(accepted.endsWith("\r\n\r\n" + reply));
        CHECK(received.size() == 1);
        CHECK(received.takeFirst() == QJsonDocument::fromJson(body).toJson(QJsonDocument::Compact) + '\n');
    }
    // Transport accepts a finite number. Only the queue decides the physical range.
    const auto outside = QByteArray(projectSubmit).replace("0.5","-1.7976931348623157e+308");
    reply = encode({{"ok",false},{"error","invalid_amplitude"}});
    const auto rejectedInput = exchange(server,post(outside));
    status(rejectedInput,409);
    CHECK(rejectedInput.endsWith("\r\n\r\n" + reply));
    CHECK(received.size() == 1 && received.takeFirst() == QJsonDocument::fromJson(outside).toJson(QJsonDocument::Compact) + '\n');
    auto internal = QJsonDocument::fromJson(capture).object();
    internal.remove("action");
    internal.insert("ok",true);
    internal.insert("version",1);
    internal.insert("dirty",true);
    internal.insert("modelSha256",QString(64,'a'));
    for (const auto& bad : {internal,QJsonObject{{"ok",true},{"id","01"}},
                            QJsonObject{{"ok",false},{"error","invalid_amplitude"},{"path","private"}}}) {
        reply = encode(bad);
        const auto hidden = exchange(server,post(projectSubmit));
        status(hidden,502);
        CHECK(!hidden.contains("modelSha256") && !hidden.contains("private"));
        CHECK(received.size() == 1);
        received.clear();
    }
    // Application runs belong to one open Designer. A control consumes
    // the previous boundary token, even when the clock is still at zero.
    {
        const auto with = [](QJsonObject object, const QString& field, const QJsonValue& value) {
            object.insert(field,value);
            return object;
        };
        const QJsonObject query{{"action","application"},{"id",id},{"pid","51"}};
        auto start = QJsonDocument::fromJson(capture).object();
        start.insert("action","applicationStart");
        start.insert("pid","51");
        start.insert("reset",true);
        auto source = start;
        source.remove("action");
        source.remove("reset");
        source.insert("dirty",true);
        source.insert("modelSha256",QString(64,'a'));
        const QJsonObject initial{{"runId","17"},{"source",source},{"phase","paused"},{"ticks",0},
            {"initiatedBy","browser"},{"actor","browser"},{"command",start.value("command")},
            {"control","e1234567-89ab-4cde-8fed-0123456789ab"},{"error",""},{"artifactSha256",""}};
        const QJsonObject resume{{"id",id},{"pid","51"},{"action","applicationResume"},{"runId","17"},
            {"control",initial.value("control")},{"command","f1234567-89ab-4cde-8fed-0123456789ab"},
            {"project",source.value("project")},{"revision",source.value("revision")},{"channel",source.value("channel")}};
        for (const auto& invalid : {with(query,"pid","051"),with(query,"id",51),with(query,"path","private"),
                                    with(start,"reset",false),with(start,"reset",1),with(start,"amplitude","0.5"),
                                    with(start,"revision","bad"),with(start,"initiatedBy","window"),
                                    with(resume,"runId","0"),with(resume,"runId","18446744073709551616"),
                                    with(resume,"control","bad"),with(resume,"command","bad"),
                                    with(resume,"action","resume"),with(resume,"ticks",0)})
            status(exchange(server,designerPost(encode(invalid))),400);
        for (const auto& valid : {query,start,resume}) {
            status(exchange(server,post(encode(valid))),400);
            status(exchange(server,designerPost(encode(valid)).replace(origin,"")),403);
            status(exchange(server,designerPost(encode(valid)).replace(tag,"")),403);
        }
        CHECK(received.isEmpty());

        const auto answer = [&](const QJsonObject& command, const QJsonObject& response, int code) {
            reply = encode(response);
            const auto body = encode(command);
            const auto http = exchange(server,designerPost(body));
            status(http,code);
            CHECK(received.size() == 1 && received.takeFirst() == body + '\n');
            if (code == 200 || code == 409) {
                CHECK(http.endsWith("\r\n\r\n" + reply));
                return;
            }
            const auto error = code == 503 ? "outcome_unknown" : "invalid_dispatcher_reply";
            const QJsonObject expected{{"ok",false},{"error",error}};
            CHECK(QJsonDocument::fromJson(http.mid(http.indexOf("\r\n\r\n")+4)).object() == expected);
            CHECK(!http.contains("private") && !http.contains("modelSha256") && !http.contains("artifactSha256"));
        };
        const QJsonObject base{{"ok",true},{"id",id},{"pid","51"},{"version",1}};
        const auto read = [&](const QJsonValue& run) { return with(base,"run",run); };
        const auto ack = [&](const QJsonObject& run) { return with(read(run),"replayed",false); };
        answer(query,read(QJsonValue::Null),200);
        answer(query,read(initial),200);
        answer(start,ack(initial),200);
        answer(start,with(ack(initial),"replayed",true),200);
        for (const auto& bad : {with(initial,"ticks",1),with(initial,"actor","window"),
                               with(initial,"initiatedBy","window"),with(initial,"phase","running"),
                               with(initial,"source",with(source,"amplitude",0.25)),
                               with(initial,"source",with(source,"command",resume.value("command")))})
            answer(start,ack(bad),503);
        auto running = with(initial,"phase","running");
        running.insert("command",resume.value("command"));
        running.insert("control","11234567-89ab-4cde-8fed-0123456789ab");
        answer(resume,ack(running),200);
        for (const auto& bad : {with(running,"runId","18"),with(running,"control",initial.value("control")),
                               with(running,"command",initial.value("command")),with(running,"phase","paused"),
                               with(running,"source",with(source,"channel",source.value("revision"))),
                               with(running,"source",with(source,"revision",source.value("channel")))})
            answer(resume,ack(bad),503);
        answer(resume,with(ack(running),"pid","52"),503);
        answer(resume,with(ack(running),"path","private"),503);
        answer(resume,read(running),503);
        for (const auto* reason : {"run_changed","storage_failed","calculation_failed",
                                   "invalid_transition","unsupported_model","invalid_amplitude"}) {
            const auto refused = with(with(base,"ok",false),"error",reason);
            answer(resume,refused,409);
            answer(resume,with(refused,"id","18"),503);
        }
        auto hold = with(resume,"action","applicationPause");
        hold.insert("control",running.value("control"));
        hold.insert("command","21234567-89ab-4cde-8fed-0123456789ab");
        auto paused = with(initial,"ticks",808);
        paused.insert("command",hold.value("command"));
        paused.insert("control","31234567-89ab-4cde-8fed-0123456789ab");
        answer(hold,ack(paused),200);
        auto cancel = with(hold,"action","applicationCancel");
        cancel.insert("control",paused.value("control"));
        cancel.insert("command","41234567-89ab-4cde-8fed-0123456789ab");
        auto stopped = with(paused,"phase","cancelled");
        stopped.insert("command",cancel.value("command"));
        stopped.insert("control","51234567-89ab-4cde-8fed-0123456789ab");
        answer(cancel,ack(stopped),503); // No artifact for the partial recording.
        stopped.insert("artifactSha256",QString(64,'f'));
        answer(cancel,ack(stopped),200);
        answer(query,read(stopped),200);
        auto done = with(with(stopped,"phase","completed"),"ticks",3200);
        answer(query,read(done),502); // The manifest alone cannot identify the completed experiment.
        done.insert("receiptSha256",QString(64,'c'));
        const auto failed = with(with(stopped,"phase","failed"),"error","calculation_failed");
        answer(query,read(with(done,"actor","window")),200);
        answer(query,read(failed),200);
        answer(query,read(with(with(failed,"error","storage_failed"),"artifactSha256","")),200);
        for (const auto& bad : {with(initial,"ticks",-1),with(initial,"ticks",0.5),
                               with(running,"ticks",3200),with(running,"artifactSha256",QString(64,'a')),
                               with(running,"error","private"),with(running,"phase","unknown"),
                               with(running,"source",with(source,"pid","52")),
                               with(running,"source",with(source,"id","18")),
                               with(running,"source",with(source,"modelSha256","private")),
                               with(running,"source",with(source,"amplitude",1.01)),
                               with(done,"ticks",3199),with(done,"artifactSha256",QString(64,'F')),
                               with(done,"receiptSha256",QString(64,'G')),with(done,"receiptSha256",false),
                               with(initial,"receiptSha256",QString(64,'a')),with(stopped,"receiptSha256",""),
                               with(failed,"receiptSha256",QString(64,'a')),
                               with(stopped,"ticks",3200),with(failed,"error","storage_failed"),
                               with(failed,"artifactSha256",""),with(failed,"error","private")})
            answer(query,read(bad),502);
        answer(query,with(read(initial),"pid","52"),502);
        answer(query,ack(initial),502);
        const auto interactive=with(start,"mode","interactive");
        const auto inject=with(with(with(resume,"action","applicationStimulate"),"tick",800),"amplitude",0.25);
        auto interactivePause=with(initial,"mode","interactive");
        interactivePause.insert("stimuli",QJsonArray{});
        interactivePause.insert("applied",0);
        interactivePause.insert("unconfirmed",0);
        answer(interactive,ack(interactivePause),200);
        answer(interactive,ack(initial),503);
        answer(start,ack(interactivePause),503);
        for (const auto& invalid : {with(start,"mode","fixed"),with(interactive,"reset",false),
                with(inject,"tick",800.25),with(inject,"tick",-1),with(inject,"tick",3200),
                with(inject,"tick",true),with(inject,"amplitude",true),with(inject,"amplitude","0.25"),
                with(inject,"amplitude",-0.1),with(inject,"amplitude",1.01),
                with(inject,"component","CSNM"),with(inject,"mode","interactive"),
                with(inject,"action","applicationResume"),with(resume,"action","applicationStimulate")})
            status(exchange(server,designerPost(encode(invalid))),400);
        CHECK(received.isEmpty());
        const QJsonObject event{{"actor","browser"},{"tick",800},{"command",inject.value("command")},{"amplitude",0.25}};
        auto stimulated=with(interactivePause,"stimuli",QJsonArray{event});
        stimulated.insert("control","11234567-89ab-4cde-8fed-0123456789ab");
        stimulated.insert("command",inject.value("command"));
        answer(inject,ack(stimulated),200);
        answer(inject,with(ack(stimulated),"replayed",true),200);
        answer(query,read(stimulated),200);
        answer(interactive,ack(stimulated),503);
        for (const auto& invalid : {with(stimulated,"applied",1),with(stimulated,"unconfirmed",1),
                with(stimulated,"control",initial.value("control")),with(stimulated,"phase","running"),
                with(stimulated,"ticks",801),with(stimulated,"stimuli",QJsonArray{}),
                with(stimulated,"stimuli",QJsonArray{with(event,"actor","window")}),
                with(stimulated,"stimuli",QJsonArray{with(event,"tick",801)}),
                with(stimulated,"stimuli",QJsonArray{with(event,"amplitude",0.5)})})
            answer(inject,ack(invalid),503);
        for (const auto& bad : {with(stimulated,"mode","fixed"),with(stimulated,"stimuli",true),
                with(stimulated,"stimuli",QJsonArray{event,event}),with(stimulated,"applied",0.1),
                with(stimulated,"stimuli",QJsonArray{with(event,"command",source.value("command"))}),
                with(stimulated,"stimuli",QJsonArray{with(event,"extra","private")}),
                with(stimulated,"stimuli",QJsonArray{with(event,"actor","other")})})
            answer(query,read(bad),502);
        auto second=with(event,"command","21234567-89ab-4cde-8fed-0123456789ab");
        second.insert("actor","window");
        second.insert("amplitude",0.75);
        auto broken=with(with(with(stimulated,"phase","failed"),"error","calculation_failed"),
                         "artifactSha256",QString(64,'b'));
        broken.insert("stimuli",QJsonArray{event,second});
        broken.insert("ticks",800);
        broken.insert("applied",1);
        broken.insert("unconfirmed",2);
        answer(query,read(broken),502); // A later stimulus already superseded the reported command.
        broken.insert("command",second.value("command"));
        answer(query,read(broken),502); // Last stimulus belongs to the window.
        broken.insert("actor","window");
        answer(query,read(broken),200);
        answer(query,read(with(broken,"unconfirmed",1)),502);
        answer(query,read(with(broken,"applied",2)),502);
        answer(query,read(with(broken,"ticks",801)),502);
        QJsonArray limit;
        for (int i=0;i<128;++i)
            limit.append(with(event,"command",QString("%1-89ab-4cde-8fed-0123456789ab").arg(i,8,16,QChar('0'))));
        answer(query,read(with(stimulated,"stimuli",limit)),200);
        limit.append(second);
        answer(query,read(with(stimulated,"stimuli",limit)),502);

        // A replay references a completed receipt. It is independent of
        // replayed, which acknowledges a retry of the same HTTP command.
        const QString originalHash(64,'b');
        const auto reference = [&](QJsonObject object) {
            object.insert("replayOf","16");
            object.insert("originalReceiptSha256",originalHash);
            return object;
        };
        const auto replayState = [&](QJsonObject run,const QString& comparison) {
            run.insert("comparison",comparison);
            run.insert("firstDifference","");
            return reference(run);
        };
        const auto replayStart=reference(start);
        const auto repeatInteractive=reference(interactive);
        for (const auto& invalid : {with(start,"replayOf","16"),with(start,"originalReceiptSha256",originalHash),
                with(replayStart,"replayOf",16),with(replayStart,"replayOf","0"),with(replayStart,"replayOf","016"),
                with(replayStart,"replayOf","18446744073709551616"),with(replayStart,"mode","fixed"),
                with(replayStart,"originalReceiptSha256",QString(63,'b')),
                with(repeatInteractive,"originalReceiptSha256",QString(64,'B')),
                with(repeatInteractive,"reset",false),with(repeatInteractive,"stimuli",QJsonArray{}),
                with(repeatInteractive,"path","private"),reference(inject),reference(query),reference(resume)})
            status(exchange(server,designerPost(encode(invalid))),400);
        status(exchange(server,post(encode(replayStart))),400);
        status(exchange(server,designerPost(encode(replayStart).replace("}",",\"replayOf\":\"16\"}"))),400);
        CHECK(received.isEmpty());
        const auto waiting=replayState(initial,"pending");
        answer(replayStart,ack(waiting),200);
        answer(replayStart,with(ack(waiting),"replayed",true),200);
        answer(start,ack(waiting),503);
        answer(replayStart,ack(initial),503);
        answer(replayStart,ack(with(waiting,"replayOf","15")),503);
        answer(replayStart,ack(with(waiting,"originalReceiptSha256",QString(64,'a'))),503);
        answer(resume,ack(replayState(running,"pending")),200);
        answer(hold,ack(replayState(paused,"pending")),200);
        answer(cancel,ack(replayState(stopped,"unavailable")),200);
        answer(query,read(replayState(failed,"unavailable")),200);
        const auto matched=replayState(done,"match");
        const auto different=with(replayState(done,"different"),"firstDifference",
                                  "CSNM.Output[2] at tick 123: expected -1.125, observed -1");
        answer(query,read(matched),200);
        answer(query,read(different),200);
        answer(query,read(with(different,"firstDifference",QString(512,'a'))),200);
        for (const auto& invalid : {reference(initial),with(initial,"comparison","pending"),
                with(waiting,"replayOf","17"),with(waiting,"replayOf","016"),
                with(waiting,"originalReceiptSha256",QString(64,'B')),
                with(waiting,"originalReceiptSha256",QJsonValue::Undefined),
                with(waiting,"firstDifference",QJsonValue::Undefined),with(waiting,"firstDifference",false),
                with(waiting,"firstDifference","private"),with(waiting,"comparison","match"),
                replayState(running,"unavailable"),replayState(stopped,"pending"),replayState(failed,"match"),
                replayState(done,"pending"),replayState(done,"different"),replayState(done,"unavailable"),
                with(matched,"firstDifference","private"),with(matched,"receiptSha256",QJsonValue::Undefined),
                with(matched,"receiptSha256",originalHash),
                with(different,"firstDifference",QString(513,'a')),with(different,"firstDifference","  "),
                with(different,"firstDifference","private\ntext"),with(different,"path","private")})
            answer(query,read(invalid),502);

        // A replay starts with the original actors and UUIDs in acceptance
        // order. No later applicationStimulate may acknowledge a new event.
        const auto recorded=with(interactivePause,"stimuli",QJsonArray{event,second});
        answer(interactive,ack(recorded),503);
        answer(repeatInteractive,ack(replayState(recorded,"pending")),200);
        answer(repeatInteractive,ack(replayState(interactivePause,"pending")),200);
        answer(replayStart,ack(replayState(recorded,"pending")),503);
        answer(repeatInteractive,ack(waiting),503);
        answer(inject,ack(replayState(stimulated,"pending")),503);
        auto replayDone=with(matched,"mode","interactive");
        replayDone.insert("stimuli",recorded.value("stimuli"));
        replayDone.insert("applied",2);
        replayDone.insert("unconfirmed",0);
        answer(query,read(replayDone),200);
        answer(query,read(with(with(replayDone,"command",second.value("command")),
                               "actor",second.value("actor"))),502);
        answer(query,read(with(replayDone,"applied",1)),502);
        answer(query,read(with(replayDone,"stimuli",QJsonArray{event,event})),502);
        answer(query,read(with(replayDone,"stimuli",limit)),502);
        limit.removeLast();
        answer(repeatInteractive,ack(replayState(with(recorded,"stimuli",limit),"pending")),200);
        for (const auto* reason : {"replay_unavailable","replay_changed","replay_read_only"}) {
            const auto refused=with(with(base,"ok",false),"error",reason);
            answer(QByteArray(reason)=="replay_read_only" ? inject : replayStart,refused,409);
            answer(editObject,refused,503);
            answer(QJsonDocument::fromJson(inspect).object(),refused,502);
        }
    }
    QJsonObject view{{"ok",true},{"id",id},{"pid","51"},{"version",1},{"label","Fig5"},
                     {"project",editObject.value("project")},{"revision",editObject.value("revision")},
                     {"dirty",true},{"channels",QJsonArray{QJsonObject{{"channel",editObject.value("channel")},
                           {"index",0},{"amplitude",-0.5}}}}};
    reply = encode(view);
    const auto raw = designerPost(inspect);
    const auto inspected = exchange(server, raw.left(raw.size()-2), raw.right(2));
    status(inspected, 200);
    CHECK(inspected.endsWith("\r\n\r\n" + reply));
    CHECK(received.takeFirst() == inspect + '\n');
    view.insert("command",editObject.value("command"));
    view.insert("applied",-0.5);
    for (bool replayed : {false,true}) {
        view.insert("replayed",replayed);
        reply = encode(view);
        const auto applied = exchange(server, designerPost(edit));
        status(applied, 200);
        CHECK(applied.endsWith("\r\n\r\n" + reply));
        CHECK(received.takeFirst() == encode(editObject) + '\n');
    }
    QJsonObject receipt{{"ok",true},{"id",id},{"pid","51"},{"version",1},{"operation","save"},
                        {"command",editObject.value("command")},{"project",editObject.value("project")},
                        {"revision",editObject.value("revision")},{"destination","original"},
                        {"sha256",QString(64,'f')},{"files",5},{"channels",view.value("channels")},
                        {"replayed",false}};
    for (const auto& body : {save,copy,lookup}) {
        if (body == copy) {
            receipt.insert("operation","copy");
            receipt.insert("destination","NM-" + editObject.value("command").toString());
        }
        receipt.insert("replayed",body == lookup);
        reply = encode(receipt);
        // A slow flush may exceed the timeout for a normal read. Even then
        // exactly one save must reach the dispatcher.
        tailDelayMs = body == save ? 2850 : 10;
        const auto answer = exchange(server, designerPost(body), {}, 5200);
        tailDelayMs = 10;
        status(answer, 200);
        CHECK(answer.endsWith("\r\n\r\n" + reply));
        CHECK(received.size() == 1);
        CHECK(received.takeFirst() == QJsonDocument::fromJson(body).toJson(QJsonDocument::Compact) + '\n');
    }
    // A reply to a write can be lost or unrelated. Neither condition permits another write.
    for (const auto& bad : {QByteArray(encode(receipt)).replace("\"51\"","\"52\""),
                            QByteArray(encode(receipt)).replace("c123","d123"),
                            QByteArray(encode(receipt)).replace("NM-a123","NM-f123"),
                            QByteArray(encode(receipt)).replace("}",",\"path\":\"private\"}")}) {
        reply = bad;
        const auto uncertain = exchange(server, designerPost(copy));
        status(uncertain, 503);
        CHECK(uncertain.contains("outcome_unknown") && !uncertain.contains("private"));
    }
    receipt.insert("replayed",false);
    reply = encode(receipt);
    const auto notReplayed = exchange(server, designerPost(lookup));
    status(notReplayed, 502);
    CHECK(!notReplayed.contains("outcome_unknown") && !notReplayed.contains("destination"));
    for (const auto* error : {"disk_conflict","busy","save_failed","receipt_missing","copy_unavailable"}) {
        reply = encode({{"ok",false},{"id",id},{"pid","51"},{"version",1},{"error",error}});
        const auto failure = exchange(server, designerPost(QByteArray(error) == "receipt_missing" ? lookup : copy));
        status(failure, 409);
        CHECK(failure.endsWith("\r\n\r\n" + reply));
    }
    const QJsonObject refused{{"ok",false},{"id",id},{"pid","51"},{"version",1},{"error","revision_conflict"}};
    reply = encode(refused);
    const auto rejected = exchange(server, designerPost(edit));
    status(rejected, 409);
    CHECK(rejected.endsWith("\r\n\r\n" + reply));
    reply = encode({{"ok",false},{"error","instance_unavailable"}});
    status(exchange(server, designerPost(edit)), 503);
    reply = encode({{"ok",false},{"error","outcome_unknown"}});
    status(exchange(server, designerPost(edit)), 503);
    // Neither a forged identity nor unchecked diagnostics may escape to the browser.
    for (const auto& bad : {QByteArray(encode(refused)).replace("18446744073709551615","17"),
                             QByteArray(encode(refused)).replace("revision_conflict","private"),
                             QByteArray(encode(refused)).replace("}",",\"path\":\"private\"}"),
                             QByteArray(encode(view)).replace("a123","e123")}) {
        reply = bad;
        const auto unknown = exchange(server, designerPost(edit));
        status(unknown, 503);
        CHECK(unknown.contains("outcome_unknown") && !unknown.contains("private"));
    }
    reply = encode({{"ok",true},{"label","private"}});
    const auto hidden = exchange(server, designerPost(inspect));
    status(hidden, 502);
    CHECK(!hidden.contains("private"));
    reply.clear();
    received.clear();
    const auto pending = exchange(server,post(projectSubmit),{},4500);
    status(pending,504);
    CHECK(pending.contains("dispatcher_timeout") && received.size() == 1);
    for (const auto& body : {edit,save}) {
        received.clear();
        const auto lost = exchange(server, designerPost(body), {}, 5200);
        status(lost, 503);
        CHECK(lost.contains("outcome_unknown") && received.size() == 1);
    }

    reply = R"({"ok":false,"error":"wrong_state"})";
    const auto conflict = exchange(server, post(pause));
    status(conflict, 409);
    CHECK(conflict.endsWith("\r\n\r\n" + reply));
    reply = R"({"ok":42})";
    status(exchange(server, list), 502);
    reply = "{\"ok\":true,\"data\":\"" + QByteArray(1024 * 1024, 'x') + "\"}";
    status(exchange(server, list), 502);

    // A complete queue of Designer jobs can exceed the old one-MiB
    // envelope. Keep a separate row and byte bound on this endpoint.
    const auto native = [&](const QByteArray& command, const QByteArray& expected) {
        received.clear();
        QEventLoop loop;
        QByteArray statusLine, body;
        dispatch(&loop,dispatcherName(workspace.path()),command,
                 [&](const QByteArray& status, const QByteArray& data) {
            statusLine = status;
            body = data;
            loop.quit();
        });
        QTimer::singleShot(4000,&loop,&QEventLoop::quit);
        if (statusLine.isEmpty()) loop.exec();
        CHECK(received.size() == 1 && received.takeFirst() == command + '\n');
        if (statusLine != expected)
            std::fprintf(stderr,"Unexpected status %s (expected %s, %d bytes)\n",
                         statusLine.constData(),expected.constData(),int(reply.size()));
        CHECK(statusLine == expected);
        if (expected == "502 Bad Gateway") CHECK(body.contains("invalid_dispatcher_reply"));
        else CHECK(body == reply);
    };
    reply = encode({{"ok",true},{"id","17"}});
    native(window(projectSubmit),"200 OK");
    reply = encode({{"ok",false},{"error","workspace_changed"}});
    native(window(pause),"409 Conflict");
    for (const auto& bad : {internal,QJsonObject{{"ok",true},{"id","0"}},
                            QJsonObject{{"ok",false},{"error",""}}}) {
        reply = encode(bad);
        native(window(projectSubmit),"502 Bad Gateway");
    }
    const QByteArray record = "{\"diagnostic\":\"" + QByteArray(250,'x') + "\",\"source\":\"" +
                              QByteArray(306,'y') + "\"}";
    reply = "{\"ok\":true,\"runs\":[" + (record + ",").repeated(1999) + record + "]}";
    status(exchange(server,list),502); // missing browser queue identity
    reply.insert(1,queueField);
    status(exchange(server,list), 200);
    native(windowList,"502 Bad Gateway"); // no workspace identity
    reply.remove(1,queueField.size());
    const auto identity = QByteArray(R"("machine":"18446744073709551615","owner":"17",)");
    reply.insert(1,identity);
    native(windowList,"200 OK");
    status(exchange(server,list),502);
    reply = "{\"ok\":true,\"runs\":[" + QByteArray("{},").repeated(2000) + "{}]}";
    reply.insert(1,queueField);
    status(exchange(server,list), 502);
    reply.remove(1,queueField.size());
    reply.insert(1,identity);
    native(windowList,"502 Bad Gateway");
    // Include a valid identity so only the transport limit can reject this response.
    reply = "{\"ok\":true,\"runs\":[\"" + QByteArray(7 * 1024 * 1024,'x') + "\"]}";
    reply.insert(1,queueField);
    status(exchange(server,list), 502);
    reply.remove(1,queueField.size());
    reply.insert(1,identity);
    native(windowList,"502 Bad Gateway");
    for (const auto& invalid : {QJsonValue(1),QJsonValue(""),QJsonValue("00"),QJsonValue("18446744073709551616")}) {
        reply = encode({{"ok",true},{"owner","17"},{"machine",invalid},{"runs",QJsonArray{}}});
        native(windowList,"502 Bad Gateway");
    }

    // A non-responsive dispatcher must leave the archive usable.
    reply.clear();
    bool served = false;
    QTimer::singleShot(50, &dispatcher, [&] {
        status(exchange(server, request(server, "/")), 200);
        served = true;
    });
    status(exchange(server, list, {}, 4500), 504);
    CHECK(served);
    server.close();
    CHECK(server.listen());
    status(exchange(server, get("/api/runs")), 404);
}
} // namespace

int main(int argc, char** argv)
{
    QCoreApplication app(argc, argv);
    if (argc != 2) return 2;
    PortalServer server({
        {"/index.html", {"text/html; charset=UTF-8", indexPage}},
        {"/assets/app.js", {"application/javascript", "'use strict';"}},
        {"/assets/site.css", {"text/css", "body {color: black}"}},
        {"/data.json", {"application/json", "{\"ok\":true}"}}
    });
    CHECK(server.listen());
    CHECK(server.port() != 0 && server.url().toEncoded() == "http://" + host(server) + '/');
    const QByteArray group(argv[1]);
    if (group == "Resources") resources(server);
    else if (group == "Boundaries") boundaries(server);
    else if (group == "Lifecycle") lifecycle(server);
    else if (group == "Timeout") timeout(server);
    else if (group == "Bridge") bridge(server);
    else if (group == "IrisBridge") bridge(server,true);
    else return 2;
    std::printf("%s OK (Qt %s)\n", argv[1], qVersion());
    return 0;
}

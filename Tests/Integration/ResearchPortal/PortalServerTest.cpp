#include "PortalServer.h"
#include "RunFiles.h"

#include <QCoreApplication>
#include <QElapsedTimer>
#include <QEventLoop>
#include <QHostAddress>
#include <QJsonDocument>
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

void bridge(PortalServer& server)
{
    QTemporaryDir workspace;
    CHECK(workspace.isValid());
    status(exchange(server, request(server, "/api/runs")), 404);
    status(exchange(server, request(server, "/api/instances")), 404);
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
    const QByteArray list = get("/api/runs");
    const auto unavailable = exchange(server, list);
    status(unavailable, 503);
    CHECK(unavailable.contains("Content-Type: application/json\r\n"));
    CHECK(unavailable.contains("\"ok\":false") && !unavailable.contains(workspace.path().toUtf8()));

    QLocalServer dispatcher;
    CHECK(dispatcher.listen(dispatcherName(workspace.path())));
    QList<QByteArray> received;
    QByteArray reply = R"({"ok":true,"runs":[]})";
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
            QTimer::singleShot(10, peer, [peer, tail = reply.mid(4)] {
                peer->write(tail + '\n');
                // The client closes the pipe after consuming the complete frame.
            });
        };
        QObject::connect(peer, &QLocalSocket::readyRead, peer, read);
        read();
    });

    const QByteArray submit = R"({"action":"submit","command":"a1234567-89ab-4cde-8fed-0123456789ab","experiment":"neuron:variant:Fig5","paused":false})";
    const QByteArray pause = R"({"action":"pause","command":"a1234567-89ab-4cde-8fed-0123456789ab","id":"17"})";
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
    CHECK(received.isEmpty());

    const auto response = exchange(server, list);
    status(response, 200);
    CHECK(response.endsWith("\r\n\r\n" + reply));
    CHECK(received.takeFirst() == "{\"action\":\"list\"}\n");
    status(exchange(server, request(server, "/api/instances")), 403);
    status(exchange(server, get("/api/instances")), 200);
    CHECK(received.takeFirst() == "{\"action\":\"instances\"}\n");
    status(exchange(server, get("/api/runs/17/result")), 200);
    CHECK(received.takeFirst() == "{\"action\":\"result\",\"id\":\"17\"}\n");
    for (const auto& body : {submit, QByteArray(submit).replace("false", "true"), pause,
                             QByteArray(pause).replace("pause", "resume"), QByteArray(pause).replace("pause", "cancel")}) {
        const auto raw = post(body);
        status(exchange(server, raw.left(raw.size() - 3), raw.right(3)), 200);
        CHECK(received.size() == 1);
        CHECK(received.takeFirst() == QJsonDocument::fromJson(body).toJson(QJsonDocument::Compact) + '\n');
    }

    reply = R"({"ok":false,"error":"wrong_state"})";
    const auto conflict = exchange(server, post(pause));
    status(conflict, 409);
    CHECK(conflict.endsWith("\r\n\r\n" + reply));
    reply = R"({"ok":42})";
    status(exchange(server, list), 502);
    reply = "{\"ok\":true,\"data\":\"" + QByteArray(1024 * 1024, 'x') + "\"}";
    status(exchange(server, list), 502);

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
    else return 2;
    std::printf("%s OK (Qt %s)\n", argv[1], qVersion());
    return 0;
}

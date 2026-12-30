#include "PortalServer.h"

#include <QCoreApplication>
#include <QElapsedTimer>
#include <QEventLoop>
#include <QHostAddress>
#include <QNetworkProxy>
#include <QTcpSocket>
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
    else return 2;
    std::printf("%s OK (Qt %s)\n", argv[1], qVersion());
    return 0;
}

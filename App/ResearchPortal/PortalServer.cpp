#include "PortalServer.h"

#include <QHostAddress>
#include <QList>
#include <QNetworkProxy>
#include <QTcpSocket>
#include <QTimer>
#include <utility>

namespace NMSDK::portal {
namespace {
constexpr int maxClients = 16;
constexpr int maxHeaderBytes = 16 * 1024;
constexpr int maxPathBytes = 2048;
constexpr int maxBodyBytes = 16 * 1024 * 1024;
constexpr int connectionLifetimeMs = 5000;

QByteArray authority(quint16 port)
{
    return "127.0.0.1:" + QByteArray::number(port);
}

bool validPath(const QByteArray& path)
{
    if (!path.startsWith('/') || path.size() > maxPathBytes || path.contains("//"))
        return false;
    for (const auto ch : path)
        if (!(ch >= 'A' && ch <= 'Z') && !(ch >= 'a' && ch <= 'z') &&
            !(ch >= '0' && ch <= '9') && ch != '/' && ch != '-' && ch != '_' && ch != '.')
            return false;
    for (const auto& segment : path.split('/'))
        if (segment == "." || segment == "..") return false;
    return true;
}

QByteArray contentType(QByteArray mime)
{
    mime = mime.toLower();
    const QByteArray suffix = "; charset=utf-8";
    if (mime.endsWith(suffix)) mime.chop(suffix.size());
    if (mime == "application/json") return mime;
    if (mime == "text/html" || mime == "text/css" ||
        mime == "text/javascript" || mime == "application/javascript")
        return mime + suffix;
    return {};
}

void respond(QTcpSocket* client, bool head, const QByteArray& status, const Resource* resource = nullptr)
{
    const QByteArray body = resource ? resource->body : status + '\n';
    const QByteArray type = resource ? contentType(resource->mimeType) : QByteArray("text/plain; charset=utf-8");
    QByteArray headers = "HTTP/1.1 " + status + "\r\n"
        "Connection: close\r\n"
        "Cache-Control: no-store\r\n"
        "X-Content-Type-Options: nosniff\r\n"
        "Referrer-Policy: no-referrer\r\n"
        "Cross-Origin-Resource-Policy: same-origin\r\n"
        "Content-Security-Policy: default-src 'self'; script-src 'self'; style-src 'self'; "
        "object-src 'none'; base-uri 'none'; form-action 'none'; frame-ancestors 'none'\r\n";
    if (status.startsWith("405 ")) headers += "Allow: GET, HEAD\r\n";
    headers += "Content-Type: " + type + "\r\nContent-Length: " + QByteArray::number(body.size()) + "\r\n\r\n";
    client->write(headers);
    if (!head && !body.isEmpty()) client->write(body);
    client->disconnectFromHost();
}

bool validHeaders(const QList<QByteArray>& lines, quint16 port)
{
    bool host = false, length = false;
    for (int i = 1; i < lines.size(); ++i) {
        auto line = lines.at(i);
        if (i + 1 < lines.size()) {
            if (!line.endsWith('\r')) return false;
            line.chop(1);
        }
        const auto colon = line.indexOf(':');
        if (colon < 1) return false;
        for (auto ch : line)
            if ((static_cast<unsigned char>(ch) < 32 && ch != '\t') || ch == 127) return false;
        const auto name = line.left(colon).toLower();
        for (auto ch : name)
            if (!(ch >= 'a' && ch <= 'z') && !(ch >= '0' && ch <= '9') && ch != '-') return false;
        const auto value = line.mid(colon + 1).trimmed();
        if (name == "host") {
            if (host || value != authority(port)) return false;
            host = true;
        } else if (name == "content-length") {
            if (length || value != "0") return false;
            length = true;
        } else if (name == "transfer-encoding" || name == "expect" || name == "upgrade") {
            return false;
        }
    }
    return host;
}
} // namespace

PortalServer::PortalServer(QHash<QByteArray, Resource> resources, QObject* parent)
    : QObject(parent), resources_(std::move(resources)), listener_(this)
{
    listener_.setProxy(QNetworkProxy::NoProxy);
    listener_.setMaxPendingConnections(maxClients);
    connect(&listener_, &QTcpServer::newConnection, this, &PortalServer::acceptClients);
}

PortalServer::~PortalServer()
{
    close();
}

bool PortalServer::listen(quint16 requestedPort)
{
    if (listener_.isListening()) {
        error_ = QStringLiteral("Portal is already listening");
        return false;
    }
    for (auto it = resources_.cbegin(); it != resources_.cend(); ++it) {
        if (!validPath(it.key()) || contentType(it->mimeType).isEmpty() || it->body.size() > maxBodyBytes) {
            error_ = QStringLiteral("Invalid portal resource");
            return false;
        }
    }
    if (!listener_.listen(QHostAddress::LocalHost, requestedPort)) {
        error_ = listener_.errorString();
        return false;
    }
    error_.clear();
    return true;
}

quint16 PortalServer::port() const
{
    return listener_.isListening() ? listener_.serverPort() : 0;
}

QUrl PortalServer::url() const
{
    return port() ? QUrl::fromEncoded("http://" + authority(port()) + '/') : QUrl();
}

void PortalServer::close()
{
    listener_.close();
    const auto clients = clients_;
    for (auto* client : clients) client->abort();
    clients_.clear();
}

void PortalServer::acceptClients()
{
    while (auto* client = listener_.nextPendingConnection()) {
        if (clients_.size() >= maxClients || client->state() != QAbstractSocket::ConnectedState) {
            client->abort();
            client->deleteLater();
            continue;
        }
        clients_.insert(client);
        // Keep a bounded margin for a final TCP fragment that crosses the header limit.
        client->setReadBufferSize(2 * maxHeaderBytes);
        connect(client, &QTcpSocket::disconnected, this, [this, client] {
            clients_.remove(client);
            client->deleteLater();
        });
        connect(client, &QTcpSocket::readyRead, this, [this, client] { readRequest(client); });
        // A slow stream of fragments never extends the original deadline.
        QTimer::singleShot(connectionLifetimeMs, client, [client] { client->abort(); });
        if (client->bytesAvailable()) readRequest(client);
    }
}

void PortalServer::readRequest(QTcpSocket* client)
{
    if (client->state() != QAbstractSocket::ConnectedState) return;
    const auto bytes = client->peek(maxHeaderBytes + 1);
    const bool head = bytes.startsWith("HEAD ");
    if (bytes.size() > maxHeaderBytes) {
        client->readAll();
        return respond(client, head, "431 Request Header Fields Too Large");
    }
    const auto end = bytes.indexOf("\r\n\r\n");
    if (end < 0) return;
    client->readAll();
    const auto lines = bytes.left(end).split('\n');
    if (end + 4 != bytes.size() || lines.size() < 2 || !lines.front().endsWith('\r'))
        return respond(client, head, "400 Bad Request");
    auto request = lines.front();
    request.chop(1);
    const auto parts = request.split(' ');
    if (parts.size() != 3 || parts.at(2) != "HTTP/1.1" || !validHeaders(lines, port()))
        return respond(client, head, "400 Bad Request");
    if (parts.front() != "GET" && !head)
        return respond(client, false, "405 Method Not Allowed");
    const auto& path = parts.at(1);
    if (path.size() > maxPathBytes) return respond(client, head, "414 URI Too Long");
    if (!validPath(path)) return respond(client, head, "400 Bad Request");
    auto it = resources_.constFind(path);
    if (it == resources_.cend() && path == "/") it = resources_.constFind("/index.html");
    if (it == resources_.cend()) return respond(client, head, "404 Not Found");
    respond(client, head, "200 OK", &it.value());
}

} // namespace NMSDK::portal

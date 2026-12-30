#include "PortalBridge.h"

#include <QJsonDocument>
#include <QJsonObject>
#include <QLocalSocket>
#include <QTimer>
#include <QUuid>
#include <utility>

namespace NMSDK::portal {
namespace {
constexpr int maxReplyBytes = 1024 * 1024;
constexpr int replyTimeoutMs = 2500;

bool validId(const QString& text)
{
    bool ok = false;
    const auto id = text.toULongLong(&ok);
    return ok && id > 0 && text == QString::number(id);
}

class Exchange final : public QObject {
public:
    Exchange(QObject* client, PortalReply reply)
        : QObject(client), reply_(std::move(reply)) {}
    ~Exchange() override { socket_.disconnect(this); }

    void start(const QString& name, const QByteArray& command)
    {
        socket_.setReadBufferSize(maxReplyBytes + 2);
        connect(&socket_, &QLocalSocket::connected, this, [this, command] {
            const auto line = command + '\n';
            if (socket_.write(line) != line.size()) unavailable();
        });
        connect(&socket_, &QLocalSocket::readyRead, this, &Exchange::readReply);
        connect(&socket_, &QLocalSocket::errorOccurred, this, &Exchange::unavailable);
        connect(&socket_, &QLocalSocket::disconnected, this, &Exchange::unavailable);
        QTimer::singleShot(replyTimeoutMs, this, [this] {
            finish("504 Gateway Timeout", R"({"ok":false,"error":"dispatcher_timeout"})");
        });
        socket_.connectToServer(name);
    }

private:
    void finish(const QByteArray& status, const QByteArray& body)
    {
        if (!reply_) return;
        auto reply = std::exchange(reply_, {});
        socket_.disconnect(this);
        socket_.abort();
        reply(status, body);
        deleteLater();
    }

    void unavailable()
    {
        finish("503 Service Unavailable", R"({"ok":false,"error":"dispatcher_unavailable"})");
    }

    void readReply()
    {
        const auto offset = bytes_.size();
        bytes_ += socket_.read(maxReplyBytes + 2 - offset);
        const auto end = bytes_.indexOf('\n', offset);
        if (end < 0 && bytes_.size() <= maxReplyBytes) return;
        if (end >= 0 && end <= maxReplyBytes && end + 1 == bytes_.size()) {
            bytes_.chop(1);
            const auto object = QJsonDocument::fromJson(bytes_).object();
            const auto ok = object.value("ok");
            if (ok.isBool() && (ok.toBool() || object.value("error").isString()))
                return finish(ok.toBool() ? "200 OK" : "409 Conflict", bytes_);
        }
        finish("502 Bad Gateway", R"({"ok":false,"error":"invalid_dispatcher_reply"})");
    }

    QLocalSocket socket_;
    PortalReply reply_;
    QByteArray bytes_;
};
} // namespace

QByteArray runCommand(bool post, const QByteArray& path, const QByteArray& body)
{
    if (!post) {
        if (!body.isEmpty()) return {};
        if (path == "/api/runs") return R"({"action":"list"})";
        if (path == "/api/instances") return R"({"action":"instances"})";
        const auto parts = path.split('/');
        if (parts.size() != 5 || !parts.at(0).isEmpty() || parts.at(1) != "api" ||
            parts.at(2) != "runs" || parts.at(4) != "result") return {};
        const auto id = QString::fromLatin1(parts.at(3));
        if (!validId(id)) return {};
        return QJsonDocument(QJsonObject{{"action", "result"}, {"id", id}}).toJson(QJsonDocument::Compact);
    }
    if (path != "/api/runs") return {};
    const auto object = QJsonDocument::fromJson(body).object();
    // No permitted string contains a comma. Duplicate keys that Qt would
    // collapse must not pass as a valid flat command.
    if (object.size() != body.count(',') + 1) return {};
    const auto command = object.value("command").toString();
    const QUuid uuid(command);
    if (uuid.isNull() || command != uuid.toString(QUuid::WithoutBraces)) return {};
    const auto action = object.value("action").toString();
    if (action == "submit") {
        if (object.size() != 4 || object.value("experiment").toString() != "neuron:variant:Fig5" ||
            !object.value("paused").isBool()) return {};
    } else if (action == "pause" || action == "resume" || action == "cancel") {
        if (object.size() != 3 || !validId(object.value("id").toString())) return {};
    } else {
        return {};
    }
    return QJsonDocument(object).toJson(QJsonDocument::Compact);
}

void dispatch(QObject* client, const QString& name, const QByteArray& command, PortalReply reply)
{
    auto* exchange = new Exchange(client, std::move(reply));
    exchange->start(name, command);
}

} // namespace NMSDK::portal

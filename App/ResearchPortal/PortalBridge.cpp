#include "PortalBridge.h"
#include "ComputeProtocol.h"
#include "IrisProtocol.h"
#include "LabCommand.protocol.h"
#include "DesignerOpening.protocol.h"

#include <QJsonDocument>
#include <QJsonArray>
#include <QJsonObject>
#include <QLocalSocket>
#include <QTimer>
#include <utility>

namespace NMSDK::portal {
namespace {
constexpr int maxReplyBytes = 1024 * 1024;
constexpr int replyTimeoutMs = 2500;

// Leave time for the dispatcher to report a GUI failure to the HTTP bridge.
constexpr int desktopTimeoutMs = 1500;
// Explicit disk writes include atomic replacement and readback. Allow a
// delayed flush on both hops, still inside the five-second HTTP lifetime.
constexpr int desktopWriteMs = 3200;
constexpr int dispatcherWriteMs = 4100;
constexpr int maxDesignerBytes = 32 * 1024;

class Exchange final : public QObject {
public:
    Exchange(QObject* client, PortalReply reply)
        : QObject(client), reply_(std::move(reply)) {}
    ~Exchange() override { socket_.disconnect(this); }

    void start(const QString& name, const QByteArray& command, const QString& expectedPid)
    {
        auto request = QJsonDocument::fromJson(command).object();
        if (network::portalRequest(request)) serverRequest_=request;
        if (iris::request(request)) irisRequest_=request;
        request.remove("queue"); // Transport binding, forwarded unchanged in command.
        snapshot_ = request.value("action")=="snapshot";
        instances_ = request.value("action")=="instances";
        windowList_ = request.size() == 1 && request.value("action") == "windowList";
        if (windowList_ || (request.size() == 1 && request.value("action") == "list")) {
            // Up to 2000 rows, each with a Designer descriptor and up to
            // 250 diagnostic characters (six bytes each when JSON-escaped).
            runList_ = true;
            limit_ = 7 * maxReplyBytes; // Include replay IDs, receipt digests and comparison text.
        } else if (designer::validSubmission(request) || request.value("action") == "window" ||
                   request.value("action") == "replay") {
            queueAck_ = true;
            limit_ = maxDesignerBytes;
        } else if (opening::request(request)) {
            openingRequest_ = request;
            limit_ = 1024;
        } else if (desktop::validCommand(request)) {
            designerRequest_ = request;
            pid_ = expectedPid;
            limit_ = maxDesignerBytes;
        }
        socket_.setReadBufferSize(limit_ + 2);
        connect(&socket_, &QLocalSocket::connected, this, [this, command] {
            const auto line = command + '\n';
            sentMutation_ = network::mutates(serverRequest_) || desktop::mutates(designerRequest_) || openingRequest_.value("action")=="openFig5" ||
                            (!irisRequest_.isEmpty() && irisRequest_.value("action")!="irisStatus");
            if (socket_.write(line) != line.size()) unavailable();
        });
        connect(&socket_, &QLocalSocket::readyRead, this, &Exchange::readReply);
        connect(&socket_, &QLocalSocket::errorOccurred, this, &Exchange::unavailable);
        connect(&socket_, &QLocalSocket::disconnected, this, &Exchange::unavailable);
        const auto action = designerRequest_.value("action");
        const bool durable = designer::saveOperation(action) || action=="applicationStart" ||
                             action=="applicationCancel";
        const int timeout = !serverRequest_.isEmpty() ? network::bridgeTimeoutMs
                          : !irisRequest_.isEmpty() ? iris::replyTimeoutMs
                          : pid_.isEmpty() ? (durable ? dispatcherWriteMs : replyTimeoutMs)
                                           : (durable ? desktopWriteMs : desktopTimeoutMs);
        QTimer::singleShot(timeout, Qt::PreciseTimer, this, [this] {
            if (sentMutation_ || !pid_.isEmpty()) return unavailable();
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
        deleteLater();
        reply(status, body);
    }

    void unavailable()
    {
        if (sentMutation_)
            return finish("503 Service Unavailable", R"({"ok":false,"error":"outcome_unknown"})");
        if (!pid_.isEmpty())
            return finish("503 Service Unavailable", R"({"ok":false,"error":"instance_unavailable"})");
        finish("503 Service Unavailable", R"({"ok":false,"error":"dispatcher_unavailable"})");
    }

    void invalidReply()
    {
        if (sentMutation_ || !pid_.isEmpty()) return unavailable();
        finish("502 Bad Gateway", R"({"ok":false,"error":"invalid_dispatcher_reply"})");
    }

    void designerReply(const QJsonObject& object)
    {
        // Never forward unchecked bytes from either IPC hop. Re-encoding
        // also prevents hidden fields shadowed by duplicate JSON keys.
        const auto body = QJsonDocument(object).toJson(QJsonDocument::Compact);
        if (body != bytes_) return invalidReply();
        const auto error = object.value("error").toString();
        if (pid_.isEmpty() && object.size() == 2 && object.value("ok") == false &&
            (error == "instance_unavailable" || (sentMutation_ && error == "outcome_unknown")))
            return finish("503 Service Unavailable",body);
        if (!desktop::validReply(designerRequest_,object,pid_)) return invalidReply();
        finish(object.value("ok").toBool() ? "200 OK" : "409 Conflict",body);
    }

    void readReply()
    {
        const auto offset = bytes_.size();
        bytes_ += socket_.read(limit_ + 2 - offset);
        const auto end = bytes_.indexOf('\n', offset);
        if (end < 0 && bytes_.size() <= limit_) return;
        if (end >= 0 && end <= limit_ && end + 1 == bytes_.size()) {
            bytes_.chop(1);
            const auto object = QJsonDocument::fromJson(bytes_).object();
            if (!serverRequest_.isEmpty()) {
                const auto json=QJsonDocument(object).toJson(QJsonDocument::Compact);
                if (json!=bytes_ || !network::portalReply(serverRequest_,object)) return invalidReply();
                return finish(object.value("ok")==true ? "200 OK" : "409 Conflict",json);
            }
            if (!irisRequest_.isEmpty()) {
                const auto json=QJsonDocument(object).toJson(QJsonDocument::Compact);
                if (json!=bytes_ || !iris::validReply(irisRequest_,object)) return invalidReply();
                return finish(object.value("ok")==true ? "200 OK" : "409 Conflict",json);
            }
            if (instances_) {
                if (!validDesktopList(object)) return invalidReply();
                // Re-encode validated fields rather than passing opaque IPC bytes.
                return finish(object.value("ok")==true ? "200 OK" : "409 Conflict",
                              QJsonDocument(object).toJson(QJsonDocument::Compact));
            }
            if (!openingRequest_.isEmpty()) {
                const auto json=QJsonDocument(object).toJson(QJsonDocument::Compact);
                if (json!=bytes_ || !opening::validReply(openingRequest_,object)) return invalidReply();
                return finish(object.value("ok")==true ? "200 OK" : "409 Conflict",json);
            }
            if (!snapshot_ && object.contains("opening")) return invalidReply();
            if (!designerRequest_.isEmpty()) return designerReply(object);
            const auto ok = object.value("ok");
            // Raw owner and machine IDs belong to windowList alone. Only
            // an opaque queue fingerprint crosses the HTTP bridge.
            if (!windowList_ && (object.contains("owner") || object.contains("machine")))
                return invalidReply();
            if (runList_ && ok.toBool()) {
                if (!object.value("runs").isArray() || object.value("runs").toArray().size() > 2000 ||
                    object.size() != (windowList_ ? 4 : 3)) return invalidReply();
                if (!windowList_ && !designer::validDigest(object.value("queue").toString())) return invalidReply();
                if (windowList_ && (!designer::validId(object.value("owner").toString()) ||
                                    !designer::validId(object.value("machine").toString()))) return invalidReply();
            }
            if (queueAck_ || (runList_ && !ok.toBool())) {
                // Accept only a queue acknowledgement or a two-field refusal.
                // A GUI capture also has ok and id, but its id is an instance.
                if (!ok.isBool() || object.size() != 2 ||
                    (ok.toBool() ? !designer::validId(object.value("id").toString())
                                 : object.value("error").toString().isEmpty())) return invalidReply();
                return finish(ok.toBool() ? "200 OK" : "409 Conflict",
                              QJsonDocument(object).toJson(QJsonDocument::Compact));
            }
            if (ok.isBool() && (ok.toBool() || object.value("error").isString()))
                return finish(ok.toBool() ? "200 OK" : "409 Conflict", bytes_);
        }
        invalidReply();
    }

    QLocalSocket socket_;
    PortalReply reply_;
    QByteArray bytes_;
    QJsonObject designerRequest_;
    QJsonObject openingRequest_;
    QJsonObject serverRequest_;
    QJsonObject irisRequest_;
    bool snapshot_ = false;
    bool instances_ = false;
    QString pid_;
    int limit_ = maxReplyBytes;
    bool sentMutation_ = false;
    bool runList_ = false;
    bool windowList_ = false;
    bool queueAck_ = false;
};
} // namespace

QByteArray runCommand(bool post, const QByteArray& path, const QByteArray& body)
{
    if (!post) {
        if (!body.isEmpty()) return {};
        if (path == "/api/servers") return R"({"action":"listServers"})";
        if (path == "/api/iris2022") return R"({"action":"irisStatus"})";
        if (path == "/api/runs") return R"({"action":"list"})";
        if (path == "/api/instances") return R"({"action":"instances"})";
        const auto parts = path.split('/');
        if (parts.size() != 5 || !parts.at(0).isEmpty() || parts.at(1) != "api" ||
            parts.at(2) != "runs" || parts.at(4) != "result") return {};
        const auto id = QString::fromLatin1(parts.at(3));
        if (!designer::validId(id)) return {};
        return QJsonDocument(QJsonObject{{"action", "result"}, {"id", id}}).toJson(QJsonDocument::Compact);
    }
    if (path != "/api/servers" && path != "/api/iris2022" && path != "/api/runs" && path != "/api/designer" && path != "/api/instances" && path != "/api/lab") return {};
    auto object = QJsonDocument::fromJson(body).object();
    // No permitted string contains a comma. Duplicate keys that Qt would
    // collapse must not pass as a valid flat command.
    if (object.size() != body.count(',') + 1) return {};
    if (path == "/api/servers") {
        if (object.value("action")=="listServers" || !network::portalRequest(object)) return {};
        return QJsonDocument(object).toJson(QJsonDocument::Compact);
    }
    if (path == "/api/iris2022") {
        if (object.value("action")=="irisStatus" || !iris::request(object)) return {};
        return QJsonDocument(object).toJson(QJsonDocument::Compact);
    }
    if (path == "/api/instances") {
        if (!opening::request(object)) return {};
        return QJsonDocument(object).toJson(QJsonDocument::Compact);
    }
    if (path == "/api/lab") {
        if (!laboratory::validCommand(object)) return {};
        return QJsonDocument(object).toJson(QJsonDocument::Compact);
    }
    if (path == "/api/designer") {
        if (object.value("action") == "capture" || !designer::validCommand(object)) return {};
        return QJsonDocument(object).toJson(QJsonDocument::Compact);
    }
    // The browser pins retries to the queue it actually observed. Preserve
    // this field on IPC, but validate the original flat command separately.
    const auto queue = object.take("queue");
    if (!queue.isUndefined() && !designer::validDigest(queue.toString())) return {};
    if (!designer::validUuid(object.value("command"))) return {};
    const auto action = object.value("action").toString();
    if (action == "submit") {
        const bool archive = designer::validSubmissionMode(object, 4) && object.value("experiment") == "neuron:variant:Fig5" &&
                             object.value("paused").isBool();
        if (!archive && !designer::validSubmission(object)) return {};
    } else if (action == "replay") {
        if (object.size()!=5 || !object.value("paused").isBool() ||
            !designer::validReplayReference(object)) return {};
    } else if (action == "stimulate") {
        const auto tick = object.value("tick").toInt(-1);
        const auto amplitude = object.value("amplitude");
        if (object.size() != 5 || !designer::validId(object.value("id").toString()) ||
            tick < 0 || tick >= 3200 || !designer::validNumber(amplitude) ||
            amplitude.toDouble() < 0. || amplitude.toDouble() > 1.) return {};
    } else if (action == "pause" || action == "resume" || action == "cancel") {
        if (object.size() != 3 || !designer::validId(object.value("id").toString())) return {};
    } else {
        return {};
    }
    if (!queue.isUndefined()) object.insert("queue", queue);
    return QJsonDocument(object).toJson(QJsonDocument::Compact);
}

void dispatch(QObject* client, const QString& name, const QByteArray& command, PortalReply reply,
              const QString& expectedPid)
{
    auto* exchange = new Exchange(client, std::move(reply));
    exchange->start(name, command, expectedPid);
}

} // namespace NMSDK::portal

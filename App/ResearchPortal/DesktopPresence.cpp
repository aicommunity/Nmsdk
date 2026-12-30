#include "DesktopPresence.h"
#include "LocalEndpoint.h"
#include "DesktopPresence.protocol.h"

#include <QCoreApplication>
#include <QCryptographicHash>
#include <QDir>
#include <QFileInfo>
#include <QJsonArray>
#include <QJsonDocument>
#include <QLocalSocket>
#include <QPointer>
#include <QRandomGenerator>
#include <QScopedValueRollback>
#include <QSet>
#include <QStandardPaths>
#include <QTimer>
#include <utility>

namespace NMSDK::portal {

QString presenceFolder()
{
    auto path = QDir::fromNativeSeparators(qEnvironmentVariable("NMSDK_PORTAL_INSTANCES"));
    if (path.isEmpty()) {
        path = QStandardPaths::writableLocation(QStandardPaths::GenericDataLocation);
        if (path.isEmpty()) return {};
        path += "/NeuroModeler/instances";
    }
    if (!QDir::isAbsolutePath(path) || path.startsWith("//") || QDir(path).isRoot()) return {};
    if (!QDir().mkpath(path)) return {};
    const QFileInfo dir(path);
    if (!dir.isDir() || dir.isSymLink() || dir.isJunction()) return {};
    return dir.canonicalFilePath();
}

QString presenceName(const QString& folder, const QString& id)
{
    auto path = folder;
#ifdef Q_OS_WIN
    path = path.toCaseFolded();
#endif
    const auto tag = QCryptographicHash::hash(path.toUtf8(),QCryptographicHash::Sha256).toHex().left(20);
    return localEndpoint("NMDesktop-" + QString::fromLatin1(tag) + "-" + id);
}

QByteArray snapshotRequest(const QString& id)
{
    return QJsonDocument(QJsonObject{{"action","snapshot"},{"id",id}}).toJson(QJsonDocument::Compact);
}

bool validDesktopState(const QJsonObject& state)
{
    static const QSet<QString> modes = {"designer","neuron-lab","structural-training"};
    const auto active = state.value("active").toString();
    const auto windows = state.value("windows").toArray();
    const auto project = state.value("project").toObject();
    if (state.size() != 4 || !modes.contains(active) || !state.value("switching").isBool()
        || windows.isEmpty() || windows.size() > modes.size() || project.size() != 3 ||
        !project.value("open").isBool() || !designer::validLabel(project.value("label"))) return false;
    QSet<QString> seen;
    for (const auto& value : windows) {
        const auto w = value.toObject();
        const auto key = w.value("scenario").toString();
        if (w.size() != 3 || !modes.contains(key) || seen.contains(key)
            || !w.value("visible").isBool() || !w.value("minimized").isBool()) return false;
        seen.insert(key);
    }
    const auto label = project.value("label").toString();
    const auto channels = project.value("channels").toInt(-1);
    return seen.contains(active) && channels >= 0 &&
           (project.value("open").toBool() || (label.isEmpty() && channels == 0));
}

bool DesktopPresence::start(Snapshot read, Handler handler, Opening opening)
{
    if (!read || marker_) return false;
    const auto root = presenceFolder();
    if (root.isEmpty()) return false;
    const auto key = QRandomGenerator::system()->generate64();
    if (!key) return false;
    const auto id = QString::number(key);
    auto marker = std::make_unique<QLockFile>(root + "/" + id + ".lock");
    marker->setStaleLockTime(0);
    if (!marker->tryLock(0)) return false;
    server_.setSocketOptions(QLocalServer::UserAccessOption);
    if (!server_.listen(presenceName(root,id))) return false;
    marker_ = std::move(marker);
    id_ = id;
    callbacks_ = std::make_shared<Callbacks>(Callbacks{std::move(read),std::move(handler),std::move(opening)});
    connect(&server_, &QLocalServer::newConnection, this, &DesktopPresence::accept, Qt::UniqueConnection);
    connect(QCoreApplication::instance(), &QCoreApplication::aboutToQuit, this,
            &DesktopPresence::stop, Qt::UniqueConnection);
    return true;
}

DesktopPresence::~DesktopPresence()
{
    stop();
}

void DesktopPresence::stop()
{
    server_.close();
    // Pending clients must never observe GUI objects during destruction.
    for (auto* peer : server_.findChildren<QLocalSocket*>(QString(), Qt::FindDirectChildrenOnly)) {
        peer->disconnect(this);
        peer->abort();
        delete peer;
    }
    clients_ = 0;
    callbacks_.reset();
    marker_.reset();
    id_.clear();
}

void DesktopPresence::accept()
{
    while (auto* peer = server_.nextPendingConnection()) {
        if (clients_ >= 12) {
            peer->abort();
            peer->deleteLater();
            continue;
        }
        ++clients_;
        connect(peer,&QObject::destroyed,this,[this] { --clients_; });
        connect(peer,&QLocalSocket::disconnected,peer,&QObject::deleteLater);
        QTimer::singleShot(3000,peer,[peer]{peer->abort(); peer->deleteLater();});
        peer->setReadBufferSize(1025);
        const auto receive = [this,peer] {
            if (peer->state() != QLocalSocket::ConnectedState || !callbacks_) return;
            if (peer->bytesAvailable() > 1024) {peer->abort();return;}
            if (!peer->canReadLine()) return;
            QObject::disconnect(peer,&QLocalSocket::readyRead,this,nullptr);
            const auto bytes = peer->readAll();
            const auto request = QJsonDocument::fromJson(bytes).object();
            const auto id = id_;
            const auto pid = QString::number(QCoreApplication::applicationPid());
            const bool snapshot = bytes == snapshotRequest(id) + '\n';
            if (!snapshot && (request.value("id") != id || !designer::validCommand(request) ||
                              !designer::matchesPid(request,pid) ||
                              bytes != QJsonDocument(request).toJson(QJsonDocument::Compact) + '\n')) {
                peer->abort();
                return;
            }
            // A GUI callback may enter a nested event loop, even during shutdown.
            const QPointer<QLocalSocket> connected(peer);
            const auto callbacks = callbacks_;
            QJsonObject reply;
            try {
                if (callbacks->busy) {
                    if (snapshot) {peer->abort();return;}
                    reply = {{"ok",false},{"error","editor_busy"}};
                } else {
                    QScopedValueRollback<bool> guard(callbacks->busy,true);
                    if (snapshot) {
                        reply = {{"ok",true},{"state",callbacks->read()}};
                        // Private correlation for a dispatcher-created window only.
                        // Do not put this token in the discovery file or public state.
                        if (callbacks->opening) {
                            const auto token = callbacks->opening();
                            if (!token.isEmpty()) {
                                if (!designer::validUuid(token)) {
                                    if (connected) connected->abort();
                                    return;
                                }
                                reply.insert("opening",token);
                            }
                        }
                    }
                    else if (callbacks->handle) reply = callbacks->handle(request);
                    else reply = {{"ok",false},{"error","unavailable"}};
                }
            } catch (...) {
                // A write may already have reached the engine or disk. A lost reply is
                // safer than reporting a rejection or exposing exception text.
                if (connected) connected->abort();
                return;
            }
            if (!connected || connected->state() != QLocalSocket::ConnectedState) return;
            if (reply.contains("id") || reply.contains("pid") || reply.contains("version")) {
                peer->abort();
                return;
            }
            reply.insert("id",id);
            reply.insert("pid",pid);
            reply.insert("version",1);
            if (snapshot ? !validDesktopState(reply.value("state").toObject())
                         : !designer::validReply(request,reply,pid)) {
                peer->abort();
                return;
            }
            const auto line = QJsonDocument(reply).toJson(QJsonDocument::Compact) + '\n';
            if (peer->write(line) != line.size()) peer->abort();
        };
        connect(peer,&QLocalSocket::readyRead,this,receive);
        receive();
    }
}

} // namespace NMSDK::portal

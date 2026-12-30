#include "DesktopPresence.h"

#include <QCoreApplication>
#include <QCryptographicHash>
#include <QDir>
#include <QFileInfo>
#include <QJsonArray>
#include <QJsonDocument>
#include <QLocalSocket>
#include <QRandomGenerator>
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
    return "NMDesktop-" + QString::fromLatin1(tag) + "-" + id;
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
        !project.value("open").isBool() || !project.value("label").isString()) return false;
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
    if (!seen.contains(active) || label.size() > 100 || label.contains('/') || label.contains('\\') ||
        channels < 0 || (!project.value("open").toBool() && (!label.isEmpty() || channels != 0))) return false;
    for (const auto ch : label)
        if (ch.category() == QChar::Other_Control || ch.category() == QChar::Other_Format) return false;
    return true;
}

bool DesktopPresence::start(Snapshot read)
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
    read_ = std::move(read);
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
    read_ = {};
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
        peer->setReadBufferSize(256);
        const auto receive = [this,peer] {
            if (peer->state() != QLocalSocket::ConnectedState || !read_) return;
            if (peer->bytesAvailable() >= 256) {peer->abort();return;}
            if (!peer->canReadLine()) return;
            QObject::disconnect(peer,&QLocalSocket::readyRead,this,nullptr);
            if (peer->readAll() != snapshotRequest(id_) + '\n') {peer->abort();return;}
            const auto snapshot = read_();
            if (!validDesktopState(snapshot)) {peer->abort();return;}
            const QJsonObject reply{{"ok",true},{"version",1},{"id",id_},
                                    {"pid",QString::number(QCoreApplication::applicationPid())},
                                    {"state",snapshot}};
            const auto line = QJsonDocument(reply).toJson(QJsonDocument::Compact) + '\n';
            if (peer->write(line) != line.size()) peer->abort();
        };
        connect(peer,&QLocalSocket::readyRead,this,receive);
        receive();
    }
}

} // namespace NMSDK::portal

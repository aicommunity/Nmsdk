#include "DesktopDirectory.h"
#include "DesktopPresence.h"
#include "DesktopPresence.protocol.h"
#include "PortalBridge.h"

#include <QDirIterator>
#include <QJsonArray>
#include <QJsonDocument>
#include <QLockFile>
#include <utility>

namespace NMSDK::portal {
namespace {
constexpr int scanInterval = 750;
constexpr int connectionDeadline = 4000;
constexpr int maxEndpoints = 128;

bool validSnapshot(const QJsonObject& message, const QString& id, const QString& pid)
{
    if (message.contains("opening") && !designer::validUuid(message.value("opening"))) return false;
    return message.size()==(message.contains("opening") ? 6 : 5) && message.value("ok")==true &&
           message.value("version")==1 && message.value("id")==id && message.value("pid")==pid &&
           validDesktopState(message.value("state").toObject());
}

bool ready(const QJsonObject& state)
{
    const auto project=state.value("project").toObject();
    if (state.value("active")!="designer" || state.value("switching")!=false ||
        project.value("open")!=true || project.value("channels")!=1) return false;
    for (const auto& value:state.value("windows").toArray()) {
        const auto w=value.toObject();
        if (w.value("scenario")=="designer") return w.value("visible")==true && w.value("minimized")==false;
    }
    return false;
}
}

DesktopDirectory::DesktopDirectory() : folder_(presenceFolder())
{
    if (folder_.isEmpty()) return;
    clock_.start();
    connect(&timer_,&QTimer::timeout,this,&DesktopDirectory::discover);
    timer_.start(scanInterval);
    discover();
}

void DesktopDirectory::query(const QString& id, const QString& pid)
{
    auto& entry = entries_[id];
    entry.pending = true;
    entry.pid = pid;
    dispatch(this,presenceName(folder_,id),snapshotRequest(id),
             [this,id,pid](const QByteArray& status,const QByteArray& bytes) {
        const auto it = entries_.find(id);
        if (it == entries_.end() || it->pid != pid) return;
        auto& current = it.value();
        current.pending = false;
        const auto message = QJsonDocument::fromJson(bytes).object();
        const auto state = message.value("state").toObject();
        if (status != "200 OK" || !validSnapshot(message,id,pid)) {
            ++current.missed;
            return;
        }
        current.opening = message.value("opening").toString();
        current.state = state;
        current.confirmed = clock_.elapsed();
        current.missed = 0;
    });
}

void DesktopDirectory::discover()
{
    for (auto it = entries_.begin(); it != entries_.end(); ++it) it->listed = false;
    QDirIterator files(folder_,{"*.lock"},QDir::Files | QDir::NoSymLinks);
    while (files.hasNext()) {
        files.next();
        const auto info = files.fileInfo();
        const auto id = info.completeBaseName();
        if (info.size() > 4096 || info.isShortcut() || !designer::validId(id)) continue;
        QLockFile marker(info.absoluteFilePath());
        marker.setStaleLockTime(0);
        qint64 pid = 0;
        QString host,app;
        if (!marker.getLockInfo(&pid,&host,&app) || pid <= 0) continue;
        if (!entries_.contains(id) && entries_.size() >= maxEndpoints) continue;
        auto& entry = entries_[id];
        const auto process = QString::number(pid);
        if (!entry.pid.isEmpty() && entry.pid != process) continue;
        if (entry.missed >= 2 && !entry.pending && marker.tryLock(0)) {
            // QLockFile has confirmed the former owner is gone. Releasing
            // this new lock removes its own file, never a live GUI's marker.
            continue;
        }
        entry.listed = true;
        if (!entry.pending) query(id,process);
    }
    for (auto it = entries_.begin(); it != entries_.end();) {
        if (!it->listed && !it->pending) it = entries_.erase(it);
        else ++it;
    }
}

void DesktopDirectory::request(QObject* client, const QJsonObject& command, Reply reply) const
{
    const auto id = command.value("id").toString();
    const auto it = entries_.constFind(id);
    // Never use a lock file alone, an unconfirmed endpoint or a cached
    // disconnected row. There is no fallback to another instance.
    if (!designer::validCommand(command) || it == entries_.cend() || !it->listed ||
        !designer::matchesPid(command,it->pid) ||
        it->confirmed < 0 || it->missed || clock_.elapsed() - it->confirmed > connectionDeadline) {
        reply({{"ok",false},{"error","instance_unavailable"}});
        return;
    }
    // Presence is only a routing hint. The addressed GUI checks the live
    // project, revision and channel. No second attempt follows a lost reply.
    dispatch(client,presenceName(folder_,id),QJsonDocument(command).toJson(QJsonDocument::Compact),
             [reply = std::move(reply)](const QByteArray&,const QByteArray& bytes) {
        reply(QJsonDocument::fromJson(bytes).object());
    },it->pid);
}

bool DesktopDirectory::full(int pending) const
{
    return entries_.size()+pending>=maxEndpoints;
}

void DesktopDirectory::confirmOpening(QObject* client, const QString& pid, const QString& opening, Confirm reply) const
{
    QString id;
    if (designer::validId(pid) && designer::validUuid(opening)) {
        for (auto it=entries_.constBegin();it!=entries_.constEnd();++it) {
            if (it->pid!=pid || it->opening!=opening || !it->listed || it->missed ||
                it->confirmed<0 || clock_.elapsed()-it->confirmed>connectionDeadline) continue;
            if (!id.isEmpty()) return reply({});
            id=it.key();
        }
    }
    if (id.isEmpty()) return reply({});
    // Neither the project label nor a cached row proves the opening is
    // still current. Ask the same GUI again before returning its address.
    dispatch(client,presenceName(folder_,id),snapshotRequest(id),
        [id,pid,opening,reply=std::move(reply)](const QByteArray& status,const QByteArray& bytes) {
            const auto response=QJsonDocument::fromJson(bytes).object();
            const bool confirmed=status=="200 OK" && validSnapshot(response,id,pid) &&
                response.value("opening")==opening && ready(response.value("state").toObject());
            reply(confirmed ? id : QString());
        },pid);
}

QJsonObject DesktopDirectory::list() const
{
    if (folder_.isEmpty()) return {{"ok",false},{"error","instance_directory_unavailable"}};
    QJsonArray rows;
    for (auto it = entries_.constBegin(); it != entries_.constEnd(); ++it) {
        const auto& entry = it.value();
        // An unconfirmed file alone cannot introduce an instance into the browser.
        if (entry.confirmed < 0) continue;
        auto row = entry.state;
        row.insert("id",it.key());
        row.insert("pid",entry.pid);
        const bool stale = !entry.listed || clock_.elapsed() - entry.confirmed > connectionDeadline;
        row.insert("connection",stale || entry.missed >= 2 ? "disconnected" :
                                entry.missed ? "checking" : "online");
        rows.append(row);
    }
    return {{"ok",true},{"instances",rows}};
}

} // namespace NMSDK::portal

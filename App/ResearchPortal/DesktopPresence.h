#pragma once

#include <QJsonObject>
#include <QLocalServer>
#include <QLockFile>
#include <QObject>
#include <functional>
#include <memory>

namespace NMSDK::portal {

// One invitation per desktop process, independent of workspaces, tabs and
// scenario windows. No project information is written to the discovery path.
QString presenceFolder();
QString presenceName(const QString& folder, const QString& id);
QByteArray snapshotRequest(const QString& id);
bool validDesktopState(const QJsonObject& state);

class DesktopPresence final : public QObject {
public:
    using Snapshot = std::function<QJsonObject()>;
    using Handler = std::function<QJsonObject(const QJsonObject&)>;
    using Opening = std::function<QString()>;
    bool start(Snapshot read, Handler handler = {}, Opening opening = {});
    void stop();
    ~DesktopPresence() override;
    QString id() const { return id_; }

private:
    void accept();
    QLocalServer server_;
    std::unique_ptr<QLockFile> marker_;
    struct Callbacks {
        Snapshot read;
        Handler handle;
        Opening opening;
        bool busy = false;
    };
    std::shared_ptr<Callbacks> callbacks_;
    QString id_;
    int clients_ = 0;
};

} // namespace NMSDK::portal

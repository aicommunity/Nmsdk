#pragma once

#include <QElapsedTimer>
#include <QJsonObject>
#include <QMap>
#include <QObject>
#include <QTimer>
#include <functional>

namespace NMSDK::portal {

// The dispatcher polls local desktop endpoints asynchronously. Its event loop
// must remain available for the independent console even if a GUI is blocked.
class DesktopDirectory final : public QObject {
public:
    DesktopDirectory();
    QJsonObject list() const;
    bool available() const { return !folder_.isEmpty(); }
    bool full(int pending = 0) const;
    using Confirm = std::function<void(const QString&)>;
    void confirmOpening(QObject* client, const QString& pid, const QString& opening, Confirm reply) const;
    using Reply = std::function<void(const QJsonObject&)>;
    void request(QObject* client, const QJsonObject& command, Reply reply) const;

private:
    struct Entry {
        QString pid;
        QString opening;
        QJsonObject state;
        qint64 confirmed = -1;
        bool pending = false;
        bool listed = false;
        int missed = 0;
    };

    void discover();
    void query(const QString& id, const QString& pid);
    QElapsedTimer clock_;
    QTimer timer_;
    QString folder_;
    QMap<QString,Entry> entries_;
};

} // namespace NMSDK::portal

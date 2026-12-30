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
    using Reply = std::function<void(const QJsonObject&)>;
    void request(QObject* client, const QJsonObject& command, Reply reply) const;

private:
    struct Entry {
        QString pid;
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

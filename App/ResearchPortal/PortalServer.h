#pragma once

#include <QByteArray>
#include <QHash>
#include <QObject>
#include <QSet>
#include <QString>
#include <QTcpServer>
#include <QUrl>
#include <QTimer>

namespace NMSDK::portal {

struct Resource {
    QByteArray mimeType;
    QByteArray body;
};

// Immutable resource table. The caller runs the Qt event loop in this object's thread.
class PortalServer final : public QObject {
public:
    explicit PortalServer(QHash<QByteArray, Resource> resources, QObject* parent = nullptr);
    ~PortalServer() override;

    [[nodiscard]] bool listen(quint16 port = 0, const QString& workspace = {});
    quint16 port() const;
    QUrl url() const;
    QString errorString() const { return error_; }
    void close();

private:
    void acceptClients();
    void readRequest(QTcpSocket* client, QTimer* expiry);

    const QHash<QByteArray, Resource> resources_;
    QTcpServer listener_;
    QSet<QTcpSocket*> clients_;
    QString dispatcher_;
    QString error_;
};

} // namespace NMSDK::portal

#pragma once

#include <QByteArray>
#include <QHash>
#include <QHostAddress>
#include <QObject>
#include <QString>
#include <functional>
#include <memory>

class QTcpServer;

namespace NMSDK::portal::network {

// One authenticated connection carries exactly one length-prefixed request
// and one response. No credentials enter either message.
struct Identity {
    QString authority;
    QString certificate;
    QString key;
};

struct Destination {
    QHostAddress address;
    quint16 port = 0;
    QByteArray certificateSha256;
};

enum class Failure { None, Unavailable, Identity, Protocol, Timeout };
using Result = std::function<void(Failure, QByteArray, bool sent)>;
using Answer = std::function<void(const QByteArray&)>;
using Handler = std::function<void(const QString& principal, const QByteArray& request, Answer)>;

constexpr int maxRequest = 64 * 1024;
constexpr int maxResponse = 2 * 1024 * 1024;
constexpr int lifetimeMs = 15000;

class Transport final : public QObject {
public:
    explicit Transport(QObject* parent = nullptr);
    ~Transport() override;
    bool client(const Identity& local);
    bool listen(const Identity& local, const QHostAddress& address, quint16 port,
                const QHash<QByteArray,QString>& members, Handler handler);
    quint16 port() const;
    void send(const Destination& server, const QByteArray& data, Result callback);
private:
    class State;
    std::unique_ptr<State> state_;
};
} // namespace NMSDK::portal::network

#include "ComputeTransport.h"

#include <QFile>
#include <QFileInfo>
#include <QNetworkProxy>
#include <QPointer>
#include <QTcpServer>
#include <QTcpSocket>
#include <QTimer>
#include <QtEndian>
#include <openssl/err.h>
#include <openssl/ssl.h>
#include <openssl/x509v3.h>
#include <utility>

namespace NMSDK::portal::network {
namespace {
constexpr int maxSessions = 32;
constexpr int chunk = 16384;
using Context = std::unique_ptr<SSL_CTX, decltype(&SSL_CTX_free)>;
using Session = std::unique_ptr<SSL, decltype(&SSL_free)>;

bool fingerprint(const QByteArray& text)
{
    return text.size() == 64 && QByteArray::fromHex(text).toHex() == text;
}

bool endpoint(const QHostAddress& address)
{
    return !address.isNull() && address != QHostAddress::Any && address != QHostAddress::AnyIPv4 &&
           address != QHostAddress::AnyIPv6 && !address.isMulticast() && address != QHostAddress::Broadcast &&
           address.scopeId().isEmpty();
}

bool configure(SSL_CTX* ctx, const Identity& identity, bool server)
{
    for (const auto& file : {identity.certificate, identity.key, identity.authority}) {
        const QFileInfo info(file);
        if (!info.isAbsolute() || !info.isFile() || !info.isReadable() || file.contains(QChar(0))) return false;
    }
    // Private keys are provisioned by the administrator. Never prompt for
    // input in an unattended process or fall back to the system trust store.
    SSL_CTX_set_default_passwd_cb(ctx, [](char*, int, int, void*) { return 0; });
    SSL_CTX_set_verify(ctx, SSL_VERIFY_PEER | (server ? SSL_VERIFY_FAIL_IF_NO_PEER_CERT : 0), nullptr);
    SSL_CTX_set_verify_depth(ctx, 4);
    SSL_CTX_set_session_cache_mode(ctx, SSL_SESS_CACHE_OFF);
    SSL_CTX_set_options(ctx, SSL_OP_NO_RENEGOTIATION | SSL_OP_NO_COMPRESSION);
    return SSL_CTX_set_min_proto_version(ctx, TLS1_3_VERSION) == 1 &&
           (!server || SSL_CTX_set_num_tickets(ctx, 0) == 1) &&
           SSL_CTX_load_verify_locations(ctx, QFile::encodeName(identity.authority).constData(), nullptr) == 1 &&
           SSL_CTX_use_certificate_chain_file(ctx, QFile::encodeName(identity.certificate).constData()) == 1 &&
           SSL_CTX_use_PrivateKey_file(ctx, QFile::encodeName(identity.key).constData(), SSL_FILETYPE_PEM) == 1 &&
           SSL_CTX_check_private_key(ctx) == 1;
}

// QTcpSocket owns the native handle on both platforms. OpenSSL only sees
// memory BIOs. Each event drains available records without blocking Qt.
class Exchange final : public QObject {
public:
    Exchange(QObject* parent, QTcpSocket* socket, SSL_CTX* ctx, int& count)
        : QObject(parent), socket_(socket), tls_(SSL_new(ctx), SSL_free), count_(count)
    {
        ++count_;
        socket_->setParent(this);
        socket_->setReadBufferSize(4 * chunk);
        connect(socket_, &QTcpSocket::readyRead, this, &Exchange::receive);
        connect(socket_, &QTcpSocket::disconnected, this, [this] { finish(Failure::Unavailable); });
        connect(socket_, &QTcpSocket::errorOccurred, this, [this] { finish(Failure::Unavailable); });
        QTimer::singleShot(lifetimeMs, Qt::PreciseTimer, this, [this] { finish(Failure::Timeout); });
    }

    ~Exchange() override
    {
        socket_->disconnect(this);
        --count_;
    }

    void accept(const QHash<QByteArray,QString>& members, Handler handler)
    {
        server_ = true;
        members_ = members;
        handler_ = std::move(handler);
        if (!prepare()) return finish(Failure::Identity);
        SSL_set_accept_state(tls_.get());
        if (socket_->bytesAvailable()) receive();
    }

    void start(const Destination& remote, const QByteArray& payload, Result callback)
    {
        result_ = std::move(callback);
        request_ = payload;
        pin_ = remote.certificateSha256;
        if (!prepare() || !fingerprint(pin_) || !endpoint(remote.address) || !remote.port ||
            X509_VERIFY_PARAM_set1_ip_asc(SSL_get0_param(tls_.get()),
                                         remote.address.toString().toLatin1().constData()) != 1)
            return finish(Failure::Identity);
        SSL_set_connect_state(tls_.get());
        connect(socket_, &QTcpSocket::connected, this, &Exchange::pump);
        socket_->setProxy(QNetworkProxy::NoProxy);
        socket_->connectToHost(remote.address, remote.port);
    }

private:
    bool prepare()
    {
        if (!tls_) return false;
        auto* rb = BIO_new(BIO_s_mem());
        auto* wb = BIO_new(BIO_s_mem());
        if (!rb || !wb) {
            BIO_free(rb);
            BIO_free(wb);
            return false;
        }
        SSL_set0_rbio(tls_.get(), rb);
        SSL_set0_wbio(tls_.get(), wb);
        return true;
    }

    void finish(Failure failure, QByteArray response = {})
    {
        if (done_) return;
        done_ = true;
        socket_->disconnect(this);
        socket_->abort();
        deleteLater();
        if (result_) {
            auto result = std::move(result_);
            result(failure, std::move(response), sent_);
        }
    }

    bool drain()
    {
        auto* outgoing = SSL_get_wbio(tls_.get());
        char bytes[chunk];
        while (BIO_ctrl_pending(outgoing)) {
            const int size = BIO_read(outgoing, bytes, chunk);
            if (size <= 0 || socket_->write(bytes, size) != size || done_) return false;
        }
        return true;
    }

    bool transmit(const QByteArray& data)
    {
        if (data.isEmpty() || data.size() > (server_ ? maxResponse : maxRequest)) return false;
        QByteArray frame(4, '\0');
        qToBigEndian<quint32>(quint32(data.size()), reinterpret_cast<uchar*>(frame.data()));
        frame.append(data);
        ERR_clear_error();
        if (SSL_write(tls_.get(), frame.constData(), int(frame.size())) != frame.size()) return false;
        sent_ = true;
        return drain();
    }

    void receive()
    {
        if (done_ || answered_) return;
        const auto data = socket_->readAll();
        received_ += int(data.size());
        // Also bound the encrypted input, including certificates and handshakes.
        if (received_ > (server_ ? maxRequest : maxResponse) + 256 * 1024 ||
            BIO_write(SSL_get_rbio(tls_.get()), data.constData(), int(data.size())) != data.size())
            return finish(Failure::Protocol);
        pump();
    }

    bool identify()
    {
        auto* peer = SSL_get0_peer_certificate(tls_.get());
        unsigned char bytes[EVP_MAX_MD_SIZE];
        unsigned int size = 0;
        if (!peer || SSL_get_verify_result(tls_.get()) != X509_V_OK ||
            X509_digest(peer, EVP_sha256(), bytes, &size) != 1 || size != 32) return false;
        const auto id = QByteArray(reinterpret_cast<const char*>(bytes), int(size)).toHex();
        if (!server_) return id == pin_;
        principal_ = members_.value(id);
        return !principal_.isEmpty();
    }

    void pump()
    {
        if (done_ || answered_) return;
        auto* ssl = tls_.get();
        if (!authenticated_) {
            ERR_clear_error();
            const auto code = SSL_do_handshake(ssl);
            const auto why = code == 1 ? SSL_ERROR_NONE : SSL_get_error(ssl, code);
            if (!drain()) return finish(Failure::Unavailable);
            if (why == SSL_ERROR_WANT_READ) return;
            if (code != 1 || !identify()) return finish(Failure::Identity);
            authenticated_ = true;
            if (!server_ && !transmit(request_)) return finish(Failure::Unavailable);
        }
        char bytes[chunk];
        while (!done_) {
            ERR_clear_error();
            const int n = SSL_read(ssl, bytes, chunk);
            if (n <= 0) {
                const auto why = SSL_get_error(ssl, n);
                if (why == SSL_ERROR_WANT_READ && drain()) return;
                return finish(Failure::Protocol);
            }
            message_.append(bytes, n);
            if (message_.size() < 4) continue;
            const auto length = qFromBigEndian<quint32>(reinterpret_cast<const uchar*>(message_.constData()));
            if (!length || length > quint32(server_ ? maxRequest : maxResponse) ||
                message_.size() > int(length) + 4)
                return finish(Failure::Protocol);
            if (message_.size() < int(length) + 4) continue;
            const auto body = message_.mid(4);
            if (!server_) return finish(Failure::None, body);
            answered_ = true;
            // A disconnected client never cancels a delivered operation.
            handler_(principal_, body, [self=QPointer<Exchange>(this)](const QByteArray& response) {
                if (!self || self->done_ || self->sent_) return;
                if (!self->transmit(response)) return self->finish(Failure::Unavailable);
                SSL_shutdown(self->tls_.get());
                if (self->drain()) self->socket_->disconnectFromHost();
                else self->finish(Failure::Unavailable);
            });
            return;
        }
    }

    QTcpSocket* socket_;
    Session tls_;
    int& count_;
    Result result_;
    Handler handler_;
    QHash<QByteArray,QString> members_;
    QByteArray request_, pin_, message_;
    QString principal_;
    bool server_ = false, authenticated_ = false, sent_ = false, answered_ = false, done_ = false;
    int received_ = 0;
};
} // namespace

class Transport::State final {
public:
    bool open(const Identity& local, bool incoming)
    {
        if (context) return false;
        Context ctx(SSL_CTX_new(incoming ? TLS_server_method() : TLS_client_method()), SSL_CTX_free);
        if (!ctx || !configure(ctx.get(), local, incoming)) return false;
        context = std::move(ctx);
        return true;
    }

    Context context{nullptr, SSL_CTX_free};
    int active = 0;
    // Destroy the connections before the counter and the OpenSSL context.
    QObject connections;
    QTcpServer listener;
};

Transport::Transport(QObject* parent) : QObject(parent), state_(std::make_unique<State>()) {}
Transport::~Transport() = default;

bool Transport::client(const Identity& local)
{
    return state_->open(local, false);
}

quint16 Transport::port() const
{
    return state_->listener.serverPort();
}

bool Transport::listen(const Identity& local, const QHostAddress& address, quint16 port,
                       const QHash<QByteArray,QString>& members, Handler handler)
{
    if (!handler || members.isEmpty() || !endpoint(address)) return false;
    for (auto it = members.cbegin(); it != members.cend(); ++it)
        if (!fingerprint(it.key()) || it.value().isEmpty()) return false;
    if (!state_->open(local, true)) return false;
    auto& listener = state_->listener;
    listener.setProxy(QNetworkProxy::NoProxy);
    listener.setMaxPendingConnections(maxSessions);
    connect(&listener, &QTcpServer::newConnection, this, [this,members,handler] {
        auto& state = *state_;
        while (auto* socket = state.listener.nextPendingConnection()) {
            if (state.active >= maxSessions) {
                socket->abort();
                socket->deleteLater();
                continue;
            }
            auto* call = new Exchange(&state.connections, socket, state.context.get(), state.active);
            call->accept(members, handler);
        }
    });
    return listener.listen(address, port);
}

void Transport::send(const Destination& server, const QByteArray& data, Result callback)
{
    if (!callback) return;
    if (!state_->context || state_->listener.isListening() || state_->active >= maxSessions)
        return callback(Failure::Unavailable, {}, false);
    if (data.isEmpty() || data.size() > maxRequest)
        return callback(Failure::Protocol, {}, false);
    auto* call = new Exchange(&state_->connections, new QTcpSocket, state_->context.get(), state_->active);
    call->start(server, data, std::move(callback));
}
} // namespace NMSDK::portal::network

#include "ComputeTransport.h"
#include <QCoreApplication>
#include <QEventLoop>
#include <QTimer>
#include <cstdio>

using namespace NMSDK::portal::network;

int main(int argc, char** argv)
{
    QCoreApplication app(argc, argv);
    const auto args = app.arguments();
    if (args.size() != 5) return 2;
    const auto folder = args[1] + '/';
    auto identity = [&](const QString& name) {
        return Identity{folder + "ca.pem", folder + name + ".pem", folder + name + ".key"};
    };
    const auto serverPin = args[2].toLatin1(), clientPin = args[3].toLatin1(), otherPin = args[4].toLatin1();
    const QHash<QByteArray,QString> members{{clientPin,"151"}};
    const auto local = QHostAddress(QHostAddress::LocalHost);
    int dispatched = 0;
    Handler handle = [&](const QString& member, const QByteArray& data, Answer answer) {
        ++dispatched;
        if (member != "151") return answer("invalid");
        if (data == "large") return answer(QByteArray(maxResponse, 'x'));
        if (data == "delay") {
            QTimer::singleShot(40, &app, [answer] { answer("later"); answer("duplicate"); });
            return;
        }
        answer(data);
    };

    Transport server, wrongIp, allowed, unknown, foreign, invalid;
    auto bad = identity("member");
    bad.key = identity("unknown").key;
    if (invalid.client(bad) || server.listen(identity("server"), QHostAddress::Any, 0, members, handle) ||
        !server.listen(identity("server"), local, 0, members, handle) ||
        !wrongIp.listen(identity("other"), local, 0, members, handle) ||
        !allowed.client(identity("member")) || !unknown.client(identity("unknown")) ||
        !foreign.client(identity("foreign"))) return 3;
    Destination destination{local, server.port(), serverPin};
    Destination other{local, wrongIp.port(), otherPin};
    Destination wrong{local, server.port(), otherPin};
    int checked = 0;
    auto check = [&](Transport& client, const Destination& endpoint, const QByteArray& data,
                     const QByteArray& expected, bool allowSent = false) {
        QEventLoop loop;
        bool passed = false, delivered = false;
        int before = dispatched;
        client.send(endpoint, data, [&](Failure failure, QByteArray body, bool sent) {
            const bool ok = expected.isEmpty()
                ? failure != Failure::None && failure != Failure::Timeout && body.isEmpty() &&
                  (!sent || allowSent) && before == dispatched
                : failure == Failure::None && body == expected && sent && before + 1 == dispatched;
            passed = ok && !delivered;
            delivered = true;
            loop.quit();
        });
        if (!delivered) loop.exec();
        ++checked;
        if (!passed) std::fprintf(stderr, "Exchange %d failed, dispatch count %d\n", checked, dispatched);
        return passed;
    };
    if (!check(allowed, destination, "probe", "probe") ||
        !check(allowed, wrong, "wrong-pin", {}) || !check(allowed, other, "wrong-ip", {}) ||
        !check(unknown, destination, "unknown", {}, true) ||
        !check(foreign, destination, "other-ca", {}, true) ||
        !check(allowed, destination, {}, {}) ||
        !check(allowed, destination, QByteArray(maxRequest + 1, 'a'), {}) ||
        !check(allowed, destination, QByteArray(maxRequest, 'b'), QByteArray(maxRequest, 'b')) ||
        !check(allowed, destination, "large", QByteArray(maxResponse, 'x')) ||
        !check(allowed, destination, "delay", "later") ||
        !check(allowed, destination, "final", "final") || dispatched != 5) return 4;
    std::printf("PASS %d exchanges, %d authenticated deliveries\n", checked, dispatched);
    return 0;
}

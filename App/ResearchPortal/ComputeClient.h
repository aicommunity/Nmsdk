#pragma once
#include "ComputeProtocol.h"
#include <functional>
#ifdef NMSDK_PORTAL_NETWORK
#include "ComputeConfig.h"
#endif

namespace NMSDK::portal::network {

class Client final {
public:
    using Reply = std::function<void(const QJsonObject&)>;
#ifdef NMSDK_PORTAL_NETWORK
    bool open(const QString& path, const QString& project);
    void handle(const QJsonObject& command, Reply reply);
private:
    struct InspectedProject {
        QString binding;
        QJsonObject bundle;
    };
    // At most one verified revision per configured server, for this client only.
    QHash<QString,InspectedProject> inspected_;
    Transport transport_;
    QString project_;
    QHash<QString,Peer> peers_;
    QJsonObject directory_{{"ok",true},{"servers",QJsonArray{}}};
#else
    bool open(const QString&, const QString&) { return false; }
    void handle(const QJsonObject& command, Reply reply)
    {
        if (command.value("action") == "listServers")
            return reply({{"ok",true},{"servers",QJsonArray{}}});
        reply(refuse("unknown_server"));
    }
#endif
};
} // namespace NMSDK::portal::network

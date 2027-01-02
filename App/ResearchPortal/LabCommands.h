#pragma once

#include "LabCommand.protocol.h"

#include <QHash>
#include <QQueue>

namespace NMSDK::portal {

// Owned by one GUI for its lifetime, independent of the portal and dispatcher.
// A delayed retry can retrieve its receipt but cannot advance a later run.
class LabCommands final {
public:
    template<class Execute>
    QJsonObject handle(const QJsonObject& request, Execute execute)
    {
        if (!laboratory::validCommand(request)) return reject("unavailable");
        const auto action = request.value("action");
        if (action=="labStatus") return result(execute(),action);
        if (action=="labEvidence" || action=="trainingEvidence") {
            // Never cache snapshots of the personal log as run receipts.
            auto reply=execute();
            if (reply.value("ok")==true) {
                reply.insert("operation",action);
                reply.insert("nonce",request.value("nonce"));
            }
            return reply;
        }

        const bool reading = action=="labReceipt";
        const auto key = request.value("command").toString();
        const auto found = receipts_.constFind(key);
        if (found!=receipts_.cend()) {
            auto original = request;
            if (reading) {
                original.insert("action",request.value("operation"));
                original.remove("operation");
            }
            if (original!=found->request) return reject("command_conflict");
            auto reply = found->reply;
            reply.insert("replayed",true);
            return reply;
        }
        // An expired or missing receipt is never an instruction to retry.
        if (reading) return reject("receipt_missing");
        const auto reply = result(execute(),action);
        if (reply.value("ok")==true) {
            // Eviction does not restore the retired control token. Even a
            // very late duplicate must pass the live GUI's revision check.
            if (order_.size()>=capacity) receipts_.remove(order_.dequeue());
            receipts_.insert(key,Receipt{request,reply});
            order_.enqueue(key);
        }
        return reply;
    }

    static constexpr int capacity = 512;

private:
    struct Receipt { QJsonObject request, reply; };
    QHash<QString,Receipt> receipts_;
    QQueue<QString> order_;

    static QJsonObject result(QJsonObject reply, const QJsonValue& operation)
    {
        if (reply.value("ok")==true) {
            reply.insert("operation",operation);
            reply.insert("replayed",false);
        }
        return reply;
    }
    static QJsonObject reject(const QString& error)
    {
        return {{"ok",false},{"error",error}};
    }
};

} // namespace NMSDK::portal

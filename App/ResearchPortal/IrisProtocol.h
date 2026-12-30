#pragma once

#include "DesktopPresence.protocol.h"

namespace NMSDK::portal::iris {

// Count from receipt of a complete, validated command. Creating a series
// requires six verified copies and two durable metadata commits. A status
// check can be queued behind the same writes.
constexpr int replyTimeoutMs = 25000;
constexpr int socketLifetimeMs = replyTimeoutMs + 2000;

inline const QString profileHash = QStringLiteral("a31cdd026679f297deb594cadb10557544fca56b6063154b4b7d7efcb44814ab");

inline bool request(const QJsonObject& o)
{
    const auto action = o.value("action");
    if (action == "irisStatus") return o.size() == 1;
    if (o.size()!=4 || !designer::validDigest(o.value("queue").toString()) ||
        !designer::validUuid(o.value("command"))) return false;
    if (action=="irisStart")
        return o.value("after") == "" || designer::validUuid(o.value("after"));
    return action=="irisCancel" && designer::validUuid(o.value("id")) && o.value("id")!=o.value("command");
}

inline bool validStage(const QJsonObject& stage)
{
    if (stage.size()!=3) return false;
    for (auto key : {"D","S"}) {
        const auto values=stage.value(key).toArray();
        if (values.size()!=5) return false;
        for (auto number : values) if (number.toInt()<=0) return false;
    }
    const auto bits=stage.value("bits").toString();
    if (bits.size()!=150) return false;
    for (auto ch : bits) if (ch!='0' && ch!='1') return false;
    return true;
}

inline bool active(const QString& state)
{
    return state=="starting" || state=="running" || state=="cancelling";
}

inline bool validReply(const QJsonObject& command, const QJsonObject& o)
{
    if (o.value("ok")==false) {
        static const QSet<QString> errors={"iris_disabled","iris_storage","iris_invalid","iris_changed",
                                           "iris_source","iris_busy","iris_conflict","iris_finished"};
        return o.size()==2 && errors.contains(o.value("error").toString());
    }
    if (o.value("ok")!=true || !designer::validDigest(o.value("queue").toString())) return false;
    const auto action=command.value("action");
    if (action!="irisStatus") {
        return o.size()==3 && o.value("queue")==command.value("queue") &&
               o.value("id")==command.value(action=="irisStart" ? "command" : "id");
    }
    if (o.size()!=4 || !o.value("enabled").isBool()) return false;
    if (o.value("run").isNull()) return true;
    const auto run=o.value("run").toObject();
    const auto state=run.value("state").toString();
    const auto rows=run.value("stages").toArray();
    const int partial=run.value("partial").toInt(-1);
    if (run.size()!=8 || !designer::validUuid(run.value("id")) ||
        run.value("profileSha256")!=profileHash || run.value("actor")!="browser" ||
        !designer::validDigest(run.value("engineSha256").toString()) ||
        !run.value("stages").isArray() || rows.size()>14 || partial<0 || partial>149 ||
        (rows.size()==14 && partial!=0)) return false;
    for (auto stage : rows) if (!validStage(stage.toObject())) return false;
    if (state=="completed") return rows.size()==14 && designer::validDigest(run.value("receiptSha256").toString());
    return run.value("receiptSha256").isNull() &&
           (active(state) || state=="cancelled" || state=="failed" || state=="interrupted");
}

} // namespace NMSDK::portal::iris

#pragma once

#include "DesktopPresence.protocol.h"
#include "Fig5Portable.h"
#include <QCryptographicHash>
#include <QDateTime>
#include <QJsonArray>
#include <QJsonObject>
#include <QRegularExpression>
#include <QSet>

namespace NMSDK::portal::network {

constexpr int bridgeTimeoutMs = 18000;
constexpr int socketTimeoutMs = 20000;

inline bool validServer(const QString& value)
{
    static const QRegularExpression name("\\A[a-z][a-z0-9_-]{0,31}\\z");
    return name.match(value).hasMatch();
}

inline bool validTitle(const QString& text)
{
    static const QRegularExpression title("\\A[0-9a-zA-Zа-яА-ЯёЁ .()_-]{1,60}\\z");
    return !text.isEmpty() && text.trimmed() == text && title.match(text).hasMatch();
}

inline bool validNumber(const QString& id)
{
    return id.toULongLong() && id == QString::number(id.toULongLong());
}

inline bool sha256(const QString& value)
{
    static const QRegularExpression hash("\\A[0-9a-f]{64}\\z");
    return hash.match(value).hasMatch();
}

inline bool mutates(const QJsonObject& value)
{
    const auto action = value.value("action");
    return action == "projectStart" || action == "projectPause" ||
           action == "projectResume" || action == "projectCancel";
}

inline bool variant(const QJsonValue& value)
{
    return value.toInt() == 2 || value.toInt() == 3;
}

inline bool provenance(const QJsonObject& row)
{
    const auto owner = row.value("parentOwner"), id = row.value("parentRun");
    const auto receipt = row.value("parentReceiptSha256");
    return (owner == "" && id == "" && receipt == "") ||
           (validNumber(owner.toString()) && validNumber(id.toString()) && sha256(receipt.toString()));
}

// Existing peers keep their original envelopes. A nested submission requires
// an explicit choice and a server that understands its additional directories.
inline int envelopeVersion(const QJsonObject& query)
{
    if (query.value("action") != "projectStart") return 1;
    const auto transfer = query.value("transfer");
    return transfer == "nested" ? 3 : transfer == "files" ? 2 : 1;
}

inline bool request(const QJsonObject& value)
{
    const auto action = value.value("action");
    if (action == "listServers") return value.size() == 1;
    if (!validServer(value.value("server").toString())) return false;
    if (action == "inspectServer") return value.size() == 2;
    if (!sha256(value.value("binding").toString())) return false;
    if (action == "projectRuns") {
        const auto offset = value.value("offset").toInt(-1);
        return value.size() == 4 && offset >= 0 && offset <= 128000 && offset % 50 == 0;
    }
    const auto target = validNumber(value.value("owner").toString()) && validNumber(value.value("id").toString());
    if (action == "projectResult" || action == "projectSnapshot") return value.size() == 6 && target &&
        sha256(value.value("receiptSha256").toString());
    if (!designer::validUuid(value.value("command"))) return false;
    if (action == "projectLookup") return value.size() == 4;
    if (action == "projectStart") {
        const bool transfer = value.contains("transfer");
        return value.size() == (transfer ? 10 : 9) && (!transfer || envelopeVersion(value) > 1) &&
               variant(value.value("ns")) && value.value("paused").isBool() && provenance(value);
    }
    return mutates(value) && value.size() == 6 && target;
}

inline bool validRow(const QJsonObject& row)
{
    static const QSet<QString> states = {"checking","starting","running","paused","pausing","queued",
        "resuming","cancelling","disconnected","completed","cancelled","failed"};
    const auto state = row.value("state").toString();
    const auto ticks = row.value("ticks").toInt(-1);
    const auto desired = row.value("desired");
    const auto receipt = row.value("receiptSha256");
    const auto created = row.value("created").toString();
    return row.size() == 11 && states.contains(state) && ticks >= 0 && ticks <= 3200 &&
           (desired == "run" || desired == "pause" || desired == "cancel") &&
           (state == "completed" ? (ticks == 3200 && sha256(receipt.toString())) : receipt == "") &&
           validNumber(row.value("id").toString()) && validNumber(row.value("owner").toString()) &&
           variant(row.value("ns")) && provenance(row) && row.value("parentRun") != row.value("id") &&
           created.size() == 24 && created.endsWith('Z') &&
           QDateTime::fromString(created,Qt::ISODateWithMs).toString(Qt::ISODateWithMs) == created;
}

inline bool sharedReply(const QJsonObject& query, const QJsonObject& response)
{
    if (response.value("server") != query.value("server") ||
        response.value("binding") != query.value("binding")) return false;
    const auto action = query.value("action");
    if (action == "projectRuns") {
        const int offset = query.value("offset").toInt(-1);
        const int count = response.value("total").toInt(-1);
        const auto rows = response.value("runs").toArray();
        if (response.size() != 6 || !response.value("runs").isArray() ||
            response.value("offset").toInt(-1) != offset || count < 0 || count > 128000 ||
            rows.size() != qMin(50,qMax(0,count-offset))) return false;
        QSet<QString> ids;
        for (const auto& entry : rows) {
            const auto row = entry.toObject();
            const auto key = row.value("owner").toString() + '/' + row.value("id").toString();
            if (ids.contains(key) || !validRow(row)) return false;
            ids.insert(key);
        }
        return true;
    }
    const auto id = response.value("id");
    if (!validNumber(id.toString()) || (query.contains("id") && query.value("id") != id)) return false;
    if (action != "projectResult" && action != "projectSnapshot") return response.size() == 4;
    if (response.size() != 9 || !variant(response.value("ns")) ||
        response.value("owner") != query.value("owner") ||
        response.value("receiptSha256") != query.value("receiptSha256")) return false;
    if (action == "projectSnapshot") {
        const int ns = response.value("ns").toInt();
        const auto hash = response.value("filesSha256");
        const bool nested = hash == fig5FileDigest(ns,true);
        return hash == fig5FileDigest(ns,nested) &&
               approvedFig5Files(response.value("files").toObject(),ns,nested);
    }
    const auto encoded = response.value("trace").toString().toLatin1();
    if (encoded.size() != 307200) return false;
    const auto trace = QByteArray::fromBase64(encoded, QByteArray::AbortOnBase64DecodingErrors);
    return trace.size() == 230400 && response.value("traceSha256").toString() ==
           QString::fromLatin1(QCryptographicHash::hash(trace,QCryptographicHash::Sha256).toHex());
}

inline bool validError(const QJsonObject& value)
{
    static const QSet<QString> codes = {"server_unavailable","server_identity","server_changed",
        "unknown_server","invalid_server_reply","project_changed","server_timeout","access_denied",
        "invalid_command","command_conflict","unknown_command","unknown_run","invalid_transition",
        "run_already_finished","cancellation_pending","queue_full","snapshot_failed","storage_failed",
        "result_unavailable","parent_changed","outcome_unknown","incompatible"};
    return value.size() == 2 && value.value("ok") == false && codes.contains(value.value("error").toString());
}

inline QJsonObject refuse(const QString& error)
{
    return {{"ok",false},{"error",error}};
}

inline bool validReply(const QJsonObject& query, const QJsonObject& response)
{
    if (!request(query)) return false;
    if (response.value("ok") != true) return validError(response);
    if (query.value("action") == "listServers") {
        const auto servers = response.value("servers");
        if (response.size() != 2 || !servers.isArray() || servers.toArray().size() > 32) return false;
        QSet<QString> ids, titles;
        for (const auto& entry : servers.toArray()) {
            const auto row = entry.toObject();
            const auto id = row.value("id").toString(), name = row.value("title").toString();
            if (row.size() != 2 || !validServer(id) || !validTitle(name) ||
                ids.contains(id) || titles.contains(name)) return false;
            ids.insert(id);
            titles.insert(name);
        }
        return true;
    }
    if (query.value("action") != "inspectServer") return sharedReply(query,response);
    const auto os = response.value("platform");
    static const QRegularExpression version("\\A[56]\\.[0-9]{1,2}\\.[0-9]{1,2}\\z");
    if (response.size() != 13 || !designer::validUuid(response.value("workspaceId")) ||
        response.value("server") != query.value("server") ||
        (os != "Windows" && os != "Linux") || !version.match(response.value("qt").toString()).hasMatch() ||
        !validNumber(response.value("member").toString()) ||
        !validNumber(response.value("machine").toString()) || !response.value("missing").isArray()) return false;
    for (const auto* key : {"binding","projectSha256","profileSha256","engineSha256"})
        if (!sha256(response.value(key).toString())) return false;
    QSet<QString> remaining = {"NArticleNeuron","NPGenerator","UStatisticDoubleMatrix"};
    for (const auto& item : response.value("missing").toArray())
        if (!remaining.remove(item.toString())) return false;
    return response.value("compatible") == (remaining.size() == 3);
}
// The portal may ask its own dispatcher to repeat an inspection for the
// course. The extra command and address classification never cross the LAN.
inline bool portalRequest(const QJsonObject& value)
{
    if (value.value("action") != "courseServer") return request(value);
    return value.size() == 2 && validServer(value.value("server").toString());
}

inline bool portalReply(QJsonObject query, QJsonObject response)
{
    // This refusal is produced before sending anything. A remote peer
    // cannot claim that a workstation file changed.
    if (query.value("action") == "projectStart" && response == refuse("local_project_changed"))
        return request(query);
    if (query.value("action") == "courseServer") {
        if (!portalRequest(query)) return false;
        query.insert("action","inspectServer");
        if (response.value("ok") == true && !response.take("externalAddress").isBool()) return false;
    }
    return validReply(query,response);
}
} // namespace NMSDK::portal::network

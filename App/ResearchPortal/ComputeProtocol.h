#pragma once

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

inline bool request(const QJsonObject& value)
{
    const auto action = value.value("action");
    if (action == "listServers") return value.size() == 1;
    return action == "inspectServer" && value.size() == 2 && validServer(value.value("server").toString());
}

inline bool validError(const QJsonObject& value)
{
    static const QSet<QString> codes = {"server_unavailable","server_identity","server_changed",
        "unknown_server","invalid_server_reply","project_changed","server_timeout","access_denied"};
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
    const auto os = response.value("platform");
    static const QRegularExpression version("\\A[56]\\.[0-9]{1,2}\\.[0-9]{1,2}\\z");
    if (response.size() != 12 || response.value("server") != query.value("server") ||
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
} // namespace NMSDK::portal::network

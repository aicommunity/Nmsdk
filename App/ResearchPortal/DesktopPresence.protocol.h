#pragma once

// Shared by the GUI, the dispatcher and the HTTP bridge. No GUI dependencies.
#include <QJsonArray>
#include <QJsonObject>
#include <QSet>
#include <QUuid>
#include <cmath>

namespace NMSDK::portal::designer {

inline bool validId(const QString& text)
{
    const auto id = text.toULongLong();
    return id != 0 && text == QString::number(id);
}

inline bool validUuid(const QJsonValue& value)
{
    const auto text = value.toString();
    const QUuid uuid(text);
    return !uuid.isNull() && text == uuid.toString(QUuid::WithoutBraces);
}

inline bool validNumber(const QJsonValue& value)
{
    return value.isDouble() && std::isfinite(value.toDouble());
}

inline bool validLabel(const QJsonValue& value)
{
    const auto label = value.toString();
    if (!value.isString() || label.size() > 100 || label == "." || label == ".." ||
        label.contains('/') || label.contains('\\') || label.contains(':')) return false;
    for (const auto ch : label)
        if (ch.category() == QChar::Other_Control || ch.category() == QChar::Other_Format) return false;
    return true;
}

inline bool validCommand(const QJsonObject& request)
{
    if (!validId(request.value("id").toString())) return false;
    const auto action = request.value("action");
    if (action == "inspect") return request.size() == 2;
    return action == "edit" && request.size() == 9 && validUuid(request.value("command")) &&
           validUuid(request.value("project")) && validUuid(request.value("revision")) &&
           validUuid(request.value("channel")) && request.value("component") == "PGenerator" &&
           request.value("property") == "Amplitude" && validNumber(request.value("value"));
}

// Only the dispatcher knows the PID from discovery. The HTTP leg checks its
// representation and still binds the response to the original browser request.
inline bool validReply(const QJsonObject& request, const QJsonObject& reply, const QString& pid = {})
{
    const auto process = reply.value("pid").toString();
    if (!validId(process) || (!pid.isEmpty() && pid != process) ||
        reply.value("id") != request.value("id") || reply.value("version").toInt() != 1 ||
        !reply.value("ok").isBool()) return false;
    if (!reply.value("ok").toBool()) {
        static const QSet<QString> errors{
            "revision_conflict","project_changed","channel_changed","editor_busy","calculation_active",
            "no_project","designer_unavailable","property_unavailable","command_conflict",
            "verification_failed","unavailable","too_many_channels"
        };
        return reply.size() == 5 && errors.contains(reply.value("error").toString());
    }

    const bool edit = request.value("action") == "edit";
    if (reply.size() != (edit ? 12 : 9) || !validUuid(reply.value("project")) ||
        !validUuid(reply.value("revision")) || !validLabel(reply.value("label")) ||
        !reply.value("dirty").isBool() || !reply.value("channels").isArray()) return false;
    if (edit && (reply.value("command") != request.value("command") ||
                 reply.value("project") != request.value("project") ||
                 !reply.value("replayed").isBool() || !validNumber(reply.value("applied")) ||
                 reply.value("applied") != request.value("value"))) return false;

    const auto channels = reply.value("channels").toArray();
    if (channels.size() > 128) return false;
    QSet<QString> seen;
    bool matched = false;
    for (const auto& value : channels) {
        const auto row = value.toObject();
        const auto channel = row.value("channel");
        const auto amplitude = row.value("amplitude");
        if (row.size() != 3 || !validUuid(channel) || seen.contains(channel.toString()) ||
            row.value("index").toInt(-1) != seen.size() ||
            (!amplitude.isNull() && !validNumber(amplitude))) return false;
        seen.insert(channel.toString());
        if (edit && channel == request.value("channel"))
            matched = amplitude == reply.value("applied");
    }
    return !edit || matched;
}

} // namespace NMSDK::portal::designer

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

inline bool saveOperation(const QJsonValue& operation)
{
    return operation == "save" || operation == "copy";
}

inline bool mutates(const QJsonObject& request)
{
    const auto action = request.value("action");
    // Looking up a receipt never resubmits the operation it refers to.
    return action == "edit" || saveOperation(action);
}

inline bool matchesPid(const QJsonObject& request, const QString& pid)
{
    // Only inspect and edit use the original, instance-only address.
    return !request.contains("pid") || request.value("pid") == pid;
}

inline bool validCaptureFields(const QJsonObject& request)
{
    return validId(request.value("id").toString()) && validId(request.value("pid").toString()) &&
           validUuid(request.value("command")) && validUuid(request.value("project")) &&
           validUuid(request.value("revision")) && validUuid(request.value("channel")) &&
           validNumber(request.value("amplitude"));
}

inline bool validSubmission(const QJsonObject& request)
{
    return request.size() == 10 && request.value("action") == "submit" &&
           request.value("experiment") == "project:variant:Fig5" && request.value("paused").isBool() &&
           validCaptureFields(request);
}

// Only the dispatcher converts an accepted queue request into a read of
// the selected GUI. Queue policy and the worker's start mode stay outside it.
inline QJsonObject captureRequest(const QJsonObject& submission)
{
    if (!validSubmission(submission)) return {};
    auto request = submission;
    request.remove("experiment");
    request.remove("paused");
    request.insert("action","capture");
    return request;
}

inline bool validCommand(const QJsonObject& request)
{
    const auto action = request.value("action");
    if (action == "capture") return request.size() == 8 && validCaptureFields(request);
    if (!validId(request.value("id").toString())) return false;
    if (action == "inspect") return request.size() == 2;
    if (!validUuid(request.value("command")) || !validUuid(request.value("project")) ||
        !validUuid(request.value("revision"))) return false;
    if (action == "edit")
        return request.size() == 9 && validUuid(request.value("channel")) &&
               request.value("component") == "PGenerator" && request.value("property") == "Amplitude" &&
               validNumber(request.value("value"));
    if (!validId(request.value("pid").toString())) return false;
    if (action == "receipt")
        return request.size() == 7 && saveOperation(request.value("operation"));
    return request.size() == 6 && saveOperation(action);
}

inline bool validDigest(const QString& text)
{
    if (text.size() != 64) return false;
    for (const auto ch : text)
        if (!(ch >= '0' && ch <= '9') && !(ch >= 'a' && ch <= 'f')) return false;
    return true;
}

// Validate the PID from discovery where available and bind both IPC hops
// to the same original browser request, including negative acknowledgements.
inline bool validReply(const QJsonObject& request, const QJsonObject& reply, const QString& pid = {})
{
    const auto process = reply.value("pid").toString();
    if (!validCommand(request) || !validId(process) || (!pid.isEmpty() && pid != process) ||
        !matchesPid(request,process) ||
        reply.value("id") != request.value("id") || reply.value("version").toInt() != 1 ||
        !reply.value("ok").isBool()) return false;
    const auto action = request.value("action");
    const bool capture = action == "capture";
    const bool disk = saveOperation(action) || action == "receipt";
    if (!reply.value("ok").toBool()) {
        static const QSet<QString> errors{
            "revision_conflict","project_changed","channel_changed","editor_busy","calculation_active",
            "no_project","designer_unavailable","property_unavailable","command_conflict",
            "verification_failed","unavailable","too_many_channels"
        };
        static const QSet<QString> diskErrors{
            "disk_conflict","busy","save_failed","receipt_missing","copy_unavailable"
        };
        const auto error = reply.value("error").toString();
        return reply.size() == 5 && (errors.contains(error) || (disk && diskErrors.contains(error)) ||
                (capture && (error == "unsupported_model" || error == "invalid_amplitude")));
    }

    if (capture) {
        const auto amplitude = reply.value("amplitude");
        return reply.size() == 11 && reply.value("command") == request.value("command") &&
               reply.value("project") == request.value("project") &&
               reply.value("revision") == request.value("revision") &&
               reply.value("channel") == request.value("channel") && validNumber(amplitude) &&
               amplitude.toDouble() == request.value("amplitude").toDouble() &&
               reply.value("dirty").isBool() && validDigest(reply.value("modelSha256").toString());
    }

    const bool edit = action == "edit";
    if ((edit || disk) && (reply.value("command") != request.value("command") ||
                           reply.value("project") != request.value("project") ||
                           !reply.value("replayed").isBool())) return false;
    if (disk) {
        const bool lookup = request.value("action") == "receipt";
        const auto operation = request.value(lookup ? "operation" : "action");
        const auto destination = operation == "save" ? QStringLiteral("original") :
                                 QStringLiteral("NM-") + request.value("command").toString();
        if (reply.size() != 13 || reply.value("operation") != operation ||
            reply.value("revision") != request.value("revision") ||
            reply.value("destination") != destination || !validDigest(reply.value("sha256").toString()) ||
            reply.value("files").toInt() <= 0 || (lookup && !reply.value("replayed").toBool())) return false;
    } else {
        if (reply.size() != (edit ? 12 : 9) || !validUuid(reply.value("project")) ||
            !validUuid(reply.value("revision")) || !validLabel(reply.value("label")) ||
            !reply.value("dirty").isBool()) return false;
        if (edit && (!validNumber(reply.value("applied")) ||
                     reply.value("applied") != request.value("value"))) return false;
    }

    const auto channels = reply.value("channels").toArray();
    if (!reply.value("channels").isArray() || channels.size() > 128 || (disk && channels.isEmpty())) return false;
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

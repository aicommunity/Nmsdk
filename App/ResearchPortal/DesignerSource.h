#pragma once

#include "DesktopPresence.protocol.h"
#include "Fig5Stimulus.h"
#include <QCryptographicHash>

namespace NMSDK::portal::designer {

inline bool validSource(const QJsonObject& source)
{
    QString error;
    return source.size() == 9 && validCaptureFields(source) &&
           source.value("dirty").isBool() && validDigest(source.value("modelSha256").toString()) &&
           FixedFig5Stimulus{source.value("amplitude").toDouble()}.valid(error);
}

inline QJsonObject publicSource(QJsonObject source)
{
    source.remove("modelSha256");
    return source;
}

inline bool sameSource(const QJsonObject& a, const QJsonObject& b)
{
    return a == b && a.value("amplitude").toDouble() == b.value("amplitude").toDouble();
}

inline bool matchesSource(const QJsonObject& request, const QJsonObject& source)
{
    if (!validSubmission(request) || !validSource(source)) return false;
    auto captured = captureRequest(request);
    captured.remove("action");
    captured.insert("dirty",source.value("dirty"));
    captured.insert("modelSha256",source.value("modelSha256"));
    return sameSource(captured,source);
}

// Compact IDs for existing experiment records. Routing and comparisons
// always use the complete UUIDs stored in the signed-off input descriptor.
inline quint64 sourceId(const QJsonObject& source, const QString& field)
{
    const auto uuid = QUuid(source.value(field).toString()).toRfc4122();
    const auto bytes = QCryptographicHash::hash(uuid,QCryptographicHash::Sha256);
    const auto id = bytes.left(8).toHex().toULongLong(nullptr,16);
    return id ? id : 1;
}

} // namespace NMSDK::portal::designer

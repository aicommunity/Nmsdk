#pragma once

#include <QByteArray>
#include <QString>
#include <functional>

class QObject;

namespace NMSDK::portal {

// Empty means the route or payload is outside the browser command set.
QByteArray runCommand(bool post, const QByteArray& path, const QByteArray& body);

// Each request gets a separate connection. Destruction of the HTTP client
// cancels the exchange, never the independent experiment.
using PortalReply = std::function<void(const QByteArray& status, const QByteArray& json)>;
// For the dispatcher-to-Designer leg, also require the discovered process ID.
void dispatch(QObject* client, const QString& name, const QByteArray& command, PortalReply reply,
              const QString& expectedPid = {});

} // namespace NMSDK::portal

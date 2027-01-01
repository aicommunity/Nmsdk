#pragma once

#include "RunQueue.h"
#include <map>
#include <memory>

namespace NMSDK::portal::network {

// Called on the compute service's event loop. The principal is supplied by
// the authenticated transport, never by the browser or a shared file.
class SharedProject final {
public:
    bool open(const QString& workspace, const QString& engine, const QString& project,
              const SharedFig5& identity, QString& error);
    QJsonObject handle(const QString& member, const QJsonObject& command, const QJsonObject& files = {});
private:
    RunQueue* queue(const QString& owner, QString& error);
    QJsonObject list(int offset);
    QJsonObject submit(const QString& member, const QJsonObject& command, const QJsonObject& files);
    std::map<QString,std::unique_ptr<RunQueue>> queues_;
    QString workspace_, engine_, project_;
    SharedFig5 identity_;
};
} // namespace NMSDK::portal::network

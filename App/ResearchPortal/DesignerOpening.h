#pragma once

#include "DesktopDirectory.h"

namespace NMSDK::portal {

// One dispatcher holds the workspace lock. A command reserves one directory,
// even if the initiating browser goes away while the process is starting.
class DesignerOpening {
public:
    DesignerOpening(const QString& workspace, const QString& executable, const QString& project);
    void handle(QObject* client, const DesktopDirectory& desktops, const QJsonObject& command,
                DesktopDirectory::Reply reply) const;
private:
    QString root_;
    QString executable_;
    QString project_;
};

} // namespace NMSDK::portal

#pragma once

#include "DesktopDirectory.h"
#include <QSet>
#include <QThreadPool>

namespace NMSDK::portal {

// One dispatcher holds the workspace lock. A command reserves one directory,
// even if the initiating browser goes away while the process is starting.
class DesignerOpening : public QObject {
public:
    DesignerOpening(const QString& workspace, const QString& executable, const QString& project);
    void handle(QObject* client, const DesktopDirectory& desktops, const QJsonObject& command,
                DesktopDirectory::Reply reply);
    bool opening() const { return !pending_.isEmpty(); }
private:
    QString root_;
    QString executable_;
    QString project_;
    QSet<QString> pending_;
    // Destroy the pool (joining its workers) before the dispatcher releases
    // the workspace lock or destroys the QObject receiving completions.
    QThreadPool pool_;
};

} // namespace NMSDK::portal

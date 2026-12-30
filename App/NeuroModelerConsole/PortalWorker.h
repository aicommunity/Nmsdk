#pragma once

#include <QString>

namespace NMSDK::portal {

// Dedicated console process. The terminal receipt belongs to this job alone.
int runPortalWorker(const QString& directory);
// Create a fresh sibling of the approved original and run it without live commands.
int replayPortalWorker(const QString& approvalFile);

} // namespace NMSDK::portal

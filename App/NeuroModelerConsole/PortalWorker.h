#pragma once

#include <QString>

namespace NMSDK::portal {

// Report only the registered classes required by the Fig5 profiles.
int portalCapabilities(const QString& directory);
// Dedicated console process. The terminal receipt belongs to this job alone.
int runPortalWorker(const QString& directory);
// Create a fresh sibling of the approved original and run it without live commands.
int replayPortalWorker(const QString& approvalFile);
// The dispatcher has already reserved and populated this directory.
int queuedReplayWorker(const QString& directory, const QString& approvalSha256);

} // namespace NMSDK::portal

#pragma once

#include <QString>

namespace NMSDK::portal {

// Dedicated console process. The terminal receipt belongs to this job alone.
int runPortalWorker(const QString& directory);

} // namespace NMSDK::portal

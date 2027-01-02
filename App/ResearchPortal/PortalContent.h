#pragma once
#include "PortalServer.h"

namespace NMSDK::portal {

// Assemble a single immutable route table before accepting connections.
bool loadContent(QHash<QByteArray, Resource>& resources, bool workspace);

} // namespace NMSDK::portal

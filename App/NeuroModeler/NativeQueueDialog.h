#pragma once

#include <QJsonObject>
#include <functional>

class QMainWindow;

namespace NMSDK::portal {
class DesktopPresence;

void installNativeQueue(QMainWindow& host, DesktopPresence& presence,
                        std::function<QJsonObject()> inspect);
} // namespace NMSDK::portal

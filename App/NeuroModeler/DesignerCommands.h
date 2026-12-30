#pragma once

#include <QJsonObject>
#include <memory>

class UGEngineControlWidget;

namespace NMSDK::portal {

// Owned by one GUI process. Reconnecting a dispatcher must neither reassign
// channel identities nor lose acknowledgements of recent edits.
class DesignerCommands final {
public:
    DesignerCommands();
    ~DesignerCommands();
    QJsonObject handle(UGEngineControlWidget& host, const QString& label,
                       const QJsonObject& request);

private:
    struct State;
    std::unique_ptr<State> state_;
};

} // namespace NMSDK::portal

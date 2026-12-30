#pragma once

#include <QJsonObject>
#include <memory>
#include <functional>

class UGEngineControlWidget;

namespace NMSDK::portal {

class DesktopPresence;

// Owned by one GUI process. Reconnecting a dispatcher must neither reassign
// channel identities nor lose acknowledgements of recent edits.
class DesignerCommands final {
public:
    DesignerCommands();
    ~DesignerCommands();
    void install(UGEngineControlWidget& host, DesktopPresence& presence,
                 std::function<QString()> label,std::function<bool()> available);
    bool applicationActive() const;
    bool confirmExit(const std::function<bool()>& review);
    void shutdown();
    QJsonObject handle(UGEngineControlWidget& host, const QString& label,
                       const QJsonObject& request);

private:
    QJsonObject process(UGEngineControlWidget& host,const QString& label,
                        const QJsonObject& request,bool window);
    struct State;
    std::unique_ptr<State> state_;
};

} // namespace NMSDK::portal

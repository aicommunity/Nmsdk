#pragma once

#include "ScenarioLauncher.h"
#include "UContextHelp.h"
#include "UGEngineControlWidget.h"
#include <QAction>
#include <QDialog>
#include <initializer_list>

namespace NMSDK::portal::run_help {

inline void topic(const char* anchor, std::initializer_list<QObject*> controls)
{
    const auto address=QStringLiteral("portal-runs.html#")+QString::fromLatin1(anchor);
    for (auto* control:controls) control->setProperty("helpTopic",address);
}

inline UContextHelp* install(QDialog& dialog)
{
    // Use the same application work directory for the two panels and the
    // short-lived confirmation, whose direct parent is another dialog.
    RDK::UApplication* app=nullptr;
    for (auto* widget=dialog.parentWidget();widget;widget=widget->parentWidget()) {
        if (auto* host=qobject_cast<UGEngineControlWidget*>(widget)) {
            app=host->engineApplication();
            break;
        }
    }
    return new UContextHelp(&dialog,app,dialog.property("helpTopic").toString(),
                            scenarios::local("ru","en"));
}

} // namespace NMSDK::portal::run_help

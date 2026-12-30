#pragma once

#include "ScenarioLauncher.h"
#include "UContextHelp.h"
#include "UGEngineControlWidget.h"
#include <QAction>
#include <QDialog>
#include <QMenu>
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

// One filter on Calculate. The active QAction is not an ancestor of the
// QMenu receiving the key, so ordinary widget scope lookup cannot find it.
class MenuHelp final : public QObject {
    QMenu& menu_;
    QWidget& host_;
    UContextHelp& manual_;
public:
    MenuHelp(QMenu& menu,QWidget& host,UContextHelp& manual)
        :QObject(&manual),menu_(menu),host_(host),manual_(manual)
    {
        menu_.installEventFilter(this);
    }

protected:
    bool eventFilter(QObject* object,QEvent* event) override
    {
        if (object!=&menu_ || (event->type()!=QEvent::ShortcutOverride &&
                              event->type()!=QEvent::KeyPress)) return false;
        const auto* key=static_cast<QKeyEvent*>(event);
        if (key->key()!=Qt::Key_F1 || key->modifiers()!=Qt::NoModifier) return false;
        const auto* action=menu_.activeAction();
        if (!action || !action->isVisible() || action->isSeparator()) return false;
        const auto address=action->property("helpTopic").toString();
        if (!address.startsWith(QStringLiteral("portal-runs.html#"))) return false;
        event->accept();
        if (event->type()==QEvent::KeyPress && !key->isAutoRepeat()) {
            menu_.hide();
            // The dialog may never have been opened. Own the guide from
            // Designer, not the popup menu or the hidden calculation panel.
            manual_.open(address,&host_);
            if (auto* guide=host_.findChild<UHelpWindow*>("contextManual",Qt::FindDirectChildrenOnly))
                guide->setProperty("homeTopic",address);
        }
        return true;
    }
};

} // namespace NMSDK::portal::run_help

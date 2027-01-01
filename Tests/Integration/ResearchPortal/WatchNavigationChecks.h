#pragma once
#include "UGEngineControlWidget.h"
#include "UGuiShellController.h"
#include "UEngineControlStripWidget.h"
#include "UModernDiagramWidget.h"
#include "UModernDiagramView.h"
#include <QAction>
#include <QApplication>
#include <QDialog>
#include <QLineEdit>
#include <QMenu>
#include <QTest>
#include <QKeyEvent>
#include <QPointer>
#include <stdexcept>
#include <cstdio>

namespace WatchNavigation {
class EditorOverride final : public QObject {
    bool eventFilter(QObject*,QEvent* e) override {
        if(e->type()!=QEvent::ShortcutOverride || static_cast<QKeyEvent*>(e)->key()!=Qt::Key_F6)
            return false;
        e->accept();
        return true;
    }
};

inline void exercise(UGEngineControlWidget& host,RDK::UApplication& app,
                     UModernDiagramWidget& diagram,UModernDiagramView& view)
{
    auto check=[](bool pass,const char* why){if(!pass)throw std::runtime_error(why);};
    auto settle=[](){QApplication::processEvents();QTest::qWait(70);};
    auto send=[&](QWidget* target,Qt::KeyboardModifiers mods=Qt::NoModifier){
        QTest::keyClick(target, Qt::Key_F6,mods);
        settle();
    };
    auto* watch=host.findChild<UWatch*>();
    auto* forward=host.findChild<QAction*>("actionWatchWindow");
    auto* back=host.findChild<QAction*>("watchBackToDesigner");
    check(watch && watch->isWindow() && forward && back,"missing paired actions");
    const bool ru=qEnvironmentVariable("NMSDK_TRAINING_LANGUAGE")=="ru";
    check(back->text()==(ru?QStringLiteral("К Проектировщику"):QStringLiteral("Back to Designer")),
          "localized action");
    for(auto* a:{forward,back})
        check(a->shortcut()==QKeySequence(Qt::Key_F6) && a->shortcutContext()==Qt::WindowShortcut &&
              !a->autoRepeat(),"shortcut context or repeat");
    auto* menu=qobject_cast<QMenu*>(back->parent());
    check(menu && menu->actions().contains(back) && menu->title()==(ru?"Вид":"View"),"Watch View menu");
    check(host.windowMenu()->actions().contains(forward),"Window menu lost Watches");
    check(watch->watchTabCount()==2 && watch->getCurrentTab(),"actual Fig5 Watch");
    watch->hide();
    host.activateWindow();
    view.setFocus();
    settle();
    const auto hostRect=host.geometry();
    const auto transform=view.viewportTransform();
    QTest::keyClick(&view,Qt::Key_F,Qt::ControlModifier);
    settle();
    auto* edit=qobject_cast<QLineEdit*>(QApplication::focusWidget());
    check(edit && diagram.isAncestorOf(edit),"Ctrl+F did not focus node search");
    edit->setText("Ia");
    edit->selectAll();
    for(auto mod:{Qt::ControlModifier,Qt::AltModifier,Qt::ShiftModifier}) {
        send(edit,mod);
        check(!watch->isVisible(),"modified F6 intercepted");
    }
    EditorOverride custom;
    edit->installEventFilter(&custom);
    send(edit);
    edit->removeEventFilter(&custom);
    check(!watch->isVisible() && edit->text()=="Ia","editor shortcut override");
    send(edit);
    check(watch->isVisible() && watch->isActiveWindow() && edit->text()=="Ia","F6 from search");
    QPointer<UWatchTab> tab=watch->getCurrentTab();
    const auto watchRect=watch->geometry();
    const auto signature=host.projectSignature();
    check(!signature.isEmpty(),"missing project signature");
    auto same=[&]{
        check(tab && watch->watchTabCount()==2 && watch->getCurrentTab()==tab,"changed Watch tabs");
        check(watch->geometry()==watchRect && host.geometry()==hostRect,"changed user geometry");
        check(view.viewportTransform()==transform && host.projectSignature()==signature,"changed scene or project");
    };
    send(tab,Qt::ShiftModifier);
    check(watch->isVisible(),"Watch captured Shift+F6");
    send(tab);
    check(!watch->isVisible() && host.isActiveWindow(),"return from Watch");
    same();
    send(&host);
    check(watch->isActiveWindow(),"return to Watch");
    same();
    {
        QDialog modal(watch);
        modal.setWindowModality(Qt::ApplicationModal);
        modal.show();
        modal.activateWindow();
        settle();
        send(&modal);
        check(modal.isVisible() && watch->isVisible(),"modal F6");
        modal.reject();
    }
    watch->activateWindow();
    settle();
    back->trigger();
    settle();
    check(!watch->isVisible() && host.isActiveWindow(),"Back menu");
    forward->trigger();
    settle();
    same();
    watch->close();
    settle();
    check(!watch->isVisible() && tab,"closing Watch deleted tabs");
    host.activateWindow();
    settle();
    send(&host);
    check(watch->isActiveWindow(),"F6 after closing Watch");
    same();
    host.hide();
    QWidget other;
    other.show();
    other.activateWindow();
    settle();
    send(&other);
    check(!host.isVisible(),"other window restored Designer");
    back->trigger();
    check(!host.isVisible(),"hidden host restored by stale command");
    other.hide();
    host.show();
    watch->show();
    watch->activateWindow();
    settle();
    send(tab);
    check(!watch->isVisible() && host.isActiveWindow(),"resume Designer");
    same();
    {
        UWatch standalone(nullptr,&app);
        check(!standalone.findChild<QAction*>("watchBackToDesigner"),"unpaired Watch action");
        standalone.show();
        standalone.activateWindow();
        settle();
        send(&standalone);
        check(standalone.isVisible() && !watch->isVisible(),"unpaired Watch navigation");
    }
    host.activateWindow();
    settle();
    send(&host);
    host.showMinimized();
    watch->show();
    watch->activateWindow();
    settle();
    send(tab);
    check(!watch->isVisible() && !host.isMinimized() && host.isActiveWindow(),"minimized host");
    auto* shell=new UGuiShellController(&host,&host);
    host.setShellController(shell);
    UEngineControlStripWidget strip(shell,&app);
    shell->setStrip(&strip);
    strip.bindHost(&host);
    shell->installWindowMenuActions();
    shell->setPreset(GuiShellPreset::ControlBar);
    host.activateWindow();
    settle();
    send(&host);
    check(watch->isActiveWindow() && shell->isStripVisible(),"hidden menu F6");
    shell->hideWorkspace();
    watch->activateWindow();
    settle();
    send(tab);
    check(host.isVisible() && !watch->isVisible() && shell->isStripVisible() &&
          shell->preset()==GuiShellPreset::ControlBar,"control bar return");
    shell->setStrip(nullptr);
    host.setShellController(nullptr);
    check(watch->getCurrentTab()==tab && host.projectSignature()==signature,"project drift");
    std::puts(ru?"WATCH NAVIGATION ru":"WATCH NAVIGATION en");
}
}

#pragma once

#include "UHelpWindow.h"
#include "UComponentFormRegistry.h"
#include "UEngineControlStripWidget.h"
#include "UGEngineControlWidget.h"
#include "UGuiShellController.h"
#include "UVisualControllerWidget.h"
#include <QContextMenuEvent>
#include <QDockWidget>
#include <QFile>
#include <QJsonDocument>
#include <QJsonObject>
#include <QMenu>
#include <QMenuBar>
#include <QPointer>
#include <QSet>
#include <QSignalSpy>
#include <QTest>
#include <QTextBrowser>
#include <QTimer>
#include <QToolButton>

namespace designer_test {

template<class Check>
inline void windowHelp(UGEngineControlWidget& w, const QDir& steps, Check check)
{
    const auto language=qEnvironmentVariable("NMSDK_TRAINING_LANGUAGE");
    const auto manual=QDir(steps.filePath("Help"));
    QFile reference(steps.filePath("topics.json"));
    check((language=="ru" || language=="en") && manual.exists(language+"/index.html") &&
          reference.open(QIODevice::ReadOnly),"isolated window guide "+language);
    const auto topics=QJsonDocument::fromJson(reference.readAll()).object();
    check(topics.size()==26,"window controls");
    qApp->setProperty("localManualRoot",manual.canonicalPath());
    auto* shell=w.shellController();
    auto* strip=shell?shell->strip():nullptr;
    check(strip && !strip->parentWidget(),"independent control bar");
    QSet<QString> seen;
    int count=0;
    const auto visit=[&](QWidget* target,QWidget* owner,QString key,const QString& shot=QString()){
        if(!topics.contains(key))key=(key.startsWith("m_action")?"UGuiShellController::":"UGEngineControlWidget::")+key;
        check(target && target->isVisible() && topics.contains(key),"visible "+key);
        const auto address=topics.value(key).toString();
        QTest::keyClick(target,Qt::Key_F1);
        QTest::qWait(15);
        const auto windows=owner->findChildren<UHelpWindow*>("contextManual",Qt::FindDirectChildrenOnly);
        check(windows.size()==1 && windows.front()->isVisible(),"one guide "+key);
        auto* guide=windows.front();
        auto* browser=guide->findChild<QTextBrowser*>();
        const auto file=manual.filePath(language+"/"+address.section('#',0,0));
        check(browser && browser->source().isLocalFile() && QFileInfo(file).isFile() &&
              QFileInfo(browser->source().toLocalFile()).canonicalFilePath()==QFileInfo(file).canonicalFilePath() &&
              browser->source().fragment()==address.section('#',1) && !browser->toPlainText().trimmed().isEmpty(),
              "topic "+key+" "+address+" actual "+(browser?browser->source().fragment():QString()));
        if(!shot.isEmpty())check(guide->grab().save(steps.filePath(shot+".png")),"capture "+shot);
        guide->hide();
        seen.insert(key);
        ++count;
    };
    const auto menuItem=[&](QMenu* menu,QAction* action,QWidget* owner,const QString& key,const QString& shot=QString()){
        check(menu && action && action->isVisible() && action->isEnabled(),"available "+key);
        QSignalSpy spy(action,&QAction::triggered);
        const bool before=action->isChecked();
        if(!menu->isVisible())menu->popup(owner->mapToGlobal(QPoint(15,15)));
        menu->setActiveAction(action);
        check(menu->activeAction()==action,"highlighted "+key);
        visit(menu,owner,key,shot);
        check(!menu->isVisible() && spy.isEmpty() && before==action->isChecked(),"untouched "+key);
    };
    const auto menuCommand=[&](QWidget* owner,const QString& label,const QString& key,const QString& shot=QString()){
        for(auto* menu:owner->findChildren<QMenu*>()){
            // Monitoring is also a plot density choice under View.
            if((key=="apply" || key=="save") && menu->title()!="Workspace layout")continue;
            for(auto* action:menu->actions()){
                if(action->text()!=label || action->menu() || !action->isEnabled() || !action->isVisible())continue;
                menuItem(menu,action,owner,key,shot);
                return;
            }
        }
        check(false,"missing command "+label);
    };
    UCustomWidgetDescriptor extra;
    extra.id="WindowCheck";
    extra.title="Sample panel";
    extra.menuPath="Sample tools/Windows";
    extra.factory=[](RDK::UApplication*)->UVisualControllerWidget*{std::_Exit(6);};
    w.registerCustomWidget(extra);
    menuCommand(&w,extra.title,"addAction/custom-widget");
    menuCommand(&w,"Restore window layout","addAction/Restore window layout");
    menuCommand(&w,"Reset interface preferences","resetUi");
    menuCommand(&w,"Component GUI Tab Host...","componentGuiHostAction");
    menuCommand(&w,"Component GUI Secondary Host...","componentGuiSecondaryHostAction");
    menuCommand(&w,"Light","m_lightThemeAction");
    menuCommand(&w,"Dark","m_darkThemeAction");
    for(const QString title:{"Model","Monitoring","Debug"}){
        menuCommand(&w,title,"apply");
        menuCommand(&w,QString::fromUtf8("Save as \"%1\"…").arg(title),"save");
    }
    menuCommand(&w,"Reset to factory layout","reset");
    menuCommand(&w,"Capture factory layout","captureFactory","factory");
    auto* recent=w.findChild<QMenu*>("menuRecentConfigs");
    check(recent && !recent->actions().isEmpty() && !recent->actions().front()->data().toString().isEmpty(),"recent project");
    menuItem(recent,recent->actions().front(),&w,"addAction/recent-project");
    shell->setPreset(GuiShellPreset::Studio);
    shell->setStripVisible(true);
    QTest::qWait(40);
    menuCommand(strip,extra.title,"addAction/custom-widget");
    menuCommand(strip,"Studio","m_actionStudio");
    menuCommand(strip,"Control Bar","m_actionControlBar","strip");
    menuCommand(strip,"Show Control Bar","m_actionShowControlBar");
    menuCommand(strip,"Control Bar Always on Top","m_actionAlwaysOnTop");
    shell->hideWorkspace();
    menuCommand(strip,"Show Workspace","m_actionShowWorkspace");
    check(!w.isVisible(),"workspace stayed hidden");
    shell->showWorkspace();
    shell->setStripVisible(false);
    auto* logger=w.findChild<QDockWidget*>("dockWidgetLoger");
    check(logger && logger->titleBarWidget(),"logger title bar");
    logger->show();
    logger->raise();
    QTest::qWait(30);
    for(auto* button:logger->titleBarWidget()->findChildren<QToolButton*>()){
        QSignalSpy spy(button,&QToolButton::clicked);
        visit(button,&w,button->toolTip()=="Close"?"closeBtn":"floatBtn");
        check(spy.isEmpty(),"logger unchanged");
    }
    // A test form makes the four placement commands independent of optional libraries.
    UComponentFormDescriptor form;
    form.formId="HelpForm";
    form.title="Help form";
    form.factory=[](RDK::UApplication* app){return new UVisualControllerWidget(nullptr,app);};
    UComponentFormRegistry::instance().registerFormFactory("WindowHelpFixture",form);
    w.openComponentGuiFromScheme({"PGenerator","WindowHelpFixture",0});
    QTest::qWait(70);
    auto* panel=w.findChild<QWidget*>("ComponentGuiQuickActionsPanel");
    auto* dock=panel && panel->parentWidget()?qobject_cast<QDockWidget*>(panel->parentWidget()->parentWidget()):nullptr;
    check(dock && dock->widget() && panel->isVisible(),"test component dock");
    QToolButton* toMdi=nullptr;
    for(auto* button:panel->findChildren<QToolButton*>()){
        QSignalSpy spy(button,&QToolButton::clicked);
        if(button->text()=="To MDI")toMdi=button;
        visit(button,&w,button->text()=="To MDI"?"toMdi":button->text()=="To Tab"?"toTab":"toSecondary");
        check(spy.isEmpty(),"placement unchanged");
    }
    const auto context=[&](const QString& name,const QString& key,bool trigger=false){
        bool handled=false;
        QTimer::singleShot(30,panel,[&](){
            auto* menu=qobject_cast<QMenu*>(QApplication::activePopupWidget());
            check(menu && menu->actions().size()==4,"placement menu "+name);
            for(auto* action:menu->actions()){
                if(action->text()!=name)continue;
                check(action->isEnabled(),"placement available "+name);
                if(trigger){
                    menu->setActiveAction(action);
                    QTest::keyClick(menu,Qt::Key_Return);
                }else menuItem(menu,action,&w,key);
                handled=true;
                return;
            }
            check(false,"missing placement "+name);
        });
        QContextMenuEvent event(QContextMenuEvent::Mouse,QPoint(1,1),panel->mapToGlobal(QPoint(1,1)));
        QApplication::sendEvent(panel,&event);
        check(handled,"visited "+name);
    };
    context("Detach","detachAction");
    context("Move to Tab Host...","moveToTabHostAction");
    context("Move to Secondary Host","moveToSecondaryDockAction");
    check(!dock->isFloating(),"still attached");
    context("Detach","detachAction",true);
    // Finish delivering the top-level change before opening the next popup.
    check(QTest::qWaitForWindowActive(dock,2000) && dock->isFloating() &&
          toMdi && toMdi->isVisible(),"explicit detach");
    context("Attach to MDI","attachAction");
    visit(toMdi,dock,"toMdi","floating");
    check(dock->isFloating(),"still detached");
    context("Attach to MDI","attachAction",true);
    check(!dock->isFloating(),"explicit attach");
    check(seen.size()==topics.size() && count==32,"32 visits covering 26 commands");
}
}

#pragma once

#include "UHelpWindow.h"
#include "UCalculationChannelsWidget.h"
#include "UGEngineControlWidget.h"
#include <QApplication>
#include <QDir>
#include <QDockWidget>
#include <QFile>
#include <QToolBar>
#include <QJsonDocument>
#include <QJsonObject>
#include <QMenu>
#include <QPointer>
#include <QSignalSpy>
#include <QStyleFactory>
#include <QTest>
#include <QTextBrowser>
#include <QToolButton>

namespace designer_test {

template<class Check>
inline void designHelp(UGEngineControlWidget& w, const QDir& steps, QWidget* inspector, Check check)
{
    const auto language=qEnvironmentVariable("NMSDK_TRAINING_LANGUAGE");
    const auto manual=QDir(steps.filePath("Help"));
    QFile reference(steps.filePath("topics.json"));
    check((language=="ru" || language=="en") && manual.exists(language+"/index.html") &&
          reference.open(QIODevice::ReadOnly),"isolated manual "+language);
    const auto topics=QJsonDocument::fromJson(reference.readAll()).object();
    check(topics.size()==45,"designer action count");
    qApp->setProperty("localManualRoot",manual.canonicalPath());
    auto* panel=w.findChild<UCalculationChannelsWidget*>();
    check(panel!=nullptr,"channel panel");
    for(QWidget* current=panel;current && current!=&w;current=current->parentWidget())
        current->show();
    // A compact dock can legitimately put trailing actions in its overflow menu.
    // Use the ordinary floating layout for the direct tool-button exercise.
    auto* dock=w.findChild<QDockWidget*>("dockWidgetChannels");
    auto* toolbar=panel->findChild<QToolBar*>();
    check(dock && toolbar,"floating channel toolbar");
    dock->setFloating(true);
    dock->resize(qMax(800,toolbar->sizeHint().width()+60),310);
    dock->show();
    QTest::qWait(50);
    QPointer<UHelpWindow> previous;
    const auto visit=[&](QWidget* target,const QString& address,const QString& name){
        check(target && target->isVisible(),"visible "+name);
        QTest::keyClick(target,Qt::Key_F1);
        QTest::qWait(20);
        const auto guides=w.findChildren<UHelpWindow*>("contextManual",Qt::FindDirectChildrenOnly);
        check(guides.size()==1 && guides.front()->isVisible() && (!previous || previous==guides.front()),
              "one guide "+name);
        previous=guides.front();
        auto* browser=previous->findChild<QTextBrowser*>();
        const auto file=manual.filePath(language+"/"+address.section('#',0,0));
        check(browser && browser->source().isLocalFile() && QFileInfo(file).isFile() &&
              QFileInfo(browser->source().toLocalFile()).canonicalFilePath()==QFileInfo(file).canonicalFilePath() &&
              browser->source().fragment()==address.section('#',1) && !browser->toPlainText().trimmed().isEmpty(),
              "topic "+name+" "+address);
        if(name=="actionCloneCh" || name=="actionRunNSteps")
            check(previous->grab().save(steps.filePath(name+".png")),"capture "+name);
        previous->hide();
        w.activateWindow();
    };
    int buttons=0,menus=0;
    for(auto it=topics.constBegin();it!=topics.constEnd();++it){
        const auto name=it.key(),address=it.value().toString();
        const auto actions=w.findChildren<QAction*>(name);
        check(actions.size()==1 && actions.front()->property("helpTopic").toString()==address,
              "action "+name+" "+address);
        auto* action=actions.front();
        QSignalSpy spy(action,&QAction::triggered);
        if(panel->isAncestorOf(qobject_cast<QWidget*>(action->parent())) || action->parent()==panel){
            QToolButton* button=nullptr;
            for(auto* candidate:panel->findChildren<QToolButton*>())
                if(candidate->defaultAction()==action)button=candidate;
            check(button!=nullptr,"tool "+name);
            if(!button->isVisible()){
                dock->grab().save(steps.filePath("hidden.png"));
                check(false,QString("hidden %1, visible %2 panel %3 dock %4 toolbar %5 size hint %6 parent %7, action %8")
                      .arg(name).arg(toolbar->isVisible()).arg(panel->width()).arg(dock->width()).arg(toolbar->width())
                      .arg(toolbar->sizeHint().width()).arg(button->parentWidget()->metaObject()->className())
                      .arg(action->isVisible()));
            }
            visit(button,address,name);
            ++buttons;
        }else{
            QMenu* menu=nullptr;
            for(auto* candidate:w.findChildren<QMenu*>())
                if(candidate->actions().contains(action)){menu=candidate;break;}
            check(menu && action->isVisible(),"menu "+name);
            menu->popup(w.mapToGlobal(QPoint(25,25)));
            menu->setActiveAction(action);
            check(menu->activeAction()==action,"highlighted "+name);
            visit(menu,address,name);
            check(!menu->isVisible(),"closed "+name);
            ++menus;
        }
        check(spy.isEmpty(),"no trigger "+name);
    }
    check(menus==38 && buttons==7,"menu and toolbar totals");
    dock->setFloating(false);
    dock->show();
    QTest::qWait(55);
    auto* extend=toolbar->findChild<QToolButton*>("qt_toolbar_ext_button");
    auto* overflow=extend?extend->menu():nullptr;
    auto* clone=panel->findChild<QAction*>("actionCloneChannel");
    check(dock->width()<=200 && extend && extend->isVisible() && overflow && clone &&
          overflow->actions().contains(clone),"compact channel menu");
    QSignalSpy compactSpy(clone,&QAction::triggered);
    overflow->popup(extend->mapToGlobal(QPoint(0,extend->height())));
    overflow->setActiveAction(clone);
    check(overflow->activeAction()==clone,"highlighted compact clone");
    visit(overflow,"channels-widget.html#edit","compact-clone");
    check(compactSpy.isEmpty() && !overflow->isVisible(),"no compact action");
    visit(inspector,"component-property-editor.html","nested-inspector");
    visit(panel,"channels-widget.html","channel-panel");
    visit(&w,"index.html","home");
    // Some styles highlight disabled entries. Never enable them in order to test F1.
    auto* settings=w.findChild<QAction*>("actionApplicationOptions");
    auto* broadcasts=w.findChild<QMenu*>("menuBroadcasters");
    check(settings && broadcasts,"unavailable controls exist");
    for(auto* action:{settings,broadcasts->menuAction()}){
        const auto label=action==settings?QString("Application Options"):QString("Broadcasters");
        QMenu* parent=nullptr;
        for(auto* menu:w.findChildren<QMenu*>())
            if(menu->actions().contains(action)){parent=menu;break;}
        check(parent && !action->isEnabled() && action->property("helpTopic")=="designer.html#availability",
              "disabled "+label);
        // Exercise the alternate keyboard behaviour locally even when the
        // host starts in Fusion. Keep the two actions disabled throughout.
        if(auto* style=QStyleFactory::create("Windows")){
            style->setParent(parent);
            parent->setStyle(style);
        }
        QSignalSpy never(action,&QAction::triggered);
        parent->popup(w.mapToGlobal(QPoint(15,15)));
        parent->setActiveAction(action);
        const bool available=parent->style()->styleHint(QStyle::SH_Menu_AllowActiveAndDisabled,nullptr,parent);
        check(!available || parent->activeAction()==action,"style selection "+label);
        if(parent->activeAction()==action)
            visit(parent,"designer.html#availability",label);
        else parent->hide();
        check(!action->isEnabled() && never.isEmpty(),"remains disabled "+label);
    }
    QTest::keyClick(inspector,Qt::Key_F1,Qt::ControlModifier);
    check(previous && !previous->isVisible(),"modified F1 ignored");
}

} // namespace designer_test

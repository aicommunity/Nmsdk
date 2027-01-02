#pragma once

#include "UHelpWindow.h"
#include "UGEngineControlWidget.h"
#include <QAction>
#include <QApplication>
#include <QCheckBox>
#include <QDialog>
#include <QDir>
#include <QFile>
#include <QFileInfo>
#include <QJsonDocument>
#include <QJsonObject>
#include <QLineEdit>
#include <QMenu>
#include <QPointer>
#include <QPushButton>
#include <QScrollBar>
#include <QTableWidget>
#include <QTest>
#include <QTextBrowser>
#include <QTimer>

namespace designer_test {

// Runs in the isolated liveEditor fixture. No dispatcher is needed. The
// window prepares an interactive run at tick zero and cancels it there.
template<class Check,class Announce>
inline void runHelp(UGEngineControlWidget& window,const QDir& steps,Check check,Announce announce)
{
    const auto language=qEnvironmentVariable("NMSDK_TRAINING_LANGUAGE");
    const auto outputs=qEnvironmentVariable("NMSDK_PORTAL_APPLICATION_RUNS");
    const QDir manual(steps.filePath("Help"));
    QFile reference(steps.filePath("topics.json"));
    check((language=="ru" || language=="en") && !outputs.isEmpty() &&
          QDir(outputs).canonicalPath()==QDir::cleanPath(steps.absoluteFilePath("../ApplicationRuns")) &&
          manual.exists("ru/index.html") && manual.exists("en/index.html") &&
          reference.open(QIODevice::ReadOnly),"isolated results and local guide "+language);
    const auto topics=QJsonDocument::fromJson(reference.readAll()).object();
    check(topics.size()==66,"complete run help reference");
    qApp->setProperty("localManualRoot",manual.canonicalPath());

    const auto visibleGuides=[&] {
        int count=0;
        for (auto* guide:window.findChildren<UHelpWindow*>()) if (guide->isVisible()) ++count;
        return count;
    };
    const auto see=[&](QWidget* owner,QWidget* target,const QString& anchor,const QString& shot=QString()) {
        check(target && target->isVisible() && target->isEnabled() && !visibleGuides(),
              "F1 target "+anchor);
        QTest::keyClick(target,Qt::Key_F1);
        QTest::qWait(35);
        const auto guides=owner->findChildren<UHelpWindow*>("contextManual",Qt::FindDirectChildrenOnly);
        check(guides.size()==1 && guides.front()->isVisible() && visibleGuides()==1,
              "one visible guide owned by "+owner->objectName()+" for "+anchor);
        auto* guide=guides.front();
        auto* browser=guide->findChild<QTextBrowser*>();
        const auto loaded=[&](const QString& lang) {
            const auto path=manual.filePath(lang+"/portal-runs.html");
            QFile source(path);
            check(browser && browser->source().isLocalFile() &&
                  QFileInfo(browser->source().toLocalFile()).canonicalFilePath()==QFileInfo(path).canonicalFilePath() &&
                  browser->source().fragment()==anchor && source.open(QIODevice::ReadOnly) &&
                  source.readAll().contains("<a name=\""+anchor.toUtf8()+"\">") &&
                  browser->toPlainText().contains(lang=="ru" ? QStringLiteral("Расчёты Fig5 в Проектировщике")
                                                             : QStringLiteral("Running Fig5 in Designer")),
                  lang+" local topic #"+anchor);
        };
        loaded(language);
        if (!shot.isEmpty()) {
            check(guide->grab().save(steps.filePath(shot+".png")),"guide screenshot "+shot);
        }
        if (anchor=="schedule") {
            check(browser->verticalScrollBar()->maximum()==0 || browser->verticalScrollBar()->value()>0,
                  "deep section scrolled into view");
            guide->setLanguage(language=="ru"?"en":"ru");
            loaded(language=="ru"?"en":"ru");
            guide->setLanguage(language);
            loaded(language);
            QTest::keyClick(browser,Qt::Key_F1);
            check(visibleGuides()==1 && browser->source().fragment()==anchor,
                  "F1 within guide does not open another guide");
        }
        guide->hide();
        owner->activateWindow();
        QTest::qWait(10);
    };
    auto* menu=window.findChild<QMenu*>("menuCalculate");
    auto* appAction=window.findChild<QAction*>("nmApplicationRun");
    auto* queueAction=window.findChild<QAction*>("nmBackgroundQueue");
    check(menu && appAction && queueAction && menu->actions().contains(appAction) &&
          menu->actions().contains(queueAction),"both actions in Calculate");
    const auto menuTopic=[&](QAction* action,const QString& anchor) {
        menu->popup(window.mapToGlobal(QPoint(25,25)));
        menu->setActiveAction(action);
        check(menu->isVisible() && menu->activeAction()==action,"selected "+action->objectName());
        see(&window,menu,anchor,"menu-"+anchor);
        check(!menu->isVisible(),"menu dismissed after help");
    };
    menuTopic(appAction,"application");
    menuTopic(queueAction,"queue");
    auto* panel=window.findChild<QDialog*>("nmApplicationDialog");
    check(panel && !panel->isVisible() && !window.findChild<QDialog*>("nmQueueDialog"),
          "menu F1 never opens either calculation panel");

    queueAction->trigger();
    auto* queue=window.findChild<QDialog*>("nmQueueDialog");
    check(queue && queue->isVisible() && queue->property("helpScope").toBool(),"queue scope");
    auto* path=queue->findChild<QLineEdit*>("nmWorkspace");
    check(path && path->text().isEmpty(),"empty dispatcher workspace");
    path->setFocus();
    QTest::keyClick(path,Qt::Key_F1,Qt::ControlModifier);
    check(!visibleGuides(),"modified key ignored");
    see(queue,path,"queue");
    auto* table=queue->findChild<QTableWidget*>("nmRuns");
    check(table && table->rowCount()==0,"no dispatcher jobs");
    see(queue,table->viewport(),"queue-control","queue-control");
    check(!queue->property("online").toBool() && path->text().isEmpty(),"help did not connect");

    appAction->trigger();
    auto* start=panel->findChild<QPushButton*>("nmApplicationStart");
    auto* interactive=panel->findChild<QCheckBox*>("nmApplicationInteractive");
    check(panel->isVisible() && panel->property("helpScope").toBool() && interactive &&
          interactive->isVisible() && start && start->isEnabled(),"prepared Fig5 controls");
    see(panel,start,"application");
    see(panel,panel->findChild<QPushButton*>("nmApplicationClose"),"application-control");
    interactive->setChecked(true);
    const auto run=[&]{return panel->property("run").toJsonObject();};
    const auto question=[&](QPushButton* button,bool accept,bool initial) {
        check(button && button->isVisible() && button->isEnabled(),"confirmation button enabled");
        QTimer timer;
        timer.setSingleShot(true);
        bool answered=false;
        QPointer<UHelpWindow> nested;
        QObject::connect(&timer,&QTimer::timeout,&window,[&] {
            auto* box=QApplication::activeModalWidget();
            check(box && box->objectName()=="nmApplicationConfirm" && box->parentWidget()==panel &&
                  box->property("helpScope").toBool(),"nested confirmation scope");
            auto* yes=box->findChild<QPushButton*>("nmConfirmYes");
            auto* back=box->findChild<QPushButton*>("nmConfirmBack");
            check(yes && back && back->isDefault() && !yes->isDefault(),"safe confirmation default");
            if (!accept) {
                if (initial) {
                    // Include the transient modal while all 66 objects coexist.
                    for (auto it=topics.constBegin();it!=topics.constEnd();++it) {
                        const auto found=window.findChildren<QObject*>(it.key());
                        check(found.size()==1 && !it.value().toString().isEmpty() &&
                              found.front()->property("helpTopic").toString()==it.value().toString(),
                              it.key()+" "+it.value().toString());
                    }
                }
                const auto before=run();
                see(box,yes,"confirm",initial?"confirm-start":"confirm-cancel");
                see(box,back,"confirm");
                nested=box->findChild<UHelpWindow*>("contextManual",Qt::FindDirectChildrenOnly);
                check(nested && QApplication::activeModalWidget()==box && back->isDefault() &&
                      before==run(),"help keeps modal decision and run intact");
            }
            answered=true;
            (accept?yes:back)->click();
        });
        timer.start(20);
        button->click();
        check(answered && nested.isNull(),"modal answered and guide released with owner");
    };
    question(start,false,true);
    check(run().isEmpty() && !panel->isModal(),"Back leaves model idle");
    question(start,true,true);
    const auto paused=run();
    check(paused.value("phase")=="paused" && paused.value("ticks")==0 &&
          paused.value("mode")=="interactive" && QApplication::activeModalWidget()==panel,
          "guarded interactive pause at zero");
    auto* tick=panel->findChild<QLineEdit*>("nmApplicationTick");
    check(tick && tick->isVisible(),"tick input visible");
    tick->setText("802");
    tick->setFocus();
    see(panel,tick,"schedule","schedule");
    check(tick->text()=="802" && run()==paused,"unchanged input and controls during F1");
    auto* cancel=panel->findChild<QPushButton*>("nmApplicationCancel");
    question(cancel,false,false);
    check(run()==paused && tick->text()=="802" && QApplication::activeModalWidget()==panel,
          "Back preserves pause and input");
    question(cancel,true,false);
    check(run().value("phase")=="cancelled" && run().value("ticks")==0 &&
          run().value("runId")==paused.value("runId"),"cancel at zero without simulation");
    see(panel,panel->findChild<QPushButton*>("nmApplicationFolder"),"application-result","result");
    check(!visibleGuides() && !queue->property("online").toBool(),"no stray guide or connection");
    check(true,"PASS");
    announce("run-help.done");
}

} // namespace designer_test

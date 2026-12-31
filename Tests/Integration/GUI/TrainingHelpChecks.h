#pragma once
#include "UHelpWindow.h"
#include <QDialogButtonBox>
#include <QFileInfo>
#include <QMenu>
#include <QPointer>
#include <QSignalSpy>
#include <QTest>
#include <QTextBrowser>
#include <QToolBar>

namespace scenario_test {

// Uses the standard ScenarioProbe checks and the approved six-file Learner fixture.
inline void trainingHelp(QMainWindow* window,RDK::UApplication& app)
{
    const auto language=qEnvironmentVariable("NMSDK_TRAINING_LANGUAGE");
    const QDir guide(path()+"/Help");
    check((language=="ru" || language=="en") && guide.exists("ru/training.html") &&
          guide.exists("en/training.html") && qApp->platformName()=="offscreen" &&
          !qApp->property("uiTestIni").toString().isEmpty() && window->property("helpScope").toBool(),
          "isolated training guide "+language);
    qApp->setProperty("localManualRoot",guide.canonicalPath());
    window->showNormal();window->resize(1370,840);window->activateWindow();QTest::qWait(70);
    auto visible=[&]{
        int count=0;
        for(auto* h:window->findChildren<UHelpWindow*>())if(h->isVisible())++count;
        return count;
    };
    auto see=[&](QWidget* target,const QString& topic,const QString& shot=QString()){
        auto* modal=QApplication::activeModalWidget();
        auto* owner=modal?modal:static_cast<QWidget*>(window);
        check(target && target->isVisible() && target->isEnabled() && !visible(),"ready "+topic);
        if(!qobject_cast<QMenu*>(target)){
            target->setFocus();
            QTest::qWait(12);
            auto* focus=QApplication::focusWidget();
            check(focus && (focus==target || target->isAncestorOf(focus)),"actual focus "+topic);
            target=focus;
        }
        QTest::keyClick(target,Qt::Key_F1);
        QTest::qWait(40);
        const auto guides=owner->findChildren<UHelpWindow*>("contextManual",Qt::FindDirectChildrenOnly);
        check(guides.size()==1 && guides.front()->isVisible() && visible()==1,"unique local F1 owner "+topic);
        auto* help=guides.front();
        auto* page=help->findChild<QTextBrowser*>();
        auto loaded=[&](const QString& lang){
            const auto anchor=topic.section('#',1);
            QFile file(guide.filePath(lang+"/"+topic.section('#',0,0)));
            check(page && page->source().isLocalFile() && file.open(QIODevice::ReadOnly) &&
                  QFileInfo(page->source().toLocalFile()).canonicalFilePath()==QFileInfo(file).canonicalFilePath() &&
                  page->source().fragment()==anchor && !anchor.isEmpty() &&
                  file.readAll().contains("<a name=\""+anchor.toUtf8()+"\">") &&
                  page->toPlainText().contains(lang=="ru"?QStringLiteral("Структурное обучение"):
                                                       QStringLiteral("Structural training")),
                  lang+" F1 "+topic);
        };
        loaded(language);
        if(!shot.isEmpty())capture(help,shot);
        if(topic=="training-protocols.html#compare"){
            const auto other=language=="ru"?QStringLiteral("en"):QStringLiteral("ru");
            help->setLanguage(other);loaded(other);
            help->setLanguage(language);loaded(language);
            QTest::keyClick(page,Qt::Key_F1);
            check(visible()==1 && page->source().fragment()=="compare","no recursive guide");
        }
        help->hide();
        owner->activateWindow();QTest::qWait(25);
        check(!visible() && QApplication::activeModalWidget()==modal,"return from "+topic);
    };
    auto menuHelp=[&](QMenu* menu,QAction* item,const QString& topic,const QString& shot=QString()){
        check(menu && item && menu->actions().contains(item),"registered menu item "+topic);
        if(!menu->isVisible())menu->popup(window->mapToGlobal(QPoint(45,45)));
        QTest::qWait(20);
        QSignalSpy action(item,&QAction::triggered);
        menu->setActiveAction(item);
        check(item->isEnabled() && menu->activeAction()==item && menu->isVisible(),"active menu item "+topic);
        see(menu,topic,shot);
        check(!menu->isVisible() && action.isValid() && action.isEmpty(),"no action from menu help "+topic);
    };

    auto* iris=window->findChild<QPushButton*>("quickIris");
    check(iris && !app.GetProjectOpenFlag(),"empty catalog");
    see(iris,"training.html#catalog","catalog-help");
    auto* templates=window->findChild<QMenu*>("experimentsMenu");
    menuHelp(templates,window->findChild<QAction*>("newLearner"),"training.html#create");
    check(!app.GetProjectOpenFlag() && iris->isVisible(),"no project from help");
    iris->click();QTest::qWait(90);
    auto* w=window->findChild<StructuralTrainingWorkspace*>();
    check(w && w->ready() && w->isVisible() && w->property("helpScope").toBool() &&
          app.GetProjectOpenFlag() && w->results().empty(),"inner training scope");
    auto* editor=w->findChild<PatternDatasetWidget*>();
    auto* protocol=w->findChild<QComboBox*>("protocol");
    auto* status=w->findChild<QLabel*>("trainingStatus");
    auto* tabs=w->findChild<QTabWidget*>("trainingTabs");
    auto* tools=window->findChild<QToolBar*>("trainingTools");
    auto* save=window->findChild<QAction*>("saveTraining");
    check(editor && protocol && protocol->count()>=4 && tabs && status && tools && save &&
          editor->data().rows.size()>1 && editor->data().rows.front().id=="22","Learner and Iris 22");
    QSignalSpy saved(save,&QAction::triggered);
    see(tools->widgetForAction(save),"training.html#files","toolbar-help");
    check(saved.isValid() && saved.isEmpty(),"toolbar left project unsaved");
    tabs->setCurrentIndex(0);
    protocol->setCurrentIndex(3);
    see(protocol,"training-protocols.html#compare","protocol-help");
    protocol->setCurrentIndex(0);
    see(protocol,"training-protocols.html#single");

    auto button=[&](QString id){
        auto* b=w->findChild<QPushButton*>(id);
        check(b && b->isEnabled() && b->isVisible(),"visible "+id);return b;
    };
    auto* menu=button("datasetMenu")->menu();
    check(menu,"dataset menu");
    QAction* open=nullptr;
    for(auto* a:menu->actions())if(a->shortcut()==QKeySequence("Ctrl+Shift+O"))open=a;
    menuHelp(menu,open,"training-data.html#encoding","dataset-menu");
    auto* more=button("more")->menu();
    check(more && more->actions().size()==3,"three more commands");
    menuHelp(more,more->actions().first(),"training-controls.html#more");
    editor->selectRows({0,1});QTest::qWait(80);
    auto* raster=dynamic_cast<TrainingPlot*>(editor->findChild<QWidget*>("spikeEditor"));
    auto* row=editor->findChild<QComboBox*>("spikeRow");
    auto* input=editor->findChild<QComboBox*>("spikeInput");
    const auto original=editor->data();
    const auto cal=int(original.rows[0].seconds.size())-1;
    check(raster && row && input && cal>=0 && raster->isVisible() &&
          raster->spikePoint(0,cal)==raster->spikePoint(1,cal),"coincident calibration spikes");
    const int oldRow=row->currentIndex(),oldInput=input->currentIndex();
    QTimer answer;answer.setSingleShot(true);
    bool menuSeen=false;
    QObject::connect(&answer,&QTimer::timeout,window,[&]{
        auto* hits=qobject_cast<QMenu*>(QApplication::activePopupWidget());
        check(hits && hits->actions().size()==2,"two spike choices");
        menuHelp(hits,hits->actions().last(),"training-data.html#spikes","overlap-help");
        menuSeen=true;
    });
    answer.start(60);
    QTest::mouseClick(raster,Qt::LeftButton,Qt::NoModifier,raster->spikePoint(0,cal));
    check(menuSeen && row->currentIndex()==oldRow && input->currentIndex()==oldInput,
          "no spike selected by F1");
    editor->selectRows({0});
    QTimer modal;modal.setSingleShot(true);
    QPointer<UHelpWindow> nested;
    bool accepted=false;
    QObject::connect(&modal,&QTimer::timeout,window,[&]{
        auto* dialog=qobject_cast<QDialog*>(QApplication::activeModalWidget());
        check(dialog && dialog->objectName()=="spikePatternEditor" && dialog->parentWidget()==editor,
              "native pattern editor");
        auto* table=dialog->findChild<QTableWidget*>("inputDelays");
        see(table,"training-data.html#spikes","input-help");
        nested=dialog->findChild<UHelpWindow*>("contextManual",Qt::FindDirectChildrenOnly);
        check(nested && dialog->isVisible(),"guide belongs to modal editor");
        accepted=true;
        dialog->reject();
    });
    modal.start(45);
    editor->editRow(0);
    check(accepted && nested.isNull() && editor->data().rows[0].seconds==original.rows[0].seconds &&
          editor->data().rows[1].seconds==original.rows[1].seconds && !w->busy() && w->results().empty(),
          "unchanged inputs and no training");
    // The modal editor owned its own help window. Reactivate the workspace
    // and finish processing its close events before requesting keyboard focus.
    window->activateWindow();
    QTest::qWait(50);
    check(QApplication::activeWindow()==window && !QApplication::activeModalWidget(),"editor focus restored");
    auto* train=button("train");
    QSignalSpy started(train,&QPushButton::clicked);
    see(train,"training-controls.html#keys");
    check(started.isValid() && started.isEmpty() && !w->busy() && w->results().empty(),"no training by F1");

    editor->selectRows({0});
    auto* advance=button("step");
    advance->click();
    QElapsedTimer clock;clock.start();
    while(status->property("state")!="paused" && status->property("state")!="error" && clock.elapsed()<90000)
        QTest::qWait(15);
    check(status->property("state")=="paused" && w->busy(),"paused after a real iteration");
    StructuralTrainingSession session(0,"Subject");
    // StructuralTrainingSession::modelTick delegates to UTimeControl::GetTime (microseconds).
    const auto modelUs=session.modelTick();
    const auto before=session.inspect().structures.at(0);
    auto* pause=button("pause");
    auto* stop=button("stop");
    QSignalSpy resumed(pause,&QPushButton::clicked);
    QSignalSpy stepped(advance,&QPushButton::clicked);
    QSignalSpy cancelled(stop,&QPushButton::clicked);
    see(pause,"training-controls.html#keys","paused-help");
    see(advance,"training-controls.html#keys");
    see(stop,"training-controls.html#keys");
    tabs->setCurrentIndex(0);
    auto* signal=w->findChild<QComboBox*>("signalKind");
    check(signal && signal->count()>1,"wave selector");
    signal->setCurrentIndex(1);
    see(signal,"training-plots.html#signal1","wave-help");
    see(button("signalLegend"),"training-plots.html#scale");
    check(modelUs>0 && session.modelTick()==modelUs && before.sameGraph(session.inspect().structures.at(0)) &&
          w->busy() && status->property("state")=="paused" && resumed.isValid() && resumed.isEmpty() &&
          stepped.isValid() && stepped.isEmpty() && cancelled.isValid() && cancelled.isEmpty(),
          "clock, graph and pause preserved");
    record("MODEL_US "+QString::number(modelUs));
    stop->click();
    check(cancelled.size()==1 && !w->busy() && saved.isEmpty() && !visible(),"explicit stop only");
    // Do not quit the event loop with an unreviewed private draft.
    // Ask to close through the regular controller, then cancel and try again.
    QTimer answerClose;
    int decisions=0;
    QObject::connect(&answerClose,&QTimer::timeout,window,[&]{
        auto* panel=QApplication::activeModalWidget();
        if(!panel)return;
        auto* box=panel->findChild<QDialogButtonBox*>();
        ++decisions;
        check(decisions<=2 && panel->parentWidget()==window && panel->objectName()=="trainingSaveQuestion" &&
              box && box->standardButtons()==(QDialogButtonBox::Save|QDialogButtonBox::Discard|QDialogButtonBox::Cancel),
              "review private training draft "+QString::number(decisions));
        box->button(decisions==1?QDialogButtonBox::Cancel:QDialogButtonBox::Discard)->click();
    });
    answerClose.start(40);
    window->close();
    check(decisions==1 && window->isVisible() && app.GetProjectOpenFlag() && !w->busy() && saved.isEmpty(),
          "cancel keeps draft open");
    window->close();
    answerClose.stop();
    check(decisions==2 && saved.isEmpty(),"explicit discard of private draft");
    QTimer::singleShot(8000,qApp,[]{check(false,"exit after reviewing private draft");});
}
} // namespace scenario_test

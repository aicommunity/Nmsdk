#pragma once
#include "UHelpWindow.h"
#include "GUI/Qt/NeuronLab/NeuronLabWorkspace.h"
#include <QDialogButtonBox>
#include <QMenu>
#include <QPointer>
#include <QScrollBar>
#include <QSignalSpy>
#include <QTest>
#include <QTextBrowser>

namespace lab_test {

// The private offscreen fixture has already opened the approved Fig5 configuration.
template<class Verify,class Wait>
inline void labHelpChecks(NMSDK::lab::NeuronLabMainWindow& main,NMSDK::lab::NeuronLabWorkspace& w,
                          const QString& steps,Verify verify,Wait wait)
{
    using namespace NMSDK::lab;
    const auto language=qEnvironmentVariable("NMSDK_TRAINING_LANGUAGE");
    const QDir manual(steps+"Help");
    verify((language=="ru"||language=="en") && manual.exists("ru/neuron-lab.html") &&
           manual.exists("en/neuron-lab.html") && main.property("helpScope").toBool(),"isolated laboratory help");
    qApp->setProperty("localManualRoot",manual.canonicalPath());
    auto visible=[&]{
        int count=0;
        for(auto* h:main.findChildren<UHelpWindow*>())if(h->isVisible())++count;
        return count;
    };
    auto see=[&](QWidget* target,const QString& anchor,const QString& image=QString()){
        auto* modal=QApplication::activeModalWidget();
        auto* owner=modal?modal:static_cast<QWidget*>(&main);
        verify(target && target->isVisible() && target->isEnabled() && !visible(),"ready for F1 "+anchor);
        if(!qobject_cast<QMenu*>(target)){
            target->setFocus();
            QTest::qWait(10);
            auto* focus=QApplication::focusWidget();
            verify(focus && (focus==target || target->isAncestorOf(focus)),"actual focus "+anchor);
            target=focus;
        }
        QTest::keyClick(target,Qt::Key_F1);
        QTest::qWait(35);
        const auto guides=owner->findChildren<UHelpWindow*>("contextManual",Qt::FindDirectChildrenOnly);
        verify(guides.size()==1 && guides.front()->isVisible() && visible()==1,"unique local F1 owner "+anchor);
        auto* help=guides.front();
        auto* page=help->findChild<QTextBrowser*>();
        auto loaded=[&](const QString& lang){
            QFile file(manual.filePath(lang+"/neuron-lab.html"));
            verify(page && page->source().isLocalFile() && file.open(QIODevice::ReadOnly) &&
                   QFileInfo(page->source().toLocalFile()).canonicalFilePath()==QFileInfo(file).canonicalFilePath() &&
                   page->source().fragment()==anchor && file.readAll().contains("<a name=\""+anchor.toUtf8()+"\">") &&
                   page->toPlainText().contains("PGenerator.Delay") &&
                   page->toPlainText().contains(lang=="ru"?QStringLiteral("Нейронные эксперименты"):
                                                        QStringLiteral("Neuron experiments")),lang+" F1 #"+anchor);
        };
        loaded(language);
        if(!image.isEmpty())verify(help->grab().save(steps+image+".png"),"capture "+image);
        if(anchor=="series-plan"){
            verify(page->verticalScrollBar()->value()>0,"deep anchor visible");
            const auto other=language=="ru"?QStringLiteral("en"):QStringLiteral("ru");
            help->setLanguage(other);loaded(other);
            help->setLanguage(language);loaded(language);
            QTest::keyClick(page,Qt::Key_F1);
            verify(visible()==1 && page->source().fragment()==anchor,"no recursion inside the guide");
        }
        help->hide();
        owner->activateWindow();
        QTest::qWait(20);
        verify(!visible() && QApplication::activeModalWidget()==modal,"return from help "+anchor);
    };
    auto popup=[&](const QString& name){
        auto* button=w.findChild<QToolButton*>(name);
        verify(button && button->isVisible() && button->isEnabled() && button->menu(),"menu button "+name);
        auto* menu=button->menu();
        menu->popup(button->mapToGlobal(QPoint(0,button->height())));
        QTest::qWait(15);
        verify(menu->isVisible(),"open "+name);
        return menu;
    };
    auto selected=[&](QMenu* menu,QAction* item,const QString& topic,const QString& image=QString()){
        verify(item && menu->actions().contains(item) && item->isEnabled(),"available menu item "+topic);
        QSignalSpy triggered(item,&QAction::triggered);
        menu->setActiveAction(item);
        verify(menu->activeAction()==item,"highlighted command "+topic);
        see(menu,topic,image);
        verify(!menu->isVisible() && triggered.isValid() && triggered.isEmpty(),"F1 dismissed menu without action "+topic);
    };

    main.activateWindow();
    QTest::qWait(50);
    const auto initial=w.portalState();
    verify(w.view->currentIndex()==0 && w.tabs->currentIndex()==0 && w.reference.count()==3200,"initial model view");
    see(w.editor.props,"model");
    see(w.editor.action,"structure");
    w.tabs->setCurrentIndex(1);
    see(w.stim.start,"stimulus");
    w.view->setCurrentIndex(3);
    const auto plan=w.series.xs->text();
    see(w.series.xs,"series-plan","series");
    verify(w.series.xs->text()==plan && w.series.folder.isEmpty(),"unchanged series input");
    w.view->setCurrentIndex(5);
    w.diagram->select("PGenerator",true);
    see(w.diagram->stack->currentWidget(),"diagram");
    auto* layout=popup("diagramMenu");
    selected(layout,w.diagram->pin,"layout","diagram-menu");
    w.view->setCurrentIndex(0);
    w.showPanel(true);
    QTest::qWait(20);

    // Rebuilding Lanes deletes the previous QActions. Resolve the fresh item every time.
    QAction* edit=nullptr;
    for(int pass=0;pass<2;++pass){
        QMenu* lanes=popup("plotLanes");
        edit=lanes->findChild<QAction*>("configureLane",Qt::FindDirectChildrenOnly);
        selected(lanes,edit,"channel",pass==0?"lanes-menu":"");
    }
    const auto before=w.reference.meta;
    QTimer answer;
    answer.setSingleShot(true);
    bool seen=false;
    QPointer<UHelpWindow> nested;
    QObject::connect(&answer,&QTimer::timeout,&main,[&]{
        auto* box=QApplication::activeModalWidget();
        verify(box && box->objectName()=="channelSettings" && box->parentWidget()==&w,"channel dialog");
        auto* unit=box->findChild<QComboBox*>("unit");
        verify(unit && unit->lineEdit(),"editable unit");
        const auto value=unit->currentText();
        // Qt forwards focus from the line editor to the editable combo box.
        see(unit,"channel","channel");
        nested=box->findChild<UHelpWindow*>("contextManual",Qt::FindDirectChildrenOnly);
        auto* controls=box->findChild<QDialogButtonBox*>();
        verify(nested && unit->currentText()==value && controls && controls->button(QDialogButtonBox::Cancel),
               "unit preserved while help is open");
        seen=true;
        controls->button(QDialogButtonBox::Cancel)->click();
    });
    answer.start(50);
    edit->trigger();
    verify(seen && nested.isNull() && w.reference.meta==before && !w.process && w.portalState()==initial,
           "modal guide released and reference unchanged");
    auto* report=popup("exportMenu");
    QAction* csv=nullptr;
    for(auto* a:report->actions())if(a->text()=="CSV")csv=a;
    selected(report,csv,"export");
    verify(!w.process && w.portalState()==initial,"help never started a calculation");
    w.speed->setCurrentIndex(3);
    QTest::mouseClick(w.step,Qt::LeftButton);
    wait("one confirmed step",[&]{return !w.process || (w.paused&&!w.busy);});
    auto* child=w.process;
    verify(child && child->processId()>0 && child->arguments().contains("--neuron-lab") &&
           w.record.count()==1 && w.step->isEnabled() && w.play->isEnabled(),"one real sample");
    const auto pid=child->processId();
    const auto state=w.portalState();
    const auto file=w.directory+"/trace.bin";
    const auto first=load(file);
    verify(first.size()==8*w.record.names.size(),"first sample written");
    see(w.play,"run","resume");
    see(w.step,"run");
    auto* until=popup("untilMenu");
    verify(until->actions().size()==2,"two event commands");
    selected(until,until->actions().first(),"until","until-menu");
    verify(w.process==child && child->processId()==pid && w.paused && !w.busy && !w.requestedStop &&
           w.record.count()==1 && w.portalState()==state && first==load(file),"F1 preserved pause and single sample");

    QTest::mouseClick(w.play,Qt::LeftButton);
    wait("running",[&]{return !w.process || w.record.count()>1;});
    verify(w.process==child && !w.paused && w.pause->isEnabled(),"pause available during calculation");
    QSignalSpy clicked(w.pause,&QPushButton::clicked);
    see(w.pause,"run","pause");
    verify(clicked.isValid() && clicked.isEmpty() && w.process==child && child->processId()==pid &&
           !w.paused && !w.requestedStop && w.pause->isEnabled(),"F1 did not send Pause");
    QTest::mouseClick(w.pause,Qt::LeftButton);
    wait("manual pause",[&]{return !w.process || (w.paused&&!w.busy);});
    verify(w.process==child && w.record.count()>1 && w.record.count()<3200 && clicked.size()==1,"explicit pause");
    const auto count=w.record.count();
    QTest::mouseClick(w.stop,Qt::LeftButton);
    wait("stopped",[&]{return !w.process;});
    verify(w.portalState()["run"].toObject()["phase"]=="cancelled" && w.record.count()==count &&
           load(file).startsWith(first) && load(file).size()==count*first.size(),"only the explicit Stop ended the run");
}
} // namespace lab_test

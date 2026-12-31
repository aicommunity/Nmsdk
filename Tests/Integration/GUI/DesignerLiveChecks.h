#pragma once

// Compiled into the layout test driver only. The browser test signals when
// to use the real Qt delegate. All reads and writes by the browser go through
// the application entry point and the regular dispatcher.
#include <QDir>
#include <QElapsedTimer>
#include <QFile>
#include <QPointer>
#include <QTest>
#include <QTreeWidgetItemIterator>
#include "UComponentPropertyChanger.h"
#include "NativeQueueChecks.h"
#include "DesignerExperimentChecks.h"
#include "ApplicationRunChecks.h"
#include "RunHelpChecks.h"
#include "DesignHelpChecks.h"
#include "WindowHelpChecks.h"
#include "ComponentHelpChecks.h"
#include "DesignerReopenChecks.h"
#include "DesignerDocumentChecks.h"
#include "TrainingExitChecks.h"

namespace designer_test {

inline void liveEditor(UGEngineControlWidget& w,RDK::UApplication& app,const QString& out)
{
    const auto home=qEnvironmentVariable("NMSDK_PORTAL_TEST_HOME");
    const auto project=QString::fromLocal8Bit(app.GetProjectPath().c_str());
    const QDir folder(out);
    if(home.isEmpty() || QApplication::platformName()!="offscreen" ||
       !folder.exists("fixture.flag") || folder.canonicalPath().isEmpty() ||
       folder.canonicalPath()!=QDir(home+"/steps").canonicalPath() ||
       !app.GetProjectOpenFlag() || QDir(project).canonicalPath().isEmpty() ||
       QDir(project).canonicalPath()!=QDir(home+"/Fig5").canonicalPath())
        std::_Exit(2);
    QFile log(folder.filePath("live.txt"));
    if(!log.open(QIODevice::WriteOnly|QIODevice::NewOnly))std::_Exit(2);
    const auto check=[&](bool ok,const QString& text){
        log.write((QString(ok?"OK ":"FAIL ")+text+"\n").toUtf8());
        log.flush();
        if(!ok)std::_Exit(3);
    };
    const auto waitFor=[&](const QString& name,const QString& alternative=QString()){
        QElapsedTimer elapsed;
        elapsed.start();
        const auto ready=[&]{return folder.exists(name) ||
                                   (!alternative.isEmpty() && folder.exists(alternative));};
        // Keep processing the normal event queue including local IPC while
        // Playwright is observing the DOM. Never hold an engine lock here.
        while(!ready() && elapsed.elapsed()<45000)QTest::qWait(20);
        check(ready(),folder.exists(name) ? name : alternative);
    };
    const auto announce=[&](const QString& name){
        QFile marker(folder.filePath(name));
        if(!marker.open(QIODevice::WriteOnly|QIODevice::NewOnly))std::_Exit(4);
    };
    check(app.GetNumChannels()==1 && Core_GetSelectedChannelIndex()==0,"isolated Fig5 channel zero");
    w.showNormal();
    w.resize(1366,800);
    auto* changer=w.findChild<UComponentPropertyChanger*>();
    check(changer && changer->componentsList,"property inspector");
    auto* list=changer->componentsList;
    for(QWidget* widget=list; widget && widget!=&w; widget=widget->parentWidget())widget->show();
    list->componentSelectedFromScheme("PGenerator");
    list->openTabN(0);
    QTest::qWait(150);
    auto* tree=list->findChild<QTreeWidget*>("treeWidgetParameters");
    check(tree && tree->isVisible() && list->getWorkChannelIndex()==0,"native parameter tree");
    const auto amplitude=[&]()->QTreeWidgetItem*{
        for(QTreeWidgetItemIterator it(tree);*it;++it)
            if((*it)->text(0)=="Amplitude")return *it;
        return nullptr;
    };
    const auto cell=[&](double value){
        auto* item=amplitude();
        check(item && item->data(1,Qt::UserRole).toDouble()==value &&
              list->getSelectedComponentLongName()=="PGenerator" && list->getWorkChannelIndex()==0,
              "native cell "+QString::number(value));
        tree->scrollToItem(item);
    };
    const auto capture=[&](const QString& step){
        check(tree->grab().save(folder.filePath(step+".png")),"capture "+step);
    };
    cell(1);
    waitFor("01-input","queue.flag");
    if(folder.exists("component-help.flag")){
        componentHelp(w,folder,changer,tree,check);
        cell(1);
        check(app.GetNumChannels()==1 && !w.hasUnsavedModelChanges(),"unmodified Fig5");
        check(true,"PASS");
        return announce("component-help.done");
    }
    if(folder.exists("window-help.flag")){
        windowHelp(w,folder,check);
        cell(1);
        check(app.GetNumChannels()==1 && !w.hasUnsavedModelChanges(),"unmodified Fig5");
        check(true,"PASS");
        return announce("window-help.done");
    }
    if(folder.exists("design-help.flag")){
        designHelp(w,folder,tree,check);
        cell(1);
        check(app.GetNumChannels()==1 && !w.hasUnsavedModelChanges(),"unmodified Fig5");
        check(true,"PASS");
        return announce("design-help.done");
    }
    if(folder.exists("run-help.flag"))
        return runHelp(w,folder,check,announce);
    if(folder.exists("training.flag"))
        return trainingExit(w,app,folder,check,waitFor,announce);
    if(folder.exists("documents.flag"))
        return projectDocuments(app,check,waitFor,announce);
    if(folder.exists("reopen.flag"))
        return reopenDesigner(w,app,check,waitFor,announce);
    if(folder.exists("application.flag"))
        return applicationRun(w,folder,check,waitFor,announce);
    if(folder.exists("experiment.flag"))
        return experiment(w,app,folder,check,announce);
    if(folder.exists("queue.flag"))
        return nativeQueue(w,folder,check,waitFor,announce);
    cell(1);
    tree->setCurrentItem(amplitude(),1);
    tree->setFocus();
    list->propertyEditValue();
    QTest::qWait(25);
    QPointer<QLineEdit> field=tree->viewport()->findChild<QLineEdit*>();
    check(field && field->isVisible(),"native delegate opened");
    field->selectAll();
    QTest::keyClicks(field.data(),"0.625");
    check(field && field->text()=="0.625","native draft");
    capture("01");
    announce("01-editing");
    waitFor("02-commit");
    check(field && field->isVisible() && field->text()=="0.625","native draft survived browser inspection");
    QTest::keyClick(field.data(),Qt::Key_Return);
    QTest::qWait(50);
    cell(0.625);
    capture("02");
    announce("02-changed");
    waitFor("03-read");
    // No forced reload. The application must already have refreshed the cell.
    cell(0.375);
    check(w.hasUnsavedModelChanges(),"native dirty state");
    capture("03");
    check(true,"PASS");
    announce("03-verified");
    // Keep the window alive while the test restarts the dispatcher.
}

} // namespace designer_test

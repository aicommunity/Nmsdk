#pragma once
#include "../../../Rdk/Core/Engine/ProjectRevision.h"
#include <QDialogButtonBox>
#include <QTabWidget>
#include <QTest>

namespace designer_test {

// liveEditor has checked the private runtime and the original Fig5 project.
// The experiment is never started. Model and form edits are independent.
template<class Check,class Wait,class Announce>
void trainingExit(UGEngineControlWidget& w,RDK::UApplication& app,const QDir& steps,
                  Check check,Wait waitFor,Announce announce)
{
    using namespace NMSDK::structural::ui;
    const auto home=QDir(qEnvironmentVariable("NMSDK_PORTAL_TEST_HOME")).canonicalPath();
    const bool reopened=steps.exists("reopened.flag");
    const bool detached=steps.exists("detached.flag") || reopened;
    check(!home.isEmpty() && QSettings::defaultFormat()==QSettings::IniFormat &&
          QSettings(QSettings::IniFormat,QSettings::UserScope,"NeuroModeler","GuiLayoutAudit")
              .fileName().startsWith(home+"/user/") && w.shellController(),"private training profile");
    const auto open=[&](const QString& name){
        const auto file=home+"/"+name+"/project.ini";
        check(QFileInfo(file).canonicalFilePath()==file && w.openProjectFromGui(file) &&
              QDir(QString::fromLocal8Bit(app.GetProjectPath().c_str())).canonicalPath()==home+"/"+name,
              "opened private "+name);
    };
    open("Iris2022");
    const auto opening=RDK::ProjectRevision::opening();
    if(!detached){
        announce("01-iris");
        waitFor("01-switch");
    }
    const auto change=[&](QWidget* source,const QString& scenario){
        auto* action=source->findChild<QAction*>("switch-"+scenario);
        check(action && action->isEnabled() && source->isVisible(),"switch to "+scenario);
        action->trigger();
        QTest::qWait(100);
        check(!source->isVisible(),"previous scenario hidden");
    };
    change(&w,"structural-training");
    QPointer<StructuralTrainingMainWindow> training;
    for(auto* window:QApplication::topLevelWidgets())
        if(window->isVisible() && window->objectName()=="structuralMain")
            training=dynamic_cast<StructuralTrainingMainWindow*>(window);
    check(training && !w.isVisible(),"native training window");
    QPointer<StructuralTrainingWorkspace> work=training->findChild<StructuralTrainingWorkspace*>();
    check(work && work->ready() && work->isVisible() && !work->busy(),"attached Iris2022 workspace");
    QPointer<QLineEdit> field=work->findChild<QLineEdit*>("FixedLTZThreshold");
    auto* table=work->findChild<PatternDatasetWidget*>();
    check(field && field->isEnabled() && field->text()=="0.014" && table &&
          table->data().rows.size()==1 && table->data().rows.front().id=="01","loaded both inputs");
    if(!detached){
        // Check the live Subject, not the separate training form. Release
        // the model lock before opening a dialog or waiting for the observer.
        const auto thresholdIs=[&](double value){
            if(!app.GetProjectOpenFlag() || RDK::ProjectRevision::opening()!=opening ||
               app.GetNumChannels()!=1 || Core_GetSelectedChannelIndex()!=0)return false;
            const auto model=RDK::GetModelLock<RDK::UNet>(0);
            if(!model)return false;
            const auto node=model->GetComponentL("Subject",true);
            const auto* threshold=node ? node->AccessPropertyData<double>("FixedLTZThreshold") : nullptr;
            return threshold && *threshold==value;
        };
        check(thresholdIs(0.0115) && !w.hasUnsavedModelChanges(),"original hidden Designer signature");
        check(MModel_SetComponentPropertyValue(0,"Subject","FixedLTZThreshold","0.012")==RDK_SUCCESS &&
              thresholdIs(0.012) && w.hasUnsavedModelChanges(),"unsaved change in hidden Designer");
        training->raise();
        training->activateWindow();
        QTest::qWait(50);
        QTimer timer;
        int prompts=0;
        QObject::connect(&timer,&QTimer::timeout,&w,[&]{
            auto* dialog=QApplication::activeModalWidget();
            if(!dialog)return;
            auto* box=dialog->findChild<QDialogButtonBox*>();
            check(++prompts==1 && qobject_cast<QDialog*>(dialog) && dialog->objectName()=="designerSaveQuestion" &&
                  training && dialog->parentWidget()==training.data() && training->isVisible() && w.isHidden(),
                  "Designer prompt owned by visible training window "+dialog->objectName());
            check(box && box->standardButtons()==(QDialogButtonBox::Save|QDialogButtonBox::Discard|QDialogButtonBox::Cancel) &&
                  box->button(QDialogButtonBox::Cancel) && box->button(QDialogButtonBox::Cancel)->isDefault(),
                  "Designer offers save or discard with cancel as default");
            box->button(QDialogButtonBox::Cancel)->click();
        });
        timer.start(30);
        w.shellController()->requestApplicationExit();
        timer.stop();
        check(prompts==1 && !w.shellController()->isExiting() && w.isHidden() && training &&
              training->isVisible() && work && work->isVisible() && field && field->text()=="0.014",
              "cancelled Designer exit retained training form");
        check(thresholdIs(0.012) && w.hasUnsavedModelChanges(),"same opening and unsaved threshold after cancel");
        announce("01-preserved");
        waitFor("01-restore");
        check(MModel_SetComponentPropertyValue(0,"Subject","FixedLTZThreshold","0.0115")==RDK_SUCCESS &&
              thresholdIs(0.0115) && !w.hasUnsavedModelChanges(),"restored hidden Designer signature");
    }
    for(auto* p=field->parentWidget();p;p=p->parentWidget())
        if(auto* tabs=qobject_cast<QTabWidget*>(p))
            for(int i=0;i<tabs->count();++i)
                if(tabs->widget(i)->isAncestorOf(field))tabs->setCurrentIndex(i);
    field->setFocus();
    field->selectAll();
    QTest::keyClicks(field.data(),"0.015");
    check(field->isVisible() && field->text()=="0.015","real threshold draft");
    change(training,"designer");
    if(!detached){
        check(MModel_SetComponentPropertyValue(0,"Subject","FixedLTZThreshold","0.012")==RDK_SUCCESS &&
              w.hasUnsavedModelChanges(),"changed model behind hidden editor");
        QTimer timer;
        int prompts=0;
        QObject::connect(&timer,&QTimer::timeout,&w,[&]{
            auto* dialog=QApplication::activeModalWidget();
            if(!dialog)return;
            auto* box=dialog->findChild<QDialogButtonBox*>();
            auto* label=dialog->findChild<QLabel*>();
            check(++prompts==1 && dialog->objectName()=="trainingSaveQuestion" && label &&
                  label->text().startsWith("Model changed in Design.") && box &&
                  box->button(QDialogButtonBox::Cancel) && box->button(QDialogButtonBox::Cancel)->isDefault(),
                  "refresh requires an explicit decision");
            box->button(QDialogButtonBox::Cancel)->click();
        });
        timer.start(30);
        w.findChild<QAction*>("switch-structural-training")->trigger();
        timer.stop();
        QTest::qWait(100);
        check(prompts==1 && field && field->text()=="0.015" && w.isVisible() && !training->isVisible(),
              "cancelled refresh kept the draft");
        check(MModel_SetComponentPropertyValue(0,"Subject","FixedLTZThreshold","0.0115")==RDK_SUCCESS,
              "restored initial model threshold");
    }
    if(detached)open("Fig5");
    if(reopened)open("Iris2022");
    const auto retained=[&]{
        return training && training->isHidden() && field && field->text()=="0.015" &&
               w.isVisible() && !w.shellController()->isExiting() && app.GetProjectOpenFlag();
    };
    check(retained() && !w.hasUnsavedModelChanges(),"only the hidden training editor is dirty");
    announce("01-ready");
    waitFor("02-cancel");
    const auto attempt=[&](QDialogButtonBox::StandardButton answer,bool expectConflict){
        w.raise();
        w.activateWindow();
        QTest::qWait(50);
        QTimer timer;
        int questions=0,warnings=0;
        QObject::connect(&timer,&QTimer::timeout,&w,[&]{
            auto* dialog=QApplication::activeModalWidget();
            if(!dialog)return;
            auto* box=dialog->findChild<QDialogButtonBox*>();
            auto* message=dialog->findChild<QLabel*>();
            const auto context=dialog->objectName()+" "+dialog->windowTitle()+" "+
                (message?message->text():QString("no message"))+" parent="+
                (dialog->parentWidget()?dialog->parentWidget()->objectName():QString("none"));
            check(qobject_cast<QDialog*>(dialog) && box && dialog->parentWidget()==&w && w.isVisible(),
                  "training prompt owned by visible Designer "+context);
            if(!questions && dialog->objectName()=="trainingSaveQuestion" &&
               message && message->text()=="Save changes and results?" &&
               box->button(QDialogButtonBox::Cancel) && box->button(QDialogButtonBox::Cancel)->isDefault() &&
               box->standardButtons()==(QDialogButtonBox::Save|QDialogButtonBox::Discard|QDialogButtonBox::Cancel)){
                ++questions;
                box->button(answer)->click();
                return;
            }
            check(expectConflict && questions==1 && !warnings && dialog->objectName()=="trainingSaveWarning" &&
                  box->standardButtons()==QDialogButtonBox::Ok && message && message->text().startsWith(
                      detached ? "Project closed or reopened." : "Project files changed on disk."),
                  "specific training conflict "+context);
            ++warnings;
            box->button(QDialogButtonBox::Ok)->click();
        });
        timer.start(30);
        w.shellController()->requestApplicationExit();
        timer.stop();
        check(questions==1 && warnings==int(expectConflict),"expected exit decision and conflict count");
    };
    attempt(QDialogButtonBox::Cancel,false);
    check(retained(),"declining exit preserved the hidden draft");
    announce("02-declined");
    waitFor("03-conflict");
    attempt(QDialogButtonBox::Save,true);
    check(retained(),"conflict kept project and hidden draft");
    announce("03-retained");
    waitFor("04-retry");
    check(retained(),"still responsive before retry");
    attempt(detached ? QDialogButtonBox::Discard : QDialogButtonBox::Save,false);
    check(w.shellController()->isExiting() && !app.GetProjectOpenFlag(),"PASS");
}

} // namespace designer_test

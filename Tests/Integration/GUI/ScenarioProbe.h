#pragma once
#include <QTest>
#include "TrainingPanelChecks.h"
namespace scenario_test {
using namespace NMSDK::structural;
using namespace NMSDK::structural::ui;
inline QString mode(){return qEnvironmentVariable("SC_MODE");}
inline QString path(){return qEnvironmentVariable("SC_DIR");}
inline void record(QString line){
    QFile file(path()+"/events.txt");file.open(QIODevice::WriteOnly|QIODevice::Append);
    file.write(line.toUtf8()+"\n");
}
inline void check(bool valid,QString state){
    record((valid?"ok ":"FAIL ")+state);
    if(!valid)std::_Exit(42);
}
inline void capture(QWidget* widget,QString file){
    QApplication::processEvents();
    auto shot=widget->grab();
    check(!shot.isNull() && shot.scaledToWidth(qMin(1000,shot.width()),Qt::SmoothTransformation).save(path()+"/"+file+".png"),file);
}
}
#include "ExperimentCatalogChecks.h"
namespace scenario_test {
inline void before(scenarios::ScenarioController& controller,RDK::UApplication& app){
    app.SetConfigsMainPath(path().toStdString()+"/");
    qputenv("NMSDK_TRAINING_USER_DIR",(path()+"/Users/StructuralTraining").toUtf8());
    if(mode()=="default"){
        QSettings settings("NeuroModeler","ScenarioProbe");
        settings.remove("Startup");settings.remove("StructuralTraining");
    }
    if(qEnvironmentVariableIsSet("PANEL_DARK")) UStyleManager::instance()->switchTheme("Modern Dark",qApp);
    if(mode()=="dark"){
        UStyleManager::instance()->switchTheme("Modern Dark",qApp);
        QPalette colors=qApp->palette();
        colors.setColor(QPalette::Window,QColor("#252937"));colors.setColor(QPalette::Base,QColor("#363c4d"));
        colors.setColor(QPalette::Text,Qt::white);colors.setColor(QPalette::WindowText,Qt::white);
        qApp->setPalette(colors);
    }
    int count=qEnvironmentVariableIntValue("SC_COUNT");
    for(int i=controller.registry.items.size();i<count;++i){
        auto item=controller.registry.items.at(i%2);
        item.id=QString::number(i);item.title="Example "+item.id;
        controller.registry.add(item,controller.registry.factories.at("designer"));
    }
    if(mode()=="studies" || mode()=="cli" || mode()=="auto" || mode()=="config")return;
    QTimer::singleShot(300,qApp,[&app]{
        auto dialog=QApplication::activeModalWidget();
        check(dialog && dialog->objectName()=="scenarioSelector","selector");
        check(!app.GetProjectOpenFlag(),"no startup project");
        int count=qEnvironmentVariableIntValue("SC_COUNT");
        if(count>2)dialog->resize(1024,710);
        auto* general=dialog->findChild<QAbstractButton*>("card-designer");
        auto* training=dialog->findChild<QAbstractButton*>("card-structural-training");
        check(general && training && !general->geometry().intersects(training->geometry()),"tiles");
        general->setFocus();
        QTest::keyClick(general,Qt::Key_End);
        check(!general->isChecked(),"last tile");
        QTest::keyClick(general,Qt::Key_Home);
        check(general->isChecked(),"first tile");
        QTest::keyClick(general,Qt::Key_Left);
        QTest::keyClick(general,Qt::Key_Right);
        check(training->isChecked(),"arrow selection");
        capture(dialog,"selector");
        if(mode()=="third"){
            auto lab=dialog->findChild<QAbstractButton*>("card-neuron-lab");
            check(lab&&lab->isVisible()&&!lab->geometry().intersects(training->geometry()),"lab tile");
            QTest::mouseClick(lab,Qt::LeftButton);return;
        }
        if(mode()=="designer"){QTest::mouseClick(general,Qt::LeftButton);return;}
        if(mode()=="remember")dialog->findChild<QCheckBox*>("directStart")->click();
        QTest::keyClick(training,Qt::Key_Return);
    });
}
inline void after(scenarios::ScenarioController& controller,RDK::UApplication& app){
    QTimer::singleShot(300,qApp,[&controller,&app]{
        auto* window=controller.activeWindow();
        check(window && window->isVisible(),"active window");
        if(mode()=="third"){
            check(window->objectName()=="NeuronLab","neuron-lab window");
            capture(window,"laboratory");record("PASS");qApp->quit();return;
        }
        if(mode()=="designer" || mode()=="config"){
            check(dynamic_cast<UGEngineControlWidget*>(window)!=nullptr,"designer");
            if(mode()=="config")check(app.GetProjectOpenFlag(),"legacy config");
            capture(window,"designer");record("PASS");qApp->quit();return;
        }
        check(window->objectName()=="structuralMain","training main");
        if(mode()=="studies"){studies(window,app);return;}
        auto* home=window->findChild<QWidget*>("trainingHome");
        if(mode()!="cli"){
            check(home && home->isVisible() && !app.GetProjectOpenFlag(),"empty home");
            capture(window,"home");
            if(mode()=="wizard"){
                QTimer::singleShot(150,qApp,[]{
                    auto* prompt=QApplication::activeModalWidget();
                    check(prompt && prompt->objectName()=="newExperiment","new project");
                    auto combos=prompt->findChildren<QComboBox*>();
                    combos[0]->setCurrentIndex(1);combos[1]->setCurrentIndex(1);
                    prompt->findChild<QSpinBox*>()->setValue(7);
                    capture(prompt,"wizard");
                    prompt->findChild<QDialogButtonBox*>()->button(QDialogButtonBox::Ok)->click();
                });
                window->findChild<QPushButton*>("createLearner")->click();
                auto* work=window->findChild<StructuralTrainingWorkspace*>();
                check(work && work->ready() && work->subject().componentClassName=="NNeuronTrainer","trainer");
                check(work->findChild<PatternDatasetWidget*>()->data().rows.front().seconds.size()==7,"input count");
                window->findChild<QAction*>("saveTraining")->trigger();
                check(QFileInfo::exists(QString::fromLocal8Bit(app.GetProjectPath().c_str())+"/training-settings.json"),"save settings");
                capture(window,"trainer");
            }
        }
        auto modal=new QTimer(qApp);
        QObject::connect(modal,&QTimer::timeout,qApp,[]{
            if(auto* box=qobject_cast<QMessageBox*>(QApplication::activeModalWidget())){
                record("modal "+box->text());
                if(box->button(QMessageBox::Cancel))box->button(QMessageBox::Cancel)->click();else box->reject();
            }
        });
        modal->start(100);
        if(mode()=="legacy"){
            const auto directory=path()+"/legacy";
            try{dynamic_cast<StructuralTrainingMainWindow*>(window)->openExperiment(directory);}
            catch(const std::exception& e){check(false,QString::fromUtf8(e.what()));}
            auto* work=window->findChild<StructuralTrainingWorkspace*>();
            check(work && work->ready() && !work->results().empty(),"legacy archive open");
            QFile original(directory+"/final/Interface.xml");
            check(original.open(QIODevice::ReadOnly) && original.readAll().trimmed()=="<Interface />","legacy unchanged");
        }
        if(mode()=="missing"){
            window->findChild<QPushButton*>("quickIris")->click();
            check(!app.GetProjectOpenFlag() && home->isVisible(),"missing template handled");
        }
        if(mode()=="roundtrip"){
            window->findChild<QPushButton*>("quickIris")->click();
            check(app.GetProjectOpenFlag(),"created");
        }
        if(mode()=="roundtrip" || mode()=="cli"){
            auto* work=window->findChild<StructuralTrainingWorkspace*>();
            check(work && work->ready() && work->isVisible(),"workspace");
            if(qEnvironmentVariableIsSet("PANEL_WIDTH")){
                panel_test::run(work,check,capture,false);
                record("PASS");qApp->quit();return;
            }
            capture(window,"work");
            if(mode()=="cli"){
                auto key=qEnvironmentVariable("SC_PROJECT");
                auto subject=work->subject();
                auto view=StructuralTrainingSession(subject.channelIndex,subject.componentLongName.toStdString()).inspect();
                check(view.kind==(key=="PCAReplay"?ModelKind::PCA:key.startsWith("MC")?ModelKind::Multiclass:ModelKind::Spike),key);
                if(key!="PCAReplay")check(view.config.learner==key.endsWith("Learner"),"backend");
                record(QString("neurons %1").arg(int(view.structures.size())));
                if(key.startsWith("MC"))check(view.structures.size()==13,"3/7/3");
                check(!view.structures.empty(),"model");
            }
            if(mode()=="roundtrip"){
                auto* editor=work->findChild<PatternDatasetWidget*>();
                editor->selectRows({0});
                auto* status=work->findChild<QLabel*>("trainingStatus");
                auto wait=[&](QString target){
                    QElapsedTimer timer;timer.start();
                    while(status->property("state").toString()!=target && timer.elapsed()<90000){
                        QTest::qWait(10);
                        if(status->property("state")=="error")break;
                    }
                    check(status->property("state").toString()==target,status->text());
                };
                auto click=[&](QString id){
                    auto* button=work->findChild<QPushButton*>(id);
                    check(button && button->isEnabled(),id);button->click();
                };
                for(int i=0;i<10;++i){click("step");wait("paused");}
                capture(window,"paused");
                StructuralTrainingSession session(0,"Subject");
                auto ticks=session.modelTick();auto graph=session.inspect().structures.at(0);
                auto* last=work->findChild<QPushButton*>("step");
                check(last && last->isVisible() && last->isEnabled(),"step available for keyboard focus");
                for(int n=0;n<10;++n){
                    last->setFocus();
                    controller.change("designer");QTest::qWait(60);
                    check(controller.activeWindow()!=window && !window->isVisible(),"designer active");
                    if(!n)capture(controller.activeWindow(),"scheme");
                    controller.change("structural-training");QTest::qWait(60);
                    check(window==controller.activeWindow() && work->isVisible() && work->busy(),"same training session");
                    check(window->focusWidget()==last,"focus restored to step");
                    int designers=0,trainers=0;
                    for(auto* top:QApplication::topLevelWidgets()){
                        if(dynamic_cast<UGEngineControlWidget*>(top))++designers;
                        if(top->objectName()=="structuralMain")++trainers;
                    }
                    check(designers==1 && trainers==1,"unique windows");
                    check(ticks==session.modelTick() && graph.sameGraph(session.inspect().structures.at(0)),"clock and graph");
                }
                click("pause");wait("complete");
                auto& result=work->results().back().result;
                check(result.history.size()==23 && result.effective==20 && result.seconds==15.341 &&
                    result.finalStructure.lengths==std::vector<int>{18,7,20,20,1} &&
                    result.finalStructure.synapses==std::vector<int>{3,2,4,4,1},"Iris baseline");
                check(result.responses.front().outputs[0].rises==Values{.3},"spike at 300ms");
                capture(window,"trained");
                window->close();check(window->isVisible(),"cancel close");
                window->findChild<QAction*>("saveTraining")->trigger();
                check(!result.id.empty() && !work->results().back().path.isEmpty(),"experiment saved");
                auto archive=work->results().back().path;
                auto id=result.id;
                QFile xml(archive+"/final/Interface.xml");
                check(xml.open(QIODevice::ReadOnly) && xml.readAll().trimmed()=="<Interfaces />","archive interface");
                xml.close();
                try{dynamic_cast<StructuralTrainingMainWindow*>(window)->openExperiment(archive);}
                catch(const std::exception& e){check(false,QString::fromUtf8(e.what()));}
                work=window->findChild<StructuralTrainingWorkspace*>();
                check(work && work->ready() && !work->results().empty() && work->results().back().result.id==id,"archive restored");
                status=work->findChild<QLabel*>("trainingStatus");
                controller.change("designer");session.applyThreshold(.012,.012);
                controller.change("structural-training");
                check(status->property("state")=="changed" && !work->busy() && !work->results().empty(),"changed model");
                controller.change("designer");
                app.CloseProject();
                controller.change("structural-training");
                check(home->isVisible() && !work->ready(),"detached on close");
            }
        }
        record("PASS");qApp->quit();
    });
}
}

#pragma once
#include <QTest>
#include <QCryptographicHash>
#include <QDirIterator>
#include <QDialogButtonBox>
#include <QSaveFile>
#include "UModernDiagramNodeItem.h"
#include "../../../Rdk/Deploy/Include/rdk_cpp_init.h"
#include "UiDensity.h"
#include "UGuiShellController.h"
#include "GUI/Qt/NeuronLab/NeuronLabWorkspace.h"
#include "ComponentNames.h"
#ifdef NMSDK_GUI_PRESENCE
#include "Fig5LabChecks.h"
#include "LabPracticeChecks.h"
#include "SeriesPracticeChecks.h"
#include "LabHelpChecks.h"
#endif
#ifdef Q_OS_WIN
#include <qt_windows.h>
#include <QWinEventNotifier>
#endif
namespace lab_test {
using namespace NMSDK::lab;
inline void log(QString s){
    QFile f(home()+"/tests.log");f.open(QIODevice::WriteOnly|QIODevice::Append);f.write(s.toUtf8()+"\n");
}
inline void ensure(bool ok,QString info){log((ok?"OK ":"FAIL ")+info);if(!ok)std::_Exit(42);}
#ifdef NMSDK_GUI_PRESENCE
// Keep pumping Qt while the independent HTTP observer inspects the same
// child, switches the dispatcher off and starts a separate queue worker.
inline void portalSession(scenarios::ScenarioController& controller,NeuronLabMainWindow& main,
                          NeuronLabWorkspace& w,bool control){
    const auto steps=home()+"/portal/";
    ensure(QFile::exists(steps+"fixture.flag") && qApp->platformName()=="offscreen","private fixture");
    auto wait=[&](const QString& name,std::function<bool()> done){
        QElapsedTimer timer;
        timer.start();
        while(!done() && timer.elapsed()<120000)QTest::qWait(15);
        ensure(done(),name);
    };
    auto gate=[&](const QString& name){
        wait(name,[&]{return QFile::exists(steps+name);});
    };
    auto publish=[&](const QString& name){
        const auto snapshot=w.portalState();
        ensure(snapshot==main.portalState(),"window and workspace agree "+name);
        const auto child=w.process ? QString::number(w.process->processId()) : QString();
        const QJsonObject data{{"lab",snapshot},{"parent",QString::number(qApp->applicationPid())},
            {"child",child},{"ticks",w.record.count()},{"visible",main.isVisible()},
            {"directory",w.directory.isEmpty()?QString():QFileInfo(w.directory).fileName()}};
        const auto bytes=QJsonDocument(data).toJson(QJsonDocument::Compact);
        QSaveFile file(steps+name+".json");
        ensure(file.open(QIODevice::WriteOnly) && file.write(bytes)==bytes.size() && file.commit(),name);
    };
    auto switchTo=[&](const QString& target){
        auto* action=controller.activeWindow()->findChild<QAction*>("switch-"+target);
        ensure(action && action->isEnabled(),"available switch to "+target);
        action->trigger();
        wait("switched to "+target,[&]{
            return !controller.isSwitching() && controller.activeWindow() && controller.activeWindow()->isVisible()
                && (controller.activeWindow()==&main)==(target=="neuron-lab")
                && main.isVisible()==(target=="neuron-lab");
        });
    };

    if(qEnvironmentVariable("LAB_MODE")=="exit-read"){
        // A fresh profile has no recording, selected card or running process.
        // exercise openFile itself, not just a JSON decoder in the observer.
        ensure(!w.process && !w.record.count(),"empty reader");
        publish("00-ready");
        gate("01-open");
        const QString root=home()+"/stopped/";
        const auto meta=json(root+"experiment.json");
        w.openFile(root+"experiment.json");
        const auto bytes=[](const Trace& trace){
            return QByteArray(reinterpret_cast<const char*>(trace.data.constData()),int(trace.data.size()*8));
        };
        ensure(!w.process && w.portalState()["run"].isNull() && w.model.hz==8000 &&
               QFileInfo(w.model.file)==QFileInfo(root+"model/project.ini"),"saved model without a worker");
        ensure(w.record.count()==1 && w.record.names.size()==30 && w.record.hz==8000 &&
               w.record.id==meta["runId"].toString() && bytes(w.record)==load(root+"trace.bin"),
               "restored all 30 fields of the stopped run");
        ensure(w.reference.count()==3200 && w.reference.names.size()==9 && w.reference.hz==8000 &&
               w.reference.id==meta["referenceId"].toString() && bytes(w.reference)==load(root+"reference.bin"),
               "restored complete reference separately");
        publish("01-opened");
        gate("02-exit");
        log("DONE exit-read");
        qApp->quit();
        return;
    }
    w.duration->setValue(400);
    w.speed->setCurrentIndex(0);
    ensure(w.model.hz==8000 && w.reference.count()==3200 && w.duration->value()==400 &&
           main.isVisible() && !w.process && !w.record.count() && w.series.index==-1,"idle Fig5");
    publish("00-ready");
    if(qEnvironmentVariable("LAB_MODE")=="help"){
        gate("01-help");
        labHelpChecks(main,w,steps,ensure,wait);
        publish("01-checked");
        gate("02-exit");
        log("DONE help");
        qApp->quit();
        return;
    }
    if(qEnvironmentVariable("LAB_MODE")=="exit-series"){
        // Place the boundary between the final LAB DATA and QProcess::finished
        // inside the question. This is a timing fixture, not a user gesture.
        gate("01-series");
        w.view->setCurrentIndex(3);
        auto& series=w.series;
        series.y->setCurrentIndex(0);
        series.x->setCurrentText("PGenerator.Delay");
        series.xs->setText(".002 .003");
        series.metric->setCurrentIndex(0);
        w.duration->setValue(6);
        w.cmp.left->setValue(0);
        w.cmp.right->setValue(6);
        w.startSeries();
        w.single=true;
        wait("series paused on first sample",[&]{return w.process && w.paused && !w.busy;});
        ensure(w.record.count()==1 && series.index==0 && series.plan["points"].toArray().size()==2,
               "two point series");
        auto* child=w.process;
        const QString root=series.folder;
        QTimer::singleShot(0,&main,[&]{
            auto* dialog=QApplication::activeModalWidget();
            ensure(dialog && dialog->objectName()=="labExitQuestion","confirm exit from visible laboratory");
            auto* controls=dialog->findChild<QDialogButtonBox*>();
            ensure(controls && controls->button(QDialogButtonBox::Yes),"series question");
            w.packet=256;
            w.launch();
            QElapsedTimer waitForBlock;waitForBlock.start();
            while(w.process==child && w.busy && waitForBlock.elapsed()<5000)child->waitForReadyRead(100);
            ensure(w.process==child && w.record.count()==48 && !w.requestedStop &&
                   w.portalState()["run"].toObject()["phase"]=="stopping","last series block in flight");
            controls->button(QDialogButtonBox::Yes)->click();
        });
        ensure(controller.canExit() && !w.process && series.index<0 && !controller.isSwitching(),
               "no successor after confirmation");
        const auto manifest=root+"/experiment.json";
        const auto points=[&]{return json(manifest)["series"].toObject()["points"].toArray();};
        const auto first=points().first().toObject();
        ensure(first["done"].toBool() && first["samples"].toInt()==48 && !points().last().toObject()["done"].toBool(),
               "only completed point committed");
        const auto path=root+"/"+first["folder"].toString()+"/trace.bin";
        const auto original=load(path);
        ensure(!original.isEmpty(),"first trace saved");
        // Exercise Continue on the actual manifest. No application shutdown
        // was requested by this fixture, only the complete exit review.
        w.openFile(manifest);
        w.runPoint();
        ensure(w.process && series.index==1,"resume second point");
        wait("second point finished",[&]{return !w.process;});
        const auto last=points().last().toObject();
        ensure(first==points().first().toObject() && original==load(path) && last["done"].toBool() &&
               last["samples"].toInt()==48 && last["runId"]!=first["runId"],"both points retained");
        publish("01-resumed");
        gate("02-exit");
        log("DONE exit-series");
        qApp->quit();
        return;
    }
    QString previous;
    for(int index=0;index<2;++index){
        gate(index ? (control ? "11-step" : "07-step") : "01-step");
        ensure(w.step->isEnabled(),"step enabled");
        QTest::mouseClick(w.step,Qt::LeftButton);
        wait("step acknowledged",[&]{return !w.process || (w.paused && !w.busy);});
        auto* worker=w.process;
        ensure(worker && worker->state()==QProcess::Running && worker->processId()>0 &&
               worker->arguments().contains("--neuron-lab") && w.record.count()==1 &&
               w.record.hz==8000 && w.directory!=previous,"new laboratory console at tick one");
        const auto pid=worker->processId();
        const auto directory=w.directory;
        const auto paused=w.portalState();
        const auto first=load(directory+"/trace.bin");
        ensure(first.size()==8*w.record.names.size(),"one flushed sample");
        previous=directory;
        int exitCode=-1;
        QObject observer;
        QObject::connect(worker,qOverload<int,QProcess::ExitStatus>(&QProcess::finished),&observer,
                         [&](int code,QProcess::ExitStatus state){
            exitCode=state==QProcess::NormalExit ? code : -1;
        });
        auto held=[&](const QString& name){
            ensure(w.process==worker && worker->state()==QProcess::Running && worker->processId()==pid &&
                   w.paused && !w.busy && !w.requestedStop && w.record.count()==1 && w.directory==directory &&
                   w.portalState()==paused && load(directory+"/trace.bin")==first,"same paused worker "+name);
            publish(name);
        };
        if(!index && qEnvironmentVariable("LAB_MODE")=="exit"){
            held("01-paused");
            gate("02-hide");
            switchTo("designer");
            held("02-hidden");
            auto* host=dynamic_cast<UGEngineControlWidget*>(controller.activeWindow());
            ensure(host && host->isVisible() && !main.isVisible() && host->shellController(),
                   "visible Designer and hidden lab");
            auto* action=host->findChild<QAction*>("actionExit");
            ensure(action && action->isEnabled(),"Designer Exit action");
            const bool blocked=QFileInfo(steps+"fault.flag").isFile();
            auto attempt=[&](QDialogButtonBox::StandardButton answer,bool warning){
                int questions=0,warnings=0;
                QTimer timer;
                QObject::connect(&timer,&QTimer::timeout,&main,[&]{
                    auto* modal=QApplication::activeModalWidget();
                    if(!modal || !modal->isVisible())return;
                    auto* box=qobject_cast<QDialog*>(modal);
                    ensure(box && box->parentWidget()==host && host->isVisible() && controller.isSwitching(),
                           "modal belongs to visible Designer during exit");
                    auto* controls=box->findChild<QDialogButtonBox*>();
                    bool plain=false;
                    for(auto* label:box->findChildren<QLabel*>())
                        if(label->isVisible() && !label->text().isEmpty() && label->textFormat()==Qt::PlainText)
                            plain=true;
                    ensure(controls && plain,"plain text and standard buttons");
                    auto choice=answer;
                    if(box->objectName()=="labExitQuestion"){
                        auto* no=controls->button(QDialogButtonBox::No);
                        ensure(++questions==1 && answer!=QDialogButtonBox::NoButton && no && no->isDefault() &&
                               controls->button(QDialogButtonBox::Yes),
                               "stop question defaults to No");
                        if(answer==QDialogButtonBox::No){
                            timer.stop();
                            held("03-question");
                            gate("03-no");
                            timer.start();
                        }
                    }else{
                        ensure(box->objectName()=="labExitWarning" && warning &&
                               questions==int(answer!=QDialogButtonBox::NoButton) &&
                               ++warnings==1,"storage warning");
                        choice=QDialogButtonBox::Ok;
                    }
                    auto* button=controls->button(choice);
                    ensure(button && button->isVisible() && button->isEnabled(),"answer visible dialog");
                    button->click();
                });
                timer.start(25);
                action->trigger();
                timer.stop();
                ensure(questions==int(answer!=QDialogButtonBox::NoButton) && warnings==int(warning),
                       "expected exit dialogs");
            };
            gate("03-ask");
            attempt(QDialogButtonBox::No,false);
            QTest::qWait(150);
            ensure(!controller.isSwitching() && !host->shellController()->isExiting() &&
                   host->isVisible() && !main.isVisible(),"declined exit retained both windows");
            held("03-declined");
            gate("04-yes");
            attempt(QDialogButtonBox::Yes,blocked);
            ensure(!w.process && exitCode==0 && w.directory==directory && w.record.count()==1 &&
                   load(directory+"/trace.bin")==first,"normal stop preserved acknowledged sample");
            if(blocked){
                QTest::qWait(150);
                ensure(!controller.isSwitching() && !host->shellController()->isExiting() &&
                       host->isVisible() && !main.isVisible() && QFileInfo(directory+"/experiment.json").isDir(),
                       "failed archive blocks application exit");
                publish("04-blocked");
                gate("04-conflict");
                attempt(QDialogButtonBox::NoButton,true);
                ensure(!controller.isSwitching() && !host->shellController()->isExiting() && !w.process &&
                       !QFileInfo::exists(directory+"/experiment.json"),"changed trace blocks archive retry");
                publish("04-conflict");
                gate("05-retry");
                attempt(QDialogButtonBox::NoButton,false);
            }
            ensure(host->shellController()->isExiting() && !w.process &&
                   QFileInfo(directory+"/experiment.json").isFile(),"archive before application exit");
            publish("05-exit");
            log("DONE exit");
            return;
        }
        if(control && !index){
            // Only native gestures belong here. The other actions must reach
            // this very QProcess through the portal, including after a switch.
            auto sameWorker=[&]{
                return w.process==worker && worker->state()==QProcess::Running &&
                    worker->processId()==pid && !w.requestedStop && w.directory==directory;
            };
            auto pausedAt=[&](const QString& name,int count){
                wait("paused "+name,[&]{return !w.process || (w.paused && !w.busy);});
                ensure(sameWorker() && w.record.count()==count && w.step->isEnabled() &&
                       load(directory+"/trace.bin").size()==count*first.size(),"same console "+name);
                publish(name);
            };
            held("01-paused");
            gate("02-web-step");
            pausedAt("02-stepped",2);
            gate("03-play");
            ensure(w.play->isEnabled() && sameWorker() && w.record.count()==2,"resume after web step");
            w.speed->setCurrentIndex(3); // 0.01x, enough time for a real browser to pause.
            QTest::mouseClick(w.play,Qt::LeftButton);
            wait("native progress",[&]{return !w.process || w.record.count()>2;});
            ensure(sameWorker() && !w.paused && w.pause->isEnabled(),"native playback");
            publish("03-running");
            gate("04-web-pause");
            wait("paused by portal",[&]{return !w.process || (w.paused && !w.busy);});
            const int tick=w.record.count();
            ensure(tick>2 && tick<3199,"pause before completion");
            pausedAt("04-paused",tick);
            gate("05-step");
            ensure(sameWorker() && w.record.count()==tick && w.step->isEnabled(),"manual step after web pause");
            QTest::mouseClick(w.step,Qt::LeftButton);
            pausedAt("05-manual",tick+1);
            const auto stable=load(directory+"/trace.bin");
            gate("06-hide");
            switchTo("designer");
            pausedAt("06-hidden",tick+1);
            for(const auto* phase:{"07-offline","08-online"}){
                gate(phase);
                pausedAt(phase,tick+1);
            }
            gate("09-show");
            switchTo("neuron-lab");
            w.speed->setCurrentIndex(0);
            pausedAt("09-returned",tick+1);
            ensure(stable==load(directory+"/trace.bin"),"unchanged paused trace");
        }else if(control){
            held("11-paused");
        }else if(!index){
            held("01-paused");
            gate("02-hide");
            switchTo("designer");
            held("02-hidden");
            for(const auto* phase:{"03-offline","04-online"}){
                gate(phase);
                held(phase);
            }
            gate("05-show");
            switchTo("neuron-lab");
            held("05-returned");
            gate("06-resume");
        }else{
            held("07-paused");
            gate("08-cancel");
        }
        if(control){
            gate(index ? "12-web-cancel" : "10-web-resume");
        }else{
            auto* button=index ? w.stop : w.play;
            ensure(button->isEnabled() && w.process==worker && worker->processId()==pid,"same console before action");
            QTest::mouseClick(button,Qt::LeftButton);
        }
        wait("worker finished",[&]{return !w.process;});
        const auto bytes=QByteArray::fromRawData(reinterpret_cast<const char*>(w.record.data.constData()),
                                                 int(w.record.data.size()*8));
        ensure(exitCode==0 && w.directory==directory && w.record.count()==(index ? 1 : 3200) &&
               QFile::exists(directory+"/experiment.json") && bytes.startsWith(first) &&
               load(directory+"/trace.bin")==bytes,"normal exit and exact laboratory archive");
        if(control)publish(index ? "12-cancelled" : "10-completed");
        else publish(index ? "08-cancelled" : "06-completed");
    }
    gate(control ? "13-exit" : "09-exit");
    log(control ? "DONE control" : "DONE portal");
    qApp->quit();
}
#endif
// Time the OS exit, the Qt state transition and the end of archiving separately.
// A signalled handle may be observed later than the kernel exit timestamp.
// This observer never pumps QProcess itself.
inline QString checkStepStop(NeuronLabWorkspace& w,const QString& key,bool deferExit){
    QElapsedTimer clock;
    qint64 exitMs=-1,notifiedMs=-1,savedMs=-1,pendingMs=-1,maxGapMs=0;
    int result=-1;
    QObject observer;
    auto* worker=w.process;
    QObject::connect(worker,&QProcess::stateChanged,&observer,[&](QProcess::ProcessState state){
        if(state==QProcess::NotRunning)notifiedMs=clock.elapsed();
    });
    QObject::connect(worker,qOverload<int,QProcess::ExitStatus>(&QProcess::finished),&observer,
        [&](int code,QProcess::ExitStatus state){
            result=state==QProcess::NormalExit?code:-1;
            savedMs=clock.elapsed(); // registered after the workspace's direct connection
        });
#ifdef Q_OS_WIN
    QPointer<QWinEventNotifier> notifier;
    if(deferExit){
        // Qt 5 on Windows uses this notifier for child termination. Keep the
        // pipes, timers, event loop and real worker untouched during the test.
        auto events=worker->findChildren<QWinEventNotifier*>(QString(),Qt::FindDirectChildrenOnly);
        if(events.size()!=1||!events.first()->isEnabled())return "no unique active process notifier";
        notifier=events.first();
        notifier->setEnabled(false);
    }
    HANDLE child=OpenProcess(PROCESS_QUERY_LIMITED_INFORMATION|SYNCHRONIZE,FALSE,DWORD(worker->processId()));
    FILETIME started;
    GetSystemTimeAsFileTime(&started);
#else
    if(deferExit)return "requires Windows";
#endif
    clock.start();
    QTest::mouseClick(w.stop,Qt::LeftButton);
    while(w.process&&clock.elapsed()<15000){
        const auto begin=clock.elapsed();
#ifdef Q_OS_WIN
        if(child&&pendingMs<0&&WaitForSingleObject(child,0)==WAIT_OBJECT_0)pendingMs=begin;
#endif
        QTest::qWait(15);
        maxGapMs=qMax(maxGapMs,clock.elapsed()-begin);
    }
#ifdef Q_OS_WIN
    if(child){
        FILETIME created,ended,kernel,user;
        if(GetProcessTimes(child,&created,&ended,&kernel,&user)&&ended.dwHighDateTime){
            auto ticks=[](FILETIME f){return (qint64(f.dwHighDateTime)<<32)+f.dwLowDateTime;};
            exitMs=(ticks(ended)-ticks(started))/10000;
        }
        CloseHandle(child);
    }
    if(w.process&&notifier)notifier->setEnabled(true); // allow normal cleanup on failure
#endif
    log(QString("STOP_MS %1 exit=%2 notified=%3 saved=%4 code=%5 deferred=%6 pending=%7 maxGap=%8")
        .arg(key).arg(exitMs).arg(notifiedMs).arg(savedMs).arg(result).arg(int(deferExit))
        .arg(pendingMs).arg(maxGapMs));
    if(w.process||savedMs>15000)return "stop timeout";
    if(result!=0||notifiedMs<0||savedMs<notifiedMs)return "abnormal stop";
    if(w.record.count()!=1||!QFile::exists(w.directory+"/experiment.json")||
       load(w.directory+"/trace.bin")!=QByteArray::fromRawData(
           reinterpret_cast<const char*>(w.record.data.constData()),int(w.record.data.size()*8)))
        return "missing or changed single-step archive";
    return {};
}
inline void after(scenarios::ScenarioController& controller){
    QTimer::singleShot(0,qApp,[&controller]{
        try{
            NeuronLabMainWindow* main=nullptr;
            for(auto top:qApp->topLevelWidgets())if(auto w=dynamic_cast<NeuronLabMainWindow*>(top))main=w;
            ensure(main&&controller.registry.factories.count("neuron-lab"),"scenario");
            auto& w=*static_cast<NeuronLabWorkspace*>(main->centralWidget());
            auto mode=qEnvironmentVariable("LAB_MODE","smoke");
            if(mode=="handoff"){
                using namespace RDK;
                auto card=w.findCard("Fig5");Project original;
                original.open(assets()+"/../SpikeSamples/NM-Neurons/"+card["path"].toString());
                auto source=original.publish(home()+"/original");
                auto path=home()+"/original/Model_00.xml";
                auto raw=load(path);
                ensure(controller.start("designer",source,false,false),"designer");
                auto menu=controller.activeWindow()->findChild<QAction*>("neuronLabCopy");
                ensure(menu,"handoff action");
                auto buffer=[](){return QByteArray(MModel_SaveComponent(0,"",ptPubParameter|ptPubSysParameter));};
                auto before=buffer();ensure(!before.isEmpty(),"loaded");
                {auto model=RDK::GetModelLock<RDK::UNet>(0);
                if(model){
                    auto generator=model->GetComponent("PGenerator");
                    if(generator){auto v=generator->AccessPropertyData<double>("Delay");if(v)*v=.123;}
                }
                }
                before=buffer();ensure(before.contains("0.123"),"dirty generator");
                menu->trigger();
                ensure(controller.activeWindow()==main&&w.model.get("PGenerator.Delay").toDouble()==.123,"copied unsaved parameters");
                auto pos=w.diagram->canvas->positions();pos["PGenerator"]+=QPointF(3,2);
                w.diagram->edit(pos);ensure(buffer()==before,"layout leaves designer alone");
                w.change([](Project& p){p.set("PGenerator.Delay","0.03");});
                ensure(controller.start("designer",{},false,false),"return");
                ensure(buffer()==before && load(path)==raw,"designer unchanged");
                log("DONE");std::_Exit(0);
            }
            auto pick=[&](QString key){
                auto obj=w.findCard(key);Project p;p.open(assets()+"/../SpikeSamples/NM-Neurons/"+obj["path"].toString());w.attach(p,obj);
                w.view->setCurrentIndex(0);w.layoutView();
            };
            QVector<QRect> initialButtons;
            auto stable=[&]{
                QApplication::processEvents();QVector<QRect> boxes;
                for(auto b:{w.play,w.pause,w.step,w.stop,w.back,w.reset,w.saveButton}){
                    ensure(b->isVisible(),"visible "+b->text());boxes<<b->geometry();
                }
                if(initialButtons.isEmpty())initialButtons=boxes;
                else {
                    for(int i=0;i<boxes.size();++i)if(initialButtons[i]!=boxes[i]){
                        auto rect=[](QRect r){return QString("%1,%2 %3x%4").arg(r.x()).arg(r.y()).arg(r.width()).arg(r.height());};
                        log(QString("COMMAND %1 %2 -> %3").arg(i).arg(rect(initialButtons[i]),rect(boxes[i])));
                    }
                    ensure(initialButtons==boxes,"stable toolbar");
                }
            };
            auto shot=[&](QString id){
                QTest::qWait(70);
                for(auto b:w.findChildren<QPushButton*>())if(b->isVisible() && b->width()<b->fontMetrics().horizontalAdvance(b->text())+12)
                    log("CLIP "+id+" "+b->text());
                if(auto report=w.findChild<QToolButton*>("exportMenu");report && report->isVisible()){
                    auto visible=report->visibleRegion().boundingRect();
                    ensure(visible.width()>=report->width()-2 && visible.height()>=report->height()-2,
                           "report menu inside toolbar: "+id);
                }
                ensure(main->grab().save(home()+"/"+id+".png"),id);
            };
            auto wait=[&](std::function<bool()> done){
                QElapsedTimer clock;clock.start();
                while(!done()&&clock.elapsed()<120000)QTest::qWait(12);
                ensure(done(),"wait "+w.status->text().right(180));
            };
            auto run=[&]{w.launch();wait([&]{return !w.process;});ensure(w.record.count()>0,"ticks "+QString::number(w.record.count())+" "+w.status->text().right(220));};
            if(qEnvironmentVariableIsSet("LAB_DARK")){
                UStyleManager::instance()->switchTheme("Modern Dark",qApp);
                QPalette pal;pal.setColor(QPalette::Base,QColor("#1c2936"));pal.setColor(QPalette::Window,QColor("#253240"));
                pal.setColor(QPalette::Button,QColor("#364352"));pal.setColor(QPalette::AlternateBase,QColor("#2e3948"));
                for(auto role:{QPalette::Text,QPalette::ButtonText,QPalette::WindowText})pal.setColor(role,QColor("#f5f7f9"));qApp->setPalette(pal);
            }
            if(qEnvironmentVariableIsSet("LAB_COMPACT"))NMSDK::Gui::UiDensityController::instance()->setMode(NMSDK::Gui::UiDensity::Compact);
            else NMSDK::Gui::UiDensityController::instance()->setMode(NMSDK::Gui::UiDensity::Normal);
            if(qEnvironmentVariableIsSet("LAB_FONT")){auto f=qApp->font();f.setPointSize(13);qApp->setFont(f);}
            main->showNormal();main->resize(qEnvironmentVariableIntValue("LAB_WIDTH"),qEnvironmentVariableIntValue("LAB_HEIGHT"));
#ifdef NMSDK_GUI_PRESENCE
            if(mode=="course-series"){
                seriesPracticeChecks(*main,w);
                log("DONE "+mode);
                main->close();
                return;
            }
            if(mode=="course-lab"){
                labPracticeChecks(*main,w);
                log("DONE "+mode);
                main->close();
                return;
            }
            if(mode=="fig5-measure" || mode=="fig5-read"){
                fig5LabChecks(*main,w,mode=="fig5-read");
                log("DONE "+mode);
                main->close();
                return;
            }
            if(mode=="help" || mode=="portal" || mode=="control" || mode=="exit" || mode=="exit-read" || mode=="exit-series"){
                if(mode!="exit-read")pick("Fig5");
                portalSession(controller,*main,w,mode=="control");
                return;
            }
#endif
            if(mode=="names"){
                checkPalette();
                checkOdeProfiles(w);
                log("PASS names");
                std::_Exit(0);
            }
            ensure(w.catalog.list->count()==6,"6 publications");
            int lastYear=9999;
            for(int i=0;i<w.catalog.list->count();++i){
                auto year=w.catalog.list->item(i)->data(Qt::UserRole).toMap()["year"].toInt();
                ensure(year>0 && year<=lastYear,"descending publication years");
                lastYear=year;
            }
            if(mode=="opening"||mode=="openAll"){
                auto& cat=w.catalog;
                auto& d=*w.diagram;
                auto opened=[&](QString key){
                    QTest::qWait(35);
                    ensure(w.card["name"].toString()==key && w.tabs->currentIndex()==2 &&
                           w.article.text->isVisible() && w.article.text->toPlainText().size()>90 &&
                           w.panelButton->isChecked() && w.diagramButton->isChecked() &&
                           w.view->currentIndex()==5 && w.previousView==4 &&
                           d.canvas->isVisible() && !d.canvas->nodes.isEmpty() && d.level.isEmpty() &&
                           d.withPlot->isChecked() && w.plot->isVisible() && w.signalsBar->isVisible() &&
                           w.reference.count()>0 && w.channel()>=2 && !w.process && !w.changed,
                           "start "+key);
                    ensure(w.tabs->width()>=245 && d.canvas->height()>=80 && w.plot->height()>=95 &&
                           w.tabs->mapToGlobal(QPoint()).x()<d.mapToGlobal(QPoint()).x() &&
                           w.plot->mapToGlobal(QPoint()).y()>=d.mapToGlobal(QPoint()).y()+d.height(),
                           "layout "+key);
                    ensure(w.article.lesson->isVisible()==(w.article.lesson->count()>0),"topic selector "+key);
                    const auto visible=d.canvas->mapToScene(d.canvas->viewport()->rect()).boundingRect();
                    bool complete=true;
                    for(auto n:d.canvas->nodes)complete &= visible.contains(n->sceneBoundingRect());
                    ensure(complete,"all blocks visible "+key);
                };
                w.prefs.setValue("view",5);
                w.prefs.setValue("diagramTab",0);w.prefs.setValue("diagramPanel",false);
                w.prefs.remove("diagramSplit");
                d.withPlot->setChecked(false);
                if(mode=="openAll"){
                    cat.kind->setCurrentIndex(2);
                    ensure(cat.configs->rowCount()>=45 && cat.configs->rowCount()<68,"filtered key lab configurations");
                    if(cat.showAllVariants)cat.showAllVariants->setChecked(true);
                    ensure(cat.configs->rowCount()==68,"68 configurations");
                    for(int i=0;i<cat.configs->rowCount();++i){
                        cat.configs->setCurrentCell(i,1);
                        auto key=cat.configs->item(i,2)->text();
                        w.openEntry();opened(key);
                        if(key=="CableNeuronMulti_Diameters")shot("description");
                        w.showHome();
                    }
                }else{
                    cat.kind->setCurrentIndex(1);cat.search->setText("N05Return");
                    ensure(cat.variant->currentData()=="N05Return","selected topic");
                    QTest::mouseClick(cat.explore,Qt::LeftButton);opened("N05Return");
                    ensure(w.article.lesson->currentData()=="108"&&w.cmp.left->value()==150&&w.cmp.right->value()==1000,"article interval");
                    log(QString("HEIGHTS %1 %2 %3").arg(d.canvas->height()).arg(w.plot->height()).arg(w.plot->fontMetrics().height()));
                    shot("return");
                    const int screen=qEnvironmentVariableIntValue("LAB_JOB");
                    if(screen==0||screen==1||screen==8)
                        ensure(w.plot->laneCapacity()>=3 && w.cmp.signal->currentText()=="Motor.Signal" &&
                               w.reference.col("NMotor.LTZone.Output")>=2 && w.cmp.input->currentText()=="PGenerator.Output",
                               "outputs and input fit");
                    d.canvas->zoom(1.25);
                    auto zoom=d.canvas->transform().m11();
                    QTest::mouseClick(w.diagramButton,Qt::LeftButton);
                    ensure(w.view->currentIndex()==4&&w.tabs->currentIndex()==2,"back to article");
                    QTest::mouseClick(w.diagramButton,Qt::LeftButton);
                    QTest::qWait(50);
                    ensure(qAbs(d.canvas->transform().m11()-zoom)<.001,"manual zoom retained");
                    w.article.text->anchorClicked(QUrl("lab:N05Edges"));opened("N05Edges");
                    ensure(w.article.lesson->currentData()=="108","related article");
                    w.showPanel(false);d.withPlot->click();w.showHome();
                    cat.search->clear();cat.kind->setCurrentIndex(0);
                    cat.list->setCurrentRow(0);cat.experiments->setCurrentCell(1,1);cat.variant->setCurrentIndex(2);
                    QTest::mouseClick(cat.explore,Qt::LeftButton);opened("Fig6_S3");
                    ensure(w.article.lesson->currentData()=="106","specific publication");
                    d.withPlot->click();
                    w.archive(home()+"/manual");w.showHome();
                    cat.kind->setCurrentIndex(2);cat.search->setText("N02Six");
                    QTest::mouseClick(cat.favourite,Qt::LeftButton);
                    cat.kind->setCurrentIndex(3);QTest::mouseClick(cat.explore,Qt::LeftButton);
                    opened("N02Six");w.showHome();
                    QTest::mouseClick(cat.favourite,Qt::LeftButton);
                    w.openFile(home()+"/manual/experiment.json");
                    ensure(!d.withPlot->isChecked()&&!w.plot->isVisible(),"archive keeps plot off");
                    w.showHome();
                    w.openFile(assets()+"/../SpikeSamples/NM-Neurons/"+w.findCard("Fig5")["path"].toString());
                    opened("Fig5");
                    shot("fig5");
                }
                log("DONE");std::_Exit(0);
            }
            if(mode=="diagram"||mode=="levels"||mode=="layoutEdit"||mode=="hierarchy"||mode=="switches"){
                auto& d=*w.diagram;
                auto& canvas=*d.canvas;
                auto show=[&](QString key){
                    pick(key);w.view->setCurrentIndex(5);QTest::qWait(65);
                    log(QString("VIEW %1 area %2x%3 canvas %4x%5 nodes %6").arg(key).arg(w.width()).arg(w.height()).arg(canvas.width()).arg(canvas.height()).arg(canvas.nodes.size()));
                    if(canvas.height()<=95)shot("short-canvas");
                    ensure(canvas.isVisible() && !canvas.nodes.isEmpty() && canvas.height()>95,"canvas "+key);
                };
                if(mode=="switches"){
                    int failures=0;
                    auto check=[&](bool ok,QString info){
                        log((ok?"OK ":"FAIL ")+info);
                        if(!ok)++failures;
                    };
                    auto rect=[](QWidget* a){return QRect(a->mapToGlobal(QPoint()),a->size());};
                    auto click=[&](QAbstractButton* a,QString what){
                        auto start=rect(a);
                        auto wasChecked=a->isChecked();
                        auto p=a->rect().center();
                        if(qobject_cast<QCheckBox*>(a))p.setX(7);
                        QTest::mouseClick(a,Qt::LeftButton,Qt::NoModifier,p);
                        QTest::qWait(35);
                        auto end=rect(a);
                        if(a->isCheckable())check(a->isChecked()!=wasChecked,what+" changed state");
                        check(a->isVisible() && start==end,what+QString(" %1,%2 -> %3,%4")
                            .arg(start.x()).arg(start.y()).arg(end.x()).arg(end.y()));
                    };
                    auto bar=[&]{
                        QVector<QRect> row{rect(w.diagramButton),rect(w.view),rect(d.path),rect(d.canvas)};
                        row.last().setHeight(0);
                        for(auto a:d.findChildren<QToolButton*>(QString(),Qt::FindDirectChildrenOnly))
                            if(a->isVisible())row<<rect(a);
                        return row;
                    };
                    pick("Fig5");
                    w.view->setCurrentIndex(4);
                    w.showPanel(true);w.tabs->setCurrentIndex(2);
                    if(d.withPlot->isChecked())d.withPlot->setChecked(false);
                    QTest::qWait(60);
                    auto panel=w.findChild<QPushButton*>("togglePanel");
                    bool wide=w.width()>=850;
                    if(!wide)w.showPanel(false);
                    QTest::qWait(40);
                    w.cmp.left->setValue(17.5);w.cmp.right->setValue(211);
                    shot("article");
                    if(wide&&w.tabs->width()>=390){
                        auto tabs=w.tabs->tabBar();
                        check(tabs->tabRect(0).left()>=0&&tabs->tabRect(tabs->count()-1).right()<w.tabs->width(),"five tabs fit");
                    }
                    click(w.diagramButton,"diagram on");
                    check(w.tabs->currentIndex()==2 && w.tabs->isVisible()==wide,"article retained on entry");
                    if(wide)w.showPanel(true);
                    w.tabs->setCurrentIndex(2);
                    QTest::qWait(40);
                    auto before=bar();
                    shot("plain");
                    check(d.layout->width()>=d.layout->fontMetrics().horizontalAdvance(d.layout->text())+22,"diagram menu spacing");
                    click(d.withPlot,"plot on");
                    check(bar()==before,"same diagram toolbar and canvas origin");
                    check(w.tabs->currentIndex()==2&&w.tabs->isVisible()==wide,"article retained with plot");
                    check(w.plot->isVisible()&&w.signalsBar->isVisible()&&
                        rect(w.signalsBar).top()>rect(w.plot).bottom(),"controls below plot");
                    check(w.plot->height()>=95 && d.canvas->height()>=65,"usable split");
                    shot("graph");
                    click(w.cmp.overlay,"reference");click(w.cmp.difference,"delta");
                    click(d.withPlot,"plot off");
                    check(!w.plot->isVisible()&&!w.signalsBar->isVisible()&&bar()==before,"return to diagram");
                    click(d.withPlot,"plot again");click(d.withPlot,"hide again");
                    w.tabs->setCurrentIndex(1);
                    click(w.diagramButton,"diagram off");
                    check(w.tabs->currentIndex()==1 && w.tabs->isVisible()==wide,"manual tab retained on return");
                    check(w.cmp.left->value()==17.5&&w.cmp.right->value()==211,"measurement interval retained");
                    check(panel!=nullptr,"panel accessible");
                    if(panel){
                        bool shown=w.tabs->isVisible();
                        click(panel,"panel switch");
                        check(w.tabs->isVisible()!=shown && panel->isChecked()!=shown,"panel state");
                        click(panel,"panel restore");
                        check(w.tabs->isVisible()==shown && panel->isChecked()==shown,"panel restored");
                    }
                    w.view->setCurrentIndex(2);w.cmp.overlay->setChecked(false);
                    QTest::qWait(40);
                    click(w.cmp.zoom,"zoom");
                    click(w.diagramButton,"from comparison");
                    click(w.diagramButton,"back to comparison");
                    check(!w.cmp.overlay->isChecked(),"comparison overlay retained");
                    for(auto a:w.work->findChildren<QToolButton*>())if(a->menu()&&a->isVisible()&&!a->text().isEmpty())
                        check(a->width()>=a->fontMetrics().horizontalAdvance(a->text())+22,"menu spacing "+a->text());
                    stable();
                    w.view->setCurrentIndex(0);
                    w.showPanel(true);w.tabs->setCurrentIndex(0);QTest::qWait(50);
                    click(w.editor.more,"all parameters");click(w.editor.more,"main parameters");
                    if(w.editor.pair->isEnabled()){
                        click(w.editor.pair,"pair");click(w.editor.pair,"unpair");
                    }
                    w.tabs->setCurrentIndex(3);QTest::qWait(40);
                    click(w.series.family,"series family");click(w.series.family,"single response");
                    w.tabs->setCurrentIndex(0);
                    click(w.diagramButton,"diagram with manual panel");
                    auto tab=w.tabs->currentIndex();
                    click(d.withPlot,"split with manual panel");
                    check(w.tabs->currentIndex()==tab&&w.tabs->isVisible(),"manual panel held");
                    click(d.withPlot,"split off with manual panel");
                    click(w.diagramButton,"leave manual diagram");
                    stable();
                    w.archive(home()+"/test-controls");w.showHome();QTest::qWait(55);
                    ensure(w.catalog.history->count()>0,"test archive");
                    click(w.catalog.recentButton,"history");click(w.catalog.recentButton,"hide history");
                    click(w.catalog.favourite,"add favourite");click(w.catalog.favourite,"remove favourite");
                    ensure(!failures,"all switches stable");
                    log("DONE");std::_Exit(0);
                }
                if(mode=="levels"){
                    int count=0,overlaps=0;
                    for(auto v:w.catalog.data["projects"].toArray()){
                        auto key=v.toObject()["name"].toString();
                        show(key);
                        auto doc=w.model.model;
                        QSet<QString> levels{QString()};
                        for(auto name:paths(doc))levels.insert(name.section('.',0,-2));
                        int total=0;
                        for(auto name:levels){
                            d.visit(name);
                            auto group=node(doc,name).firstChildElement("Components");
                            ensure(d.level==name&&canvas.nodes.size()==group.childNodes().count(),"scope "+key+" "+name);
                            total+=canvas.nodes.size();++count;
                            int pairs=0;
                            auto keys=canvas.nodes.keys();
                            for(int i=0;i<keys.size();++i)for(int j=0;j<i;++j)
                                if(canvas.nodes[keys[i]]->sceneBoundingRect().intersects(canvas.nodes[keys[j]]->sceneBoundingRect()))++pairs;
                            overlaps+=pairs;
                            if(pairs)log("OVERLAP "+key+" "+name+" "+QString::number(pairs));
                        }
                        ensure(total==paths(doc).size(),"all nodes "+key);
                        d.visit({});QTest::qWait(24);
                        ensure(main->grab().save(home()+"/level-"+key+".png"),"capture "+key);
                    }
                    log("LEVELS "+QString::number(count));ensure(overlaps==0,"no overlap");std::_Exit(0);
                }
                show("N02Tree");shot("tree");
                auto checkBar=[&]{
                    for(auto button:d.findChildren<QToolButton*>())if(button->isVisible() && button->parentWidget()==&d)
                        ensure(button->geometry().right()<d.width() && button->width()>=button->fontMetrics().horizontalAdvance(button->text()),"tool "+button->objectName());
                };
                checkBar();
                if(mode=="hierarchy"){
                    auto* port=canvas.viewport();
                    auto twice=[&](QWidget* target,Qt::MouseButton button,QPoint p){
                        // Include the first click and the final button-up that
                        // mouseDClick(QWidget*) alone need not deliver.
                        QTest::mouseClick(target,button,Qt::NoModifier,p);
                        QTest::mouseDClick(target,button,Qt::NoModifier,p);
                        QTest::qWait(15);
                        QTest::mouseRelease(target,button,Qt::NoModifier,p);
                        QTest::qWait(35);
                    };
                    auto onNode=[&](QString key,Qt::MouseButton button=Qt::LeftButton){
                        ensure(canvas.nodes.contains(key),"node "+key);
                        auto p=canvas.mapFromScene(canvas.nodes[key]->pos());
                        if(!port->rect().contains(p)){
                            canvas.centerOn(canvas.nodes[key]->pos());
                            p=canvas.mapFromScene(canvas.nodes[key]->pos());
                        }
                        twice(port,button,p);
                    };
                    auto at=[&](QString expected,QString step){
                        ensure(d.level==expected&&d.path->currentData().toString()==expected&&
                            d.up->isEnabled()==!expected.isEmpty()&&d.up->isVisible(),
                            step+" · "+d.level);
                        int length=d.reading->fontMetrics().horizontalAdvance(d.reading->text());
                        int room=d.reading->contentsRect().width();
                        if(length>room)log(QString("Readout %1/%2 ").arg(length).arg(room)+d.reading->text());
                        ensure(length<=room,"readout fits "+step);
                    };
                    auto model=w.model.model.toByteArray(),parameters=w.model.params.toByteArray();
                    auto trace=w.reference.data;
                    w.cursor->setValue(12);
                    canvas.fit(true);
                    onNode("NSpaced");
                    at("NSpaced","left enters");
                    twice(port,Qt::RightButton,QPoint(7,7));
                    at({},"right background returns");
                    auto prior=w.selection;
                    onNode("NSpaced",Qt::RightButton);
                    at({},"right at root stays");
                    ensure(prior==w.selection,"right leaves selection alone");
                    onNode("NSpaced");
                    canvas.fit(true);
                    auto z=canvas.transform().m11();
                    auto center=canvas.mapToScene(port->rect().center());
                    onNode("NSpaced.Dendrite1_3");
                    at("NSpaced.Dendrite1_3","nested branch");
                    shot("inside");
                    const auto status=w.status->text();
                    bool panel=w.tabs->isVisible();
                    onNode("NSpaced.Dendrite1_3.ExcSynapse1");
                    at("NSpaced.Dendrite1_3","leaf stays");
                    ensure(w.tabs->isVisible()==panel,"leaf keeps layout");
                    ensure(w.selection=="NSpaced.Dendrite1_3.ExcSynapse1"&&w.status->text()==status,
                        "leaf selected without overwriting status");
                    onNode("NSpaced.Dendrite1_3.ExcSynapse2",Qt::RightButton);
                    at("NSpaced","right over leaf returns");
                    ensure(w.selection=="NSpaced.Dendrite1_3","parent highlights previous block");
                    auto restored=canvas.mapToScene(port->rect().center());
                    log(QString("CAMERA %1 %2 %3 -> %4 %5 %6").arg(z).arg(center.x()).arg(center.y()).arg(canvas.transform().m11()).arg(restored.x()).arg(restored.y()));
                    ensure(qAbs(canvas.transform().m11()-z)<.001 &&
                        (canvas.mapToScene(port->rect().center())-center).manhattanLength()<6,"camera restored");
                    onNode("NSpaced.Dendrite1_3",Qt::RightButton);
                    at({},"right over container returns");
                    onNode("NSpaced");QTest::mouseClick(d.up,Qt::LeftButton);
                    QTest::qWait(30);at({},"toolbar up");
                    onNode("NSpaced");QTest::keyClick(&canvas,Qt::Key_Up,Qt::AltModifier);
                    QTest::qWait(30);at({},"keyboard up");
                    onNode("NSpaced");onNode("NSpaced.Dendrite1_3");
                    d.path->activated(0);at({},"path jumps to model");
                    ensure(w.selection=="NSpaced","model highlights previous branch");
                    d.visit("Pulse500");at({},"empty level refused");
                    d.visit("Unknown");at({},"invalid level refused");
                    d.restore(QJsonObject{{"level","NSpaced.NoSuchPart"}});
                    at("NSpaced","stale archive recovers");
                    d.popout(true);QTest::qWait(50);
                    twice(port,Qt::RightButton,QPoint(7,7));
                    at({},"floating returns");
                    ensure(d.floating->grab().save(home()+"/floating.png"),"floating diagram");
                    d.floating->close();
                    // The offscreen platform has no window manager to
                    // reactivate the main window after closing the dialog.
                    main->activateWindow();QTest::qWait(50);
                    ensure(main->isActiveWindow(),"docked window active");
                    ensure(model==w.model.model.toByteArray()&&parameters==w.model.params.toByteArray()&&
                        w.reference.data==trace&&w.cursor->value()==12&&!w.changed,"navigation leaves experiment intact");
                    show("Fig5");
                    onNode("IaF");at({},"IaF has no children");
                    onNode("CSNM");at("CSNM","analytical sections");
                    ensure(d.sections->isVisible(),"sections visible");
                    shot("sections-back");
                    auto signal=w.cmp.signal->currentText();
                    twice(d.sections,Qt::RightButton,d.sections->rect().center());
                    at({},"right in sections returns");
                    ensure(canvas.isVisible()&&w.cmp.signal->currentText()==signal,"sections keep signal");
                    onNode("CSNM");
                    ensure(d.sections->hasFocus(),"sections focused");
                    QTest::keyClick(d.sections,Qt::Key_Up,Qt::AltModifier);
                    QTest::qWait(30);at({},"keyboard in sections");
                    shot("returned");
                    log("DONE");std::_Exit(0);
                }
                if(mode=="layoutEdit"){
                    auto key=QString("Pulse500");
                    auto beforeLayout=canvas.positions();
                    auto tmp=beforeLayout;
                    tmp["Pulse550"]=tmp[key];
                    d.edit(tmp);
                    auto resolved=canvas.arrange(true);
                    ensure(resolved["Pulse550"]!=resolved[key],"resolve overlaps");
                    d.history(false);
                    ensure(canvas.positions()==beforeLayout,"restore before test");
                    auto before=w.model.get(key+".Coord"),orig=w.original.get(key+".Coord");
                    auto samples=w.reference.data;
                    auto old=canvas.positions();
                    auto point=canvas.mapFromScene(canvas.nodes[key]->pos());
                    auto target=point+QPoint(36,15);
                    auto port=canvas.viewport();
                    QTest::mousePress(port,Qt::LeftButton,Qt::NoModifier,point);
                    QMouseEvent motion(QEvent::MouseMove,target,port->mapToGlobal(target),Qt::NoButton,Qt::LeftButton,Qt::NoModifier);
                    QApplication::sendEvent(port,&motion);
                    QTest::mouseRelease(port,Qt::LeftButton,Qt::NoModifier,target);
                    ensure(before!=w.model.get(key+".Coord")&&orig==w.original.get(key+".Coord"),"drag working copy");
                    ensure(w.model.get(key+".Coord").section(' ',2)==before.section(' ',2),"z unchanged");
                    ensure(prop(node(w.model.model,key),"Coord")==w.model.get(key+".Coord"),"both documents");
                    auto moved=canvas.positions();
                    d.history(false);ensure(canvas.positions()==old,"undo move");
                    d.history(true);ensure(canvas.positions()==moved,"redo move");
                    w.cursor->setValue(15);ensure(canvas.positions()==moved&&samples==w.reference.data,"cursor and trace");
                    d.select(key);d.togglePin();ensure(!canvas.nodes[key]->flags().testFlag(QGraphicsItem::ItemIsMovable),"pinned");
                    ensure(canvas.arrange(false)[key]==moved[key],"fixed during layout");
                    auto pos=canvas.mapFromScene(canvas.nodes["NSpaced"]->pos());
                    QTest::mouseDClick(port,Qt::LeftButton,Qt::NoModifier,pos);QTest::qWait(55);
                    ensure(d.level=="NSpaced","double click");
                    d.open("NSpaced.Dendrite1_3");QTest::qWait(50);
                    ensure(canvas.nodes.size()==7,"nested synapses");
                    w.editor.action->setCurrentIndex(3);w.transform();
                    ensure(canvas.nodes.size()==8,"new synapse");
                    auto added=canvas.nodes.value("NSpaced.Dendrite1_3.ExcSynapse5");
                    ensure(added,"fifth synapse");
                    for(auto n:canvas.nodes)if(n!=added)ensure(!n->sceneBoundingRect().intersects(added->sceneBoundingRect()),"vacant");
                    w.undo(false);ensure(canvas.nodes.size()==7,"undo topology");
                    w.undo(true);ensure(canvas.nodes.size()==8,"redo topology");
                    QTest::qWait(50);canvas.zoom(1.35);auto z=canvas.transform().m11();
                    auto here=d.level;
                    for(int i=0;i<3;i++){
                        auto dir=home()+"/roundtrip"+QString::number(i);
                        w.archive(dir);w.openFile(dir+"/experiment.json");QTest::qWait(90);
                        ensure(d.level==here&&canvas.nodes.size()==8&&d.pinned.contains(key),"restore hierarchy, locks");
                        ensure(qAbs(canvas.transform().m11()-z)<.001,"restore zoom");
                        ensure(w.model.get(key+".Coord")==prop(node(w.model.model,key),"Coord"),"reload coords");
                    }
                    show("Fig5");w.duration->setValue(12);w.launch();wait([&]{return !w.process;});
                    ensure(w.record.count()>0 && d.actual->isEnabled(),"actual assembled model");
                    auto data=w.record.data;
                    auto positions=canvas.positions();positions["PGenerator"]+=QPointF(1,1);d.edit(positions);
                    d.actual->setChecked(true);QTest::qWait(30);
                    ensure(canvas.nodes.size()==4&&data==w.record.data,"layout preserves complete trace");
                    w.archive(home()+"/complete");w.openFile(home()+"/complete/experiment.json");
                    ensure(w.record.data==data&&d.actual->isChecked(),"recorded structure restored");
                    ensure(d.report().contains("image/png"),"diagram in report");
                    d.open("CSNM");shot("recorded-sections");
                    ensure(!d.sections->targets.empty()&&w.record.col("CSNM.Channels[0]")>=2,"analytical channels");
                    log("DONE");std::_Exit(0);
                }
                d.open("NSpaced");shot("dendrite");d.open("NSpaced.Dendrite1_3");shot("synapses");
                d.withPlot->click();shot("split");d.withPlot->click();
                d.popout(true);QTest::qWait(60);ensure(d.floating->isVisible()&&w.plot->isVisible(),"detached");
                ensure(d.floating->grab().save(home()+"/separate.png"),"separate");d.floating->close();QTest::qWait(50);
                ensure(canvas.isVisible()&&w.view->currentIndex()==5,"docked");
                show("N02Six");d.open("NSixA");shot("six");checkBar();
                show("N05Return");shot("loop");show("CableNeuronMulti");shot("cable");
                show("Fig5");d.open("CSNM");shot("sections");
                w.view->setCurrentIndex(0);shot("activity");
                ensure(w.scheme->isVisible()&&w.scheme->height()>=65,"visible activity");
                log("DONE");std::_Exit(0);
            }
            if(mode=="designed"){
                w.openFile(qEnvironmentVariable("LAB_CHAIN_CONFIG"));
                ensure(!w.reference.count(),"new design has no unrelated reference");
                w.duration->setValue(160);run();
                log("signals "+w.record.names.join(","));
                const auto key=qEnvironmentVariable("LAB_CHAIN_OUTPUT");
                int selected=-1;
                for(int c=2;c<w.record.names.size();++c)
                    if(w.record.names[c]==key || w.record.names[c].startsWith(key+"[")){selected=c;break;}
                ensure(selected>=2,"recorded "+key);
                const auto title=w.record.names.at(selected);
                w.cmp.signal->setCurrentIndex(w.cmp.signal->findText(title));
                ensure(w.channel()==selected,"exact response");
                const int ticks=w.record.count();
                w.archive(home()+"/verified");
                w.openFile(home()+"/verified/experiment.json");
                ensure(w.record.count()==ticks && w.record.names.at(w.channel())==title,"reopened output");
                main->grab().save(home()+"/analysis.png");
                log("DONE");std::_Exit(0);
            }
            if(mode=="series-legacy"){
                const auto input=qEnvironmentVariable("LAB_LEGACY_ROOT");
                ensure(!input.isEmpty()&&QFileInfo(input).isDir(),"set LAB_LEGACY_ROOT to the original failure test home");
                const QDir fixtures(input);
                QStringList good=fixtures.entryList({"Series-*"},QDir::Dirs|QDir::NoSymLinks);
                ensure(good.size()==1,"one original pre-samples series");
                good<<"repaired";
                // Keep all writes, including the simulated older format, in this probe's home.
                const auto out=home()+"/legacy-"+stamp();
                auto copyFixture=[&](const QString& name){
                    const QDir source(fixtures.filePath(name));
                    const auto dest=out+"/"+name;
                    ensure(source.exists()&&!QFileInfo(dest).absoluteFilePath().startsWith(source.absolutePath()+"/",Qt::CaseInsensitive),
                           "isolated legacy fixture "+name);
                    QDirIterator files(source.path(),QDir::Files|QDir::NoSymLinks,QDirIterator::Subdirectories);
                    while(files.hasNext()){
                        const auto file=files.next();
                        const auto path=dest+"/"+source.relativeFilePath(file);
                        require(QDir().mkpath(QFileInfo(path).absolutePath())&&QFile::copy(file,path),path);
                    }
                    // Also allow a current series-failures output as the fixture.
                    // Strip only the new count field, in the private copy.
                    auto meta=json(dest+"/experiment.json");
                    auto plan=meta["series"].toObject();auto rows=plan["points"].toArray();
                    for(int i=0;i<rows.size();++i){
                        auto row=rows[i].toObject();row.remove("samples");rows[i]=row;
                    }
                    plan["points"]=rows;meta["series"]=plan;
                    save(dest+"/experiment.json",QJsonDocument(meta).toJson());
                    return dest;
                };
                auto digest=[](const QByteArray& bytes){return QCryptographicHash::hash(bytes,QCryptographicHash::Sha256);};
                QMap<QString,QByteArray> expected;
                auto inspect=[&](QString dir,bool original){
                    const auto path=dir+"/experiment.json";
                    const auto rows=json(path)["series"].toObject()["points"].toArray();
                    ensure(rows.size()==2,"two recorded points");
                    w.openFile(path);
                    for(int i=0;i<rows.size();++i){
                        const auto row=rows[i].toObject();
                        const auto id=row["runId"].toString();
                        const auto raw=load(childFile(dir,row["folder"].toString())+"/trace.bin");
                        if(original){
                            ensure(!row.contains("samples")&&!id.isEmpty(),"legacy row without a sample count");
                            if(!expected.contains(id))expected.insert(id,digest(raw));
                        }
                        w.openPoint(i);
                        const auto data=QByteArray::fromRawData(reinterpret_cast<const char*>(w.record.data.constData()),
                                                              int(w.record.data.size()*sizeof(double)));
                        ensure(w.record.count()==1280&&w.record.id==id&&w.model.get("PGenerator.Delay").toDouble()==row["x"].toDouble()&&
                               digest(data)==expected.value(id)&&digest(raw)==expected.value(id),
                               "legacy point identity, delay and SHA-256 "+QString::fromLatin1(expected.value(id).toHex()));
                    }
                };
                int n=0;
                for(const auto& name:good){
                    const auto dir=copyFixture(name);
                    inspect(dir,true);
                    const auto copy=out+"/saved-"+QString::number(++n);
                    w.view->setCurrentIndex(3);w.archive(copy);
                    inspect(copy,false);
                }
                ensure(expected.size()==2,"original and portable archives agree");
                const auto point=w.record.id,project=w.model.file,folder=w.series.folder;
                const auto sourceDir=out+"/"+good.first();
                const auto path=sourceDir+"/experiment.json";
                const auto first=json(path)["series"].toObject()["points"].toArray().first().toObject();
                const auto trace=childFile(sourceDir,first["folder"].toString())+"/trace";
                for(const QString& ext:{QStringLiteral(".bin"),QStringLiteral(".json")}){
                    const auto file=trace+ext;
                    const auto bytes=load(file);
                    for(bool missing:{true,false}){
                        if(missing)ensure(QFile::remove(file),"remove test file");
                        else save(file,ext==".bin"?QByteArray("short"):QByteArray("{}"));
                        bool rejected=false;
                        try{w.openFile(path);}catch(const std::exception&){rejected=true;}
                        ensure(rejected&&w.record.id==point&&w.model.file==project&&w.series.folder==folder,
                               "damaged legacy archive leaves current point intact "+ext);
                        save(file,bytes);
                    }
                }
                // The earlier catalog format also omitted run IDs and recording conditions.
                auto old=json(path);old.remove("seriesConditions");
                auto plan=old["series"].toObject();auto rows=plan["points"].toArray();
                for(int i=0;i<rows.size();++i){
                    auto row=rows[i].toObject();row.remove("runId");rows[i]=row;
                }
                plan["points"]=rows;old["series"]=plan;save(path,QJsonDocument(old).toJson());
                w.openFile(path);w.openPoint(0);
                ensure(w.record.count()==1280&&w.model.get("PGenerator.Delay").toDouble()==.060,
                       "earlier row without runId or conditions");
                log("DONE");std::_Exit(0);
            }
            if(mode=="series-failures"){
                int failures=0;
                auto check=[&](bool ok,QString what){
                    log((ok?"OK ":"FAIL ")+what);
                    if(!ok)++failures;
                };
                pick("Fig5");auto& s=w.series;
                w.duration->setValue(160);run();
                const auto initial=w.record;
                const auto delay=w.model.get("PGenerator.Delay");
                w.view->setCurrentIndex(3);
                s.x->setCurrentText("PGenerator.Delay");s.xs->setText(".060 .015");s.y->setCurrentIndex(0);
                s.response->setCurrentText("CSNM.Output[0]");s.metric->setCurrentIndex(0);
                w.startSeries();
                const auto failed=w.directory;
                // Block the point manifest after launch, without touching any
                // real project or preventing the worker from finishing its trace.
                ensure(w.process&&s.index==0&&QDir().mkpath(failed+"/experiment.json"),"block point manifest");
                wait([&]{return !w.process;});
                check(s.index==-1&&!s.plan["points"].toArray().first().toObject()["done"].toBool(),
                      "failed save releases the point and leaves it pending");
                check(w.record.id==initial.id&&w.record.data==initial.data&&w.model.get("PGenerator.Delay")==delay,
                      "failed save restores base model and recording");
                check(w.status->text().contains("experiment.json")&&!w.status->text().contains("Unknown error"),
                      "failed save identifies the affected file and the cause");
                const auto raw=load(failed+"/trace.bin");
                ensure(!raw.isEmpty(),"finished raw samples remain available");
                w.runPoint();wait([&]{return !w.process;});
                const auto rows=s.plan["points"].toArray();
                ensure(rows.size()==2&&rows[0].toObject()["done"].toBool()&&rows[1].toObject()["done"].toBool()&&
                       rows[0].toObject()["folder"].toString()!=QFileInfo(failed).fileName()&&load(failed+"/trace.bin")==raw,
                       "retry uses fresh folders and retains first attempt");
                const auto root=s.folder;
                const auto manifest=root+"/experiment.json";
                const auto saved=load(manifest);
                const auto dir=childFile(root,rows[1].toObject()["folder"].toString());
                int attempt=0;
                auto damaged=[&](QString leaf,const QByteArray& replacement=QByteArray()){
                    w.openPoint(0);
                    const auto id=w.record.id,project=w.model.file;
                    const auto target=dir+"/"+leaf;
                    const auto held=target+".held";
                    ensure(QFile::rename(target,held),"hold "+leaf);
                    if(!replacement.isNull())save(target,replacement);
                    const auto copy=home()+"/broken-copy-"+QString::number(++attempt);
                    bool rejected=false;
                    try{w.archive(copy);}catch(const std::exception&){rejected=true;}
                    check(rejected&&!QFile::exists(copy+"/experiment.json"),"incomplete point prevents export "+leaf);
                    rejected=false;
                    try{w.openFile(manifest);}catch(const std::exception&){rejected=true;}
                    check(rejected&&s.folder==root&&w.record.id==id&&w.model.file==project&&load(manifest)==saved,
                          "incomplete point rejected before replacing current work "+leaf);
                    rejected=false;
                    try{w.openPoint(1);}catch(const std::exception&){rejected=true;}
                    check(rejected&&s.folder==root&&w.record.id==id&&w.model.file==project,
                          "point damaged after opening is rejected "+leaf);
                    if(!replacement.isNull())ensure(QFile::remove(target),"remove damaged fixture "+leaf);
                    ensure(QFile::rename(held,target),"restore "+leaf);
                };
                damaged("trace.bin");
                damaged("trace.json");
                damaged("trace.bin",QByteArray("short"));
                const auto pointData=load(dir+"/trace.bin");
                const int width=json(dir+"/trace.json")["columns"].toArray().size();
                damaged("trace.bin",pointData.left(pointData.size()-8*width));
                damaged("trace.json",QByteArray("{}"));
                damaged("reference.bin");
                damaged("experiment.json");
                damaged("experiment.json",QByteArray("{}"));
                auto other=json(dir+"/experiment.json");
                other["runId"]=rows[0].toObject()["runId"];
                damaged("experiment.json",QJsonDocument(other).toJson());
                damaged("model/project.ini");
                w.openFile(manifest);w.openPoint(1);
                ensure(w.record.id==rows[1].toObject()["runId"].toString()&&w.record.count()==1280,
                       "restored point reopens");
                w.archive(home()+"/repaired");w.openFile(home()+"/repaired/experiment.json");w.openPoint(0);
                ensure(w.record.id==rows[0].toObject()["runId"].toString(),"repaired series remains portable");
                pick("Fig5");w.duration->setValue(5);run();
                ensure(s.index==-1&&s.plan.isEmpty(),"ordinary run independent of old series");
                ensure(failures==0,QString("series-failures failures=%1").arg(failures));
                log("DONE");std::_Exit(0);
            }
            if(mode=="series-reference"){
                pick("Fig5");auto& s=w.series;
                w.view->setCurrentIndex(3);w.duration->setValue(160);
                const auto signal=QString("CSNM.Output[0]");
                s.x->setCurrentText("PGenerator.Delay");s.xs->setText(".060 .015 .090");s.y->setCurrentIndex(0);
                s.response->setCurrentText(signal);w.cmp.signal->setCurrentText(signal);s.metric->setCurrentIndex(7);
                const auto original=w.reference.id,keys=w.editor.watch->text();
                w.startSeries();
                auto* choose=w.findChild<QPushButton*>("chooseReference");
                ensure(!original.isEmpty()&&choose&&!choose->isEnabled()&&!w.duration->isEnabled(),"series reference protected");
                wait([&]{return w.process&&s.index==1;});w.cancel();wait([&]{return !w.process;});
                const auto first=s.plan["points"].toArray().first().toObject();
                const auto expected=first.value("value").toDouble();
                auto rms=[&]{return w.snapshot()["metrics"].toObject()["RMSE"].toString().toDouble();};
                auto same=[&]{return w.reference.id==original&&w.cmp.other->currentText()==signal&&
                    expected>0&&std::abs(rms()-expected)<expected*1e-4;};
                w.openPoint(0);ensure(same(),"point shows archived RMSE");
                const auto pointRun=w.record;
                w.cmp.pinRef->click();
                ensure(w.reference.id!=original&&w.cmp.other->currentText()==signal&&rms()==0&&
                       s.planSummary->text().contains(trLab("План изменён","Edited plan")),"same label, different recording");
                auto blocked=[&]{
                    const auto manifest=s.folder+"/experiment.json";
                    const auto before=load(manifest);
                    bool rejected=false;try{w.runPoint();}catch(const std::exception&){rejected=true;}
                    return rejected&&!w.process&&before==load(manifest);
                };
                ensure(blocked(),"changed reference cannot overwrite the original series");
                w.archive(home()+"/two-references");w.openFile(home()+"/two-references/experiment.json");
                ensure(w.reference.id!=original&&s.originalReference.id==original,"portable comparison and series references");
                ensure(w.model.get("PGenerator.Delay").toDouble()==.060&&w.record.id==pointRun.id&&
                       w.record.data==pointRun.data&&!s.originalRun.count(),"portable point restores its own project and data");
                w.openPoint(0);w.editor.watch->setText("edited");ensure(blocked(),"changed recording keys blocked");
                w.duration->setValue(80);w.cmp.left->setValue(50);w.cmp.pinRef->click();
                auto* repeat=w.findChild<QPushButton*>("repeatPoint");ensure(repeat&&repeat->isEnabled(),"repeat enabled");
                repeat->click();wait([&]{return !w.process;});
                ensure(w.record.id!=first.value("runId").toString()&&same()&&w.editor.watch->text()==keys&&
                    w.duration->value()==160&&w.left()==0&&w.right()==.16,"repeat restores original reference and settings");
                w.runPoint();wait([&]{return !w.process&&s.plan["points"].toArray().last().toObject()["done"].toBool();});
                ensure(!w.record.count()&&!s.originalRun.count(),"series completion drops the inspected point, not the base");
                auto verifyManifest=[&]{
                    const auto rows=json(s.folder+"/experiment.json").value("series").toObject().value("points").toArray();
                    ensure(rows.size()==3&&rows==s.plan.value("points").toArray(),"all three point rows persisted immediately");
                    for(auto row:rows){
                        const auto pt=row.toObject();
                        ensure(pt.value("done").toBool()&&QFile::exists(s.folder+"/"+pt.value("folder").toString()+"/trace.bin"),
                               "completed point file present");
                    }
                };
                verifyManifest();
                for(auto row:s.plan["points"].toArray()){
                    const auto pt=row.toObject();
                    auto info=json(s.folder+"/"+pt.value("folder").toString()+"/experiment.json");
                    ensure(info.value("referenceId").toString()==original&&pt.value("value").isDouble(),"resume under original reference");
                }
                w.openFile(s.folder+"/experiment.json");
                ensure(w.reference.id==original&&s.originalReference.id==original,"resumed portable manifest names the original recording");
                w.openPoint(0);repeat->click();wait([&]{return !w.process;});
                const auto repeatRun=w.record;
                w.archive(home()+"/repeated-point");w.openFile(home()+"/repeated-point/experiment.json");
                ensure(w.model.get("PGenerator.Delay").toDouble()==.060&&w.record.id==repeatRun.id&&
                       repeatRun.id!=pointRun.id&&w.record.data==repeatRun.data&&same(),"repeat reopens with its own trace and parameters");
                w.openPoint(0);w.archive(home()+"/legacy");
                auto path=home()+"/legacy/experiment.json";auto legacy=json(path);
                legacy.remove("seriesConditions");legacy.remove("activeRecording");
                for(const auto name:{"/trace.json","/trace.bin"})
                    save(home()+"/legacy"+name,load(home()+"/legacy/active"+name));
                save(path,QJsonDocument(legacy).toJson());
                w.openFile(path);verifyManifest();
                ensure(w.model.get("PGenerator.Delay").toDouble()==.060&&w.record.id==pointRun.id&&
                       !s.originalRun.count(),"legacy portable point recovered by trace identity");
                w.openPoint(0);ensure(same(),"legacy series restores reference");
                log("DONE");std::_Exit(0);
            }
            if(mode=="transfer"||mode=="table-headings"){
                auto& panel=w.series;
                auto& cmp=w.cmp;
                auto create=[&](int i){
                    QTimer::singleShot(40,&w,[i]{
                        auto* d=qobject_cast<QInputDialog*>(QApplication::activeModalWidget());
                        ensure(d&&d->comboBoxItems().size()>i,"new project dialog");
                        d->setTextValue(d->comboBoxItems()[i]);d->accept();
                    });
                    w.newProject();
                    ensure(!w.reference.count()&&w.card["kind"]=="user"&&!w.article.lesson->count(),"independent project");
                    w.duration->setValue(160);w.view->setCurrentIndex(3);
                    ensure(!w.seriesPlanIssue().isEmpty()&&!w.process,"first run guidance");
                };
                auto configure=[&](QString key,int role,int kind,QString unit,double threshold=0,bool falling=false,bool ref=false){
                    QTimer::singleShot(45,&w,[&]{
                        auto* d=qobject_cast<QDialog*>(QApplication::activeModalWidget());
                        ensure(d&&d->objectName()=="channelSettings","channel dialog");
                        auto field=[&](QString id){
                            auto* box=d->findChild<QComboBox*>(id);ensure(box!=nullptr,"field "+id);return box;
                        };
                        if(ref)field("source")->setCurrentIndex(1);
                        const auto component=key.contains('.')?key.section('.',0,-2):QString();
                        const auto property=key.section('.',-1).section('[',0,0);
                        const auto channel=ref?w.reference.col(key):w.record.col(key);
                        auto* node=field("component");
                        node->setCurrentIndex(node->findData(component));
                        field("property")->setCurrentText(property);
                        auto* index=field("index");index->setCurrentIndex(index->findData(channel));
                        ensure(channel>=2&&index->currentData().toInt()==channel,"chosen "+key);
                        field("role")->setCurrentIndex(role);
                        field("kind")->setCurrentIndex(kind);
                        field("unit")->setCurrentText(unit);
                        field("direction")->setCurrentIndex(falling?1:0);
                        d->findChild<QDoubleSpinBox*>("threshold")->setValue(threshold);
                        if(key=="Cell1.Output")d->grab().save(home()+"/assign.png");
                        QTest::mouseClick(d->findChild<QDialogButtonBox*>()->button(QDialogButtonBox::Ok),Qt::LeftButton);
                        ensure(!d->isVisible(),"channel accepted");
                    });
                    w.configureChannel();
                    ensure(ref?cmp.other->currentText()==key:cmp.signal->currentText()==key,"active "+key);
                };
                pick("Fig5");
                ensure(w.reference.count()>0&&w.reference.col("CSNM.Output[0]")>=2,"historical Fig5");
                w.duration->setValue(160);run();
                configure("CSNM.Output[1]",3,0,"pulse");
                ensure(w.record.spikes(w.channel())&&panel.response->currentText()=="CSNM.Output[1]","indexed response");
                configure("CSNM.Output[0]",2,1,"a.u.");
                ensure(!w.record.spikes(w.channel()),"different property index");
                pick("N02Six");panel.preset->setCurrentIndex(10);w.seriesPreset();
                ensure(panel.x->currentText()=="NSixB.Dendrite1_2.ExcSynapse1.Resistance"&&
                    panel.response->currentText()=="NSixB.LTZone.Output"&&w.seriesPlanIssue().isEmpty(),"historical pair");
                const auto collision=w.model.publish(home()+"/Fig5");
                w.openFile(collision);
                ensure(!w.reference.count()&&w.article.lesson->count()==0,"no folder alias");
                create(10);run();panel.preset->setCurrentIndex(10);w.seriesPreset();
                bool blocked=false;
                try{w.startSeries();}catch(const std::exception&){blocked=true;}
                ensure(blocked&&!w.process&&!panel.rows->rowCount()&&!panel.x->currentText().contains("NSixB"),"incompatible single neuron");
                shot("missing");
                create(9);run();
                ensure(!w.reference.count()&&!QFile::exists(w.directory+"/reference.bin"),"no inherited recording");
                const int generator=w.record.col("PGenerator.Output");
                ensure(generator>=2&&w.record.time(0,generator)==w.record.val(0,0),"generator t0");
                configure("Cell1.Output",3,2,"pulse",.5);
                ensure(w.record.events(w.channel(),0,.16).isEmpty()&&w.snapshot()["metrics"].toObject()[trLab("События","Events")]=="0",
                    "zero signal has no spikes");
                configure("Cell1.Soma1.SumPotential",2,1,"a.u.");
                w.plot->pinnedLanes=QStringList{"Cell1.Soma1.SumPotential"};w.plot->stableY=true;
                configure("PGenerator.Output",1,2,"pulse",.5);
                configure("Cell1.LTZone.Output",3,2,"pulse",.5);
                // Load an explicitly chosen recording with different component names.
                w.setReference(assets()+"/References/Fig5.json");
                configure("CSNM.Output[1]",0,0,"pulse",0,false,true);
                ensure(w.referenceChannel(w.channel())==w.reference.col("CSNM.Output[1]"),"assigned Fig5 recording");
                panel.preset->setCurrentIndex(10);w.seriesPreset();
                ensure(panel.x->currentText().isEmpty()&&!w.seriesPlanIssue().isEmpty(),"ambiguous synapses");
                configure("NSingle.LTZone.Output",1,2,"pulse",.5);
                panel.x->setCurrentText("Cell1.Soma1.ExcSynapse1.Resistance");panel.xs->setText("1e7 2e7");
                panel.y->setCurrentText("PGenerator.Delay");panel.ys->setText("0.1 0.11");
                panel.metric->setCurrentIndex(3);
                cmp.signal->setCurrentText("Cell1.LTZone.Output");
                ensure(w.seriesPlanIssue().isEmpty(),"assigned axes "+w.seriesPlanIssue());
                w.archive(home()+"/mapping");
                w.startSeries();
                wait([&]{return !w.process&&panel.plan.value("points").toArray().last().toObject()["done"].toBool();});
                const auto result=panel.plan;
                ensure(result["points"].toArray().size()==4&&result["channel"]=="Cell1.LTZone.Output"&&
                    result["reference"]=="CSNM.Output[1]"&&result["stimulus"]=="NSingle.LTZone.Output","four transferred points");
                auto* header=panel.rows->horizontalHeader();
                ensure(header->sectionSize(0)>=qMin(180,header->sectionSizeHint(0)) &&
                       header->textElideMode()==Qt::ElideRight &&
                       panel.rows->horizontalHeaderItem(0)->toolTip()==result["x"].toString(),"readable X column");
                const int width=header->sectionSize(0)+7;
                header->resizeSection(0,width);w.seriesRows();
                ensure(header->sectionSize(0)==width,"manual column width retained");
                shot("transferred");
                const auto details=panel.resultSummary->toPlainText();
                ensure(details.contains("Cell1.LTZone.Output [pulse]")&&details.contains("0 … 160 ms")&&
                    details.contains("CSNM.Output[1]")&&panel.rows->horizontalHeaderItem(3)->toolTip()==details,
                    "series caption uses the recorded measurement and reference");
                if(mode=="table-headings"){
                    auto* caption=panel.resultSummary;
                    const auto sizes=w.panels->sizes();
                    auto checkCaption=[&](const QString& name){
                        QTest::qWait(70);
                        const auto size=caption->document()->size();
                        const auto area=caption->viewport()->size();
                        log(QString("HEADER %1 viewport %2x%3 text %4x%5 section %6 hint %7")
                            .arg(name).arg(area.width()).arg(area.height()).arg(size.width()).arg(size.height())
                            .arg(header->sectionSize(3)).arg(header->sectionSizeHint(3)));
                        ensure(caption->isVisible()&&area.width()>0&&area.height()>0&&
                            qCeil(size.width())<=area.width()&&qCeil(size.height())<=area.height()&&
                            !caption->horizontalScrollBar()->maximum()&&!caption->verticalScrollBar()->maximum(),
                            "measurement fits "+name);
                        ensure(header->sectionSize(3)>=header->sectionSizeHint(3)&&
                            header->sectionViewportPosition(3)+header->sectionSize(3)<=header->viewport()->width()&&
                            panel.rows->horizontalHeaderItem(3)->text()==trLab("Итог","Value")&&
                            header->sectionSize(0)==width,"complete heading and retained width "+name);
                    };
                    checkCaption("initial");
                    w.panels->setSizes({362,w.panels->width()-362});
                    checkCaption("narrow");
                    ensure(caption->viewport()->width()<420,"narrow pane");
                    shot("narrow");
                    w.exportData("HTML");
                    ensure(load(w.status->toolTip()).contains(details.toHtmlEscaped().toUtf8()),"report retains the caption");
                    panel.plan["channel"]=QString(110,'W')+".Output[25]";
                    panel.plan["reference"]=QString();w.seriesRows();
                    checkCaption("long");
                    ensure(caption->toPlainText().contains(panel.plan["channel"].toString())&&
                        !caption->toPlainText().contains("CSNM.Output[1]"),"long unbroken address without stale reference");
                    panel.plan=result;w.seriesRows();
                    w.panels->setSizes(sizes);checkCaption("restored");
                    ensure(caption->toPlainText()==details,"original caption restored");
                }
                w.archive(home()+"/transferred");
                w.openFile(home()+"/transferred/experiment.json");
                ensure(panel.resultSummary->toPlainText()==details,"caption restored from the saved plan");
                ensure(panel.plan==result&&w.reference.count()>0&&panel.preset->currentIndex()==10&&
                    w.plot->pinnedLanes.contains("Cell1.Soma1.SumPotential")&&w.plot->stableY,"transfer saved");
                w.openPoint(0);
                ensure(w.record.assigned("response")=="Cell1.LTZone.Output"&&w.record.assigned("stimulus")=="NSingle.LTZone.Output"&&
                    w.record.settings(w.channel()).value("threshold").toDouble()==.5,"reopened channel settings");
                if(mode=="table-headings"){
                    pick("Fig5");
                    ensure(panel.resultSummary->isHidden()&&panel.resultSummary->toPlainText().isEmpty()&&
                        panel.rows->horizontalHeaderItem(3)->toolTip().isEmpty(),"no caption inherited by the next project");
                    log("PASS table-headings");std::_Exit(0);
                }
                const auto csv=home()+"/events.csv";
                save(csv,"t0,t1,PulseA\n0,.001,0\n.001,.002,2\n.002,.003,.5\n.003,.004,3\n.004,.005,0\n");
                w.openFile(csv);
                configure("PulseA",3,2,"mV",1,true);
                const auto edges=w.record.events(w.channel(),0,.006);
                ensure(edges.size()==2&&std::abs(edges.first()-.003)<1e-12,"falling edge above zero");
                w.exportData("CSV");
                const auto saved=QDir(home()).entryList({"Report-*.csv"},QDir::Files,QDir::Time);
                ensure(!saved.empty(),"CSV export");
                const auto path=home()+"/"+saved.first();
                w.openFile(path);
                ensure(w.record.unit(w.channel())=="mV"&&w.record.events(w.channel(),0,.006)==edges,"CSV round trip");
                save(path,load(path)+"\n");
                w.openFile(path);
                ensure(w.record.unit(w.channel())=="a.u."&&!w.record.spikes(w.channel()),"stale CSV metadata ignored");
                log("DONE");std::_Exit(0);
            }
            if(mode=="state-audit"){
                int failures=0;
                auto soft=[&](bool ok,QString msg){
                    log((ok?"OK ":"FAIL ")+msg);
                    if(!ok)++failures;
                };
                // 1. Run -> Pause -> Step -> Stop -> Run + L1/L2 checks on Fig5
                pick("Fig5");
                w.view->setCurrentIndex(5);QTest::qWait(50);
                auto* untilBtn=w.findChild<QToolButton*>("untilMenu");
                auto* exportBtn=w.findChild<QToolButton*>("exportMenu");
                auto* repeatArt=w.findChild<QPushButton*>("repeatArticle");
                auto* replayBtn=w.findChild<QPushButton*>("replayToggle");
                auto* startSer=w.findChild<QPushButton*>("startSeries");
                auto* contSer=w.findChild<QPushButton*>("continueSeries");
                auto* repPt=w.findChild<QPushButton*>("repeatPoint");
                soft(untilBtn && untilBtn->isEnabled(),"L1 untilMenu enabled on model");
                soft(exportBtn && exportBtn->isEnabled(),"L1 exportMenu enabled on model");
                soft(repeatArt && repeatArt->isEnabled(),"L1 repeatArticle enabled on model");
                soft(startSer && startSer->isEnabled(),"L1 startSeries enabled on model");
                soft(contSer && !contSer->isEnabled(),"L5 continueSeries disabled before start");
                soft(repPt && !repPt->isEnabled(),"L5 repeatPoint disabled before start");

                w.duration->setValue(50);
                QTest::mouseClick(w.step,Qt::LeftButton);
                wait([&]{return w.paused||!w.process;});
                soft(w.paused && w.record.count()==1,"paused after 1 step");
                soft(w.play->isEnabled() && w.step->isEnabled() && w.stop->isEnabled(),"paused toolbar active");
                soft(!w.reset->isEnabled() && !repeatArt->isEnabled() && !startSer->isEnabled(),"disabled destructive actions while paused");
                soft(!exportBtn->isEnabled(),"exportMenu disabled while running/paused");
                // L2: diagram edit blocked during active run
                auto beforePos=w.diagram->canvas->positions();
                auto movedPos=beforePos;
                if(!movedPos.isEmpty())movedPos.first()+=QPointF(25,25);
                w.diagram->edit(movedPos);
                soft(w.diagram->canvas->positions()==beforePos,"L2 diagram edit blocked while process active");

                soft(w.play->text()==trLab("Продолжить","Resume"),"pause clearly offers resume");
                QTest::mouseClick(w.stop,Qt::LeftButton);
                soft(!w.process || (!w.play->isEnabled()&&!w.stop->isEnabled()&&!w.step->isEnabled()&&!untilBtn->isEnabled()),
                     "no commands sent to closing worker");
                wait([&]{return !w.process;});
                soft(w.play->text()==trLab("Пуск","Run"),"start restored after shutdown");
                soft(w.play->isEnabled() && w.step->isEnabled() && untilBtn->isEnabled() && exportBtn->isEnabled() && repeatArt->isEnabled() && startSer->isEnabled(),
                     "post-stop all launch/export buttons restored");

                // Resume with a full packet in flight, then stop before Qt
                // dispatches the worker reply. The earlier paused case stays separate.
                w.speed->setCurrentIndex(0);
                w.launch("step");wait([&]{return w.paused||!w.process;});
                const int queued=w.record.count()+w.packet;
                w.launch();
                soft(w.busy&&!w.paused,"packet requested");
                w.cancel();
                w.setStatus("transient message");
                bool stableStop=true;
                wait([&]{
                    if(w.process)stableStop&=w.status->text().startsWith(trLab("Остановка","Stopping"))&&
                        !w.play->isEnabled()&&!w.stop->isEnabled();
                    return !w.process;
                });
                Trace stopped;stopped.open(w.directory+"/trace");
                soft(stableStop&&w.status->text().startsWith(trLab("Остановлено","Stopped")),
                     "pending status until the final packet");
                soft(stopped.count()==queued&&stopped.data==w.record.data&&
                     json(w.directory+"/experiment.json")["state"]==trLab("Прервано","Stopped"),
                     "last packet saved without truncation");

                // Restart after stop
                w.duration->setValue(5);
                QTest::mouseClick(w.play,Qt::LeftButton);
                wait([&]{return !w.process;});
                soft(w.record.count()>0,"run after stop produced trace");
                soft(replayBtn && replayBtn->isEnabled(),"L4 replayToggle enabled with trace");

                // 2. L4: Replay auto-stops on setReference & openFile
                w.replay.start(40);
                soft(w.replay.isActive(),"L4 replay started");
                w.archive(home()+"/audit-valid");
                w.openFile(home()+"/audit-valid/experiment.json");
                soft(!w.replay.isActive(),"L4 replay stopped on openFile");

                // 3. L3: Corrupted archive preserves current active experiment atomically
                auto prevCard=w.card["name"].toString();
                auto prevFile=w.model.file;
                auto prevCount=w.record.count();
                auto corruptDir=home()+"/audit-corrupt";
                w.archive(corruptDir);
                QFile::remove(corruptDir+"/base/Model_00.xml");
                bool threw=false;
                try{w.openFile(corruptDir+"/experiment.json");}
                catch(const std::exception&){threw=true;}
                soft(threw,"L3 corrupted archive threw error");
                soft(w.card["name"].toString()==prevCard && w.model.file==prevFile && w.record.count()==prevCount,
                     "L3 corrupted archive preserved active experiment");

                // 4. L5: Mid-series stop restores model & enables continueSeries
                w.view->setCurrentIndex(3);w.duration->setValue(8);
                auto origDelay=w.model.get("PGenerator.Delay");
                w.series.x->setCurrentText("PGenerator.Delay");w.series.xs->setText("0.001 0.002 0.003");
                w.series.y->setCurrentIndex(0);
                w.startSeries();
                // Cancel on the first acknowledged packet, not on a timer that
                // might fire before the worker has sent any data.
                auto* firstWorker=w.process;
                const auto stoppedDir=w.directory;
                const auto baseRun=w.series.originalRun;
                QString stoppedId;
                QObject observer;
                QObject::connect(firstWorker,&QProcess::readyReadStandardOutput,&observer,[&]{
                    if(w.process==firstWorker&&w.record.count()&&stoppedId.isEmpty()){
                        stoppedId=w.record.id;w.cancel();
                    }
                });
                wait([&]{return !w.process;});
                soft(w.model.get("PGenerator.Delay")==origDelay,"L5 mid-series stop restored base parameter");
                soft(!stoppedId.isEmpty()&&baseRun.count()&&w.record.id==baseRun.id&&
                     w.record.data==baseRun.data&&w.directory.isEmpty(),"L5 stop restored base trace and cleared point directory");
                Project stoppedModel;stoppedModel.open(stoppedDir+"/model/project.ini");
                Trace stoppedPoint;stoppedPoint.open(stoppedDir+"/trace");
                soft(stoppedPoint.count()&&json(stoppedDir+"/experiment.json")["runId"].toString()==stoppedId&&
                     stoppedModel.get("PGenerator.Delay").toDouble()==.001,"L5 interrupted trace retained with its point model");
                w.archive(home()+"/paused-series");w.openFile(home()+"/paused-series/experiment.json");
                soft(w.record.id==baseRun.id&&w.record.data==baseRun.data&&w.model.get("PGenerator.Delay")==origDelay,
                     "L5 portable paused series reopens with the base trace");
                soft(contSer->isEnabled(),"L5 continueSeries enabled after mid-series stop");

                // 5. L1: CSV without model disables model-dependent buttons
                w.view->setCurrentIndex(0);
                w.exportData("CSV");
                auto csvs=QDir(home()).entryList({"Report-*.csv"},QDir::Files);
                soft(!csvs.isEmpty(),"CSV exported for no-model check");
                if(!csvs.isEmpty()){
                    w.importData(home()+"/"+csvs.last(),false);
                    soft(w.model.file.isEmpty(),"L1 CSV import has no model");
                    soft(!w.play->isEnabled() && !w.step->isEnabled() && !untilBtn->isEnabled() && !repeatArt->isEnabled() && !startSer->isEnabled(),
                         "L1 model actions disabled without model");
                    soft(exportBtn->isEnabled(),"L1 exportMenu still enabled for CSV trace");
                    emit exportBtn->menu()->aboutToShow();
                    bool projectIniDisabled=false;
                    for(auto* a:exportBtn->menu()->actions())
                        if(a->text()=="project.ini")projectIniDisabled=!a->isEnabled();
                    soft(projectIniDisabled,"L1 project.ini disabled without model");
                }

                // A manual pair and the cursor must survive a filter change.
                pick("Fig5");
                w.cmp.signal->setCurrentText("IaF.Output[0]");
                w.cmp.other->setCurrentText("CSNM.Output[0]");
                w.seek(.112);
                const int tick=w.cursor->value();
                w.cmp.group->setCurrentIndex(2);
                soft(tick>0&&w.cursor->value()==tick&&w.cmp.signal->currentText()=="IaF.Output[0]"&&
                     w.cmp.other->currentText()=="CSNM.Output[0]","comparison keeps reference and tick");

                auto sampleFile=[](QString name,QByteArray bytes){
                    auto file=home()+"/"+name+".csv";save(file,bytes);return file;
                };
                auto measurements=sampleFile("lane-input","t0,t1,RunV,RunW\n0,0.001,0,9\n0.001,0.002,1,6\n");
                auto comparator=sampleFile("lane-reference","t0,t1,RefV,RefW\n0,0.001,0,9\n0.001,0.002,1,6\n");
                w.openFile(measurements);w.setReference(comparator);
                soft(w.cmp.other->currentIndex()==-1&&!w.snapshot()["metrics"].toObject().contains("RMSE"),
                     "unrelated names do not compare implicitly");
                w.cmp.other->setCurrentText("RefV");
                w.plot->pinnedLanes.append("RunV");
                w.cmp.signal->setCurrentText("RunW");
                soft(w.cmp.other->currentIndex()==-1,"unmapped signal does not inherit reference");
                w.cmp.other->setCurrentText("RefW");w.cmp.difference->setChecked(true);
                auto visible=w.plot->channels();
                soft(visible==QVector<int>({3,2})&&w.referenceChannel(3)==3&&w.referenceChannel(2)==2&&
                     w.snapshot()["metrics"].toObject()["RMSE"].toString()=="0",
                     "RunW-RefW and pinned RunV-RefV are independent");
                w.exportData("HTML");
                auto html=QDir(home()).entryList({"Report-*.html"},QDir::Files,QDir::Time);
                soft(!html.isEmpty()&&load(home()+"/"+html.first()).contains("RunW / RefW"),"report uses active pair");
                w.cmp.difference->setChecked(false);

                auto duplicate=sampleFile("duplicate","t0,t1,U,U\n0,0.001,9,31\n0.001,0.002,10,32\n");
                w.openFile(duplicate);w.cmp.signal->setCurrentIndex(1);
                const auto runId=w.record.id;
                soft(w.channel()==3&&w.record.val(0,w.channel())==31&&w.record.val(1,w.channel())==32&&
                     w.cmp.signal->itemText(0)!=w.cmp.signal->itemText(1),"duplicate headings have distinct columns");
                soft(w.saveButton->isEnabled()&&w.saveCopyAction->isEnabled()&&!w.reset->isEnabled(),"CSV save and shortcut enabled");
                w.notes->setPlainText("CSV draft");
                if(qEnvironmentVariableIsSet("NMSDK_LAB_TEST")){
                    const auto previous=qgetenv("NMSDK_LAB_HOME");
                    qputenv("NMSDK_LAB_HOME",duplicate.toUtf8());
                    const bool denied=!main->canExit();
                    qputenv("NMSDK_LAB_HOME",previous);
                    soft(denied&&w.changed&&w.notes->toPlainText()=="CSV draft","failed draft blocks exit");
                }
                ensure(main->canExit()&&!w.changed,"CSV exit saved draft");
                const auto draft=w.status->toolTip()+"/experiment.json";
                w.openFile(draft);
                soft(w.record.id==runId&&w.channel()==3&&w.record.val(1,w.channel())==32&&
                     w.notes->toPlainText()=="CSV draft","draft reopens at original column with notes");

                // Check numerical boundaries separately from widget formatting.
                auto trace=[](QString unit,QVector<double> values){
                    Trace t;t.init({{"hz",1000},{"columns",QJsonArray{"t0","t1","U"}},{"units",QJsonObject{{"U",unit}}}});
                    t.data=values;return t;
                };
                auto continuous=trace("V",{0,.001,0,.001,.002,1,.002,.003,2,.003,.004,10});
                auto shortRef=trace("V",{0,.001,0,.001,.002,1});
                for(auto end:{.002,.004}){
                    auto result=measure(continuous,2,0,end+1e-13,&shortRef,2);
                    soft(result.matched==2&&result.rms==0&&result.attenuation==1&&result.peakDelay==0&&
                         result.commonFirst==.001&&result.commonLast==.002&&result.maximum==(end==.004?10:1),
                         "common interval controls all comparisons, local extrema retained");
                }
                auto spikes=trace("pulse",{0,.001,0,.001,.002,1,.002,.003,0});
                auto later=trace("pulse",{.1,.101,0,.101,.102,1,.102,.103,0});
                auto disjoint=measure(spikes,2,0,1.,&later,2);
                soft(disjoint.count==1&&std::isnan(disjoint.missed)&&std::isnan(disjoint.extra),
                     "disjoint measurements do not count misses");
                auto same=measure(spikes,2,0,1.,&spikes,2);
                soft(same.missed==0&&same.extra==0,"identical events");
                w.record=spikes;w.reference=later;w.bindTrace();
                w.moveEvent(1);
                soft(w.cursor->value()==1&&w.timeAt()==.002&&w.record.val(w.cursor->value(),w.channel())==1,
                     "event navigation points to the exact rising sample");
                w.cursor->setValue(2);w.moveEvent(-1);
                soft(w.cursor->value()==1,"previous event stays at the recorded row");
                w.record=continuous;w.reference=trace("mV",{0,.001,0,.001,.002,1000});w.bindTrace();
                soft(!w.cmp.difference->isEnabled()&&!w.cmp.difference->isChecked()&&w.cmp.coverage->text().contains("mV"),
                     "unit mismatch explains disabled comparison");
                pick("Fig5");w.view->setCurrentIndex(3);
                w.series.response->setCurrentText("CSNM.Output[0]");
                w.series.x->setCurrentText("PGenerator.Delay");w.series.xs->setText(".015 .060");
                w.series.metric->setCurrentIndex(3);
                w.series.chart->repaint();
                bool incompatible=false;
                try{w.startSeries();}catch(const std::exception&){incompatible=true;}
                soft(incompatible&&!w.process&&w.series.plan.isEmpty(),"no spike count for a continuous potential");
                w.series.metric->setCurrentIndex(0);
                // 6. C1: ExperimentCatalog History tab search Enter safety
                w.showHome();QTest::qWait(30);
                w.catalog.kind->setCurrentIndex(4);QTest::qWait(30);
                w.catalog.search->setText("definitely-no-history-9999");
                QTest::keyClick(w.catalog.search,Qt::Key_Return);QTest::qWait(30);
                soft(w.stack->currentWidget()==w.landing,"C1 catalog empty history search stays home");
                w.catalog.search->clear();

                ensure(failures==0,QString("NeuronLab state-audit failures=%1").arg(failures));
                log("DONE");std::_Exit(0);
            }
            if(mode=="sweep"||mode=="stop-notify"||mode=="stop-load"){
                auto& cat=w.catalog;
                cat.kind->setCurrentIndex(2);
                if(cat.showAllVariants)cat.showAllVariants->setChecked(true);
                ensure(cat.configs->rowCount()==68,"68 NeuronLab configs for sweep");
                const int jobIdx=qEnvironmentVariableIntValue("LAB_JOB");
                const int jobsTotal=qMax(1,qEnvironmentVariableIntValue("LAB_JOBS"));
                int passed=0,failed=0;
                for(int i=0;i<cat.configs->rowCount();++i){
                    auto key=cat.configs->item(i,2)->text();
                    if(mode=="sweep" ? i%jobsTotal!=jobIdx : key!="CableNeuronMulti_II_Lengths")continue;
                    QString err;
                    try{
                        cat.configs->setCurrentCell(i,1);
                        w.openEntry();
                        QTest::qWait(25);
                        if(w.model.file.isEmpty())err="model not loaded";
                        else if(w.diagram->canvas->nodes.isEmpty())err="diagram empty";
                        else if(w.reference.count()<=0)err="reference missing";
                        else if(!w.play->isEnabled() || !w.step->isEnabled())err="play/step disabled on open";
                        else{
                            QTest::mouseClick(w.step,Qt::LeftButton);
                            QElapsedTimer clock;clock.start();
                            while(!w.paused && w.process && clock.elapsed()<30000)QTest::qWait(15);
                            if(w.process && !w.paused)err="step timeout ("+w.status->text().right(120)+")";
                            else if(w.record.count()<1)err="step produced 0 ticks ("+w.status->text().right(120)+")";
                            else{
                                if(w.process)err=checkStepStop(w,key,mode=="stop-notify");
                                else if(mode!="sweep")err="expected paused worker";
                                if(err.isEmpty()&&(!w.play->isEnabled() || !w.step->isEnabled()))err="post-stop dead state";
                                if(err.isEmpty()){
                                    for(int vi:{0,2,4,5}){w.view->setCurrentIndex(vi);QApplication::processEvents();}
                                    if(!w.play->isEnabled() || !w.step->isEnabled())err="view switch disabled play/step";
                                }
                            }
                        }
                    }catch(const std::exception& e){
                        err=QString::fromUtf8(e.what());
                    }
                    if(err.isEmpty()){++passed;log("SWEEP_OK "+key);}
                    else{++failed;log("FAIL SWEEP "+key+" : "+err);}
                    if(w.process){w.cancel();wait([&]{return !w.process;});}
                    w.showHome();QApplication::processEvents();
                }
                log(QString("SWEEP_SUMMARY passed=%1 failed=%2").arg(passed).arg(failed));
                ensure(failed==0&&(mode=="sweep"||passed==1),QString("NeuronLab sweep worker %1 failed=%2").arg(jobIdx).arg(failed));
                log("DONE");std::_Exit(0);
            }
            if(mode=="matrix"||mode=="inventory"){
                int n=0;
                for(auto v:w.catalog.data["projects"].toArray()){
                    ++n;auto key=v.toObject()["name"].toString();
                    if(mode=="matrix" && (n-1)%qMax(1,qEnvironmentVariableIntValue("LAB_JOBS"))!=qEnvironmentVariableIntValue("LAB_JOB"))continue;
                    try{
                        pick(key);ensure(w.reference.count()>0,"reference "+key);
                        if(mode=="matrix"){
                            w.duration->setValue(w.reference.val(w.reference.count()-1,1)*1e3);
                            w.launch();wait([&]{return !w.process;});
                            auto bytes=QByteArray::fromRawData(reinterpret_cast<const char*>(w.record.data.constData()),int(w.record.data.size()*8));
                            log("RESULT "+key+" "+QString::number(w.record.count())+" "+QString::fromLatin1(QCryptographicHash::hash(bytes,QCryptographicHash::Sha256).toHex())+" "+w.status->text().right(180));
                        }
                    }catch(std::exception& e){log("ERROR "+key+" "+QString::fromUtf8(e.what()));}
                }
                std::_Exit(0);
            }
            if(mode=="presets" || mode=="sweeps" || mode=="pairTiming"){
                QStringList names={"Fig5","Fig5","Fig5","Fig5","N02Rate","N05Return","N02Pace","CableNeuronMulti","Fig5","N02Six"};
                for(int i=mode=="pairTiming"?10:1;i<=names.size();++i){
                    pick(names[i-1]);w.view->setCurrentIndex(3);w.series.preset->setCurrentIndex(i);
                    if(i==1){w.cmp.left->setValue(105);w.cmp.right->setValue(200);}
                    w.seriesPreset();
                    for(int j=2;j<w.reference.names.size();++j){
                        if(w.reference.time(0,j)!=w.reference.val(0,w.reference.input(j)?0:1))ensure(false,"channel time");
                    }
                    ensure(w.left()==0 && std::abs(w.right()*1000.-w.duration->value())<1.e-6,"preset window "+QString::number(i));
                    if(mode=="sweeps" || mode=="pairTiming"){
                        QTimer timer;
                        QEventLoop loop;
                        QElapsedTimer clock;
                        QVector<qint64> intervals;
                        qint64 last=0;
                        int idle=0;
                        timer.setTimerType(Qt::PreciseTimer);
                        QObject::connect(&timer,&QTimer::timeout,&loop,[&]{
                            const auto now=clock.nsecsElapsed();
                            intervals.append(now-last);
                            last=now;
                            idle=(w.process || w.series.index>=0) ? 0 : idle+1;
                            if(idle>=3 || now>240000000000LL)loop.quit();
                        });
                        clock.start();
                        timer.start(20);
                        w.startSeries();
                        loop.exec();
                        timer.stop();
                        auto points=w.series.plan["points"].toArray();
                        int complete=0,finite=0;
                        for(auto p:points){
                            if(p.toObject()["done"].toBool())++complete;
                            if(std::isfinite(p.toObject()["value"].toDouble(NAN)))++finite;
                        }
                        std::sort(intervals.begin(),intervals.end());
                        log(QString("SWEEP %1 %2 %3 %4 %5 %6 %7 %8 %9")
                            .arg(i).arg(names[i-1]).arg(complete).arg(finite).arg(points.size()).arg(clock.elapsed())
                            .arg(intervals.size()).arg(intervals.at((intervals.size()*95-1)/100)).arg(intervals.last()));
                        if(i==1){
                            auto measured=[&](int k){return points.at(k).toObject()["value"].toDouble(NAN);};
                            ensure(complete==4 && finite==2 && measured(0)>2 && measured(0)<2.3 &&
                                   measured(1)>10 && measured(1)<11 && std::isnan(measured(2)) && std::isnan(measured(3)), "Fig5 latency and absent spikes");
                        }
                        if(complete!=points.size())log("FAIL "+w.status->text().right(200));
                        if(w.process)std::_Exit(42);
                        continue;
                    }
                    w.series.xs->setText(w.series.xs->text().section(' ',0,0));
                    w.series.ys->setText(w.series.ys->text().section(' ',0,0));
                    w.duration->setValue(5);
                    log("PRESET "+QString::number(i)+" "+w.series.x->currentText()+" "+w.series.y->currentText()+" "+(w.series.response->currentText().isEmpty()?w.cmp.signal->currentText():w.series.response->currentText()));
                    w.startSeries();
                    wait([&]{return !w.process;});
                    ensure(w.series.plan["points"].toArray().first().toObject()["done"].toBool(),"preset "+QString::number(i));
                }
                log("DONE");std::_Exit(0);
            }
            auto& cat=w.catalog;
            shot("home");
            for(int i=0;i<6;++i){
                cat.list->setCurrentRow(i);
                auto paper=cat.data["publications"].toArray()[i].toObject();
                ensure(cat.abstractText->toPlainText().contains(paper["citation"].toString())&&cat.experiments->rowCount()==paper["experiments"].toObject().size(),"citation "+QString::number(i));
                for(int j=0;j<cat.experiments->rowCount();++j){
                    cat.experiments->setCurrentCell(j,1);
                    ensure(cat.variant->count()>0&&cat.detail->toPlainText().size()>220,"variants "+QString::number(j));
                }
            }
            cat.list->setCurrentRow(0);
            cat.experiments->setCurrentCell(1,1);
            cat.variant->setCurrentIndex(2);
            ensure(cat.variant->currentData()=="Fig6_S3","specific variant");
            QTest::mouseClick(cat.explore,Qt::LeftButton);
            ensure(w.card["name"]=="Fig6_S3"&&w.article.lesson->currentData()=="106","specific paper link");
            w.showHome();
            cat.search->setText("N02Tree");ensure(cat.list->count()==1&&cat.variant->currentData()=="N02Tree","paper search");
            cat.search->clear();cat.kind->setCurrentIndex(1);
            ensure(cat.list->count()==18,"18 topics");
            for(int i=0;i<18;++i){
                cat.list->setCurrentRow(i);w.openEntry();
                ensure(w.article.lesson->currentIndex()>=0&&w.reference.count()&&w.article.text->toPlainText().size()>100,"lesson "+QString::number(i));
                w.showHome();
            }
            cat.kind->setCurrentIndex(2);
            ensure(cat.configs->rowCount()>=45 && cat.configs->rowCount()<68,"filtered key lab configurations");
            if(cat.showAllVariants)cat.showAllVariants->setChecked(true);
            ensure(cat.configs->rowCount()==68,"68 configurations");
            if(mode=="catalog"){
                for(int i=0;i<68;++i){
                    cat.configs->setCurrentCell(i,1);
                    cat.details->setCurrentIndex(1);
                    auto text=cat.readme->toPlainText();
                    auto key=cat.configs->item(i,2)->text();
                    ensure(!text.contains("<!--")&&!text.contains("**")&&!text.contains("## ")&&text.size()>500&&
                        !cat.readme->document()->rootFrame()->childFrames().isEmpty()&&cat.detail->toPlainText().contains(key),"render "+key);
                }
                cat.details->setCurrentIndex(0);
                cat.configs->setCurrentCell(12,1);
                shot("configs");
                cat.details->setCurrentIndex(1);shot("markdown");cat.details->setCurrentIndex(0);
                cat.search->setText("CableNeuronMulti");
                ensure(cat.configs->item(0,0)->text()=="13","fixed number");
                cat.search->setText("unknown888888");ensure(!cat.explore->isEnabled()&&!cat.favourite->isEnabled(),"empty");
                cat.search->setText("N02Six");
                ensure(cat.configs->rowCount()==1,"unique match");
                QTest::mouseClick(cat.favourite,Qt::LeftButton);
                cat.search->clear();cat.kind->setCurrentIndex(3);
                ensure(cat.configs->rowCount()==1&&cat.configs->item(0,2)->text()=="N02Six","favourite");
                QTest::mouseClick(cat.favourite,Qt::LeftButton);ensure(!cat.explore->isEnabled(),"removed");
                cat.kind->setCurrentIndex(0);cat.list->setCurrentRow(1);shot("paper");
                cat.kind->setCurrentIndex(1);shot("topics");
                cat.kind->setCurrentIndex(2);cat.search->setText("Fig6_S4");
                QTest::keyClick(cat.configs,Qt::Key_Return);
                ensure(w.card["name"]=="Fig6_S4","keyboard");
                ensure(main->width()<=qEnvironmentVariableIntValue("LAB_WIDTH")&&main->height()<=qEnvironmentVariableIntValue("LAB_HEIGHT"),"window bounds");
                log("SIZE "+QString::number(main->width())+" "+QString::number(main->height())+" "+num(main->devicePixelRatioF()));
                log("DONE");std::_Exit(0);
            }
            for(auto key:{"Fig5","N02Tree","N02Six","N05Edges","CableNeuronMulti"}){
                pick(key);shot(key);
            }
            pick("Fig5");w.view->setCurrentIndex(4);w.explain();shot("article");
            QTest::mouseClick(w.findChild<QPushButton*>("matlab"),Qt::LeftButton);
            ensure(w.reference.origin.contains("Simulink")&&w.reference.count()==2402,"Simulink irregular");
            pick("Fig5");
            if(mode=="visual"){
                w.view->setCurrentIndex(3);shot("series");
                ensure(main->width()<=qEnvironmentVariableIntValue("LAB_WIDTH")&&main->height()<=qEnvironmentVariableIntValue("LAB_HEIGHT"),"window bounds");
                log("SIZE "+QString::number(main->width())+" "+QString::number(main->height())+" "+num(main->devicePixelRatioF()));
                std::_Exit(0);
            }
            w.view->setCurrentIndex(0);w.duration->setValue(120);
            QTest::qWait(50);stable();
            QTest::mouseClick(w.step,Qt::LeftButton);
            wait([&]{return w.paused||!w.process;});ensure(w.record.count()==1,"step "+w.status->text().right(300));
            stable();QTest::mouseClick(w.play,Qt::LeftButton);wait([&]{return !w.process;});
            stable();ensure(w.record.count()==960,"960 ticks "+w.status->text());w.view->setCurrentIndex(2);shot("compare");
            auto id=w.record.col("CSNM.Output[0]");
            auto matched=measure(w.record,id,0,.12,&w.reference,w.reference.col("CSNM.Output[0]"));
            ensure(matched.rms==0 && matched.maxError==0,"identity signal error");
            w.seek(.102);ensure(std::abs(w.timeAt()-.102)<.000126,"synchronized cursor");
            auto path=w.directory;w.openFile(path+"/experiment.json");ensure(w.record.count()==960,"reopened");
            w.exportData("HTML");w.exportData("CSV");w.exportData("SVG");w.exportData("PNG");w.exportData("Excel XML");w.exportData("PDF");
            auto csv=QDir(home()).entryList({"Report-*.csv"},QDir::Files);
            ensure(!csv.empty(),"CSV export");w.importData(home()+"/"+csv.last(),false);
            ensure(w.record.count()==960&&w.record.col("CSNM.Output[0]")>=2,"CSV import");
            pick("SingleComparison");auto& e=w.editor;e.nodes->setCurrentText("NSingle.Soma1");e.action->setCurrentIndex(1);w.transform();
            ensure(paths(w.model.model).contains("NSingle.Dendrite1_1"),"elongate");w.undo(false);w.undo(true);
            e.nodes->setCurrentText("NSingle.Dendrite1_1");e.action->setCurrentIndex(3);w.transform();
            e.source->setCurrentText("PGenerator");e.dest->setCurrentText("NSingle.Dendrite1_1.ExcSynapse2");e.action->setCurrentIndex(6);w.transform();
            row(w.stim.pulses,{"1","1","1"});w.applyStimulus();w.duration->setValue(8);run();
            int col=w.record.col("PGenerator.Output");ensure(col>=2 && w.record.events(col,0,.008).size()==1,"one pulse");
            shot("changed");
            e.nodes->setCurrentText("NSingle.Dendrite1_1");e.action->setCurrentIndex(1);w.transform();
            auto tip=e.nodes->currentText();ensure(tip=="NSingle.Dendrite1_2","branch");
            e.action->setCurrentIndex(5);w.transform();ensure(node(w.model.model,tip).isNull(),"remove leaf");
            w.duration->setValue(3);run();
            pick("SingleComparison");e.nodes->setCurrentText("NSingle");e.action->setCurrentIndex(0);w.transform();
            e.source->setCurrentText("NSingle");e.dest->setCurrentText("Cell1");e.action->setCurrentIndex(7);w.transform();w.duration->setValue(4);run();
            pick("Fig5");w.view->setCurrentIndex(3);w.duration->setValue(10);
            w.series.x->setCurrentText("PGenerator.Delay");w.series.xs->setText("0.001 0.003");
            w.series.y->setCurrentText("PGenerator.Amplitude");w.series.ys->setText("1 0.5");w.startSeries();
            w.cancel();wait([&]{return !w.process;});w.runPoint();
            wait([&]{return !w.process&&w.series.plan["points"].toArray().last().toObject()["done"].toBool();});
            shot("matrix");w.series.family->setChecked(true);ensure(w.series.curves.size()==4,"family");shot("family");w.openPoint(0);ensure(w.record.count()==80,"point");
            w.archive(home()+"/portable","portable");w.openFile(home()+"/portable/experiment.json");w.openPoint(1);
            ensure(w.record.count()==80 && w.model.get("PGenerator.Amplitude").toDouble()==.5,"series reload");
            pick("Fig5");w.view->setCurrentIndex(0);
            w.duration->setValue(12);
            w.change([](Project& p){p.set("PGenerator.Amplitude","2");p.set("PGenerator.Delay","0.001");});
            w.launch();const auto failedRun=w.directory;wait([&]{return !w.process;});
            ensure(!failedRun.isEmpty() && load(failedRun+"/error.log").contains("ConfigurationValid"),"diagnostic kept in failed run");
            ensure(w.record.count()==0&&w.status->text().contains("ConfigurationValid")&&w.model.get("PGenerator.Amplitude").toDouble()==1.,"rejected invalid amplitude and restored copy");
            w.change([](Project& p){p.set("PGenerator.Delay","0.103");});
            w.launch();w.cancel();wait([&]{return !w.process;});
            ensure(w.model.get("PGenerator.Delay").toDouble()==.103 && w.record.count()==0,
                   "stop before first sample preserves edits");
            w.undo(false);
            w.duration->setValue(150);w.launch("input");wait([&]{return w.paused||!w.process;});
            ensure(w.paused&&w.record.count()>790&&w.record.count()<825,"pause on edge");
            w.cancel();wait([&]{return !w.process;});
            w.view->setCurrentIndex(3);w.series.y->setCurrentIndex(0);w.series.x->setCurrentText("PGenerator.Delay");
            w.series.xs->setText(".002 .003");w.duration->setValue(6);w.startSeries();
            wait([&]{return !w.process&&w.series.plan["points"].toArray().last().toObject()["done"].toBool();});
            ensure(w.series.rows->rowCount()==2,"1D");
            log("DONE");std::_Exit(0);
        }catch(std::exception& e){log("FAIL "+QString::fromUtf8(e.what()));std::_Exit(43);}
    });
}
}

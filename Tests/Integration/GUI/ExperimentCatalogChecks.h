#pragma once
#include "UiDensity.h"
#include <QTest>
#include <QSignalSpy>
#include "UHelpWindow.h"
#include <QCompleter>
namespace scenario_test {
inline void studies(QWidget* window,RDK::UApplication& app){
    auto* home=dynamic_cast<NMSDK::experiments::ExperimentHomeWidget*>(window->findChild<QWidget*>("trainingHome"));
    check(home && home->isVisible(),"catalog visible");
    auto scale=qEnvironmentVariable("QT_SCALE_FACTOR").toDouble();
    auto host=dynamic_cast<StructuralTrainingMainWindow*>(window);
    auto mode=qEnvironmentVariable("STUDY_JOB");
    auto key=qEnvironmentVariable("STUDY_KEY","epoch-51-61");
    NMSDK::Gui::UiDensityController::instance()->setMode(
        qEnvironmentVariableIsSet("STUDY_AUTO")?NMSDK::Gui::UiDensity::Auto:
        qEnvironmentVariableIsSet("STUDY_COMPACT")?NMSDK::Gui::UiDensity::Compact:NMSDK::Gui::UiDensity::Normal);
    if(qEnvironmentVariableIsSet("STUDY_FONT")){QFont font=qApp->font();font.setPointSize(13);qApp->setFont(font);}
    auto watch=new QTimer(qApp);
    QObject::connect(watch,&QTimer::timeout,qApp,[]{
        auto* current=QApplication::activeModalWidget();
        if(current && (current->objectName()=="trainingSaveQuestion" || current->objectName()=="designerSaveQuestion")){
            auto* buttons=current->findChild<QDialogButtonBox*>();
            check(buttons && buttons->button(QDialogButtonBox::Discard),"discard in test copy");
            buttons->button(QDialogButtonBox::Discard)->click();
            return;
        }
        if(auto dialog=qobject_cast<QMessageBox*>(current)){
            record("message "+dialog->text());
            if(auto discard=dialog->button(QMessageBox::Discard))discard->click();
            else check(false,"unexpected modal");
        }
    });
    watch->start(40);
    window->showNormal();
    window->resize(qRound(qEnvironmentVariableIntValue("STUDY_WIDTH")/scale),
                   qRound(qEnvironmentVariableIntValue("STUDY_HEIGHT")/scale));
    QTest::qWait(125);
    auto shot=[&](QString name){
        QTest::qWait(65);
        check(window->grab().save(path()+"/"+name+".png"),name);
        for(auto* b:window->findChildren<QPushButton*>()){
            if(!b->isVisibleTo(window)||b->text().isEmpty())continue;
            auto label=b->text().remove('&');
            const int needed=b->fontMetrics().horizontalAdvance(label)+(b->menu()?14:0)+8;
            if(needed>b->width())record("CLIP "+b->objectName()+" "+label+QString(" %1/%2").arg(needed).arg(b->width()));
            for(auto sibling:b->parentWidget()->findChildren<QPushButton*>(QString(),Qt::FindDirectChildrenOnly))
                if(b!=sibling && sibling->isVisibleTo(window))check(!b->geometry().intersects(sibling->geometry()),"no overlap "+label);
        }
    };
    check(home->list->count()==6,"six papers");
    int previousYear=9999;
    for(int i=0;i<home->list->count();++i){
        auto year=home->list->item(i)->data(Qt::UserRole).toMap()["year"].toInt();
        check(year>0 && year<=previousYear,"descending years");
        previousYear=year;
    }
    check(home->data["projects"].toArray().size()==272,"272 entries");
    record(QString("window %1x%2 scale %3").arg(window->width()).arg(window->height()).arg(window->devicePixelRatioF()));
    if(mode=="visual"){
        shot("publication");
        home->kind->setCurrentIndex(1);check(home->list->count()==14,"all topics");shot("topics");
        home->modelFilter->setCurrentText("NClassifier");check(home->list->count()>0&&home->list->count()<14,"model filter");
        home->modelFilter->setCurrentIndex(0);
        home->kind->setCurrentIndex(2);home->details->setCurrentIndex(1);shot("configuration");
        home->search->setText("epoch-51-61");check(home->configs->rowCount()==1,"unique search");
        QTest::qWait(70);
        auto beforeFavourite=home->favourite->geometry(),beforeOpen=home->explore->geometry();
        home->favourite->click();QTest::qWait(70);
        check(home->favourite->geometry()==beforeFavourite && home->explore->geometry()==beforeOpen,"stable favourite");
        home->kind->setCurrentIndex(3);check(home->configs->rowCount()==1,"favourite");
        home->favourite->click();check(home->configs->rowCount()==0,"remove favourite");
        home->search->clear();
    }
    home->kind->setCurrentIndex(2);
    check(home->configs->rowCount()>=40 && home->configs->rowCount()<272,"filtered key configurations");
    if(home->showAllVariants)home->showAllVariants->setChecked(true);
    check(home->configs->rowCount()==272,"configuration count");
    auto openRow=[&](int row){
        auto name=home->configs->item(row,2)->text();record("open "+name);
        home->configs->setCurrentCell(row,1);home->explore->click();
        QApplication::processEvents();
        auto work=host->findChild<StructuralTrainingWorkspace*>();
        auto reason=host->statusBar()->currentMessage();
        check(work && work->isVisible() && work->ready() && app.GetProjectOpenFlag(),name+" ready "+reason);
        auto file=QString::fromLocal8Bit(app.GetProjectPath().c_str());
        check(file.contains("Users") && QFileInfo::exists(file+"/catalog-link.json"),"isolated "+name);
        auto status=work->findChild<QLabel*>("trainingStatus");
        check(status->property("state")!="error",status->text());
        auto side=work->findChild<QTabWidget*>("studyTabs");
        check(side && side->currentIndex()==0,"initial patterns");
        auto card=home->findCard(name);
        if(card.contains("target")){
            auto patterns=work->findChild<PatternDatasetWidget*>();
            check(patterns->data().rows.front().id==card["target"].toString().toStdString(),"target");
            auto subject=work->subject();
            auto view=StructuralTrainingSession(subject.channelIndex,subject.componentLongName.toStdString()).inspect();
            if(card["fromUnit"].toBool()){
                check(view.config.compatibility==card["compatibility"].toInt(),"persisted calculation mode");
                check(view.structures.front().lengths==std::vector<int>(5,1) &&
                      view.structures.front().synapses==std::vector<int>(5,1),"unit structure");
                check(work->findChild<QComboBox*>("HistoricalCompatibility")->currentIndex()==view.config.compatibility,
                      "selected Learner mode");
                check(work->findChild<QComboBox*>("irisStudy")->currentData().toString()==name,"selected replay");
            }
            if(card["action"]!="epochs" || card["fromUnit"].toBool()){
                auto actual=view.dataset.rows.front().seconds,expected=patterns->data().rows.front().seconds;
                check(actual.size()==expected.size(),"shape");
                for(size_t j=0;j<actual.size();++j)check(std::abs(actual[j]-expected[j])<1e-12,"delay");
            }
            if(card["action"]=="continue"||card["action"]=="check"){
                check(!view.config.preset,"no automatic rebuild");
                check(work->findChild<QComboBox*>("initialStructure")->currentIndex()==3,"existing structure");
            }
        }
        return work;
    };
    if(mode=="paper"){
        home->kind->setCurrentIndex(0);
        for(int i=0;i<home->list->count();++i)
            if(home->list->item(i)->data(Qt::UserRole).toMap()["id"]=="incremental22")home->list->setCurrentRow(i);
        home->experiments->setCurrentCell(0,1);
        home->copy->click();
        check(QApplication::clipboard()->text()=="https://doi.org/10.1088/1742-6596/2388/1/012036","publication link only");
        home->explore->click();
        QApplication::processEvents();
        auto work=host->findChild<StructuralTrainingWorkspace*>();
        check(work && work->ready() && work->isVisible(),"open from paper");
        bool native=false;
        for(auto combo:work->findChildren<QComboBox*>())native|=combo->currentData()=="native";
        check(native,"file protocol");
        auto side=work->findChild<QTabWidget*>("studyTabs");
        side->setCurrentIndex(1);
        check(static_cast<QTextBrowser*>(side->widget(1))->toPlainText().contains("012036"),"paper retained");
        window->findChild<QAction*>("trainingHomeAction")->trigger();
        home->findChild<QPushButton*>("currentProject")->click();
        check(work->isVisible() && side->currentIndex()==1,"resume article");
        record("PASS");qApp->quit();return;
    }
    if(mode=="all"){
        for(int i=0;i<home->configs->rowCount();++i){
            openRow(i);
            window->findChild<QAction*>("trainingHomeAction")->trigger();
        }
        record("PASS");qApp->quit();return;
    }
    if(mode=="state-audit"){
        // C1: ExperimentCatalog History search & empty placeholder safety.
        home->kind->setCurrentIndex(4);
        QTest::qWait(30);
        home->search->setText("definitely-no-history-entry-9999");
        QTest::keyClick(home->search,Qt::Key_Return);
        QTest::qWait(30);
        check(home->isVisible(),"catalog history empty search stays home");
        home->search->clear();
        home->kind->setCurrentIndex(2);
        if(home->showAllVariants)home->showAllVariants->setChecked(true);
        check(home->configs->rowCount()==272,"all 272 visible for audit");

        const QStringList archetypes{
            "Legacy-XOR","MC01Learner","Equal-22-B","Equal-22-C",
            "iris-mean","epoch-51-61","Iris2022","IrisMean2022",
            "pair-2","Audit-22-C","Audit-22-B","Learner",
            "Legacy-SpikeTrainer","Trainer","PCAReplay",
            "Legacy-SpikeAnsTrainer","SpikeLearner"
        };
        int failures=0;
        auto softCheck=[&](bool ok,QString msg){
            record((ok?"ok ":"FAIL ")+msg);
            if(!ok)++failures;
        };
        for(const auto& name:archetypes){
            int r=0;
            while(r<home->configs->rowCount() && home->configs->item(r,2)->text()!=name)++r;
            softCheck(r<home->configs->rowCount(),"find archetype "+name);
            if(r>=home->configs->rowCount())continue;
            auto work=openRow(r);
            auto* status=work->findChild<QLabel*>("trainingStatus");
            auto* tabs=work->findChild<QTabWidget*>("trainingTabs");
            auto* side=work->findChild<QTabWidget*>("studyTabs");
            auto* editor=work->findChild<PatternDatasetWidget*>();
            auto* trainBtn=work->findChild<QPushButton*>("train");
            auto* pauseBtn=work->findChild<QPushButton*>("pause");
            auto* stepBtn=work->findChild<QPushButton*>("step");
            auto* stopBtn=work->findChild<QPushButton*>("stop");
            auto* verifyBtn=work->findChild<QPushButton*>("verify");
            auto* restoreBtn=work->findChild<QPushButton*>("undoRebuild");
            auto* protoBtn=work->findChild<QPushButton*>("trainPrototype");
            auto* consoleBtn=work->findChild<QPushButton*>("consoleStudy");
            auto* freshBtn=work->findChild<QPushButton*>("freshStudy");
            auto* moreMenu=work->findChild<QPushButton*>("more")->menu();
            auto waitAny=[&](QStringList targets,int ms){
                QElapsedTimer t;t.start();
                while(t.elapsed()<ms){
                    auto st=status->property("state").toString();
                    if(targets.contains(st)||st=="error")return st;
                    QTest::qWait(20);
                }
                return status->property("state").toString();
            };

            const auto card=home->findCard(name);
            const auto action=card["action"].toString();
            const int rowsBefore=int(editor->data().rows.size());
            const auto subject=work->subject();
            const auto view=StructuralTrainingSession(subject.channelIndex,subject.componentLongName.toStdString()).inspect();

            // S2: trainPrototype must only be enabled on trained NClassifier (Multiclass).
            if(protoBtn && view.kind!=ModelKind::Multiclass){
                softCheck(!protoBtn->isEnabled(),name+" S2 trainPrototype disabled for non-Multiclass");
            }

            if(action=="pca"){
                softCheck(consoleBtn && consoleBtn->isEnabled() && freshBtn && freshBtn->isEnabled(),name+" pca actions ready");
                softCheck(!trainBtn->isEnabled() && !stepBtn->isEnabled(),name+" pca train/step disabled");
            }else if(action=="check" || action=="presetOnly" || (!trainBtn->isEnabled() && verifyBtn && verifyBtn->isEnabled())){
                verifyBtn->click();
                auto st=waitAny({"complete"},90000);
                softCheck(st=="complete",name+" verify complete ("+st+": "+status->text()+")");
                softCheck(verifyBtn->isEnabled(),name+" verify stays enabled");
            }else if(trainBtn->isEnabled() && stepBtn->isEnabled()){
                // Step -> pause -> switch all tabs -> stop -> immediate restart -> restore -> restart
                stepBtn->click();
                auto st=waitAny({"paused","complete"},90000);
                softCheck(st=="paused"||st=="complete",name+" first step ("+st+": "+status->text()+")");
                if(st=="paused"){
                    for(int ti=0;ti<tabs->count();++ti)if(tabs->isTabVisible(ti)){tabs->setCurrentIndex(ti);QApplication::processEvents();}
                    tabs->setCurrentIndex(0);
                    for(int si=0;si<side->count();++si)if(side->isTabVisible(si)){side->setCurrentIndex(si);QApplication::processEvents();}
                    side->setCurrentIndex(0);
                    softCheck(pauseBtn->isEnabled() && stepBtn->isEnabled() && stopBtn->isEnabled(),name+" paused buttons survive tab switch");
                    softCheck(editor->isEnabled(),name+" dataset stays enabled while paused");
                    stopBtn->click();
                    st=waitAny({"stopped"},15000);
                    softCheck(st=="stopped",name+" stop from paused ("+st+")");
                }
                softCheck(trainBtn->isEnabled() && stepBtn->isEnabled(),name+" post-stop train/step enabled");
                // Immediate restart right after Stop (without Restore)
                stepBtn->click();
                st=waitAny({"paused","complete"},90000);
                softCheck(st=="paused"||st=="complete",name+" immediate restart after stop ("+st+": "+status->text()+")");
                if(st=="paused"){
                    stopBtn->click();
                    st=waitAny({"stopped"},15000);
                    softCheck(st=="stopped",name+" stop after restart ("+st+")");
                }
                // Restore & restart
                if(restoreBtn && restoreBtn->isEnabled()){
                    restoreBtn->click();
                    st=waitAny({"ready"},10000);
                    softCheck(st=="ready",name+" restore ready ("+st+")");
                    softCheck(trainBtn->isEnabled() && stepBtn->isEnabled(),name+" post-restore train/step enabled");
                    stepBtn->click();
                    st=waitAny({"paused","complete"},90000);
                    softCheck(st=="paused"||st=="complete",name+" restart after restore ("+st+": "+status->text()+")");
                    if(st=="paused"){stopBtn->click();waitAny({"stopped"},15000);}
                }
                // S1: NNeuronTrainer after complete training + reload must NOT fail on re-train
                if(name=="Trainer"){
                    trainBtn->click();
                    st=waitAny({"complete"},120000);
                    softCheck(st=="complete","Trainer S1 full train ("+st+": "+status->text()+")");
                    moreMenu->actions().at(1)->trigger();QTest::qWait(50);
                    auto* initBox=work->findChild<QComboBox*>("initialStructure");
                    softCheck(initBox && initBox->currentIndex()!=3,"Trainer S1 reload does not select Existing");
                    stepBtn->click();
                    st=waitAny({"paused","complete"},90000);
                    softCheck(st=="paused"||st=="complete","Trainer S1 retrain after reload ("+st+": "+status->text()+")");
                    if(st=="paused"){stopBtn->click();waitAny({"stopped"},15000);}
                }
                // S3 + S5 + C2 on Learner
                if(name=="Learner"){
                    auto saved=editor->data();
                    editor->replace(PatternDataset{},false);QApplication::processEvents();
                    auto* editBtn=work->findChild<QPushButton*>("editPattern");
                    softCheck(editBtn && !editBtn->isEnabled(),"Learner S3 editPattern disabled on empty table");
                    auto* dataBtn=work->findChild<QPushButton*>("dataMenu");
                    if(dataBtn && dataBtn->menu()){
                        emit dataBtn->menu()->aboutToShow();
                        QApplication::processEvents();
                    }
                    QApplication::clipboard()->clear();
                    editor->replace(saved,false);QApplication::processEvents();
                    softCheck(int(editor->data().rows.size())==rowsBefore,"Learner S3 dataset restored");

                    // S5: Invalid Manual cell produces clean error, not crash
                    auto* initBox=work->findChild<QComboBox*>("initialStructure");
                    auto* manualTbl=work->findChild<QTableWidget*>("manualStructure");
                    if(initBox && manualTbl && manualTbl->rowCount()>0){
                        initBox->setCurrentIndex(1);QApplication::processEvents();
                        manualTbl->setItem(0,0,new QTableWidgetItem("abc"));
                        stepBtn->click();
                        st=waitAny({"error"},5000);
                        softCheck(st=="error" && !status->text().isEmpty(),"Learner S5 invalid manual rejected cleanly");
                        initBox->setCurrentIndex(0);QApplication::processEvents();
                    }
                    // C2: TrainingPlot Leave / FocusOut clears drag without crash
                    if(auto* wave=dynamic_cast<TrainingPlot*>(work->findChild<QWidget*>("waveform"))){
                        QMouseEvent press(QEvent::MouseButtonPress,QPointF(50,50),Qt::LeftButton,Qt::LeftButton,Qt::NoModifier);
                        QApplication::sendEvent(wave,&press);
                        QEvent leave(QEvent::Leave);QApplication::sendEvent(wave,&leave);
                        QFocusEvent fout(QEvent::FocusOut);QApplication::sendEvent(wave,&fout);
                        softCheck(true,"Learner C2 plot leave/focusout clean");
                    }
                }
            }else{
                softCheck(false,name+" dead state on open");
            }

            if(stopBtn && stopBtn->isEnabled()){stopBtn->click();waitAny({"stopped"},15000);}
            // Reset model & Read from model must never lose dataset or leave error state
            if(action!="pca"){
                moreMenu->actions().at(1)->trigger();QTest::qWait(40);
                softCheck(int(editor->data().rows.size())==rowsBefore && status->property("state")!="error",name+" read from model safe");
                moreMenu->actions().at(0)->trigger();QTest::qWait(40);
                softCheck(int(editor->data().rows.size())==rowsBefore && status->property("state")!="error",name+" reset model safe");
            }
            if(auto* sa=window->findChild<QAction*>("saveTraining"); sa && sa->isEnabled())sa->trigger();
            window->findChild<QAction*>("trainingHomeAction")->trigger();
            QApplication::processEvents();
        }
        check(failures==0,QString("state-audit failures=%1").arg(failures));
        record("PASS");qApp->quit();return;
    }
    if(mode=="sweep"){
        const int worker=qEnvironmentVariableIntValue("SWEEP_WORKER");
        const int workers=qMax(1,qEnvironmentVariableIntValue("SWEEP_WORKERS"));
        int passed=0,failed=0;
        for(int i=0;i<home->configs->rowCount();++i){
            if(i%workers!=worker)continue;
            const auto name=home->configs->item(i,2)->text();
            const auto card=home->findCard(name);
            const auto action=card["action"].toString();
            QString err;
            try{
                auto work=openRow(i);
                auto* status=work->findChild<QLabel*>("trainingStatus");
                auto* tabs=work->findChild<QTabWidget*>("trainingTabs");
                auto* trainBtn=work->findChild<QPushButton*>("train");
                auto* stepBtn=work->findChild<QPushButton*>("step");
                auto* stopBtn=work->findChild<QPushButton*>("stop");
                auto* verifyBtn=work->findChild<QPushButton*>("verify");
                auto* restoreBtn=work->findChild<QPushButton*>("undoRebuild");
                auto* consoleBtn=work->findChild<QPushButton*>("consoleStudy");
                auto* freshBtn=work->findChild<QPushButton*>("freshStudy");
                auto waitAny=[&](QStringList targets,int ms){
                    QElapsedTimer t;t.start();
                    while(t.elapsed()<ms){
                        auto st=status->property("state").toString();
                        if(targets.contains(st)||st=="error")return st;
                        QTest::qWait(15);
                    }
                    return status->property("state").toString();
                };
                if(action=="pca"){
                    if(!consoleBtn||!consoleBtn->isEnabled()||!freshBtn||!freshBtn->isEnabled())
                        err="pca buttons disabled";
                }else if(trainBtn && trainBtn->isEnabled() && stepBtn && stepBtn->isEnabled()){
                    stepBtn->click();
                    auto st=waitAny({"paused","complete"},60000);
                    if(st!="paused" && st!="complete")err="step failed ("+st+": "+status->text()+")";
                    else{
                        if(st=="paused"){
                            tabs->setCurrentIndex(1);tabs->setCurrentIndex(0);
                            if(!stopBtn->isEnabled())err="stop disabled while paused";
                            else{
                                stopBtn->click();
                                st=waitAny({"stopped"},15000);
                                if(st!="stopped")err="stop failed ("+st+")";
                            }
                        }
                        if(err.isEmpty() && (!trainBtn->isEnabled() || !stepBtn->isEnabled()))
                            err="post-stop dead state (train/step disabled)";
                        if(err.isEmpty() && restoreBtn && restoreBtn->isEnabled()){
                            restoreBtn->click();
                            st=waitAny({"ready"},10000);
                            if(st!="ready")err="restore failed ("+st+": "+status->text()+")";
                            else if(!trainBtn->isEnabled() || !stepBtn->isEnabled())
                                err="post-restore dead state";
                        }
                    }
                }else if(verifyBtn && verifyBtn->isEnabled()){
                    verifyBtn->click();
                    auto st=waitAny({"complete"},60000);
                    if(st!="complete")err="verify failed ("+st+": "+status->text()+")";
                    else if(!verifyBtn->isEnabled())err="post-verify dead state";
                }else{
                    err="dead state on open (no enabled action)";
                }
            }catch(const std::exception& e){
                err=QString::fromUtf8(e.what());
            }
            if(err.isEmpty()){++passed;record("SWEEP_OK "+name);}
            else{++failed;record("FAIL SWEEP "+name+" : "+err);}
            if(auto* work=host->findChild<StructuralTrainingWorkspace*>()){
                if(auto* sb=work->findChild<QPushButton*>("stop"); sb && sb->isEnabled()){
                    sb->click();
                    QElapsedTimer t;t.start();
                    while(work->busy() && t.elapsed()<10000)QTest::qWait(15);
                }
            }
            if(auto* sa=window->findChild<QAction*>("saveTraining"); sa && sa->isEnabled())sa->trigger();
            window->findChild<QAction*>("trainingHomeAction")->trigger();
            QApplication::processEvents();
        }
        record(QString("SWEEP_SUMMARY passed=%1 failed=%2").arg(passed).arg(failed));
        check(failed==0,QString("sweep worker %1 failed=%2").arg(worker).arg(failed));
        record("PASS");qApp->quit();return;
    }
    int row=0;
    while(row<home->configs->rowCount() && home->configs->item(row,2)->text()!=key)++row;
    check(row<home->configs->rowCount(),key);
    auto work=openRow(row);
    auto side=work->findChild<QTabWidget*>("studyTabs");
    auto tabs=work->findChild<QTabWidget*>("trainingTabs");
    auto status=work->findChild<QLabel*>("trainingStatus");
    auto button=[&](QString id){auto b=work->findChild<QPushButton*>(id);check(b && b->isEnabled(),"available "+id);return b;};
    auto wait=[&](QString expected,int ms){
        QElapsedTimer timer;timer.start();
        while(timer.elapsed()<ms && status->property("state")!=expected && status->property("state")!="error")
            QTest::qWait(25);
        check(status->property("state")==expected,status->text());
    };
    shot("work");
    if(mode.startsWith("workspace")){
        qApp->setProperty("localManualRoot",qEnvironmentVariable("STUDY_MANUAL"));
        auto* protocol=work->findChild<QComboBox*>("protocol");
        auto* editor=work->findChild<PatternDatasetWidget*>();
        auto* delay=work->findChild<QLineEdit*>("spikeDelay");
        auto* unit=work->findChild<QComboBox*>("delayUnit");
        auto* raster=dynamic_cast<TrainingPlot*>(work->findChild<QWidget*>("spikeEditor"));
        auto* wave=dynamic_cast<TrainingPlot*>(work->findChild<QWidget*>("waveform"));
        check(protocol && editor && delay && unit && raster && wave,"workspace controls");
        for(int i=0;i<protocol->count();++i){
            protocol->setCurrentIndex(i);
            check(protocol->toolTip()==protocol->itemData(i,Qt::ToolTipRole).toString() &&
                protocol->toolTip().size()>protocol->currentText().size()+20,"protocol help");
        }
        protocol->setCurrentIndex(0);
        tabs->setCurrentIndex(0);side->setCurrentIndex(0);
        editor->selectRows({0,1});QTest::qWait(100);
        auto data=editor->data();
        int input=-1;
        for(int j=0;j<int(data.rows[0].seconds.size());++j)
            if(std::abs(raster->spikePoint(1,j).x()-raster->spikePoint(0,j).x())>10){input=j;break;}
        check(input>=0,"separate markers");
        QTest::mouseClick(raster,Qt::LeftButton,Qt::NoModifier,raster->spikePoint(1,input));
        check(editor->data().rows[0].seconds==data.rows[0].seconds &&
            editor->data().rows[1].seconds==data.rows[1].seconds,"click selects only");
        check(work->findChild<QComboBox*>("spikeRow")->currentData().toInt()==1,"second pattern selected");
        delay->selectAll();QTest::keyClicks(delay,"12,375");QTest::keyClick(delay,Qt::Key_Return);
        check(editor->data().rows[0].seconds==data.rows[0].seconds &&
            std::abs(editor->data().rows[1].seconds.at(input)-.012375)<1e-14,"exact second input");
        unit->setCurrentIndex(2);unit->setCurrentIndex(0);
        check(editor->selection()==std::vector<int>({0,1}),"selection survives units");
        delay->selectAll();QTest::keyClicks(delay,"111");QTest::keyClick(delay,Qt::Key_Escape);
        check(std::abs(delay->text().toDouble()-12.375)<1e-10,"cancel edit");shot("input");
        for(auto* a:editor->actions())if(a->shortcut()==QKeySequence::Undo)a->trigger();
        check(editor->data().rows[1].seconds==data.rows[1].seconds,"undo exact");
        // The two calibration pulses coincide. Select the second marker
        // through its popup, and exercise both keyboard and mouse paths.
        auto cal=int(data.rows[0].seconds.size())-1;
        if(raster->spikePoint(1,cal)==raster->spikePoint(0,cal)){
            QTimer::singleShot(40,[]{
                if(auto* menu=qobject_cast<QMenu*>(QApplication::activePopupWidget())){
                    menu->setActiveAction(menu->actions().last());
                    QTest::keyClick(menu,Qt::Key_Return);
                }
            });
            QTest::mouseClick(raster,Qt::LeftButton,Qt::NoModifier,raster->spikePoint(0,cal));
            check(work->findChild<QComboBox*>("spikeRow")->currentData().toInt()==1 &&
                  work->findChild<QComboBox*>("spikeInput")->currentIndex()==cal,"choose calibration");
            check(editor->data().rows[1].seconds==data.rows[1].seconds,"calibration unchanged");
        }
        editor->selectRows({0});
        protocol->setFocus();
        QTest::keyClick(protocol,Qt::Key_F1);QTest::qWait(160);
        auto* help=host->findChild<UHelpWindow*>();
        check(help && help->isVisible(),"F1 opened");
        auto* browser=help->findChild<QTextBrowser*>();
        check(browser->source().fragment()=="single","protocol section "+browser->source().toString());
        help->setLanguage("en");
        check(browser->source().fragment()=="single" && browser->source().path().contains("/en/"),"language holds anchor");
        auto* search=help->findChild<QLineEdit*>("manualSearch");
        search->setFocus();QTest::keyClicks(search,"synapse");QTest::qWait(80);
        auto* finder=search->completer();
        check(finder->completionCount()>0,"manual search "+QString::number(finder->model()->rowCount())+" "+search->text());
        finder->activated(finder->currentCompletion());
        check(browser->toPlainText().contains("synapse",Qt::CaseInsensitive),"follow full text match");
        QTest::keyClick(search,Qt::Key_Escape);search->clear();
        help->showHelp("training-protocols.html#single");
        help->setLanguage(mode=="workspace"?"ru":"en");
        help->showHelp("training-plots.html#errors");
        browser->backward();check(browser->source().fragment()=="single","back");
        browser->forward();check(browser->source().fragment()=="errors","forward");
        help->hide();host->activateWindow();
        window->findChild<QAction*>("trainingHelp")->trigger();QTest::qWait(80);
        for(auto* guide:host->findChildren<UHelpWindow*>())if(guide->isVisible()){
            check(guide->findChild<QTextBrowser*>()->source().fileName()=="training.html","guide home");
            guide->resize(1160,680);
            QTest::qWait(160);
            guide->grab().save(path()+"/help.png");
            guide->showHelp("training-data.html#spikes");
            auto* doc=guide->findChild<QTextBrowser*>();
            auto image=doc->source().resolved(QUrl("training/spikes.png"));
            check(doc->document()->resource(QTextDocument::ImageResource,image).isValid(),"local illustration");
            QTest::qWait(125);guide->grab().save(path()+"/illustration.png");
            auto checkWidth=[&]{
                QTest::qWait(120);
                const auto size=doc->document()->size();
                record(QString("guide %1 viewport %2 horizontal %3").arg(size.width()).arg(doc->viewport()->width()).arg(doc->horizontalScrollBar()->maximum()));
                check(doc->horizontalScrollBar()->maximum()<=1,"guide fits viewport");
                auto resource=doc->document()->resource(QTextDocument::ImageResource,image).value<QImage>();
                check(resource.width()>=qMin(1000,doc->viewport()->width()-75),"readable illustration");
            };
            checkWidth();
            guide->resize(570,550);checkWidth();
            guide->resize(1160,680);checkWidth();
            doc->anchorClicked(image);
            auto* detailed=guide->findChild<QDialog*>("manualPicture");
            check(detailed && detailed->isVisible(),"full size local image");
            QTest::qWait(60);
            for(auto* b:detailed->findChildren<QPushButton*>())if(b->text()=="100%")b->click();
            check(detailed->findChild<QScrollArea*>()->horizontalScrollBar()->maximum()>0,"original scale");
            detailed->close();
            guide->showHelp("index.html");
            check(doc->source().fileName()=="index.html","designer manual");
            check(doc->toPlainText().contains("Mode"),"mode navigation");
            guide->grab().save(path()+"/home-help.png");
            guide->showHelp("designer.html");
            guide->grab().save(path()+"/designer-help.png");
            guide->showHelp("neuron-lab.html");
            check(doc->toPlainText().contains("Open Model Copy"),"copy scope");
            guide->hide();
        }
        button("train")->click();wait("complete",150000);
        check(status->text().contains("2/2"),"queue progress retained");
        shot("signals");
        auto* kind=work->findChild<QComboBox*>("signalKind");
        for(int i=0;i<kind->count();++i){
            kind->setCurrentIndex(i);QApplication::processEvents();wave->grab();
            if(i==1)check(wave->readings().join(" ").contains(mode=="workspace"?"по профилю":"profile") &&
                wave->readings().join(" ").contains(mode=="workspace"?"активный отсчёт":"active sample"),"requested profile and sampled front");
            if(i==7)check(!wave->seriesCount() || !wave->readings().empty(),"missing output is explicit");
        }
        using namespace RDK::Plot;
        StableRange smooth;
        Range previous,raw;
        int smoothMoves=0,rawMoves=0,windows=0;
        for(auto& iteration:work->results().back().result.history){
            if(iteration.trace.empty())continue;
            std::vector<Extent> extents(iteration.trace.front().somas.size());
            Extent sum{Extent::Aggregate};
            for(auto& frame:iteration.trace){
                sum.add(frame.sum);
                for(size_t j=0;j<extents.size();++j)extents.at(j).add(frame.somas.at(j));
            }
            extents.push_back(sum);
            auto scaled=smooth.update(extents,true,1e-9);
            Range full{0,0};
            for(auto& e:extents){full.lo=std::min(full.lo,e.lo);full.hi=std::max(full.hi,e.hi);}
            if(windows && (full.lo!=raw.lo || full.hi!=raw.hi))++rawMoves;
            if(windows && (scaled.lo!=previous.lo || scaled.hi!=previous.hi))++smoothMoves;
            ++windows;raw=full;previous=scaled;
        }
        check(windows>1 && smoothMoves<rawMoves,QString("trace windows %1 raw %2 stable %3").arg(windows).arg(rawMoves).arg(smoothMoves));
        kind->setCurrentIndex(0);
        auto* range=work->findChild<QComboBox*>("axisRange");
        auto* metric=work->findChild<QComboBox*>("progressMetric");
        for(int i=0;i<metric->count();++i){metric->setCurrentIndex(i);QApplication::processEvents();}
        metric->setCurrentIndex(0);
        auto lo=wave->yLow(),hi=wave->yHigh();
        for(int i=0;i<12;++i){QTest::mouseMove(wave,QPoint(40+i,40));wave->grab();}
        check(wave->yLow()==lo && wave->yHigh()==hi,"painting preserves Y");
        range->setCurrentIndex(1);
        check(wave->yLow()<=lo,"full negative peak");
        range->setCurrentIndex(0);
        range->setCurrentIndex(2);
        check(wave->yLow()==lo && wave->yHigh()==hi,"lock preserves Y");
        range->setCurrentIndex(0);
        // Exercise the real monitor. The third channel changes its state
        // while the first two channels and the number of lanes stay fixed.
        TrainingMonitorWidget monitor;
        Sample quiet;
        quiet.classes=quiet.prototypes={0.,0.,0.};
        quiet.sources={0.,0.};quiet.somas={1.e-14,0.};
        quiet.potentials={1.e-14};
        auto active=quiet;
        active.time=.001;active.classes.back()=active.prototypes.back()=1.;
        active.sources.back()=active.output=1.;
        active.somas={.045,.052};active.potentials={.052};active.sum=.097;
        for(int index:{6,7,5,1}){
            monitor.signalsBox->setCurrentIndex(index);
            monitor.showTrace({quiet},100.);
            auto top=monitor.wave->yHigh();
            for(int j=0;j<8;++j){
                monitor.setAcquisition(j+1);
                monitor.showTrace({quiet,active},100.);
                check(monitor.wave->yHigh()==top && top>=(index>=6?2.8:1.),"last pulse always fits");
                monitor.showTrace({quiet},100.);
                check(monitor.wave->yHigh()==top,"quiet pulse scale");
            }
        }
        monitor.signalsBox->setCurrentIndex(4);
        monitor.showTrace({quiet,active},100.);
        const auto limit=monitor.wave->yHigh();
        check(limit>=.052 && limit<.1 && monitor.wave->readings().join(" ").contains("100"),"native U and off-scale training threshold");
        for(int j=0;j<10;++j){
            monitor.setPresentation(j%2);
            monitor.setAcquisition(j+1);
            monitor.showTrace({quiet},100.);
            check(monitor.wave->yHigh()==limit,"quiet LTZ does not zoom to threshold");
        }
        monitor.wave->scaleMode(1);
        check(monitor.wave->yHigh()>=100. && monitor.wave->yHigh()<200.,"show all includes raw threshold");
        monitor.wave->scaleMode(0);
        check(monitor.wave->yHigh()==limit,"return to stable range");
        TrainingPlot synthetic("waveform");
        synthetic.resize(900,300);
        TrainingPlot::Line big{"sum"};
        big.role=Extent::Aggregate;
        big.points<<QPointF(0,900)<<QPointF(1,-200)<<QPointF(2,1);
        TrainingPlot::Line base{"input"};
        for(int j=0;j<10000;++j)base.points<<QPointF(j,j==234?5.:0.);
        synthetic.showLines({base,big},"ms","U","group",1);
        check(synthetic.yHigh()>=5 && synthetic.yHigh()<900 && synthetic.readings().size()==4,"both limit markers");
        QElapsedTimer perf;perf.start();
        for(int i=0;i<20;++i){QTest::mouseMove(&synthetic,QPoint(60+i,150));synthetic.grab();}
        check(true,"20 redraws 10k samples ms "+QString::number(perf.elapsed()));
        synthetic.scaleMode(1);
        check(synthetic.yHigh()>=900 && synthetic.yLow()<=-200 && synthetic.readings().size()==2,"show all extrema");
        for(int i=1;i<tabs->count();++i)if(tabs->isTabVisible(i)){
            tabs->setCurrentIndex(i);shot("section"+QString::number(i));
            if(i==3){
                if(auto* rv=work->findChild<QTabWidget*>("recognitionViews");rv && rv->count()>1){
                    rv->setCurrentIndex(1);shot("threshold");rv->setCurrentIndex(0);
                }
            }
        }
        // Reset model and Read from model must never wipe the loaded dataset.
        const int beforeRows=int(editor->data().rows.size());
        auto* moreMenu=work->findChild<QPushButton*>("more")->menu();
        moreMenu->actions().at(1)->trigger();QTest::qWait(50);
        check(int(editor->data().rows.size())==beforeRows,"read from model preserves dataset");
        moreMenu->actions().at(0)->trigger();QTest::qWait(50);
        check(int(editor->data().rows.size())==beforeRows,"reset model preserves dataset");
        // Restore the data after exercising the confirmation on an encoded
        // row. These edits are confined to the probe's disposable workspace.
        side->setCurrentIndex(0);tabs->setCurrentIndex(0);
        watch->stop();
        auto encoded=data;
        encoded.rows[1].features={1.,2.,3.,4.};
        editor->replace(encoded,false);
        editor->selectRows({0,1});
        work->findChild<QComboBox*>("spikeRow")->setCurrentIndex(1);
        work->findChild<QComboBox*>("spikeInput")->setCurrentIndex(input);
        check(work->findChild<QComboBox*>("spikeRow")->currentData().toInt()==1 &&
              !editor->data().rows[1].features.empty(),"active encoded row");
        auto answer=[&](QString text,bool apply){
            delay->selectAll();QTest::keyClicks(delay,text);
            bool seen=false;
            QTimer::singleShot(40,editor,[&]{
                if(auto* box=editor->findChild<QDialog*>("detachPattern")){
                    auto* buttons=box->findChild<QDialogButtonBox*>();
                    seen=buttons && buttons->button(QDialogButtonBox::Cancel)->isDefault();
                    record(seen?"default cancel":"unexpected dialog default");
                    box->grab().save(path()+"/detach.png");
                    if(buttons)buttons->button(apply?QDialogButtonBox::Ok:QDialogButtonBox::Cancel)->click();
                    else box->reject();
                }
            });
            QTest::keyClick(delay,Qt::Key_Return);
            QTest::qWait(70);
            check(seen,"confirmation for "+text);
        };
        for(auto text:{"nan","-1"}){
            delay->selectAll();QTest::keyClicks(delay,text);QTest::keyClick(delay,Qt::Key_Return);
            check(delay->property("invalidDelay").toBool(),"reject "+QString(text));
        }
        answer("0.003",false);
        check(editor->data().rows[1].features==encoded.rows[1].features &&
            editor->data().rows[1].seconds==encoded.rows[1].seconds,"declined and invalid edits preserved input");
        answer("12.75",true);
        check(editor->data().rows[1].features.empty() &&
            std::abs(editor->data().rows[1].seconds.at(input)-.01275)<1e-14,"detach one pattern");
        auto decoded=decodeDataset(QJsonDocument(encodeDataset(editor->data())).toJson());
        check(decoded.rows[1].seconds==editor->data().rows[1].seconds &&
            decoded.rows[0].seconds==encoded.rows[0].seconds,"edited input roundtrip");
        for(auto* a:editor->actions())if(a->shortcut()==QKeySequence::Undo)a->trigger();
        check(editor->data().rows[1].features==encoded.rows[1].features &&
            editor->data().rows[1].seconds==encoded.rows[1].seconds,"undo restores features");
        editor->replace(data,false);
        bool modalHelp=false;
        QTimer::singleShot(100,editor,[&]{
            auto* dialog=editor->findChild<QDialog*>("spikePatternEditor");
            if(!dialog)return;
            auto* target=dialog->findChild<QTableWidget*>("inputDelays");
            if(target){
                QTest::keyClick(target,Qt::Key_F1);
                auto* guide=dialog->findChild<UHelpWindow*>("contextManual");
                modalHelp=guide && guide->isVisible() && guide->findChild<QTextBrowser*>()->source().fragment()=="spikes";
            }
            dialog->reject();
        });
        editor->editRow(0);
        check(modalHelp,"modal F1");
        auto* open=host->findChild<QAction*>("openProjectAction");
        check(open && open->shortcut()==QKeySequence::Open,"Ctrl+O project only");
        bool patternsKey=false;
        for(auto* a:editor->actions()){
            check(a->shortcut()!=QKeySequence::Open,"no duplicate project shortcut");
            if(a->shortcut()==QKeySequence("Ctrl+Shift+O"))patternsKey=true;
        }
        check(patternsKey,"separate pattern shortcut");
        record("PASS");qApp->quit();return;
    }
    auto comparison=work->findChild<QTableWidget*>("comparisonRows");
    check(comparison && (comparison->rowCount()>0 || home->findCard(key)["references"].toArray().isEmpty()),"comparison");
    if(mode=="visual"){
        tabs->setCurrentIndex(5);
        if(auto* av=work->findChild<QTabWidget*>("archiveViews"))av->setCurrentWidget(work->findChild<QWidget*>("studyComparison"));
        const bool docked=tabs->indexOf(side)<0;
        check(side->isVisibleTo(work)==docked,"single visible comparison page");
        shot("compare");
        if(!docked){
            tabs->setCurrentWidget(side);QTest::qWait(70);
            check(!comparison->isVisibleTo(work) && side->isVisibleTo(work),"compact article page");
        }
        side->setCurrentIndex(1);
        if(!docked)shot("compact-article");
        tabs->setCurrentIndex(0);tabs->setCurrentIndex(1);
        check(side->currentIndex()==1,"independent tabs");shot("article");
        side->setCurrentIndex(2);shot("reference");
        side->setCurrentIndex(0);
        auto tool=work->findChild<QWidget*>("trainingCommands");
        auto original=tool->geometry();tabs->setCurrentIndex(0);QTest::qWait(100);
        check(original==tool->geometry(),"stationary toolbar");shot("monitor");
    }else if(mode=="Legacy-SpikeTrainer" || mode=="Legacy-XOR"){
        button("verify")->click();wait("complete",90000);
        check(!work->results().back().result.responses.empty(),"recognition in legacy model");
    }else if(mode=="eremenko-switch"){
        auto select=work->findChild<QComboBox*>("irisStudy");
        select->setCurrentIndex(select->findData("IrisOrder"));
        button("openIrisProfile")->click();QTest::qWait(400);
        work=host->findChild<StructuralTrainingWorkspace*>();
        check(work && work->findChild<QComboBox*>("HistoricalCompatibility")->currentIndex()==1,"open order-only variant");
        shot("order");
    }else if(mode=="course-iris"){
        check(qApp->platformName()=="offscreen" && !qEnvironmentVariableIsEmpty("NMSDK_PORTAL_TEST_HOME") &&
              key=="Iris2022" && work->results().empty(),"private Iris course workspace");
        auto* panel=work->findChild<QWidget*>("studyComparison");
        auto* views=work->findChild<QTabWidget*>("archiveViews");
        auto* table=panel?panel->findChild<QTableWidget*>("comparisonRows"):nullptr;
        auto* columns=panel?panel->findChild<QCheckBox*>("allComparisonColumns"):nullptr;
        check(tabs && views && table && columns && table->rowCount()==14 && table->columnCount()>=17,
              "practice comparison table");
        check(host->courseEvidence().isEmpty(),"empty on opening");
        QString id;
        for(int i=1;i<=6;++i){
            button("stepStage")->click();
            check(status->property("state")=="running","stage started");
            wait("paused",3600000);
            check(work->results().size()==1,"single experiment");
            const auto& run=work->results().front();
            if(i==1)id=QString::fromStdString(run.result.id);
            check(!id.isEmpty() && QString::fromStdString(run.result.id)==id &&
                  !run.result.complete && run.result.config.compatibility==2 && run.console.isEmpty() &&
                  run.study["name"]==key && run.study["fromUnit"].toBool() &&
                  run.study["protocol"]==4 && run.study["primaryIterations"]==22 &&
                  run.stages.size()==i && run.checks.size()==150*i &&
                  int(run.result.history.size())==22+5*i,"historical accounting");
            const auto actual=run.stages.at(i-1).toObject();
            const auto reference=run.study["recorded"].toArray().at(i-1).toObject();
            const auto bits=actual["bits"].toArray();
            const auto expected=reference["bits"].toString();
            check(actual["D"]==reference["D"] && actual["S"]==reference["S"] &&
                  bits.size()==150 && expected.size()==150,"stage structure");
            for(int j=0;j<150;++j)if(bits.at(j).toInt(-1)!=expected.at(j).digitValue() ||
                                      run.checks.at((i-1)*150+j).isEmpty())check(false,"missing observed response");
            check(host->courseEvidence().isEmpty(),"no credit from calculation alone");
            writeFile(path()+"/observed.json",QJsonDocument(run.stages).toJson());
            record("published stage"+QString::number(i));
        }
        tabs->setCurrentIndex(5);
        views->setCurrentWidget(panel);
        QTest::qWait(100);
        check(columns->isVisible() && columns->isEnabled() && table->isVisible(),"comparison available");
        if(!columns->isChecked())columns->click();
        auto select=[&](int column,bool keyboard){
            auto* item=table->item(5,column);
            check(item && !table->isColumnHidden(column),"visible column "+QString::number(column));
            table->setFocus();
            table->setCurrentItem(item);
            table->scrollToItem(item,QAbstractItemView::PositionAtCenter);
            QTest::qWait(65);
            if(keyboard) QTest::keyClick(table,Qt::Key_Return);
            else QTest::mouseClick(table->viewport(),Qt::LeftButton,Qt::NoModifier,table->visualItemRect(item).center());
        };
        select(12,false);select(13,true);select(15,false);select(16,true);
        check(host->courseEvidence().isEmpty(),"archive columns give no credit");
        select(11,true);select(8,false);select(10,true);select(8,false);
        check(host->courseEvidence().isEmpty(),"three distinct cells only");
        select(9,false);
        const auto evidence=host->courseEvidence();
        check(evidence.size()==1 && evidence==work->courseEvidence() && evidence.at(0).toObject()["topic"]=="05",
              "one stable Iris course observation");
        shot("practice");
        writeFile(path()+"/practice.json",QJsonDocument(evidence).toJson());
        if(qEnvironmentVariable("NMSDK_COURSE_GATE")=="1"){
            QElapsedTimer clock;
            clock.start();
            while(clock.elapsed()<120000 && !QFileInfo::exists(path()+"/verified"))QTest::qWait(25);
            check(clock.elapsed()<120000,"explicit import confirmed");
        }
        button("stop")->click();wait("stopped",15000);
        check(host->courseEvidence().isEmpty() && work->results().front().checks.size()==900 &&
              !work->results().front().result.complete,"stopped before the seventh stage");
        record("PASS");qApp->quit();return;
    }else if(mode=="eremenko-portal"){
        check(key=="Iris2022" && work->results().empty(),"fresh Iris2022 workspace");
        auto* panel=work->findChild<QWidget*>("studyComparison");
        auto* views=work->findChild<QTabWidget*>("archiveViews");
        auto* table=panel?panel->findChild<QTableWidget*>("comparisonRows"):nullptr;
        auto* profile=work->findChild<QPushButton*>("openIrisProfile");
        check(tabs && views && table && profile && table->rowCount()==14 && table->columnCount()>=17,
              "Iris comparison table");
        auto advance=[&](QString command,QString expected,int ms){
            button(command)->click();
            check(status->property("state")=="running",command+" started");
            wait(expected,ms);
            check(work->results().size()==1 && (expected=="complete" || !profile->isEnabled()),
                  "one continuous run with locked profile");
        };
        advance("step","paused",180000);
        const auto& initial=work->results().front();
        const auto uuid=QString::fromStdString(initial.result.id);
        const auto refs=initial.study["recorded"].toArray();
        check(!uuid.isEmpty() && initial.study["name"]==key && initial.study["protocol"].toInt()==4 &&
              initial.study["fromUnit"].toBool() && initial.study["target"]=="51" &&
              initial.study["additional"]=="61" && refs.size()==14,"cold start 51 then 61");
        // The editor moves the two training rows to the front. The native
        // evaluation still includes all 150 file rows in their original order.
        const auto& patterns=initial.dataset.rows;
        check(patterns.size()==150 && patterns[0].id=="51" && patterns[1].id=="61","training row order");
        int nextId=1;
        bool roles=true;
        for(int i=0;i<150;++i){
            if(nextId==51 || nextId==61)++nextId;
            const int id=i<2?(i==0?51:61):nextId++;
            const auto& p=patterns[i];
            roles=roles && p.id==std::to_string(id) && p.label==std::to_string((id-1)/50+1) &&
                  p.role==Role::Target && p.split==(i<2?Split::Train:Split::Test);
        }
        check(roles,"two training targets and 148 remaining rows with original IDs and classes");
        auto values=[](const std::vector<int>& source){
            QJsonArray out;
            for(int n:source)out.append(n);
            return out;
        };
        QJsonArray checkpoints;
        const int errors[]={28,20,13,12,12,8,10,18,26,37,43,49,50,43};
        auto checkpoint=[&](QString name,int stage,int answers){
            const auto& run=work->results().front();
            const auto& history=run.result.history;
            const int count=answers==0?1:22+5*qMax(1,stage);
            const bool complete=stage==14;
            check(QString::fromStdString(run.result.id)==uuid && run.result.config.compatibility==2 &&
                  run.result.complete==complete && run.console.isEmpty() && run.stages.size()==stage &&
                  run.checks.size()==answers && int(history.size())==count &&
                  run.study["primaryIterations"].toInt()==(answers?22:1),name+" counters and mode");
            QJsonObject point{{"name",name},{"stage",stage},{"state",status->property("state").toString()},
                              {"checks",answers},{"history",count},{"primaryIterations",answers?22:1}};
            if(!answers){
                check(history.front().structure.lengths==std::vector<int>(5,1) &&
                      history.front().structure.synapses==std::vector<int>(5,1),"unit graph after first iteration");
            }else if(!stage){
                check(history[21].structure.lengths==std::vector<int>({6,11,9,10,1}) &&
                      history[21].structure.synapses==std::vector<int>({13,21,18,20,1}),"learned Iris 51");
                auto* trace=panel->findChild<QPushButton*>("epochTrace");
                check(trace && !run.checks.front().isEmpty() && status->text().contains("1/150"),"first answer");
                const QString expected=trText("Виджет ","Interactive ")+"0";
                bool shown=false;
                for(auto* label:trace->parentWidget()->findChildren<QLabel*>())
                    shown|=label->text().endsWith(expected);
                check(shown,"first native response is zero");
                point["firstBit"]=0;
            }else{
                const auto actual=run.stages.at(stage-1).toObject();
                const auto prior=refs.at(stage-1).toObject();
                const auto bits=actual["bits"].toArray();
                const auto archived=prior["bits"].toString();
                check(actual["epoch"].toInt()==stage && bits.size()==150 && archived.size()==150 &&
                      actual["D"]==prior["D"] && actual["S"]==prior["S"] &&
                      actual["D"]==values(history.back().structure.lengths) &&
                      actual["S"]==values(history.back().structure.synapses),name+" D and S");
                int fp=0,fn=0;
                for(int i=0;i<150;++i){
                    const int bit=bits.at(i).toInt(-1);
                    if((bit!=0 && bit!=1) || bit!=archived.at(i).digitValue() ||
                       run.checks.at(150*(stage-1)+i).isEmpty())
                        check(false,name+" wrong or missing response "+QString::number(i+1));
                    if(i>=50 && i<100)fn+=1-bit;else fp+=bit;
                }
                const int oldResponse=bits.at(50).toInt(),newResponse=bits.at(60).toInt();
                check(actual["51"].toInt(-1)==oldResponse && actual["61"].toInt(-1)==newResponse &&
                      oldResponse==int(stage<=8) && newResponse==int(stage>=6) &&
                      actual["fp"].toInt(-1)==fp && actual["fn"].toInt(-1)==fn &&
                      actual["errors"].toInt(-1)==fp+fn && fp+fn==errors[stage-1],name+" FP FN 51 61");
                auto cell=[&](int column,int value){
                    const auto* item=table->item(stage-1,column);
                    return item && item->text()==QString::number(value);
                };
                check(cell(0,stage) && cell(1,fp+fn) && cell(2,fp+fn) && cell(4,fp+fn) &&
                      cell(6,fp) && cell(7,fn) && cell(8,oldResponse) && cell(9,newResponse) &&
                      cell(15,oldResponse) && cell(16,newResponse),name+" comparison table");
                point["fp"]=fp;point["fn"]=fn;point["errors"]=fp+fn;
                point["response51"]=oldResponse;point["response61"]=newResponse;
                if(complete){
                    check(run.study["partial"].toArray().isEmpty() && status->text().contains("2100/2100") &&
                          std::abs(run.study["modelSeconds"].toDouble()-1460.975)<1e-8 &&
                          std::abs(run.result.seconds-61.318)<1e-8,"complete Iris clocks");
                    point["modelSeconds"]=run.study["modelSeconds"];
                    point["trainingSeconds"]=run.result.seconds;
                }
            }
            if(stage==1 || stage==6 || stage==9 || complete){
                tabs->setCurrentIndex(5);views->setCurrentWidget(panel);
                table->setCurrentCell(stage-1,4);
                table->scrollToItem(table->item(stage-1,4));
                shot(name);
            }else if(stage==0)shot(name);
            QJsonArray training;
            for(const auto& frame:history)
                training.append(QJsonObject{{"D",values(frame.structure.lengths)},
                                            {"S",values(frame.structure.synapses)},{"time",frame.time}});
            // writeFile commits via QSaveFile. Publish the progress marker last.
            writeFile(path()+"/training.json",QJsonDocument(training).toJson());
            writeFile(path()+"/observed.json",QJsonDocument(run.stages).toJson());
            checkpoints.append(point);
            const QJsonObject progress{{"version",1},{"profile",key},{"protocol",4},{"compatibility",2},
                                       {"runId",uuid},{"checkpoints",checkpoints}};
            writeFile(path()+"/progress.json",QJsonDocument(progress).toJson());
            record("published "+name);
        };
        checkpoint("primary",0,0);
        advance("stepAnswer","paused",900000);
        checkpoint("first-answer",0,1);
        for(int stage=1;stage<=14;++stage){
            advance("stepStage",stage==14?"complete":"paused",3600000);
            checkpoint(QString("stage%1").arg(stage,2,10,QChar('0')),stage,150*stage);
        }
    }else if(mode=="eremenko-step" || mode=="eremenko-mean" || mode=="eremenko-full"){
        auto step=button("step");
        auto geometry=step->geometry();
        step->click();wait("paused",180000);
        check(geometry==step->geometry() && work->results().back().result.history.size()==1,"first iteration");
        check(!work->findChild<QPushButton*>("openIrisProfile")->isEnabled(),"no profile changes during run");
        shot("primary");
        if(mode=="eremenko-step"){
            button("stepAnswer")->click();wait("paused",900000);
            auto& run=work->results().back();
            check(run.result.history.size()==27 && run.checks.size()==1,"22 + 5 iterations and one answer");
            check(run.result.history[21].structure.lengths==std::vector<int>({6,11,9,10,1}),"learned seed");
            shot("first-answer");
            button("stop")->click();wait("stopped",5000);
        }else{
            button("pause")->click();wait("complete",21600000);
            auto& run=work->results().back();
            const auto refs=run.study["recorded"].toArray();
            if(mode=="eremenko-full"){
                check(run.stages.size()==14 && run.result.history.size()==92,"14 epochs, 22 + 70 iterations");
                for(int i=0;i<14;++i){
                    auto r=run.stages.at(i).toObject(),a=refs.at(i).toObject();
                    check(r["D"]==a["D"] && r["S"]==a["S"],"trained graph");
                    for(int j=0;j<150;++j)check(r["bits"].toArray().at(j).toInt()==a["bits"].toString().at(j).digitValue(),"author response");
                }
            }else{
                auto result=run.stages.at(0).toObject();
                check(result["fp"].toInt()==19 && result["fn"].toInt()==1,"mean classification");
            }
            QJsonArray history;
            auto list=[](const auto& data){
                QJsonArray values;
                for(auto n:data)values.append(n);
                return values;
            };
            for(const auto& frame:run.result.history)
                history.append(QJsonObject{{"D",list(frame.structure.lengths)},{"S",list(frame.structure.synapses)},{"time",frame.time}});
            QFile trainFile(path()+"/training.json");
            check(trainFile.open(QFile::WriteOnly),"write training history");
            trainFile.write(QJsonDocument(history).toJson());
            trainFile.close();
            QFile recordFile(path()+"/observed.json");
            check(recordFile.open(QFile::WriteOnly),"write measured results");
            recordFile.write(QJsonDocument(run.stages).toJson());
            recordFile.close();
            shot("measured");
            if(mode=="eremenko-mean"){
                auto archive=path()+"/roundtrip";
                work->saveReport(archive);
                work->openReport(archive);
                const auto& loaded=work->results().back();
                check(loaded.result.config.compatibility==2 && loaded.stages.size()==1,"archived mode and responses");
            }
        }
    }else if(mode=="epoch-full"){
        button("train")->click();
        wait("complete",21600000);
        const auto& run=work->results().back();
        check(run.result.complete && run.stages.size()==14 && run.checks.size()==2100 &&
              run.result.history.size()==70 && run.study["partial"].toArray().isEmpty(),
              "14 stages, 70 iterations and 2100 responses");
        check(status->text().contains("14/14") && status->text().contains("2100/2100"),
              "final progress");
        const int errors[]={29,21,13,13,12,11,15,22,29,39,45,46,51,48};
        for(int i=0;i<14;++i){
            const auto stage=run.stages.at(i).toObject();
            check(stage["epoch"].toInt()==i+1 && stage["bits"].toArray().size()==150 &&
                  stage["errors"].toInt(-1)==errors[i],"epoch "+QString::number(i+1));
        }
        shot("complete");
    }else if(mode=="boundary"){
        for(int count=1;count<=151;++count){
            button("stepAnswer")->click();
            wait("paused",120000);
            auto& current=work->results().back();
            check(current.checks.size()==count && current.stages.size()==count/150,"one response "+QString::number(count));
            const auto part=QString::number((count-1)%150+1)+"/150";
            check(status->text().contains(count<=150?"1/14":"2/14") && status->text().contains(part),"stage number "+part);
            if(count>=149){
                auto text=status->text();
                tabs->setCurrentIndex(0);tabs->setCurrentIndex(tabs->count()-1);
                check(text==status->text(),"keep progress on tab switch");
                shot("response"+QString::number(count));
            }
        }
        button("stop")->click();wait("stopped",15000);
        check(status->text().contains("151/2100") && status->text().contains("1/150"),"partial progress");
        shot("stopped");
    }else if(mode=="steps"){
        auto step=button("step");auto geometry=step->geometry();
        step->click();wait("paused",50000);check(geometry==step->geometry(),"stable step");
        check(work->results().back().result.history.size()==1,"one iteration");
        button("stepAnswer")->click();wait("paused",90000);
        check(work->results().back().checks.size()==1,"one response");
        check(status->text().contains("1/14") && status->text().contains("1/150"),"stage and partial");
        shot("stage");
        check(work->results().back().result.history.size()==5,"one plus four");
        // Finish the first run before saving. Only finishHistorical freezes partial answers.
        button("stop")->click();wait("stopped",15000);
        work->saveReport(path()+"/beforeRestore");
        const auto first=loadExperiment(path()+"/beforeRestore");
        check(first.result.history.size()==5 && first.study["partial"].toArray().size()==1 &&
              !first.result.complete,"first stopped run preserves one answer");
        button("step")->click();wait("paused",50000);
        button("pause")->click();QTest::qWait(70);button("pause")->click();wait("paused",8000);
        // Switching tabs while paused must keep pause/step/stop operational and left panel scrollable.
        tabs->setCurrentIndex(1);tabs->setCurrentIndex(4);tabs->setCurrentIndex(0);
        check(button("pause")->isEnabled() && button("step")->isEnabled() && button("stop")->isEnabled(),"paused controls survive tab switches");
        check(work->findChild<PatternDatasetWidget*>()->isEnabled(),"left panel stays scrollable while paused");
        button("stop")->click();wait("stopped",15000);shot("stopped");
        // Consistent with standard protocols: Stop stays on current tab and keeps Train/Step/Stage/Answer/Repeat enabled.
        check(tabs->currentIndex()==0,"stop stays on active tab");
        check(button("train")->isEnabled() && button("step")->isEnabled() &&
              button("stepStage")->isEnabled() && button("stepAnswer")->isEnabled() &&
              button("repeat")->isEnabled(),"stop keeps all native launch buttons active");
        // Immediate restart right after Stop (without clicking Restore) must work cleanly.
        button("step")->click();wait("paused",50000);
        check(status->property("state")!="error","immediate restart after Stop succeeds");
        button("stop")->click();wait("stopped",15000);
        // Single and double Restore after stopping a historical protocol must still restart cleanly.
        button("undoRebuild")->click();wait("ready",10000);
        button("undoRebuild")->click();wait("ready",10000);
        check(button("train")->isEnabled() && button("step")->isEnabled(),"double restore keeps native replay enabled");
        button("step")->click();wait("paused",50000);
        check(status->property("state")!="error","native replay restarts cleanly after double Restore");
        button("stop")->click();wait("stopped",15000);
        const auto& restarted=work->results().back();
        check(restarted.result.history.size()==1 && restarted.checks.empty() &&
              restarted.study["partial"].toArray().isEmpty() && !restarted.result.complete,
              "restarted run has no earlier answers");
        // Unlocking free exploration must unlock editors and keep Reopen visible for 1-click return.
        button("unlockExploration")->click();QTest::qWait(40);
        check(button("addPattern")->isEnabled() && button("freshStudy")->isVisible() && button("freshStudy")->isEnabled(),"unlock exploration is reversible");
    }else if(mode=="mean" || mode=="replay-mean"){
        button("stepStage")->click();wait("complete",900000);
        check(work->results().back().stages.size()==1,"150 responses");
        button("consoleStudy")->click();wait("complete",900000);
        const auto& run=work->results().back();check(run.console==run.stages,"mean matches console");
        const auto result=run.stages.first().toObject();
        check(result["errors"].toInt()==(mode=="mean"?26:9),"expected errors");
        if(mode=="replay-mean"){
            auto bits=run.study["recorded"].toArray().first().toObject()["bits"].toString();
            check(bits.size()==150 && result["bits"].toArray().size()==150,"complete responses");
            for(int j=0;j<150;++j)check(bits[j].digitValue()==result["bits"].toArray()[j].toInt(),"legacy response");
        }
        shot("comparison");button("epochTrace")->click();shot("response");
    }else if(mode=="stopConsole"){
        QSignalSpy completed(work,&StructuralTrainingWorkspace::experimentFinished);
        QSignalSpy transitions(work,&StructuralTrainingWorkspace::stateChanged);
        button("consoleStudy")->click();wait("running",5000);QTest::qWait(700);
        button("stop")->click();wait("stopped",5000);
        check(transitions.size()>=3 && transitions.at(transitions.size()-2).first()=="stopping" &&
              transitions.last().first()=="stopped" && completed.isEmpty(),"console stop marked as completion");
        check(button("consoleStudy")->isEnabled() && !work->busy(),"can start again");
    }else if(mode=="changed"){
        work->findChild<QLineEdit*>("FixedLTZThreshold")->setText("0.012");
        button("verify")->click();wait("complete",60000);
        const auto& run=work->results().back();
        check(run.study["baseline"].toObject()["threshold"]!=run.conditions["threshold"],"changed threshold");
        for(int i=0;i<comparison->rowCount();++i){
            auto item=comparison->item(i,comparison->columnCount()-1);
            check(!item || item->text().isEmpty(),"no automatic delta");
        }
        shot("changed");
    }else if(mode=="check"){
        button("verify")->click();wait("complete",60000);
        check(work->results().back().result.history.empty(),"no training iterations");
    }else if(mode=="pca"){
        button("consoleStudy")->click();wait("complete",1000000);
        check(work->results().back().study["pcaSpikes"].toInt()==66,"pca spikes");
    }else if(mode=="network" || mode=="network-spike" || mode=="network-spike-trainer"){
        button("train")->click();wait("complete",450000);
        tabs->setCurrentIndex(5);
        if(auto* av=work->findChild<QTabWidget*>("archiveViews"))av->setCurrentWidget(work->findChild<QWidget*>("studyComparison"));
        check(!work->results().back().study.contains("target"),"network has no single target");
        button("referencePanel")->click();wait("complete",650000);
        const auto& run=work->results().back();
        check(run.result.responses.size()==31,"30 control inputs and one training probe");
        const auto signature=run.conditions.value("dataset").toString();
        check(signature.size()==64 && signature==run.study.value("baseline").toObject().value("dataset").toString(),
              "network training retains dataset signature");
        shot("network");
        if(mode=="network-spike"){
            auto patterns=work->findChild<PatternDatasetWidget*>();
            auto original=patterns->data();
            auto changed=original;
            changed.rows.front().seconds.front()+=.001;
            patterns->replace(changed);
            button("referencePanel")->click();wait("error",5000);
            check(status->text().contains("набор паттернов"),"changed training input rejected");
            check(work->results().back().result.responses.size()==31,"no responses added on rejection");
            patterns->replace(original);
        }
    }else if(mode=="panel"){
        bool verify=home->findCard(key)["action"]=="check";
        button(verify?"verify":"train")->click();wait("complete",450000);
        auto& run=work->results().back();
        check(run.result.complete,"completed panel");
        check(verify==run.result.history.empty(),"expected training");
        work->saveReport(path()+"/panel");
    }else if(mode=="train"){
        button("train")->click();wait("complete",150000);
        auto& run=work->results().back();
        check(run.result.complete && run.result.history.size()==23 && run.result.effective==20,"Iris 22");
        shot("trained");
    }
    if(mode!="panel" && !work->results().empty()){
        for(int i=0;i<3;++i){
            QString folder=path()+"/roundtrip"+QString::number(i);
            work->saveReport(folder);auto archive=loadExperiment(folder);
            check(!archive.study.isEmpty() && archive.stages==work->results().back().stages,"study archive");
            check(!readFile(folder+"/comparison.csv").isEmpty() && !readFile(folder+"/comparison.xml").isEmpty(),"tables");
            check(archive.console==work->results().back().console &&
                  archive.checks.size()==work->results().back().checks.size(),"archived responses");
            work->openReport(folder);
        }
    }
    record("PASS");qApp->quit();
}
}

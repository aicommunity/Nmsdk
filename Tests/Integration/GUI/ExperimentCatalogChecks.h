#pragma once
#include "UiDensity.h"
#include <QTest>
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
        if(auto dialog=qobject_cast<QMessageBox*>(QApplication::activeModalWidget())){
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
        home->list->setCurrentRow(0);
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
    auto comparison=work->findChild<QTableWidget*>("comparisonRows");
    check(comparison && (comparison->rowCount()>0 || home->findCard(key)["references"].toArray().isEmpty()),"comparison");
    if(mode=="visual"){
        tabs->setCurrentWidget(work->findChild<QWidget*>("studyComparison"));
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
    }else if(mode=="steps"){
        auto step=button("step");auto geometry=step->geometry();
        step->click();wait("paused",50000);check(geometry==step->geometry(),"stable step");
        check(work->results().back().result.history.size()==1,"one iteration");
        button("stepAnswer")->click();wait("paused",90000);
        check(work->results().back().checks.size()==1,"one response");
        check(work->results().back().result.history.size()==5,"one plus four");
        button("pause")->click();QTest::qWait(70);button("pause")->click();wait("paused",8000);
        button("stop")->click();wait("stopped",15000);shot("stopped");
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
        button("consoleStudy")->click();wait("running",5000);QTest::qWait(700);
        button("stop")->click();wait("stopped",5000);
        check(button("consoleStudy")->isEnabled(),"can start again");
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
        tabs->setCurrentWidget(work->findChild<QWidget*>("studyComparison"));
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

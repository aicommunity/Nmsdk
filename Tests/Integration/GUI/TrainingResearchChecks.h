#pragma once
#include "../../../Libraries/Nmsdk-PulseLib/GUI/Qt/StructuralTraining/StructuralTrainingWorkspace.h"
#include "../../../Libraries/Nmsdk-PulseLib/GUI/Qt/StructuralTraining/TrainingEvaluation.h"
#include <QClipboard>
#include <QJsonDocument>
#include <QTest>
#include <QSignalSpy>

namespace training_research
{
using namespace NMSDK::structural;
using namespace NMSDK::structural::ui;

inline void run(StructuralTrainingWorkspace* work,const QDir& out)
{
    auto check=[](bool ok,const QString& message){
        if(!ok)throw std::runtime_error(message.toStdString());
    };
    auto* patterns=work->findChild<PatternDatasetWidget*>();
    auto* status=work->findChild<QLabel*>("trainingStatus");
    auto* tabs=work->findChild<QTabWidget*>("trainingTabs");
    auto* views=work->findChild<QTabWidget*>("recognitionViews");
    auto* threshold=work->findChild<QLineEdit*>("FixedLTZThreshold");
    auto* duration=work->findChild<QLineEdit*>("Window");
    check(patterns && status && tabs && views && threshold && duration,"missing training controls");
    auto click=[&](QString id){
        auto* button=work->findChild<QPushButton*>(id);
        check(button && button->isEnabled() && button->isVisible(),"unavailable "+id);
        QTest::mouseClick(button,Qt::LeftButton);
        QElapsedTimer clock;
        clock.start();
        while(work->busy() && clock.elapsed()<240000)QTest::qWait(15);
        check(status->property("state").toString()=="complete",id+" "+status->text());
    };

    auto* compatibility=work->findChild<QComboBox*>("HistoricalCompatibility");
    auto* initial=work->findChild<QComboBox*>("initialStructure");
    auto* protocol=work->findChild<QComboBox*>("protocol");
    auto* manual=work->findChild<QTableWidget*>("manualStructure");
    auto* lock=work->findChild<QCheckBox*>("RefinedSynapseLock");
    auto* discrete=work->findChild<QCheckBox*>("UseDiscreteStart");
    auto* hint=work->findChild<QLabel*>("discreteStartHint");
    check(compatibility && initial && protocol && manual && lock && discrete && hint,"missing Learner settings");
    const auto original=work->projectSettings();
    for(int flags:{1,2,3}){
        initial->setCurrentIndex(1);compatibility->setCurrentIndex(2);protocol->setCurrentIndex(1);
        lock->setChecked(flags & 1);discrete->setChecked(flags & 2);
        manual->item(0,0)->setText("7");manual->item(0,1)->setText("4");
        const auto snapshot=work->projectSettings();
        work->restoreProjectSettings(original);
        work->restoreProjectSettings(snapshot);
        check(initial->currentIndex()==1 && compatibility->currentIndex()==2 && protocol->currentIndex()==1 &&
              manual->item(0,0)->text()=="7" && manual->item(0,1)->text()=="4" &&
              lock->isChecked()==bool(flags & 1) && discrete->isChecked()==bool(flags & 2),"settings round trip");
    }
    initial->setCurrentIndex(2);
    check(!hint->isHidden() && !hint->text().isEmpty(),"analytical preset priority");
    work->restoreProjectSettings(original);

    // Check the actual wizard and cancel before creating a new project.
    for(const QString key:{"SpikeLearner","MC03Learner","Learner"}){
        QPushButton* create=nullptr;
        for(auto* window:QApplication::topLevelWidgets())
            if(window->objectName()=="structuralMain")create=window->findChild<QPushButton*>("create"+key);
        check(create && create->isEnabled(),"missing wizard "+key);
        bool valid=false;
        QTimer::singleShot(0,work,[&]{
            auto* dialog=qobject_cast<QDialog*>(QApplication::activeModalWidget());
            if(!dialog)return;
            auto* source=dialog->findChild<QComboBox*>("trainingDataSource");
            auto* count=dialog->findChild<QSpinBox*>("trainingClassCount");
            auto* samples=dialog->findChild<QSpinBox*>("trainingSamplesPerClass");
            auto* hint=dialog->findChild<QLabel*>("spikePrototypeHint");
            if(source && count && samples){
                source->setCurrentIndex(1);
                const bool spike=key=="SpikeLearner";
                valid=count->value()==(key=="Learner"?1:3) && count->isEnabled() &&
                      samples->value()==(key=="MC03Learner"?2:1) && samples->isEnabled()!=spike &&
                      (!spike || (hint && hint->text().contains("NClassifier")));
                samples->setValue(2);
                valid=valid && samples->value()==(spike?1:2);
            }
            dialog->reject();
        });
        create->click();
        check(valid,"incorrect initial training samples "+key);
    }

    // Explicit membership takes precedence even when all rows belong to one split.
    const QByteArray features="id,class,role,split,x,y\n"
        "A,X,target,train,1,1\nB,X,target,train,2,7\n"
        "C,X,target,calibration,3,3\nD,X,target,test,8,2\n";
    const auto path=out.filePath("features.csv");
    writeFile(path,features);
    bool accepted=false;
    QTimer::singleShot(0,work,[&]{
        auto* dialog=qobject_cast<QDialog*>(QApplication::activeModalWidget());
        if(!dialog || dialog->objectName()!="featureEncoding")return;
        auto* buttons=dialog->findChild<QDialogButtonBox*>();
        auto* preview=dialog->findChild<QLabel*>("featureSplitPreview");
        if(!buttons || !preview){dialog->reject();return;}
        accepted=true;
        buttons->button(QDialogButtonBox::Ok)->click();
    });
    patterns->openFile(path,true);
    const auto& encoded=patterns->data();
    const auto raw=decodeDataset(features,1,true);
    check(accepted && encoded.rows.size()==4 && encoded.profile.maximum.at(0)==2,"training bounds");
    for(size_t i=0;i<raw.rows.size();++i)
        check(encoded.rows[i].id==raw.rows[i].id && encoded.rows[i].split==raw.rows[i].split,"explicit split lost");
    DatasetImport meta;
    decodeDataset("id,class,x,y\nA,X,1,2\n",1.,true,&meta);
    check(!meta.explicitSplit,"unlabelled table should offer automatic split");
    decodeDataset("id,class,role,split,x,y\nA,X,target,train,1,2\n",1.,true,&meta);
    check(meta.explicitSplit,"all-train table has an explicit split");

    const auto sample=decodeDataset("id,class,role,split,t1_ms,t2_ms,t3_ms,t4_ms,t5_ms\n"
        "T01,1,target,train,44.5,141.5,17,25,200\n"
        "A01,1,target,calibration,45.5,141.5,17,25,200\n"
        "A02,2,distractor,calibration,143.5,59,162.5,107,200\n"
        "V01,1,target,test,45,141.5,17,25,200\n"
        "V02,2,distractor,test,142.5,59,162.5,107,200\n");
    requireSpikePrototypes(sample); // Calibration and test targets may share a class.
    bool duplicateRejected=false;
    try{requireSpikePrototypes(encoded);}
    catch(const std::invalid_argument& e){
        duplicateRejected=QString::fromUtf8(e.what()).contains("NClassifier");
    }
    check(duplicateRejected,"duplicate training prototypes accepted");
    const auto ticks=tabular(sample,.0005);
    for(const double step:{.001,.00025,1.}){
        const auto transferred=decodeDataset(ticks,step);
        for(size_t i=0;i<sample.rows.size();++i)
            for(size_t j=0;j<sample.rows[i].seconds.size();++j)
                check(qFuzzyCompare(transferred.rows[i].seconds[j],sample.rows[i].seconds[j]),"changed physical time");
    }
    bool rejected=false;
    try{decodeDataset("id,class,role,split,t1_ticks,t2_ticks\nA,1,target,train,1,2\n",.001);}
    catch(const std::invalid_argument&){rejected=true;}
    check(rejected,"unknown tick period silently assumed");
    patterns->replace(sample);
    patterns->selectRows({0});
    if(QApplication::platformName()=="offscreen"){
        auto* units=patterns->findChild<QComboBox*>("delayUnit");
        auto trigger=[&](QKeySequence shortcut){
            for(auto* a:patterns->findChildren<QAction*>())if(a->shortcut()==shortcut){a->trigger();return;}
            check(false,"missing clipboard action");
        };
        patterns->setStep(.0005);units->setCurrentIndex(2);trigger(QKeySequence::Copy);
        patterns->setStep(.00025);units->setCurrentIndex(0);trigger(QKeySequence::Paste);
        check(patterns->data().rows.size()==6 && patterns->data().rows.back().seconds==sample.rows[0].seconds,"clipboard timing");
        patterns->setStep(.0005);patterns->replace(sample);patterns->selectRows({0});
    }

    // Repeat retains the request, while the editor retains the user's next input.
    threshold->setText("0.0115");
    duration->setText("600");
    auto* step=work->findChild<QPushButton*>("step");
    check(step && step->isEnabled(),"step unavailable");
    QTest::mouseClick(step,Qt::LeftButton);
    QElapsedTimer clock;
    clock.start();
    while(work->busy() && status->property("state").toString()!="paused" && clock.elapsed()<120000)
        QTest::qWait(15);
    check(status->property("state").toString()=="paused" && !compatibility->isEnabled() &&
          !lock->isEnabled() && !discrete->isEnabled(),"editable mode on pause");
    click("pause");
    const auto first=work->results().back().result.responses.at(0).seconds;
    auto edited=sample;
    edited.rows[0].id="EDITED";edited.rows[0].seconds[0]=.0645;
    patterns->replace(edited);threshold->setText("0.013");duration->setText("320");
    click("repeat");
    const auto& repeated=work->results().back();
    check(repeated.result.pattern=="T01" && repeated.dataset.rows[0].id=="T01" &&
        repeated.dataset.rows[0].seconds==sample.rows[0].seconds &&
        repeated.result.responses.at(0).seconds==first &&
        repeated.result.config.threshold==.0115 && patterns->data().rows[0].id=="EDITED","mixed repeat");
    work->saveReport(out.filePath("repeat"));
    auto archived=loadExperiment(out.filePath("repeat"));
    check(archived.result.prototypeIds.at(0)==archived.dataset.rows[0].id,"archive prototype mismatch");

    check(archived.result.config.refinedSynapseLock.has_value() && archived.result.config.discreteStart.has_value() &&
          comparableModes(archived.result,repeated.result),"new archive missing Learner flags");
    archived.result.config.refinedSynapseLock=!archived.result.config.refinedSynapseLock.value();
    check(!comparableModes(archived.result,repeated.result),"changed lock treated as equivalent");
    archived.result.config.refinedSynapseLock.reset();
    archived.result.config.discreteStart.reset();
    archived.conditions.remove("RefinedSynapseLock");archived.conditions.remove("UseDiscreteStart");
    saveExperiment(archived,out.filePath("legacy-flags"),false);
    auto legacy=loadExperiment(out.filePath("legacy-flags"));
    check(!legacy.result.config.refinedSynapseLock && !legacy.result.config.discreteStart &&
          !comparableModes(legacy.result,repeated.result),"legacy values silently inferred");
    patterns->replace(sample);threshold->setText("0.0115");duration->setText("600");
    // Pause at the first finished row. Cancelling must publish this response
    // without counting the pending row or marking the series complete.
    patterns->selectRows({1,3});
    auto* progress=work->findChild<QProgressBar*>();
    auto* pause=work->findChild<QPushButton*>("pause");
    auto* stop=work->findChild<QPushButton*>("stop");
    auto* responses=work->findChild<QTableWidget*>("recognitionRows");
    check(progress && pause && stop && responses,"missing cancellation controls");
    const auto previous=work->results().back().result.responses.size();
    bool pausedAfterRow=false;
    const auto pauseConnection=QObject::connect(progress,&QProgressBar::valueChanged,work,[&]{
        if(!pausedAfterRow && work->results().back().result.responses.size()==previous+1){
            pausedAfterRow=true;pause->click();
        }
    });
    QSignalSpy finished(work,&StructuralTrainingWorkspace::experimentFinished);
    work->findChild<QPushButton*>("verify")->click();
    clock.restart();
    while(work->busy() && !pausedAfterRow && clock.elapsed()<30000)QTest::qWait(10);
    QObject::disconnect(pauseConnection);
    check(pausedAfterRow && work->busy(),"cannot pause after a selected row");
    stop->click();
    const auto& acceptedRows=work->results().back().result.responses;
    check(!work->busy() && status->property("state")=="stopped" && finished.isEmpty() &&
          acceptedRows.size()==previous+1 && acceptedRows.back().pattern.id=="A01" &&
          responses->rowCount()==int(acceptedRows.size()) &&
          responses->item(responses->rowCount()-1,0)->text()=="A01","lost accepted response at stop");
    work->saveReport(out.filePath("stopped"));
    check(loadExperiment(out.filePath("stopped")).result.responses.size()==previous+1,
          "last accepted response missing from saved report");
    tabs->setCurrentIndex(3);views->setCurrentIndex(1);
    click("calibrate");
    auto* apply=work->findChild<QPushButton*>("applyThreshold");
    check(apply->isEnabled(),"no candidate");
    work->findChild<QComboBox*>("criterion")->setCurrentIndex(1);
    check(!apply->isEnabled(),"obsolete threshold still enabled");
    for(auto value:{"0.0115","0.9"}){
        threshold->setText(value);tabs->setCurrentIndex(3);views->setCurrentIndex(1);
        click("testSplit");
    }
    const auto score=evaluateTest(work->results().back().result,Rule::Potential);
    check(score.rule==Rule::Native && score.correct==1 && score.total==2,"repeated test counted more than once");
    const auto* summary=work->findChild<QLabel*>("testSummary");
    check(summary && summary->text().contains("1/2"),"incorrect test denominator in GUI");
    const auto dest=out.filePath("held-out");
    work->saveReport(dest);
    const auto exportScore=QJsonDocument::fromJson(readFile(dest+"/metrics.json")).object()["test"].toObject();
    check(exportScore["correct"].toInt()==1 && exportScore["total"].toInt()==2 &&
          exportScore["rule"]=="native" && readFile(dest+"/test.csv").contains("latest_per_id,native,1,2"),"exported score");
    work->openReport(dest);
    auto* list=work->findChild<QTableWidget*>("experiments");
    check(list && list->rowCount()>=2,"missing run history");
    for(int i=0;i<2;++i){
        auto* item=list->item(list->rowCount()-2+i,0);
        list->scrollToItem(item);QTest::qWait(30);
        QTest::mouseClick(list->viewport(),Qt::LeftButton,i?Qt::ControlModifier:Qt::NoModifier,list->visualItemRect(item).center());
    }
    auto* comparison=work->findChild<QTableWidget*>("runsComparisonRows");
    check(comparison && comparison->rowCount()==2 && comparison->item(0,8)->text().contains("1/2") &&
        comparison->item(1,8)->text().contains("1/2"),"wrong comparison result");

    list->clearSelection();list->selectRow(list->rowCount()-1);
    auto* restore=work->findChild<QPushButton*>("restoreRun");
    check(restore && restore->isEnabled(),"compatible archive cannot be restored");
    // The Windows Qt 5 offscreen plugin crashes in QMessageBox::showEvent.
    // Exercise this confirmation on the isolated native desktop instead.
    if(QApplication::platformName()!="offscreen"){
        auto shorter=sample;
        for(auto& row:shorter.rows)row.seconds.erase(row.seconds.begin());
        patterns->replace(shorter);
        bool prompted=false;
        QTimer::singleShot(0,work,[&]{
            if(auto* box=qobject_cast<QMessageBox*>(QApplication::activeModalWidget())){
                prompted=box->objectName()=="inputCountChanged";
                box->reject();
            }
        });
        restore->click();
        check(prompted && patterns->data().rows.front().seconds.size()==4,"archive replaced mismatched input width");
        patterns->replace(sample);
    }

    ExperimentResult network;
    network.labels={"north","south"};
    PatternResponse two;
    two.pattern={"V","north",Role::Target,Split::Test};
    two.outputs={{{.01},.8},{{.02},.3}};
    network.responses={two};
    check(evaluateTest(network,Rule::Native).correct==0 && evaluateTest(network,Rule::First).correct==1 &&
          evaluateTest(network,Rule::MostSpikes).correct==0 && evaluateTest(network,Rule::Potential).correct==1,
          "multiclass decision rule ignored");
}
}

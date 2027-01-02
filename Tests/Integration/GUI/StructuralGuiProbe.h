#pragma once
#include "../../../Libraries/Nmsdk-PulseLib/GUI/Qt/PulseLibNeuronLearnerComponentControllerWidget.h"
#include "../../../Libraries/Nmsdk-PulseLib/GUI/Qt/PulseLibNeuronTrainerComponentControllerWidget.h"
#include <QTest>
#include <QDialogButtonBox>
#include "TrainingPanelChecks.h"
#include "TrainingResearchChecks.h"
#include <QSignalSpy>
#include <QScreen>
#include <QFontDatabase>
#include <QClipboard>
#include <QToolButton>
#include <QFile>
#include <QTreeWidget>
#include <QMenuBar>
#include <QJsonDocument>
#include <QWindow>

namespace structural_test
{
using namespace NMSDK::structural;
using namespace NMSDK::structural::ui;
inline void schedule(UGEngineControlWidget& window, RDK::UApplication& app)
{
    QTimer::singleShot(450,&window,[&window,&app] {
        if(QApplication::platformName()=="offscreen")
        {
            QFontDatabase::addApplicationFont("C:/Windows/Fonts/segoeui.ttf");
            QApplication::setFont(QFont("Segoe UI",9));
        }
        QDir dir(qEnvironmentVariable("NMSDK_GUI_OUT"));
        if(!dir.mkpath(".")) std::_Exit(42);
        QFile log(dir.filePath("qa.txt"));
        log.open(QIODevice::WriteOnly);
        auto report=[&](QString text){log.write(text.toUtf8()+"\n");log.flush();};
        auto expect=[&](bool ok,QString why){if(!ok) throw std::runtime_error(why.toStdString());};
        auto grab=[&](QWidget* w,QString name) {
            QApplication::processEvents();
            auto shot=w->grab();
            expect(!shot.isNull() && shot.save(dir.filePath(name+".png")),name);
            shot.scaledToWidth(qMin(1024,shot.width()),Qt::SmoothTransformation).save(dir.filePath(name+"-preview.png"));
            report(QString("%1 %2 x %3").arg(name).arg(w->width()).arg(w->height()));
        };
        try
        {
            auto type=qEnvironmentVariable("NMSDK_TYPE","NNeuronLearner");
            auto scenario=qEnvironmentVariable("NMSDK_SCENARIO","smoke");
            auto width=qEnvironmentVariableIntValue("NMSDK_WIDTH");
            auto height=qEnvironmentVariableIntValue("NMSDK_HEIGHT");
            if(width<=0) width=1120;
            if(height<=0) height=640;
            expect(app.GetProjectOpenFlag(),"project");
            UComponentGuiContext ctx{type=="NPCAClassifier"?"NPCAClassifier":"Subject",type,0};
            auto* modeMenu=window.findChild<QMenu*>("scenarioMenu");
            expect(modeMenu && modeMenu->title()=="Mode","single Mode menu");
            QStringList titles;
            std::function<void(QAction*)> inspect=[&](QAction* action){
                if(action->isSeparator())return;
                report("action "+action->text());
                const auto* menu=qobject_cast<QMenu*>(action->parent());
                const bool languageName=menu && menu->objectName()=="languageMenu" &&
                    action->text()==QString::fromUtf8("Русский");
                expect(languageName || !action->text().contains(QRegularExpression("[А-Яа-яЁё]")),
                       "non-English command: "+action->text());
                if(auto* sub=action->menu()){
                    if(sub->objectName()=="menuRecentConfigs")return;
                    for(auto* child:sub->actions())inspect(child);
                }
            };
            for(auto* action:window.menuBar()->actions()){
                titles<<action->text();inspect(action);
            }
            expect(titles.indexOf("View")>=0 && titles.indexOf("View")+1==titles.indexOf("Window"),"View before Window");
            expect(titles.count("Mode")==1 && !titles.contains("Laboratory") && !titles.contains("Experiments"),"one switcher");
            expect(modeMenu->findChild<QAction*>("switch-designer")->isChecked(),"current mode");
            expect(window.findChild<QMenu*>("menuFile")->findChild<QAction*>("neuronLabCopy"),"copy action in File");
            expect(!modeMenu->findChild<QMenu*>("startupMenu"),"startup belongs in View");
            if(type=="NNeuronLearner")
            {
                PulseLibNeuronLearnerComponentControllerWidget old(nullptr,&app);
                old.setComponentContext(ctx);old.resize(780,570);old.show();grab(&old,"baseline");
            }
            if(type=="NNeuronTrainer")
            {
                PulseLibNeuronTrainerComponentControllerWidget old(nullptr,&app);
                old.setComponentContext(ctx);old.resize(780,570);old.show();grab(&old,"baseline");
            }
            QTimer watchdog;
            QObject::connect(&watchdog,&QTimer::timeout,&window,[&]{
                auto* dialog=QApplication::activeModalWidget();
                if(dialog && (dialog->objectName()=="trainingSaveQuestion" || dialog->objectName()=="designerSaveQuestion")){
                    auto* buttons=dialog->findChild<QDialogButtonBox*>();
                    if(scenario=="menu" && buttons && buttons->button(QDialogButtonBox::Discard))
                        buttons->button(QDialogButtonBox::Discard)->click();
                    else dialog->close();
                    return;
                }
                if(auto* box=qobject_cast<QMessageBox*>(dialog))
                {
                    report("modal "+box->text());
                    if(scenario=="menu" && box->standardButtons().testFlag(QMessageBox::Discard))
                        box->button(QMessageBox::Discard)->click();
                    else if(scenario=="menu" && box->standardButtons().testFlag(QMessageBox::Yes))
                        box->button(QMessageBox::Yes)->click();
                    else box->reject();
                }
            });
            watchdog.start(200);
            if(scenario=="menu")
            {
                app.SetConfigsMainPath(dir.absolutePath().toStdString()+"/");
                qputenv("NMSDK_TRAINING_USER_DIR",(dir.absolutePath()+"/Users/StructuralTraining").toUtf8());
                grab(&window,"design");
                modeMenu->ensurePolished();modeMenu->adjustSize();grab(modeMenu,"modes");
                modeMenu->findChild<QAction*>("switch-structural-training")->trigger();
                QTest::qWait(150);
                expect(!window.isVisible(),"designer hidden");
                QAction* menu=nullptr;
                for(auto* top:QApplication::topLevelWidgets())
                    if(top->objectName()=="structuralMain" && top->isVisible())menu=top->findChild<QAction*>("newMC03Learner");
                expect(menu,"multiclass template belongs to training");
                menu->trigger();
                QTest::qWait(500);
                auto path=QDir::fromNativeSeparators(QString::fromLocal8Bit(app.GetProjectPath().c_str()));
                report(path);
                expect(path.contains("/Users/StructuralTraining/MC03Learner-"),"demo not loaded");
                expect(QFileInfo::exists(QDir(path).filePath("patterns.json")),"missing patterns");

                for(auto* w:QApplication::allWidgets())
                    if(auto* form=qobject_cast<StructuralTrainingWorkspace*>(w))
                        if(form->isVisible()) {grab(form->window(),"created");report("PASS"); std::_Exit(0);}
                expect(false,"new workspace not opened");
            }
            if(qEnvironmentVariableIsSet("PANEL_DARK"))UStyleManager::instance()->switchTheme("Modern Dark",qApp);
            window.openComponentGuiFromScheme(ctx);
            QTest::qWait(100);
            expect(!window.isVisible(),"no embedded workspace");
            StructuralTrainingWorkspace* pane=nullptr;
            for(auto* w:QApplication::allWidgets())
                if(auto* training=qobject_cast<StructuralTrainingWorkspace*>(w)) pane=training;
            expect(pane,"registered form");
            expect(pane->window()->objectName()=="structuralMain" && pane->isVisible(),"separate mode");
            grab(pane->window(),"host");
            if(scenario=="panel"){
                panel_test::run(pane,expect,grab,true);
                report("PASS");std::_Exit(0);
            }
            if(scenario=="host")
            {
                auto original=app.GetProjectPath();
                pane->window()->findChild<QAction*>("switch-designer")->trigger();
                QTest::qWait(150);
                expect(window.isVisible() && !pane->isVisible() && app.GetProjectPath()==original,"return to design");
                window.openComponentGuiFromScheme(ctx);QTest::qWait(150);
                expect(pane->isVisible() && !window.isVisible() && app.GetProjectPath()==original,"resume same training");
                grab(pane->window(),"resumed");
                report("PASS");
                std::_Exit(0);
            }
            const bool hosted=scenario=="repeat-host";
            auto* current=hosted?pane:new StructuralTrainingWorkspace(nullptr,&app);
            if(!hosted){
                current->setComponentContext(ctx);
                current->resize(width,height);current->show();
            }
            auto& w=*current;
            auto get=[&](QString id){
                auto* item=w.findChild<QWidget*>(id);
                expect(item,"missing "+id);
                return item;
            };
            auto state=[&](){return get("trainingStatus")->property("state").toString();};
            auto status=[&](){return static_cast<QLabel*>(get("trainingStatus"))->text();};
            auto click=[&](QString id){
                auto* item=get(id);
                expect(item->isEnabled() && item->isVisible(),"blocked "+id+" "+status());
                QTest::mouseClick(item,Qt::LeftButton);
                if(state()=="error") throw std::runtime_error(status().toStdString());
            };
            auto wait=[&](QString target){
                QElapsedTimer clock;clock.start();
                while(state()!=target && state()!="error" && state()!="limit" && clock.elapsed()<900000)
                {
                    QTest::qWait(15);
                }
                report(state()+" "+status());
                expect(state()==target,"expected "+target);
            };
            auto* tabs=static_cast<QTabWidget*>(get("trainingTabs"));
            auto* table=static_cast<QTableWidget*>(get("patterns"));
            auto* editor=w.findChild<PatternDatasetWidget*>();
            auto* mode=static_cast<QComboBox*>(get("protocol"));
            QSignalSpy completed(current,&StructuralTrainingWorkspace::experimentFinished);
            QSignalSpy states(current,&StructuralTrainingWorkspace::stateChanged);
            report("open "+state()+" "+status());
            expect(state()=="ready","startup");
            if(scenario=="research"){
                training_research::run(current,dir);
                report("PASS");
                std::_Exit(0);
            }
            QTest::qWait(80);
            grab(current,"ready");
            auto bounds=[&](QString id){
                auto* item=get(id);
                QRect rect(item->mapTo(current,QPoint()),item->size());
                expect(rect.width()>12 && rect.height()>10 && current->rect().contains(rect),"clipped "+id);
                return rect;
            };
            expect(!bounds("train").intersects(bounds("verify")),"button collision");
            bounds("report");bounds("protocol");
            report(QString("table %1 x %2").arg(table->rowCount()).arg(table->columnCount()));
            expect(table->rowCount()>0,"empty dataset");
            for(auto id:{"train","verify","initialStructure","protocol","trainingStatus","report"})
            {
                auto* item=get(id);
                auto at=item->mapTo(current,QPoint());
                report(QString("%1 %2 %3 %4 %5 %6").arg(id).arg(at.x()).arg(at.y()).arg(item->width()).arg(item->height()).arg(item->isVisible()));
            }
            auto* structureViews=w.findChild<QTabWidget*>("structureViews");
            auto* recognitionViews=w.findChild<QTabWidget*>("recognitionViews");
            auto* archiveViews=w.findChild<QTabWidget*>("archiveViews");
            if(structureViews && structureViews->isTabVisible(1))
            {
                tabs->setCurrentIndex(1);structureViews->setCurrentIndex(1);grab(current,"network");
                auto* graph=get("classifierMap");
                QTest::mouseClick(graph,Qt::LeftButton,Qt::NoModifier,QPoint(130,65));
                expect(tabs->currentIndex()==1 && structureViews->currentIndex()==0,"prototype navigation");
            }
            tabs->setCurrentIndex(1);if(structureViews)structureViews->setCurrentIndex(0);grab(current,"structure");
            tabs->setCurrentIndex(4);grab(current,"settings");
            tabs->setCurrentIndex(0);
            if(scenario=="geometry")
            {
                auto source=editor->data();
                auto copy=decodeDataset(QJsonDocument(encodeDataset(source)).toJson());
                expect(copy.rows[0].seconds==source.rows[0].seconds,"JSON roundtrip");
                auto pasted=decodeDataset(tabular(source,1.));
                expect(pasted.rows.size()==source.rows.size() && pasted.rows[0].seconds==source.rows[0].seconds,"TSV roundtrip");
                auto other=decodeDataset("1,5;2,25;5\n",.001);
                expect(other.rows[0].seconds.size()==3 && other.rows[0].seconds.back()==.005,"decimal comma");
                auto raw=decodeDataset("id,class,x,y\na,1,1,5\nb,2,2,5\n",1,true);
                raw.profile.fit(raw.rows);
                expect(raw.profile.encode(raw.rows.front().features).size()==3,"features");
                for(int n:{0,1,150,1000})
                {
                    PatternDataset data;
                    for(int i=0;i<n;++i)
                    {
                        auto row=source.rows.front();
                        row.id=std::to_string(i);
                        row.seconds.resize(n==1?2:n==150?16:64,.12);
                        data.rows.push_back(row);
                    }
                    editor->replace(data);
                    expect(table->rowCount()==n,"row count");
                    grab(current,QString("dataset-%1").arg(n));
                }
                editor->replace(source);
                auto input=table->item(0,4);
                input->setText("-1");
                QTest::qWait(40);
                expect(editor->data().rows[0].seconds[0]>=0,"delay validation");
                grab(current,"invalid-input");
            }
            else if(scenario!="open")
            {
                if(scenario=="series")
                {
                    auto set=editor->data();
                    set.rows.resize(1);
                    auto perturbed=set.rows.front();
                    perturbed.id="second";
                    perturbed.seconds[0]+=.003;
                    set.rows.push_back(perturbed);
                    editor->replace(set);
                    for(int modeIndex:{1,4,5})
                    {
                        mode->setCurrentIndex(modeIndex);
                        editor->selectRows({0,1});
                        const int count=int(current->results().size());
                        click("train");wait("complete");
                        expect(int(current->results().size())==count+2,"two runs");
                        const auto& runs=current->results();
                        if(modeIndex==1)
                            expect(runs[count].result.initial.sameGraph(runs[count+1].result.initial),"independent initial graph");
                        else
                        {
                            const auto& before=runs[count].result;
                            const auto& after=runs[count+1].result;
                            expect(before.finalStructure.sameGraph(after.initial),"lost first structure");
                            expect(after.responses.size()==3 && after.responses[0].stage=="before" &&
                                   after.responses[1].stage=="prior" && after.responses[2].stage=="additional","missing forgetting check");
                        }
                        report(QString("series %1").arg(modeIndex));
                    }
                    tabs->setCurrentIndex(3);if(recognitionViews)recognitionViews->setCurrentIndex(0);grab(current,"forgetting");
                    tabs->setCurrentIndex(5);if(archiveViews)archiveViews->setCurrentIndex(0);grab(current,"series");
                    report("PASS");
                    std::_Exit(0);
                }
                if(scenario=="compare") mode->setCurrentIndex(3);
                if(scenario=="repeat" || hosted)
                {
                    auto* list=static_cast<QTableWidget*>(get("experiments"));
                    auto* comparison=get("runsComparison");
                    auto* rows=static_cast<QTableWidget*>(get("runsComparisonRows"));
                    expect(!list->rowCount() && comparison->isHidden(),"initial empty comparison");
                    editor->selectRows({0});
                    click("train");wait("complete");
                    expect(list->rowCount()==1 && comparison->isHidden(),"single run");
                    click("repeat");wait("complete");
                    const auto& results=current->results();
                    expect(results.size()==2 && results[0].result.finalStructure.sameGraph(results[1].result.finalStructure) &&
                           results[0].result.seconds==results[1].result.seconds,"repeat drift");
                    tabs->setCurrentIndex(5);if(archiveViews)archiveViews->setCurrentIndex(0);
                    expect(list->rowCount()==2,"two runs available for comparison");
                    list->selectRow(0);
                    report("Ctrl+click second run");
                    QTest::mouseClick(list->viewport(),Qt::LeftButton,Qt::ControlModifier,
                                      list->visualRect(list->model()->index(1,0)).center());
                    expect(list->selectionModel()->selectedRows().size()==2,"two selected runs");
                    expect(comparison->isVisible() && rows->rowCount()==2,"comparison of two runs");
                    grab(current,"comparison");
                    bool enlarged=false;
                    QTimer::singleShot(100,current,[&]{
                        if(auto* dialog=qobject_cast<QDialog*>(QApplication::activeModalWidget())){
                            enlarged=true;
                            dialog->reject();
                        }
                    });
                    click("enlargeRunsComparison");
                    expect(enlarged,"comparison zoom");
                    list->clearSelection();
                    expect(comparison->isHidden(),"clear comparison");
                    list->selectRow(0);
                    click("repeat");wait("complete");
                    tabs->setCurrentIndex(5);if(archiveViews)archiveViews->setCurrentIndex(0);
                    expect(list->rowCount()==3,"third repeat");
                    list->setCurrentCell(0,0);
                    list->selectRow(0);
                    report("Shift+click third run");
                    QTest::mouseClick(list->viewport(),Qt::LeftButton,Qt::ShiftModifier,
                                      list->visualRect(list->model()->index(2,0)).center());
                    expect(list->selectionModel()->selectedRows().size()==3 && comparison->isVisible()
                           && rows->rowCount()==3,"comparison of three runs");
                    auto folder=dir.filePath("summary");
                    auto* options=get("fullTraces");
                    if(static_cast<QCheckBox*>(options)->isChecked()) static_cast<QCheckBox*>(options)->click();
                    current->saveReport(folder);
                    expect(!QFileInfo::exists(folder+"/traces.bin"),"summary unexpectedly contains raw traces");
                    current->openReport(folder);
                    expect(current->results().back().result.history.size()==23,"summary lost history");
                    report("PASS");
                    std::_Exit(0);
                }
                if(scenario=="cancel")
                {
                    click("train"); QTest::qWait(90); click("stop");wait("stopped");
                    click("undoRebuild");wait("ready");
                    expect(editor->data().rows.size()==147,"lost dataset on rollback");
                    auto original=editor->data();
                    original.rows[0].split=Split::Test;
                    editor->replace(original);editor->selectRows({0});
                    QTest::mouseClick(get("train"),Qt::LeftButton);
                    wait("error");grab(current,"error");
                    report("PASS");
                    std::_Exit(0);
                }
                editor->selectRows({0});
                click("train");
                grab(current,"running");
                click("pause");wait("paused");grab(current,"paused");
                click("step");wait("paused");
                click("pause");wait("complete");
                grab(current,"complete");
                expect(completed.count()==1 && states.count()>=5,"session transitions");
                const auto& data=current->results().back().result;
                if(type=="NClassifier" || type=="NSpikeClassifier")
                {
                    auto* select=static_cast<QComboBox*>(get("tracePrototype"));
                    expect(select->count()==int(data.prototypeIds.size()),"prototype count");
                    auto* signalsBox=static_cast<QComboBox*>(get("signalKind"));
                    signalsBox->setCurrentIndex(0);
                    select->setCurrentIndex(select->count()-1);
                    expect(!data.responses.front().trace.front().details.empty(),"per-prototype measurements");
                    grab(current,"prototype-signals");
                    signalsBox->setCurrentIndex(6);
                }
                expect(!data.history.empty() && data.complete && !data.responses.empty(),"training history");
                expect(!data.responses.front().trace.empty(),"empty control trace");
                expect(data.responses[0].outputs.at(0).peak>0,"flat response");
                if(type=="NNeuronLearner" && scenario!="compare")
                    expect(data.history.size()==23 && data.effective==20 && data.finalStructure.lengths==
                        std::vector<int>{18,7,20,20,1} && std::abs(data.seconds-15.341)<1e-8,"Iris 22 baseline");
                if(scenario=="compare")
                {
                    auto& runs=current->results();
                    expect(runs.size()==3 && runs[1].result.history.empty() &&
                        runs[1].result.initial.sameGraph(runs[2].result.initial),"three-mode comparison");
                }
                tabs->setCurrentIndex(2);grab(current,"history");
                tabs->setCurrentIndex(1);grab(current,"trained-structure");
                tabs->setCurrentIndex(0);click("verify");wait("complete");
                grab(current,"recognition");
                if(scenario=="smoke" && type=="NNeuronLearner")
                {
                    tabs->setCurrentIndex(3);if(recognitionViews)recognitionViews->setCurrentIndex(1);click("calibrate");wait("complete");
                    grab(current,"threshold");
                    int correct=0,n=0;
                    for(auto& row:current->results().back().result.responses) if(row.stage=="confirm")
                    {
                        correct+=(!row.decision().empty())==(row.pattern.label=="1" && row.pattern.role==Role::Target);
                        ++n;
                    }
                    report(QString("confirmed %1/%2").arg(correct).arg(n));
                    expect(correct==15 && n==15,"LTZ calibration");
                    click("applyThreshold");
                    auto heldOut=editor->data();
                    int retained=0;
                    heldOut.rows.erase(std::remove_if(heldOut.rows.begin(),heldOut.rows.end(),[&](const auto& pattern) {
                        if(pattern.split!=Split::Test) return false;
                        if(pattern.id=="7" || pattern.id=="56" || pattern.id=="106")
                        { ++retained; return false; }
                        return true;
                    }),heldOut.rows.end());
                    expect(retained==3,"test split examples");
                    editor->replace(heldOut);
                    click("testSplit");wait("complete");
                    tabs->setCurrentIndex(3);if(recognitionViews)recognitionViews->setCurrentIndex(0);
                    auto* matrix=static_cast<QTableWidget*>(get("confusion"));
                    int cells=0;
                    for(int i=0;i<2;++i) for(int j=0;j<2;++j) cells+=matrix->item(i,j)->text().toInt();
                    expect(cells==3,"calibration leaked into test metrics");
                    QTest::qWait(50);
                    grab(current,"held-out");
                    report("held out 3/3 presentations");
                    auto edited=heldOut;
                    auto& reused=edited.rows.at(1);
                    expect(reused.split==Split::Calibration,"missing calibration example");
                    reused.id="renamed";
                    reused.split=Split::Test;
                    editor->replace(edited);
                    tabs->setCurrentIndex(3);if(recognitionViews)recognitionViews->setCurrentIndex(1);
                    QTest::mouseClick(get("testSplit"),Qt::LeftButton);
                    expect(state()=="error" && status().contains("renamed"),"reassigned calibration row leaked");
                    report("renamed calibration row rejected");
                    editor->replace(heldOut);
                    tabs->setCurrentIndex(3);if(recognitionViews)recognitionViews->setCurrentIndex(0);
                }
                if(type=="NClassifier")
                {
                    tabs->setCurrentIndex(1);if(structureViews)structureViews->setCurrentIndex(1);grab(current,"active-network");
                    auto shortSet=editor->data();
                    shortSet.rows.erase(std::remove_if(shortSet.rows.begin(),shortSet.rows.end(),[](auto& row){
                        return row.split!=Split::Train && row.id!="1" && row.id!="51" && row.id!="101";
                    }),shortSet.rows.end());
                    editor->replace(shortSet);
                    tabs->setCurrentIndex(3);if(recognitionViews)recognitionViews->setCurrentIndex(1);
                    static_cast<QLineEdit*>(get("sweepFactors"))->setText("0.95 1");
                    click("calibrate");wait("complete");
                    expect(static_cast<QTableWidget*>(get("thresholdSweep"))->rowCount()==2,"network calibration");
                    grab(current,"prototype-calibration");
                    static_cast<QComboBox*>(get("sweepAxis"))->setCurrentIndex(1);
                    click("calibrate");wait("complete");
                    grab(current,"or-calibration");
                }
                tabs->setCurrentIndex(5);if(archiveViews)archiveViews->setCurrentIndex(0);grab(current,"experiments");
                auto path=dir.filePath("archive");
                current->saveReport(path);
                current->openReport(path);
                expect(current->results().back().result.history.size()==current->results().front().result.history.size()
                    || scenario=="compare","archive history");
                auto& saved=current->results().back();
                expect(saved.trained.structures.size()==saved.result.prototypeIds.size(),"missing prototype structures");
                expect(!saved.result.responses.back().trace.empty(),"archive trace");
                if(type=="NClassifier" || type=="NSpikeClassifier")
                    expect(!saved.result.responses.back().trace.front().details.empty(),"prototype trace");
                report("archive ok");
                click("restoreRun");
                expect(state()=="ready","load archived structure");
                click("undoRebuild");
                expect(state()=="ready","restore");
            }
            report("PASS");
            std::_Exit(0);
        }
        catch(const std::exception& e){report("ERROR "+QString::fromUtf8(e.what()));std::_Exit(43);}
        catch(...){report("ERROR RDK");std::_Exit(44);}
    });
}
}

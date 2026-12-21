#pragma once
#include "UiDensity.h"
#include <QTest>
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

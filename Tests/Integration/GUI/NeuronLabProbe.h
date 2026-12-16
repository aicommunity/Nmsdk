#pragma once
#include <QTest>
#include "../../../Rdk/Deploy/Include/rdk_cpp_init.h"
#include "UiDensity.h"
#include "GUI/Qt/NeuronLab/NeuronLabWorkspace.h"
namespace lab_test {
using namespace NMSDK::lab;
inline void log(QString s){
    QFile f(home()+"/tests.log");f.open(QIODevice::WriteOnly|QIODevice::Append);f.write(s.toUtf8()+"\n");
}
inline void ensure(bool ok,QString info){log((ok?"OK ":"FAIL ")+info);if(!ok)std::_Exit(42);}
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
                else ensure(initialButtons==boxes,"stable toolbar");
            };
            auto shot=[&](QString id){
                QTest::qWait(70);
                for(auto b:w.findChildren<QPushButton*>())if(b->isVisible() && b->width()<b->fontMetrics().horizontalAdvance(b->text())+12)
                    log("CLIP "+id+" "+b->text());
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
            ensure(w.catalog.list->count()==6,"6 publications");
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
            cat.kind->setCurrentIndex(2);ensure(cat.configs->rowCount()==68,"68 configurations");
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
            w.launch();wait([&]{return !w.process;});
            ensure(w.record.count()==0&&w.status->text().contains("ConfigurationValid")&&w.model.get("PGenerator.Amplitude").toDouble()==1.,"rejected invalid amplitude and restored copy");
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

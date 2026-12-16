#pragma once
#include <QTest>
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
            auto pick=[&](QString key){
                auto obj=w.findCard(key);Project p;p.open(assets()+"/../SpikeSamples/NM-Neurons/"+obj["path"].toString());w.attach(p,obj);
                w.view->setCurrentIndex(0);w.layoutView();
            };
            auto shot=[&](QString id){
                QTest::qWait(70);
                for(auto b:w.findChildren<QPushButton*>())if(b->isVisible() && b->width()<b->sizeHint().width()-2)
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
                QPalette pal;pal.setColor(QPalette::Base,QColor("#1c2936"));pal.setColor(QPalette::Window,QColor("#253240"));
                pal.setColor(QPalette::Button,QColor("#364352"));pal.setColor(QPalette::AlternateBase,QColor("#2e3948"));
                for(auto role:{QPalette::Text,QPalette::ButtonText,QPalette::WindowText})pal.setColor(role,QColor("#f5f7f9"));qApp->setPalette(pal);
            }
            if(qEnvironmentVariableIsSet("LAB_FONT")){auto f=qApp->font();f.setPointSize(13);qApp->setFont(f);}
            main->showNormal();main->resize(qEnvironmentVariableIntValue("LAB_WIDTH"),qEnvironmentVariableIntValue("LAB_HEIGHT"));
            ensure(w.catalog.list->count()==18,"18 articles");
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
            shot("home");w.catalog.kind->setCurrentIndex(1);ensure(w.catalog.list->count()==68,"68 projects");
            for(auto key:{"Fig5","N02Tree","N02Six","N05Edges","CableNeuronMulti"}){
                pick(key);shot(key);
            }
            pick("Fig5");w.view->setCurrentIndex(4);w.explain();shot("article");
            if(mode=="visual"){w.view->setCurrentIndex(3);shot("series");std::_Exit(0);}
            w.view->setCurrentIndex(0);w.duration->setValue(120);
            QTest::mouseClick(w.step,Qt::LeftButton);
            wait([&]{return w.paused||!w.process;});ensure(w.record.count()==1,"step "+w.status->text().right(300));
            QTest::mouseClick(w.play,Qt::LeftButton);wait([&]{return !w.process;});
            ensure(w.record.count()==960,"960 ticks "+w.status->text());w.view->setCurrentIndex(2);shot("compare");
            auto path=w.directory;w.openFile(path+"/experiment.json");ensure(w.record.count()==960,"reopened");
            w.exportData("HTML");w.exportData("CSV");w.exportData("SVG");w.exportData("PNG");w.exportData("Excel XML");w.exportData("PDF");
            pick("SingleComparison");auto& e=w.editor;e.nodes->setCurrentText("NSingle.Soma1");e.action->setCurrentIndex(1);w.transform();
            ensure(paths(w.model.model).contains("NSingle.Dendrite1_1"),"elongate");w.undo(false);w.undo(true);
            e.nodes->setCurrentText("NSingle.Dendrite1_1");e.action->setCurrentIndex(3);w.transform();
            e.source->setCurrentText("PGenerator");e.dest->setCurrentText("NSingle.Dendrite1_1.ExcSynapse2");e.action->setCurrentIndex(6);w.transform();
            row(w.stim.pulses,{"1","1","1"});w.applyStimulus();w.duration->setValue(8);run();
            int col=w.record.col("PGenerator.Output");ensure(col>=2 && w.record.events(col,0,.008).size()==1,"one pulse");
            shot("changed");
            pick("SingleComparison");e.nodes->setCurrentText("NSingle");e.action->setCurrentIndex(0);w.transform();
            e.source->setCurrentText("NSingle");e.dest->setCurrentText("Cell1");e.action->setCurrentIndex(7);w.transform();w.duration->setValue(4);run();
            pick("Fig5");w.view->setCurrentIndex(3);w.duration->setValue(10);
            w.series.x->setCurrentText("PGenerator.Delay");w.series.xs->setText("0.001 0.003");
            w.series.y->setCurrentText("PGenerator.Amplitude");w.series.ys->setText("1 0.5");w.startSeries();
            wait([&]{return !w.process&&w.series.plan["points"].toArray().last().toObject()["done"].toBool();});
            shot("matrix");w.openPoint(0);ensure(w.record.count()==80,"point");
            log("DONE");std::_Exit(0);
        }catch(std::exception& e){log("FAIL "+QString::fromUtf8(e.what()));std::_Exit(43);}
    });
}
}

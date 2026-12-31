#pragma once
#include "GUI/Qt/NeuronLab/NeuronLabWorkspace.h"
#include <QTest>

namespace lab_test {
inline void seriesPracticeChecks(NMSDK::lab::NeuronLabMainWindow& main,
                                 NMSDK::lab::NeuronLabWorkspace& w) {
    using namespace NMSDK::lab;
    const auto root=home()+"/portal/";
    require(qApp->platformName()=="offscreen"&&!qEnvironmentVariableIsEmpty("NMSDK_PORTAL_TEST_HOME")
            &&QFile::exists(root+"fixture.flag"),"Private course-series fixture required");
    auto wait=[&](const QString& name,const std::function<bool()>& done) {
        QElapsedTimer timer;
        timer.start();
        while(!done()&&timer.elapsed()<35000)QTest::qWait(8);
        require(done(),name+" · "+w.status->text().right(180));
    };
    auto gate=[&](const QString& key){wait(key,[&]{return QFile::exists(root+key);});};
    auto click=[](QPushButton* b,const QString& name){
        require(b&&b->isVisible()&&b->isEnabled(),"Missing button "+name);
        QTest::mouseClick(b,Qt::LeftButton);
    };
    auto& s=w.series;
    QJsonArray started;
    auto boundary=[&](const QString& name,int expected) {
        const auto evidence=main.courseEvidence();
        require(evidence.size()==expected&&evidence==main.courseEvidence(),"Unexpected evidence "+name);
        auto relative=[](const QString& path){return path.isEmpty()?QString():QDir(home()).relativeFilePath(path);};
        const auto item=QJsonObject{{"lab",main.portalState()},{"directory",relative(w.directory)},
                                     {"series",relative(s.folder)},{"trace",w.record.id},{"started",started},
                                     {"plan",s.plan},{"evidence",evidence}};
        require(main.grab().save(root+name+".png"),"Screenshot failed");
        save(root+name+".json",QJsonDocument(item).toJson());
    };
    auto run=[&](int i) {
        const auto status=main.portalState()["run"].toObject();
        require(w.process&&s.index==i&&status["point"]==i+1&&status["points"]==6&&
                !QUuid(status["id"].toString()).isNull(),"Live point "+QString::number(i+1));
        started.append(status["id"].toString());
    };
    QTest::qWait(35);
    require(main.isVisible()&&!w.process&&w.stack->currentWidget()==w.landing,"Expected empty laboratory");
    boundary("00-ready",0);
    gate("01-measure");
    auto& cat=w.catalog;
    cat.kind->setCurrentIndex(0);
    cat.search->setText("Fig5");
    int article=-1,topic=-1;
    for(int i=0;i<cat.list->count();++i)
        if(cat.list->item(i)->data(Qt::UserRole).toMap().value("id").toString()=="2022")article=i;
    require(article>=0&&cat.list->isVisible(),"Publication 2022");
    cat.list->setCurrentRow(article);
    for(int i=0;i<cat.experiments->rowCount();++i)
        if(cat.experiments->item(i,0)->data(Qt::UserRole).toString()=="72")topic=i;
    require(topic>=0&&cat.experiments->isVisible(),"Experiment 72");
    cat.experiments->setCurrentCell(topic,1);
    const int variant=cat.variant->findData("Fig5");
    require(variant>=0&&cat.variant->isVisible(),"Fig5");
    cat.variant->setCurrentIndex(variant);
    click(cat.explore,"Explore");
    w.view->setCurrentIndex(3);
    QTest::qWait(35);
    require(w.model.hz==8000&&w.reference.count()==3200&&!w.record.count(),"Original Fig5");
    s.preset->setCurrentIndex(0);s.kind->setCurrentIndex(0);
    s.y->setCurrentText("");s.ys->clear();
    s.x->setCurrentText("PGenerator.Delay");s.xs->setText("0.015 0.060 0.090");
    s.repeats->setValue(2);s.metric->setCurrentIndex(0);s.response->setCurrentText("CSNM.Output[0]");
    w.duration->setValue(160);w.cmp.left->setValue(0);w.cmp.right->setValue(160);
    boundary("01-plan",0);
    click(w.findChild<QPushButton*>("startSeries"),"Start series");
    run(0);
    wait("No second point",[&]{return s.index==1&&w.process;});
    run(1);
    click(w.stop,"Stop");
    wait("No interruption",[&]{return !w.process&&s.index==-1;});
    const auto points=s.plan["points"].toArray();
    require(points.size()==6&&points.at(0).toObject()["done"].toBool()&&
            !points.at(1).toObject()["done"].toBool(),"Expected exactly one completed point");
    boundary("02-stop",0);
    click(w.findChild<QPushButton*>("continueSeries"),"Continue");
    run(1);
    for(int i=2;i<6;++i) {
        wait("Missing point "+QString::number(i+1),[&]{return s.index==i&&w.process;});
        run(i);
    }
    wait("No series completion",[&]{return s.index==-1&&!w.process;});
    const auto completed=s.plan["points"].toArray();
    require(completed.size()==6&&completed.at(0)==points.at(0),"First result replaced");
    for(auto p:completed)require(p.toObject()["done"].toBool(),"Incomplete plan");
    boundary("03-series",0);
    const int row=2;
    auto* entry=s.rows->item(row,0);
    require(entry&&s.rows->isVisible(),"60 ms row missing");
    s.rows->scrollToItem(entry);QTest::qWait(25);
    auto pos=s.rows->visualItemRect(entry).center();
    QTest::mouseClick(s.rows->viewport(),Qt::LeftButton,Qt::NoModifier,pos);
    QTest::mouseDClick(s.rows->viewport(),Qt::LeftButton,Qt::NoModifier,pos);
    wait("Open point",[&]{return w.record.id==completed.at(row).toObject()["runId"].toString();});
    require(!w.process&&main.portalState()["run"].isNull(),"Opening a row started a new calculation");
    boundary("04-open",0);
    click(w.findChild<QPushButton*>("repeatPoint"),"Repeat 60 ms");
    require(w.process&&s.index<0,"No independent repetition");
    started.append(main.portalState()["run"].toObject()["id"].toString());
    wait("No repetition completion",[&]{return !w.process;});
    require(w.record.id!=completed.at(row).toObject()["runId"].toString()&&w.record.count()==1280,
            "Repeated trace reused");
    boundary("05-repeat",1);
    gate("06-exit");
}
}

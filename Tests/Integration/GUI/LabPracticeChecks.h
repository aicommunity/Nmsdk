#pragma once
#include "GUI/Qt/NeuronLab/NeuronLabWorkspace.h"
#include <QTest>

namespace lab_test {
inline void labPracticeChecks(NMSDK::lab::NeuronLabMainWindow& main,
                              NMSDK::lab::NeuronLabWorkspace& w) {
    using namespace NMSDK::lab;
    const auto root=home()+"/portal/";
    require(qApp->platformName()=="offscreen" && !qEnvironmentVariableIsEmpty("NMSDK_PORTAL_TEST_HOME")
            && QFile::exists(root+"fixture.flag"),"Private course-lab fixture required");
    auto wait=[&](const QString& name,const std::function<bool()>& done) {
        QElapsedTimer timer;
        timer.start();
        while(!done()&&timer.elapsed()<35000)QTest::qWait(15);
        require(done(),name+" · "+w.status->text().right(180));
    };
    auto gate=[&](const QString& key){wait(key,[&]{return QFile::exists(root+key);});};
    auto click=[](QPushButton* b,const QString& name){
        require(b&&b->isVisible()&&b->isEnabled(),"Missing button "+name);
        QTest::mouseClick(b,Qt::LeftButton);
    };
    auto boundary=[&](const QString& name,int expected) {
        const auto evidence=main.courseEvidence();
        require(evidence.size()==expected&&evidence==main.courseEvidence(),"Unexpected course record "+name);
        const auto state=main.portalState();
        require(!state.contains("evidence")&&!state.contains("course"),"Presence protocol changed");
        const auto location=w.directory.isEmpty()?QString():QDir(home()).relativeFilePath(w.directory);
        require(location.isEmpty()||(!location.contains("..")&&QDir::isRelativePath(location)),"Wrong private path");
        const auto row=QJsonObject{{"lab",state},{"directory",location},{"trace",w.record.id},{"speed",w.speed->currentIndex()},
                                   {"count",w.record.count()},{"rows",evidence}};
        require(main.grab().save(root+name+".png"),"Screenshot failed");
        save(root+name+".json",QJsonDocument(row).toJson());
    };
    QTest::qWait(45);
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
    require(variant>=0&&cat.variant->isVisible(),"Variant Fig5");
    cat.variant->setCurrentIndex(variant);
    click(cat.explore,"Explore");
    w.view->setCurrentIndex(2);
    QTest::qWait(30);
    require(main.portalState()["label"]=="Fig5"&&w.duration->value()==400&&w.model.hz==8000&&
            w.record.count()==0&&w.reference.count()==3200,"Reference and live trace");
    boundary("01-reference",0);
    auto step=[&]{
        click(w.step,"Step");
        wait("Step did not pause",[&]{return w.process&&w.paused&&!w.busy&&w.record.count()==1;});
        require(!main.portalState()["run"].toObject()["pid"].toString().isEmpty(),"No child");
    };
    // A real native click followed by a portal cancellation must not be
    // attributed wholly to the desktop. This exercises the real Qt handler,
    // without an HTTP server or any browser receipt.
    step();
    auto state=main.portalState();
    QJsonObject req{{"action","labStatus"},{"id","1"},{"pid",QString::number(qApp->applicationPid())},
                    {"project",state["project"]},{"runId",state["run"].toObject()["id"]}};
    const auto status=main.portalCommand(req);
    require(status["ok"].toBool()&&status["phase"]=="paused","Read portal control");
    req["action"]="labCancel";req["control"]=status["control"];
    req["command"]=QUuid::createUuid().toString(QUuid::WithoutBraces);
    require(main.portalCommand(req)["ok"].toBool(),"Cancel through lab API");
    wait("Portal stop",[&]{return !w.process;});
    boundary("02-mixed",0);
    step();boundary("03-paused",0);
    click(w.stop,"Stop");
    wait("Stop",[&]{return !w.process;});
    boundary("04-step",1);

    auto complete=[&](int speed,const QString& name,int count){
        w.speed->setCurrentIndex(speed);
        click(w.play,"Run");
        require(w.process,"New console");
        wait(name,[&]{return !w.process;});
        require(main.portalState()["run"].toObject()["phase"]=="completed"&&w.record.count()==3200,
                name+" did not complete");
        boundary(name,count);
    };
    complete(2,"05-slow",1);
    complete(0,"06-fast",2);
    const auto referenceId=w.record.id;
    click(w.cmp.pinRef,"Pin ref.");
    require(w.reference.id==referenceId,"New reference");
    w.view->setCurrentIndex(0);w.showPanel(true);w.tabs->setCurrentIndex(0);
    auto& ed=w.editor;
    ed.nodes->setCurrentIndex(ed.nodes->findText("PGenerator"));
    if(!ed.more->isChecked())ed.more->click();
    QTest::qWait(40);
    int index=-1;
    for(int row=0;row<ed.props->rowCount();++row)
        if(ed.props->item(row,0)->data(Qt::UserRole).toString()=="PGenerator.Amplitude")index=row;
    require(index>=0&&ed.props->isVisible(),"Amplitude editor");
    auto cell=ed.props->item(index,1);
    ed.props->setCurrentCell(index,1);ed.props->scrollToItem(cell);
    ed.props->setFocus();QTest::keyClick(ed.props,Qt::Key_F2);
    auto* number=qobject_cast<QLineEdit*>(QApplication::focusWidget());
    require(number&&ed.props->isAncestorOf(number),"No active value editor");
    number->selectAll();QTest::keyClicks(number,"0.5");QTest::keyClick(number,Qt::Key_Return);
    wait("Amplitude commit",[&]{return w.model.get("PGenerator.Amplitude").toDouble()==.5;});
    require(!w.record.count()&&w.reference.id==referenceId&&w.model.get("IaF.Gain").toDouble()==1 &&
            w.model.get("CSNM.Gain").toDouble()==.3,"Wrong working model");
    boundary("07-edit",2);
    complete(0,"08-half",3);
    w.view->setCurrentIndex(2);QTest::qWait(30);
    auto* menu=w.findChild<QToolButton*>("exportMenu");
    require(menu&&menu->isVisible()&&menu->menu(),"Report menu");
    QAction* csv=nullptr;
    for(auto* a:menu->menu()->actions())if(a->text()=="CSV")csv=a;
    require(csv&&csv->isEnabled(),"CSV action");
    csv->trigger();
    require(QDir(home()).entryList({"Report-*.csv.metadata.json"},QDir::Files).size()==1,"CSV metadata");
    boundary("09-table",3);

    // Drive the normal File dialogs. Keep all I/O in the fixture, including
    // QSettings, and abort a failed selector instead of leaving a modal loop.
    QCoreApplication::setAttribute(Qt::AA_DontUseNativeDialogs);
    auto choose=[&](const QString& path,const std::function<void()>& open) {
        QTimer pump;
        int attempts=0;
        bool picked=false;
        QString diagnosis;
        QObject::connect(&pump,&QTimer::timeout,&main,[&]{
            auto* dialog=qobject_cast<QFileDialog*>(QApplication::activeModalWidget());
            if(!dialog)return;
            if(++attempts>35){dialog->reject();return;}
            const auto target=QFileInfo(path);
            if(attempts==1){
                dialog->setDirectory(target.isDir()?path:target.absolutePath());
                return;
            }
            auto* field=dialog->findChild<QLineEdit*>("fileNameEdit");
            if(attempts%4==2){
                if(field)field->setText(path);
                else dialog->selectFile(path);
                return;
            }
            const auto paths=dialog->selectedFiles();
            if(paths.size()!=1||QFileInfo(paths.first())!=target){
                diagnosis=QString("file=%1 count=%2 field=%3 cwd=%4").arg(target.isFile()).arg(paths.size())
                    .arg(field&&field->text()==path).arg(QFileInfo(dialog->directory().absolutePath())==target);
                return;
            }
            picked=true;
            static_cast<QDialog*>(dialog)->accept();
        });
        pump.start(35);
        open();pump.stop();
        require(picked,"File dialog did not select a private target "+diagnosis);
    };
    const auto exports=home()+"/copies";
    require(QDir().mkpath(exports),"Private copy directory");
    QAction* archive=nullptr;
    for(auto* item:main.findChildren<QAction*>()){
        if(item->text()!=trLab("Архив с данными…","Export archive…"))continue;
        require(!archive && item->property("helpTopic").toString()=="neuron-lab.html#archive",
                "One export command with contextual help");
        archive=item;
    }
    require(archive&&archive->isEnabled(),"Export archive action");
    choose(exports,[&]{archive->trigger();});
    const auto folders=QDir(exports).entryList({"NeuronLab-*"},QDir::Dirs|QDir::NoDotAndDotDot);
    require(folders.size()==1,"One independent copy");
    boundary("10-copy",3);
    const auto experiment=exports+"/"+folders.first()+"/experiment.json";
    require(QFileInfo(experiment).isFile(),"No independent manifest");
    auto* open=w.findChild<QPushButton*>("open");
    require(open&&open->isEnabled(),"Open experiment action");
    choose(experiment,[&]{open->click();});
    require(QFileInfo(w.directory)==QFileInfo(exports+"/"+folders.first())&&
            main.portalState()["run"].isNull()&&!w.process,"No calculation on load");
    boundary("11-read",4);
    gate("12-exit");
}
}

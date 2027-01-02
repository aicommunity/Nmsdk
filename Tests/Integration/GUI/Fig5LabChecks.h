#pragma once
#include "GUI/Qt/NeuronLab/NeuronLabWorkspace.h"
#include <QCryptographicHash>
#include <QTest>

namespace lab_test {
inline void fig5LabChecks(NMSDK::lab::NeuronLabMainWindow& main,
                          NMSDK::lab::NeuronLabWorkspace& w, bool reading)
{
    using namespace NMSDK::lab;
    const auto steps = home()+"/portal/";
    require(qApp->platformName()=="offscreen" && QFile::exists(steps+"fixture.flag") &&
            !qEnvironmentVariableIsEmpty("NMSDK_PORTAL_TEST_HOME"), "Private Fig5 fixture required");
    auto wait=[](const QString& name, const std::function<bool()>& done) {
        QElapsedTimer timer;
        timer.start();
        while (!done() && timer.elapsed()<40000) QTest::qWait(12);
        require(done(), "Timeout waiting for "+name);
    };
    auto gate=[&](const QString& name) { wait(name,[&]{return QFile::exists(steps+name);}); };
    auto click=[](QPushButton* button, const QString& label) {
        require(button && button->isVisible() && button->isEnabled(), "Unavailable button "+label);
        QTest::mouseClick(button,Qt::LeftButton);
    };
    auto sha=[](const Trace& trace) {
        const auto bytes=QByteArray::fromRawData(reinterpret_cast<const char*>(trace.data.constData()),
                                                 int(trace.data.size()*sizeof(double)));
        return QString::fromLatin1(QCryptographicHash::hash(bytes,QCryptographicHash::Sha256).toHex());
    };
    const auto parent=QString::number(qApp->applicationPid());
    auto& cat=w.catalog;
    QTest::qWait(35);
    require(main.isVisible() && w.stack->currentWidget()==w.landing && !w.process &&
            !w.record.count() && !w.reference.count(), "Expected an empty laboratory");
    save(steps+"00-ready.json",QJsonDocument(QJsonObject{{"parent",parent},{"lab",w.portalState()}}).toJson());
    gate("01-measure");

    if (reading) {
        // The observer copied only this experiment after the original GUI exited.
        click(cat.recentButton,"My research");
        const auto file=home()+"/Restored/experiment.json";
        require(cat.history->isVisible() && cat.history->count()==1 &&
                QFileInfo(cat.history->item(0)->data(Qt::UserRole).toString())==QFileInfo(file),
                "The saved experiment is missing from history");
        cat.history->setCurrentRow(0);
        click(cat.findChild<QPushButton*>("openSelectedStudy"),"Open selected study");
        require(!w.process && w.portalState()["run"].isNull() &&
                QFileInfo(w.model.file)==QFileInfo(home()+"/Restored/model/project.ini") &&
                QFileInfo(w.directory)==QFileInfo(home()+"/Restored"), "Wrong or running restored model");
    } else {
        // Select the publication, its experiment and the exact configuration.
        cat.kind->setCurrentIndex(0);
        cat.search->setText("Fig5");
        int paper=-1,topic=-1;
        for (int i=0;i<cat.list->count();++i)
            if (cat.list->item(i)->data(Qt::UserRole).toMap().value("id").toString()=="2022") paper=i;
        require(paper>=0 && cat.list->isVisible(),"Publication 2022");
        cat.list->setCurrentRow(paper);
        for (int i=0;i<cat.experiments->rowCount();++i)
            if (cat.experiments->item(i,0)->data(Qt::UserRole).toString()=="72") topic=i;
        require(topic>=0 && cat.experiments->isVisible(),"Experiment 72");
        cat.experiments->setCurrentCell(topic,1);
        const int variant=cat.variant->findData("Fig5");
        require(variant>=0 && cat.variant->isVisible(),"Fig5 configuration");
        cat.variant->setCurrentIndex(variant);
        click(cat.explore,"Open experiment");
        require(w.portalState()["label"]=="Fig5" && w.article.lesson->currentData().toString()=="72" &&
                !w.record.count() && !w.process,"Opened another catalogue configuration");
    }

    w.view->setCurrentIndex(2); // Compare opens the standard Results tab.
    auto& cmp=w.cmp;
    QTest::qWait(35);
    require(w.stack->currentWidget()==w.work && w.card["name"]=="Fig5" && w.model.hz==8000 &&
            w.duration->value()==400 && w.series.index==-1 && w.reference.count()==3200 &&
            w.reference.names.size()==9 && w.reference.hz==8000 && cmp.left->value()==105 &&
            cmp.right->value()==200 && cmp.left->isVisible() && cmp.right->isVisible() &&
            cmp.results->isVisible() && cmp.signal->isVisible(),"Expected article window 105 to 200 ms");

    // Read the two actual table cells. Do not recalculate them in the probe
    // or use the single set of metrics cached in experiment.json.
    auto measure=[&](const QString& phase, bool reference) {
        const auto& trace=reference ? w.reference : w.record;
        require(&w.current()==&trace && trace.count()==3200 && cmp.runId==trace.id &&
                cmp.referenceId==w.reference.id && !w.process, "Measurement source "+phase);
        QJsonObject readings;
        for (const auto& model:QStringList{"IaF","CSNM"}) {
            const auto key=model+".Output[0]";
            const int index=cmp.signal->findText(key);
            require(index>=0,"Missing signal "+key);
            cmp.signal->setCurrentIndex(index);
            QTest::qWait(25);
            const int col=w.channel();
            require(col>=2 && col==trace.col(key) && trace.clockName(col)=="t1" &&
                    cmp.signal->currentText()==key && cmp.results->isVisible(),"Signal selection "+key);
            auto cell=[&](const QString& label) {
                QString value;
                int count=0;
                for (int row=0;row<cmp.results->rowCount();++row) {
                    if (cmp.results->item(row,0)->text()!=label) continue;
                    value=cmp.results->item(row,1)->text();
                    ++count;
                }
                bool ok=false;
                const double number=value.toDouble(&ok);
                require(count==1 && ok && std::isfinite(number),"Missing or nonnumeric "+label);
                return value;
            };
            const auto unit=trace.unit(col);
            readings[model]=QJsonObject{{"signal",key},{"column",col},{"clock",trace.clockName(col)},
                {"unit",unit},{"max",cell(QString::fromUtf8("Max · ")+unit)},
                {"tMaxMs",cell(QString::fromUtf8("t max · ms"))}};
            // Only the panels, without the temporary path in the status bar.
            if (phase!="full")
                require(w.panels->grab().save(steps+phase+"-"+model+".png"),"Capture "+key);
        }
        return QJsonObject{{"trace",trace.id},{"sha256",sha(trace)},{"columns",int(trace.names.size())},
                           {"startMs",cmp.left->value()},{"endMs",cmp.right->value()},{"readings",readings}};
    };
    QJsonObject observations;
    qint64 child=0;
    if (!reading) {
        observations["archive"]=measure("archive",true);
        w.speed->setCurrentIndex(0);
        click(w.play,"Run");
        auto* worker=w.process;
        require(worker && QFileInfo(worker->program())==QFileInfo(console()) &&
                worker->arguments().contains("--neuron-lab"),"Expected the installed laboratory console");
        // A fast process can finish during the first event-loop turn.
        child=worker->processId();
        const auto connection=QObject::connect(worker,&QProcess::started,&main,[worker,&child]{
            child=worker->processId();
        });
        wait("Fig5 completion",[&]{return !w.process;});
        QObject::disconnect(connection);
        require(child>0 && w.portalState()["run"].toObject()["phase"]=="completed",
                "No completed laboratory run");
    }
    require(!w.process && w.record.hz==8000 && w.record.count()==3200 && w.record.names.size()==30 &&
            w.record.id!=w.reference.id && QFileInfo::exists(w.directory+"/experiment.json"),
            "Expected the complete console recording and a separate reference");
    observations["record"]=measure(reading?"reopened":"completed",false);
    // The global peaks must move outside the study window. Reading a stale
    // label or the saved single-column metric would not detect this change.
    cmp.left->setValue(0);
    cmp.right->setValue(400);
    observations["full"]=measure("full",false);
    cmp.left->setValue(105);
    cmp.right->setValue(200);
    const auto snapshot=w.portalState();
    require(main.portalState()==snapshot && !w.process,"Unexpected worker during review");
    const QJsonObject result{{"parent",parent},{"child",QString::number(child)},{"lab",snapshot},
        {"referenceId",w.reference.id},{"referenceSha256",sha(w.reference)},
        {"directory",QFileInfo(w.directory).fileName()},{"observations",observations}};
    save(steps+"01-measured.json",QJsonDocument(result).toJson());
    gate("02-exit");
}
} // namespace lab_test

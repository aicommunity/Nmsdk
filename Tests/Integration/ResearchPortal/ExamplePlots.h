#pragma once
#include "../GUI/DesignerPracticeChecks.h"
#include "UWatch.h"
#include <QDir>
#include <QFile>
#include <QJsonArray>
#include <QJsonObject>
#include <QTabWidget>
#include <QTest>

namespace example_plots {
using designer_practice::check;

inline void settle() {
    RDK::UIVisualControllerStorage::UpdateInterface(true);
    QApplication::processEvents();
    QTest::qWait(100);
}

inline void advance(UGEngineControlWidget& host,int steps) {
    bool entered=false;
    QTimer::singleShot(0,&host,[&](){
        auto* dialog=qobject_cast<QInputDialog*>(QApplication::activeModalWidget());
        if(!dialog || dialog->inputMode()!=QInputDialog::TextInput) return;
        dialog->setTextValue(QString::number(steps));
        entered=true;
        dialog->accept();
    });
    designer_practice::trigger(host,"actionRunNSteps");
    QElapsedTimer timer;
    timer.start();
    while(host.calculationScheduled() && timer.elapsed()<30000) QApplication::processEvents();
    check(entered && !host.calculationScheduled(),"calculating steps");
    settle();
    QTest::qWait(250);
    settle();
}

// Read QLineSeries itself. The existence of a saved address or a data reader
// alone is insufficient to show that a trace was drawn inside the axes.
inline QJsonObject observe(UWatchChart& graph) {
    QJsonArray series;
    for(int i=0;i<graph.countSeries();++i) {
        const auto* line=graph.getSerie(i);
        check(line && line->isOnline && graph.isSerieEnabled(i) &&
              line->isVisible() && line->count()>0,"missing Watch samples");
        QJsonArray samples;
        for(int j=0;j<line->count();++j) {
            const auto pt=line->at(j);
            check(std::isfinite(pt.x()) && std::isfinite(pt.y()),"nonfinite series");
            samples.append(QJsonArray{pt.x(),pt.y()});
        }
        series.append(QJsonObject{{"source",line->nameComponent},{"property",line->nameProperty},
            {"row",line->Jx},{"column",line->Jy},{"samples",samples}});
    }
    return QJsonObject{{"series",series},{"xMin",graph.getAxisXmin()},{"xMax",graph.getAxisXmax()},
                       {"yMin",graph.getAxisYmin()},{"yMax",graph.getAxisYmax()}};
}

inline QJsonArray run(UGEngineControlWidget& host,const QString& storage,const QString& mode) {
    auto& app=*host.engineApplication();
    const bool cable=mode=="watch-cable";
    const bool fig5=mode=="watch-fig5" || mode=="watch-fig5-input";
    const int page=cable || mode=="watch-fig5" ? 1 : 0;
    const auto source=qEnvironmentVariable("NMSDK_WATCH_EXAMPLE");
    const auto copy=storage+"/Example";
    check(QDir::isAbsolutePath(source) && QDir(source).exists() && QDir().mkdir(copy),"private example");
    QStringList files=QDir(source).entryList(QDir::Files);
    if(fig5 && QFile::exists(source+"/Data/Model_00.xml")) {
        check(QDir(copy).mkdir("Data") && QDir(copy).mkdir("View"),"Fig5 layout");
        files << "Data/Model_00.xml" << "Data/Parameters_00.xml" << "View/Interface.xml";
    }
    for(const auto& name:files)
        check(QFile::copy(source+"/"+name,copy+"/"+name),"copy example");
    const auto project=copy+(fig5?"/project.ini":"/Project.ini");
    QJsonArray result;
    for(int opening=0;opening<2;++opening) {
        check(QFile::exists(project) && app.OpenProject(project.toLocal8Bit().constData()),"open example");
        settle();
        auto* watch=host.findChild<UWatch*>();
        check(watch && watch->watchTabCount()==(cable || fig5?2:1),"watch window");
        watch->show();
        auto* tabs=watch->findChild<QTabWidget*>("tabWidget");
        check(tabs!=nullptr,"tabs");
        // Select the response tab before Reset so the actual chart can subscribe.
        tabs->setCurrentIndex(page);
        settle();
        auto* tab=watch->getCurrentTab();
        check(tab && tab==watch->watchTabAt(page) && tab->countGraphs()==(fig5?1:2),"response charts");
        designer_practice::trigger(host,"actionReset");
        settle();
        for(int batch=0;batch<2;++batch) {
            const int steps=fig5?1600:(cable?800:1500);
            advance(host,steps);
            const double time=MModel_GetDoubleTime(0);
            check(std::abs(time-(batch+1)*steps/(cable || fig5?8000.:2000.))<1e-10,"simulation time");
            QJsonArray graphs;
            for(int index=0;index<tab->countGraphs();++index) {
                auto* graph=tab->getChart(index);
                check(graph && graph->isVisible(),"hidden graph");
                graphs.append(observe(*graph));
            }
            const auto shots=qEnvironmentVariable("NMSDK_WATCH_SHOTS");
            if(fig5 && batch==1 && !shots.isEmpty()) {
                const auto file=shots+"/"+mode+"-"+QString::number(opening)+".png";
                check(QDir::isAbsolutePath(shots) && !QFile::exists(file) &&
                      tabs->grab().save(file),"save Watch screenshot");
            }
            result.append(QJsonObject{{"opening",opening},{"time",time},{"graphs",graphs}});
        }
        if(!opening) {
            check(app.SaveProject(),"save example");
            check(app.CloseProject(),"close before reopening");
            settle();
        }
    }
    return result;
}
} // namespace example_plots

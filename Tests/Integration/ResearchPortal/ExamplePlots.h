#pragma once
#include "../GUI/DesignerPracticeChecks.h"
#include "UWatch.h"
#include <QDir>
#include <QFile>
#include <QJsonArray>
#include <QJsonObject>
#include <QTabWidget>
#include <QTest>
#include <QStatusBar>
#ifdef Q_OS_WIN
#include <windows.h>
#include <psapi.h>
#else
#include <sys/resource.h>
#endif

namespace example_plots {
using designer_practice::check;

inline void settle() {
    RDK::UIVisualControllerStorage::UpdateInterface(true);
    QApplication::processEvents();
    QTest::qWait(100);
}

inline double peakBytes() {
#ifdef Q_OS_WIN
    PROCESS_MEMORY_COUNTERS counters{};
    check(GetProcessMemoryInfo(GetCurrentProcess(),&counters,sizeof(counters))!=0,"working set");
    return double(counters.PeakWorkingSetSize);
#else
    rusage usage{};
    check(getrusage(RUSAGE_SELF,&usage)==0,"peak RSS");
    return double(usage.ru_maxrss)*1024;
#endif
}

inline void advance(UGEngineControlWidget& host,int steps,QJsonObject* cost=nullptr) {
    QElapsedTimer clock;
    QObject observer;
    if(cost) QObject::connect(host.statusBar(),&QStatusBar::messageChanged,&observer,
        [&](const QString& message) {
            if(clock.isValid() && message.startsWith("Step run:") && !cost->contains("firstProgressUs"))
                cost->insert("firstProgressUs",double(clock.nsecsElapsed())/1000);
        });
    bool entered=false;
    QTimer::singleShot(0,&host,[&](){
        auto* dialog=qobject_cast<QInputDialog*>(QApplication::activeModalWidget());
        if(!dialog || dialog->inputMode()!=QInputDialog::TextInput) return;
        dialog->setTextValue(QString::number(steps));
        entered=true;
        if(cost) clock.start();
        dialog->accept();
    });
    designer_practice::trigger(host,"actionRunNSteps");
    QElapsedTimer timer;
    timer.start();
    while(host.calculationScheduled() && timer.elapsed()<30000) QApplication::processEvents();
    check(entered && !host.calculationScheduled(),"calculating steps");
    if(cost) {
        cost->insert("completedUs",double(clock.nsecsElapsed())/1000);
        check(host.statusBar()->currentMessage().startsWith("Step run finished:"),"incomplete batch");
        return;
    }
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

// Queue Pause from a real progress notification. The event loop is free to
// advance another slice before delivery, so measure both request and stop.
inline QJsonObject pauseAndResume(UGEngineControlWidget& host,UWatchChart& chart) {
    auto* pause=host.findChild<QAction*>("actionPause");
    check(pause && pause->isEnabled(),"pause action");
    auto ticks=[] { return int(std::llround(MModel_GetDoubleTime(0)*8000)); };
    QObject observer;
    QElapsedTimer latency;
    int requested=0,stopped=0;
    double elapsed=0;
    QObject::connect(host.statusBar(),&QStatusBar::messageChanged,&observer,
        [&](const QString& message) {
            if(requested || !message.startsWith("Step run:") || ticks()<1000) return;
            requested=ticks();
            latency.start();
            QTimer::singleShot(0,&observer,[&](){
                pause->trigger();
                elapsed=double(latency.nsecsElapsed())/1000;
                stopped=ticks();
            });
        });
    advance(host,3200);
    check(requested>=1000 && requested<=stopped && stopped<2400 && ticks()==stopped,"late or missed pause");
    check(host.statusBar()->currentMessage()==QString("Step run stopped after %1 model steps.").arg(stopped),
          "incorrect pause count");
    QJsonObject result{{"requested",requested},{"stopped",stopped},{"pauseUs",elapsed},
                       {"pausedGraph",observe(chart)}};
    QTest::qWait(250);
    check(!host.calculationScheduled() && ticks()==stopped,"advanced after pause");
    designer_practice::trigger(host,"actionStep");
    settle();
    check(ticks()==stopped+1 && !host.calculationScheduled(),"single step after pause");
    result.insert("stepGraph",observe(chart));
    const int remaining=3200-ticks();
    advance(host,remaining);
    check(ticks()==3200 && host.statusBar()->currentMessage()==
          QString("Step run finished: %1 model steps.").arg(remaining),"resume count");
    result.insert("remaining",remaining);
    result.insert("graph",observe(chart));
    return result;
}

inline QJsonArray run(UGEngineControlWidget& host,const QString& storage,const QString& mode) {
    auto& app=*host.engineApplication();
    const bool cable=mode=="watch-cable";
    const bool measure=mode=="watch-fig5-cost";
    const bool interrupt=mode=="watch-fig5-pause";
    const bool fig5=interrupt || measure || mode=="watch-fig5" || mode=="watch-fig5-input";
    const int page=cable || interrupt || measure || mode=="watch-fig5" ? 1 : 0;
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
        if(interrupt) {
            auto interrupted=pauseAndResume(host,*tab->getChart(0));
            check(app.CloseProject(),"flush paused recorder");
            QJsonObject logs;
            const QDir output(copy+"/StatisticLog");
            for(const auto& name:output.entryList(QDir::Files)) {
                QFile f(output.filePath(name));
                check(f.open(QIODevice::ReadOnly) && f.size()<=1024*1024,"read paused recorder");
                logs.insert(name,QString::fromLatin1(f.readAll().toBase64()));
            }
            interrupted.insert("logs",logs);
            return QJsonArray{interrupted};
        }
        if(measure) {
            QJsonObject cost;
            advance(host,3200,&cost);
            QElapsedTimer draw;
            draw.start();
            check(!tabs->grab().isNull(),"render completed curves");
            cost.insert("renderUs",double(draw.nsecsElapsed())/1000);
            cost.insert("peakBytes",peakBytes());
            cost.insert("time",MModel_GetDoubleTime(0));
            cost.insert("graph",observe(*tab->getChart(0)));
            check(app.CloseProject(),"flush recorder");
            QJsonObject logs;
            const QDir output(copy+"/StatisticLog");
            for(const auto& name:output.entryList(QDir::Files)) {
                QFile f(output.filePath(name));
                check(f.open(QIODevice::ReadOnly),"read recorder");
                const auto data=f.readAll();
                logs.insert(name,QJsonObject{{"bytes",double(data.size())},{"rows",double(data.count('\n'))}});
            }
            cost.insert("logs",logs);
            return QJsonArray{cost};
        }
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

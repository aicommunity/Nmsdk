#pragma once
#include "UWatchTab.h"
#include "UModernDiagramWidget.h"
#include "UModernDiagramView.h"
#include "UModernDiagramNodeItem.h"
#include "UModernDiagramLinkItem.h"
#include "UiDensity.h"
#include "UQuickLinkDialog.h"
#include "UComponentPropertySelectionWidget.h"
#include "UComponentLinksWidget.h"
#include "UMatrixFormDialog.h"
#include "UCreateConfigurationWizardWidget.h"
#include "UProjectDescriptionWindow.h"
#include <QDockWidget>
#include <QTableView>
#include <QHeaderView>
#include "Plot/UWatchQuickAddDialog.h"
#include "UStyleManager.h"
#include <QDialogButtonBox>
#include <QChartView>
#include <QLineSeries>
#include <QGraphicsLayout>
#include <QPushButton>
#include <QStyleOptionButton>
#include <QJsonArray>
#include <QJsonDocument>
#include <QElapsedTimer>
#include <QMainWindow>
#include <QTimer>
#include <QLineEdit>
#include <QScreen>
#include <QWindow>
#include <QToolButton>
#include <QScrollArea>
#include <QScrollBar>
#include <cmath>
#include "DesignerProtectionChecks.h"
#ifdef NMSDK_GUI_PRESENCE
#include "DesignerLiveChecks.h"
#endif

namespace structural_test {
inline void settle() {
    for(int i=0;i<6;++i) QApplication::processEvents(QEventLoop::ExcludeUserInputEvents);
}
inline QJsonArray buttons(QWidget& w) {
    QJsonArray data;
    for(auto* b:w.findChildren<QPushButton*>()) {
        if(!b->isVisible() || b->text().isEmpty())continue;
        QStyleOptionButton opt;
        opt.initFrom(b);opt.text=b->text();
        if(b->menu()) opt.features|=QStyleOptionButton::HasMenu;
        QRect box=b->style()->subElementRect(QStyle::SE_PushButtonContents,&opt,b);
        int width=b->fontMetrics().size(Qt::TextShowMnemonic,b->text()).width();
        if(b->menu())width+=b->style()->pixelMetric(QStyle::PM_MenuButtonIndicator,&opt,b);
        if(!b->icon().isNull())width+=b->iconSize().width()+4;
        bool overlap=false;
        for(auto* other:b->parentWidget()->findChildren<QPushButton*>(QString(),Qt::FindDirectChildrenOnly))
            if(other!=b && other->isVisible() && other->geometry().intersects(b->geometry()))overlap=true;
        const bool visible=!b->visibleRegion().isEmpty();
        bool reachable=visible;
        if(!visible){
            for(auto* parent=b->parentWidget();parent && parent!=&w;parent=parent->parentWidget()){
                auto* scroll=qobject_cast<QScrollArea*>(parent);
                if(!scroll || !scroll->widget() || !scroll->widget()->isAncestorOf(b))continue;
                auto* x=scroll->horizontalScrollBar();auto* y=scroll->verticalScrollBar();
                const int oldX=x->value(),oldY=y->value();
                scroll->ensureWidgetVisible(b,2,2);
                reachable=scroll->viewport()->rect().contains(b->mapTo(scroll->viewport(),b->rect().center()));
                x->setValue(oldX);y->setValue(oldY);
                if(reachable)break;
            }
        }
        data.append(QJsonObject{{"text",b->text()},{"dx",box.width()-width},{"dy",box.height()-b->fontMetrics().height()},
        {"overlap",overlap},{"focus",int(b->focusPolicy())},{"visible",visible},{"reachable",reachable}});
    }
    return data;
}
inline void schedule(UGEngineControlWidget& w,RDK::UApplication& app) {
    QTimer::singleShot(300,&w,[&w,&app]{
        const auto out=qEnvironmentVariable("LAYOUT_OUT")+"/";
#ifdef NMSDK_GUI_PRESENCE
        if(qEnvironmentVariable("NMSDK_DESIGN_CHECK")=="live"){
            designer_test::liveEditor(w,app,out);
            return;
        }
#endif
        if(qEnvironmentVariableIsSet("NMSDK_DESIGN_CHECK"))
            return designer_test::checkProject(w,app,out);
        QSize size(qEnvironmentVariableIntValue("LAYOUT_W"),qEnvironmentVariableIntValue("LAYOUT_H"));
        using namespace NMSDK::Gui;
        const QString options=qEnvironmentVariable("LAYOUT_OPTIONS");
        auto* policy=UiDensityController::instance();
        const int initial=int(policy->mode());
        if(options.contains("compact"))policy->setMode(UiDensity::Compact);
        if(options.contains("normal"))policy->setMode(UiDensity::Normal);
        if(options.contains("auto"))policy->setMode(UiDensity::Auto);
        if(options.contains("dark"))w.switchToTheme("Modern Dark");
        if(options.contains("big")){
            auto f=w.font();f.setPointSize(13);qApp->setFont(f);
        }
        w.showNormal();w.resize(size);settle();
        QJsonObject result;
        if(options.contains("diagram")){
            for(auto* diagram:w.findChildren<UModernDiagramWidget*>()){
                if(!diagram->isVisible())continue;
                diagram->componentDoubleClick("Subject");
                settle();
            }
            w.grab().save(out+"scope.png");
            for(auto* view:w.findChildren<QGraphicsView*>()){
                if(!dynamic_cast<UModernDiagramView*>(view) || !view->isVisible())continue;
                QList<QGraphicsItem*> items;
                int nodes=0,links=0;
                for(auto* item:view->scene()->items()){
                    if(dynamic_cast<UModernDiagramNodeItem*>(item))++nodes;
                    else if(dynamic_cast<UModernDiagramLinkItem*>(item))++links;
                    else continue;
                    items.append(item);
                }
                if(!nodes || !links)continue;
                result["nodes"]=nodes;
                result["links"]=links;
                result["dpr"]=view->devicePixelRatioF();
                QJsonArray checks;
                auto center=view->scene()->itemsBoundingRect().center();
                for(auto* item:items)
                    if(auto* node=dynamic_cast<UModernDiagramNodeItem*>(item))
                        if(node->nodeName.endsWith("NeuronTrainer1_2"))center=node->sceneBoundingRect().center();
                for(int zoom:{100,75,150}){
                    view->setTransform(QTransform::fromScale(zoom/100.,zoom/100.));
                    view->centerOn(center);
                    settle();
                    auto grab=[&](QString tag){
                        auto img=view->viewport()->grab().toImage();
                        img.save(out+tag+QString::number(zoom)+".png");
                        return img;
                    };
                    const auto actual=grab("actual");
                    QList<QGraphicsItem::CacheMode> modes;
                    for(auto* item:items){
                        modes.append(item->cacheMode());
                        item->setCacheMode(QGraphicsItem::NoCache);
                    }
                    const auto direct=grab("direct");
                    checks.append(QJsonObject{{"zoom",zoom},{"equal",actual==direct}});
                    for(int i=0;i<items.size();++i)items[i]->setCacheMode(modes[i]);
                }
                result["diagram"]=checks;
                QFile file(out+"metrics.json");file.open(QFile::WriteOnly);
                file.write(QJsonDocument(result).toJson());file.close();std::_Exit(0);
            }
            std::_Exit(34);
        }
        result["buttons"]=buttons(w);
        result["requestedWindow"]=QJsonArray{w.width(),w.height()};
        w.grab().save(out+"design.png");
        result["initialMode"]=initial;
        result["initialPlot"]=int(policy->plotMode());
        result["mode"]=int(policy->mode());
        result["compact"]=w.property("uiCompact").toBool();
        result["theme"]=UStyleManager::instance()->getThemeName();
        result["font"]=w.fontMetrics().height();
        result["dpi"]=w.logicalDpiX();result["dpr"]=w.devicePixelRatioF();
        result["screenCount"]=QGuiApplication::screens().size();
        const auto bounds=w.windowHandle()->screen()->geometry();
        result["logicalScreen"]=QJsonArray{bounds.width(),bounds.height()};
        UiDensityController::fit(&w);settle();
        const auto previous=w.geometry();
        result["screen"]=QJsonArray{w.windowHandle()->screen()->availableGeometry().width(),w.windowHandle()->screen()->availableGeometry().height()};
        result["initialRect"]=QJsonArray{previous.x(),previous.y(),previous.width(),previous.height()};
        for(int i=0;i<10;++i){
            w.writeSettings();w.readSettings();settle();
        }
        result["stable"]=w.geometry()==previous;
        result["restoredRect"]=QJsonArray{w.geometry().x(),w.geometry().y(),w.width(),w.height()};
        result["restoredWidth"]=w.width();result["restoredHeight"]=w.height();
        if(options.contains("short")){
            if(options.contains("monitor"))policy->setPlotMode(PlotDensity::Monitor);
            if(options.contains("reset")){
                auto* action=w.findChild<QAction*>("resetUi");
                if(!action)std::_Exit(32);
                action->trigger();
            }
            w.grab().save(out+"design.png");
            QFile file(out+"metrics.json");file.open(QFile::WriteOnly);
            file.write(QJsonDocument(result).toJson());file.close();std::_Exit(0);
        }
        result["width"]=w.width(); result["height"]=w.height();
        w.grab().save(out+"restored.png");
        if(auto* field=w.findChild<QWidget*>("diagramSearchLabel")){
            for(auto* query:field->parentWidget()->findChildren<QLineEdit*>()){
                if(query->accessibleName().isEmpty())continue;
                query->setText("Subject");
                QMetaObject::invokeMethod(query,"returnPressed");
                settle();
                w.grab().save(out+"selected.png");
                break;
            }
        }
        QJsonArray plots;
        UWatchTab tab(nullptr,&app);
        tab.resize(size);
        tab.show();
        for(QSize grid:{QSize(1,1),QSize(2,1),QSize(1,2),QSize(2,2),QSize(3,2),QSize(3,3),QSize(4,3),QSize(4,4)}) {
            tab.createGridLayout(grid.height(),grid.width());
            tab.resize(size);
            settle();
            for(auto* view:tab.findChildren<QChartView*>()){
                auto* c=view->chart();
                if(!view->isVisible()||!c->series().isEmpty())continue;
                for(int s=0;s<2;++s) {
                    auto* line=new QLineSeries;
                    line->setName(s?"Pulse":"Membrane potential");
                    for(int i=0;i<=500;++i)line->append(i*.01,s?(i%90==0?.97:0):.67*std::sin(.045*i));
                    c->addSeries(line);
                    for(auto* axis:c->axes())line->attachAxis(axis);
                }
            }
            settle();
            double area=0,panels=0; int count=0;
            for(auto* view:tab.findChildren<QChartView*>())if(view->isVisible()){
                auto a=view->chart()->plotArea();
                auto box=QRectF(view->mapTo(&tab,QPoint()),view->size());
                auto* scroll=tab.findChild<QScrollArea*>("watchGridScroll");
                QRectF visible(tab.rect());
                if(scroll)visible=QRectF(scroll->viewport()->mapTo(&tab,QPoint()),scroll->viewport()->size());
                auto plot=a.translated(box.topLeft()).intersected(visible);
                box=box.intersected(visible);
                area+=plot.width()*plot.height();panels+=box.width()*box.height();++count;
            }
            QString name=QString("%1x%2").arg(grid.height()).arg(grid.width());
            tab.grab().save(out+name+".png");
            QElapsedTimer timer;timer.start();
            for(int i=0;i<10;++i)tab.grab();
            plots.append(QJsonObject{{"grid",name},{"count",count},{"width",tab.width()},{"height",tab.height()},
                {"percent",100*area/tab.width()/tab.height()},{"inner",100*area/qMax(1.,panels)},{"ms",timer.nsecsElapsed()/1e7}});
        }
        result["plots"]=plots;
        result["shared"]=!tab.getChart(0)->axisX->labelsVisible();
        tab.getChart(0)->setChartTitle("Long signal name, membrane potential / Длинное название графика");
        tab.getChart(0)->chart->series().first()->setName("Membrane potential / Потенциал мембраны");
        settle();
        auto* c=tab.getChart(0);
        auto saved=c->chartView->size();
        result["export"]=c->exportImage(out+"single.png") && c->exportImage(out+"single.svg")
            && c->chartView->size()==saved;
        c->axisX->setRange(0,7);settle();
        result["distinctAxis"]=c->axisX->labelsVisible();
        tab.toggleExpandChart(0);settle();
        result["expand"]=tab.isChartExpanded() && c->axisX->labelsVisible();
        tab.collapseExpandedChart();settle();
        for(int i=0;i<4;++i){
            policy->setPlotMode(PlotDensity(i));tab.refreshPresentation();settle();
            result[QString("dense%1").arg(i)]=tab.isDenseMode();
        }
        policy->setPlotMode(PlotDensity::Auto);
        tab.showInspector(PlotInspectorPage::Chart,0);settle();
        tab.grab().save(out+"inspector.png");
        result["inspector"]=buttons(tab);
        tab.resize(580,450);settle();
        result["narrowWidth"]=tab.width();result["narrowHeight"]=tab.height();
        auto* close=tab.findChild<QToolButton*>("closeWatchInspector");
        result["closeButton"]=close && close->isVisible() && !close->visibleRegion().isEmpty();
        tab.grab().save(out+"narrow.png");
        if(close)close->click();settle();result["inspectorClosed"]=!tab.isInspectorVisible();
        tab.resize(size);tab.showInspector(PlotInspectorPage::Chart,0);settle();
        result["reopen"]=tab.isInspectorVisible();
        tab.hideInspector();settle();
        tab.createGridLayout(1,1);
        auto* signal=tab.getChart(0);
        signal->chart->removeAllSeries();
        signal->setChartTitle("Iris 22 · NNeuronLearner");
        signal->setAxisYname("V");
        signal->setAxisXname("s");
        QFile trace(qEnvironmentVariable("LAYOUT_TRACE"));
        if(trace.open(QFile::ReadOnly)){
            trace.readLine();
            auto* voltage=new QLineSeries;
            auto* spikes=new QLineSeries;
            voltage->setName("Sum, V");
            spikes->setName("Output");
            while(!trace.atEnd()){
                auto row=trace.readLine().trimmed().split(',');
                if(row.size()!=3)std::_Exit(33);
                voltage->append(row[0].toDouble(),row[1].toDouble());
                spikes->append(row[0].toDouble(),row[2].toDouble());
            }
            auto* response=new QValueAxis;
            response->setRange(0,1.05);response->setTitleText("Output");
            signal->chart->addAxis(response,Qt::AlignRight);
            for(auto* s:{voltage,spikes}){
                signal->chart->addSeries(s);
                s->attachAxis(signal->axisX);
                s->attachAxis(s==voltage?signal->axisY:response);
            }
            signal->axisX->setRange(0,voltage->at(voltage->count()-1).x());
            signal->axisY->setRange(-.02,.08);
            settle();
            tab.grab().save(out+"learner.png");
            result["samples"]=voltage->count();
        }
        UQuickLinkDialog link(&w,"Subject",&app);
        link.resize(600,380);link.show();settle();
        link.grab().save(out+"link.png");result["link"]=buttons(link);link.hide();
        UWatchQuickAddDialog quick(&app,&tab,0,&w);
        quick.resize(580,450);quick.show();settle();
        quick.grab().save(out+"quick.png");result["quick"]=buttons(quick);quick.hide();

        if(options.contains("native")){
            auto capture=[&](QWidget* view,QString name){
                view->resize(size.boundedTo(QSize(900,600)));
                view->show();settle();
                view->grab().save(out+name+".png");
                result[name]=buttons(*view);
                view->hide();
            };
            UComponentPropertySelectionWidget picker(&w,0,&app);
            capture(&picker,"picker");
            UMatrixFormDialog matrix(&w);
            result["loadedVector"]=matrix.SelectMatrix("Subject","InputPattern");
            capture(&matrix,"matrix");
            UProjectDescriptionWindow help(&w,&app);
            help.AAfterLoadProject();
            capture(&help,"description");
            QDialog links(&w);
            auto* pane=new UComponentLinksWidget(&links,&app);
            (new QVBoxLayout(&links))->addWidget(pane);
            pane->initWidget("Subject");
            capture(&links,"links");
            if(auto* wizard=w.findChild<UCreateConfigurationWizardWidget*>())capture(wizard,"wizard");
            for(auto* dock:w.findChildren<QDockWidget*>()){
                if(dock->objectName()!="dockWidgetChannels" && dock->objectName()!="dockWidgetLoger")continue;
                dock->show();dock->raise();settle();
                w.grab().save(out+dock->objectName()+".png");
                result[dock->objectName()]=buttons(*dock);
                dock->hide();
            }
        }
        QFile file(out+"metrics.json");file.open(QFile::WriteOnly);
        file.write(QJsonDocument(result).toJson());file.close();std::_Exit(0);
    });
}
}

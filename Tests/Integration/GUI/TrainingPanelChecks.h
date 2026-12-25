#pragma once
#include <QTest>
#include "UHelpWindow.h"
#include <QTabBar>
#include <QStyleOptionButton>
#include <QSignalSpy>
#include <QShortcut>
namespace panel_test {
using namespace NMSDK::structural::ui;

struct Changes : QObject {
    QString reason;
    bool eventFilter(QObject* obj,QEvent* event) override {
        if(event->type()==QEvent::Move || event->type()==QEvent::Resize || event->type()==QEvent::Hide)
            reason=obj->objectName()+" event "+QString::number(event->type());
        return false;
    }
};
template<class Check,class Save>
void run(StructuralTrainingWorkspace* work,Check check,Save save,bool embedded){
    auto* host=work->window();
    auto* bar=work->findChild<QWidget*>("trainingCommands");
    auto* tabs=work->findChild<QTabWidget*>("trainingTabs");
    auto* nav=work->findChild<QComboBox*>("trainingSection");
    auto* state=work->findChild<QLabel*>("trainingStatus");
    auto button=[&](QString id){return bar->findChild<QPushButton*>(id);};
    auto* step=button("step");
    auto* pause=button("pause");
    auto* stop=button("stop");
    auto* body=work->findChild<QWidget*>("trainingBody");
    const auto list=bar->findChildren<QPushButton*>();
    auto geometry=[&]{
        QVector<QRect> rects;
        if(bar->geometry().intersects(body->geometry()) || bar->geometry().intersects(state->geometry()))
            check(false,"panel content overlap");
        for(auto* b:list){
            if(b->objectName()=="datasetTab"){
                const bool expectVisible=work->width()<810;
                if(b->isVisible()!=expectVisible)check(false,"datasetTab visibility "+QString::number(work->width()));
                if(!expectVisible)continue;
            }
            QRect rect(b->mapTo(work,QPoint()),b->size());
            if(!b->isVisible() || !work->rect().contains(rect) || !bar->rect().contains(b->geometry()))
                check(false,"hidden or clipped "+b->objectName()+" "+QString::number(work->width()));
            for(auto r:rects)if(r.intersects(rect))check(false,"overlap "+b->objectName());
            rects<<rect;
            QStyleOptionButton opt;opt.initFrom(b);opt.text=b->text();
            if(b->menu())opt.features|=QStyleOptionButton::HasMenu;
            auto room=b->style()->subElementRect(QStyle::SE_PushButtonContents,&opt,b);
            int arrow=b->menu()?b->style()->pixelMetric(QStyle::PM_MenuButtonIndicator,&opt,b):0;
            if(room.width()<b->fontMetrics().horizontalAdvance(b->text())+arrow || room.height()<b->fontMetrics().height())
                check(false,"text "+b->objectName()+" "+QString::number(room.width())+"x"+QString::number(room.height()));
            if(b->accessibleName()!=b->text())check(false,"accessible name "+b->objectName());
        }
        return rects;
    };
    check(list.size()==10,"ten permanent commands");
    QMap<int,QVector<QRect>> idleGeometry;
    if(!embedded){
        host->showNormal();
        tabs->setCurrentIndex(2);
        if(qEnvironmentVariableIsSet("PANEL_SWEEP")){
            // Geometry-only sweep across every breakpoint, including both neighbours.
            for(int w=320;w<=1100;++w){
                host->resize(w,720);
                work->layout()->activate();
                geometry();
            }
            check(true,"781 consecutive widths");
        }
        for(int w:{1280,920,811,810,809,750,650,560,480,400,320,920}){
            host->resize(w,720);QTest::qWait(35);idleGeometry[w]=geometry();
            check(tabs->currentIndex()==2,"preserved tab "+QString::number(w));
            if(nav->isVisible())check(nav->currentData().toInt()==2 && nav->count()>=6,"compact navigation");
            if(w==320 || w==480 || w==810)save(work,"width"+QString::number(w));
        }
        int width=qEnvironmentVariableIntValue("PANEL_WIDTH");
        host->resize(width?width:920,720);
    }
    tabs->setCurrentIndex(0);
    work->findChild<PatternDatasetWidget*>()->selectRows({0});
    QTest::qWait(120);
    if(qEnvironmentVariableIsSet("PANEL_FINISH")){
        qApp->setProperty("localManualRoot",qEnvironmentVariable("STUDY_MANUAL"));
        auto* wave=work->findChild<QWidget*>("waveform");
        QTest::keyClick(wave,Qt::Key_F1);
        QTest::qWait(100);
        auto manuals=host->findChildren<UHelpWindow*>("contextManual");
        check(manuals.size()==1 && manuals.front()->isVisible() &&
            manuals.front()->findChild<QTextBrowser*>()->source().fragment()=="signal0","one contextual guide");
        manuals.front()->hide();
        host->activateWindow();QTest::qWait(70);
    }
    save(work,"ready");
    save(bar,"before");
    const auto original=geometry();
    Changes events;
    for(auto* b:list)b->installEventFilter(&events);
    bar->installEventFilter(&events);
    auto stable=[&]{
        if(geometry()!=original || !events.reason.isEmpty())check(false,"moved "+events.reason);
    };
    auto wait=[&](QString target){
        QElapsedTimer clock;clock.start();
        while(state->property("state")!=target && clock.elapsed()<60000){
            QTest::qWait(10);
            if(state->property("state")=="error")break;
        }
        QTest::qWait(20);
        check(state->property("state")==target,state->text());
        stable();
    };
    int side=qEnvironmentVariableIntValue("PANEL_SIDE");
    QPoint at=step->mapTo(work,QPoint(side<0?6:side>0?step->width()-7:step->width()/2,step->height()/2));
    QSignalSpy steps(step,&QPushButton::clicked),pauses(pause,&QPushButton::clicked),stops(stop,&QPushButton::clicked);
    auto press=[&]{
        auto* hit=work->childAt(at);
        if(hit!=step)check(false,"pointer hit "+(hit?hit->objectName():QString("none")));
        QTest::mouseClick(hit,Qt::LeftButton,Qt::NoModifier,hit->mapFrom(work,at));
    };
    for(int i=1;i<=10;++i){
        press();
        if(i==1){press();QTest::mouseDClick(step,Qt::LeftButton);}
        stable();
        check(!step->isEnabled() && stop->isEnabled(),"in progress");
        wait("paused");
        check(state->text().endsWith(" "+QString::number(i)) && steps.count()==i &&
              !pauses.count() && !stops.count() && step->isEnabled() && stop->isEnabled(),"one step "+QString::number(i));
        if(i==1){
            save(bar,"after");save(work,"paused");
            QTest::mouseDClick(step,Qt::LeftButton);
            QTest::mouseRelease(step,Qt::LeftButton);
            check(steps.count()==1 && !pauses.count() && !stops.count(),"ignore double click after pause");
        }
    }
    if(!embedded){
        for(auto* b:list)b->removeEventFilter(&events);
        bar->removeEventFilter(&events);
        int startWidth=host->width();
        for(auto w:idleGeometry.keys()){
            host->resize(w,720);QTest::qWait(35);
            check(geometry()==idleGeometry[w],"pause vs idle "+QString::number(w));
        }
        host->resize(startWidth,720);QTest::qWait(40);
        stable();
        for(auto* b:list)b->installEventFilter(&events);
        bar->installEventFilter(&events);
    }
    if(qEnvironmentVariableIsSet("PANEL_FINISH")){
        pause->click();wait("complete");
        auto& result=work->results().back().result;
        check(result.history.size()==23 && result.effective==20 && result.seconds==15.341 &&
              result.responses.front().outputs[0].rises==NMSDK::structural::Values{.3},"Iris baseline");
        save(work,"complete");
    }else{
        pause->click();stable();
        QElapsedTimer latency;latency.start();
        pause->click();stable();
        check(state->property("state")=="paused","pause response ms "+QString::number(latency.elapsed()));
        stop->click();wait("stopped");
        button("undoRebuild")->click();wait("ready");
        if(!embedded && qEnvironmentVariableIsSet("PANEL_KEYS")){
            auto* editor=work->findChild<PatternDatasetWidget*>();
            editor->selectRows({0});
            host->activateWindow();step->setFocus();QTest::qWait(80);
            QTest::keyClick(step,Qt::Key_F10);wait("paused");
            check(step->hasFocus() && state->text().endsWith(" 1"),"F10 and focus");
            QKeyEvent held(QEvent::KeyPress,Qt::Key_F10,Qt::NoModifier,QString(),true);
            QApplication::sendEvent(step,&held);
            QTest::qWait(100);
            check(steps.count()==11,"held key ignored");
            QTest::keyClick(step,Qt::Key_F8,Qt::ShiftModifier);wait("stopped");
            button("undoRebuild")->click();wait("ready");
            auto invalid=editor->data();
            invalid.rows[0].split=NMSDK::structural::Split::Test;
            editor->replace(invalid);editor->selectRows({0});
            button("train")->click();wait("error");
            save(work,"error");
        }
    }
    for(int i=0;i<tabs->count();++i)if(tabs->isTabVisible(i)){
        tabs->setCurrentIndex(i);QTest::qWait(12);stable();
        if(qEnvironmentVariableIsSet("PANEL_PAGES"))save(work,"tab"+QString::number(i));
    }
}
}

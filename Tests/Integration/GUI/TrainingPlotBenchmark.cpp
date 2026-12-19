// Compile twice with the include path of the original and updated widget.
#include "TrainingPlot.h"
#include <QElapsedTimer>
#include <cmath>
#include <iostream>
using namespace NMSDK::structural::ui;
int main(int argc,char** argv){
    QApplication app(argc,argv);
    TrainingPlot plot("waveform");
    plot.resize(900,320);
    std::vector<TrainingPlot::Line> data(6);
    for(int i=0;i<6;++i){
        data[i].name=QString::number(i+1);
        for(int j=0;j<10000;++j)
            data[i].points<<QPointF(j*.5,std::sin(.003*j+i)*10.+2.*i);
    }
    plot.showLines(data,"ms","mV");
    plot.show();
    app.processEvents();
    for(int k=0;k<5;++k){
        QElapsedTimer timer;
        timer.start();
        for(int i=0;i<8;++i){
            QMouseEvent move(QEvent::MouseMove,QPointF(120+i*30,140),Qt::NoButton,Qt::NoButton,Qt::NoModifier);
            app.sendEvent(&plot,&move);
            plot.grab();
        }
        auto elapsed=timer.nsecsElapsed();
        timer.restart();
        for(int i=0;i<8;++i){
            plot.showLines(data,"ms","mV");
            plot.grab();
        }
        if(k)std::cout<<elapsed/8.e6<<","<<timer.nsecsElapsed()/8.e6<<std::endl;
    }
}

// Standalone Qt5 test. No display or QApplication needed.
#include "../../../Rdk/GUI/Qt/UModernDiagramLinkPath.h"
#include <iostream>

int main()
{
    const QRectF a(300,100,160,50);
    const QPointF begin(a.right(),a.center().y());
    int count=0;
    for(const QRectF &b:{QRectF(0,100,160,50),QRectF(0,85,160,50),QRectF(0,125,160,50),
                         QRectF(300,0,160,50),QRectF(300,250,160,50),a}) {
        QPointF end(b.left(),b.center().y());
        auto path=ModernDiagram::linkPath(begin,end,a,b);
        if(path.pointAtPercent(0)!=begin || path.pointAtPercent(1)!=end) return 1;
        for(int i=1;i<1000;++i) {
            QPointF p=path.pointAtPercent(i/1000.);
            if(a.contains(p) || b.contains(p)) return 2;
        }
        ++count;
    }
    for(qreal dx:{300.,-320.}) {
        QPointF target=begin+QPointF(dx,42);
        QPainterPath expected(begin);
        expected.cubicTo(begin+QPointF(.4*dx,0),target-QPointF(.4*dx,0),target);
        auto path=ModernDiagram::linkPath(begin,target,a,dx>0?QRectF(760,120,160,50):QRectF());
        if(expected!=path) return 3;
        ++count;
    }
    std::cout<<"PASS "<<count<<" link geometries\n";
}

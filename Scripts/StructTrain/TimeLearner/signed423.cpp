// D423. One signed displacement for each of two groups of four contacts.
#include "PacketTransfer.h"
#include <iostream>
#include <iomanip>
using namespace NMSDK::TimeLearner::ShortPacket;

struct Group {
    int pos, quarters;
    int first() const {return pos+quarters/4;}
    int last() const {return first()+(quarters%4>0)-(quarters%4<0);}
    int count(int j) const {
        int n=std::abs(quarters%4);
        return (j==first() ? 4-n : 0)+(j==last() ? n : 0);
    }
    int lo() const {return std::min(first(),last());}
    int hi() const {return std::max(first(),last());}
};
struct Wave {Curve y,u,v;};
Wave run(Packet t,Group tip,Group mid,bool derivative=false) {
    auto x=transmitter(t,Samples);
    Wave p{Curve(x.size()),Curve(x.size()),Curve(x.size())};
    const double g=1.e7/Selective::UnitResistance;
    const auto slope=[&](int origin,int j){
        return .5*g*((j==origin+1)-(j==origin-1));
    };
    for(int j=tip.hi()+int(derivative);j>=0;--j) {
        const double a=g*(tip.count(j)+mid.count(j)+4*(j==1));
        double v=0,du=0,dv=0;
        for(size_t k=0;k<x.size();++k) {
            double b=a*x[k], h=1+b, e=p.y[k]+b-h*v;
            if(derivative) {
                auto advance=[&](double z,double y,double m){
                    return z+.2*(m*e+h*(y+m*(1-v)-h*z));
                };
                du=advance(du,p.u[k],slope(tip.pos,j)*x[k]);
                dv=advance(dv,p.v[k],slope(mid.pos,j)*x[k]);
                p.u[k]=du; p.v[k]=dv;
            }
            v+=.2*h*e;
            p.y[k]=v;
        }
    }
    return p;
}
int main() {
    std::cout<<std::setprecision(17);
    Packet t;
    for(int& i:t)check(bool(std::cin>>i),"ticks");
    const auto p=stabilityPanel(t);
    const auto base=Baseline::fit(t,false,1);
    const auto& b=base.model.b;
    check(b.contacts==1 && !b.extension && b.site>2 && b.length<512 &&
          b.length>b.site+2 && base.quality.initial.worst>0 &&
          base.quality.initial.worst<=4 && base.quality.initial.high-base.quality.initial.low<=2*Reserve,
          "unsupported proposal");
    Group tip{b.length,0},mid{b.site,0};
    struct Point {double h,x,y;};
    std::array<Point,4> v{};
    for(int i=1;i<=4;++i) {
        auto z=run(p[i],tip,mid,true);
        check(z.y==Baseline::signal(base.model,p[i]),"baseline");
        int k=peak(z.y);
        v[i-1]={z.y[k],z.u[k],z.v[k]};
    }
    auto a=v[0].x-v[2].x, b1=v[0].y-v[2].y, h=v[2].h-v[0].h;
    auto c=v[3].x-v[1].x, e=v[3].y-v[1].y, g=v[1].h-v[3].h;
    double det=a*e-b1*c;
    std::cout<<b.length<<" "<<b.site<<" "<<base.quality.initial.worst<<" "
             <<base.quality.initial.high-base.quality.initial.low<<" "<<det;
    if(det==0){std::cout<<" singular\n";return 0;}
    double x=(h*e-b1*g)/det,y=(a*g-h*c)/det;
    std::cout<<" "<<x<<" "<<y;
    if(!(std::abs(x)<2048 && std::abs(y)<2048)){std::cout<<" bounds\n";return 0;}
    tip.quarters=int(std::round(x));
    mid.quarters=int(std::round(y));
    if(tip.hi()>512 || mid.lo()<=1 || tip.lo()<=mid.hi()){
        std::cout<<" order\n";return 0;
    }
    std::cout<<" "<<tip.quarters<<" "<<mid.quarters;
    Separation q;
    for(int i=0;i<8;i++){
        auto z=run(p[i],tip,mid);
        q.observe(z.y,i);
        std::cout<<" "<<(q.high-z.y[peak(z.y,0,i?Samples:520)]);
    }
    std::cout<<" "<<q.worst<<" "<<q.high-q.low;
    if(q.high-q.low<=2*Reserve){std::cout<<" train\n";return 0;}
    for(int i=0;i<16;++i){
        Packet u;
        for(int& j:u)check(bool(std::cin>>j),"calibration");
        check(valid(u),"controls");
        q.observe(run(u,tip,mid).y,16+i);
    }
    std::cout<<" "<<q.high-q.low;
    if(q.high-q.low<=2*Reserve){std::cout<<" calibration\n";return 0;}
    std::cout<<" "<<q.threshold()<<" ok\n";
}

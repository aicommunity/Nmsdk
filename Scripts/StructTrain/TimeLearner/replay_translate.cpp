// Independent reconstruction of frozen contacts without reset, including the guard.
#include "PacketSelective.h"
#include <iostream>
#include <iomanip>
using namespace NMSDK::TimeLearner::ShortPacket;
struct Trace {Curve y,dy;};
Trace trial(const Branch& b,Packet t,int d,double extra,int mid) {
    auto signal=transmitter(t,Samples);
    Trace z{Curve(signal.size()),Curve(signal.size())};
    for(int j=b.length+(d>0);j>=0;--j) {
        const double n=j==1?4:j==b.site?4-mid:j==b.length?3-extra:
                     j==b.site+d?mid:j==b.length+d?1+extra:0;
        const double sign=(j==b.length+d)-(j==b.length);
        const double g=n*1.e7/Selective::UnitResistance, dg=sign*1.e7/Selective::UnitResistance;
        double v=0,dv=0;
        for(size_t k=0;k<signal.size();++k) {
            double u=g*signal[k], h=1.+u, du=dg*signal[k];
            const double a=z.y[k]+u-h*v;
            dv+=.2*(du*a+h*(z.dy[k]+du-du*v-h*dv));
            v+=.2*h*a;
            z.y[k]=v;
            z.dy[k]=dv;
        }
    }
    return z;
}
int main() {
    Branch b;
    int direction,moved,mid;
    double level;
    check(bool(std::cin>>b.site>>b.length>>direction>>moved>>mid>>level),"layout");
    check(b.site>2 && b.length-b.site>2 && b.length<=511 && std::abs(direction)==1 &&
          moved>0 && moved<=4 && mid>=1 && mid<=3 && level>0 && level<1,"geometry");
    std::cout<<std::setprecision(17);
    Packet u{};
    while(std::cin>>u[0]>>u[1]>>u[2]>>u[3]) {
        check(valid(u),"control");
        const auto w=trial(b,u,direction,moved-1,mid).y;
        const auto i=std::find_if(w.begin(),w.end(),[&](double v){return v>=level;});
        std::cout<<(i==w.end()?-1:int(i-w.begin()))<<" "<<w[peak(w)]<<" "<<peak(w)<<"\n";
    }
}

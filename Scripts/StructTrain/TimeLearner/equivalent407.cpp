// Frozen solutions only. Compare separate conductances and delays before reset.
#include "PacketTransfer.h"
#include <iostream>
#include <iomanip>
using namespace NMSDK::TimeLearner::ShortPacket;
Curve response407(Transfer::Layout b,Packet t,bool aggregate) {
    auto x=transmitter(t,Samples);
    Curve y(x.size());
    for(int j=b.end();j>=0;--j) {
        const int n=b.count(j);
        double v=0;
        for(size_t k=0;k<x.size();++k) {
            double load=0;
            if(aggregate && n>0)load=x[k]*1.e7/(b.nominal()/n);
            else for(int i=0;i<n;++i)load+=x[k]*1.e7/b.nominal();
            const auto h=1.+load;
            v+=.2*h*(y[k]+load-h*v);
            y[k]=v;
        }
    }
    return y;
}
void compare407(const Curve& x,const Curve& y,double threshold) {
    check(x.size()==y.size() && x.size()==Samples && threshold>0 && threshold<1,"shape");
    double d=0;
    for(size_t i=0;i<x.size();++i) {
        check(std::isfinite(x[i]) && std::isfinite(y[i]),"finite");
        d=std::max(d,std::abs(x[i]-y[i]));
    }
    auto first=[&](const Curve& v) {
        for(int i=0;i<Samples;++i)if(v[i]>=threshold)return i;
        return -1;
    };
    check(d<1e-12 && first(x)==first(y),"nonequivalent");
    std::cout<<d<<' '<<first(x)<<' '<<x[peak(x)]<<' ';
}
int main() {
    Transfer::Layout b;
    Baseline::Model a;
    double td,ta;
    check(bool(std::cin>>b.site>>b.length>>b.direction>>b.moved>>b.units>>td),"branch");
    b.validate();
    for(auto& n:a.a.delays)check(bool(std::cin>>n),"unit");
    check(bool(std::cin>>a.a.gain>>a.a.turnOn>>ta),"stem");
    std::cout<<std::setprecision(17);
    Packet p{};
    while(std::cin>>p[0]>>p[1]>>p[2]>>p[3]) {
        check(valid(p),"control");
        compare407(response407(b,p,false),response407(b,p,true),td);
        compare407(Baseline::chain(a,p,Samples),soma(stem(p,a.a).rise,a.a.delays),ta);
        std::cout<<Samples<<'\n';
    }
}

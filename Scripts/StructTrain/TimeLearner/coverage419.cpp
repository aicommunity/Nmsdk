// D419/A346. Each process receives a target and sixteen calibration inputs only.
#include "PacketTransfer.h"
#include <iostream>
#include <iomanip>
using namespace NMSDK::TimeLearner::ShortPacket;
Curve split12(const Branch& b,Selective::Banks n,Packet p) {
    auto x=transmitter(p,Samples);
    Curve y(x.size());
    const Selective::Banks sites{b.extension,b.length,b.site,1};
    if(!n[0]) {
        check(!b.extension && b.contacts==1 && b.resistance==86000000 &&
              b.sharedResistance==86000000 && b.middle==1 && b.distal==1,"baseline");
        n={0,4,4,4};
    }
    for(int j=std::max(b.length,b.extension);j>=0;--j) {
        double g=0;
        for(int i=0;i<4;i++)if(j==sites[i])g+=n[i]*1.e7/344e6;
        double v=0;
        for(size_t k=0;k<x.size();++k) {
            double u=g*x[k], h=1.+u;
            v+=.2*h*(y[k]+u-h*v);
            y[k]=v;
        }
    }
    return y;
}

int main() {
    std::cout<<std::setprecision(17);
    auto packet=[](){
        Packet q{};
        for(int& i:q)check(bool(std::cin>>i),"ticks");
        check(valid(q),"input");
        return q;
    };
    auto t=packet();
    std::array<Packet,16> calib;
    for(auto& q:calib)q=packet();
    const auto inputs=stabilityPanel(t);
    auto test=[&](auto run,const Separation& s) {
        Separation checkFit;
        for(int i=0;i<8;i++)checkFit.observe(run(inputs[i]),i);
        check(std::abs(checkFit.low-s.low)<1e-12 && std::abs(checkFit.high-s.high)<1e-12,"levels");
        std::cout<<" "<<checkFit.high-checkFit.low;
        if(checkFit.high-checkFit.low<=2*Reserve) {std::cout<<" train\n";return;}
        for(int i=0;i<16;++i)checkFit.observe(run(calib[i]),16+i);
        std::cout<<" "<<checkFit.high-checkFit.low;
        if(checkFit.high-checkFit.low<=2*Reserve) {std::cout<<" calibration\n";return;}
        std::cout<<" "<<checkFit.threshold()<<" ok\n";
    };
    for(int stage:{1,4,8}) {
        auto p=stage==1?Baseline::fit(t,true,1):stage==4?
            Selective::synchronous(t).proposal:Selective::joint(t,true).proposal;
        std::cout<<"A "<<stage<<" "<<p.quality.proposals;
        for(int d:p.model.a.delays)std::cout<<" "<<d;
        test([&](Packet u){return Baseline::signal(p.model,u);},p.quality.final);
    }
    const auto base=Baseline::fit(t,false,1);
    std::cout<<"D 1 0";
    test([&](Packet u){return Baseline::signal(base.model,u);},base.quality.final);
    int stage=9;
    Selective::Banks banks{};
    auto p=Selective::splitContacts(t,banks);
    const auto& m=p.model;
    auto s=p.quality.final;
    int attempts=p.quality.proposals;
    Transfer::Fit f;
    if(s.high-s.low<=2*Reserve) {
        stage=14;
        try {
            f=Transfer::fit(t);
        } catch(const std::invalid_argument& e) {
            if(std::string(e.what())=="empty transfer interval") {
                stage=16;
                ++attempts;
                try { f=Transfer::translate(t).fit; }
                catch(const std::invalid_argument& r) {
                    std::cout<<"D 16 "<<attempts<<" stop "<<r.what()<<"\n";
                    return 0;
                }
            } else {
                std::cout<<"D 14 "<<attempts<<" stop "<<e.what()<<"\n";
                return 0;
            }
        }
        check(f.layout.nominal()==344e6,"nominal");
        s=f.quality.final;
        attempts+=f.quality.proposals;
    }
    std::cout<<"D "<<stage<<" "<<attempts;
    test([&](Packet u){
        if(stage!=9) return Transfer::signal(f.layout,u).y;
        auto y=split12(m.b,banks,u);
        check(y==(banks[0]?Selective::bankResponse(m.b,banks,u):Baseline::signal(m,u)),"equivalence");
        return y;
    },s);
}

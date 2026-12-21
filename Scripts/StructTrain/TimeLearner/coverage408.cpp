// D408/A334. No access to the test set. Fixed nominal groups from the start.
#include "PacketTransfer.h"
#include <iostream>
#include <iomanip>
using namespace NMSDK::TimeLearner::ShortPacket;
Curve split24(const Branch& b,Selective::Banks n,Packet p) {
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
        for(int i=0;i<4;i++)if(j==sites[i])g+=2*n[i]*1.e7/688e6;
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
    int probe=0;
    check(bool(std::cin>>probe),"probe");
    Packet g{};
    if(probe){g=packet();check(g==middlePair(t),"pair");}
    Baseline::Model a;
    for(int& d:a.a.delays)check(bool(std::cin>>d),"path");
    double th;
    check(bool(std::cin>>th),"threshold");
    if(probe && th>0) {
        auto y=Baseline::signal(a,g),target=Baseline::signal(a,t);
        check(y==soma(stem(g,a.a).rise,a.a.delays),"unit delay");
        std::cout<<"A "<<(stem(g,a.a).rise==stem(t,a.a).rise)<<" "<<y[peak(y)]<<" "<<th
                 <<" "<<target[peak(target)]<<"\n";
    } else std::cout<<"A -\n";
    int stage=9;
    try {
        Selective::Banks banks{};
        auto p=Selective::splitContacts(t,banks);
        Transfer::Fit f;
        auto& m=p.model;
        auto s=p.quality.final;
        if(s.high-s.low<=2*Reserve) {
            stage=14;
            f=Transfer::fit(t);
            s=f.quality.final;
            if(s.high-s.low<=2*Reserve) {
                if(s.worst!=(f.layout.direction>0?1:3) || f.layout.moved<=1)
                    throw std::invalid_argument("joint transfer failed");
                stage=15;
                f=Transfer::halfStep(t);
            } else {
                f.layout.units=8;
                f.layout.moved*=2;
                f.layout.validate();
            }
            s=f.quality.final;
        }
        auto run=[&](Packet u){
            if(stage!=9)return Transfer::signal(f.layout,u).y;
            auto x=split24(m.b,banks,u);
            auto z=banks[0]?Selective::bankResponse(m.b,banks,u):Baseline::signal(m,u);
            check(x==z,"conductance mismatch");
            return x;
        };
        auto inputs=stabilityPanel(t);
        Separation test;
        for(int i=0;i<8;i++)test.observe(run(inputs[i]),i);
        check(std::abs(test.low-s.low)<1e-12 && std::abs(test.high-s.high)<1e-12,"levels");
        if(test.high-test.low<=2*Reserve)throw std::invalid_argument("training gap");
        for(int i=0;i<16;++i)test.observe(run(calib[i]),16+i);
        if(test.high-test.low<=2*Reserve)throw std::invalid_argument("calibration gap");
        auto level=test.threshold();
        double v=-1;
        if(probe){auto y=run(g);v=y[peak(y)];}
        std::cout<<"D "<<stage<<" ok "<<test.high<<" "<<test.low<<" "<<level<<" "<<v<<" "
                 <<(stage==9?0:f.layout.moved)<<"\n";
    } catch(const std::invalid_argument& e) {
        std::string what=e.what();
        if(what=="levels" || what=="baseline" || what=="conductance mismatch")throw;
        std::cout<<"D "<<stage<<" stop "<<what<<"\n";
    }
}

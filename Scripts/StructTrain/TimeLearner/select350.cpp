// A350. Retain the matching impulse and optionally its immediate predecessor for fitting.
#include "PacketSelective.h"
#include <iostream>
#include <iomanip>
using namespace NMSDK::TimeLearner::ShortPacket;
using Paths=std::array<Curve,5>;
Paths paths(const Baseline::Model& m,Packet t,int mode) {
    auto front=stem(t,m.a).rise;
    Paths out;
    for(auto& q:out)q.resize(Samples);
    for(int path=0;path<4;path++) {
        double transmitter=0,dendrite=0,body=0;
        for(int k=0;k<Samples;k++) {
            bool pulse=false;
            for(int j=0;j<4;j++)if(mode==2 || (mode==1 && j+1==path) || j==path) {
                int start=front[j]+m.a.delays[path]+40;
                pulse|=start<=k && k<start+20;
            }
            transmitter+=(pulse-transmitter)/20.;
            const double load=(1./m.resistance[path])*transmitter*1e7;
            dendrite+=.2*(1+load)*(load-(1+load)*dendrite);
            body+=.2*(dendrite-body);
            out[path][k]=body/4;
            out[4][k]+=out[path][k];
        }
    }
    return out;
}
int main() {
    std::cout<<std::setprecision(17);
    Packet t;
    for(int& i:t)check(bool(std::cin>>i),"ticks");
    auto p=stabilityPanel(t);
    const auto full=Selective::joint(t,true).proposal;
    const auto start=Selective::synchronous(t).proposal;
    std::array<Packet,16> calib;
    for(auto& q:calib){
        for(int& j:q)check(bool(std::cin>>j),"calibration");
        check(valid(q),"controls");
    }
    for(int mode=0;mode<=2;++mode){
        auto score=[&](const Baseline::Model& m){
            Separation s;
            for(int i=0;i<8;i++){
                auto z=paths(m,p[i],mode)[4];
                if(mode==2)check(z==Baseline::signal(m,p[i]),"full waveform");
                s.observe(z,i);
            }
            return s;
        };
        auto m=start.model;
        auto initial=score(m),result=initial;
        auto ref=stem(t,m.a).rise;
        auto other=stem(p[initial.worst],m.a).rise;
        bool need=initial.high-initial.low<=2*Reserve;
        int proposal=0;
        Packet step{};
        if(need && initial.worst && other!=ref && other[0]==ref[0]){
            if(other[3]==ref[3])step=onsetCorrection(ref,other,true);
            else if(other[1]==ref[1] && std::abs(other[2]-ref[2])==1 &&
                    other[2]-ref[2]==other[3]-ref[3]) step[2]=other[2]-ref[2];
            if(step[1] || step[2]){
                auto q=m;
                q.a.delays[1]+=step[1];
                q.a.delays[2]+=step[2];
                const auto& d=q.a.delays;
                if(d[0]>d[1] && d[1]>d[2] && d[2]>d[3]){
                    proposal=1;
                    auto s=score(q);
                    if(s.high-s.low>2*Reserve){m=q;result=s;}
                }
            }
        }
        if(mode==2)check(m.a.delays==full.model.a.delays && proposal==full.quality.proposals &&
            result.high==full.quality.final.high && result.low==full.quality.final.low,"choice");
        std::cout<<mode<<" "<<initial.worst<<" "<<initial.high-initial.low<<" "<<need<<" "
                 <<(ref==other)<<" "<<proposal<<" "<<step[1]<<" "<<step[2]<<" "<<result.high-result.low;
        for(auto v:m.a.delays)std::cout<<" "<<v;
        auto real=Baseline::measure(m,t,Samples);
        std::cout<<" "<<real.high-real.low;
        if(real.high-real.low<=2*Reserve){std::cout<<" train\n";continue;}
        for(int i=0;i<16;++i)real.observe(Baseline::signal(m,calib[i]),16+i);
        std::cout<<" "<<real.high-real.low;
        if(real.high-real.low<=2*Reserve){std::cout<<" calibration\n";continue;}
        std::cout<<" "<<real.threshold()<<" ok\n";
    }
}

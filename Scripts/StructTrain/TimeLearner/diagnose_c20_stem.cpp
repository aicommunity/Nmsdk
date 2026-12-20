// Input transitions of the nominal common segment, training panel only.
#include "PacketStability.h"
#include <iostream>
#include <iomanip>
using namespace NMSDK::TimeLearner::ShortPacket;
int main() {
    Packet q;
    for(int& k:q)check(bool(std::cin>>k),"target");
    const auto panel=stabilityPanel(q);
    const auto goal=stem(q,Axon{}).rise;
    for(int i=0;i<8;i++){
        const auto v=stem(panel[i],Axon{});
        std::cout<<i<<" "<<(v.rise==goal);
        for(int n:panel[i])std::cout<<" "<<n;
        for(int n:v.rise)std::cout<<" "<<n;
        for(int n:v.fall)std::cout<<" "<<n;
        std::cout<<"\n";
    }
    // For C20 the sole initial collision is row 5. Reproduce the one
    // recorded rule from trainAxon(t,true), including the old pair after the refusal.
    const auto p=NMSDK::TimeLearner::ShortPacket::panel(q);
    Axon a;
    const auto ref=stem(q,a);
    check(stem(p[5],a).rise==goal && p[5][1]<q[1],"C20 collision");
    const double edge=ref.secondLimit;
    double upper=.024;
    for(const auto& t:p)upper=std::min(upper,stem(t,a,edge).nextLimit);
    if(a.turnOn<edge && edge<upper) {
        a.turnOn=(edge+upper)/2;
    } else {
        const auto setting=fitSecondOnset(p,ref);
        a.gain=setting.gain;
        a.turnOn=setting.threshold;
    }
    const auto next=stem(q,a).rise;
    std::cout<<std::setprecision(17)<<"proposal "<<a.gain<<" "<<a.turnOn<<"\n";
    bool collision=false;
    for(int i=0;i<7;++i) {
        const auto v=stem(p[i],a);
        std::cout<<i<<" "<<(v.rise==next);
        for(int n:v.rise)std::cout<<" "<<n;
        std::cout<<"\n";
        if(i && v.rise==next)collision=true;
    }
    return collision ? 0 : 1;
}

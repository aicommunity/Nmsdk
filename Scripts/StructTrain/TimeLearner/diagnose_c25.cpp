// D360, A294. The only input is the sequence of target onsets per task.
// Read the proposal before the first neighbouring contact edit as well as
// the final proposal. No model is calibrated and no test panel is loaded.
#include "PacketSelective.h"
#include <iostream>
#include <iomanip>
using namespace NMSDK::TimeLearner::ShortPacket;

void geometry(const char* label, Packet t, const Baseline::Model& m) {
    const auto& b=m.b;
    const auto s=Baseline::measure(m,t,Samples);
    std::cout<<label<<" "<<b.site<<" "<<b.length<<" "<<b.extension<<" "<<b.contacts
             <<" "<<m.acceptedEdits<<" "<<s.worst<<" "<<s.high-s.low<<"\n";
}

void probe(Packet t) {
    auto before=Baseline::initialStructuralD(t);
    auto after=Baseline::structuralD(t);
    geometry("initial",t,before);
    geometry("final",t,after);
    auto f=Selective::synchronous(t);
    auto m=f.proposal.model;
    const auto s=f.proposal.quality.final;
    const auto p=stabilityPanel(t);
    auto r=stem(t,m.a).rise;
    auto u=stem(p[s.worst],m.a).rise;
    std::cout<<"sync "<<s.worst<<" "<<s.high-s.low;
    for(auto line:{t,p[s.worst],r,u,m.a.delays})
        for(int x:line)std::cout<<" "<<x;
    std::cout<<"\n";
    auto route=Selective::routedStem(t);
    std::cout<<"route "<<route.collision<<" "<<route.quality.final.high-route.quality.final.low<<"\n";
    const int delta=u[2]-r[2];
    if(route.collision || s.high-s.low>2*Reserve || u[3]-r[3]!=delta ||
       std::abs(delta)!=1 || u[0]!=r[0] || u[1]!=r[1])return;
    m.a.delays[2]+=delta;
    check(m.a.delays[1]>m.a.delays[2] && m.a.delays[2]>m.a.delays[3],"path order");
    const auto test=Baseline::measure(m,t,Samples);
    std::cout<<"third "<<delta<<" "<<test.worst<<" "<<test.high-test.low<<"\n";
    auto a=trainAxon(t,true);
    auto quality=refineAxon(t,a);
    std::cout<<"full "<<(m.a.delays==a.delays)<<" "<<(m.a.gain==a.gain && m.a.turnOn==a.turnOn)
             <<" "<<quality.final.high-quality.final.low<<"\n";
    for(unsigned j=0;j<p.size();++j) {
        const auto v=stem(p[j],m.a).rise;
        check(Baseline::signal(m,p[j])==soma(v,m.a.delays),"unit chain");
        std::cout<<"row"<<j;
        for(int x:v)std::cout<<" "<<x;
        std::cout<<"\n";
    }
}

int main() {
    std::string id;
    std::cout<<std::setprecision(17);
    while(std::cin>>id) {
        Packet t;
        for(int& i:t)check(bool(std::cin>>i),"ticks");
        check(valid(t),"invalid");
        std::cout<<"case "<<id<<"\n";
        probe(t);
    }
}

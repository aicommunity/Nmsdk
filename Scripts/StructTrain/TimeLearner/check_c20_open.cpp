// Open controls only. One rejected C19 proposal and recorded axonal designs.
// No fitting, changes to admission or independent examples.
#include "PacketStability.h"
#include <iostream>
#include <iomanip>
#include <string>
using namespace NMSDK::TimeLearner::ShortPacket;

Packet input() {
    Packet q{};
    for(auto& k:q)check(bool(std::cin>>k),"missing stimulus");
    check(valid(q),"invalid stimulus");
    return q;
}

void branch() {
    const auto t=input();
    const auto p=stabilityPanel(t);
    Branch b;
    int proposal=0;
    check(bool(std::cin>>b.site>>b.length>>b.contacts>>b.resistance>>b.sharedResistance
               >>b.middle>>b.distal>>proposal),"geometry");
    const auto guard=earlyMaximum(p[6],b);
    b.sharedResistance=proposal;
    Separation s;
    auto observe=[&](Packet row,int index) {
        auto y=response(b,transmitter(row,Samples));
        s.observe(y,index);
        std::cout<<index<<" "<<y[peak(y,0,index?Samples:520)]<<"\n";
    };
    for(int i=0;i<8;i++)observe(p[i],i);
    observe(guard,8);
    auto next=earlyMaximum(p[6],b);
    if(next!=guard)observe(next,9);
    auto omit=t;
    omit[3]=Samples+1;
    observe(omit,11);
    observe(middlePair(t),12);
    std::cout<<"train "<<s.high<<" "<<s.low<<" "<<s.worst<<" "<<s.high-s.low<<"\n";
    for(int i=0;i<16;++i)observe(input(),13+i);
    std::cout<<"with_calibration "<<s.high<<" "<<s.low<<" "<<s.worst<<" "<<s.high-s.low
             <<" "<<(s.high-s.low>2*Reserve)<<"\n";
}

void axon() {
    const auto t=input();
    const auto p=stabilityPanel(t);
    Axon a;
    for(auto& n:a.delays)check(bool(std::cin>>n) && n>0,"links");
    check(bool(std::cin>>a.gain>>a.turnOn),"segment");
    auto goal=stem(t,a).rise;
    int twins=0;
    Separation s;
    for(int i=0;i<8;++i) {
        auto starts=stem(p[i],a).rise;
        if(i && starts==goal)twins|=1<<i;
        s.observe(soma(starts,a.delays),i);
    }
    std::cout<<s.high<<" "<<s.low<<" "<<s.worst<<" "<<twins;
    for(int n:goal)std::cout<<" "<<n;
    std::cout<<"\n";
}

int main() {
    std::cout<<std::setprecision(17);
    std::string mode;
    while(std::cin>>mode) {
        if(mode=="D")branch();
        else {check(mode=="A","method");axon();}
    }
}

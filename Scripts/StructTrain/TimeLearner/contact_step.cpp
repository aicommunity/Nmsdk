// D391/A317. One contact removed at fixed sites, or the accepted
// structural delay correction. Never use held-out packets to classify a step.
#include "PacketSelective.h"
#include <iomanip>
#include <iostream>
using namespace NMSDK::TimeLearner::ShortPacket;
using Baseline::Model;

static Packet readPacket() {
    Packet p;
    for (int& x:p) check(bool(std::cin>>x),"source ticks");
    check(valid(p),"invalid packet");
    return p;
}

static void contacts(Packet t) {
    Model m;
    m.dendrite=true;
    auto& b=m.b;
    b.contacts=2;
    check(bool(std::cin>>b.site>>b.length>>b.resistance>>b.sharedResistance>>b.middle>>b.distal),"fit");
    auto compare=[&]() {
        auto sep=Baseline::measure(m,t,Samples);
        const auto z=Baseline::signal(m,middlePair(t));
        std::cout<<" "<<sep.high<<" "<<sep.high-z[peak(z)]<<" "<<sep.high-sep.low<<" "<<sep.worst;
    };
    compare();
    auto old=m;
    b.contacts=1;
    compare();
    // Halving a non-even integer number of ohms is not always possible.
    // Instead double R on the two-contact copy, and verify the whole trace
    // against one contact with R unchanged. This check is algebraic only.
    old.b.resistance*=2;
    auto same=[&](Packet p) {
        check(Baseline::signal(m,p)==Baseline::signal(old,p),"conductance equality");
    };
    for(auto p:stabilityPanel(t))same(p);
    same(middlePair(t));
}

static void paths(Packet t) {
    auto before=Selective::synchronous(t).proposal.model;
    auto after=Baseline::structuralA(t,false);
    auto show=[&](const Model& m) {
        for(int x:m.a.delays)std::cout<<" "<<x;
        const auto s=Baseline::measure(m,t,Samples);
        std::cout<<" "<<s.high-s.low<<" "<<s.worst;
    };
    show(before);
    show(after);
    std::cout<<" "<<after.acceptedEdits;
}

int main() {
    std::cout<<std::setprecision(17);
    std::string kind,name;
    while(std::cin>>kind>>name) {
        const auto t=readPacket();
        std::cout<<kind<<" "<<name;
        if(kind=="D")contacts(t);
        else {check(kind=="A","kind");paths(t);}
        std::cout<<"\n";
    }
}

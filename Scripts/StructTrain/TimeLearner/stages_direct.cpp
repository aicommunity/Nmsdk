// D386/A312. Counterfactual settings on the same physical contacts.
// No use of recognition data and no search over hyperparameters.
#include "PacketSelective.h"
#include <iostream>
#include <iomanip>
using namespace NMSDK::TimeLearner::ShortPacket;
Packet readPacket(){
    Packet p;
    for(int& i:p)check(bool(std::cin>>i),"ticks");
    check(valid(p),"invalid");
    return p;
}
int main(){
    std::cout<<std::setprecision(17);
    std::string name;
    while(std::cin>>name){
        const auto t=readPacket();
        std::array<Packet,16> calib;
        for(auto& c:calib)c=readPacket();
        auto direct=Selective::directBranch(t).proposal;
        const auto& b=direct.model.b;
        check(b.contacts==1 && b.resistance==86000000 && b.paired && !b.extension,"different structure");
        std::cout<<name<<" "<<b.site<<" "<<b.length<<" "<<b.sharedResistance<<" "<<b.middle<<" "<<b.distal<<"\n";
        auto inspect=[&](const char* label,const Baseline::Model& model){
            const auto v=Baseline::signal(model,middlePair(t));
            auto s=Baseline::measure(model,t,Samples);
            std::cout<<label<<" "<<s.high-s.low<<" "<<s.worst<<" "<<s.high-v[peak(v)];
            if(model.dendrite){
                s.observe(Baseline::signal(model,earlyMaximum(stabilityPanel(t)[6],model.b)),8);
                auto omitted=prefixFit(t,model.b).omitted;
                if(omitted>s.low){s.low=omitted;s.worst=11;}
            }
            s.observe(v,12);
            for(int i=0;i<16;++i)s.observe(Baseline::signal(model,calib[i]),16+i);
            std::cout<<" "<<s.high-s.low<<" "<<s.worst<<" "<<(s.high-s.low>2*Reserve?s.threshold():-1.)<<"\n";
        };
        auto m=direct.model;
        m.b.sharedResistance=86000000;
        m.b.middle=m.b.distal=1;
        inspect("D-sites",m);
        m.b.sharedResistance=b.sharedResistance;
        inspect("D-resistance",m);
        inspect("D-direct",direct.model);
        auto sync=Selective::synchronous(t).proposal;
        auto joint=Selective::joint(t,true).proposal;
        inspect("A-sync",sync.model);
        if(joint.model.a.delays==sync.model.a.delays)std::cout<<"A-coupled same\n";
        else inspect("A-coupled",joint.model);
        Packet goal{},foil{};
        if(Restricted::collision(t,goal,foil)){
            auto fit=Selective::routedStem(t);
            std::cout<<"stem "<<fit.model.a.gain<<" "<<fit.model.a.turnOn<<"\n";
            inspect("A-route",fit.model);
        }
    }
}

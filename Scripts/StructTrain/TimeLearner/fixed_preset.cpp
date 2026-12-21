// D387 / A313. All non-structural choices are fixed before the calculation.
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
int main(int argc,char** argv){
    const bool axonOnly=argc==2 && std::string(argv[1])=="axon-only";
    check(argc==1 || axonOnly,"unknown mode");
    std::cout<<std::setprecision(17);
    Axon preset;
    std::cin>>preset.gain>>preset.turnOn;
    std::string name;
    while(std::cin>>name){
        const auto t=readPacket();
        std::array<Packet,16> calib;
        for(auto& c:calib)c=readPacket();
        auto test=[&](const char* label,const Baseline::Model& m){
            auto s=Baseline::measure(m,t,Samples);
            std::cout<<name<<" "<<label<<" "<<s.high-s.low<<" "<<s.worst;
            if(m.dendrite){
                s.observe(Baseline::signal(m,earlyMaximum(stabilityPanel(t)[6],m.b)),8);
                auto w=prefixFit(t,m.b).omitted;
                if(w>s.low){s.low=w;s.worst=11;}
                s.observe(Baseline::signal(m,middlePair(t)),12);
            }
            for(int i=0;i<16;++i)s.observe(Baseline::signal(m,calib[i]),16+i);
            std::cout<<" "<<s.high-s.low<<" "<<s.worst;
            if(!m.dendrite)for(int n:m.a.delays)std::cout<<" "<<n;
            std::cout<<"\n";
        };
        if(!axonOnly && name!="C27"){
            auto m=Selective::directBranch(t).proposal.model;
            check(m.b.resistance==86000000,"middle contact");
            m.b.sharedResistance=86000000;
            test("D-capacitance",m);
        }
        if(name=="C20")continue;
        // Same initial placement and one permitted local move as structuralA.
        test("A-original",Baseline::structuralA(t,false));
        try{
            Baseline::Model m;
            m.a=preset;
            const auto ref=stem(t,m.a).rise;
            for(int j=0;j<4;++j)m.a.delays[j]=40+ref[3]-ref[j];
            auto s=Baseline::measure(m,t,Samples);
            auto other=stem(stabilityPanel(t)[s.worst],m.a).rise;
            if(s.worst && other!=ref){
                auto shift=onsetCorrection(ref,other,false);
                auto q=m;
                for(int j:{1,2})q.a.delays[j]+=shift[j];
                if(Baseline::margin(q,t)>Baseline::margin(m,t))m=q;
            }
            test("A-preset",m);
        }catch(const std::invalid_argument& e){
            std::cout<<name<<" A-preset refused "<<e.what()<<"\n";
        }
    }
}

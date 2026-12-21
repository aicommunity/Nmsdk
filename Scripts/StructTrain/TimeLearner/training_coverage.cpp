// D393/A319. Open training coverage only. No path out of calibration.
#include "PacketSelective.h"
#include <iostream>
#include <iomanip>
using namespace NMSDK::TimeLearner::ShortPacket;
Packet readPacket() {
    Packet q{};
    for(int& i:q)check(bool(std::cin>>i),"ticks");
    check(valid(q),"invalid");
    return q;
}
int main() {
    std::cout<<std::setprecision(17);
    auto t=readPacket();
    std::array<Packet,16> calib;
    for(auto& q:calib)q=readPacket();
    for(bool axon:{false,true}) {
        int stage=axon?8:9, split=0, collision=0;
        std::vector<Projection> history;
        try {
            Baseline::Proposal p;
            Selective::Banks banks{};
            if(axon) {
                Packet a{},b{};
                collision=Restricted::collision(t,a,b);
                p=Selective::joint(t,true).proposal;
            } else {
                p=Selective::splitContacts(t,banks);
                split=p.quality.proposals;
                if(p.quality.final.high-p.quality.final.low<=2*Reserve) {
                    stage=0;
                    banks={};
                    p={};
                    p.model.dendrite=true;
                    try {
                        p.model.b=trainBranch(t,&history,true);
                    } catch(const ProjectionBudget&) {
                        auto probe=middlePair(t);
                        if(history.size()!=14 || !valid(probe) ||
                           t[1]-t[0]>=t[2]-t[1] || probe[1]-t[1]<=20)throw;
                        stage=12;
                        p=Selective::directBranch(t).proposal;
                    }
                    if(stage==0)p.quality=refineBranch(t,p.model.b);
                }
            }
            auto s=p.quality.final;
            const auto& m=p.model;
            std::cout<<stage<<" "<<split<<" "<<history.size()<<" "<<collision<<" "
                     <<p.quality.proposals<<" "<<s.high-s.low<<" ";
            if(s.high-s.low<=2*Reserve){std::cout<<"training_gap\n";continue;}
            for(int i=0;i<16;++i)
                s.observe(banks[0] ? Selective::bankResponse(m.b,banks,calib[i]) :
                          Baseline::signal(m,calib[i]),16+i);
            if(s.high-s.low<=2*Reserve){std::cout<<"calibration_gap\n";continue;}
            std::cout<<s.threshold();
            if(axon)for(auto i:m.a.delays)std::cout<<" "<<i;
            else {
                const auto& b=m.b;
                std::cout<<" "<<b.site<<" "<<b.length<<" "<<b.extension<<" "<<b.contacts
                         <<" "<<b.resistance<<" "<<b.sharedResistance<<" "<<b.middle<<" "<<b.distal;
                for(auto n:banks)std::cout<<" "<<n;
            }
            std::cout<<"\n";
        } catch(const std::invalid_argument& e) {
            std::cout<<stage<<" "<<split<<" "<<history.size()<<" "<<collision<<" 0 - error "<<e.what()<<"\n";
        }
    }
}

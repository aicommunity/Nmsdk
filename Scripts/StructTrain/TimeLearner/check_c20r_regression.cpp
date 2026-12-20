// Selective mechanisms from the preceding series must remain available.
// Replay only the corresponding target. Do not use any recognition stimulus.
#include "PacketSelective.h"
#include <iostream>
#include <iomanip>
using namespace NMSDK::TimeLearner::ShortPacket;
int main() {
    Packet q;
    std::cout<<std::setprecision(17);
    for(int row=0;row<4;++row) {
        for(int& i:q)check(bool(std::cin>>i),"control target");
        if(row==0 || row==1) {
            const auto prior=Restricted::conditional(q);
            const auto next=Selective::coupledStem(q);
            const auto& a=prior.model.a;
            const auto& b=next.model.a;
            check(bool(prior.collision)==(row==0) && a.gain==b.gain && a.turnOn==b.turnOn &&
                  a.delays==b.delays && prior.quality.final.low==next.quality.final.low &&
                  prior.quality.final.high==next.quality.final.high,"unrelated stem change");
            std::cout<<"A "<<a.gain<<" "<<a.turnOn;
            for(int i:a.delays)std::cout<<" "<<i;
        } else if(row==2) {
            auto f=Selective::coupledBranch(q);
            auto b=f.proposal.model.b;
            check(f.fallbackStep==0,"unrelated relocation");
            std::cout<<"D "<<b.site<<" "<<b.length<<" "<<b.resistance<<" "<<b.sharedResistance<<" "
                     <<b.middle<<" "<<b.distal;
        } else {
            auto f=Selective::joint(q);
            check(f.proposal.model.acceptedEdits==1,"lost joint edit");
            std::cout<<"joint";
            for(int i:f.proposal.model.a.delays)std::cout<<" "<<i;
        }
        std::cout<<"\n";
    }
}

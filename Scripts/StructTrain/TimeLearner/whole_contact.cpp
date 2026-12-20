// D346. Reattach the entire contact instead of one quarter in the same direction.
// Measure the prescribed counterfactual on training inputs only.
#include "PacketSelective.h"
#include <iostream>
#include <iomanip>
using namespace NMSDK::TimeLearner::ShortPacket;
int main() {
    Packet q{};
    std::cout<<std::setprecision(17);
    while(std::cin>>q[0]>>q[1]>>q[2]>>q[3]){
        check(valid(q),"input");
        Selective::Banks banks{};
        auto split=Selective::splitContacts(q,banks);
        check(banks[0]!=0,"missing transfer");
        auto whole=Baseline::structuralD(q);
        auto& b=whole.b;
        check(b.contacts==1 && !b.extension && b.resistance==86000000 &&
                b.sharedResistance==86000000 && b.middle==1 && b.distal==1,"original");
        const auto initial=split.quality.initial;
        auto foil=stabilityPanel(q)[initial.worst];
        const int ds=foil[2]-q[2],dl=foil[1]-q[1];
        check(std::abs(ds)+std::abs(dl)==1,"one coordinate");
        b.site+=ds;
        b.length+=dl;
        check(b.site>1 && b.site<b.length && b.length<=512,"whole move");
        auto final=Baseline::measure(whole,q,Samples);
        std::cout<<q[1]<<" "<<q[2]<<" "<<ds<<" "<<dl<<" "<<initial.high-initial.low
                 <<" "<<split.quality.final.high-split.quality.final.low
                 <<" "<<final.high-final.low<<" "<<final.worst<<"\n";
    }
}

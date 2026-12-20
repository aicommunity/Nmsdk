// D342. Apply one fixed structural rule once to each known training task.
// Input: target only. No calibration or recognition foils enter this program.
#include "PacketSelective.h"
#include <iostream>
#include <iomanip>
using namespace NMSDK::TimeLearner::ShortPacket;
int main() {
    Packet q{};
    std::cout<<std::setprecision(17);
    while(std::cin>>q[0]>>q[1]>>q[2]>>q[3]) {
        check(valid(q),"input");
        Selective::Banks banks{};
        const auto base=Baseline::structuralD(q);
        auto p=Selective::splitContacts(q,banks);
        auto& b=p.model.b;
        const auto& s=p.quality;
        auto& init=s.initial;
        auto& end=s.final;
        bool accepted=banks[0]!=0;
        check(base.acceptedEdits+int(accepted)==p.model.acceptedEdits,"inconsistent transfer");
        if(accepted) {
            check(s.proposals==1 && b.resistance==344000000 && b.sharedResistance==344000000 &&
                    b.middle==1 && b.distal==1 && end.high-end.low>2*Reserve,
                    "structural fit");
            check(banks[0]+banks[1]+banks[2]+banks[3]==12,"contacts");
        } else check(init.low==end.low && init.high==end.high,"unrecorded edit");
        std::cout<<q[1]<<" "<<q[2]<<" "<<b.contacts<<" "<<init.worst<<" "
                 <<init.high-init.low<<" "<<s.proposals<<" "<<accepted<<" "<<end.high-end.low<<" "
                 <<b.site<<" "<<b.length<<" "<<b.extension<<" "<<base.acceptedEdits;
        for(auto n:banks)std::cout<<" "<<n;
        std::cout<<"\n";
    }
}

// Post hoc C14R control. Apply the final common resistor to the earlier
// branch without its subsequent capacitance compensation. No optimisation.
#include "PacketBaselines.h"
#include <iostream>
#include <iomanip>
using namespace NMSDK::TimeLearner::ShortPacket;
namespace B=Baseline;
int main() {
    Packet t{20,62,394,520};
    auto base=B::fit(t,false,2).model;
    Branch full=trainBranch(t,nullptr,true);
    auto fit=refineBranch(t,full);
    check(base.b.length==full.length && base.b.site==full.site &&
          base.b.contacts==full.contacts && base.b.extension==full.extension &&
          base.b.middle==full.middle && base.b.resistance==full.resistance &&
          base.b.sharedResistance==71229353 && full.sharedResistance==38621640,
          "not a matched C14R branch");
    auto probe=middlePair(t);
    check(probe==Packet{20,374,414,520},"middle pair");
    auto trial=base;
    trial.b.sharedResistance=full.sharedResistance;
    std::cout<<std::setprecision(17);
    for(const auto& branch:{base.b,trial.b,full}) {
        auto q=base;
        q.b=branch;
        auto s=B::measure(q,t,Samples);
        auto y=B::signal(q,probe);
        auto p=stabilityPanel(t)[s.worst];
        std::cout<<branch.sharedResistance<<" "<<branch.distal<<" "
                 <<s.high-s.low<<" "<<p[1]<<" "<<p[2]<<" "<<s.high-y[peak(y)]<<"\n";
    }
    check(fit.final.high>fit.final.low,"C14R full");
}
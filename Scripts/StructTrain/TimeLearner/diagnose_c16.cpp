// C16: record the two existing projection paths on the training target.
// No change of limits, retraining options, or access to the blind series.
#include "AutonomousShortPacket.h"
#include <iostream>
#include <iomanip>
#include <string>
using namespace NMSDK::TimeLearner::ShortPacket;
int main() {
    Packet t;
    for (auto& i:t) check(bool(std::cin>>i),"missing tick");
    check(valid(t),"invalid target");
    std::cout<<std::setprecision(17);
    for (bool recover:{false,true}) {
        std::vector<Projection> history;
        try {
            trainBranch(t,&history,recover);
            return 1; // Both native constructions stopped before calibration.
        } catch (const std::invalid_argument& e) {
            if (std::string(e.what())!="branch projection budget") throw;
        }
        check(history.size()==14,"incomplete projection history");
        for (auto& p:history)
            std::cout<<recover<<" "<<p.site<<" "<<p.peakTick<<" "<<p.limitingPanel
                     <<" "<<p.limitingTick<<" "<<p.projectedTick<<" "<<p.isolatedOffset
                     <<" "<<p.gap<<" "<<p.amplitudeError<<"\n";
    }
}

// Secondary attribution on the OPEN C15 panel only. Revert C without
// moving any contact or refitting R. This does not train a new R-only learner.
#include "PacketBaselines.h"
#include <iostream>
#include <iomanip>
using namespace NMSDK::TimeLearner::ShortPacket;
namespace B=Baseline;
int main() {
    Packet t{20,297,438,520};
    auto base=B::fit(t,false,2).model;
    auto s=B::fit(t,false,1).model;
    check(s.b.site==base.b.site && s.b.length==base.b.length && s.b.contacts==base.b.contacts &&
          s.b.extension==base.b.extension && !s.b.extension,"unmatched structure");
    // Match exactly the archived pre-refinement resistances.
    check(base.b.resistance==47460931 && base.b.sharedResistance==62931574,"wrong R");
    auto r=base;
    r.b.middle=r.b.distal=1.;
    auto quality=B::measure(r,t,Samples);
    Separation cal=quality;
    std::cout<<std::setprecision(17);
    for(int i=1;i<=16;i++) {
        Packet q{};
        for(int& v:q)check(bool(std::cin>>v),"missing calibration");
        check(valid(q) && q!=t,"invalid calibration");
        cal.observe(B::signal(r,q),i+7);
    }
    const double level=cal.threshold();
    std::cout<<quality.high<<" "<<quality.low<<" "<<cal.low<<" "<<level<<"\n";
    for(int i=0;i<33;i++) {
        Packet q{};
        for(int& v:q)check(bool(std::cin>>v),"missing observation");
        check(valid(q),"invalid observation");
        auto y=B::signal(r,q);
        auto k=std::find_if(y.begin(),y.end(),[&](double v){return v>=level;});
        std::cout<<q[1]<<" "<<q[2]<<" "<<y[peak(y)]<<" "<<(k==y.end()?-1:int(k-y.begin()))<<"\n";
    }
}

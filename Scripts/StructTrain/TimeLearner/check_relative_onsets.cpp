// D315 and A256, development inputs only.
#include "PacketStability.h"
#include <iostream>
#include <iomanip>
using namespace NMSDK::TimeLearner::ShortPacket;
int main() {
    Packet t{20,354,398,520};
    auto b=trainBranch(t,nullptr,true);
    const int prior=b.isolatedOffset;
    auto s=refineBranch(t,b);
    check(b.paired && prior==-22 && b.isolatedOffset==-21 &&
          Stability::margin(s.final)>4.63109e-6 && b.threshold==s.final.threshold(),
          "residual correction");
    for(auto p:stabilityPanel(t)){
        auto y=response(b,transmitter(p,Samples));
        check((y[peak(y)]>b.threshold)==(p==t),"dendritic decision");
    }
    std::cout<<std::setprecision(17)<<prior<<" "<<b.isolatedOffset<<" "
             <<Stability::margin(s.final)<<" "<<b.threshold<<"\n";
    Packet q{20,316,359,520};
    auto a=trainAxon(q,true);
    auto panel=stabilityPanel(q);
    auto target=stem(q,a).rise;
    auto correction=[&](int i){return onsetCorrection(target,stem(panel[i],a).rise,true);};
    check(correction(3)==Packet{0,1,0,0} && correction(4)==Packet{0,1,0,0},
          "advanced fourth onset");
    check(correction(5)==Packet{0,-1,-1,0} && correction(7)==Packet{0,1,1,0},
          "joint correction");
    check(onsetCorrection(target,target,true)==Packet{},"no displacement");
    check(onsetCorrection(target,Packet{27,324,386,530},true)==Packet{},
          "inner onsets locked to fourth");
    auto u=refineAxon(q,a);
    check(u.final.high-u.final.low>8.80e-6,"lost separation");
    std::cout<<u.final.high-u.final.low<<"\n";
}

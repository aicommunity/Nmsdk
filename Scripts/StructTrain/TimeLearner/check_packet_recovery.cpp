// Regression check for the shared-contact and second-onset recovery rules.
#include "PacketStability.h"
#include <iostream>
#include <iomanip>
using namespace NMSDK::TimeLearner::ShortPacket;
int main() {
    const Packet target{20,62,394,520};
    const auto p=stabilityPanel(target);
    const auto ref=stem(target,Axon{});
    const auto twin=stem(p[3],Axon{});
    check(ref.rise==twin.rise && ref.fall[1]!=twin.fall[1],"expected second collision");
    bool failed=false;
    try {trainAxon(target,false);}
    catch(const std::invalid_argument& e) {failed=std::string(e.what())=="no admissible switch";}
    check(failed,"legacy mode");
    auto a=trainAxon(target,true);
    auto ar=refineAxon(target,a);
    check(a.turnOn>=.016 && a.turnOn<=.024 && a.gain>=1.6 && a.gain<=2.4,"stem limits");
    const auto goal=stem(target,a).rise;
    for(int i:{0,1,3}){
        const auto v=stem(p[i],a);
        check(v.rise[0]==ref.rise[0] && v.fall[0]==ref.fall[0] &&
              v.rise[1]==ref.rise[1]+p[i][1]-target[1],"second onset");
    }
    for(int i=1;i<8;++i) {
        const auto other=stem(p[i],a).rise;
        auto y=soma(other,a.delays);
        check(other!=goal && y[peak(y)]<a.threshold,"axon control");
    }
    const auto guard=middlePair(target);
    auto b=trainBranch(target,nullptr,true);
    auto prior=response(b,transmitter(guard,1400));
    auto wanted=response(b,transmitter(target,1400));
    check(prior[peak(prior)]>wanted[peak(wanted)],"missing middle overload");
    const auto old=b;
    PrefixFit cue;
    auto dr=refineBranch(target,b,&cue);
    auto z=response(b,transmitter(guard,Samples));
    check(b.length==old.length && b.site==old.site && b.middle==old.middle &&
          b.resistance==old.resistance && b.sharedResistance<old.sharedResistance &&
          z[peak(z)]<b.threshold && cue.omitted<b.threshold,"tip correction");
    std::cout<<std::setprecision(17)<<a.gain<<" "<<a.turnOn<<" "<<ar.final.low<<" "<<ar.final.high<<"\n";
    for(auto k:a.delays)std::cout<<k<<" ";
    std::cout<<"\n"<<b.sharedResistance<<" "<<b.distal<<" "<<dr.final.low<<" "<<dr.final.high
             <<" "<<z[peak(z)]<<"\n";
}

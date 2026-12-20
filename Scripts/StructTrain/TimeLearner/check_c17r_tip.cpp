// Post-fit audit of the single conductance proposal. Input is a previous
// D-gap branch, never test responses or a new perturbation search.
#include "PacketStability.h"
#include <iostream>
#include <iomanip>
using namespace NMSDK::TimeLearner::ShortPacket;
int main() {
    Packet t;
    for(int& i:t)check(bool(std::cin>>i),"target");
    const auto p=stabilityPanel(t);
    const auto probe=middlePair(t);
    check(valid(probe) && probe[1]-t[1]>20 && t[1]-t[0]<t[2]-t[1],"guard domain");
    Branch b;
    check(bool(std::cin>>b.site>>b.length>>b.contacts>>b.resistance>>b.sharedResistance
                        >>b.middle>>b.distal),"initial parameters");
    const auto guard=earlyMaximum(p[6],b);
    auto measure=[&](Branch q){
        Separation s;
        for(int i=0;i<8;++i)s.observe(response(q,transmitter(p[i],Samples)),i);
        return s;
    };
    auto gap=[&](Branch q){
        auto y=response(q,transmitter(t,1400)),z=response(q,transmitter(probe,1400));
        return y[peak(y,520)]-z[peak(z)];
    };
    auto refine=[&](Separation s,Branch q){
        s.observe(response(q,transmitter(guard,Samples)),8);
        const auto next=earlyMaximum(p[6],q);
        if(next!=guard)s.observe(response(q,transmitter(next,Samples)),9);
        const double omitted=prefixFit(t,q).omitted;
        if(omitted>s.low){s.low=omitted;s.worst=11;}
        return s;
    };
    const auto before=measure(b);
    const auto reference=refine(before,b);
    auto q=b;
    const double separation=gap(b);
    check(separation<=2*Reserve,"no resistance change");
    q.sharedResistance=int(std::round(b.sharedResistance/1.001));
    const double slope=(gap(q)-separation)/.001;
    check(slope>0,"invalid slope");
    const double change=1.15*(reference.high-reference.low-separation)/slope;
    q.sharedResistance=std::max(int(std::ceil(86e6/3)),int(std::round(b.sharedResistance/(1+change))));
    std::cout<<std::setprecision(17);
    for(const auto& branch:{b,q}){
        auto s=measure(branch);
        const auto original=s;
        s=refine(s,branch);
        auto y=response(branch,transmitter(probe,Samples));
        const auto pair=s.high-y[peak(y)];
        s.observe(y,12);
        std::cout<<branch.sharedResistance<<" "<<original.high-original.low<<" "<<original.worst
                 <<" "<<pair<<" "<<s.high-s.low<<" "<<s.worst<<" "
                 <<Stability::margin(s)<<" "<<Stability::margin(before)<<"\n";
    }
}

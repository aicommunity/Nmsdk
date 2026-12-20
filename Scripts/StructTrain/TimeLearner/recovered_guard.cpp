// D375: can the existing guard be applied to the recovered branch?
// Input is one target, the stored fit, then 16 calibration negatives only.
#include "PacketSelective.h"
#include <iostream>
#include <iomanip>
using namespace NMSDK::TimeLearner::ShortPacket;
Packet stimulus(){
    Packet t;
    for(int& i:t)check(bool(std::cin>>i),"input");
    check(valid(t),"invalid");
    return t;
}
int main(){
    std::cout<<std::setprecision(17);
    auto t=stimulus();
    Baseline::Model m;
    m.dendrite=true;
    auto& b=m.b;
    double threshold;
    std::cin>>b.site>>b.length>>b.contacts>>b.resistance>>b.sharedResistance>>b.middle>>b.distal>>threshold;
    check(bool(std::cin),"branch");
    Selective::Fit f;
    f.proposal.model=m;
    f=Selective::finishSeparated(t,f);
    Stability s=f.proposal.quality;
    const auto probe=middlePair(t);
    const auto v=Baseline::signal(m,probe);
    size_t i=0;
    while(i<v.size() && v[i]<=threshold)++i;
    std::cout<<"before "<<s.final.high<<" "<<s.final.low<<" "<<Stability::margin(s.initial)
             <<" "<<v[peak(v)]<<" "<<i<<"\n";
    check(i==536,"different crossing");
    try {
        protectMiddlePair(t,b,s);
        const auto prefix=prefixFit(t,b);
        if(prefix.omitted>s.final.low){s.final.low=prefix.omitted;s.final.worst=11;}
        s.finish();
        check(Stability::margin(s.final)>=Stability::margin(s.initial),"relative margin");
        std::cout<<"after "<<b.sharedResistance<<" "<<b.distal<<" "<<s.final.high-s.final.low
                 <<" "<<s.final.worst<<" "<<Stability::margin(s.final)<<"\n";
        auto combined=s.final;
        for(int j=0;j<16;++j)combined.observe(Baseline::signal(m,stimulus()),16+j);
        const double level=combined.threshold();
        const auto w=Baseline::signal(m,probe);
        std::cout<<"calibrated "<<level<<" "<<w[peak(w)]<<" "<<combined.high-level<<"\n";
    } catch(const std::invalid_argument& e) {
        std::cout<<"refused "<<e.what()<<"\n";
    }
}

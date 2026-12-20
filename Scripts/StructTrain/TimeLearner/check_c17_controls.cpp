// D326 / A267. Reconstruct only the two pre-specified states of each learner.
// Input contains the target and calibration rows, never a recognition series.
#include "PacketBaselines.h"
#include <iostream>
#include <iomanip>
#include <string>
using namespace NMSDK::TimeLearner::ShortPacket;
using Model=Baseline::Model;
Packet input() {
    Packet q{};
    for(int& i:q) check(bool(std::cin>>i),"missing tick");
    check(valid(q),"invalid packet");
    return q;
}
int main(int argc,char** argv) {
    check(argc==2,"D or A");
    auto t=input();
    std::array<Packet,16> cal;
    for(auto& q:cal) q=input();
    double level=0;
    Model original;
    if(std::string(argv[1])=="D") {
        original.dendrite=true;
        auto& b=original.b;
        check(bool(std::cin>>b.site>>b.length>>b.contacts>>b.resistance>>b.sharedResistance
                  >>b.middle>>b.distal>>level),"saved branch");
    }
    std::string excess;
    check(!(std::cin>>excess),"unexpected data");
    std::cout<<std::setprecision(17);
    auto show=[&](int state,Model m) {
        const auto p=stabilityPanel(t);
        auto s=Baseline::measure(m,t,Samples);
        if(m.dendrite) {
            Packet guard=earlyMaximum(p[6],m.b);
            s.observe(Baseline::signal(m,guard),8);
            auto omit=prefixFit(t,m.b).omitted;
            if(omit>s.low){s.low=omit;s.worst=11;}
            std::cout<<state<<" scales "<<m.b.middle<<" "<<m.b.distal<<"\n";
        } else {
            std::cout<<state<<" links";
            for(int i:m.a.delays)std::cout<<" "<<i;
            std::cout<<"\n";
        }
        std::cout<<state<<" training "<<s.low<<" "<<s.high<<" "<<s.worst<<" "<<s.tick<<"\n";
        double mx=0;
        for(int i=0;i<16;++i) {
            const auto v=Baseline::signal(m,cal[i]);
            s.observe(v,16+i);
            mx=std::max(mx,v[peak(v)]);
        }
        const bool ok=s.high-s.low>2*Reserve;
        double threshold=m.dendrite ? level : (ok?s.threshold():0);
        std::cout<<state<<" calibration "<<mx<<" "<<s.high-s.low<<" "<<threshold
                 <<" "<<threshold-s.low<<" "<<s.high-threshold<<"\n";
    };
    if(std::string(argv[1])=="D") {
        show(0,original);
        auto& b=original.b;
        b.middle=std::round(b.middle*1e6)/1e6;
        b.distal=std::round(b.distal*1e6)/1e6;
        show(1,original);
    } else {
        check(std::string(argv[1])=="A","variant");
        auto starts=stem(t,original.a).rise;
        for(int j=0;j<4;++j)original.a.delays[j]=40+starts[3]-starts[j];
        auto fitted=Baseline::structuralA(t,false);
        check(fitted.acceptedEdits==1,"one accepted length edit required");
        show(0,original);
        show(1,fitted);
    }
}

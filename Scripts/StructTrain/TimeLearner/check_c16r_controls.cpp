// C16R. Reconstruct only the two pre-specified states of each learner.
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
    std::string excess;
    check(!(std::cin>>excess),"unexpected data");
    std::cout<<std::setprecision(17);
    auto show=[&](int state,Model m) {
        const auto p=stabilityPanel(t);
        auto s=Baseline::measure(m,t,Samples);
        std::cout<<state<<" training "<<s.low<<" "<<s.high<<" "<<s.worst<<" "<<s.tick<<"\n";
        if(m.dendrite) {
            Packet guard=earlyMaximum(p[6],m.b);
            s.observe(Baseline::signal(m,guard),8);
            auto prefix=prefixFit(t,m.b);
            if(prefix.omitted>s.low){s.low=prefix.omitted;s.worst=11;}
            std::cout<<state<<" guard "<<guard[2]<<" "<<prefix.omitted<<" "<<s.low<<" "<<s.worst<<"\n";
        }
        for(int i=0;i<16;++i)s.observe(Baseline::signal(m,cal[i]),16+i);
        const bool ok=s.high-s.low>2*Reserve;
        std::cout<<state<<" calibration "<<s.low<<" "<<s.high<<" "<<s.worst<<" "<<s.high-s.low
                 <<" "<<(ok?s.threshold():0)<<"\n";
    };
    if(std::string(argv[1])=="D") {
        auto src=transmitter(t,1400);
        auto base=initial(t,src,true);
        std::vector<Projection> hist;
        try {
            trainBranch(t,&hist,true);
            return 1;
        } catch(const std::invalid_argument& e) {
            check(std::string(e.what())=="branch projection budget","unexpected refusal");
        }
        int i=0;
        while(i<int(hist.size()) && hist[i].gap<=0)++i;
        check(i>0 && i<int(hist.size()) && hist[i-1].isolatedOffset==-2 &&
              hist[i].isolatedOffset==-3,"expected adjacent states");
        for(int j:{i-1,i}) {
            Model m;m.dendrite=true;
            check(hist[j].site==base.start.site,"relocated");
            auto& b=m.b;
            b=layout(base,src,hist[j].position);
            std::cout<<j+1<<" settings "<<hist[j].isolatedOffset<<" "<<b.site<<" "<<b.length<<" "
                     <<b.contacts<<" "<<b.resistance<<" "<<b.sharedResistance<<" "<<b.middle<<" "<<b.distal<<"\n";
            show(j+1,m);
        }
    } else {
        check(std::string(argv[1])=="A","variant");
        Model m;
        auto starts=stem(t,m.a).rise;
        for(int j=0;j<4;++j)m.a.delays[j]=40+starts[3]-starts[j];
        auto fitted=Baseline::structuralA(t,false);
        for(int j=0;j<4;++j)
            check(m.a.delays[j]+(j==1)==fitted.a.delays[j],"different correction");
        for(int i:{0,1}) {
            auto& q=i?fitted:m;
            std::cout<<i<<" settings";
            for(int n:q.a.delays)std::cout<<" "<<n;
            std::cout<<"\n";
            show(i,q);
        }
    }
}

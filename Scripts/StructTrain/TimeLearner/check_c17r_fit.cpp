// C17R. Only the target enters the learner. Verify the resulting proposal
// with the seven training controls and 16 calibration negatives.
#include "PacketSelective.h"
#include <iostream>
#include <iomanip>
#include <string>
using namespace NMSDK::TimeLearner::ShortPacket;
Packet input() {
    Packet q{};
    for(int& i:q)check(bool(std::cin>>i),"missing tick");
    check(valid(q),"invalid packet");
    return q;
}
int main(int argc,char** argv) {
    std::cout<<std::setprecision(17);
    try {
        check(argc==2,"D-tip, A-joint or A-coupled");
        const std::string mode(argv[1]);
        check(mode=="D-tip" || mode=="A-joint" || mode=="A-coupled","mode");
        auto t=input();
        const auto f=mode=="D-tip" ? Selective::protectedBranch(t) : Selective::joint(t,mode=="A-coupled");
        const auto& m=f.proposal.model;
        const auto& b=m.b;
        Separation s=f.proposal.quality.final;
        std::cout<<"training "<<s.low<<" "<<s.high<<" "<<s.worst<<"\n";
        const auto& base=f.proposal.quality;
        std::cout<<"search "<<base.initial.low<<" "<<base.initial.high<<" "<<base.proposals<<" "<<m.acceptedEdits<<"\n";
        if(m.dendrite) {
            std::cout<<"step "<<f.fallbackStep<<"\noffset "<<b.isolatedOffset<<"\n";
            std::cout<<"settings 1 "<<b.site<<" "<<b.length<<" "<<b.extension<<" "<<b.contacts<<" "
                     <<b.resistance<<" "<<b.sharedResistance<<" "<<b.middle<<" "<<b.distal<<"\n";
        } else {
            auto starts=stem(t,m.a).rise;
            std::cout<<"settings 0";
            for(int i=0;i<4;i++){
                const int shift=m.a.delays[i]+starts[i]-starts[3]-40;
                check(!shift || ((i==1 || i==2) && std::abs(shift)==1),"unexpected edit");
                std::cout<<" "<<m.a.delays[i];
            }
            for(double x:m.resistance)std::cout<<" "<<x;
            std::cout<<"\n";
        }
        check(s.high-s.low>2*Reserve,"training gap");
        for(int i=0;i<16;++i)s.observe(Baseline::signal(m,input()),16+i);
        const double level=s.threshold();
        std::cout<<"accepted "<<level<<"\n";
    }catch(const std::invalid_argument& e) {
        std::cout<<"refused "<<e.what()<<"\n";
        return 2;
    }
}

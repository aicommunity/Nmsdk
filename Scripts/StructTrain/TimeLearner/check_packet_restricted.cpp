// Training forecast and instrumented equation check for D323 / A264.
// Only the target enters fitting. Input also includes 16 calibration foils.
#include "PacketRestricted.h"
#include <iostream>
#include <iomanip>
#include <string>
using namespace NMSDK::TimeLearner::ShortPacket;
namespace R=Restricted;
Packet input() {
    Packet q{};
    for(int& k:q)check(bool(std::cin>>k),"missing stimulus");
    check(valid(q),"bad stimulus");return q;
}
void show(Packet p){for(int k:p)std::cout<<" "<<k;}
int main(int argc,char** argv){
    std::cout<<std::setprecision(17);
    try {
        check(argc==2,"mode");
        std::string mode(argv[1]);
        check(mode=="D-R" || mode=="A-if","variant");
        const auto t=input();
        bool axon=mode=="A-if";
        auto fit=axon?R::conditional(t):R::resistive(t);
        const auto& m=fit.model;
        auto& s=fit.quality;
        std::cout<<"training "<<s.final.low<<" "<<s.final.high<<" "<<s.final.worst<<"\n";
        std::cout<<"search "<<s.initial.low<<" "<<s.initial.high<<" "<<s.proposals<<" "<<m.acceptedEdits<<"\n";
        if(axon) {
            std::cout<<"settings 0";show(m.a.delays);
            for(double r:m.resistance)std::cout<<" "<<r;
            std::cout<<"\nstem "<<m.a.gain<<" "<<m.a.turnOn<<"\ncollision "<<fit.collision<<"\n";
            int index=0;
            for(auto q:stabilityPanel(t)){
                std::cout<<"row"<<index++;show(q);
                auto x=stem(q,Axon{});
                show(x.rise);show(x.fall);show(stem(q,m.a).rise);
                std::cout<<"\n";
            }
        }else{
            const auto& b=m.b;
            std::cout<<"settings 1 "<<b.site<<" "<<b.length<<" "<<b.extension<<" "<<b.contacts<<" "
                     <<b.resistance<<" "<<b.sharedResistance<<" "<<b.middle<<" "<<b.distal<<"\n";
        }
        check(s.final.high-s.final.low>2*Reserve,"training gap");
        Separation cal=s.final;
        for(int i=1;i<=16;++i)cal.observe(Baseline::signal(m,input()),i+7);
        std::cout<<"calibration "<<cal.low<<" "<<cal.high<<"\n";
        const double level=cal.threshold();
        std::cout<<"accepted "<<level<<"\n";
    }catch(const std::invalid_argument& e){
        std::cout<<"refused "<<e.what()<<"\n";return 2;
    }
}

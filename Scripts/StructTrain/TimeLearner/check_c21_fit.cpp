// Entry-point check. Only the target is read before the fit.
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
    check(argc==2,"D-pair, D-early, D-restore, A-edges or A-route");
    auto t=input();
    Baseline::Proposal fit;
    std::string mode(argv[1]);
    if(mode=="D-pair" || mode=="D-early" || mode=="D-restore") {
        const auto policy=mode=="D-pair" ? Coupling::Saturated : Coupling::Early;
        auto f=Selective::coupledBranch(t,policy,mode=="D-restore");
        fit=f.proposal;
        auto& b=fit.model.b;
        std::cout<<"settings 1 "<<b.site<<" "<<b.length<<" "<<b.extension<<" "<<b.contacts<<" "
                 <<b.resistance<<" "<<b.sharedResistance<<" "<<b.middle<<" "<<b.distal<<"\n";
        std::cout<<"branch "<<f.fallbackStep<<" "<<b.paired<<" "<<b.isolatedOffset<<" "<<b.amplitudeError<<"\n";
    } else {
        check(mode=="A-edges" || mode=="A-route","mode");
        auto f=mode=="A-route" ? Selective::routedStem(t) : Selective::coupledStem(t);
        fit={f.model,f.quality};
        auto& a=f.model.a;
        std::cout<<"settings 0";
        for(int i:a.delays)std::cout<<" "<<i;
        for(double r:f.model.resistance)std::cout<<" "<<r;
        std::cout<<"\nstem "<<a.gain<<" "<<a.turnOn<<"\ncollision "<<f.collision;
        for(int i:f.original)std::cout<<" "<<i;
        for(int i:f.competing)std::cout<<" "<<i;
        std::cout<<"\n";
    }
    const auto& base=fit.quality;
    Separation q=base.final;
    std::cout<<"search "<<base.initial.low<<" "<<base.initial.high<<" "<<base.proposals<<" "<<fit.model.acceptedEdits<<"\n";
    std::cout<<"training "<<q.low<<" "<<q.high<<" "<<q.worst<<"\n";
    check(q.high-q.low>2*Reserve,"training gap");
    for(int i=0;i<16;++i)q.observe(Baseline::signal(fit.model,input()),i+8);
    check(q.high>q.low,"calibration gap");
    std::cout<<"accepted "<<(q.high+q.low)/2<<"\n";
    } catch(const std::invalid_argument& e) {
        std::cout<<"refused "<<e.what()<<"\n";
        return 2;
    }
}

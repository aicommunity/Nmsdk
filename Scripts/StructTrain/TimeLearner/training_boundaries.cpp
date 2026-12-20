// D339/A279. Two fixed controls. Training only. No calibration or recognition.
#include "PacketSelective.h"
#include <iostream>
#include <iomanip>
#include <string>
using namespace NMSDK::TimeLearner::ShortPacket;
void report(const char* variant,const Separation& s){
    std::cout<<variant<<" "<<s.high-s.low<<" "<<s.worst<<" "<<s.high<<" "<<s.low<<"\n";
}
void branch(Packet t){
    auto f=Selective::coupledBranch(t,Coupling::Early,true);
    auto m=f.proposal.model;
    report("D-restore",f.proposal.quality.final);
    auto &b=m.b;
    std::cout<<"contacts "<<b.site<<" "<<b.length<<" "<<b.extension<<" "<<b.contacts<<" "<<b.isolatedOffset<<"\n";
    b.resistance=b.sharedResistance=86000000;
    b.middle=b.distal=1.;
    report("D-fixed",Baseline::measure(m,t,Samples));
}
void axon(Packet t){
    auto f=Selective::joint(t);
    report("A-joint",f.proposal.quality.final);
    Packet p{},q{};
    int index=Restricted::collision(t,p,q);
    std::cout<<"condition "<<index<<" "<<f.proposal.model.acceptedEdits<<"\n";
    if(!index)return;
    const auto a=Selective::routedStem(t);
    report("A-route",a.quality.final);
    std::cout<<"stem "<<a.model.a.gain<<" "<<a.model.a.turnOn<<"\n";
}
int main(int argc,char** argv){
    check(argc==2 && (std::string(argv[1])=="A" || std::string(argv[1])=="D"),"method");
    std::cout<<std::setprecision(17);
    Packet t;
    while(std::cin>>t[0]>>t[1]>>t[2]>>t[3]){
        check(valid(t),"packet");
        std::cout<<"target "<<t[1]<<" "<<t[2]<<"\n";
        try{
            if(argv[1][0]=='D')branch(t);else axon(t);
        }catch(const std::invalid_argument& e){
            std::cout<<"refused "<<e.what()<<"\n";
        }
    }
}

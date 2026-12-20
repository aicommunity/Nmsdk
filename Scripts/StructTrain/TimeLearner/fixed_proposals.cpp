// D368/A298. Rebuild only the six pre-existing training proposals, using
// the current library routines with their original entry point arguments.
// Read no calibration or recognition stimuli; keep all rejection outcomes.
#include "PacketSelective.h"
#include <iostream>
#include <iomanip>
#include <string>
using namespace NMSDK::TimeLearner::ShortPacket;
void proposal(Packet t,bool axon,int family) {
    Baseline::Proposal f;
    auto& m=f.model;
    if(family) {
        f=Baseline::fit(t,axon,family);
    } else if(axon) {
        m.a=trainAxon(t,true);
        f.quality=refineAxon(t,m.a);
    } else {
        m.dendrite=true;
        m.b=trainBranch(t,nullptr,true);
        PrefixFit prefix;
        f.quality=refineBranch(t,m.b,&prefix);
    }
    const auto& s=f.quality;
    const auto& b=m.b;
    std::cout<<"values "<<s.initial.low<<" "<<s.initial.high<<" "<<s.final.low<<" "<<s.final.high
             <<" "<<s.final.worst<<" "<<s.proposals<<" "<<m.acceptedEdits;
    if(axon){
        for(int x:m.a.delays)std::cout<<" "<<x;
        for(double r:m.resistance)std::cout<<" "<<r;
        std::cout<<" "<<m.a.gain<<" "<<m.a.turnOn;
    }else{
        std::cout<<" "<<b.site<<" "<<b.length<<" "<<b.extension<<" "<<b.contacts
                 <<" "<<b.resistance<<" "<<b.sharedResistance<<" "<<b.middle<<" "<<b.distal;
    }
    std::cout<<"\n";
}
int main(){
    std::cout<<std::setprecision(17);
    std::string label;
    while(std::cin>>label){
        Packet t;
        for(int& i:t)check(bool(std::cin>>i),"target");
        check(valid(t),"packet");
        for(bool a:{false,true})for(int family:{1,2,0}){
            std::cout<<label<<" "<<(a?"A-":"D-")<<(family==1?"S":family?"RC":"full")<<" ";
            try{proposal(t,a,family);}
            catch(const std::invalid_argument& e){std::cout<<"error "<<e.what()<<"\n";}
        }
    }
}

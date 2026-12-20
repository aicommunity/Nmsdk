// D353. Reconstruct the existing training path only. No test inputs.
#include "PacketSelective.h"
#include <iostream>
#include <iomanip>
using namespace NMSDK::TimeLearner::ShortPacket;
int main() {
    Packet t;
    for(int& i:t)check(bool(std::cin>>i),"ticks");
    const auto src=transmitter(t,1400);
    const auto b=initial(t,src,true);
    auto p=stabilityPanel(t);
    std::cout<<std::setprecision(17);
    std::cout<<"design "<<b.anchor<<" "<<b.start.site<<" "<<b.start.length<<" "<<b.start.contacts
             <<" "<<b.start.extension<<" "<<b.corrected<<"\n";
    std::vector<Projection> hist;
    try{trainBranch(t,&hist,true,Coupling::Early);check(false,"missing refusal");}
    catch(const ProjectionBudget&){}
    for(size_t i=0;i<hist.size();i++){
        const auto& v=hist[i];
        std::cout<<"step "<<i+1<<" "<<v.site<<" "<<v.limitingPanel<<" "
                 <<v.peakTick<<" "<<v.limitingTick<<" "<<v.projectedTick<<" "
                 <<v.isolatedOffset<<" "<<v.gap<<" "<<v.thirdGap;
        for(double x:v.position)std::cout<<" "<<x;
        for(double x:v.step)std::cout<<" "<<x;
        std::cout<<"\n";
    }
    int step=0;
    try{Selective::recoverState(t,hist,step);check(false,"unexpected recovery");}
    catch(const ProjectionBudget&){}
    const auto f=Baseline::fit(t,false,1);
    auto g=Restricted::gaps(f.model.b,p);
    std::cout<<"structural";
    for(double x:g)std::cout<<" "<<x;
    std::cout<<"\n";
}

// Re-read training geometry. No recognition rows or parameter search.
#include "PacketSelective.h"
#include <iostream>
#include <iomanip>
using namespace NMSDK::TimeLearner::ShortPacket;
int main() {
    Packet t;
    for(int& i:t)check(bool(std::cin>>i),"ticks");
    const auto src=transmitter(t,1400);
    const auto b=initial(t,src,true);
    const auto p=stabilityPanel(t);
    std::cout<<std::setprecision(17);
    std::cout<<"design "<<b.anchor<<" "<<b.start.site<<" "<<b.start.length<<" "<<b.start.contacts
             <<" "<<b.start.extension<<" "<<b.corrected<<"\n";
    for(bool coupled:{false,true}){
        std::vector<Projection> hist;
        try {trainBranch(t,&hist,true,coupled?Coupling::Saturated:Coupling::Off);check(false,"missing refusal");}
        catch(const ProjectionBudget&) {}
        check(hist.size()==14,"steps");
        for(size_t i=0;i<hist.size();i++){
            const auto& v=hist[i];
            auto plan=b;
            if(v.site!=b.start.site){
                plan.start.site=v.site;
                matchAmplitude(plan.start,src,b.anchor,b.reference);
            }
            auto q=layout(plan,src,v.position);
            auto y=response(q,src,true);
            auto gaps=Restricted::gaps(q,p);
            std::cout<<"step "<<coupled<<" "<<i+1<<" "<<v.site<<" "<<q.length<<" "<<v.limitingPanel<<" "
                     <<v.peakTick<<" "<<v.limitingTick<<" "<<localMaximum(y,b.anchor)-b.anchor<<" "<<v.gap;
            for(double x:v.position)std::cout<<" "<<x;
            for(double x:gaps)std::cout<<" "<<x;
            std::cout<<"\n";
        }
    }
}
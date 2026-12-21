// D381. Isolated three-input alignment is an auxiliary measurement only.
#include "PacketSelective.h"
#include <iostream>
#include <iomanip>
using namespace NMSDK::TimeLearner::ShortPacket;
int main(){
    std::cout<<std::setprecision(17);
    Packet t;
    for(int& i:t)check(bool(std::cin>>i),"ticks");
    check(valid(t),"target");
    std::vector<Projection> history;
    try{
        const auto d=initial(t,transmitter(t,1400),true);
        auto p=t;p[3]=1401;
        auto y=response(d.start,transmitter(p,1400),true);
        auto k=localMaximum(y,d.anchor);
        std::cout<<"design "<<d.anchor<<" "<<d.start.site<<" "<<d.start.length<<" "
                 <<d.start.contacts<<" "<<d.start.resistance<<" "<<k<<" "<<y[k]-d.reference<<"\n";
        check(std::abs(k-d.anchor)<=2&&std::abs(y[k]-d.reference)<=1e-5,"prefix mismatch");
        auto b=trainBranch(t,&history,true);
        Baseline::Model m;m.b=b;m.dendrite=true;
        const auto s=Baseline::measure(m,t,Samples);
        std::cout<<"full panel "<<s.high-s.low<<" "<<s.worst<<" "<<b.isolatedOffset<<" "<<b.amplitudeError<<"\n";
        check(s.high-s.low>2*Reserve && std::abs(b.isolatedOffset)<=2,"separation or timing");
    }catch(const std::invalid_argument& e){
        std::cout<<"refused "<<e.what()<<"\n";
    }
    for(const auto& v:history)
        std::cout<<"step "<<v.site<<" "<<v.isolatedOffset<<" "<<v.limitingPanel<<" "<<v.gap<<"\n";
}

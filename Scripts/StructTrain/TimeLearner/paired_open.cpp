// D383/A310. A single fixed construction for two open training targets.
#include <iostream>
#include <iomanip>
#include "PacketSelective.h"
using namespace NMSDK::TimeLearner::ShortPacket;
Packet readPacket(){
    Packet p;
    for(int& i:p)check(bool(std::cin>>i),"ticks");
    check(valid(p),"invalid");
    return p;
}
int main(){
    std::cout<<std::setprecision(17);
    std::string name;
    while(std::cin>>name){
        auto t=readPacket();
        auto g=middlePair(t);
        check(valid(g),"guard");
        std::array<Packet,16> calib;
        for(auto& c:calib)c=readPacket();
        std::cout<<name<<"\n";
        Packet ref{},hit{};
        auto index=Restricted::collision(t,ref,hit);
        auto fg=stem(g,Axon{}).rise;
        std::cout<<"axon "<<index<<" "<<(fg==ref);
        for(int x:ref)std::cout<<" "<<x;
        for(int x:fg)std::cout<<" "<<x;
        std::cout<<"\n";
        try{
            Branch start;
            start.site=1;
            const auto y=response(start,transmitter(t,1400),true);
            const int a=peak(y,520),r=peak(y,t[2],520);
            auto b=balanceInnerContacts(t,a,r,y[r]);
            std::cout<<"geometry "<<b.site<<" "<<b.length<<" "<<b.contacts<<" "<<b.resistance<<" "
                     <<b.sharedResistance<<" "<<b.middle<<" "<<b.distal<<" "<<b.isolatedOffset
                     <<" "<<b.amplitudeError<<"\n";
            auto quality=refineBranch(t,b);
            auto s=quality.final;
            auto v=response(b,transmitter(g,Samples));
            auto z=prefixFit(t,b);
            std::cout<<"trained "<<s.high-s.low<<" "<<s.worst<<" "<<s.high-v[peak(v)]<<" "
                     <<s.high-z.omitted<<" "<<s.threshold()<<"\n";
            check(s.threshold()>v[peak(v)]+Reserve,"middle pair");
            for(int i=0;i<16;++i)s.observe(response(b,transmitter(calib[i],Samples)),16+i);
            auto level=s.threshold();
            std::cout<<"calibrated "<<level<<" "<<level-v[peak(v)]<<"\n";
        }catch(const std::invalid_argument& e){
            std::cout<<"refused "<<e.what()<<"\n";
        }
    }
}

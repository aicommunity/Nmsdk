// A273. Compare fixed relay lengths, directed edits and conditional stem tuning.
// Only the target enters these mechanisms, never the recognition set.
#include "PacketSelective.h"
#include <iostream>
#include <iomanip>
using namespace NMSDK::TimeLearner::ShortPacket;
void show(const char* variant,Packet t,Baseline::Model m) {
    auto s=Baseline::measure(m,t,Samples);
    std::cout<<variant<<" "<<s.high-s.low<<" "<<s.worst<<" "<<Stability::margin(s)
             <<" "<<m.a.gain<<" "<<m.a.turnOn;
    for(int d:m.a.delays)std::cout<<" "<<d;
    std::cout<<"\n";
}
int main() {
    std::cout<<std::setprecision(17);
    Packet t;
    while(std::cin>>t[0]>>t[1]>>t[2]>>t[3]) {
        Packet goal{},other{};
        int twin=Restricted::collision(t,goal,other);
        std::cout<<"target "<<t[1]<<" "<<t[2]<<" "<<twin<<"\n";
        auto sync=Selective::synchronous(t).proposal.model;
        auto joint=Selective::joint(t).proposal.model;
        auto edges=Selective::coupledStem(t).model;
        auto before=edges;
        auto onset=stem(t,edges.a).rise;
        for(int i=0;i<4;i++)before.a.delays[i]=40+onset[3]-onset[i];
        show("sync",t,sync);
        show("joint",t,joint);
        show("edges-synchronous",t,before);
        show("edges",t,edges);
        show("conditional",t,twin ? edges : joint);
    }
}
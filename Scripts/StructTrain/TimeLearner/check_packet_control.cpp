// Read an open development panel. Does not read the axon test of a new task.
#include "PacketStability.h"
#include <iostream>
#include <iomanip>
#include <string>
using namespace NMSDK::TimeLearner::ShortPacket;
int main(int argc,char** argv){
    if(argc!=2)return 1;
    const bool dendrite=std::string(argv[1])=="D";
    Packet t;
    for(int& k:t)if(!(std::cin>>k))return 2;
    auto b=Branch{};
    auto a=Axon{};
    Stability r;
    if(dendrite) {
        b=trainBranch(t,nullptr,true);
        r=refineBranch(t,b);
    } else {
        a=trainAxon(t,true);
        r=refineAxon(t,a);
    }
    std::cout<<std::setprecision(17)<<r.final.low<<" "<<r.final.high<<"\n";
    Packet u;
    while(std::cin>>u[0]>>u[1]>>u[2]>>u[3]){
        check(valid(u),"invalid stimulus");
        const auto v=dendrite?response(b,transmitter(u,Samples)):soma(stem(u,a).rise,a.delays);
        std::cout<<v[peak(v,0,520)]<<" "<<v[peak(v,520)]<<"\n";
    }
}

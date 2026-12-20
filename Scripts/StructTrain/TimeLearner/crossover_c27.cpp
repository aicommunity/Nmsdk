// D382 and A309. Swap only the second pulse of C23 and C27.
#include "PacketSelective.h"
#include <iostream>
#include <iomanip>
#include <string>
using namespace NMSDK::TimeLearner::ShortPacket;
int main(){
    std::cout<<std::setprecision(17);
    std::string label;
    while(std::cin>>label){
        Packet t;
        for(int& i:t)check(bool(std::cin>>i),"ticks");
        check(valid(t),"target");
        std::cout<<label<<" "<<t[1]<<" "<<t[2]<<"\n";
        const auto raw=Selective::synchronous(t).proposal;
        const auto a=Baseline::fit(t,true,1);
        const auto& s=a.quality.final;
        std::cout<<"axon "<<raw.quality.final.high-raw.quality.final.low<<" "<<s.high-s.low<<" "<<s.worst;
        for(int x:a.model.a.delays)std::cout<<" "<<x;
        for(int i=0;i<4;i++)std::cout<<" "<<a.model.a.delays[i]-raw.model.a.delays[i];
        std::cout<<"\n";
        std::vector<Projection> history;
        try{
            auto b=trainBranch(t,&history,true);
            PrefixFit prefix;
            auto r=refineBranch(t,b,&prefix);
            std::cout<<"branch "<<history.size()<<" "<<b.site<<" "<<b.length<<" "<<b.contacts<<" "
                     <<b.isolatedOffset<<" "<<r.final.worst<<" "<<r.final.high-r.final.low<<"\n";
        }catch(const std::invalid_argument& e){
            std::cout<<"refused "<<history.size()<<" "<<e.what()<<"\n";
        }
    }
}

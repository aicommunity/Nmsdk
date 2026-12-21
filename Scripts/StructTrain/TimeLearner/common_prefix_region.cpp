// A363. Necessary restrictions for two *specified* switching histories.
// No enumeration of alternative durations, thresholds, or stem gains.
#include "PacketStability.h"
#include <iostream>
#include <iomanip>
using namespace NMSDK::TimeLearner::ShortPacket;
StemRegion box() {return {{1.6,.016},{2.4,.016},{2.4,.024},{1.6,.024}};}
void report(const std::string& tag,const StemRegion& region) {
    std::cout<<tag<<" "<<region.size();
    for(auto z:region)std::cout<<" "<<z.gain<<" "<<z.threshold;
    std::cout<<"\n";
}
int main(){
    std::cout<<std::setprecision(17);
    std::array<Axon,2> stems{};
    std::array<Packet,2> targets{};
    StemRegion joint=box();
    for(int i=0;i<2;++i) {
        auto& t=targets[i];
        auto& a=stems[i];
        for(auto& k:t)check(bool(std::cin>>k),"target");
        check(bool(std::cin>>a.gain>>a.turnOn),"settings");
        StemRegion single=box();
        const auto panel=stabilityPanel(t);
        int j=0;
        for(auto& row:panel){
            const auto v=stem(row,a);
            preservePrefix(single,row,v,v.rise[2]);
            check(single.size()>=3 && stemSlack(single,{a.gain,a.turnOn})>0,"source not interior");
            if(!joint.empty()) {
                preservePrefix(joint,row,v,v.rise[2]);
                if(joint.empty())std::cout<<"empty "<<i<<" "<<j<<"\n";
            }
            ++j;
        }
        report("task"+std::to_string(i),single);
    }
    report("joint",joint);
    if(!joint.empty()) {
        StemSetting c{};
        for(auto z:joint){c.gain+=z.gain/joint.size();c.threshold+=z.threshold/joint.size();}
        auto z=robustStemCenter(joint,c);
        check(stemSlack(joint,z)>0,"no interior");
        std::cout<<"common "<<z.gain<<" "<<z.threshold<<"\n";
        for(int i=0;i<2;++i) {
            Axon a;
            a.gain=z.gain;a.turnOn=z.threshold;
            int k=0;
            for(auto& row:stabilityPanel(targets[i])) {
                auto u=stem(row,stems[i]),v=stem(row,a);
                for(int j=0;j<3;++j)check(u.rise[j]==v.rise[j] && (j==2 || u.fall[j]==v.fall[j]),"prefix");
                if(u.rise[3]!=v.rise[3])++k;
            }
            std::cout<<"changed"<<i<<" "<<k<<"\n";
        }
    }
}

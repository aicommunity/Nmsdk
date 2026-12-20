// D361. A prespecified sequence of single changes between two known
// branches. Positive values mean that the target peak is higher.
#include "PacketBaselines.h"
#include <iostream>
#include <iomanip>
using namespace NMSDK::TimeLearner::ShortPacket;
Packet readTicks() {
    Packet q{};
    for(int& v:q)check(bool(std::cin>>v),"missing ticks");
    check(valid(q),"bad pattern");
    return q;
}
int main() {
    const auto t=readTicks(),error=readTicks(),supplement=readTicks();
    Baseline::Model m;
    m.dendrite=true;
    auto& b=m.b;
    auto readBranch=[&](){
        Branch p;
        std::cin>>p.site>>p.length>>p.contacts>>p.resistance>>p.sharedResistance>>p.middle>>p.distal;
        check(bool(std::cin),"branch");
        return p;
    };
    b=readBranch();
    const auto pair=readBranch();
    check(b.contacts==2 && pair.contacts==1 && b.resistance==pair.resistance &&
          b.resistance==b.sharedResistance && b.resistance==86000000,"contacts");
    std::cout<<std::setprecision(17);
    auto inspect=[&](const char* label){
        const auto s=Baseline::measure(m,t,Samples);
        std::cout<<label<<" "<<s.high-s.low<<" "<<s.worst<<" "<<s.high;
        for(auto f:{error,supplement}){
            const auto y=Baseline::signal(m,f);
            const int tick=peak(y);
            std::cout<<" "<<s.high-y[tick]<<" "<<tick;
        }
        std::cout<<"\n";
    };
    inspect("scale");
    b.middle=b.distal=1;inspect("nominal");
    b.contacts=pair.contacts;inspect("one_contact");
    b.site=pair.site;b.length=pair.length;inspect("pair_sites");
    b.sharedResistance=pair.sharedResistance;inspect("pair_resistance");
    b=pair;inspect("pair");
}

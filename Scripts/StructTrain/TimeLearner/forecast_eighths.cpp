// Mode 21. Training and threshold forecast on the calibration panel only.
#include "PacketTransfer.h"
#include <iostream>
#include <iomanip>
using namespace NMSDK::TimeLearner::ShortPacket;
Packet readInput() {
    Packet t;
    for(int& i:t)check(bool(std::cin>>i),"ticks");
    check(valid(t),"input");
    return t;
}
int main() {
    const auto t=readInput();
    Transfer::CloseFit f;
    try { f=Transfer::closeStructural(t); }
    catch (const std::invalid_argument& e) {
        std::cout<<"refused "<<e.what()<<"\n";
        return 0;
    }
    const auto& q=f.layout;
    auto s=f.quality.final;
    std::cout<<std::setprecision(17)
             <<"placement "<<q.length<<" "<<q.site<<" "<<q.tip<<" "<<q.mid<<"\n"
             <<"estimates "<<f.tip<<" "<<f.middle<<"\n"
             <<"steps "<<f.quality.proposals<<"\n"
             <<"initial "<<f.quality.initial.high-f.quality.initial.low<<"\n"
             <<"training "<<s.low<<" "<<s.high<<" "<<s.worst<<"\n";
    if(s.high-s.low<=2*Reserve)return 0;
    for(int i=0;i<16;++i)s.observe(q.signal(readInput()),i+16);
    std::cout<<"calibration "<<s.low<<" "<<s.high<<" "<<s.worst<<"\n";
    if(s.high-s.low>2*Reserve)std::cout<<"accepted "<<s.threshold()<<"\n";
}

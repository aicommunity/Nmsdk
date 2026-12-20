// No calls to the restricted optimiser. Evaluate a frozen receiver using
// segment equations, and for A use the starts observed in NeuroModeler.
#include "AutonomousShortPacket.h"
#include <iostream>
#include <iomanip>
#include <string>
using namespace NMSDK::TimeLearner::ShortPacket;
int main() {
    std::string mode;
    double threshold=0;
    std::cin>>mode>>threshold;
    check((mode=="D" || mode=="A") && threshold>0 && threshold<1,"model");
    Branch b;
    Axon a;
    if(mode=="A"){
        for(auto& d:a.delays)std::cin>>d;
        std::cin>>a.gain>>a.turnOn;
    }else{
        std::cin>>b.site>>b.length>>b.contacts>>b.resistance>>b.sharedResistance;
        check(b.site>=2 && b.length>b.site && b.length<=512 && !b.extension,"shared branch");
    }
    std::cout<<std::setprecision(17);
    for(int i=0;i<33;++i) {
        Packet q{};
        for(auto& j:q)check(bool(std::cin>>j),"input");
        check(valid(q),"invalid packet");
        Curve y;
        if(mode=="A"){
            Packet starts{};
            for(auto& j:starts)check(bool(std::cin>>j),"common output");
            Packet ends{};
            for(auto& j:ends)check(bool(std::cin>>j),"common falls");
            auto series=stem(q,a);
            check(series.rise==starts && series.fall==ends,"measured transitions mismatch");
            y=soma(starts,a.delays);
        }else y=response(b,transmitter(q,Samples));
        const auto first=std::find_if(y.begin(),y.end(),[&](double v){return v>=threshold;});
        std::cout<<(first==y.end()?-1:int(first-y.begin()))<<" "<<y[peak(y)]<<"\n";
    }
}

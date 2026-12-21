// A362. Keep both parameters of the active segment fixed across targets.
// Do not change any gain, contact resistance or segment threshold.
#include "PacketStability.h"
#include <iostream>
#include <iomanip>
using namespace NMSDK::TimeLearner::ShortPacket;
int main() {
    Packet t;
    Axon a;
    check(bool(std::cin>>a.gain>>a.turnOn),"stem");
    for(int& i:t)check(bool(std::cin>>i),"target");
    const auto p=stabilityPanel(t);
    const auto starts=stem(t,a).rise;
    std::cout<<std::setprecision(17);
    for(int n:starts)std::cout<<n<<' ';
    std::cout<<"\n";
    for(int i=1;i<8;++i) {
        if(stem(p[i],a).rise==starts) {
            std::cout<<"collision "<<i<<"\n";
            return 0;
        }
    }
    for(int i=0;i<4;++i)a.delays[i]=40+starts[3]-starts[i];
    try {
        auto fit=refineAxon(t,a);
        auto s=fit.final;
        std::cout<<"fitted "<<s.low<<' '<<s.high<<' '<<s.worst;
        for(int n:a.delays)std::cout<<' '<<n;
        std::cout<<"\n";
        for(int i=0;i<16;++i) {
            Packet q;
            for(int& j:q)check(bool(std::cin>>j),"calibration");
            check(valid(q),"invalid control");
            s.observe(soma(stem(q,a).rise,a.delays),i+8);
        }
        std::cout<<"checked "<<s.low<<' '<<s.high<<' '<<s.worst<<"\n";
        if(s.high-s.low>2*Reserve)std::cout<<"threshold "<<s.threshold()<<"\n";
    } catch (const std::invalid_argument& e) {
        std::cout<<"refused "<<e.what()<<"\n";
    }
}

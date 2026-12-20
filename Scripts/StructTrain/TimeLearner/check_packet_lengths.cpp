// Compare the single directed length correction to simple alignment.
// Only the target and the seven synthetic training foils enter this diagnostic.
#include "PacketBaselines.h"
#include <iostream>
#include <iomanip>
using namespace NMSDK::TimeLearner::ShortPacket;
namespace B=Baseline;
int main() {
    std::cout<<std::setprecision(17);
    for(Packet t : {Packet{20,62,394,520}, Packet{20,297,438,520}, Packet{20,382,466,520}}) {
        B::Model m;
        auto p=stem(t,m.a);
        for(int j=0;j<4;++j)m.a.delays[j]=40+p.rise[3]-p.rise[j];
        const auto initial=B::measure(m,t,Samples);
        auto show=[&](const B::Model& q, Separation s){
            for(auto n:q.a.delays)std::cout<<n<<" ";
            std::cout<<"gap "<<s.high-s.low<<" limiter "<<s.worst<<"\n";
        };
        std::cout<<t[1]<<" "<<t[2]<<" aligned ";show(m,initial);
        for(bool rc:{false,true}) {
            auto a=B::fit(t,true,rc?2:1);
            std::cout<<(rc?"A-RC ":"A-S ");show(a.model,a.quality.final);
        }
        auto a=trainAxon(t,true);
        auto r=refineAxon(t,a);
        m.a=a;
        std::cout<<"A-full "<<a.gain<<" "<<a.turnOn<<" ";show(m,r.final);
    }
}

// D329 and A270. Replay saved designs on training inputs. No search.
#include "PacketStability.h"
#include <iostream>
#include <iomanip>
#include <string>
using namespace NMSDK::TimeLearner::ShortPacket;
Packet input() {
    Packet q{};
    for(auto& k:q)check(bool(std::cin>>k),"missing stimulus");
    check(valid(q),"invalid stimulus");
    return q;
}
int main() {
    std::cout<<std::setprecision(17);
    std::string mode;
    while(std::cin>>mode) {
        const auto t=input();
        const auto p=stabilityPanel(t);
        Separation s;
        if(mode=="D") {
            Branch b;
            check(bool(std::cin>>b.site>>b.length>>b.contacts>>b.resistance>>b.sharedResistance
                        >>b.middle>>b.distal),"model");
            const auto src=transmitter(t,1400);
            Branch ref;
            ref.site=1;
            const auto y=response(ref,src,true);
            const int anchor=peak(y,t[3]);
            const auto solo=response(b,src,true);
            const int k=localMaximum(solo,anchor);
            for(int i=0;i<8;i++)s.observe(response(b,transmitter(p[i],Samples)),i);
            std::cout<<s.high<<" "<<s.low<<" "<<s.worst<<" "<<s.tick<<" "<<k-anchor<<" "
                     <<solo[k]-y[peak(y,t[2],t[3])];
            for(int i=0;i<16;++i)s.observe(response(b,transmitter(input(),Samples)),i+8);
            std::cout<<" "<<s.low<<" "<<s.worst<<"\n";
        } else {
            check(mode=="A","method");
            Axon a;
            for(auto& n:a.delays)check(bool(std::cin>>n) && n>0,"links");
            const auto goal=stem(t,a).rise;
            int collision=0;
            for(int i=0;i<8;++i) {
                const auto starts=stem(p[i],a).rise;
                if(i && starts==goal)++collision;
                s.observe(soma(starts,a.delays),i);
            }
            std::cout<<s.high<<" "<<s.low<<" "<<s.worst<<" "<<s.tick<<" "<<collision;
            for(int v:goal)std::cout<<" "<<v;
            std::cout<<"\n";
        }
    }
}

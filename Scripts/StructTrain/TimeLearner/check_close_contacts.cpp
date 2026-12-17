// Linux standalone regression. No access to calibration or validation panels.
#include "PacketStability.h"
#include <iostream>
#include <iomanip>
using namespace NMSDK::TimeLearner::ShortPacket;

int main() {
    std::cout<<std::setprecision(17);
    for(Packet t : {Packet{20,300,343,520}, Packet{20,354,398,520}}) {
        auto src=transmitter(t,1400);
        auto d=initial(t,src,true);
        const auto solo=response(d.start,src,true);
        int k=localMaximum(solo,d.anchor);
        check(d.corrected && std::abs(k-d.anchor)<=2 &&
              std::abs(solo[k]-d.reference)<1e-8,"isolated check");
        const auto p=panel(t);
        Separation raw;
        for(int i=0;i<7;++i)raw.observe(response(d.start,transmitter(p[i],Samples)),i);
        check(raw.low>=raw.high,"unexpected isolated separation");
        auto b=trainBranch(t,nullptr,true);
        auto branch=refineBranch(t,b);
        check(b.paired && std::abs(b.isolatedOffset)>2,"paired timing must remain visible");
        const auto original=stem(t,Axon{});
        auto a=trainAxon(t,true);
        auto axon=refineAxon(t,a);
        check(a.gain>=1.6 && a.gain<=2.4 && a.turnOn>=.016 && a.turnOn<=.024,"stem limits");
        auto goal=stem(t,a).rise;
        check(stem(p[2],a).rise[2]==goal[2]+1 && stem(p[4],a).rise[2]==goal[2]-1,
              "unresolved third onset");
        if(t[1]==300)check(original.rise==stem(p[4],Axon{}).rise,"baseline collision");
        std::cout<<"initial "<<t[1]<<" "<<d.anchor<<" "<<d.start.site<<" "<<k<<" "
                 <<solo[k]-d.reference<<" "<<raw.high-raw.low<<"\n";
        std::cout<<"paired "<<b.site<<" "<<b.length<<" "<<b.isolatedOffset<<" "
                 <<b.amplitudeError<<" "<<branch.final.high-branch.final.low<<"\n";
        std::cout<<"gain "<<a.gain<<" "<<axon.final.high-axon.final.low<<"\n";
        for(auto q:stabilityPanel(t)) {
            auto starts=stem(q,a).rise;
            auto voltage=soma(starts,a.delays);
            auto dendrite=response(b,transmitter(q,Samples));
            check((voltage[peak(voltage)]>a.threshold)==(q==t),"axon decision");
            check((dendrite[peak(dendrite)]>b.threshold)==(q==t),"branch decision");
            std::cout<<q[1]<<" "<<q[2];
            for(int j:starts)std::cout<<" "<<j;
            std::cout<<" "<<voltage[peak(voltage)]<<" "<<dendrite[peak(dendrite)]<<"\n";
        }
    }
}

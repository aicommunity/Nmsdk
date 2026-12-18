// Regression without access to any calibration or recognition task.
#include "PacketStability.h"
#include <iostream>
#include <iomanip>
using namespace NMSDK::TimeLearner::ShortPacket;

int main() {
    std::cout<<std::setprecision(17);
    Packet d{20,300,343,520};
    auto b=trainBranch(d,nullptr,true);
    auto s=refineBranch(d,b);
    check(b.paired && std::abs(b.isolatedOffset)<27 && Stability::margin(s.final)>=1.5545620108477e-6,
          "timing or separation regression");
    check(std::abs(b.isolatedOffset)>2,"unexpected isolated alignment");
    std::cout<<"D "<<b.isolatedOffset<<" "<<b.amplitudeError<<" "<<b.middle<<" "
             <<b.distal<<" "<<b.resistance<<" "<<Stability::margin(s.final)<<"\n";
    for(auto q:stabilityPanel(d)) {
        auto y=response(b,transmitter(q,Samples));
        check((y[peak(y)]>b.threshold)==(q==d),"dendritic decision");
        std::cout<<q[1]<<" "<<q[2]<<" "<<y[peak(y)]<<"\n";
    }

    Packet t{20,316,359,520};
    auto a=trainAxon(t,true);
    auto prior=a.delays;
    auto u=refineAxon(t,a);
    check(u.initial.worst==7 && u.initial.high<u.initial.low &&
          u.final.low<a.threshold && a.threshold<u.final.high,"joint margin");
    check(a.delays[1]==prior[1]+1 && a.delays[2]==prior[2]+1 &&
          a.delays[0]==prior[0] && a.delays[3]==prior[3] && u.proposals==1,"joint proposal");
    std::cout<<"A "<<a.gain<<" "<<u.initial.high-u.initial.low<<" "<<u.final.high-u.final.low<<"\n";
    for(auto q:stabilityPanel(t)){
        auto r=stem(q,a).rise;
        auto y=soma(r,a.delays);
        check((y[peak(y)]>a.threshold)==(q==t),"axonal decision");
        std::cout<<q[1]<<" "<<q[2];
        for(auto tick:r)std::cout<<" "<<tick;
        std::cout<<" "<<peak(y)<<" "<<y[peak(y)]<<"\n";
    }
}

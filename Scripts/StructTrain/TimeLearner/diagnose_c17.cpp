// C17. Attribute an existing training failure, without changing any fit.
// Separate the synchronous contribution of the four selected onsets
// from the effect of all the other arrivals on each path.
#include "PacketBaselines.h"
#include <iostream>
#include <iomanip>
using namespace NMSDK::TimeLearner::ShortPacket;
int main() {
    Packet t;
    for(int& i:t)check(bool(std::cin>>i),"target");
    check(valid(t),"invalid target");
    const auto model=Baseline::structuralA(t,false);
    const auto s=Baseline::measure(model,t,Samples);
    check(s.worst>0 && s.high<=s.low,"training foil required");
    const auto u=stabilityPanel(t)[s.worst];
    std::cout<<std::setprecision(17);
    const auto foil=soma(stem(u,model.a).rise,model.a.delays);
    const int f=peak(foil);
    for(Packet q:{t,u}) {
        const auto rise=stem(q,model.a).rise;
        auto y=soma(rise,model.a.delays);
        int k=peak(y,q==t?520:0);
        double total=0;
        Curve selected(Samples);
        std::cout<<(q==t?"target":"foil")<<" "<<q[1]<<" "<<q[2]<<" "<<k<<" "<<y[k]<<"\n";
        for(int j=0;j<4;++j) {
            Packet delays{},one{};
            delays.fill(model.a.delays[j]);
            one.fill(Samples+1);
            one[j]=rise[j];
            const auto part=soma(rise,delays);
            const auto alone=soma(one,delays);
            total+=part[k]/4;
            for(int i=0;i<Samples;++i)selected[i]+=alone[i]/4;
            std::cout<<j<<" "<<rise[j]<<" "<<rise[j]+delays[0]+40<<" "<<part[k]/4
                     <<" "<<alone[k]/4<<" "<<(part[k]-alone[k])/4;
            for(int tick:{s.tick,f})std::cout<<" "<<part[tick]/4<<" "<<alone[tick]/4;
            std::cout<<"\n";
        }
        check(std::abs(total-y[k])<1e-14,"path sum");
        const int h=peak(selected);
        std::cout<<"selected "<<h<<" "<<selected[h]<<" "<<selected[k]<<" "<<total-selected[k]<<"\n";
    }
    // A held-out training guard of D-full. This packet is excluded from
    // both the calibration and test split. No parameter updates here.
    const auto q=middlePair(t);
    check(valid(q) && q[1]-t[1]>20,"middle guard");
    auto b=trainBranch(t,nullptr,true);
    auto print=[&](const char* name) {
        auto y=response(b,transmitter(t,Samples));
        auto z=response(b,transmitter(q,Samples));
        std::cout<<name<<" "<<q[1]<<" "<<q[2]<<" "<<y[peak(y,520)]<<" "<<z[peak(z)]
                 <<" "<<peak(z)<<" "<<b.sharedResistance<<" "<<b.distal<<"\n";
    };
    print("strict");
    refineBranch(t,b);
    print("full");
}

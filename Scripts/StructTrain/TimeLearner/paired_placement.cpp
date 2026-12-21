// D441. Close-pair initial geometry followed by one signed structural estimate.
// Neither the estimated capacitances nor any recognition data are inputs.
#include "PacketTransfer.h"
#include <iostream>
#include <iomanip>
using namespace NMSDK::TimeLearner::ShortPacket;
Packet readPacket() {
    Packet q{};
    for(int& i:q)check(bool(std::cin>>i),"missing tick");
    check(valid(q),"invalid packet");
    return q;
}
int main() {
    std::cout<<std::setprecision(17);
    const auto t=readPacket();
    const int gap=t[2]-t[1];
    check(gap<=60,"outside close-pair case");
    Branch proximal;
    proximal.site=1;
    auto y=response(proximal,transmitter(t,1400),true);
    int anchor=peak(y,t[3]),third=peak(y,t[2],t[3]);
    check(third>t[2] && third+1<t[3] && y[third]>std::max(y[third-1],y[third+1]),
          "third reference");
    const double center=1+(anchor-third)/4.;
    const double span=std::sqrt(4*(20*center+413)+gap*gap/3.);
    Baseline::Proposal base;
    auto& b=base.model.b;
    base.model.dendrite=true;
    b.site=int(std::round(center-(span-gap)/8));
    b.length=int(std::round(center+(span+gap)/8));
    check(b.site>2 && b.length>b.site+2 && b.length<512 && b.contacts==1,"geometry");
    std::cout<<"geometry "<<anchor<<" "<<third<<" "<<b.site<<" "<<b.length<<"\n";
    auto& s=base.quality;
    s.initial=s.final=Baseline::measure(base.model,t,Samples);
    s.proposals=1;
    auto report=[](const char* name, Separation a) {
        std::cout<<name<<" "<<a.low<<" "<<a.high<<" "<<a.worst<<"\n";
    };
    report("initial",s.final);
    Transfer::Displacement q{{b.length,0},{b.site,0}};
    if(s.final.high-s.final.low<=2*Reserve) {
        if(!Transfer::singleShift(base)) {
            std::cout<<"refused singleShift\n";
            return 0;
        }
        try {
            auto f=Transfer::displace(t,base);
            q=f.layout;
            std::cout<<"estimate "<<f.tip<<" "<<f.middle<<"\n";
        } catch(const std::invalid_argument& e) {
            std::cout<<"refused "<<e.what()<<"\n";
            return 0;
        }
    }
    std::cout<<"placement "<<q.tip.quarters<<" "<<q.mid.quarters<<" "<<q.end()<<"\ncontacts";
    for(int j=1;j<=q.end();j++)for(int k=0;k<q.count(j);k++)std::cout<<" "<<j;
    std::cout<<"\n";
    const auto p=stabilityPanel(t);
    Separation a;
    for(int i=0;i<8;i++)a.observe(Transfer::displacedSignal(p[i],q).y,i);
    report("training",a);
    if(a.high-a.low<=2*Reserve)return 0;
    for(int i=0;i<16;++i)a.observe(Transfer::displacedSignal(readPacket(),q).y,i+8);
    report("checked",a);
    if(a.high-a.low>2*Reserve)std::cout<<"threshold "<<a.threshold()<<"\n";
}
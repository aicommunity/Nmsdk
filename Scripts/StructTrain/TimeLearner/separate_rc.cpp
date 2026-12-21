// D432. Two separate single substitutions. Neither value is fitted here.
#include "PacketSelective.h"
#include <iostream>
#include <iomanip>
using namespace NMSDK::TimeLearner::ShortPacket;
int main() {
    Branch b;
    b.contacts=2;
    int r[2];
    double s[2],threshold[2];
    std::cin>>b.site>>b.length>>b.resistance>>b.middle;
    for(int k=0;k<2;k++)std::cin>>r[k]>>s[k]>>threshold[k];
    std::array<Packet,17> train;
    for(auto& q:train)for(int& x:q)check(bool(std::cin>>x),"input");
    const auto t=train[0];
    const auto p=stabilityPanel(t);
    const auto g=middlePair(t);
    std::cout<<std::setprecision(17);
    for(int k=0;k<=3;k++) {
        b.sharedResistance=r[k==1 || k==2];
        b.distal=s[k==2 || k==3];
        auto signal=[&](Packet row){return response(b,transmitter(row,Samples));};
        Separation a;
        for(int i=0;i<8;i++)a.observe(signal(p[i]),i);
        auto guard=signal(g);
        std::cout<<k<<" target "<<a.high<<" pair "<<guard[peak(guard)]
                 <<" gap "<<a.high-guard[peak(guard)]<<" training "<<a.high-a.low<<" worst "<<a.worst;
        auto early=g,wide=g;
        --early[1]; --early[2]; --wide[1]; ++wide[2];
        check(valid(early)&&valid(wide),"contrasts");
        const auto x=signal(early),y=signal(wide);
        std::cout<<" early_gap "<<a.high-x[peak(x)]<<" wide_gap "<<a.high-y[peak(y)];
        if(a.high-a.low>2*Reserve) {
            for(int i=1;i<=16;i++)a.observe(signal(train[i]),i+7);
            std::cout<<" calibrated "<<a.high-a.low;
            if(k==2)a.observe(guard,24);
            if(a.high-a.low>2*Reserve) {
                auto h=a.threshold();
                if(k==0 || k==2)check(std::abs(h-threshold[k/2])<1.e-10,"level");
                auto j=std::find_if(guard.begin(),guard.end(),[&](double v){return v>=h;});
                std::cout<<" level "<<h<<" guard "<<(j==guard.end()?-1:int(j-guard.begin()));
                auto first=[&](const Curve& q){
                    auto j=std::find_if(q.begin(),q.end(),[&](double v){return v>=h;});
                    return j==q.end()?-1:int(j-q.begin());
                };
                std::cout<<" early "<<first(x)<<" wide "<<first(y);
            }
        }
        std::cout<<"\n";
    }
}

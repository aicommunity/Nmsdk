// D379 / A307. Trace the site selected by the existing program on C27.
#include "PacketSelective.h"
#include <iostream>
#include <iomanip>
using namespace NMSDK::TimeLearner::ShortPacket;
int main() {
    Packet t;
    for(int& i:t)check(bool(std::cin>>i),"ticks");
    check(valid(t),"target");
    std::cout<<std::setprecision(17);
    const auto src=transmitter(t,1400);
    Branch b;
    b.site=1;
    auto y=response(b,src,true);
    Packet refs{};
    std::cout<<"reference";
    for(int i=0;i<4;i++){
        refs[i]=peak(y,t[i],i<3?t[i+1]:int(y.size()));
        std::cout<<" "<<refs[i];
    }
    const int anchor=refs[3];
    std::cout<<" "<<y[refs[2]]<<"\n";
    auto sample=[&](const char* label){
        const auto v=response(b,src,true);
        const int narrow=peak(v,anchor-6,anchor+7);
        const int k=localMaximum(v,anchor);
        std::cout<<label<<" "<<b.site<<" "<<narrow<<" "<<k<<" "<<k-anchor<<" "<<v[k]<<"\n";
        return k;
    };
    b.site=1+(anchor-refs[2]+1)/4;
    int first=sample("initial");
    check(std::abs(first-anchor)>2,"first accepted");
    int dir=first>anchor?-1:1;
    b.site+=dir;
    int second=sample("neighbour");
    check(std::abs(second-anchor)>2,"second accepted");
    int slope=(second-first)*dir;
    check(slope>0,"slope");
    int from=b.site;
    b.site+=int(std::round(double(anchor-second)/slope));
    int k=sample("projected");
    if(std::abs(k-anchor)>2 && (k-anchor)*(second-anchor)<0){
        b.site=bracketedSite(from,second,b.site,k,anchor);
        k=sample("interpolated");
    }
    try{
        initial(t,src,true);
        check(false,"unexpected acceptance");
    }catch(const std::invalid_argument& e){
        check(std::string(e.what())=="middle peak outside timing tolerance","different failure");
    }
    if(std::abs(k-anchor)==3) {
        const auto v=response(b,src,true);
        b.contacts=int(std::floor(y[refs[2]]/v[k]));
        check(b.contacts==1||b.contacts==2,"contact count");
        try {
            matchAmplitude(b,src,anchor,y[refs[2]]);
            sample("matched");
            std::cout<<"contact "<<b.contacts<<" "<<b.resistance<<"\n";
        }catch(const std::invalid_argument& e){std::cout<<"failed "<<e.what()<<"\n";}
    }
    auto fit=Selective::joint(t,true).proposal;
    const auto& m=fit.model;
    const auto s=fit.quality.final;
    std::cout<<"limiter "<<s.worst<<" "<<s.high-s.low<<"\n";
    for(const auto& row:{t,stabilityPanel(t)[s.worst]}){
        const auto r=stem(row,m.a).rise;
        std::cout<<"axon";
        for(int i=0;i<4;i++)std::cout<<" "<<row[i]<<" "<<r[i]<<" "<<r[i]+m.a.delays[i];
        std::cout<<"\n";
    }
}

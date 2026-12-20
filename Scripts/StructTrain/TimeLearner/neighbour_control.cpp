// D371/A301: frozen contrasts. No parameter search, no new admissions.
#include "PacketSelective.h"
#include <iostream>
#include <iomanip>
#include <string>
using namespace NMSDK::TimeLearner::ShortPacket;
Packet readPacket() {
    Packet q{};
    for(int& i:q)check(bool(std::cin>>i),"tick");
    check(valid(q),"packet");
    return q;
}
Branch readBranch() {
    Branch p;
    std::cin>>p.site>>p.length>>p.contacts>>p.resistance>>p.sharedResistance>>p.middle>>p.distal;
    check(bool(std::cin),"branch");
    return p;
}
int main() {
    std::cout<<std::setprecision(17);
    std::string name;
    while(std::cin>>name){
        auto t=readPacket(),g=readPacket(),n=readPacket();
        check(g==middlePair(t)&&n[1]+1==g[1]&&n[2]+1==g[2],"neighbour");
        auto a=readBranch(),b=readBranch();
        check(a.site==b.site&&a.length==b.length&&a.contacts==b.contacts&&
              a.resistance==b.resistance&&a.middle==b.middle,"geometry");
        std::array<Packet,16> calib;
        for(auto& q:calib)q=readPacket();
        const auto early=stabilityPanel(t)[6];
        const auto guard=earlyMaximum(early,a);
        const auto origin=Selective::separatedBranch(t).proposal;
        const double initial=Stability::margin(origin.quality.initial);
        auto test=[&](const char* label,const Baseline::Model& m){
            auto s=Baseline::measure(m,t,Samples);
            auto earlier=Baseline::signal(m,n);
            std::cout<<name<<" "<<label<<" "<<s.high<<" "<<s.high-s.low<<" "<<s.worst;
            if(m.dendrite) {
                s.observe(Baseline::signal(m,guard),8);
                auto moved=earlyMaximum(early,m.b);
                if(guard!=moved)s.observe(Baseline::signal(m,moved),9);
                auto p=prefixFit(t,m.b);
                if(p.omitted>s.low){s.low=p.omitted;s.worst=11;}
            }
            s.observe(Baseline::signal(m,g),12);
            std::cout<<" "<<(m.dendrite?m.b.sharedResistance:0)<<" "<<initial<<" "<<Stability::margin(s);
            for(int i=0;i<16;++i)s.observe(Baseline::signal(m,calib[i]),16+i);
            std::cout<<" "<<s.high-s.low<<" "<<s.worst<<" "<<s.high-earlier[peak(earlier)]
                     <<" "<<earlier[peak(earlier)];
            if(!m.dendrite)for(int v:m.a.delays)std::cout<<" "<<v;
            std::cout<<"\n";
        };
        Baseline::Model m;
        m.dendrite=true;
        m.b=a;
        test("D-RC",m);
        m.b.sharedResistance=b.sharedResistance;
        test("R-only",m);
        // D372. Replicate the initial conductance proposal in protectMiddlePair.
        const auto original=origin.model.b;
        check(original.sharedResistance==a.sharedResistance&&original.site==a.site&&
              original.length==a.length&&original.contacts==a.contacts&&original.distal==a.distal&&
              original.middle==a.middle&&original.resistance==a.resistance,"initial branch");
        auto gap=[&](Branch q){
            auto u=response(q,transmitter(t,1400)),v=response(q,transmitter(g,1400));
            return u[peak(u,520)]-v[peak(v)];
        };
        m.b=a;
        const double separation=gap(a);
        m.b.sharedResistance=int(std::round(a.sharedResistance/1.001));
        const double rate=(gap(m.b)-separation)/.001;
        check(rate>0 && separation<=2*Reserve,"tip sensitivity");
        const auto& fit=origin.quality.final;
        double change=1.15*(fit.high-fit.low-separation)/rate;
        m.b.sharedResistance=std::max(int(std::ceil(86e6/3)),int(std::round(a.sharedResistance/(1+change))));
        test("D-tip-step",m);
        m.b=b;
        test("D-full",m);
        test("A-sync",Selective::synchronous(t).proposal.model);
        test("A-joint",Selective::joint(t).proposal.model);
    }
}

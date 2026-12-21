// D436. Two cable capacitances. Keep all resistances at nominal values.
// The only external training input is the target packet.
#include "PacketStability.h"
#include <iostream>
#include <string>
#include <iomanip>
using namespace NMSDK::TimeLearner::ShortPacket;
Packet readPacket() {
    Packet q{};
    for(int& i:q)check(bool(std::cin>>i),"missing tick");
    check(valid(q),"invalid packet");
    return q;
}
int main(int argc,char** argv) {
    const bool prediction=argc==2 && std::string(argv[1])=="forecast";
    check(argc==1 || prediction,"arguments");
    try {
    std::cout<<std::setprecision(17);
    auto t=readPacket();
    const int gap=t[2]-t[1];
    check(gap<=60,"outside close-pair case");
    const auto p=stabilityPanel(t);
    Branch b;
    b.site=1;
    auto single=response(b,transmitter(t,1400),true);
    int anchor=peak(single,t[3]),third=peak(single,t[2],t[3]);
    check(third>t[2] && third+1<t[3] && single[third]>std::max(single[third-1],single[third+1]),
          prediction?"unresolved third reference":"third reference");
    const double center=1+(anchor-third)/4.;
    const double span=std::sqrt(4*(20*center+413)+gap*gap/3.);
    b.site=int(std::round(center-(span-gap)/8));
    b.length=int(std::round(center+(span+gap)/8));
    check(b.site>1 && b.site<b.length && b.length<=512,prediction?"invalid paired geometry":"initial geometry");
    std::cout<<"geometry "<<anchor<<" "<<third<<" "<<b.site<<" "<<b.length<<"\n";
    using Pair=std::array<double,2>;
    const auto make=[&](Pair x) {
        auto m=b;
        m.middle+=x[0]*.01;
        m.distal+=x[1]*.02;
        return m;
    };
    if(prediction) {
        Separation initial;
        for(int i=0;i<8;++i)initial.observe(response(b,transmitter(p[i],Samples)),i);
        std::cout<<"nominal "<<initial.high-initial.low<<"\n";
    }
    Pair x{};
    for(int pass=0;pass<12;++pass) {
        const auto m=make(x);
        auto guard=earlyMaximum(p[6],m);
        const auto differences=[&](Branch q) {
            std::array<double,9> d{};
            double high=0;
            for(int i=0;i<9;++i) {
                auto y=response(q,transmitter(i<8?p[i]:guard,1400));
                if(!i)high=y[peak(y,520)];
                d[i]=high-y[peak(y,0,i?1400:520)];
            }
            return d;
        };
        auto d=differences(m);
        const auto min=std::min_element(d.begin(),d.end());
        std::cout<<"iteration "<<pass<<" "<<m.middle<<" "<<m.distal<<" "<<(min-d.begin())<<" "<<*min<<"\n";
        if(*min>2*Reserve) {
            if(prediction) {
                auto solo=response(m,transmitter(t,1400),true);
                int k=peak(solo,anchor-60,anchor+61);
                check(k>anchor-60 && k<anchor+60,"paired peak not localized");
            }
            Separation s;
            for(int i=0;i<9;++i)s.observe(response(m,transmitter(i<8?p[i]:guard,Samples)),i);
            auto omitted=prefixFit(t,m).omitted;
            if(omitted>s.low){s.low=omitted;s.worst=11;}
            std::cout<<"training "<<s.low<<" "<<s.high<<" "<<s.worst<<"\n";
            if(s.high-s.low<=2*Reserve)return 0;
            for(int i=0;i<16;++i)s.observe(response(m,transmitter(readPacket(),Samples)),i+16);
            std::cout<<"calibration "<<s.low<<" "<<s.high<<" "<<s.worst<<"\n";
            if(s.high-s.low>2*Reserve)std::cout<<"accepted "<<s.threshold()<<"\n";
            return 0;
        }
        std::array<Pair,9> slopes{};
        for(int j=0;j<2;++j) {
            Pair step=x;
            step[j]+=.001;
            auto next=differences(make(step));
            for(int i=0;i<9;++i)slopes[i][j]=(next[i]-d[i])/.001;
        }
        Pair delta{};
        for(int sweep=0;sweep<50;++sweep) {
            for(int i=0;i<9;++i) {
                auto a=slopes[i];
                auto deficit=2.e-7-d[i]-(a[0]*delta[0]+a[1]*delta[1]);
                auto norm=a[0]*a[0]+a[1]*a[1];
                if(deficit>0 && norm>1e-25)
                    for(int j=0;j<2;++j)delta[j]+=deficit*a[j]/norm;
            }
            for(int j=0;j<2;++j)delta[j]=std::clamp(delta[j],-1.999-x[j],1.999-x[j]);
        }
        for(int j=0;j<2;++j)x[j]+=delta[j];
    }
    std::cout<<(prediction?"refused unresolved paired peaks\n":"refused projection budget\n");
    } catch (const std::invalid_argument& error) {
        if(!prediction)throw;
        std::cout<<"refused "<<error.what()<<"\n";
    }
}

// D332. Split the applied drives, retaining the common time-dependent shunt.
#include "PacketSelective.h"
#include <iostream>
#include <iomanip>
using namespace NMSDK::TimeLearner::ShortPacket;
Curve part(const Branch& b,Packet t,int site) {
    auto signal=transmitter(t,1400);
    Curve y(signal.size());
    for(int j=b.length;j>=0;--j) {
        double g=j==b.site ? b.contacts*1.e7/b.resistance :
            j==b.length ? 1.e7/b.sharedResistance : j==1 ? 1.e7/86.e6 : 0.;
        double scale=j>=2 && j<=b.site ? b.middle : j>b.site ? b.distal : 1;
        double x=0;
        for(size_t k=0;k<y.size();++k) {
            double h=1+g*signal[k];
            x+=(.2/scale)*h*(y[k]+(j==site?g*signal[k]:0.)-h*x);
            y[k]=x;
        }
    }
    return y;
}
int main(int argc,char** argv){
    Packet t;
    for(int& i:t)check(bool(std::cin>>i),"ticks");
    const bool ablate=argc==2 && std::string(argv[1])=="ablate";
    auto f=Selective::coupledBranch(t,ablate?Coupling::Early:Coupling::Saturated);
    const auto b=f.proposal.model.b;
    auto s=f.proposal.quality.final;
    const auto p=stabilityPanel(t);
    const auto guard=earlyMaximum(p[6],b);
    const auto src=transmitter(t,1400);
    const auto base=initial(t,src,true);
    const int k=base.anchor+b.isolatedOffset;
    std::cout<<std::setprecision(17);
    auto describe=[&](Branch q,const char* tag){
        auto y=response(q,src,true);
        int a=localMaximum(y,base.anchor);
        Separation m;
        for(int i=0;i<8;++i)m.observe(response(q,transmitter(p[i],Samples)),i);
        m.observe(response(q,transmitter(guard,Samples)),8);
        m.observe(response(q,transmitter(earlyMaximum(p[6],q),Samples)),9);
        auto u=prefixFit(t,q);
        if(u.omitted>m.low){m.low=u.omitted;m.worst=11;}
        std::cout<<tag<<" "<<a-base.anchor<<" "<<y[a]-base.reference<<" "<<m.high-m.low<<" "
                 <<Stability::margin(m)<<" "<<m.worst<<" "<<q.middle<<" "<<q.distal<<" "
                 <<q.resistance<<" "<<q.sharedResistance<<"\n";
    };
    auto make=[&](Point x){
        Branch q=b;
        q.middle+=.001*x[0]; q.distal+=.001*x[1];
        q.resistance=int(std::round(b.resistance/(1+.001*x[2])));
        return q;
    };
    if(argc==2 && !ablate){
        Point x{};
        for(auto& z:x)check(bool(std::cin>>z),"point");
        describe(make(x),"candidate");
        return 0;
    }
    check(!b.extension && b.paired && s.worst>0 && s.worst<8,"requires paired layout");
    describe(b,"state");
    if(ablate) {
        // D334: fixed final geometry. No refit or access to held-out inputs.
        Branch q=b;
        q.middle=q.distal=1.;
        describe(q,"resistance_only");
        q.resistance=q.sharedResistance=86000000;
        describe(q,"geometry_only");
        q.middle=b.middle; q.distal=b.distal;
        describe(q,"scales_only");
    }
    for(int i:{0,s.worst}) {
        auto y=response(b,transmitter(p[i],1400));
        auto tick=peak(y,i?0:520);
        std::cout<<"parts "<<i<<" "<<tick<<" "<<y[tick];
        Curve sum(y.size());
        for(int j:{1,b.site,b.length}){
            auto z=part(b,p[i],j);std::cout<<" "<<z[tick];
            for(size_t n=0;n<y.size();n++)sum[n]+=z[n];
        }
        for(size_t n=0;n<y.size();n++)check(std::abs(y[n]-sum[n])<1e-12,"shunt");
        std::cout<<"\n";
    }
    // Same physical coordinates as reduceIsolatedOffset, fixed cable and tip.
    auto gaps=[&](Branch q){
        std::array<double,10> g{};
        auto goal=response(q,src);
        auto high=goal[peak(goal,520)];
        for(int i=0;i<9;i++){
            auto y=response(q,transmitter(i==8?guard:p[i],1400));
            g[i]=high*s.low/s.high-y[peak(y,0,i?1400:520)];
        }
        auto y=response(q,src,true);
        g[9]=y[k+1]-y[k];
        return g;
    };
    for(int j=-1;j<3;j++){
        Point x{};
        if(j>=0)x[j]=.1;
        auto g=gaps(make(x));
        std::cout<<"linear "<<j;
        for(auto v:g)std::cout<<" "<<v;
        std::cout<<"\n";
    }
}
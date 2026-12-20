// D380 / A308. Only the target enters these fixed tests.
#include "PacketSelective.h"
#include <iostream>
#include <iomanip>
using namespace NMSDK::TimeLearner::ShortPacket;
Curve isolate(Branch b,const Curve& gate,const Curve& source) {
    Curve v(gate.size());
    for(int j=b.site;j>=0;--j) {
        double g=j==b.site ? 1.e7/b.resistance : 0.;
        double x=0;
        for(size_t k=0;k<v.size();++k) {
            double h=1+g*gate[k];
            x+=.2*h*(v[k]+g*source[k]-h*x);
            v[k]=x;
        }
    }
    return v;
}
int main(){
    std::cout<<std::setprecision(17);
    Packet t;
    for(int& i:t)check(bool(std::cin>>i),"ticks");
    check(valid(t),"target");
    const auto src=transmitter(t,1400);
    Branch b;
    b.site=1;
    auto ref=response(b,src,true);
    int end=peak(ref,t[3]),third=peak(ref,t[2],t[3]);
    b.site=1+(end-third+1)/4;
    check(b.site==11 && end==543,"geometry");
    auto absent=t;
    absent[3]=1401;
    auto u=transmitter(absent,1400),last=src;
    for(size_t i=0;i<last.size();++i) last[i]-=u[i];
    auto y=response(b,src,true),alone=response(b,u,true);
    auto h=isolate(b,src,u),v=isolate(b,src,last);
    double residual=0;
    for(size_t i=0;i<y.size();++i) residual=std::max(residual,std::abs(y[i]-h[i]-v[i]));
    check(residual<1e-12,"source split");
    int q=peak(alone,t[2]),r=localMaximum(y,end);
    std::cout<<"peak "<<q<<" "<<r<<" "<<residual<<"\n";
    for(int k:{q,end,r})
        std::cout<<"signal "<<k<<" "<<alone[k]<<" "<<y[k]<<" "<<h[k]<<" "<<v[k]<<" "<<y[k+1]-y[k]<<"\n";
    std::cout<<"maxima";
    for(int k=t[2];k<=r;++k)
        if(y[k]>std::max(y[k-1],y[k+1]))std::cout<<" "<<k;
    std::cout<<"\n";
    for(auto fit:{Selective::synchronous(t),Selective::joint(t),Selective::joint(t,true)}){
        auto& m=fit.proposal.model;
        auto& s=fit.proposal.quality.final;
        std::cout<<"axon "<<s.high-s.low<<" "<<s.worst<<" "<<m.acceptedEdits;
        for(int x:m.a.delays)std::cout<<" "<<x;
        auto row=stabilityPanel(t)[s.worst];
        for(int x:row)std::cout<<" "<<x;
        for(int x:stem(row,m.a).rise)std::cout<<" "<<x;
        std::cout<<"\n";
    }
}

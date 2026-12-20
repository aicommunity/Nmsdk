// D377 / A305. Retain the full trajectory of each synaptic conductance.
// Separate the current term by contact group. The mixed schedules below
// are algebraic controls, not additional input patterns or native runs.
#include "PacketSelective.h"
#include <iostream>
#include <iomanip>
using namespace NMSDK::TimeLearner::ShortPacket;
Packet readTicks(){
    Packet t;
    for(int& i:t)check(bool(std::cin>>i),"ticks");
    check(valid(t),"packet");
    return t;
}
Curve contribution(const Branch& b,const Curve& gate,const Curve& source,int site){
    Curve v(gate.size());
    for(int j=b.length;j>=0;--j) {
        double scale=j>=2 && j<=b.site ? b.middle : j>b.site ? b.distal : 1;
        double gain=j==b.site ? b.contacts*1.e7/b.resistance :
                    j==b.length ? 1.e7/b.sharedResistance : j==1 ? 1.e7/86.e6 : 0.;
        double x=0;
        for(size_t k=0;k<v.size();++k) {
            double h=1+gain*gate[k], current=j==site ? gain*source[k] : 0.;
            x+=(.2/scale)*h*(v[k]+current-h*x);
            v[k]=x;
        }
    }
    return v;
}
int main(){
    std::cout<<std::setprecision(17);
    const auto t=readTicks(),p=readTicks();
    check(t[0]==p[0]&&t[2]==p[2]&&t[3]==p[3]&&p[1]-t[1]==73,"contrast");
    Branch b;
    double threshold;
    std::cin>>b.site>>b.length>>b.contacts>>b.resistance>>b.sharedResistance>>b.middle>>b.distal>>threshold;
    check(bool(std::cin),"branch");
    const auto a=transmitter(t,Samples),z=transmitter(p,Samples);
    const auto x=response(b,a),y=response(b,z);
    int h=peak(x,520),g=peak(y);
    auto first=[](const Curve& v,double s){
        size_t i=0;
        while(i<v.size()&&v[i]<=s)++i;
        return i;
    };
    check(first(x,threshold)==544&&first(y,threshold)==541,"first crossings");
    std::cout<<"peak "<<h<<" "<<x[h]<<" "<<g<<" "<<y[g]<<" "<<y[g]-x[h]<<"\n";
    Curve baseline(a.size()),other(a.size());
    for(int j:{b.length,b.site,1}){
        const auto u=contribution(b,a,a,j),v=contribution(b,z,z,j);
        const auto mixedA=contribution(b,a,z,j),mixedB=contribution(b,z,a,j);
        for(size_t i=0;i<a.size();++i){baseline[i]+=u[i];other[i]+=v[i];}
        std::cout<<"site "<<j<<" "<<u[h]<<" "<<v[g]<<" "<<v[g]-u[h]<<"\n";
        // Evaluate both orders of the source and conductance substitutions.
        for(int k:{h,g}){
            double drive=.5*((mixedA[k]-u[k])+(v[k]-mixedB[k]));
            double gate=.5*((mixedB[k]-u[k])+(v[k]-mixedA[k]));
            check(std::abs(v[k]-u[k]-drive-gate)<1e-14,"decomposition");
            std::cout<<"at "<<k<<" "<<j<<" "<<drive<<" "<<gate<<" "<<v[k]-u[k]<<"\n";
        }
    }
    double residual=0.;
    for(size_t i=0;i<x.size();++i)residual=std::max({residual,std::abs(baseline[i]-x[i]),std::abs(other[i]-y[i])});
    check(residual<1e-12,"linearity for fixed conductance");
    std::cout<<"residual "<<residual<<"\n";
    Baseline::Model model;
    for(auto& d:model.a.delays)std::cin>>d;
    std::cin>>model.a.gain>>model.a.turnOn>>threshold;
    check(bool(std::cin),"axon");
    for(auto row:{t,p}){
        auto r=stem(row,model.a).rise;
        auto v=Baseline::signal(model,row);
        std::cout<<"axon "<<row[1]<<" "<<first(v,threshold)<<" "<<v[peak(v)];
        for(int i=0;i<4;i++)std::cout<<" "<<r[i]<<" "<<r[i]+model.a.delays[i];
        std::cout<<"\n";
    }
}

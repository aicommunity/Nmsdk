// D328. Differentiate the compartment equation in the known C16R geometry.
// Only the two archived endpoints and, if predicted feasible, one interior
// point are allowed. The tangent estimates do not certify global failure.
#include "PacketStability.h"
#include <iostream>
#include <iomanip>
#include <string>
using namespace NMSDK::TimeLearner::ShortPacket;
struct Trace {
    Curve value, derivative;
};
Trace trace(const Branch& b,Packet t,double g) {
    const auto src=transmitter(t,Samples);
    Curve v(Samples),d(Samples);
    for(int j=b.length;j>=0;--j) {
        const double scale=j>=2 && j<=b.site ? b.middle : j>b.site ? b.distal : 1;
        const double gain=j==b.site ? b.contacts*1.e7/b.resistance :
            j==b.length ? 1.e7/b.sharedResistance : j==1 ? 1.e7/86.e6 : 0.;
        double x=0,dx=0;
        for(int k=0;k<Samples;k++){
            const double z=gain*src[k],h=1+z,dz=j==b.length ? z/g : 0.;
            const double u=v[k]+z-h*x;
            dx+=(.2/scale)*(dz*u+h*(d[k]+dz-dz*x-h*dx));
            x+=(.2/scale)*h*u;
            d[k]=dx;v[k]=x;
        }
    }
    check(v==response(b,src),"branch mismatch");
    return {v,d};
}
struct Gap {double value, slope;int tick;};
int main(){
    std::cout<<std::setprecision(17);
    Packet t;
    for(int& i:t)check(bool(std::cin>>i),"target");
    Branch b;
    int second;
    check(bool(std::cin>>b.site>>b.length>>b.contacts>>b.resistance>>b.sharedResistance
                        >>b.middle>>b.distal>>second),"model");
    const int first=b.sharedResistance;
    check(first>second && second>=28666667,"interval");
    auto p=stabilityPanel(t);
    const auto early=earlyMaximum(p[6],b);
    std::vector<Packet> panel(p.begin(),p.end());
    panel.push_back(early);
    Packet omit=t;omit[3]=Samples+1;panel.push_back(omit);
    panel.push_back(middlePair(t));
    for(int i=0;i<16;++i) {
        Packet q;
        for(int& j:q)check(bool(std::cin>>j),"calibration");
        check(valid(q),"input");
        panel.push_back(q);
    }
    std::string extra;check(!(std::cin>>extra),"not a calibration panel");
    const double end=double(first)/second;
    double left=1,right=end;
    auto visit=[&](int resistance,bool fit){
        auto q=b;q.sharedResistance=resistance;
        double g=double(first)/resistance;
        auto rows=panel;
        rows.push_back(earlyMaximum(p[6],q));
        std::vector<Gap> gaps(rows.size());
        const auto target=trace(q,t,g);
        int k=peak(target.value,520);
        #pragma omp parallel for schedule(dynamic)
        for(int i=0;i<int(rows.size());++i) {
            auto v=i?trace(q,rows[i],g):target;
            int j=peak(v.value,0,i?Samples:520);
            gaps[i]={target.value[k]-v.value[j],target.derivative[k]-v.derivative[j],j};
        }
        double lo=1,hi=end;
        int bottom=-1,top=-1,lim=0;
        for(int i=0;i<int(rows.size());++i){
            auto a=gaps[i];
            if(a.value<gaps[lim].value)lim=i;
            if(a.slope>0) {
                double x=g+(2*Reserve-a.value)/a.slope;
                if(x>lo){lo=x;bottom=i;}
            } else if(a.slope<0) {
                double x=g+(2*Reserve-a.value)/a.slope;
                if(x<hi){hi=x;top=i;}
            } else if(a.value<=2*Reserve)hi=0;
            std::cout<<"row "<<resistance<<" "<<i<<" "<<a.value<<" "<<a.slope<<" "<<a.tick<<"\n";
        }
        std::cout<<"state "<<resistance<<" "<<g<<" "<<lo<<" "<<hi<<" "<<bottom<<" "<<top
                 <<" "<<lim<<" "<<gaps[lim].value<<" "<<k<<" "<<target.value[k]<<"\n";
        if(fit){left=std::max(left,lo);right=std::min(right,hi);}
    };
    visit(first,true);visit(second,true);
    int middle=0;
    if(left<right){
        int r=int(std::round(2.*first/(left+right)));
        if(left<double(first)/r && double(first)/r<right)middle=r;
    }
    std::cout<<"intersection "<<left<<" "<<right<<" "<<middle<<"\n";
    if(middle)visit(middle,false);
}

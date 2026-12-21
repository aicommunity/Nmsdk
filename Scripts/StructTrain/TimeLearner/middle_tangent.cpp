// D449. Sensitivity to moving one synapse of the middle group.
// No scan. Keep the two distal half-groups in place.
#include "PacketStability.h"
#include <iostream>
#include <iomanip>
using namespace NMSDK::TimeLearner::ShortPacket;
int main() {
    int site=0,end=0;
    double m=0.;
    check(bool(std::cin>>site>>end>>m) && site>2 && site+2<end && end<512 && m>=0. && m<=8.,"position");
    std::cout<<std::setprecision(17);
    Packet t;
    for(int& i:t)check(bool(std::cin>>i),"ticks");
    check(valid(t),"packet");
    const auto panel=stabilityPanel(t);
    for(int i=0;i<8;i++) {
        const auto x=transmitter(panel[i],Samples);
        Curve y(x.size()),dy(x.size());
        for(int j=end+1;j>=0;--j) {
            const double n=j==1?8.:j==site?8.-m:j==site+1?m:j>=end?4.:0.;
            const int d=(j==site+1)-(j==site);
            double v=0., dv=0.;
            for(size_t k=0;k<y.size();++k) {
                const double u=x[k]*(1.e7/688.e6);
                const double h=1.+n*u;
                const double e=y[k]+n*u-h*v;
                dv+=.2*(d*u*e+h*(dy[k]+d*u*(1.-v)-h*dv));
                v+=.2*h*e;
                y[k]=v;
                dy[k]=dv;
            }
        }
        auto record=[&](int k) {std::cout<<k<<" "<<y[k]<<" "<<dy[k]<<"\n";};
        if(!i)record(peak(y,520));
        record(peak(y,0,i?Samples:520));
    }
}

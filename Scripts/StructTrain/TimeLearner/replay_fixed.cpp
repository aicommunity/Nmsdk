// Reconstruct from the actual list of placements, without Transfer::signal.
#include "AutonomousShortPacket.h"
#include <iostream>
#include <iomanip>
#include <numeric>
using namespace NMSDK::TimeLearner::ShortPacket;
int main() {
    int length=0;
    double threshold=0;
    check(bool(std::cin>>length>>threshold) && length>=3 && length<=512 &&
          threshold>0 && threshold<1,"header");
    std::array<int,12> sites{};
    for(auto& site:sites)check(bool(std::cin>>site) && site>0 && site<=length,"site");
    std::cout<<std::setprecision(17);
    Packet t;
    while(std::cin>>t[0]) {
        for(int i=1;i<4;i++)check(bool(std::cin>>t[i]),"ticks");
        check(valid(t),"invalid");
        auto x=transmitter(t,Samples);
        Curve y(x.size());
        for(int j=length;j>=0;--j) {
            double g=0,v=0;
            for(int site:sites)if(site==j)g+=1.e7/344e6;
            for(size_t k=0;k<y.size();++k) {
                double u=x[k]*g;
                v+=.2*(1+u)*(y[k]+u-(1+u)*v);
                y[k]=v;
            }
        }
        const auto z=std::find_if(y.begin(),y.end(),[&](double v){return v>=threshold;});
        std::cout<<(z==y.end()?-1:int(z-y.begin()))<<" "<<y[peak(y)]<<"\n";
    }
}

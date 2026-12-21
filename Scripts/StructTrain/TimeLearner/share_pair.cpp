// Diagnostic continuous sharing, without a second optimisation step.
// The two original sites each transfer a fraction of their conductance
// to the immediately more distal section. All other parameters are fixed.
#include "PacketStability.h"
#include <iostream>
#include <iomanip>
using namespace NMSDK::TimeLearner::ShortPacket;
int main() {
    int site=0,end=0;
    double tip=0,mid=0;
    check(bool(std::cin>>site>>end>>tip>>mid) && site>1 && end>site+1 && end<512
          && tip>=0 && tip<=4 && mid>=0 && mid<=4,"geometry");
    const int last=end+(tip>0);
    Curve c(last+1);
    c[1]=4;
    c[site]=4-mid;
    c[site+1]=mid;
    c[end]=4-tip;
    if(tip>0)c[end+1]=tip;
    std::cout<<std::setprecision(17);
    Packet t;
    for(int i=0;i<8;i++) {
        for(int& k:t)check(bool(std::cin>>k),"ticks");
        check(valid(t),"packet");
        auto x=transmitter(t,Samples);
        Curve y(x.size());
        for(int j=last;j>=0;--j) {
            double w=c[j]*(1.e7/344.e6), v=0;
            for(size_t k=0;k<y.size();++k) {
                double h=w*x[k];
                v+=.2*(1+h)*(y[k]+h-(1+h)*v);
                y[k]=v;
            }
        }
        int tick=peak(y);
        std::cout<<tick<<" "<<y[tick]<<" "<<y[peak(y,0,520)]<<"\n";
    }
}
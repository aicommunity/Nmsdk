// Independent replay using the explicit list of all 24 synapses.
#include "PacketStability.h"
#include <iostream>
#include <iomanip>
using namespace NMSDK::TimeLearner::ShortPacket;
int main() {
    int site=0,end=0,tip=0,mid=0;
    check(bool(std::cin>>site>>end>>tip>>mid) && site>2 && end>site+2 && end<512
          && tip>=-8 && tip<=8 && mid>=-8 && mid<=8,"geometry");
    const int last=end+(tip>0)-(tip==-8);
    std::array<int,24> sites{};
    for(int i=0;i<8;i++){
        sites[i]=1;
        sites[i+8]=site+(i<mid)-(i<-mid);
        sites[i+16]=end+(i<tip)-(i<-tip);
    }
    std::cout<<std::setprecision(17);
    double threshold=0;
    check(bool(std::cin>>threshold) && threshold>0 && threshold<1,"threshold");
    Packet t;
    while(std::cin>>t[0]) {
        for(int i=1;i<4;i++)check(bool(std::cin>>t[i]),"missing ticks");
        check(valid(t),"packet");
        auto x=transmitter(t,Samples);
        Curve y(x.size());
        for(int j=last;j>=0;--j) {
            double w=0,v=0;
            for(int p:sites)if(p==j)w+=1.e7/688.e6;
            for(size_t k=0;k<y.size();++k) {
                double h=w*x[k];
                v+=.2*(1+h)*(y[k]+h-(1+h)*v);
                y[k]=v;
            }
        }
        int tick=peak(y);
        auto it=std::find_if(y.begin(),y.end(),[&](double v){return v>=threshold;});
        std::cout<<(it==y.end()?-1:int(it-y.begin()))<<" "<<y[tick]<<"\n";
    }
}
// Additive decomposition at fixed time-dependent synaptic conductances.
// A specified contact is driven by one pulse, all contacts retain full shunt.
#include "PacketStability.h"
#include <iostream>
#include <iomanip>
#include <fstream>
using namespace NMSDK::TimeLearner::ShortPacket;
Curve part(const Branch& b,Packet t,int site,int pulse) {
    auto signal=transmitter(t,1200);
    auto drive=transmitter({t[pulse],Samples,Samples,Samples},1200);
    Curve y(signal.size());
    for(int j=b.length;j>=0;--j) {
        double g=j==b.site ? b.contacts*1.e7/b.resistance :
            j==b.length ? 1.e7/b.sharedResistance : j==1 ? 1.e7/86.e6 : 0.;
        double scale=j>=2 && j<=b.site ? b.middle : j>b.site ? b.distal : 1;
        double x=0;
        for(size_t k=0;k<y.size();++k) {
            double h=1+g*signal[k];
            x+=(.2/scale)*h*(y[k]+(j==site?g*drive[k]:0.)-h*x);
            y[k]=x;
        }
    }
    return y;
}
int main(int argc,char** argv){
    Packet target{20,62,394,520};
    auto b=trainBranch(target,nullptr,true);
    refineBranch(target,b);
    check(!b.extension,"unsupported contacts");
    std::cout<<std::setprecision(16);
    for(int i=1;i<argc;++i) {
        std::ifstream in(argv[i]);
        int k=0;
        auto t=target;
        in>>t[1]>>t[2]>>k;
        check(in.good() && k>520 && k<1200,"input");
        auto pred=response(b,transmitter(t,1200));
        double err=0;
        for(int j=0;j<=k;++j) {
            double a=0;
            check(bool(in>>a),"incomplete data");
            err=std::max(err,std::abs(a-pred[j]));
        }
        std::cout<<i<<" tick "<<k<<" v "<<pred[k]<<" err "<<err<<" subpeak "<<peak(pred)<<" "<<pred[peak(pred)]<<"\n";
        Curve sum(1200);
        for(int site:{b.length,b.site,1}){
            std::cout<<site;
            for(int q=0;q<4;++q) {
                auto y=part(b,t,site,q);
                std::cout<<" "<<y[k];
                for(int l=0;l<1200;++l)sum[l]+=y[l];
            }
            std::cout<<"\n";
        }
        for(int j=0;j<1200;++j)check(std::abs(sum[j]-pred[j])<1.e-13,"decomposition");
        check(err<1.e-10,"trace");
    }
}

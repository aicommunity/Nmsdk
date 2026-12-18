// Read one already fitted branch. No training or use of test negatives.
// Args: tick2 tick3 site length contacts middleR tipR middleScale distalScale tip threshold
#include "PacketStability.h"
#include <iomanip>
#include <iostream>
#include <string>
using namespace NMSDK::TimeLearner::ShortPacket;

int main(int argc,char** argv) {
    if(argc!=12)return 1;
    Packet t{20,std::stoi(argv[1]),std::stoi(argv[2]),520};
    Branch b;
    b.site=std::stoi(argv[3]); b.length=std::stoi(argv[4]);
    b.contacts=std::stoi(argv[5]); b.resistance=std::stoi(argv[6]);
    b.sharedResistance=std::stoi(argv[7]); b.middle=std::stod(argv[8]);
    b.distal=std::stod(argv[9]); b.extension=std::stoi(argv[10]);
    b.threshold=std::stod(argv[11]);
    check(valid(t) && b.site>1 && b.site<b.length && b.length<=512 &&
          (!b.extension || (b.extension>b.length && b.extension<=512)) &&
          b.resistance>0 && b.sharedResistance>0 && b.threshold>0,"invalid fit");
    auto src=transmitter(t,1400);
    auto y=response(b,src);
    auto noMid=response(b,src,false,false,true,false);
    auto noTip=response(b,src,false,false,false,true);
    auto neither=response(b,src,false,false,true,true);
    auto solo=response(b,src,true);
    const int top=peak(y,520), local=peak(solo,485,606);
    auto omitted=t, delayed=t;
    omitted[3]=Samples+1; delayed[3]+=20;
    auto u=response(b,transmitter(omitted,Samples));
    auto v=response(b,transmitter(delayed,Samples));
    auto f=prefixFit(t,b);
    check(std::equal(y.begin(),y.begin()+520,u.begin()) &&
          std::equal(y.begin(),y.begin()+520,v.begin()),"noncausal response");
    std::cout<<std::setprecision(17);
    auto print=[&](const char* tag,int k){
        std::cout<<tag<<" "<<k<<" "<<y[k]<<" "<<solo[k]<<" "<<noMid[k]<<" "
                 <<noTip[k]<<" "<<neither[k]<<" "<<y[k]-noMid[k]-noTip[k]+neither[k]<<"\n";
    };
    print("isolated",local);
    print("joint",top);
    print("last_prefix",519);
    std::cout<<"prefix "<<f.v1<<" "<<f.v2<<" "<<f.radius<<" "
             <<f.matches(u[490],u[510])<<" "<<f.matches(v[490],v[510])<<"\n";
    std::cout<<"omitted "<<peak(u)<<" "<<u[peak(u)]<<" "<<(u[peak(u)]>=b.threshold)<<"\n";
    std::cout<<"delayed "<<peak(v)<<" "<<v[peak(v)]<<" "<<(v[peak(v)]>=b.threshold)<<"\n";
}

#include <iostream>
#include <iomanip>
#include "PacketStability.h"
using namespace NMSDK::TimeLearner::ShortPacket;
int main(int argc,char** argv){
 if(argc!=3)return 1;
 std::cout<<std::setprecision(17);
 Packet t{20,std::stoi(argv[1]),std::stoi(argv[2]),520};
 auto s=transmitter(t,1400);
 auto d=initial(t,s,true);
 auto y=response(d.start,s,true);
 int k=localMaximum(y,d.anchor);
 std::cout<<"initial "<<d.start.site<<" "<<d.anchor<<" "<<k<<" "<<y[k]-d.reference<<"\n";
 try{
 auto b=trainBranch(t,nullptr,true);
 refineBranch(t,b);
 std::cout<<"branch "<<b.site<<" "<<b.length<<" "<<b.isolatedOffset<<" "<<b.amplitudeError<<"\n";
 }catch(std::exception&e){std::cout<<e.what()<<"\n";}
 try{
 auto a=trainAxon(t,true);
 std::cout<<"gain "<<a.gain<<" delays ";
 for(int i:a.delays)std::cout<<i<<" ";
 std::cout<<"\n";
 for(auto p:stabilityPanel(t)){
    auto r=stem(p,a).rise;
    auto v=soma(r,a.delays);
    std::cout<<p[1]<<" "<<p[2];
    for(int i:r)std::cout<<" "<<i;
    std::cout<<" "<<peak(v)<<" "<<v[peak(v)]<<"\n";
 }
 refineAxon(t,a);
 }catch(std::exception&e){std::cout<<e.what()<<"\n";}
}

// D354. Fixed D-S geometry. Solve two opposite-shift balance equations once.
#include "PacketSelective.h"
#include <iostream>
#include <iomanip>
using namespace NMSDK::TimeLearner::ShortPacket;
int main() {
    Packet t;
    for(int& i:t)check(bool(std::cin>>i),"ticks");
    const auto panel=stabilityPanel(t);
    const auto f=Baseline::fit(t,false,1);
    auto b=f.model.b;
    check(b.extension && b.contacts==1 && b.resistance==86000000 &&
          b.sharedResistance==86000000 && b.middle==1 && b.distal==1,"structural tip");
    auto gaps=[&](double x,double y) {
        auto q=b;q.middle+=x;q.distal+=y;
        return Restricted::gaps(q,panel);
    };
    using V=Restricted::Losses;
    auto s=[](const V& v) {return v[1]-v[3];};
    auto h=[](const V& v) {return v[4]-v[2];};
    constexpr double eps=1.e-5;
    auto a=gaps(0,0),u=gaps(eps,0),v=gaps(0,eps);
    double j11=(s(u)-s(a))/eps,j12=(s(v)-s(a))/eps;
    double j21=(h(u)-h(a))/eps,j22=(h(v)-h(a))/eps;
    double det=j11*j22-j12*j21;
    check(std::abs(det)>1.e-16,"singular pair");
    double x=(j12*h(a)-j22*s(a))/det;
    double y=(j21*s(a)-j11*h(a))/det;
    std::cout<<std::setprecision(17);
    std::cout<<"nominal "<<b.site<<" "<<b.length<<" "<<b.extension<<" "<<Restricted::minimum(a)<<"\n";
    std::cout<<"solution "<<x<<" "<<y<<" "<<det<<"\n";
    if(std::abs(x)>.02 || std::abs(y)>.04){std::cout<<"outside\n";return 0;}
    auto q=gaps(x,y);
    std::cout<<"actual";
    for(double z:q)std::cout<<" "<<z;
    std::cout<<"\n";
    b.middle+=x;b.distal+=y;
    Separation e;
    for(int i=0;i<8;i++)e.observe(response(b,transmitter(panel[i],Samples)),i);
    auto guard=earlyMaximum(panel[6],b);
    e.observe(response(b,transmitter(guard,Samples)),8);
    const auto omitted=prefixFit(t,b).omitted;
    if(omitted>e.low){e.low=omitted;e.worst=11;}
    std::cout<<"guarded "<<e.worst<<" "<<e.tick<<" "<<e.high-e.low<<"\n";
}

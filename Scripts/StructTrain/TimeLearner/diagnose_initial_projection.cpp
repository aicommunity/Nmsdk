// Reproduce both initial projections from a known teaching stimulus alone.
// No fitting of candidate alternatives and no calibration or test examples.
#include "AutonomousShortPacket.h"
#include <iostream>
#include <iomanip>
using namespace NMSDK::TimeLearner::ShortPacket;
int main(int argc,char** argv){
    if(argc!=3)return 1;
    Packet t{20,std::stoi(argv[1]),std::stoi(argv[2]),520};
    auto p=panel(t);
    const auto src=transmitter(t,1400);
    Branch b;
    b.site=1;
    auto ref=response(b,src,true);
    int third=peak(ref,t[2],520), anchor=peak(ref,520,int(ref.size()));
    b.site=1+(anchor-third+1)/4;
    std::cout<<std::setprecision(17)<<"reference "<<third<<" "<<anchor<<"\n";
    auto observe=[&](){
        auto y=response(b,src,true);
        int k=localMaximum(y,anchor);
        std::cout<<"site "<<b.site<<" peak "<<k<<" offset "<<k-anchor<<"\n";
        return k;
    };
    int first=observe();
    check(std::abs(first-anchor)>2,"no initial displacement");
    int direction=first>anchor?-1:1;
    b.site+=direction;
    int second=observe();
    int slope=(second-first)*direction;
    check(slope>0 && std::abs(second-anchor)>2,"no projection");
    b.site+=int(std::round(double(anchor-second)/slope));
    observe();

    Axon a;
    auto goal=stem(t,a),early=stem(p[4],a),late=stem(p[2],a);
    const int tick=goal.rise[2];
    const double lower=std::max({1.6,goal.previousGain,
        late.rise[2]==tick ? late.thirdGain : late.previousGain});
    const double upper=std::min({2.4,goal.thirdGain,
        early.rise[2]==tick ? early.previousGain : early.thirdGain});
    check(lower<upper,"empty interval");
    a.gain=(lower+upper)/2;
    std::cout<<"gain "<<lower<<" "<<upper<<" "<<a.gain<<"\n";
    for(int i:{0,2,4}) {
        auto before=stem(p[i],Axon{}).rise;
        auto after=stem(p[i],a).rise;
        std::cout<<"input "<<p[i][1]<<" "<<p[i][2]<<" before";
        for(auto j:before)std::cout<<" "<<j;
        std::cout<<" after";
        for(auto j:after)std::cout<<" "<<j;
        std::cout<<" expected_third "<<tick+p[i][2]-t[2]<<"\n";
    }
}

// A376. Change only the potential just before the second pulse.
// Compare the unmodified calculation with stem() first. No model is trained here.
#include "AutonomousShortPacket.h"
#include <iostream>
#include <iomanip>
using namespace NMSDK::TimeLearner::ShortPacket;
struct State {
    double state=0,exc=-1,inh=1,potential=0;
    bool previous=false,older=false;
};
struct Response {
    State initial;
    Packet rise{},fall{};
};
Response calculate(Packet t, const Axon& a, const State* alternative=nullptr) {
    Response out;
    int count=0;
    State x;
    for(int k=0;k<Samples;++k) {
        if(k==t[1]) {
            if(alternative)x=*alternative;
            out.initial=x;
            check(!x.older && !x.previous && count==1,"overlap");
        }
        bool pulse=false;
        for(int start:t)pulse|=(start<=k && k<start+20);
        x.state+=(pulse-x.state)/(x.older && !pulse?5.:20.);
        x.exc+=(x.state-1.-a.gain*x.older-x.exc)/5.;
        x.inh+=(1.-a.gain*x.older-x.inh)/5.;
        x.potential+=((x.previous?-a.turnOn:x.exc+x.inh)-x.potential)/(.00144*20000);
        const bool high=x.potential>=a.turnOn || (x.previous && x.potential>=0);
        if(high && !x.previous) {
            check(count<4,"extra rise");
            out.rise[count++]=k;
        }
        if(!high && x.previous)out.fall[count-1]=k;
        x.older=x.previous;
        x.previous=high;
    }
    check(count==4 && !x.previous,"incomplete");
    return out;
}
void print(const Response& r) {
    for(int v:r.rise)std::cout<<v<<" ";
    for(int v:r.fall)std::cout<<v<<" ";
    auto s=r.initial;
    std::cout<<s.state<<" "<<s.exc<<" "<<s.inh<<" "<<s.potential<<"\n";
}
int main() {
    Packet t[2];
    Axon a;
    check(bool(std::cin>>a.gain>>a.turnOn),"constants");
    for(auto& q:t) {
        for(int& v:q)check(bool(std::cin>>v),"target");
        check(valid(q),"ticks");
    }
    Response obs[2]={calculate(t[0],a),calculate(t[1],a)};
    std::cout<<std::setprecision(17);
    for(int i=0;i<2;++i) {
        auto checkStem=stem(t[i],a);
        check(obs[i].rise==checkStem.rise && obs[i].fall==checkStem.fall,"reference");
        print(obs[i]);
        State partial=obs[i].initial;
        partial.potential=obs[1-i].initial.potential;
        print(calculate(t[i],a,&partial));
    }
}

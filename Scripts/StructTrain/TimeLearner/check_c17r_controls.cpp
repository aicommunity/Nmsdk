// D327 / A268. Fixed, predeclared intermediate states, training inputs only.
#include "PacketSelective.h"
#include <iostream>
#include <iomanip>
#include <string>
using namespace NMSDK::TimeLearner::ShortPacket;
using Model=Baseline::Model;
int main(int argc,char** argv) {
    check(argc==2,"D or A");
    auto row=[](){
        Packet q{};
        for(int& i:q)check(bool(std::cin>>i),"input");
        check(valid(q),"invalid");
        return q;
    };
    auto t=row();
    std::array<Packet,16> cal;
    for(auto& q:cal) q=row();
    std::string excess;
    check(!(std::cin>>excess),"unexpected data");
    auto p=stabilityPanel(t);
    std::cout<<std::setprecision(17);
    auto show=[&](const char* name,Model m) {
        auto s=Baseline::measure(m,t,Samples);
        std::cout<<name<<" settings";
        if(m.dendrite) {
            const auto& b=m.b;
            std::cout<<" "<<b.sharedResistance<<" "<<b.distal;
            s.observe(Baseline::signal(m,earlyMaximum(p[6],b)),8);
            auto omit=prefixFit(t,b).omitted;
            if(omit>s.low){s.low=omit;s.worst=11;}
            auto v=Baseline::signal(m,middlePair(t));
            std::cout<<"\n"<<name<<" pair "<<s.high-v[peak(v)]<<" "<<v[peak(v)];
            std::cout<<"\n"<<name<<" neighbours "<<s.low<<" "<<s.high<<" "<<s.worst;
            s.observe(v,12);
        } else for(auto d:m.a.delays) std::cout<<" "<<d;
        std::cout<<"\n"<<name<<" training "<<s.low<<" "<<s.high<<" "<<s.high-s.low<<" "<<s.worst<<" "<<s.tick<<"\n";
        if(s.worst<8){
            std::cout<<name<<" limiting";
            for(int i:p[s.worst])std::cout<<" "<<i;
            std::cout<<"\n";
        }
        double mx=0;
        for(int i=0;i<16;++i){
            auto v=Baseline::signal(m,cal[i]);
            s.observe(v,16+i);
            mx=std::max(mx,v[peak(v)]);
        }
        std::cout<<name<<" calibration "<<mx<<" "<<s.high-s.low<<" "<<(s.high-s.low>2*Reserve?s.threshold():0)<<" "<<s.worst<<"\n";
    };
    if(std::string(argv[1])=="D"){
        auto first=Selective::separatedBranch(t).proposal.model, last=first;
        refineBranch(t,last.b);
        auto middle=first;
        middle.b.sharedResistance=last.b.sharedResistance;
        show("initial",first);
        show("resistance",middle);
        show("both",last);
    } else {
        check(std::string(argv[1])=="A","method");
        auto m=Selective::synchronous(t).proposal.model;
        auto s=Baseline::measure(m,t,Samples);
        show("initial",m);
        show("structural",Baseline::structuralA(t,false));
        auto ref=stem(t,m.a).rise,other=stem(p[s.worst],m.a).rise;
        auto delta=onsetCorrection(ref,other,true);
        if(s.high-s.low<=2*Reserve && ref[0]==other[0] && ref[3]==other[3] &&
           delta[1]==delta[2] && std::abs(delta[1])==1) {
            for(int i:{1,2})m.a.delays[i]+=delta[i];
            show("joint",m);
        } else if(s.high-s.low<=2*Reserve) show("single",Baseline::structuralA(t,false));
        else show("unchanged",m);
    }
}

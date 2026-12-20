// D363 and A296. Fixed models only. No admission decision is made here.
#include "PacketSelective.h"
#include <iostream>
#include <iomanip>
using namespace NMSDK::TimeLearner::ShortPacket;
Packet ticks() {
    Packet q;
    for(int& v:q)check(bool(std::cin>>v),"missing ticks");
    check(valid(q),"bad pattern");
    return q;
}
Branch model() {
    Branch p;
    std::cin>>p.site>>p.length>>p.contacts>>p.resistance>>p.sharedResistance>>p.middle>>p.distal;
    check(bool(std::cin),"branch");
    return p;
}
void branch(Packet t){
    auto g=ticks();
    check(g==middlePair(t),"nonstandard guard");
    auto from=model(),to=model();
    check(from.site==to.site && from.length==to.length && from.contacts==to.contacts &&
          from.resistance==to.resistance && from.middle==to.middle,"geometry");
    Baseline::Model m;
    m.dendrite=true;
    auto inspect=[&](const char* label,Branch b){
        m.b=b;
        const auto s=Baseline::measure(m,t,Samples);
        const auto v=Baseline::signal(m,g);
        std::cout<<label<<" "<<s.high-s.low<<" "<<s.worst<<" "<<s.high-v[peak(v)]<<" "<<v[peak(v)]<<"\n";
    };
    inspect("original",from);
    from.sharedResistance=to.sharedResistance;
    inspect("resistance",from);
    inspect("final",to);
}
void axon(Packet t) {
    auto f=ticks();
    check(f[0]==t[0] && f[1]==t[1] && f[2]==t[2]+1 && f[3]==t[3],"not a third delay");
    auto a=Selective::synchronous(t).proposal.model.a;
    auto u=stem(t,a).rise,v=stem(f,a).rise;
    check(v[0]==u[0] && v[1]==u[1],"changed earlier onset");
    std::cout<<"input_shift "<<v[2]-u[2]<<" "<<v[3]-u[3]<<"\n";
    auto control=v;control[3]=u[3];
    for(int i=0;i<2;++i){
        auto y=soma(u,a.delays);
        auto x=soma(v,a.delays);
        auto z=soma(control,a.delays);
        std::cout<<"axon "<<a.delays[2]<<" "<<v[3]-u[3]<<" "<<y[peak(y)]-x[peak(x)]
                 <<" "<<y[peak(y)]-z[peak(z)]<<"\n";
        ++a.delays[2];
    }
}
int main(){
    std::cout<<std::setprecision(17);
    std::string name;
    while(std::cin>>name){
        auto t=ticks();
        std::cout<<name<<"\n";
        if(name[0]=='A')axon(t);else branch(t);
    }
}

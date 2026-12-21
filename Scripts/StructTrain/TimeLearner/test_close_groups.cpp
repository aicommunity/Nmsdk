// Production code regression. No test inputs, use the disclosed training packet only.
#include "PacketTransfer.h"
#include <iostream>
#include <iomanip>
using namespace NMSDK::TimeLearner::ShortPacket;
using namespace Transfer;
int main() {
    for(auto g : {CloseGroups{98,74,0,0},CloseGroups{98,74,4,1},
                  CloseGroups{98,74,-4,-1},CloseGroups{98,74,-8,8}}) {
        g.validate();
        int n=0,sections=0;
        for(int j=1;j<=g.end();++j) {
            n+=g.count(j);
            if(g.count(j)>0)++sections;
        }
        check(n==24 && g.nominal()==688e6 && g.count(g.end())>0 &&
              sections==3+bool(g.tip && std::abs(g.tip)<8)+bool(g.mid && std::abs(g.mid)<8) &&
              bool(g.extra())==(sections==5),"close groups");
    }
    bool bad=false;
    try{CloseGroups{98,74,9,0}.validate();}catch(const std::invalid_argument&){bad=true;}
    check(bad,"oversized displacement");
    Packet t;
    for(int& i:t)check(bool(std::cin>>i),"ticks");
    check(valid(t),"input");
    auto f=closeStructural(t);
    const auto& q=f.layout;
    auto s=f.quality.final;
    std::cout<<std::setprecision(17)<<q.length<<" "<<q.site<<" "<<q.tip<<" "<<q.mid
             <<" "<<f.tip<<" "<<f.middle<<" "<<s.low<<" "<<s.high<<" "<<s.worst<<"\n";
}
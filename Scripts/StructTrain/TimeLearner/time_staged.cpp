// Single pass through the mathematical kernels. Not a NeuroModeler timing.
#include "PacketSelective.h"
#include <iostream>
#include <iomanip>
#include <ctime>
#include <string>
using namespace NMSDK::TimeLearner::ShortPacket;

int main() {
    Packet q{};
    for(int& i:q)check(bool(std::cin>>i),"ticks");
    check(valid(q),"target");
    std::cout<<std::setprecision(17);
    std::vector<Projection> history;
    auto start=std::clock();
    auto log=[&](int mode, const Separation* s, const std::string& reason=""){
        auto stop=std::clock();
        check(start!=std::clock_t(-1) && stop>=start,"clock");
        std::cout<<mode<<" "<<history.size()<<" "<<double(stop-start)/CLOCKS_PER_SEC<<" ";
        if(s)std::cout<<s->low<<" "<<s->high<<" "<<s->worst;
        else std::cout<<"refused "<<reason;
        std::cout<<"\n";
        start=std::clock();
    };
    Selective::Banks banks{};
    auto first=Selective::splitContacts(q,banks).quality.final;
    log(9,&first);
    if(first.high-first.low>2*Reserve)return 0;
    try {
        auto b=trainBranch(q,&history,true);
        PrefixFit cue;
        auto s=refineBranch(q,b,&cue).final;
        check(s.high-s.low>2*Reserve,"unseparated full fit");
        log(0,&s);
        return 0;
    } catch(const ProjectionBudget& e) {
        log(0,nullptr,e.what());
        if(history.size()!=14 || !Selective::hasMiddlePair(q))return 0;
    } catch(const std::invalid_argument& e) {
        log(0,nullptr,e.what());
        return 0;
    }
    try {
        auto last=Selective::directBranch(q).proposal.quality.final;
        log(12,&last);
    } catch(const std::invalid_argument& e) {
        log(12,nullptr,e.what());
    }
}

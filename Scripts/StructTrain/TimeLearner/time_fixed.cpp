// CPU time for the fixed-nominal calculation, excluding the native project.
#include "PacketTransfer.h"
#include <iostream>
#include <iomanip>
#include <ctime>
using namespace NMSDK::TimeLearner::ShortPacket;
int main(int argc,char** argv) {
    check(argc==1 || (argc==2 && std::string(argv[1])=="18"),"mode");
    Packet q{};
    for(int& i:q)check(bool(std::cin>>i),"ticks");
    check(valid(q),"target");
    std::cout<<std::setprecision(17);
    auto start=std::clock();
    auto log=[&](int mode, const Separation* s, const std::string& reason=""){
        auto stop=std::clock();
        check(start!=std::clock_t(-1) && stop>=start,"clock");
        std::cout<<mode<<" 0 "<<double(stop-start)/CLOCKS_PER_SEC<<" ";
        if(s)std::cout<<s->low<<" "<<s->high<<" "<<s->worst;
        else std::cout<<"refused "<<reason;
        std::cout<<"\n";
        start=std::clock();
    };
    Selective::Banks banks{};
    auto initial=Selective::splitContacts(q,banks);
    const auto& b=initial.model.b;
    auto first=initial.quality.final;
    log(9,&first);
    if(!banks[0] && (b.extension || b.contacts!=1)) {
        log(17,nullptr,"packet_fixed_geometry");
        return 0;
    }
    if(argc==2 && Transfer::singleShift(initial)) {
        try {
            auto f=Transfer::displace(q,initial);
            log(18,&f.quality.final);
        } catch(const std::invalid_argument& e) {
            log(18,nullptr,e.what());
        }
        return 0;
    }
    if(first.high-first.low>2*Reserve || !Transfer::jointShift(q,initial))return 0;
    try {
        auto f=Transfer::fit(q,initial);
        log(14,&f.quality.final);
    } catch(const Transfer::EmptyInterval& e) {
        log(14,nullptr,e.what());
        try {
            auto t=Transfer::translate(q,initial);
            log(16,&t.fit.quality.final);
        } catch(const std::invalid_argument& reason) {
            log(16,nullptr,reason.what());
        }
    } catch(const std::invalid_argument& e) {
        log(14,nullptr,e.what());
    }
}

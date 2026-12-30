#include "NPresentedPatternLearner.h"
#include <cassert>
#include <iostream>

using M=NMSDK::NPresentedPatternLearner;
template<class F> void reject(F f) {
    try { f(); } catch (const std::logic_error&) { return; }
    throw std::runtime_error("invalid input accepted");
}
int main() {
    reject([]{M m(std::map<int,M::Train>{{1,{}}});});
    reject([]{M m(std::map<int,M::Train>{{1,{11,31}}});});
    reject([]{M m(std::map<int,M::Train>{{-2,{31}}});});
    reject([]{M m(std::map<int,M::Train>{{2,{0}}});});
    reject([]{M m(std::map<int,M::Train>{{2,{1600}}});});
    M mixed({{5,{101,201}}, {7,{101}}, {9,{}}});
    assert(mixed.Paths().size()==3 && mixed.Reference()==201);
    reject([&]{mixed.Observe({{101,201},{101,201}});});
    reject([&]{mixed.Observe({{101,201},{101,201},{103}});});
    reject([&]{mixed.Observe({{101,201},{101},{101}});});
    assert(mixed.Probes()==0 && mixed.Paths()[0].delay==1);
    mixed.Observe({{101,201},{101,201},{101}});
    assert(mixed.Paths()[0].delay==65 && mixed.Paths()[1].delay==1);
    mixed.Observe({{165,265},{101,201},{165}});
    mixed.Observe({{201,301},{101,201},{201}});
    assert(mixed.Status()==M::State::Matched);
    reject([&]{mixed.Observe({});});
    int maxSteps=0;
    for (int gap=0;gap<=641;++gap) {
        M m(std::map<int,M::Train>{{1,{10}},{2,{10+gap}}});
        while (m.Status()==M::State::Probing) {
            const int d=m.Paths()[0].delay;
            m.Observe({{9+d},{10+gap}});
            assert(std::abs(m.Paths()[0].delay-d)<=64);
        }
        assert(m.Probes()<=20);
        if (gap==641) assert(m.Status()==M::State::Exhausted);
        else {
            assert(m.Status()==M::State::Matched && m.Paths()[0].delay==gap+1);
            maxSteps=std::max(maxSteps,m.Probes());
        }
    }
    std::cout<<"641 reachable delays, maximum "<<maxSteps<<" probes, exhaustion and invalid data checked\n";
}

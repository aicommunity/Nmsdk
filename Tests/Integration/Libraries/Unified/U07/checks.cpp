#include "NLocalContactLearner.h"
#include <cassert>
#include <iostream>
using L=NMSDK::NLocalContactLearner;
template<class F> void reject(F fn) {
    try { fn(); } catch(const std::logic_error&) { return; }
    throw std::runtime_error("bad state not rejected");
}
int main() {
    int longest=0;
    for (int target=1; target<=573; ++target) {
        for (auto mode : {L::Rule::Direction,L::Rule::Difference}) {
            L p(mode);
            while (p.Status()==L::State::Probing) {
                int d=p.Delay();
                if (mode==L::Rule::Direction) p.ObserveDirection((target>d)-(target<d));
                else p.ObserveDifference(50+target,50+d);
                assert(std::abs(p.Delay()-d)<=64);
            }
            assert(p.Delay()==target && p.Status()==L::State::Matched);
            longest=std::max(longest,p.Probes());
            reject([&]{p.ObserveReward(true);});
        }
    }
    auto x=L::Difference({42,130,220},{66,244});
    assert(x.measured && x.offset==24 && x.event==130 && L::Vote(x,155));
    assert(!L::Vote(x,180) && !L::Vote(x,120));
    assert(!L::Vote(L::Difference({42,82},{62})));
    assert(L::Difference({42},{}).event==42);
    assert(!L::Difference({42},{}).measured);
    assert(!L::Vote(L::Difference({42,130},{160})));
    reject([]{L::Difference({4,19},{});});
    reject([]{L::Difference({-1},{});});
    reject([]{L::Difference({1600},{});});
    L q(L::Rule::Reward);
    for (int j=0;j<20;++j) q.ObserveReward(false);
    assert(q.Status()==L::State::Exhausted);
    reject([&]{q.ObserveReward(true);});
    assert(!L::Protect(L::Evidence::Unpaired,{90},{94}));
    assert(L::Protect(L::Evidence::Unpaired,{90,200},{94}));
    assert(L::Protect(L::Evidence::PrecedesSpike,{90},{},120));
    assert(!L::Protect(L::Evidence::Activity,{}));
    std::cout<<"573 delays per rule, maximum probes "<<longest<<"\n";
}

#include "NSequentialPatternLearner.h"
#include <cassert>
#include <iostream>
#include <limits>
using M=NMSDK::NSequentialPatternLearner;
template<class F> void reject(F fn) {
    try {fn();} catch (const std::logic_error&) {return;}
    throw std::runtime_error("invalid input accepted");
}
int main() {
    M p;
    reject([&]{p.Threshold();});
    p.Present(true,.5,.1);
    reject([&]{p.Threshold();});
    p.Present(false,.125,0.);
    assert(p.Threshold()==.3125);
    p.Present(true,.25,.125);
    assert(p.Threshold()==.1875);
    p.Present(false,.25-1e-12,0.);
    assert(p.Threshold()==0.);
    reject([&]{p.Present(true,std::numeric_limits<double>::quiet_NaN(),0.);});
    reject([]{M::Pool({{1,1},{1,21}});});
    reject([]{M::Pool({{1,642}});});
    auto keys=M::Pool({{2,641},{1,1},{1,22},{1,1}});
    assert((keys==M::Keys{{1,22},{1,1},{2,641}}));
    std::cout<<"threshold, accumulation, numeric guard and route pooling OK\n";
}

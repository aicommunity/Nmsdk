#include "NTopologyGrowthLearner.h"
#include <cassert>
#include <limits>
using Growth=NMSDK::NTopologyGrowthLearner;
template<class F> void reject(F fn) {
    try { fn(); } catch(const std::logic_error&) { return; }
    throw std::runtime_error("invalid operation accepted");
}
int main() {
    Growth p;
    reject([&]{p.Observe(30,30);});
    reject([&]{p.Propose(Growth::Kind::Dendrite,401,0,0,202);});
    p.Propose(Growth::Kind::Dendrite,401,-1,0,202);
    reject([&]{p.Observe(1600,12);});
    reject([&]{p.Decide(Growth::Calibrate(0.,1.));});
    for (int d : {1,65,129,193,203}) {
        assert(p.Candidate().delay==d);
        p.Observe(40+d,41);
    }
    assert(p.Probes()==5 && p.History().size()==5 && p.Status()==Growth::State::Checking);
    assert(p.Decide(Growth::Calibrate(.2,.3)));
    reject([&]{p.Observe(30,30);});
    Growth q;
    q.Propose(Growth::Kind::Contact,2,0,0,0);
    q.Observe(30,30);
    assert(!q.Decide(Growth::Calibrate(.2,.2)));
    Growth r;
    r.Propose(Growth::Kind::Collateral,12,1,16,30);
    r.Observe(75,35);
    assert(r.Status()==Growth::State::Exhausted);
    assert(!Growth::KeepDeletion(.1,.2,0,0,0));
    assert(!Growth::KeepDeletion(.2,.2,1,0,0));
    assert(Growth::KeepDeletion(.1,.2,1,0,0));
    reject([]{Growth::Calibrate(std::numeric_limits<double>::quiet_NaN(),.1);});
    reject([]{Growth::KeepDeletion(.1,.2,0,-1,1);});
}

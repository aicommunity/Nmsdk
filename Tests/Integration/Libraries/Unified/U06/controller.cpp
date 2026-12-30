// Test-only C bridge for the independent equation and native replay rigs.
#include "NTopologyGrowthLearner.h"
using Policy=NMSDK::NTopologyGrowthLearner;

extern "C" {
void* propose(int kind, int addr, int slot, int prefix, int lag) {
    if (kind<0 || kind>3) return nullptr;
    auto* p=new Policy;
    try {
        p->Propose(static_cast<Policy::Kind>(kind),addr,slot,prefix,lag);
        return p;
    } catch (...) { delete p; return nullptr; }
}
void release(Policy* p) { delete p; }
int delay(const Policy* p) { return p->Candidate().delay; }
int probe(Policy* p, int tick, int ref) {
    try {
        p->Observe(tick,ref);
        return p->Status()==Policy::State::Growing ? 0 :
               p->Status()==Policy::State::Checking ? 1 : 2;
    } catch (...) { return -1; }
}
int decision(Policy* p, double lo, double hi) {
    try { return p->Decide(Policy::Calibrate(lo,hi)); }
    catch (...) { return -1; }
}
double midpoint(double lo, double hi) {
    try {
        auto v=Policy::Calibrate(lo,hi);
        return v.feasible ? v.threshold : 0.;
    } catch (...) { return -1.; }
}
int prune(double lo, double hi, int c, int d, int a) {
    try { return Policy::KeepDeletion(lo,hi,c,d,a); }
    catch (...) { return -1; }
}
}

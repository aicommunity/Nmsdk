#include "NClassResponseLearner.h"
using L=NMSDK::NClassResponseLearner;
extern "C" {
L* start_line(int n,const int* ticks,int tolerance) {
    if (n<0 || n>1600 || (n && !ticks)) return nullptr;
    try {return new L(n?L::Train(ticks,ticks+n):L::Train{},tolerance);}
    catch (...) {return nullptr;}
}
void end_line(L* line) {delete line;}
int present(L* line,int n,const int* ticks) {
    if (!line || n<0 || (n && !ticks)) return -2;
    try {
        line->Observe(n?L::Train(ticks,ticks+n):L::Train{});
        return line->Done()?1:(line->Rejected()?-1:0);
    } catch (...) {return -2;}
}
int lengths(L* line,int size,int* dest) {
    if (!line || size<0 || !dest || line->Proposal().size()>static_cast<std::size_t>(size)) return -1;
    const auto& p=line->Proposal();
    std::copy(p.begin(),p.end(),dest);
    return static_cast<int>(p.size());
}
}
#ifdef CHECK_LINE
#include <cassert>
#include <iostream>
int main() {
    L silent({});
    assert(silent.Done() && silent.Committed().empty());
    L a({48,80},0);
    a.Observe({17});
    assert(a.Proposal()==L::Train{32});
    a.Observe({48});
    a.Observe({17,48});
    assert((a.Proposal()==L::Train{32,33}));
    a.Observe({48});
    a.Observe({48,81});
    assert((a.Proposal()==L::Train{32,64}));
    a.Observe({48,80});
    assert(a.Done() && a.Presentations()==6);
    L b({17,40});
    b.Observe({17});
    while (!b.Rejected()) b.Observe({17,40,41});
    assert(b.Committed()==b.Proposal() && b.Committed()==L::Train{1});
    L c({35});
    while (!c.Rejected()) c.Observe({c.Presentations()%2?36+4:30});
    assert(c.Presentations()==24);
    assert(!start_line(-1,nullptr,0));
    try {L bad({1,1});return 1;} catch (const std::invalid_argument&) {}
    try {a.Observe({});return 1;} catch (const std::logic_error&) {}
    std::cout<<"line growth, silence, protection, rollback and stop OK\n";
}
#endif

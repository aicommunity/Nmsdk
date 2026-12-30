#include "NIntervalResponseLearner.h"
using G=NMSDK::NIntervalResponseLearner;
extern "C" {
G* new_row(int n) {
    try {return new G(n);} catch (...) {return nullptr;}
}
void release_row(G* p) {delete p;}
int snapshot(G* p,int n,int* out) {
    if (!p || !out || static_cast<int>(p->Paths().size())!=n) return -1;
    std::copy(p->Paths().begin(),p->Paths().end(),out);
    return p->Rounds();
}
int advance_row(G* p,int n,const int* selected,const int* targets,const int* ticks) {
    if (!p || !selected || !targets || !ticks || n<2 || n>641) return -2;
    try {
        return p->Observe({selected,selected+n},{targets,targets+n},{ticks,ticks+n});
    } catch (...) {return -2;}
}
}
#ifdef CHECK_GRADIENT
#include <cassert>
#include <iostream>
int main() {
    G a(5);
    assert(a.Observe({1,3},{25,27},{17,17})==0);
    assert((a.Paths()==G::Row{1,2,3,4,5}));
    assert(a.Observe({1,3},{25,27},{18,20})==0);
    assert((a.Paths()==G::Row{8,9,10,11,12}));
    assert(a.Observe({1,3},{25,27},{25,27})==1 && a.Done());
    try {a.Observe({1,3},{25,27},{25,27});return 1;} catch (const std::logic_error&) {}
    G b(5);
    assert(b.Observe({0,2,4},{17,26,17},{17,17,17})==-1 && b.Rejected());
    G lost(5);
    assert(lost.Observe({1,3},{25,27},{17,-1})==-1);
    G over(5);
    while (!over.Rejected()) over.Observe({1,3},{1000,1000},{17,17});
    assert(over.Paths().back()<=641 && over.Rounds()<=32);
    G wrong(5);
    try {wrong.Observe({3,1},{25,27},{17,17});return 1;}
    catch (const std::invalid_argument&) {}
    assert(!new_row(0));
    std::cout<<"gradient, offset, unseen contacts, nonlinearity, overflow and stop OK\n";
}
#endif

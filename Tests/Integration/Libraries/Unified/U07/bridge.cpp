// Server experiment interface, exceptions never cross the C boundary.
#include "NLocalContactLearner.h"
using Local=NMSDK::NLocalContactLearner;

static Local::Train events(const int* p,int n) {
    if (n<0 || n>77 || (!p && n)) throw std::invalid_argument("train length");
    return n ? Local::Train(p,p+n) : Local::Train{};
}
extern "C" {
int change(const int* a,int na,const int* b,int nb,int spike,int* out) {
    try {
        auto d=Local::Difference(events(a,na),events(b,nb));
        out[0]=d.event; out[1]=d.offset; out[2]=d.measured;
        return Local::Vote(d,spike);
    } catch (...) { return -1; }
}
void* begin_local(int mode) {
    if (mode<0 || mode>2) return nullptr;
    try { return new Local(static_cast<Local::Rule>(mode)); }
    catch (...) { return nullptr; }
}
int current(const Local* p) { return p->Delay(); }
int observe(Local* p,int mode,int a,int b) {
    try {
        if (mode==0) p->ObserveDifference(a,b);
        else if (mode==1) p->ObserveDirection(a);
        else if (mode==2 && (a==0 || a==1)) p->ObserveReward(a!=0);
        else return -1;
        return static_cast<int>(p->Status());
    } catch (...) { return -1; }
}
void release_local(Local* p) { delete p; }
int protect(int mode,const int* a,int na,const int* b,int nb,int spike) {
    if (mode<0 || mode>2) return -1;
    try { return Local::Protect(static_cast<Local::Evidence>(mode),
                                events(a,na),events(b,nb),spike); }
    catch (...) { return -1; }
}
}

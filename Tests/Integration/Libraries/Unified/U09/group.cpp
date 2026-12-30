#include "NTemporalGroupLearner.h"
using G=NMSDK::NTemporalGroupLearner;
extern "C" int clusters(int tolerance,int n,const int* ids,const int* sizes,
                        int length,const int* events,int* labels) {
    if (n<=0 || length<=0 || !ids || !sizes || !events || !labels) return -1;
    try {
        G learner(tolerance);
        for (int i=0;i<n;++i) {
            if (sizes[i]<1 || sizes[i]>length) return -1;
            labels[i]=learner.Add(ids[i],G::Train(events,events+sizes[i]));
            events+=sizes[i];
            length-=sizes[i];
        }
        return length==0 ? 1 : -1;
    } catch (const std::logic_error&) {return 0;}
    catch (...) {return -1;}
}

#ifdef CHECK_GROUPS
#include <cassert>
#include <iostream>
int main() {
    G learner(24);
    assert(learner.Add(7,{10,100,200})==1);
    assert(learner.Add(7,{80,194,270})==1);
    assert(learner.Add(7,{10,125,200})==2);
    assert(learner.Add(8,{10,100,200})==3);
    G amb(24);
    amb.Add(7,{10,100});
    amb.Add(7,{10,140});
    try {amb.Add(7,{10,120});return 1;} catch (const std::logic_error&) {}
    G strict(0);
    assert(strict.Add(1,{30,151})==1);
    assert(strict.Add(1,{31,152})==1);
    assert(strict.Add(1,{30,152})==2);
    std::cout<<"group size, separation, offsets, ambiguity, address and zero tolerance OK\n";
}
#endif

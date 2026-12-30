#include "NSequentialPatternLearner.h"
using Policy=NMSDK::NSequentialPatternLearner;

extern "C" {
int pool_paths(int n,int* rows) {
    if (n<1 || !rows) return -1;
    try {
        Policy::Keys keys;
        for (int j=0;j<n;++j,rows+=2) keys.emplace_back(rows[0],rows[1]);
        rows-=2LL*n;
        auto out=Policy::Pool(std::move(keys));
        for (const auto& k:out) {
            *rows++=k.first;
            *rows++=k.second;
        }
        return static_cast<int>(out.size());
    } catch (...) { return -1; }
}
double admit(int n,const double* records) {
    if (n<1 || !records) return -1.;
    try {
        Policy p;
        for (int j=0;j<n;++j,records+=3) {
            if (records[0]!=0. && records[0]!=1.) return -1.;
            p.Present(records[0]==1.,records[1],records[2]);
        }
        return p.Threshold();
    } catch (...) { return -1.; }
}
}

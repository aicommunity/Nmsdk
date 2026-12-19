// Run with the same compiler as PulseLib. No application or XML dependencies.
#include "AutoPreset.h"
#include "Normalization.h"
#include <iostream>
#include <limits>
#include <cmath>
#include <stdexcept>
int main(int argc, char**) {
    int errors=0;
    auto check=[&](bool ok, const char* name) {
        std::cout << name << "," << (ok?"pass":"fail") << std::endl;
        if(!ok) ++errors;
    };
    PushParam p;
    p.T=0.01;
    p.tau=0.001;
    auto get=[&](std::vector<double> x) {
        p.pattern=x;
        Auto_Preset a; a.setFirstState(p);
        return a.getResult();
    };
    auto r=get({.1,.2});
    check(r.recomDendriteLength[1]==1,"calibration");
    check(std::fabs(peakTime(*p.tau,r.recom_T[0],int(r.recomDendriteLength[0]))-.1)<1e-12,"inverse");
    check(get({.1,.1}).recomDendriteLength==std::vector<double>({1,1}),"equal");
    check(get({0.,.001}).recomDendriteLength[0]==1,"exact-width");
    try {get({0.,.0009});check(false,"too-close");}
    catch (const std::invalid_argument&) {check(true,"too-close");}
    NormParams n;
    n.E=1.; n.tau=*p.tau; n.base={1./86e6,1.,1,1.e-9};
    auto z=normalize(n,r);
    check(z.details.size()==2 && z.details[1].ok,"calibration-norm");
    n.kMax=.001;
    auto h=normalize(n,r);
    check(!h.allOk && h.details[0].clamped && !h.details[0].ok,"unattainable");
    n.kMax=.999;
    n.base.g=1;
    check(!normalize(n,r).allOk,"invalid-conductance");
    if(argc>1) {
        auto reject=[&](const char* name){
            try { get({.1,.2}); check(false,name); }
            catch(const std::invalid_argument&) {check(true,name);}
        };
        p.vectorT=std::vector<double>{.01};
        reject("wrong-size");
        p.vectorT.reset();
        p.T=std::numeric_limits<double>::quiet_NaN();
        reject("nonfinite");
    }
    return errors?1:0;
}

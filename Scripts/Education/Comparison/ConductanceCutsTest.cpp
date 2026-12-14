// Compare sorted internal cuts with analytical times and explicit substeps.
#include "../../../Libraries/Nmsdk-PulseLib/Core/Article2022.h"
#include <iostream>
#include <stdexcept>
using namespace NMSDK::Article2022;
void check(bool ok) {
    if(!ok) throw std::runtime_error("conductance cut test failed");
}
int main() {
    Parameters p;
    check(!p.LocateConductanceCuts);
    p.Nsyn=3; p.SynapseSites={1,-1,1}; p.Mode=1;
    p.MaskInhibitionCoefficients={2.,4.,2.};
    p.UsePresynapticInhibition=true;
    p.PulseAmplitude=2.;
    p.LocateConductanceCuts=true;
    Neuron test,manual;
    check(test.reset(p));
    p.LocateConductanceCuts=false;
    check(manual.reset(p));
    const double high[]={2.,2.,2.},low[]={0.,0.,0.};
    auto same=[&] {
        check(std::abs(test.voltage()-manual.voltage())<1.e-14);
        for(int i=0;i<3;++i) check(std::abs(test.rho(i)-manual.rho(i))<1.e-14);
        for(int i=0;i<2;++i) check(std::abs(test.conductance(i)-manual.conductance(i))<1.e-20);
        check(test.first<0. && test.firstOff<0.);
    };
    double a=p.SecretionTC*std::log(4./3.), b=p.SecretionTC*std::log(2.);
    check(test.step(.001,high,3));
    check(manual.step(a,high,3) && manual.step(b-a,high,3) && manual.step(.001-b,high,3));
    same();
    check(test.conductance(0)==0. && test.conductance(1)==0.);
    a=p.DissociationTC*std::log(2.*test.rho(0));
    b=p.DissociationTC*std::log(4.*test.rho(1));
    check(a>0 && a<b && b<.005);
    check(test.step(.005,low,3));
    check(manual.step(a,low,3) && manual.step(b-a,low,3) && manual.step(.005-b,low,3));
    same();
    check(test.conductance(0)>0. && test.conductance(1)>0.);
    p.LocateConductanceCuts=true;
    p.IntegrationMethod=1;
    check(!test.reset(p));
    p.IntegrationMethod=0; p.LocateEvents=false;
    check(!test.reset(p));
    p.LocateEvents=true; p.Substeps=4;
    check(test.reset(p));
    p.Substeps=1;
    check(manual.reset(p));
    for(int k=0;k<200;++k) {
        const double *u=k%5?low:high;
        check(test.step(.001,u,3));
        for(int i=0;i<4;++i) check(manual.step(.00025,u,3));
        same();
    }
    std::cout << "202 state comparisons and two invalid configurations passed\n";
}

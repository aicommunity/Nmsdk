// CEUR-WS 1452, paper 1, Fig. 5. Saturated transmitter (rho=1).
#include "../../../Libraries/Nmsdk-PulseLib/Core/Article2022.h"
#include <iostream>
#include <iomanip>
#include <stdexcept>
using namespace NMSDK::Article2022;
int main() {
    std::cout << "panel,Rs_over_Rm,N,normalized_change,remaining,measured_change,abs_error\n" << std::setprecision(15);
    auto point=[](char panel,double r,int n) {
        Parameters p;
        p.Mode=1;
        p.Nsyn=n;
        p.SynapseResistance=r*p.MembraneResistance;
        Neuron neuron;
        if(!neuron.reset(p)) throw std::runtime_error("configuration");
        double one=1.;
        double fraction=n/(r+n);
        double h=.0001;
        while(h*(1+n/r)*(1+n/r)>.01) h/=2;
        for(double t=0;t<.3;t+=h) if(!neuron.step(h,&one,1)) throw std::runtime_error("step");
        double measured=1.+neuron.channel(0);
        if(std::abs(measured-fraction)>1.e-10) throw std::runtime_error("asymptote");
        std::cout<<panel<<','<<r<<','<<n<<','<<fraction<<','<<1.-fraction<<','<<measured<<','<<std::abs(measured-fraction)<<'\n';
    };
    for(int i=-20;i<=20;++i) point('a',std::pow(10.,i/20.),1);
    for(double r:{1.,10.})for(int n=1;n<=20;++n)point('b',r,n);
}

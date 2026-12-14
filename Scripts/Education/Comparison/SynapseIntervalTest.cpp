// Independent quadrature over constant-input pieces for NPulseSynapseEdges.
#include "../../../Libraries/Nmsdk-PulseLib/Core/SynapseInterval.h"
#include <iostream>
#include <stdexcept>
#include <vector>
#include <array>
using NMSDK::SynapseInterval;
void check(bool q) {if(!q) throw std::runtime_error("synaptic interval");}
int main() {
    int count=0;
    double maxErr=0.;
    const double up=.001,down=.01;
    for(double dt:{1.e-10,3.125e-5,.000125,.001,.004})
    for(double k:{0.,.2,1.,1.7,2.,5.})
    for(double begin:{0.,.1,.5,.75,1.})
    for(bool high:{false,true})
    for(auto bounds:std::vector<std::vector<double>>{{},{0.},{.125},{.5},{.999},{1.},{0.,.01},{.2,.7},{.95,1.}}) {
        double on=-1.,off=-1.;
        bool active=high;
        for(double x:bounds) {
            (active?off:on)=dt*x;
            active=!active;
        }
        SynapseInterval step;
        check(step.calculate(dt,up,down,k,high,active,on,off,begin));
        double t=0.,r=begin,mid=-1.,sum=0.;
        active=high;
        bounds.push_back(1.);
        for(double x:bounds) {
            double length=dt*x-t;
            auto at=[&](double v){return double(active)+(r-double(active))*std::exp(-v/(active?up:down));};
            auto g=[&](double v){double a=k*at(v);return k?std::max(0.,4.*a*(1.-a)):at(v);};
            if(t<=.5*dt && dt*x>=.5*dt)mid=g(.5*dt-t);
            if(length>0.) {
                double area=0.;
                constexpr int n=32768;
                for(int j=0;j<n;++j) area+=g((j+.5)*length/n);
                sum+=area*(length/dt)/n;
            }
            t=dt*x;
            r=at(length);
            active=!active;
        }
        check(std::abs(step.rho-r)<1.e-13 && std::abs(step.middle-mid)<1.e-13);
        maxErr=std::max(maxErr,std::abs(step.mean-sum));
        ++count;
    }
    std::cout<<count<<" intervals, worst quadrature difference "<<maxErr<<"\n";
    check(maxErr<1.e-7);
    SynapseInterval test;
    check(!test.calculate(1.,up,down,2.,false,true,-1.,-1.,0.));
    check(!test.calculate(1.,up,down,2.,false,false,.6,.5,0.));
    check(!test.calculate(1.,up,down,2.,false,false,.5,.5,0.));
    check(!test.calculate(1.,up,down,2.,false,true,1.01,-1.,0.));
    check(!test.calculate(1.,up,down,2.,false,true,-.1,-1.,0.));
    check(!test.calculate(1.,up,down,2.,false,true,NAN,-1.,0.));
    check(!test.calculate(1.,0.,down,2.,false,true,0.,-1.,0.));
    check(!test.calculate(1.,up,down,2.,false,true,0.,-1.,1.2));
    std::cout<<"8 invalid inputs rejected\n";
}

// Standalone checks for the conductance curve, without Rdk or the reference neuron.
#include "../../../Libraries/Nmsdk-PulseLib/Core/PulseProfile.h"
#include <iostream>
#include <stdexcept>
using NMSDK::PulseProfile;

namespace {
void require(bool ok) {
    if(!ok)throw std::runtime_error("PulseProfile invariant");
}
constexpr double h=1./32000;
constexpr double secret=.001,decay=.010,scale=1.e-8;
double fine(const PulseProfile &profile,double a,double b,double value,double drive,double r,double c) {
    // Independent RK4 on each smooth interval. Evaluate concentration
    // directly at the nodes, without the component's conductance routine.
    for(size_t j=0;j<profile.count;++j) {
        const auto &p=profile.pieces[j];
        const double left=std::max(a*h,p.a),right=std::min(b*h,p.b);
        if(left>=right)continue;
        const double dt=(right-left)/256.;
        auto rate=[&](double t,double x) {
            const double rho=p.u+(p.initial-p.u)*std::exp((p.a-t)/p.tau);
            const double z=profile.k*rho;
            const double g=profile.scale*(profile.k>0.?std::max(0.,4.*z*(1.-z)):rho);
            return (drive-(1.+g*r)*x)*(g+1./r)/c;
        };
        for(int i=0;i<256;++i) {
            const double t=left+i*dt;
            const double k1=rate(t,value);
            const double k2=rate(t+.5*dt,value+.5*dt*k1);
            const double k3=rate(t+.5*dt,value+.5*dt*k2);
            const double k4=rate(t+dt,value+dt*k3);
            value+=dt*(k1+2.*k2+2.*k3+k4)/6.;
        }
    }
    return value;
}
}
int main() {
    PulseProfile p;
    require(!p.calculate(0.,secret,decay,2.,scale,0.,false,-1.,-1.));
    require(!p.calculate(h,secret,decay,2.,scale,0.,false,-1.,.5*h));
    require(!p.calculate(h,secret,decay,2.,scale,0.,true,.5*h,.5*h));
    require(!p.calculate(h,secret,decay,2.,scale,0.,true,.2*h,.5*h));
    require(!p.calculate(h,secret,decay,2.,scale,0.,false,1.1*h,-1.));
    require(!p.calculate(h,secret,decay,2.,scale,0.,false,NAN,-1.));
    require(p.calculate(h,secret,decay,2.,scale,.499,true,-1.,-1.) && p.count==2);
    require(std::abs(p.pieces[0].b-secret*std::log(.501/.5))<1e-16);
    require(p.conductance(p.pieces[1],h)==0.);
    require(p.calculate(h,secret,decay,2.,scale,.501,false,-1.,-1.) && p.count==2);
    require(std::abs(p.pieces[0].b-decay*std::log(.501/.5))<1e-16);
    require(p.conductance(p.pieces[1],h)>0.);
    require(p.calculate(h,secret,decay,0.,scale,0.,false,-1.,-1.));
    require(std::abs(p.evolve(0.,1.,0.,1.,1.e7,1.e-9)+std::expm1(-h/.01))<1e-14);

    double largest=0.;
    size_t n=0;
    for(double k:{0.,.2,1.,2.})for(bool on:{false,true})
    for(double initial:{0.,.02,.35,.492,.499,.5,.501,.9,1.})
    for(double first:{-1.,0.,.18*h,.77*h,h})for(double second:{-1.,.89*h}) {
        if(second>=0. && (first<0. || first>=second))continue;
        require(p.calculate(h,secret,decay,k,scale,initial,on,on?second:first,on?first:second));
        require(p.count>0 && p.count<=6 && p.pieces[0].a==0. && p.pieces[p.count-1].b==h);
        for(size_t j=1;j<p.count;++j)require(p.pieces[j-1].b==p.pieces[j].a);
        for(double f:{0.,.356,1.}) {
            double x=p.evolve(0.,f,-.95,-1.,1.e7,1.e-9);
            double y=fine(p,0.,f,-.95,-1.,1.e7,1.e-9);
            x=p.evolve(f,1.,x,-2.7,1.e8,1.e-9);
            y=fine(p,f,1.,y,-2.7,1.e8,1.e-9);
            require(std::isfinite(x) && std::isfinite(y));
            largest=std::max(largest,std::abs(x-y));
            ++n;
        }
    }
    std::cout<<n<<" profiles with feedback, max difference "<<largest<<std::endl;
    require(n==1728 && largest<1.e-8);
}

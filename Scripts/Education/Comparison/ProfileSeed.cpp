// Initial guess for a pair of N05 experiments. No input from MATLAB or
// Article2022. Accept this guess only after exact replay through UNet.
#include "../../../Libraries/Nmsdk-PulseLib/Core/PulseProfile.h"
#include "../../../Libraries/Nmsdk-PulseLib/Core/SynapseInterval.h"
#include <iostream>
#include <iomanip>
#include <stdexcept>
#include <string>

namespace {
struct Edge {
    bool level=false;
    double rise=-1.,fall=-1.;
    bool operator==(const Edge&) const =default;
};
using NMSDK::PulseProfile;
struct Synapse {
    double rho=0.;
    bool prior=false;
    PulseProfile curve(double hz,Edge e,bool timed,double xi) {
        PulseProfile result;
        if(!result.calculate(1./hz,.001,.01,xi,1./1.e8,rho,
                             timed?prior:e.level,e.rise,e.fall)) throw std::runtime_error("profile");
        if(timed) {
            NMSDK::SynapseInterval s;
            if(!s.calculate(1./hz,.001,.01,xi,prior,e.level,e.rise,e.fall,rho))
                throw std::runtime_error("edges");
            rho=s.rho;
        } else {
            const double factor=-1./std::expm1(-.5/(hz*(e.level?.001:.01)));
            const double mid=e.level?rho+(1.-rho)/factor:rho-rho/factor;
            rho=mid+(mid-rho)*(1.-1./factor);
        }
        prior=e.level;
        return result;
    }
};
struct Segment {
    double left=0.,midpoint=0.,right=0.;
};
struct Channel {
    double start,hz;
    Segment input;
    const PulseProfile *profile=nullptr;
    bool cascade=false;
    double begin=0.,fb=0.;
    double at(double b) const {
        const double r=fb==0.?1.e7:1.e8;
        if(profile)return profile->evolve(begin,b,start,input.right-fb,r,1.e-9);
        if(!cascade) {
            const double ratio=(b-begin)*(1./r)/(hz*1.e-9);
            return start+(start-(input.right-fb))*std::expm1(-ratio);
        }
        const double h=(b-begin)/(hz*r*1.e-9);
        const auto drive=[&](double u) {
            const double t=begin+u*(b-begin);
            const auto [left,midpoint,right]=input;
            const double d=left+t*(right-left)+4.*t*(1.-t)*(midpoint-.5*(left+right));
            return (d-fb)*std::exp(h*(u-1.));
        };
        constexpr double z=.28867513459481288225;
        return start*std::exp(-h)+.5*h*(drive(.5-z)+drive(.5+z));
    }
};
struct Cell {
    Synapse syn[2];
    double dendrite[3][2]{},body[6]{},z=0.;
    bool high=false;
    double inputXi=.2,returnXi=2.;
    Edge step(double hz,bool motor,bool stimulus,Edge other) {
        const int n=motor?6:2;
        const double gain=motor?1.:1.7;
        Channel c[6]{};
        PulseProfile curves[2];
        for(int i=0;i<n;++i) {
            const double sign=i%2?1.:-1.;
            c[i]={body[i],hz,{sign,sign,sign}};
            c[i].fb=high?gain:0.;
            if(motor && i<2) {
                curves[i]=syn[i].curve(hz,i?other:Edge{stimulus},i!=0,i?returnXi:inputXi);
                for(int j=0;j<3;++j) {
                    Channel d{dendrite[j][i],hz,c[i].input,j?nullptr:&curves[i],j!=0};
                    c[i].input={d.start,d.at(.5),d.at(1.)};
                    dendrite[j][i]=c[i].input.right;
                }
                c[i].cascade=true;
            } else if(!motor && !i) {
                curves[i]=syn[i].curve(hz,other,true,2.);
                c[i].profile=&curves[i];
            }
        }
        Edge result;
        double begin=0.;
        auto drive=[&](double t) {
            const double fraction=t-begin;
            if(fraction==0.)return z;
            const double r=fraction/hz/.005;
            constexpr double nodes[]={.06943184420297371,.33000947820757187,.6699905217924281,.9305681557970262};
            constexpr double weights[]={.17392742256872693,.32607257743127305,.32607257743127305,.17392742256872693};
            double sum=0.;
            for(int i=0;i<4;i++) {
                double v=0.;
                for(int j=0;j<n;++j)v+=c[j].at(begin+fraction*nodes[i]);
                sum+=weights[i]*v*std::exp(r*(nodes[i]-1.));
            }
            sum*=2./n;
            return z*std::exp(-r)+r*sum;
        };
        auto crossed=[&](double x){return high?x<0.:x>=.001;};
        for(int edge=0;crossed(drive(1.));++edge) {
            if(edge>=2)throw std::runtime_error("excess transitions");
            double lo=begin,hi=crossed(z)?begin:1.;
            for(int j=0;j<32 && hi>lo;++j) {
                const double mid=(lo+hi)*.5;
                if(crossed(drive(mid)))hi=mid; else lo=mid;
            }
            z=drive(hi);
            high=!high;
            for(int j=0;j<n;++j) {
                c[j].start=c[j].at(hi);
                c[j].begin=hi;
                c[j].fb=high?gain:0.;
            }
            (high?result.rise:result.fall)=hi/hz;
            begin=hi;
        }
        z=drive(1.);
        for(int j=0;j<n;++j)body[j]=c[j].at(1.);
        result.level=high;
        return result;
    }
};
}
int main(int argc,char **argv) {
    if(argc!=3 && !(argc==4 && std::string(argv[3])=="--motor-xi"))return 1;
    const int hz=std::stoi(argv[1]),steps=std::stoi(argv[2]);
    if((hz!=8000 && hz!=16000 && hz!=32000) || steps<=0 || steps>29*hz/2)return 2;
    std::cout<<std::setprecision(17);
    Cell m,r;
    if(argc==4) { m.inputXi=.4; m.returnXi=.2; }
    for(int tick=0;tick<steps;++tick) {
        const int k=tick-15*hz/100;
        const bool active=k>=0 && k%(hz/50)<hz/1000;
        Edge guess{r.high};
        for(int trial=0;;++trial) {
            if(trial>=8)throw std::runtime_error("no self-consistent step");
            Cell nextM=m,nextR=r;
            const Edge out=nextM.step(hz,true,active,guess);
            const Edge back=nextR.step(hz,false,false,out);
            if(back==guess) {
                m=nextM;
                r=nextR;
                if(out.rise>=0. || out.fall>=0. || back.rise>=0. || back.fall>=0.)
                    std::cout<<tick<<' '<<out.level<<' '<<out.rise<<' '<<out.fall
                             <<' '<<back.level<<' '<<back.rise<<' '<<back.fall<<' '<<trial<<'\n';
                break;
            }
            guess=back;
        }
    }
}

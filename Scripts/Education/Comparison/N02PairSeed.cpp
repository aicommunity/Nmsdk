// Native-only predictor. Accept a schedule only after exact replay in UNet.
#include "../../../Libraries/Nmsdk-PulseLib/Core/SynapseInterval.h"
#include <iostream>
#include <iomanip>
#include <stdexcept>
#include <string>
#include <algorithm>
namespace {
struct Edge {
    bool level=false;
    double rise=-1.,fall=-1.;
    bool operator==(const Edge&) const =default;
};
struct Channel {
    double start,hz,left,right,g,fb,begin=0.;
    double at(double b) const {
        const double r=fb==0.?1.e7:1.e8;
        const double target=(left+.5*(begin+b)*(right-left)-fb)/(1.+g*r);
        const double ratio=(b-begin)*(1.+g*r)*(g+1./r)/(hz*1.e-9);
        return start+(start-target)*std::expm1(-ratio);
    }
};
struct Cell {
    double rho=0.,external=0.,dendrite[3][2]{},body[12]{},z=0.;
    bool prior=false,high=false;
    Edge step(double hz,bool six,bool first,bool stimulus,Edge other) {
        const int n=six?12:2;
        const double gain=six?.7:2.,xi=six?2.:1.;
        NMSDK::SynapseInterval s;
        if(!s.calculate(1./hz,.001,.01,xi,prior,other.level,other.rise,other.fall,rho))
            throw std::runtime_error("inconsistent edge");
        prior=other.level;
        rho=s.rho;
        const double incoming=s.mean/1.e8;
        const double factor=-1./std::expm1(-.5/(hz*(stimulus?.001:.01)));
        const double mid=stimulus?external+(1.-external)/factor:external-external/factor;
        external=mid+(mid-external)*(1.-1./factor);
        const double ext=4.*xi/1.e8*std::max(0.,1.-xi*mid)*mid;
        double conductance[3]{};
        if(first)conductance[six?1:0]=ext;
        conductance[six?(first?0:1):(first?1:2)]=incoming;
        Channel c[12]{};
        for(int i=0;i<n;++i) {
            double left=i%2?1.:-1.,right=left;
            if(i<2)for(int j=0;j<3;++j) {
                Channel d{dendrite[j][i],hz,left,right,i?0.:conductance[j],0.};
                left=d.start;
                right=dendrite[j][i]=d.at(1.);
            }
            c[i]={body[i],hz,left,right,!six && i==1?incoming:0.,high?gain:0.};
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
    if(argc!=3)return 1;
    const int hz=std::stoi(argv[1]),steps=hz;
    if(hz!=32000 && hz!=64000 && hz!=128000)return 2;
    std::cout<<std::setprecision(17);
    Cell m,r;
    const bool six=std::string(argv[2])=="Six";
    if(!six && std::string(argv[2])!="Long")return 2;
    for(int tick=0;tick<steps;++tick) {
        const int k=tick-15*hz/100;
        const bool active=k>=0 && k<hz/1000;
        Edge guess{r.high};
        for(int trial=0;;++trial) {
            if(trial>=8)throw std::runtime_error("no self-consistent step");
            Cell nextM=m,nextR=r;
            const Edge out=nextM.step(hz,six,true,active,guess);
            const Edge back=nextR.step(hz,six,false,false,out);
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

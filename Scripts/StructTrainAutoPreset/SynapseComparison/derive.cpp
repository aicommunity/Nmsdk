#include <iostream>
#include <iomanip>
#include <cmath>
#include <cassert>
#include "AutoPreset.h"
#include "Normalization.h"
int main() {
    std::string id;
    std::cout << std::setprecision(17)
              <<"key,input,scheme,D,T,S,R,C,ref,amp,ok,clipped\n";
    while(std::cin>>id) {
        PushParam p;
        p.tau=.001; p.R=1.e7; p.C=1.e-9;
        std::vector<double> x(5);
        for(double& v:x) if(!(std::cin>>v)) return 2;
        p.pattern=x;
        Auto_Preset a; a.setFirstState(p);
        auto rec=a.getResult();
        NormParams cfg;
        cfg.E=1.; cfg.tau=*p.tau; cfg.base={1./86e6,1.,1,1.e-9};
        auto old=normalize(cfg,rec);
        for(double step:{1./86e6,1./1.e9}) {
            cfg.addedConductance=step;
            auto res=normalize(cfg,rec);
            for(int j=0;j<5;++j) {
                auto &u=res.details[j];
                if(step==cfg.base.g) assert(u.n==old.details[j].n && u.C_m==old.details[j].C_m && u.R_m==old.details[j].R_m);
                const double G=cfg.base.g+(u.n-1)*step;
                assert(std::abs(u.C_m/(G+1/u.R_m)-u.T)<1.e-13);
                assert(std::abs(G*u.T/u.C_m-u.k)<1.e-13);
                assert(std::abs(G-u.k*cfg.base.C_m/u.T)<=.500001*step);
                if(j==4)assert(u.n==1);
                cfg.exactRC=false;
                auto b=normalizeDendrite(cfg,u.N,u.T);
                assert(b.n>0 && b.R_m>0 && b.k<1.);
                assert(std::abs(b.C_m/(cfg.base.g+(b.n-1)*step+1/b.R_m)-u.T)<1.e-13);
                cfg.exactRC=true;
                std::cout<<id<<","<<j+1<<","<<(step==cfg.base.g?"Equal":"Mixed")<<","<<u.N<<","<<u.T<<","<<u.n
                         <<","<<u.R_m<<","<<u.C_m<<","<<u.ampRef<<","<<u.ampAchieved<<","<<u.ok<<","<<u.clamped<<"\n";
            }
        }
        cfg.addedConductance=-1;
        assert(!normalize(cfg,rec).allOk);
    }
}

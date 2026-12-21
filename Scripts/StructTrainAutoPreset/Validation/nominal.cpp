// Independent cold invocation to distinguish the first recommendation from subsequent rebuilds.
#include <iostream>
#include <iomanip>
#include "AutoPreset.h"
#include "Normalization.h"
int main() {
    std::string id;
    std::cout<<std::setprecision(17);
    while(std::cin>>id) {
        std::vector<double> x(5);
        for(double& v:x) if(!(std::cin>>v)) return 2;
        PushParam p;
        p.tau=.001; p.pattern=x; p.R=1.e7; p.C=1.e-9;
        Auto_Preset a; a.setFirstState(p);
        auto r=a.getResult();
        NormParams n;
        n.E=1.; n.tau=*p.tau; n.base={1./86e6,1.,1,1.e-9};
        auto z=normalize(n,r);
        for(int j=0;j<5;++j) {
            auto &u=z.details[j];
            std::cout<<id<<","<<j+1<<","<<r.recomDendriteLength[j]<<","<<r.recom_T[j]<<","<<u.n
                     <<","<<u.R_m<<","<<u.C_m<<","<<u.ampRef<<","<<u.ampAchieved<<","<<u.relErr<<","<<u.ok<<"\n";
        }
    }
}

// D338/A278. Estimate response to opposite shifts only from the six training neighbours.
// No held-out input, no update of the model, no fitted coefficients.
#include "PacketBaselines.h"
#include <iostream>
#include <iomanip>
using namespace NMSDK::TimeLearner::ShortPacket;
int main() {
    Packet t;
    std::cout<<std::setprecision(17);
    while(std::cin>>t[0]>>t[1]>>t[2]>>t[3]) {
        Baseline::Model m;
        double level;
        std::cin>>level>>m.dendrite;
        if(m.dendrite) {
            auto& b=m.b;
            std::cin>>b.site>>b.length>>b.extension>>b.contacts>>b.resistance>>b.sharedResistance
                    >>b.middle>>b.distal;
        } else {
            for(auto& d:m.a.delays)std::cin>>d;
            for(auto& r:m.resistance)std::cin>>r;
            std::cin>>m.a.gain>>m.a.turnOn;
        }
        check(bool(std::cin) && level>0 && level<1 && valid(t),"invalid forecast");
        const auto p=stabilityPanel(t);
        auto v=[&](int i,int dx,int dy){
            check(p[i][1]==t[1]+dx && p[i][2]==t[2]+dy,"training order");
            const auto y=Baseline::signal(m,p[i]);
            return y[peak(y,i?0:520)];
        };
        double y=v(0,0,0), xp=v(3,1,0), xm=v(1,-1,0), yp=v(2,0,1), ym=v(4,0,-1);
        double plus=v(7,1,1)-xp-yp+y, minus=v(5,-1,-1)-xm-ym+y;
        double h=.5*(plus+minus);
        std::cout<<y<<" "<<plus<<" "<<minus<<" "<<xp+ym-y-h<<" "<<xm+yp-y-h<<" "<<level<<"\n";
    }
}

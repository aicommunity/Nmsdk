#include "AutonomousShortPacket.h"
#include <iostream>
#include <iomanip>
using namespace NMSDK::TimeLearner::ShortPacket;
int main() {
    Packet t{20,210,461,520};
    auto src=transmitter(t,1400);
    auto design=initial(t,src);
    std::vector<Projection> hist;
    auto prev=trainBranch(t,&hist);
    check(prev.site==16 && design.start.site==15,"D303 fixture");
    auto it=std::find_if(hist.begin(),hist.end(),[](auto p){return p.site==16;});
    check(it!=hist.begin() && it!=hist.end(),"missing relocation");
    Point x=(it-1)->position;
    auto p=panel(t);
    auto eval=[&](Point q) {
        auto b=layout(design,src,q);
        auto single=response(b,src,true);
        int k=peak(single,design.anchor-6,design.anchor+7);
        Separation sep;
        std::cout<<std::setprecision(17)<<q[2]<<","<<b.sharedResistance<<","<<b.middle<<","<<k-design.anchor<<","<<single[k]-design.reference;
        for(int i=0;i<7;++i) {
            auto v=response(b,transmitter(p[i],1400));
            sep.observe(v,i);
            std::cout<<","<<sep.high-v[peak(v,0,i?1400:520)];
        }
        std::cout<<","<<sep.worst<<","<<sep.high-sep.low<<"\n";
        return sep.high-sep.low;
    };
    std::cout<<"gain_step,shared_R,middle,offset,residual,early,b_early,c_late,b_late,c_early,joint,foil,limiter,gap\n";
    auto q=x; q[2]+=.0001;
    auto g=eval(x), slope=(eval(q)-g)/.0001;
    check(std::abs(slope)>1e-12,"zero sensitivity");
    x[2]=std::clamp(x[2]+(2e-7-g)/slope,0.,2.);
    eval(x);
}

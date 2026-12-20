// S25: pre-decision measurements only. No test inputs, classifier or parameter search.
#include "PacketBaselines.h"
#include <iostream>
#include <iomanip>
#include <string>
using namespace NMSDK::TimeLearner::ShortPacket;
namespace B=Baseline;
void inspect(const std::string& tag, Packet t, const B::Model& m) {
    auto p=stabilityPanel(t);
    const auto& b=m.b;
    auto s=B::measure(m,t,Samples);
    check(s.worst>0,"not a training foil");
    Packet u=p[s.worst];
    auto x=transmitter(t,1600);
    auto y=transmitter(u,1600);
    Branch proximal;
    proximal.site=1;
    auto ref=response(proximal,x,true);
    int anchor=peak(ref,520);
    auto solo=response(b,x,true);
    int k=peak(solo,anchor-20,anchor+21);
    auto target=response(b,x),other=response(b,y);
    int tk=peak(target,520),ok=peak(other);
    check(std::abs(s.high-target[tk])<1e-12 && std::abs(s.low-other[ok])<1e-12,"full window");
    std::cout<<tag<<" geometry "<<b.site<<" "<<b.length<<" "<<b.contacts<<" "<<b.extension
             <<" anchor "<<anchor<<" isolated "<<k<<" offset "<<k-anchor<<" limiter "<<s.worst
             <<" t_peak "<<tk<<" other_peak "<<ok<<" gap "<<s.high-s.low<<"\n";
    // Linear split of the drive under the same shunting terms as the whole train.
    for(auto q:{t,u}) {
        auto z=transmitter(q,1600);
        auto all=response(b,z);
        int tick=q==t?tk:ok;
        const double tip=response(b,z,false,true)[tick];
        auto middleOnly=z;
        std::fill(middleOnly.begin(),middleOnly.end(),0.);
        for(int j=b.length;j>=0;--j) {
            double gain=j==b.site ? b.contacts*1.e7/b.resistance :
                j==b.length ? 1.e7/b.sharedResistance : (j==1 ? 1.e7/86.e6 : 0.);
            double scale=j>=2 && j<=b.site ? b.middle : j>b.site ? b.distal : 1;
            double v=0;
            for(int i=0;i<1600;i++) {
                double h=1+gain*z[i];
                v+=(.2/scale)*h*(middleOnly[i]+(j==b.site?gain*z[i]:0)-h*v);
                middleOnly[i]=v;
            }
        }
        check(!b.extension,"unsupported split");
        std::cout<<(q==t?"target":"foil")<<" "<<q[1]<<" "<<q[2]<<" total "<<all[tick]
                 <<" distal "<<tip<<" middle "<<middleOnly[tick]<<" near "
                 <<all[tick]-middleOnly[tick]-tip<<"\n";
    }
}
int main() {
    std::cout<<std::setprecision(17);
    for(Packet t : {Packet{20,62,394,520}, Packet{20,297,438,520}, Packet{20,382,466,520}}) {
        auto d=B::fit(t,false,1);
        check(d.model.b.resistance==86000000 && d.model.b.sharedResistance==86000000 &&
              d.model.b.middle==1 && d.model.b.distal==1,"nominal D-S");
        inspect("D-S",t,d.model);
        for(bool recover:{false,true}) {
            std::vector<Projection> history;
            Branch b;
            try {
                b=trainBranch(t,&history,recover);
            } catch(const std::invalid_argument& e) {
                std::cout<<"stopped "<<recover<<" "<<e.what()<<"\n";
                check(t[1]==382 && history.size()==14,"unexpected refusal");
                for(const auto& p:history)
                    std::cout<<"step "<<p.site<<" "<<p.peakTick<<" "<<p.limitingPanel<<" "
                             <<p.limitingTick<<" "<<p.projectedTick<<" "<<p.isolatedOffset<<" "
                             <<p.gap<<" "<<p.position[0]<<" "<<p.position[1]<<" "<<p.position[2]<<"\n";
                continue;
            }
            if(recover)refineBranch(t,b);
            B::Model full;
            full.dendrite=true;
            full.b=b;
            inspect(recover?"D-full":"D-RC",t,full);
            if(!recover && t[1]==297) {
                check(b.length==d.model.b.length && b.site==d.model.b.site &&
                      b.contacts==d.model.b.contacts,"geometry mismatch");
                full.b.middle=full.b.distal=1;
                inspect("D-resistance-only",t,full);
            }
        }
        auto a=B::fit(t,true,1);
        auto transitions=stem(t,a.model.a);
        auto shapes=stabilityPanel(t);
        std::cout<<"A-S";
        for(int i=1;i<8;i++)if(stem(shapes[i],a.model.a).rise==transitions.rise)
            std::cout<<" collision "<<i;
        std::cout<<"\n";
    }
}

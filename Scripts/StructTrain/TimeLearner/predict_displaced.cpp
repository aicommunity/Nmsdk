// D424. Predict the training decision and check calibration separately.
// No recognition inputs. As a cross-check, recompute the initial proposal
// in each procedure instead of using the reuse path from the controller.
#include "PacketTransfer.h"
#include <iostream>
#include <iomanip>
#include <sstream>
using namespace NMSDK::TimeLearner::ShortPacket;
int main() {
    auto packet=[](){
        Packet q{};
        for(int& i:q)check(bool(std::cin>>i),"ticks");
        check(valid(q),"input");
        return q;
    };
    const auto t=packet();
    std::array<Packet,16> calib;
    for(auto& q:calib)q=packet();
    Selective::Banks banks{};
    auto first=Selective::splitContacts(t,banks);
    const auto& m=first.model;
    const auto& b=m.b;
    auto s=first.quality.final;
    int stage=9;
    std::cout<<std::setprecision(17);
    std::cout<<"initial "<<s.low<<" "<<s.high<<" "<<s.worst<<" "<<m.acceptedEdits<<"\n";
    Transfer::Fit f;
    Transfer::Displacement moved;
    try {
        if(!banks[0] && (b.extension || b.contacts!=1))
            throw std::invalid_argument("packet_fixed_geometry");
        const auto g=stabilityPanel(t)[s.worst];
        const int d=g[1]-t[1];
        if(s.high-s.low<=2*Reserve && std::abs(d)==1 && d==g[2]-t[2]) {
            stage=14;
            try {f=Transfer::fit(t);}
            catch(const Transfer::EmptyInterval&) {
                stage=16;
                auto r=Transfer::translate(t);
                f=r.fit;
                std::cout<<"translation "<<r.origin<<" "<<r.steps<<" "<<r.corrected<<"\n";
            }
            const auto& x=f.layout;
            std::cout<<"layout "<<x.site<<" "<<x.length<<" "<<x.direction<<" "<<x.moved;
            if(stage==16)std::cout<<" "<<x.mid();
            std::cout<<"\n";
            s=f.quality.final;
        } else if(Transfer::singleShift(first)) {
            const auto v=Transfer::displace(t,first);
            stage=18;
            moved=v.layout;
            s=v.quality.final;
            std::cout<<"placement "<<b.length<<" "<<b.site<<" "
                     <<moved.tip.quarters<<" "<<moved.mid.quarters<<"\n";
            std::cout<<"estimates "<<v.tip<<" "<<v.middle<<"\n";
        } else if(banks[0]) {
            const auto p=first.quality.initial;
            auto lim=stabilityPanel(t)[p.worst];
            const int dx=lim[1]-t[1],dy=lim[2]-t[2];
            std::cout<<"position "<<b.site-std::min(dy,0)<<" "
                     <<(dx?b.length-std::min(dx,0):b.extension)<<" "<<dy<<" "<<dx<<"\n";
            std::cout<<"original "<<p.low<<" "<<p.high<<" "<<p.worst<<"\n";
        } else std::cout<<"unsplit "<<b.site<<" "<<b.length<<" "<<first.quality.proposals<<"\n";
    } catch (const std::invalid_argument& e) {
        std::cout<<"refused "<<e.what()<<"\n";
        return 2;
    }
    std::cout<<"selected "<<stage<<"\ntraining "<<s.low<<" "<<s.high<<" "<<s.worst<<"\n";
    if(s.high-s.low<=2*Reserve) {std::cout<<"refused training gap\n";return 2;}
    for(int i=0;i<16;++i) {
        auto y=stage==18?Transfer::displacedSignal(calib[i],moved).y:
               stage!=9?Transfer::signal(f.layout,calib[i]).y:
               banks[0]?Selective::bankResponse(b,banks,calib[i]):Baseline::signal(m,calib[i]);
        s.observe(y,16+i);
    }
    if(s.high-s.low<=2*Reserve){std::cout<<"refused packet_calibration_gap\n";return 2;}
    std::cout<<"accepted "<<s.threshold()<<"\n";
}

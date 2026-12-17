// Report initial timing and stem collisions before any stability refinement.
// No assignment of new learner parameters, no calibration or test data.
#include "AutonomousShortPacket.h"
#include <iostream>
using namespace NMSDK::TimeLearner::ShortPacket;

int main(int argc,char** argv) {
    if(argc!=3) return 1;
    Packet t{20,std::stoi(argv[1]),std::stoi(argv[2]),520};
    auto p=panel(t);
    const auto src=transmitter(t,1400);
    Branch b;
    b.site=1;
    auto ref=response(b,src,true);
    int third=peak(ref,t[2],520), anchor=peak(ref,520,int(ref.size()));
    b.site=1+(anchor-third+1)/4;
    std::cout<<"reference "<<third<<" "<<anchor<<"\n";
    for(int pass=0;pass<2;++pass) {
        auto y=response(b,src,true);
        int k=peak(y,anchor-6,anchor+7);
        std::cout<<"site "<<b.site<<" window_peak "<<k<<" offset "<<k-anchor
                 <<" local_peaks";
        for(int j=anchor-40;j<=anchor+40;++j)
            if(y[j]>std::max(y[j-1],y[j+1])) std::cout<<" "<<j;
        std::cout<<"\n";
        if(std::abs(k-anchor)<=2) break;
        b.site+=k>anchor?-1:1;
    }
    Axon a;
    auto goal=stem(t,a).rise;
    for(const auto& row:p) {
        auto r=stem(row,a).rise;
        std::cout<<"input "<<row[1]<<" "<<row[2]<<" stem";
        for(auto k:r) std::cout<<" "<<k;
        std::cout<<" collision "<<(row!=t && r==goal)<<"\n";
    }
}

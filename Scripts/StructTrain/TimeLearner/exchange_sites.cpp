// Compare two paths between two frozen assignments. Training data only.
#include "PacketStability.h"
#include <iostream>
#include <iomanip>
using namespace NMSDK::TimeLearner::ShortPacket;
int main(int argc,char** argv) {
    Packet target;
    for(int& i:target)check(bool(std::cin>>i),"target");
    const auto panel=stabilityPanel(target);
    std::cout<<std::setprecision(17);
    Branch b;
    check(bool(std::cin>>b.site>>b.length>>b.resistance>>b.sharedResistance>>b.middle>>b.distal)
          && b.site>1 && b.length>b.site && b.length<=512 && b.resistance>0
          && b.sharedResistance>0 && b.middle>0 && b.distal>0,"branch");
    b.contacts=1;
    b.extension=0;
    if(argc==2 && std::string(argv[1])=="cal") {
        for(int i=0;i<16;++i) {
            Packet q;
            for(int& j:q)check(bool(std::cin>>j),"calibration");
            check(valid(q),"invalid control");
            auto y=response(b,transmitter(q,Samples));
            std::cout<<y[peak(y)]<<'\n';
        }
        return 0;
    }
    for(auto& row:panel) {
        auto y=response(b,transmitter(row,Samples));
        int a=peak(y,0,520),z=peak(y,520);
        std::cout<<a<<' '<<y[a]<<' '<<z<<' '<<y[z]<<'\n';
    }
}

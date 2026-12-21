// Compare two paths between two frozen assignments. Training data only.
#include "PacketStability.h"
#include <iostream>
#include <iomanip>
using namespace NMSDK::TimeLearner::ShortPacket;
int main() {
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
    for(auto& row:panel) {
        auto y=response(b,transmitter(row,Samples));
        int a=peak(y,0,520),z=peak(y,520);
        std::cout<<a<<' '<<y[a]<<' '<<z<<' '<<y[z]<<'\n';
    }
}

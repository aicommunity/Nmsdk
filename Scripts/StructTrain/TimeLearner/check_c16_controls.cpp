// D324. One geometry substitution in an archived failed D323 model.
#include "PacketStability.h"
#include <iostream>
#include <iomanip>
using namespace NMSDK::TimeLearner::ShortPacket;
int main() {
    Packet t;
    Branch b;
    for(int& i:t)check(bool(std::cin>>i),"target");
    std::cin>>b.site>>b.length>>b.contacts>>b.resistance>>b.sharedResistance;
    check(bool(std::cin) && t==Packet{20,62,394,520} && b.length==115 && b.site==32 &&
          b.contacts==2 && b.resistance==86000000 && b.sharedResistance==79056144,"D324");
    std::cout<<std::setprecision(17);
    Separation s;
    int i=0;
    for(auto packet:stabilityPanel(t)){
        auto v=response(b,transmitter(packet,Samples));
        int k=peak(v,i?0:520);
        std::cout<<i<<" "<<packet[1]<<" "<<packet[2]<<" "<<k<<" "<<v[k]<<"\n";
        s.observe(v,i++);
    }
    std::cout<<"gap "<<s.high-s.low<<" "<<s.worst<<" "<<s.high<<" "<<s.low<<"\n";
}

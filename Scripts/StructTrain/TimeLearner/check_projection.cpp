// The training set only. The first stage is measured separately by split_contacts.
// Reconstruct the original robust projection with its actual termination point.
#include "PacketSelective.h"
#include <iostream>
#include <iomanip>
#include <string>
using namespace NMSDK::TimeLearner::ShortPacket;
int main(int argc, char** argv) {
    Packet q{};
    for(int& i:q)check(bool(std::cin>>i),"ticks");
    check(valid(q),"target");
    if(argc==2 && std::string(argv[1])=="collision") {
        Packet ref{},other{};
        std::cout<<"collision "<<Restricted::collision(q,ref,other)<<"\n";
        return 0;
    }
    std::vector<Projection> history;
    try {
        auto b=trainBranch(q,&history,true);
        const auto s=refineBranch(q,b).final;
        std::cout<<std::setprecision(17)<<"steps "<<history.size()<<"\n";
        std::cout<<"settings 1 "<<b.site<<" "<<b.length<<" "<<b.extension<<" "<<b.contacts<<" "
                 <<b.resistance<<" "<<b.sharedResistance<<" "<<b.middle<<" "<<b.distal<<"\n";
        std::cout<<"training "<<s.low<<" "<<s.high<<" "<<s.worst<<"\n";
    } catch (const std::invalid_argument& e) {
        std::cout<<"steps "<<history.size()<<"\nrefused "<<e.what()<<"\n";
        return 2;
    }
}

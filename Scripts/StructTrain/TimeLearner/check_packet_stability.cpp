#include "PacketStability.h"
#include <iostream>
#include <string>
#include <iomanip>
using namespace NMSDK::TimeLearner::ShortPacket;
int main(int argc,char** argv){
    if(argc!=3 && (argc!=4 || std::string(argv[3])!="--recover"))return 1;
    const bool recover=argc==4;
    Packet t{20,std::stoi(argv[1]),std::stoi(argv[2]),520};
    for(int method:{0,1}) {
        try {
            Stability s;
            if(method) {
                auto a=trainAxon(t,recover);
                s=refineAxon(t,a);
            } else {
                auto b=trainBranch(t,nullptr,recover);
                s=refineBranch(t,b);
            }
            std::cout<<std::setprecision(17)<<method<<" "<<s.initial.low<<" "<<s.initial.high<<" "<<s.final.low<<" "<<s.final.high<<" "<<s.initial.worst<<" "<<s.final.worst<<" "<<s.proposals<<"\n";
        } catch(const std::exception& e){std::cout<<method<<" error "<<e.what()<<"\n";}
    }
}

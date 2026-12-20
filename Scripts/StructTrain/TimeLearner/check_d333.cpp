// D333. Use only a recorded target until the optional calibration pass.
#include "PacketSelective.h"
#include <iostream>
#include <iomanip>
using namespace NMSDK::TimeLearner::ShortPacket;
int main(int argc,char**) {
    std::cout<<std::setprecision(17);
    Packet t;
    while(std::cin>>t[0]>>t[1]>>t[2]>>t[3]){
        const auto src=transmitter(t,1400);
        const auto b=initial(t,src,true);
        const auto p=stabilityPanel(t);
        std::vector<Projection> hist;
        try{trainBranch(t,&hist,true);}catch(const std::invalid_argument&){}
        std::cout<<"study "<<t[1]<<" "<<t[2]<<" ";
        if(hist.size()<2){std::cout<<"strict "<<hist.size()<<"\n";continue;}
        const auto& u=hist[0]; const auto& v=hist[1];
        const auto q=layout(b,src,v.position);
        const auto g=Restricted::gaps(q,p);
        bool test=b.start.contacts==2 && !b.start.extension && t[2]-t[1]>60 &&
            u.limitingPanel>=6 && u.gap<=0 && u.thirdGap<=0 && v.thirdGap<=0 &&
            v.position[1]>=.04998*(b.start.length-b.start.site) && v.isolatedOffset < -2;
        std::cout<<test<<" "<<u.limitingPanel<<" "<<v.limitingPanel<<" "
                 <<u.thirdGap<<" "<<v.thirdGap<<" "<<g[3]<<" "<<v.isolatedOffset<<"\n";
        if(!test)continue;
        try {
            auto a=balanceInnerContacts(t,b.anchor,b.thirdTick,b.reference);
            auto f=refineBranch(t,a);
            auto s=f.final;
            std::cout<<"pair "<<a.site<<" "<<a.length<<" "<<a.contacts<<" "<<a.resistance<<" "
                     <<a.sharedResistance<<" "<<a.middle<<" "<<a.distal<<" "<<a.isolatedOffset<<" "
                     <<a.amplitudeError<<" "<<s.high-s.low<<" "<<s.worst<<" "<<Stability::margin(s)<<"\n";
            if(argc>1){
                Packet row;
                for(int i=0;i<16;++i){
                    for(int& k:row)check(bool(std::cin>>k),"calibration");
                    s.observe(response(a,transmitter(row,Samples)),i+8);
                }
                std::cout<<"level "<<s.threshold()<<"\n";
            }
        }catch(const std::invalid_argument& e){std::cout<<"refused "<<e.what()<<"\n";}
    }
}
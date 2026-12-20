// D336/A276. Predict a single rescue and test stem interventions on training rows only.
#include "PacketSelective.h"
#include <iostream>
#include <iomanip>
#include <string>
using namespace NMSDK::TimeLearner::ShortPacket;

void branch(Packet t) {
    std::vector<Projection> hist;
    int step=0;
    Branch b;
    Stability q;
    try {
        b=trainBranch(t,&hist,true,Coupling::Early);
    } catch (const ProjectionBudget&) {
        b=Selective::recoverState(t,hist,step);
    }
    if(!step)q=refineBranch(t,b);
    else {
        Baseline::Model m;
        m.dendrite=true;
        m.b=b;
        q.initial=q.final=Baseline::measure(m,t,Samples);
        check(q.final.high-q.final.low>2*Reserve,"rescue gap");
        const auto guard=earlyMaximum(stabilityPanel(t)[6],b);
        q.final.observe(Baseline::signal(m,guard),8);
        const auto omitted=prefixFit(t,b).omitted;
        if(omitted>q.final.low){q.final.low=omitted;q.final.worst=11;}
        q.finish();
    }
    std::cout<<"branch "<<hist.size()<<" "<<step<<" "<<b.paired<<" "<<b.isolatedOffset<<" "
             <<b.site<<" "<<b.length<<" "<<b.resistance<<" "<<b.sharedResistance<<" "
             <<b.middle<<" "<<b.distal<<" "<<q.final.low<<" "<<q.final.high<<" "<<q.final.worst<<"\n";
}
void axon(Packet t) {
    const auto fit=Selective::routedStem(t);
    const auto& a=fit.model.a;
    const auto rise=stem(t,a).rise;
    const auto panel=stabilityPanel(t);
    auto test=[&](Baseline::Model m,const char* tag){
        const auto onset=stem(t,m.a).rise;
        int same=0;
        for(int i=1;i<8;i++)if(stem(panel[i],m.a).rise==onset){same=i;break;}
        const auto fixed=Baseline::measure(m,t,Samples);
        // Keep the accepted integer correction when recomputing the nominal synchrony.
        for(int j=0;j<4;j++)m.a.delays[j]+=(onset[3]-onset[j])-(rise[3]-rise[j]);
        const auto sync=Baseline::measure(m,t,Samples);
        std::cout<<tag<<" "<<same<<" "<<fixed.high-fixed.low<<" "<<fixed.worst<<" "
                 <<sync.high-sync.low<<" "<<sync.worst<<"\n";
    };
    test(fit.model,"fit");
    if(!fit.collision)return;
    auto q=fit.model;
    q.a.gain=Axon{}.gain;
    test(q,"nominal_feedback");
    q=fit.model;
    q.a.turnOn=Axon{}.turnOn;
    test(q,"nominal_level");
}
int main(int argc,char** argv){
    check(argc==2 && (std::string(argv[1])=="A" || std::string(argv[1])=="D"),"method");
    std::cout<<std::setprecision(17);
    Packet t;
    while(std::cin>>t[0]>>t[1]>>t[2]>>t[3]){
        check(valid(t),"packet");
        std::cout<<"target "<<t[1]<<" "<<t[2]<<"\n";
        if(argv[1][0]=='D')branch(t);else axon(t);
    }
}

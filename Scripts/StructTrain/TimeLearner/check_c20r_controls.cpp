// D331 and A272. Inputs are the original training and calibration rows only.
// This diagnostic can also run against PulseLib before the C20R change.
#include "PacketRestricted.h"
#include <iostream>
#include <iomanip>
using namespace NMSDK::TimeLearner::ShortPacket;
Packet readInput() {
    Packet q;
    for(int& i:q)check(bool(std::cin>>i),"input");
    check(valid(q),"packet");
    return q;
}
int main(int argc,char** argv){
    check(argc==2,"D or A");
    auto t=readInput();
    const auto sp=stabilityPanel(t);
    const auto p=panel(t);
    std::cout<<std::setprecision(17);
    Baseline::Model model;
    Stability fit;
    if(argv[1][0]=='D'){
        model.dendrite=true;
        const auto src=transmitter(t,1400);
        auto b=initial(t,src,true);
        std::vector<Projection> hist;
        try{trainBranch(t,&hist,true);}catch(ProjectionBudget&){}
        check(hist.size()==14,"projection history");
        std::cout<<"design "<<b.start.site<<" "<<b.start.length<<" "<<b.start.contacts<<" "<<b.anchor<<"\n";
        double last=0;
        for(auto z:hist){
            auto r=layout(b,src,z.position);
            auto v=Restricted::gaps(r,sp);
            auto early=earlyMaximum(sp[6],r);
            auto y=response(r,src);
            auto h=response(r,transmitter(early,1400));
            auto solo=response(r,src,true);
            std::cout<<"step ";
            for(auto x:z.position)std::cout<<x<<" ";
            std::cout<<z.isolatedOffset<<" "<<localMaximum(solo,b.anchor)-b.anchor<<" "
                     <<early[2]<<" "<<y[peak(y,520)]-h[peak(h)]<<" "<<v[4]<<" "<<v[3]<<"\n";
            check(v[4]<0,"interpolated third neighbour may separate");
            last=v[4];
        }
        check(last<0,"last step");
        auto& branch=model.b;
        branch=balanceInnerContacts(t,b.anchor,b.thirdTick,b.reference);
        fit=refineBranch(t,branch);
        std::cout<<"setting "<<branch.site<<" "<<branch.length<<" "<<branch.middle<<" "<<branch.distal<<" "
                 <<branch.resistance<<" "<<branch.sharedResistance<<" "<<branch.isolatedOffset<<" "<<branch.amplitudeError<<"\n";
    } else {
        auto& a=model.a;
        const double edge=stem(t,a).secondLimit;
        double hi=.024;
        for(auto v:p) hi=std::min(hi,stem(v,a,edge).nextLimit);
        a.turnOn=(hi+edge)/2;
        std::array<Spikes,7> lines;
        for(int i=0;i<7;++i)lines[i]=stem(p[i],a);
        auto region=[&](){
            StemRegion r={{1.6,.016},{2.4,.016},{2.4,.024},{1.6,.024}};
            for(int i:{0,1,3,2,4}){
                bool second=i==1 || i==3;
                preservePrefix(r,p[i],lines[i],second?lines[0].rise[1]+p[i][1]-t[1]:
                               lines[0].rise[2]+p[i][2]-t[2],second);
                if(r.empty())break;
            }
            return r;
        };
        check(region().empty(),"no change needed");
        for(int i:{0,2,4})--lines[i].fall[1];
        const auto r=region();
        check(!r.empty(),"incompatible joint region");
        StemSetting z{};
        for(auto w:r){
            std::cout<<"vertex "<<w.gain<<" "<<w.threshold<<"\n";
            z.gain+=w.gain/r.size(); z.threshold+=w.threshold/r.size();
        }
        auto best=robustStemCenter(r,z);
        std::cout<<"proposal "<<best.gain<<" "<<best.threshold<<" "<<stemSlack(r,best)<<"\n";
        a.gain=best.gain; a.turnOn=best.threshold;
        auto front=stem(t,a).rise;
        for(int i=0;i<4;i++)a.delays[i]=40+front[3]-front[i];
        fit=refineAxon(t,a);
        std::cout<<"lengths";
        for(auto n:a.delays)std::cout<<" "<<n;
        std::cout<<"\n";
    }
    Separation s=fit.final;
    std::cout<<"gap "<<fit.initial.high-fit.initial.low<<" "<<s.high-s.low<<"\n";
    for(int i=0;i<24;i++){
        Packet q=i<8?sp[i]:readInput();
        auto y=Baseline::signal(model,q);
        std::cout<<"row "<<i;
        if(!model.dendrite)for(int n:stem(q,model.a).rise)std::cout<<" "<<n;
        std::cout<<" "<<s.high-y[peak(y,0,i?Samples:520)]<<"\n";
        if(i>=8)s.observe(y,i);
    }
    std::cout<<"floor "<<s.low<<" "<<s.high<<" "<<s.worst<<"\n";
    if(s.high-s.low>2*Reserve)std::cout<<"level "<<s.threshold()<<"\n";
}
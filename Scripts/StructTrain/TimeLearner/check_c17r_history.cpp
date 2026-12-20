// Counterfactual equation check for C17R, outside the four-input controller.
// Fixed parameters throughout. Stop interpreting voltages at the first reset.
#include "PacketBaselines.h"
#include <iostream>
#include <iomanip>
#include <string>
using namespace NMSDK::TimeLearner::ShortPacket;
using Events=std::vector<int>;
constexpr int lead=100;
constexpr int count=Samples+lead;

bool pulse(const Events& e,int k) {
    for(int onset:e) if(onset<=k && k<onset+20)return true;
    return false;
}
// Dynamic number of stem events including any caused by the preceding input.
Events common(const Events& e) {
    const Axon a;
    Events starts;
    double state=0,exc=-1,inh=1,potential=0;
    bool previous=false,older=false;
    for(int k=0;k<count;++k) {
        const bool on=pulse(e,k);
        state+=(on-state)/(older && !on ? 5. : 20.);
        exc+=(state-1.-a.gain*older-exc)/5.;
        inh+=(1.-a.gain*older-inh)/5.;
        potential+=((previous ? -a.turnOn : exc+inh)-potential)/(.00144*20000);
        const bool high=potential>=a.turnOn || (previous && potential>=0);
        if(high && !previous)starts.push_back(k);
        older=previous;
        previous=high;
    }
    return starts;
}
Curve receiver(const Events& starts,Packet lengths) {
    Curve v(count);
    for(int n:lengths) {
        double transmitter=0,dendrite=0,body=0;
        for(int k=0;k<count;++k) {
            transmitter+=(pulse(starts,k-n-40)-transmitter)/20.;
            const double load=(1./86e6)*transmitter*1e7;
            dendrite+=.2*(1+load)*(load-(1+load)*dendrite);
            body+=.2*(dendrite-body);
            v[k]+=body/4;
        }
    }
    return v;
}
// Post-test attribution: combine the two observed factors at the stem
// output. The intermediate combinations are synthetic, not extra trials.
void attribution(const Baseline::Model& m,const Packet& q,int row) {
    Events e{20};
    for(int k:q)e.push_back(k+lead);
    const auto full=common(e);
    const auto clean=common(Events(e.begin()+1,e.end()));
    check(full.size()==5 && clean.size()==4 && full.front()<lead,"history contrast");
    for(bool previous:{false,true})for(bool shifted:{false,true}) {
        Events starts;
        if(previous)starts.push_back(full.front());
        if(shifted)starts.insert(starts.end(),full.begin()+1,full.end());
        else starts.insert(starts.end(),clean.begin(),clean.end());
        auto v=receiver(starts,m.a.delays);
        const int k=peak(v,0,count);
        std::cout<<row<<" "<<previous<<" "<<shifted<<" "<<k-lead<<" "<<v[k]<<"\n";
    }
}
int main(int argc,char** argv) {
    std::cout<<std::setprecision(17);
    Baseline::Model m;
    auto& b=m.b;
    int dendrite;
    double threshold;
    check(bool(std::cin>>dendrite>>threshold),"header");
    m.dendrite=dendrite;
    if(dendrite)check(bool(std::cin>>b.site>>b.length>>b.contacts>>b.resistance>>
                       b.sharedResistance>>b.middle>>b.distal),"D");
    else for(int& link:m.a.delays)check(bool(std::cin>>link),"A");
    Packet t;
    for(int& k:t)check(bool(std::cin>>k),"target");
    const auto panel=stabilityPanel(t);
    const auto fit=Baseline::measure(m,t,Samples);
    check(fit.worst>0,"expected interior limiter");
    if(argc==2 && std::string(argv[1])=="attribute"){
        check(!dendrite,"axon only");
        for(int j:{0,fit.worst})attribution(m,panel[j],j);
        return 0;
    }
    for(int j:{0,fit.worst}) {
        auto q=panel[j];
        const auto ref=Baseline::signal(m,q);
        for(bool prior:{false,true}) {
            Events e,starts;
            if(prior)e.push_back(q[0]);
            for(int i:q)e.push_back(i+lead);
            Curve v(count);
            if(m.dendrite) {
                double x=0;
                for(int k=0;k<count;++k) {
                    x+=(pulse(e,k)-x)/20.;
                    v[k]=x;
                }
                v=response(b,v);
            } else {
                starts=common(e);
                v=receiver(starts,m.a.delays);
            }
            if(!prior)for(int k=0;k<Samples;++k)
                check(v[k+lead]==ref[k],"no-history control");
            int cross=-1;
            for(int k=0;k<count;++k) if(v[k]>=threshold){cross=k;break;}
            const int where=peak(v,0,count);
            std::cout<<j<<" "<<prior<<" "<<(cross<0?-1:cross-lead)
                     <<" "<<where-lead<<" "<<v[where]<<" "<<v[where]-threshold
                     <<" "<<v[lead+q[0]-1]<<" "<<v[lead+q[3]-1];
            for(int k:starts)std::cout<<" "<<k-lead;
            std::cout<<"\n";
        }
    }
}

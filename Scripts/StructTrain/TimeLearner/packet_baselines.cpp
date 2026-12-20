// Paired equation-level controls for Packet25. No writes to the production learner.
// One invocation fits one family from a target and sixteen calibration negatives.
// Test mode accepts a frozen fit, never a calibration panel.
#include "PacketStability.h"
#include <iostream>
#include <iomanip>
#include <sstream>
#include <string>
using namespace NMSDK::TimeLearner::ShortPacket;
using Weights = std::array<double,4>;
struct Model {
    Branch b;
    Axon a;
    Weights resistance{86e6,86e6,86e6,86e6};
    bool dendrite=false;
    double threshold=0;
};
Packet input() {
    Packet q{};
    for(auto& k:q)check(bool(std::cin>>k),"missing stimulus");
    check(valid(q),"invalid stimulus");
    return q;
}
// Each link relays its incoming event on the following tick. DelayTime
// is not fitted. These independent virtual chains are not NAxoneSegment.
Curve chain(const Model& m,Packet t,int samples) {
    auto front=stem(t,m.a).rise;
    Curve v(samples);
    for(int path=0;path<4;++path) {
        auto arrival=front;
        check(m.a.delays[path]>0 && m.a.delays[path]<1024,"length");
        for(int link=0;link<m.a.delays[path]+40;++link)
            for(int& k:arrival)++k;
        double transmitter=0,dendrite=0,body=0;
        for(int k=0;k<samples;++k) {
            bool pulse=false;
            for(int j:arrival)pulse|=j<=k && k<j+20;
            transmitter+=(pulse-transmitter)/20.;
            const double load=(1./m.resistance[path])*transmitter*1e7;
            dendrite+=.2*(1+load)*(load-(1+load)*dendrite);
            body+=.2*(dendrite-body);
            v[k]+=body/4;
        }
    }
    return v;
}
Curve signal(const Model& m,Packet t,int n=Samples) {
    return m.dendrite ? response(m.b, transmitter(t,n)) : chain(m,t,n);
}
Separation measure(const Model& m,Packet t,int n) {
    Separation s;
    auto p=stabilityPanel(t);
    for(int i=0;i<8;i++)s.observe(signal(m,p[i],n),i);
    return s;
}
double margin(const Model& m,Packet t) {
    return Stability::margin(measure(m,t,1600));
}
// Nominal D construction. Estimate site from the isolated maximum and
// use its amplitude only for the integer contact count. No R or C fit.
Model structuralD(Packet t) {
    Model m; m.dendrite=true;
    auto& b=m.b;
    auto x=transmitter(t,1600);
    b.site=1;
    auto y=response(b,x,true);
    int last=peak(y,520), third=peak(y,t[2],520);
    b.site=std::max(2,1+(last-third+1)/4);
    auto single=response(b,x,true);
    const int dt=peak(single,last-6,last+7)-last;
    if(std::abs(dt)>2)b.site+=dt>0?-1:1;
    check(b.site>1,"middle site");
    single=response(b,x,true);
    b.contacts=std::clamp(int(y[third]/single[peak(single,last-6,last+7)]),1,2);
    b.length=b.site+1;
    auto tip=response(b,x,false,true);
    b.length+=std::max(0,(last-peak(tip,0,520)+2)/4);
    const int second=peak(y,t[1],t[2]);
    if(b.contacts==1 && last-4*(b.length-1)<(peak(y,t[0],t[1])+second)/2.-2) {
        b.extension=b.length;
        b.length=1+int(std::nearbyint((last-second)/4.));
    }
    check(b.length>b.site && b.length<=512 && (!b.extension || b.extension>b.length),"geometry");
    // Up to three strict improvements over single neighbouring edits.
    for(int k=0;k<3;++k) {
        Model best=m;
        double value=margin(m,t);
        for(int i=0;i<4;i++)for(int move:{-1,1}) {
            if(i==2 && !b.extension)continue;
            Model q=m;
            auto& g=q.b;
            std::array<int*,4> edit{&g.site,&g.length,&g.extension,&g.contacts};
            *edit[i]+=move;
            if(g.site<=1 || g.site>=g.length || g.length>512 ||
               (g.extension && (g.extension<=g.length || g.extension>512)) ||
               g.contacts<1 || g.contacts>2)continue;
            double v=margin(q,t);
            if(v>value){best=q;value=v;}
        }
        if(!(value>margin(m,t)))break;
        m=best;
    }
    return m;
}
Model structuralA(Packet t,bool rc) {
    Model m;
    auto ref=stem(t,m.a).rise;
    for(int j=0;j<4;++j)m.a.delays[j]=40+ref[3]-ref[j];
    auto s=measure(m,t,Samples);
    auto other=stem(stabilityPanel(t)[s.worst],m.a).rise;
    if(s.worst && other!=ref) {
        auto shift=onsetCorrection(ref,other,false);
        Model q=m;
        for(int j:{1,2})q.a.delays[j]+=shift[j];
        if(margin(q,t)>margin(m,t))m=q;
    }
    // With equal synaptic resistances the shifted trains must exactly
    // reproduce the standard soma equation on the training examples.
    for(auto p:stabilityPanel(t))
        check(signal(m,p)==soma(stem(p,m.a).rise,m.a.delays),"chain mismatch");
    if(rc) {
        // One local conductance direction per step, selected on training only.
        // Keep 25 pF and the common stem unchanged.
        for(int k=0;k<3;++k) {
            Model best=m;
            double value=margin(m,t);
            for(int i=0;i<4;++i) {
                Model q=m;
                q.resistance[i]*=.99;
                double v=margin(q,t);
                if(v>value){value=v;best=q;}
            }
            if(best.resistance==m.resistance)break;
            m=best;
        }
    }
    return m;
}
int main(int argc,char** argv) {
    std::cout<<std::setprecision(17);
    try {
        check(argc==2,"mode");
        std::string mode(argv[1]);
        Model m;
        auto& b=m.b;
        if(mode=="test") {
            std::cin>>m.dendrite>>m.threshold;
            if(m.dendrite)std::cin>>b.site>>b.length>>b.extension>>b.contacts>>b.resistance
                >>b.sharedResistance>>b.middle>>b.distal;
            else {
                for(auto& d:m.a.delays)std::cin>>d;
                for(auto& r:m.resistance)std::cin>>r;
            }
            check(bool(std::cin) && m.threshold>0 && m.threshold<1,"missing frozen model");
            for(int i=0;i<33;++i) {
                auto y=signal(m,input());
                auto f=std::find_if(y.begin(),y.end(),[&](double v){return v>=m.threshold;});
                std::cout<<(f==y.end()?-1:int(f-y.begin()))<<" "<<y[peak(y)]<<"\n";
            }
            return 0;
        }
        auto t=input();
        if(mode=="D-S")m=structuralD(t);
        else if(mode=="D-RC") {
            m.dendrite=true;
            b=trainBranch(t,nullptr,false);
        } else if(mode=="A-S" || mode=="A-RC")m=structuralA(t,mode=="A-RC");
        else throw std::invalid_argument("unknown mode");
        auto s=measure(m,t,Samples);
        std::cout<<"settings "<<m.dendrite;
        if(m.dendrite)std::cout<<" "<<b.site<<" "<<b.length<<" "<<b.extension<<" "<<b.contacts
             <<" "<<b.resistance<<" "<<b.sharedResistance<<" "<<b.middle<<" "<<b.distal;
        else {
            for(int d:m.a.delays)std::cout<<" "<<d;
            for(double r:m.resistance)std::cout<<" "<<r;
        }
        std::cout<<"\ntraining "<<s.low<<" "<<s.high<<" "<<s.worst<<"\n";
        // Report both stages, even if an earlier gate would have refused.
        double floor=s.low;
        for(int i=0;i<16;++i)s.observe(signal(m,input()),i+8);
        std::cout<<"calibration "<<s.low<<" "<<s.high<<" "<<s.worst<<"\n";
        check(s.high-floor>2*Reserve,"training gap");
        check(s.high>s.low,"calibration gap");
        m.threshold=s.low+(s.high-s.low)/2;
        check(m.threshold>s.low && m.threshold<s.high && m.threshold<1,"invalid threshold");
        std::cout<<"accepted "<<m.threshold<<"\n";
    } catch(const std::invalid_argument& e) {
        std::cout<<"refused "<<e.what()<<"\n";
        return 2;
    }
}

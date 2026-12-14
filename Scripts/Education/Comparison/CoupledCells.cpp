// Diagnostic for Figure 10. Only the external generator is prescribed.
// The two Article2022 cells produce both directions of the intercellular drive.
#include "N05Parameters.h"
#include <algorithm>
#include <array>

namespace {
using namespace N05;
using Input=std::array<double,2>;
struct Change {
    double at=-1., level=0.;
};

// For this experiment the on and off edges must be separated by more than
// one tick. Reject violations instead of silently merging two transitions.
Change fixed(Neuron &c,const Input &u,double dt,const Neuron &before,bool useKernelCuts) {
    require(c.step(dt,u.data(),c.inputs()));
    bool rise=c.level()>before.level(), fall=c.level()<before.level();
    require(c.eventCount==int(rise));
    require(fall==(c.firstOff>=0.));
    if(rise) return {c.first,c.level()};
    if(!fall) return {-1.,c.level()};
    // Independent check for a constant segment. The new mode can also
    // split at conductance cuts, so use its own offset inside such a step.
    if(useKernelCuts) return {c.firstOff,0.};
    double lo=0.,hi=dt;
    Neuron test;
    for(int i=0;i<32;++i) {
        double mid=(lo+hi)*.5;
        test=before;
        require(test.step(mid,u.data(),test.inputs()) && !test.eventCount);
        if(test.level()) lo=mid; else hi=mid;
    }
    require(hi==c.firstOff);
    return {hi,0.};
}

// The nonnegative synaptic conductance has a corner at rho=1/ksi.
// Under constant drive rho approaches the input exponentially. In the N05
// masks at most one synapse per cell has ksi>1.
struct Cut {
    int index=-1;
    double threshold=0.,rise=0.,decay=0.;
    bool kernel;
    Cut(const Parameters &p,bool enable):kernel(p.LocateConductanceCuts) {
        if(!enable) return;
        require(p.PulseAmplitude==1. && p.UsePresynapticInhibition);
        auto coeff=p.MaskInhibitionCoefficients;
        if(coeff.empty()) coeff.push_back(p.InhibitionCoeff);
        for(int i=0;i<int(coeff.size());++i) if(coeff[i]>1.) {
            require(index==-1);
            index=i; threshold=1./coeff[i];
            rise=p.SecretionTC; decay=p.DissociationTC;
        }
    }
    Change segment(Neuron &trial,const Input &u,double dt,const Neuron &start) const {
        if(index>=0) {
            double q=start.rho(index),v=u[index];
            if((q-threshold)*(v-threshold)<0.) {
                double h=(v>0.?rise:decay)*std::log((q-v)/(threshold-v));
                if(h>0. && h<dt) {
                    Change a=fixed(trial,u,h,start,kernel);
                    const Neuron middle=trial;
                    Change b=fixed(trial,u,dt-h,middle,kernel);
                    if(b.at<0.) return a;
                    require(a.at<0.);
                    b.at+=h;
                    return b;
                }
            }
        }
        return fixed(trial,u,dt,start,kernel);
    }
};

Change solve(Neuron &trial,const Neuron &start,Input u,double dt,Change incoming,const Cut &cut) {
    trial=start;
    if(incoming.at<0. || incoming.at==dt) return cut.segment(trial,u,dt,start);
    require(incoming.at>0. && incoming.at<dt && incoming.level!=u[start.inputs()-1]);
    Change a=cut.segment(trial,u,incoming.at,start);
    u[start.inputs()-1]=incoming.level;
    const Neuron middle=trial;
    Change b=cut.segment(trial,u,dt-incoming.at,middle);
    if(b.at<0.) return a;
    require(a.at<0.);
    b.at+=incoming.at;
    return b;
}

void run(const std::string &key, bool body) {
    int hz,n,count,mode;
    std::cin >> hz >> n >> count >> mode;
    require(hz>0 && n>0 && count>0 && count<n && mode>=0 && mode<=4);
    Parameters pm,pr;
    Neuron m=readCell(&pm),r=readCell(&pr),nextM,nextR;
    if(mode==4) {
        pm.LocateConductanceCuts=pr.LocateConductanceCuts=true;
        require(m.reset(pm) && r.reset(pr));
    }
    const Cut cm(pm,mode==3),cr(pr,mode==3);
    require((m.inputs()==1 || m.inputs()==2) && r.inputs()==1);
    std::vector<int> times(count);
    int prev=-1;
    for(int &t:times) {
        std::cin >> t;
        require(!std::cin.fail() && t>prev && t<n);
        prev=t;
    }
    const double dt=1./hz;
    int j=0,iterated=0,maxRounds=0;
    for(int tick=0;tick<n;++tick) {
        if(j<count && tick==times[j]) ++j;
        const double ext=j%2;
        Change forward,response;
        int rounds=1;
        if(mode<2 || m.inputs()==1) {
            forward=solve(nextM,m,{ext,r.level()},dt,{},cm);
            response=solve(nextR,r,{mode==0?nextM.level():m.level(),0.},dt,mode==0?Change{}:forward,cr);
        } else {
            // Predict both with constant inputs. Commit only through the
            // earliest edge. A later edge cannot move an earlier transition.
            double start=0.;
            for(;;) {
                double span=dt-start;
                Input mu{ext,r.level()},ru{m.level(),0.};
                Change a=solve(nextM,m,mu,span,{},cm);
                Change b=solve(nextR,r,ru,span,{},cr);
                double h=std::min(a.at<0.?span:a.at,b.at<0.?span:b.at);
                require(h>0. && h<=span);
                auto accept=[&](Change edge,Change &record) {
                    if(edge.at==h) {
                        require(record.at<0.);
                        record={start+h,edge.level};
                    }
                };
                accept(a,forward);
                accept(b,response);
                if(h==span) break;
                require(++rounds<=3 && start+h>start);
                if(mode==3) {
                    solve(nextM,m,mu,h,{},cm);
                    solve(nextR,r,ru,h,{},cr);
                    m=nextM;
                    r=nextR;
                } else require(m.step(h,mu.data(),2) && r.step(h,ru.data(),1));
                require((m.level()!=ru[0])==(a.at==h) && (r.level()!=mu[1])==(b.at==h));
                start+=h;
                if(start==dt) {nextM=m;nextR=r;break;}
            }
        }
        maxRounds=std::max(maxRounds,rounds);
        iterated+=(rounds>1);
        auto record=[&](int site,Change c) {
            if(c.at>=0.) std::cout << key << ' ' << site << ' ' << c.level << ' ' << double(tick)/hz+c.at << '\n';
        };
        record(0,forward);
        record(1,response);
        // Observe the accepted states only, after all within-step transitions.
        if(body) std::cout << key << " body " << nextM.voltage() << ' ' << nextR.voltage() << '\n';
        std::swap(m,nextM);
        std::swap(r,nextR);
    }
    require(j==count);
    std::cout << key << " summary " << iterated << ' ' << maxRounds << '\n';
}
}
int main(int argc, char **argv) {
    try {
        std::string key;
        std::cout << std::setprecision(17);
        require(argc==1 || (argc==2 && std::string(argv[1])=="--body"));
        while(std::cin>>key) run(key,argc==2);
        return std::cin.eof()?0:1;
    } catch(const std::exception &e) {
        std::cerr << e.what() << '\n';
        return 2;
    }
}

// U05.09. Controlled integer replays. No K2 or network simulation.
#include "NGuardedIntervalRelayLearner.h"
#include <fstream>
#include <iostream>
#include <sstream>
#include <stdexcept>
#include <type_traits>

namespace {
using Guard=NMSDK::NGuardedIntervalRelayLearner;
using Window=Guard::Window;
using Values=std::vector<int>;
using Paths=std::vector<Window::Path>;

void check(bool valid,const char* why) {
    if (!valid) throw std::runtime_error(why);
}

std::string csv(const Values& v) {
    std::ostringstream s;
    for (size_t j=0;j<v.size();++j) s<<(j?",":"")<<v[j];
    return s.str();
}

Values stimulus(const std::string& id,int t,const Values& base) {
    if (id=="low" || (id=="fall" && t>=9) || (id=="switch" && t>1)) return {6,7};
    if (id=="switch" || id=="high" || (id=="rise" && t>=6)) return {11,9};
    if ((id=="pulse" && t==6) || (id=="alternate" && t%2==0)) return {9,7};
    if ((id=="confirmW" && t>=9) || (id=="confirmG" && t>=11)) return {8,8};
    if (id=="missing" && t==6) return {-1,7};
    if (id.find("budget")==0) return {std::stoi(id.substr(6)),7};
    return base;
}

const char* phase(Guard::Phase p) {
    switch (p) {
    case Guard::Phase::LowerProbe: return "probeL";
    case Guard::Phase::UpperProbe: return "probeU";
    case Guard::Phase::Interval: return "W";
    case Guard::Phase::BandCode: return "Q";
    case Guard::Phase::Rollback: return "rollback";
    }
    throw std::logic_error("phase");
}

const char* status(Window::State s) {
    switch (s) {
    case Window::State::Running: return "running";
    case Window::State::Aligned: return "aligned";
    case Window::State::MissingEvent: return "missing";
    case Window::State::Limit: return "limit";
    case Window::State::Range: return "range";
    case Window::State::Budget: return "budget";
    }
    throw std::logic_error("state");
}

template<class Model>
void execute(std::ostream& out,const std::string& id,int lo,int hi,
             const Values& b,const Values& d) {
    Paths paths;
    Values ref;
    for (size_t j=0;j<b.size();++j) {
        paths.push_back({j<b.size()/2?12:73,0,1,1,b[j]});
        ref.push_back(1000);
    }
    Model model(paths,ref,lo,hi,40);
    constexpr bool guarded=std::is_same_v<Model,Guard>;
    do {
        const int t=model.Presentations()+1;
        const auto delta=stimulus(id,t,d);
        Values arrivals,links;
        for (size_t j=0;j<b.size();++j)
            arrivals.push_back(delta[j]<0?-1:ref[j]+delta[j]+model.Paths()[j].relays-b[j]);
        const auto state=model.Observe(arrivals);
        for (const auto& p:model.Paths()) links.push_back(p.relays);
        out<<id<<'\t'<<(guarded?'G':'W')<<'\t'<<t<<'\t'<<csv(delta)<<'\t';
        if constexpr(guarded) out<<phase(model.LastPhase())<<'\t'<<model.Changed();
        else out<<"W\t-1";
        out<<'\t'<<model.Signal()<<'\t'<<model.Offset()<<'\t'<<csv(links)<<'\t'<<status(state)<<'\n';
    } while (model.Status()==Window::State::Running);
}
} // namespace

int main() {
    try {
        std::ofstream in("inputs.tsv"),out("synthetic.tsv");
        in<<"case\tlo\thi\tinitial\n";
        out<<"case\tmode\tt\tdelta\tphase\tcheck\tsignal\tshift\tlinks\tstatus\n";
        auto run=[&](const std::string& id,int lo,int hi,const Values& b,const Values& d) {
            in<<id<<'\t'<<lo<<'\t'<<hi<<'\t'<<csv(b)<<'\n';
            execute<Window>(out,id,lo,hi,b,d);
            execute<Guard>(out,id,lo,hi,b,d);
        };
        for (auto id:{"stable","low","high","rise","fall","pulse","confirmW","confirmG",
                      "alternate","missing","budget37","budget38","budget39","switch"})
            run(id,7,10,{1,2},{8,7});
        std::ifstream bounds("../../protocol/bounds.tsv");
        for (int code:{12,16}) {
            int f,lo,hi;
            check(bool(bounds>>f>>lo>>hi) && f==code,"profile");
            for (int i=1;i<=28;++i) {
                const auto n=std::to_string(100+i).substr(1);
                const auto key=std::to_string(code)+n;
                std::ifstream step("../series09/Q"+key+"/steps.tsv"),ref("../series09/D"+n+"/reference.tsv");
                int t,c,next,done;
                check(bool(step>>t>>c>>next>>done) && t==1 && !c,"first observation");
                Values b(6),d(6);
                for (auto& v:b) check(bool(step>>v) && v>0,"initial links");
                for (auto& v:d) {
                    int r;
                    check(bool(step>>v) && bool(ref>>r) && v>=r,"constant delay");
                    v-=r;
                }
                run("W"+key,lo,hi,b,d);
            }
        }
        in.close();
        out.close();
        check(in.good() && out.good(),"write error");
        return 0;
    } catch (const std::exception& e) {
        std::cerr<<e.what()<<std::endl;
        return 1;
    }
}

// U05.13. Replay only previously observed arrivals and explicitly requested probes.
#include "NRelayProbeLearner.h"
#include <filesystem>
#include <fstream>
#include <iostream>
#include <map>
#include <sstream>
#include <tuple>

namespace {
using Adaptive=NMSDK::NRelayProbeLearner;
using Fixed=Adaptive::Learner;
using Rule=Adaptive::Rule;
using State=Adaptive::State;
using Series=std::vector<int>;
using Paths=std::vector<Adaptive::Path>;
const auto speed=Rule::PresentationsFirst, edits=Rule::EditsFirst;
const std::vector<std::string> modes{"A00","N20","M20"};

void check(bool ok,const std::string& msg) {
    if (!ok) throw std::runtime_error(msg);
}

template<class Call> void reject(Call call) {
    try { call(); }
    catch (const std::invalid_argument&) { return; }
    throw std::runtime_error("invalid call accepted");
}

void contract() {
    const Paths p{{12,0,1,1,20},{73,0,1,1,20}};
    const Series ref{100,100},a{102,109};
    auto start=[&](Adaptive& m) {
        check(m.Observe(a)==State::Running && m.ProbeIndex()==-1,"first stability step");
        check(m.Observe(a)==State::Running && m.ProbeIndex()==0,"request first probe");
        check(m.Growth().Paths()==p && m.Growth().Offset()==0,"no premature edit");
    };
    Adaptive m(ref,p,0,speed,560);
    reject([&]{m.ObserveProbe(550);});
    start(m);
    reject([&]{m.Observe(a);});
    m.ObserveProbe(551);
    check(m.ProbeIndex()==1 && m.SlackUpper()==9,"prefix cap");
    m.ObserveProbe(1600);
    check(m.ProbeIndex()<0 && m.Probes()==2 && m.SlackUpper()==0,"missing probe");
    reject([&]{m.ObserveProbe(550);});
    check(m.Observe(a)==State::Running && m.Growth().Signal()==0 &&
          m.Growth().Paths()[1].relays==19 && m.Growth().Presentations()==3,
          "unit step after query");
    check(m.Observe({101,107})==State::Reprobe && m.Growth().Paths()[1].relays==19 &&
          m.Growth().Target()<0,"discard choice during growth");
    Adaptive guarded(ref,p,0,edits,560,2);
    start(guarded);
    guarded.ObserveProbe(558);
    check(guarded.ProbeIndex()<0 && guarded.Probes()==1,"guard at boundary");
    check(guarded.Observe({102,108})==State::Reprobe && guarded.Growth().Paths()==p,
          "change before first edit");
    Adaptive jitter(ref,p,0,speed,560);
    jitter.Observe(a);
    check(jitter.Observe({102,108})==State::Reprobe && jitter.Probes()==0,"unstable");
    Adaptive miss(ref,p,0,speed,560);
    reject([&]{miss.Observe({102});});
    check(miss.Observe({102,-1})==State::MissingEvent && miss.Growth().Paths()==p,
          "missing arrival");
    Adaptive budget(ref,p,0,speed,560,0,5,20,2);
    budget.Observe(a);
    check(budget.Observe(a)==State::Budget && budget.ProbeIndex()<0,"no budget for vote");
    Adaptive last(ref,p,0,edits,560,0,1,20,3);
    start(last);
    last.ObserveProbe(552);
    check(last.Observe(a)==State::Budget && last.Growth().Paths()==p &&
          last.Growth().Signal()==4,"no edit on last step");
    Paths bounds=p;
    bounds[0].relays=1;
    bounds[1].relays=641;
    Adaptive empty({100,800},bounds,0,edits,560);
    for (int k=0;k<2;++k) empty.Observe({108,800});
    check(empty.ProbeIndex()<0 && empty.Observe({108,800})==State::EmptyWindow &&
          empty.Growth().Paths()==bounds,"incompatible path bounds");
    Adaptive noQueries(ref,p,0,speed,560);
    for (int k=0;k<2;++k) noQueries.Observe(ref);
    check(noQueries.ProbeIndex()<0 && noQueries.Observe(ref)==State::Aligned &&
          noQueries.Probes()==0 && noQueries.SlackUpper()==20,"equal endpoint choices");
    reject([&]{Adaptive invalid(ref,p,0,speed,560,0,0);});
    reject([&]{Adaptive invalid(ref,p,0,speed,560,-1);});
    reject([&]{Adaptive invalid(ref,p,0,speed,1021);});

    // All possible completion bounds for several degrees, both priorities,
    // a non-default cap and three probes. The last response is decisive.
    for (int count:{1,3,8,19}) for (Rule order:{speed,edits}) for (int room=0;room<=30;++room) {
        Series r(count,100),incoming(count,114);
        Paths paths;
        for (int j=0;j<count;++j) {
            paths.push_back({j/2,0,1,1,30});
            incoming[j]+=j%5;
        }
        Adaptive trial(r,paths,0,order,570,0,3,30);
        trial.Observe(incoming);
        trial.Observe(incoming);
        for (int t:{520,540,570-room}) trial.ObserveProbe(t);
        check(trial.Probes()==3 && trial.SlackUpper()==room,"all observations used");
        Fixed full(r,paths,0,order,room);
        for (int k=0;k<3;++k) full.Observe(incoming);
        trial.Observe(incoming);
        check(trial.Growth().Target()==full.Target() && trial.Growth().Paths()==full.Paths() &&
              trial.Growth().Offset()==full.Offset(),"multi-path vote");
    }
}

Series lengths(const Paths& paths) {
    Series result;
    for (const auto& p:paths) result.push_back(p.relays);
    return result;
}

Series parse(const std::string& csv) {
    std::istringstream input(csv);
    Series out(6);
    for (size_t j=0;j<out.size();++j) {
        if (j) check(input.get()==',',"length separator");
        check(bool(input>>out[j]),"integer in list");
    }
    input>>std::ws;
    check(input.eof(),"unexpected length");
    return out;
}

void finish(std::istream& f) {
    f>>std::ws;
    check(f.eof() && !f.bad(),"unexpected data");
}

struct Step {
    int clock,next,changed,signal,ack;
    Series before,arrivals,after;
    State status;
};
using History=std::map<std::string,std::vector<Step>>;

History records(const std::string& path,int gain) {
    std::ifstream f(path);
    std::string row;
    check(bool(std::getline(f,row)) && row.find("case\tmode\tt\tgain\t")==0,path);
    History history;
    while (std::getline(f,row)) {
        std::string label,mode,phase,signal,before,arrivals,after,status;
        int n,g;
        Step s;
        std::istringstream line(row);
        check(bool(line>>label>>mode>>n>>g>>phase>>s.changed>>signal>>s.ack
                   >>s.clock>>s.next>>before>>arrivals>>after>>status),path);
        finish(line);
        auto& steps=history[mode];
        check(label=="steady" && g==gain && n==int(steps.size())+1 &&
              phase==(n<3?"probe":"learn") && (status=="running" || status=="aligned"),path);
        s.signal=signal=="NA"?-1:std::stoi(signal);
        s.before=parse(before);
        s.arrivals=parse(arrivals);
        s.after=parse(after);
        s.status=status=="running"?State::Running:State::Aligned;
        steps.push_back(s);
    }
    check(f.eof() && history.size()==modes.size(),path);
    for (const auto& mode:modes) {
        const auto& steps=history.at(mode);
        check(steps.size()>=3 && steps.back().status==State::Aligned,path);
    }
    return history;
}

struct Result {
    int queried,upper,h,growth,changes;
    std::string owner;
    Series final;
};

Result replay(const Series& ref,const Paths& paths,const History& history,
              const Series& first,int deadline,char order,int guard) {
    Adaptive m(ref,paths,history.at("A00").front().clock,
               order=='N'?speed:edits,deadline,guard);
    const auto& growth=m.Growth();
    std::string owner="A00";
    int changes=0;
    do {
        const int t=growth.Presentations();
        const auto& measured=history.at(owner).at(t);
        check(lengths(growth.Paths())==measured.before && growth.Offset()==measured.clock,
              "unobserved input geometry");
        m.Observe(measured.arrivals);
        while (m.ProbeIndex()>=0) {
            check(growth.Presentations()==2 && m.ProbeIndex()==m.Probes(),"probe order");
            m.ObserveProbe(first.at(m.ProbeIndex()));
        }
        if (growth.Signal()>=0) {
            // Only choose a recorded trajectory after the learner's own vote.
            auto it=std::find_if(modes.begin(),modes.end(),[&](const std::string& name){
                return history.at(name).at(t).signal==growth.Signal();
            });
            check(it!=modes.end(),"no matching measurement");
            owner=*it;
        }
        const auto& s=history.at(owner).at(t);
        check(s.clock==measured.clock && s.before==measured.before &&
              s.arrivals==measured.arrivals && growth.Status()==s.status &&
              growth.Signal()==s.signal && growth.Changed()==s.changed &&
              growth.Ack()==s.ack && growth.Offset()==s.next &&
              lengths(growth.Paths())==s.after,"trajectory mismatch");
        for (size_t j=0;j<paths.size();++j) changes+=std::abs(s.after[j]-s.before[j]);
    } while (growth.Status()==State::Running);
    check(growth.Status()==State::Aligned && growth.Target()==growth.Offset() &&
          growth.Presentations()==int(history.at(owner).size()),"unfinished trajectory");
    return {m.Probes(),m.SlackUpper(),growth.Offset(),growth.Presentations(),changes,
            owner,lengths(growth.Paths())};
}

void run(const std::string& base,const std::string& active,int gain,
         const std::string& suffix,std::ostream& out) {
    const std::string id="T"+std::to_string(gain)+suffix;
    const auto dir=active+"/"+id+"/";
    const auto old=base+"/W"+std::to_string(28-gain)+suffix+"/";
    Series ref(6),first(5);
    Paths paths(6);
    {
        std::ifstream r(base+"/D"+suffix+"/reference.tsv"),p(old+"paths.tsv"),f(dir+"probes.tsv");
        for (auto& t:ref) check(bool(r>>t),id+" reference");
        for (auto& b:paths)
            check(bool(p>>b.address>>b.lag>>b.length>>b.contacts>>b.relays),id+" paths");
        std::string tag;
        check(bool(f>>tag) && tag==id,id+" probe id");
        for (int& v:first) check(bool(f>>v) && v>=0 && v<=1600,id+" probe time");
        finish(r);
        finish(p);
        finish(f);
    }
    const auto history=records(dir+"steps.tsv",gain);
    using Key=std::tuple<int,char,int>;
    std::map<Key,Result> results;
    for (int d=540;d<=1020;d=d==640?1020:d+1)
        for (char order:std::string("NM")) for (int guard:{0,2}) {
            const auto v=replay(ref,paths,history,first,d,order,guard);
            results.emplace(Key{d,order,guard},v);
            out<<id<<'\t'<<d<<'\t'<<order<<'\t'<<guard<<'\t'<<v.queried<<'\t'
               <<v.upper<<'\t'<<v.h<<'\t'<<v.growth<<'\t'<<v.changes<<'\t'<<v.owner<<'\n';
        }
    // Open the full-probe reference only after all votes for this transition.
    std::ifstream f(dir+"choices.tsv");
    std::string row;
    check(bool(std::getline(f,row)) && row.find("deadline\tstrategy\torder\t")==0,id+" choices");
    while (std::getline(f,row)) {
        int d,slack,h,growth,changes;
        char strategy,order;
        std::string owner,final;
        std::istringstream s(row);
        check(bool(s>>d>>strategy>>order>>slack>>owner>>h>>growth>>changes>>final),id+" choice");
        finish(s);
        if (strategy!='P' && strategy!='G') continue;
        const int guard=strategy=='P'?0:2;
        const Key key{d,order,guard};
        const auto& v=results.at(key);
        check(slack==Fixed::Estimate(d,first,guard) && v.upper>=slack &&
              v.h==h && v.owner==owner && v.growth==growth && v.changes==changes &&
              v.final==parse(final),id+" full decision mismatch");
        results.erase(key);
    }
    check(f.eof() && results.empty(),id+" incomplete reference");
}
} // namespace

int main(int argc,char** argv) {
    try {
        std::locale::global(std::locale::classic());
        contract();
        if (argc==2 && std::string(argv[1])=="--self-test") {
            std::cout<<"PROBE_CONTRACT_PASS\n";
            return 0;
        }
        check(argc==4,"usage: series09_dir series12_dir queries.tsv");
        check(!std::filesystem::exists(argv[3]),"new output file required");
        std::ofstream out(argv[3]);
        check(out.good(),"output open");
        out<<"key\tdeadline\torder\tguard\tn\tslack\th\tgrowth\tedits\trepr\n";
        for (int gain:{12,16}) for (int i=1;i<=28;++i)
            run(argv[1],argv[2],gain,std::to_string(i+100).substr(1),out);
        out.close();
        check(out.good(),"output write");
        std::cout<<"PROBE_REPLAY_PASS\n";
        return 0;
    } catch (const std::exception& e) {
        std::cerr<<"PROBE ERROR "<<e.what()<<std::endl;
        return 1;
    }
}

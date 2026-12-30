// U05.10. Reuse an already trained axonal tree across feedback changes.
#include "NRelayRecoveryLearner.h"
#include "NToleranceThresholdLearner.h"
#include "../WidthExperiment.h"
#include <filesystem>
#include <map>

using namespace WidthExperiment;
namespace {
const int cycle[][5]={{104,301,191,477,104},{101,284,186,479,101},{132,363,242,458,132},
    {151,422,195,330,151},{121,423,190,295,121},
    {168,424,230,355,168},{111,269,199,471,111}};

Waves sample(int i,bool swap=false,int shift=0) {
    int a=cycle[i/4][i%4],b=cycle[i/4][i%4+1];
    if (swap) std::swap(a,b);
    return {Series{20+shift,a+shift,520+shift},Series{60+shift,b+shift,520+shift}};
}

std::vector<Trial> stimuli(int i) {
    const auto w=sample(i);
    std::vector<Trial> rows{{"quiet",{}},{"lineA",{w[0],{}}},{"lineB",{Series{},w[1]}}};
    for (int j=0;j<2;++j) for (int t=0;t<3;++t) {
        auto copy=w;
        copy[j].erase(copy[j].begin()+t);
        rows.push_back({"drop"+std::to_string(3*j+t+1),copy});
    }
    for (int k=i/4*4;k<i/4*4+4;++k) for (bool swap:{false,true})
        rows.push_back({std::string(swap?"refN":"refP")+std::to_string(k+1),sample(k,swap)});
    rows.push_back({"shiftP"+std::to_string(i+1),sample(i,false,37)});
    int q=0;
    for (auto xy:{Series{41,81},Series{50,90},Series{490,490},Series{499,499}}) {
        auto shifted=w;
        for(int j=0;j<2;++j) shifted[j][1]=xy[j];
        rows.push_back({"edge"+std::to_string(++q),shifted});
    }
    check(rows.size()==22,"corner offset");
    for (int k=i/4*4;k<i/4*4+4;++k) for (int dx:{-20,20}) for (int dy:{-20,20}) {
        auto shifted=sample(k);
        shifted[0][1]+=dx;
        shifted[1][1]+=dy;
        rows.push_back({"corner"+std::to_string(k+1)+"_"+(dx<0?"m":"p")+(dy<0?"m":"p"),shifted});
    }
    check(rows.size()==38,"evaluation rows");
    rows.push_back({"pulse",{Series{20},Series{20}}});
    return rows;
}

using Model=NRelayRecoveryLearner;
using Rule=Model::Rule;
using State=Model::State;
using Phase=Model::Phase;
using Paths=std::vector<Model::Path>;
using Calibrator=NToleranceThresholdLearner;

std::vector<int> assigned(const Response& response) {
    check(response.deliveries.size()==6,"six contact trains");
    std::vector<int> arrivals;
    for(size_t j=0;j<6;++j) {
        const auto& train=response.deliveries[j];
        arrivals.push_back(train.size()==3?train.at(j%3):-1);
    }
    return arrivals;
}

std::string readDesign(const std::string& root) {
    std::ifstream in(root+"design.txt");
    std::string saved;
    check(bool(std::getline(in,saved)) && !saved.empty(),"saved geometry");
    return saved;
}

void contract() {
    const Paths p{{12,0,1,1,1},{73,0,1,1,2}},start{{12,0,1,1,1},{73,0,1,1,3}};
    const Series ref{100,100};
    Model down(p,ref,start,8,Rule::Signed);
    reject([&]{down.Observe({106});});
    check(down.Observe({106,108})==State::Running && down.Changed()==-1,"probe one");
    check(down.Observe({106,108})==State::Running && down.Changed()==0,"probe two");
    check(down.Observe({106,108})==State::Running && down.Signal()==-2 &&
          down.Offset()==7 && down.Paths()==p,"negative shift");
    check(down.Observe({106,107})==State::Running && down.Signal()==-1 &&
          down.Offset()==6 && down.Paths()[1].relays==1,"residual");
    check(down.Observe({106,106})==State::Aligned && down.Ack()==1,"arrival match");
    reject([&]{down.Observe(ref);});
    Model limit(p,ref,p,0,Rule::Signed,3);
    for(int k=0;k<3;++k) limit.Observe({108,107});
    check(limit.Status()==State::Budget && limit.Offset()==0 && limit.Paths()==p,"budget");
    Model miss(p,ref,p,0,Rule::Reset);
    check(miss.Observe({101,-1})==State::MissingEvent && miss.Paths()==p,"lost event");
    auto high=p;
    high[1].relays=641;
    Model full(high,ref,high,0,Rule::Signed);
    for(int k=0;k<3;++k) full.Observe({103,100});
    check(full.Status()==State::Limit && full.Offset()==0 && full.Paths()==high,"atomic limit");
    Model jitter(p,ref,start,8,Rule::Reset,8);
    for (int k=0;k<3;++k) jitter.Observe({106,108});
    check(jitter.LastPhase()==Phase::Rollback && jitter.Paths()==p,"reset started");
    jitter.Observe({110,107});
    check(jitter.LastPhase()==Phase::Probe && jitter.Changed()==1 &&
          jitter.Offset()==7 && jitter.Paths()==p,"change while returning");
    jitter.Observe({110,107});
    jitter.Observe({110,107});
    check(jitter.LastPhase()==Phase::Rollback && jitter.Offset()==6,"resume reset");
    Model alternating(p,ref,p,0,Rule::Signed);
    for (int k=0;k<40;++k) alternating.Observe({106+(k%2),107});
    check(alternating.Status()==State::Budget && alternating.Paths()==p,"unstable");
    auto mismatch=p;
    mismatch[0].length++;
    reject([&]{Model invalid(p,ref,mismatch,0,Rule::Reset);});
}

Paths readPaths(const std::string& dir) {
    std::ifstream in(dir+"paths.tsv");
    Paths paths(6);
    for(auto& p:paths)
        check(bool(in>>p.address>>p.lag>>p.length>>p.contacts>>p.relays),"path file");
    in>>std::ws;
    check(in.eof(),"unexpected path data in "+dir+" at "+std::to_string(int(in.tellg())));
    return paths;
}

Series lengths(const Paths& paths) {
    Series result;
    for(const auto& p:paths) result.push_back(p.relays);
    return result;
}

std::string csv(const Series& values) {
    std::ostringstream s;
    for(size_t j=0;j<values.size();++j) s<<(j?",":"")<<values[j];
    return s.str();
}

int offset(const std::string& dir) {
    std::ifstream f(dir+"steps.tsv");
    std::string row;
    int c=-1;
    while(std::getline(f,row)) {
        int n,prev,next,done;
        std::istringstream s(row);
        check(bool(s>>n>>prev>>next>>done) && c<0,"old trajectory");
        if(done) c=next;
    }
    check(c>=0,"old shift");
    return c;
}

Series constantDelays(const std::string& dir,const Paths& base,const Series& ref) {
    std::ifstream f(dir+"steps.tsv");
    int n,c,next,done;
    check(bool(f>>n>>c>>next>>done) && n==1 && c==0,"initial record");
    for(const auto& p:base) {
        int b;
        check(bool(f>>b) && p.relays==b,"reference geometry");
    }
    Series d;
    for(int r:ref) {
        int a;
        check(bool(f>>a) && a>=r,"assigned delay");
        d.push_back(a-r);
    }
    return d;
}

std::string stateName(State s) {
    switch(s) {
        case State::Running: return "running";
        case State::Aligned: return "aligned";
        case State::Limit: return "limit";
        case State::MissingEvent: return "missing";
        case State::Budget: return "budget";
    }
    throw std::logic_error("state");
}

void firing(Experiment& exp,int i,double th,std::ostream& out,const std::string& prefix) {
    if(th>=1.) return;
    const int own=9+2*(i%4),k=22+4*(i%4);
    for(int row:{own,own+1,17,k,k+1,k+2,k+3,18}) exp.record(row,th,out,prefix);
}

void evaluate(int i,int gain,const std::string& folder,const Model& m,double fixed) {
    check(std::filesystem::create_directory(folder),"new result directory");
    const auto dir=folder+"/";
    const int own=9+2*(i%4), firstCorner=22+4*(i%4);
    std::ofstream g(dir+"design.txt"),f(dir+"paths.tsv");
    g<<m.Design()<<'\n';
    for (const auto& p:m.Paths())
        f<<p.address<<'\t'<<p.lag<<'\t'<<p.length<<'\t'<<p.contacts<<'\t'<<p.relays<<'\n';
    g.close();
    f.close();
    check(f.good() && g.good() && readPaths(dir)==m.Paths(),"saved geometry");
    double calibrated=1.;
    {
        Experiment exp(stimuli(i),sample(i),"V20",readDesign(dir),gain/10.,true);
        std::ofstream trace(dir+"trace.tsv");
        trace<<std::setprecision(17);
        const auto positive=exp.record(own,1.,trace);
        const double upper=positive.peak(520,1021);
        double lower=std::max(positive.peak(0,520),positive.peak(1021));
        for (int k=0;k<3;++k) lower=std::max(lower,exp.record(k,1.,trace).peak());
        NOmissionThresholdLearner omissions(6,lower,upper);
        for (int event=0;event<6;++event)
            omissions.ObserveOmission(event,exp.record(event+3,1.,trace).peak());
        const auto k1=omissions.Finish();
        Calibrator calibration(4,k1.lower,k1.upper);
        for (int k=0;k<4;++k) {
            const auto corner=exp.record(firstCorner+k,1.,trace);
            calibration.ObservePositive(k,corner.peak(520,1021),
                                        std::max(corner.peak(0,520),corner.peak(1021)));
        }
        const auto k2=calibration.Finish().capped;
        calibrated=k2.admitted?k2.threshold:1.;
        std::ofstream scale(dir+"threshold.tsv");
        scale<<std::setprecision(17)<<fixed<<'\t'<<k2.lower<<'\t'<<k2.upper<<'\t'<<calibrated<<'\n';
        scale.close();
        check(scale.good(),"threshold write");
        firing(exp,i,fixed,trace,"f_");
        firing(exp,i,calibrated,trace,"k_");
        trace.close();
        check(trace.good() && exp.design()==m.Design(),"trace");
    }
    {
        Experiment exp(stimuli(i),sample(i),"V20",readDesign(dir),(28-gain)/10.,true);
        std::ofstream back(dir+"back.tsv");
        back<<std::setprecision(17);
        firing(exp,i,fixed,back,"f_");
        firing(exp,i,calibrated,back,"k_");
        back.close();
        check(back.good() && exp.design()==m.Design(),"previous profile");
    }
}

void run(const std::string& id,const std::string& root,bool active) {
    check(id.size()==5 && (id.substr(0,3)=="T12" || id.substr(0,3)=="T16"),"transition");
    const auto suffix=id.substr(3);
    const int i=std::stoi(suffix)-1, gain=std::stoi(id.substr(1,2)), previous=28-gain;
    check(i>=0 && i<28,"target");
    const auto old=root+"/W"+std::to_string(previous)+suffix+"/";
    const auto target=root+"/W"+std::to_string(gain)+suffix+"/";
    const auto direct=root+"/D"+suffix+"/";
    const auto base=readPaths(direct),start=readPaths(old);
    const int shift=offset(old);
    Series ref(6);
    std::ifstream input(direct+"reference.tsv");
    for(int& v:ref) check(bool(input>>v) && v>=0,"arrival reference");
    std::map<int,Series> delays;
    if(!active) {
        delays[gain]=constantDelays(target,base,ref);
        delays[previous]=constantDelays(old,base,ref);
    }
    std::ofstream out("steps.tsv"),trace;
    if(active) {
        trace.open("iterations.tsv");
        trace<<std::setprecision(17);
    }
    out<<"case\tmode\tt\tgain\tphase\tcheck\tsignal\tack\tc\tnext\tbefore\tarrivals\tafter\tstatus\n";
    std::map<std::string,Model> result;
    for(const std::string scenario:{"steady","pulse"}) {
        for(char mode:std::string("BRCP")) {
            const bool fresh=mode=='B';
            if(fresh && scenario=="pulse") continue;
            const auto rule=mode=='R'?Rule::Reset:mode=='C'?Rule::Forward:Rule::Signed;
            Model m(base,ref,fresh?base:start,fresh?0:shift,rule,40);
            check(m.Design()==readDesign(fresh?direct:old),"training source");
            const auto name=scenario+"_"+mode;
            do {
                const int t=m.Presentations()+1,c=m.Offset();
                const int f=scenario=="pulse" && t>1?previous:gain;
                const auto before=lengths(m.Paths());
                Series arrivals;
                if(active) {
                    Experiment probe(stimuli(i),sample(i),"V20",m.Design(),f/10.,true);
                    const auto label=name+"_"+std::to_string(t+100).substr(1);
                    arrivals=assigned(probe.record(9+2*(i%4),1.,trace,"",label));
                    check(probe.paths()==m.Paths() && probe.design()==m.Design(),"current paths");
                } else {
                    for(size_t j=0;j<ref.size();++j)
                        arrivals.push_back(ref[j]+delays.at(f)[j]+before[j]-base[j].relays);
                }
                m.Observe(arrivals);
                const auto phase=m.LastPhase();
                out<<scenario<<'\t'<<mode<<'\t'<<t<<'\t'<<f<<'\t'
                   <<(phase==Phase::Probe?"probe":phase==Phase::Rollback?"rollback":"learn")
                   <<'\t'<<m.Changed()<<'\t'<<(phase==Phase::Learn?std::to_string(m.Signal()):"NA")
                   <<'\t'<<m.Ack()<<'\t'<<c<<'\t'<<m.Offset()<<'\t'<<csv(before)<<'\t'
                   <<csv(arrivals)<<'\t'<<csv(lengths(m.Paths()))<<'\t'<<stateName(m.Status())<<'\n';
            } while(m.Status()==State::Running);
            result.emplace(name,m);
        }
    }
    out.close();
    check(out.good(),"trajectory");
    if(active) {
        trace.close();
        check(trace.good(),"training write");
    }
    for(const auto& item:result) {
        const auto& m=item.second;
        check(m.Status()==State::Aligned,"recovery refused");
        if(item.first=="steady_C") continue;
        const auto& control=item.first.find("steady")==0?target:old;
        check(m.Design()==readDesign(control) && m.Offset()==offset(control),"terminal control");
    }
    if(active) {
        std::ifstream th(old+"threshold.tsv");
        double fixed=1.,v;
        check(bool(th>>v>>v>>v>>fixed) && fixed>0 && fixed<1.,"old K2");
        {
            Experiment probe(stimuli(i),sample(i),"V20",readDesign(old),gain/10.,true);
            std::ofstream before("before.tsv");
            before<<std::setprecision(17);
            firing(probe,i,fixed,before,"");
            before.close();
            check(before.good(),"prior response");
        }
        const auto& p=result.at("steady_P");
        const auto& alt=result.at("steady_C");
        evaluate(i,gain,"P",p,fixed);
        if(alt.Design()!=p.Design()) evaluate(i,gain,"C",alt,fixed);
    }
    std::cout<<"RECOVERY_PASS "<<id<<std::endl;
}
} // namespace

int main(int argc,char** argv) {
    std::locale::global(std::locale::classic());
    const bool active=argc==4 && std::string(argv[3])=="active";
    if(active) NmsdkTests::SetPulseLibTestExecutable(argv[0]);
    try {
        check(argc==4 && (active || std::string(argv[3])=="integer"),"ID prior_dir active|integer");
        contract();
        run(argv[1],argv[2],active);
        if(active) NmsdkTests::ShutdownEngineForPulseLibTests();
        return 0;
    } catch (const std::exception& e) {
        std::cerr<<"RECOVERY ERROR "<<e.what()<<std::endl;
        if(active) NmsdkTests::ShutdownEngineForPulseLibTests();
        return 1;
    }
}

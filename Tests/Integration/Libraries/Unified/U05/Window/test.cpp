// U05.11. Select a clock once and adapt by observed unit changes.
#include "NRelayWindowLearner.h"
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

using Model=NRelayWindowLearner;
using Rule=Model::Rule;
using State=Model::State;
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
    const Paths p{{12,0,1,1,20},{73,0,1,1,20}};
    const Series ref{100,100};
    const auto edits=Rule::FewestEdits, speed=Rule::FewestPresentations;
    auto vote=[](Model& m,const Series& a) {
        check(m.Observe(a)==State::Running && m.Changed()==-1 && m.Signal()<0,"first probe");
        check(m.Observe(a)==State::Running && m.Changed()==0 && m.Signal()<0,"second probe");
        m.Observe(a);
        return m.Signal();
    };
    Model tied(ref,p,0,edits,20),fast(ref,p,0,speed,20),tight(ref,p,0,speed,1);
    check(vote(tied,{102,109})==2 && vote(fast,{102,109})==4 && vote(tight,{102,109})==1,
          "lower median, floor midpoint or constrained midpoint");
    check(tied.Paths()[0].relays==20 && tied.Paths()[1].relays==19 && tied.Offset()==1,
          "single local step");
    check(tied.Observe({102,108})==State::Running && tied.Signal()<0 &&
          tied.Paths()[1].relays==18 && tied.Offset()==2,"cached target");
    check(tied.Observe({102,102})==State::Running && tied.Changed()==1 &&
          tied.Target()<0 && tied.Paths()[1].relays==18,"discard stale choice");
    tied.Observe({102,102});
    check(tied.Observe({102,102})==State::Aligned && tied.Signal()==2 && tied.Ack()==1,"reprobe");
    reject([&]{ tied.Observe(ref); });
    Model negative(ref,p,0,edits,20);
    check(vote(negative,{96,99})==0 && negative.Paths()[0].relays==21,"negative errors");
    Model miss(ref,p,0,edits,20);
    reject([&]{ miss.Observe({101}); });
    check(miss.Observe({101,-1})==State::MissingEvent && miss.Paths()==p,"missing");
    Model budget(ref,p,0,edits,20,3);
    check(vote(budget,{102,109})==2 && budget.Status()==State::Budget && budget.Paths()==p,
          "no update at deadline");
    Model jitter(ref,p,0,speed,20,6);
    for (int k=0;k<6;++k) jitter.Observe({100,101+k%2});
    check(jitter.Status()==State::Budget && jitter.Paths()==p,"unstable");
    Paths bounds=p;
    bounds[1].relays=641;
    Model capped({100,800},bounds,0,speed,20);
    check(vote(capped,{108,800})==0 && capped.Paths()[1].relays==641,"upper path limit");
    bounds[0].relays=1;
    Model none({100,800},bounds,0,edits,20);
    check(vote(none,{108,800})<0 && none.Status()==State::EmptyWindow &&
          none.Paths()==bounds,"incompatible path limits");
    Model edge({100,1598},p,0,speed,20);
    check(vote(edge,{108,1598})==1,"record end");
    Model single({100},{p[0]},0,edits,20);
    check(vote(single,{105})==5 && single.Paths()[0].relays==20,"single path");
    reject([&]{ Model invalid(ref,p,0,speed,-1); });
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
        case State::EmptyWindow: return "empty";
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
    const Series delays=active?Series{}:constantDelays(target,base,ref);
    std::ofstream out("steps.tsv"),trace;
    if(active) {
        trace.open("iterations.tsv");
        trace<<std::setprecision(17);
    }
    out<<"case\tmode\tt\tgain\tphase\tcheck\tsignal\tack\tc\tnext\tbefore\tarrivals\tafter\tstatus\n";
    std::map<std::string,Model> result;
    const std::vector<std::string> modes{"A00","E01","T01","E20","T20"};
    for (const auto& mode:modes) {
        const auto rule=mode[0]=='A'?Rule::Earliest:mode[0]=='E'?Rule::FewestEdits:Rule::FewestPresentations;
        Model m(ref,start,shift,rule,std::stoi(mode.substr(1)));
        check(m.Design()==readDesign(old),"training source");
        do {
            const int t=m.Presentations()+1,c=m.Offset();
            const auto before=lengths(m.Paths());
            Series arrivals;
            if(active) {
                Experiment probe(stimuli(i),sample(i),"V20",m.Design(),gain/10.,true);
                const auto label="steady_"+mode+"_"+std::to_string(t+100).substr(1);
                arrivals=assigned(probe.record(9+2*(i%4),1.,trace,"",label));
                check(probe.paths()==m.Paths() && probe.design()==m.Design(),"current paths");
            } else {
                for(size_t j=0;j<ref.size();++j)
                    arrivals.push_back(ref[j]+delays[j]+before[j]-base[j].relays);
            }
            m.Observe(arrivals);
            out<<"steady\t"<<mode<<'\t'<<t<<'\t'<<gain<<'\t'
               <<(m.Target()<0?"probe":"learn")<<'\t'<<m.Changed()<<'\t'
               <<(m.Signal()<0?"NA":std::to_string(m.Signal()))<<'\t'<<m.Ack()
               <<'\t'<<c<<'\t'<<m.Offset()<<'\t'<<csv(before)<<'\t'<<csv(arrivals)
               <<'\t'<<csv(lengths(m.Paths()))<<'\t'<<stateName(m.Status())<<'\n';
        } while(m.Status()==State::Running);
        result.emplace(mode,m);
    }
    out.close();
    check(out.good(),"trajectory");
    if(active) {
        trace.close();
        check(trace.good(),"training write");
    }
    for (const auto& item:result) check(item.second.Status()==State::Aligned,"window refused");
    const auto& early=result.at("A00");
    check(early.Design()==readDesign(target) && early.Offset()==offset(target),"earliest control");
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
        std::map<std::string,int> seen;
        for (const auto& mode:modes) {
            const auto& m=result.at(mode);
            auto entry=seen.emplace(m.Design(),m.Offset());
            if (entry.second) evaluate(i,gain,mode,m,fixed);
            else check(entry.first->second==m.Offset(),"alias clock");
        }
    }
    std::cout<<"WINDOW_PASS "<<id<<std::endl;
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
        std::cerr<<"WINDOW ERROR "<<e.what()<<std::endl;
        if(active) NmsdkTests::ShutdownEngineForPulseLibTests();
        return 1;
    }
}

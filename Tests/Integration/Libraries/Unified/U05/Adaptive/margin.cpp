// U05.13. Fit before exposing the new terminal perturbations.
#include "NJointMarginLearner.h"
#include "../WidthExperiment.h"
#include <filesystem>
#include <map>
#include <sstream>

using namespace WidthExperiment;
namespace {
using Joint=NJointMarginLearner;
using Paths=std::vector<Joint::Path>;
using Cut=Joint::Decision;
const int cycle[][5]={{104,301,191,477,104},{101,284,186,479,101},{132,363,242,458,132},
    {151,422,195,330,151},{121,423,190,295,121},
    {168,424,230,355,168},{111,269,199,471,111}};
const std::vector<std::string> signs{"mm","mp","pm","pp"};
const std::vector<std::string> patterns{"00","10","01","20","02","11","back"};

Waves sample(int i) {
    return {Series{20,cycle[i/4][i%4],520}, Series{60,cycle[i/4][i%4+1],520}};
}
std::vector<Trial> stimuli(int i,bool test) {
    const auto w=sample(i);
    std::vector<Trial> rows;
    if (!test) {
        rows={{"center",w},{"quiet",{}},{"lineA",{w[0],{}}},{"lineB",{Series{},w[1]}}};
        for (int j=0;j<2;++j) for (int k=0;k<3;++k) {
            auto copy=w;
            copy[j].erase(copy[j].begin()+k);
            rows.push_back({"drop"+std::to_string(3*j+k+1),copy});
        }
    }
    for (const auto& pattern:patterns) {
        if (!test && pattern=="20") break;
        for (const auto& sign:signs) {
            auto copy=w;
            for (int j=0;j<2;++j) {
                copy[j][1]+=sign[j]=='m'?-20:20;
                if (pattern!="back") copy[j][2]+=pattern[j]-'0';
            }
            rows.push_back({pattern+sign,copy});
        }
    }
    check(rows.size()==(test?28:22),"stimulus count");
    rows.push_back({"pulse",{Series{20},Series{20}}});
    return rows;
}

Paths readPaths(const std::string& dir) {
    std::ifstream f(dir+"paths.tsv");
    Paths paths(6);
    for(auto& p:paths)
        check(bool(f>>p.address>>p.lag>>p.length>>p.contacts>>p.relays),"path fields");
    f>>std::ws;
    check(f.eof(),"unexpected path data");
    return paths;
}
std::string design(const Paths& paths) {
    std::ostringstream s;
    s<<"U05W1 W 2 12 73 6";
    for (const auto& p:paths)
        s<<' '<<p.address<<' '<<p.lag<<' '<<p.length<<' '<<p.contacts<<' '<<p.relays;
    return s.str();
}
std::string folder(int n) { return "S0"+std::to_string(n)+"/"; }

void contract() {
    const Paths p{{12,40,5,2,20},{73,0,1,1,2}};
    reject([&]{Joint invalid(p,{0,0});});
    reject([&]{Joint invalid(p,{1});});
    reject([&]{Joint invalid(p,{2});});
    Joint m(p,{0},3);
    const Cut a{0.,.6,.2,true},b{0.,.6,.25,true},no{.6,.5,.55,false};
    reject([&]{m.UndoStep();});
    reject([&]{m.Observe({0.,.5,.5,true});});
    m.Observe(a);
    check(m.Step()==1 && m.Paths()[0].length==4 && m.Paths()[0].relays==21 &&
          m.Paths()[1]==p[1],"coupled unit move");
    m.Observe(b);
    m.Observe({0.,.6,.25+1.e-11,true});
    m.Observe(no);
    check(m.Best()==1 && m.Status()==Joint::State::Returning,"tie or refusal");
    m.UndoStep();
    m.UndoStep();
    check(m.Step()==1 && m.Choice().threshold==.25 && m.Edits()==6,"restore measured choice");
    reject([&]{m.Observe(a);});
    Joint r(p,{0},1);
    r.Observe(no); r.Observe(no); r.UndoStep();
    check(r.Status()==Joint::State::Refused && r.Paths()==p && r.Edits()==4,"refusal rollback");
    reject([&]{r.Choice();});
    Joint last(p,{0},1);
    last.Observe(no); last.Observe(a);
    check(last.Status()==Joint::State::Selected && last.Best()==1,"last admitted");
}

std::pair<Cut,Cut> measure(int i,int gain,const Paths& paths,int step) {
    auto dir=folder(step);
    check(std::filesystem::create_directory(dir),"existing candidate");
    Experiment exp(stimuli(i,false),sample(i),"V20",design(paths),gain/10.,true);
    check(exp.paths()==paths,"active candidate");
    std::ofstream trace(dir+"train.tsv"),geometry(dir+"paths.tsv");
    trace<<std::setprecision(17);
    for (auto p:paths)
        geometry<<p.address<<'\t'<<p.lag<<'\t'<<p.length<<'\t'<<p.contacts<<'\t'<<p.relays<<'\n';
    geometry.close();
    check(geometry.good() && readPaths(dir)==paths,"saved candidate");
    const auto positive=exp.record(0,1.,trace);
    const double upper=positive.peak(520,1021);
    double lower=std::max(positive.peak(0,520),positive.peak(1021));
    for (int k=1;k<=3;++k) lower=std::max(lower,exp.record(k,1.,trace).peak());
    NOmissionThresholdLearner omissions(6,lower,upper);
    for (int k=0;k<6;++k) omissions.ObserveOmission(k,exp.record(4+k,1.,trace).peak());
    const auto k1=omissions.Finish();
    NToleranceThresholdLearner original(4,k1.lower,k1.upper),expanded(12,k1.lower,k1.upper);
    for(int k=0;k<12;++k) {
        const auto corner=exp.record(10+k,1.,trace);
        const auto inside=corner.peak(520,1021);
        const auto outside=std::max(corner.peak(0,520),corner.peak(1021));
        if (k<4) original.ObservePositive(k,inside,outside);
        expanded.ObservePositive(k,inside,outside);
    }
    trace.close();
    check(trace.good() && exp.paths()==paths,"calibration trace");
    return {original.Finish().capped,expanded.Finish().capped};
}
double accepted(Cut c) { return c.admitted?c.threshold:1.; }

void train(int i,int gain,const std::string& src,double k2) {
    Joint model(readPaths(src),{1,4});
    std::ofstream steps("steps.tsv"),arms("arms.tsv"),last("last.tsv");
    arms<<std::setprecision(17)<<"arm\tstep\tthreshold\n";
    steps<<std::setprecision(17)<<"step\tlower\tupper\tthreshold\tadmitted\tbest\tedits\n";
    while(model.Status()==Joint::State::Measuring) {
        const int n=model.Step();
        const auto count=model.Edits();
        const auto scores=measure(i,gain,model.Paths(),n);
        if (!n) {
            check(scores.first.admitted && scores.first.threshold==k2,"K2 mismatch");
            arms<<"K\t0\t"<<k2<<"\nR\t0\t"<<accepted(scores.second)<<'\n';
        }
        const auto s=scores.second;
        model.Observe(s);
        steps<<n<<'\t'<<s.lower<<'\t'<<s.upper<<'\t'<<accepted(s)<<'\t'
             <<int(s.admitted)<<'\t'<<model.Best()<<'\t'<<count<<'\n';
    }
    while(model.Status()==Joint::State::Returning) model.UndoStep();
    const auto th=model.Status()==Joint::State::Selected?model.Choice().threshold:1.;
    check(model.Paths()==readPaths(folder(model.Step())),"rollback");
    last<<model.Best()<<'\t'<<model.Edits()<<'\n';
    arms<<"J\t"<<model.Step()<<'\t'<<th<<'\n';
    steps.close(); arms.close(); last.close();
    check(steps.good() && arms.good() && last.good(),"decision logs");
}

void test(int i,int gain,double previous) {
    std::ifstream choices("arms.tsv");
    std::string header;
    check(bool(std::getline(choices,header)) && header=="arm\tstep\tthreshold","arm header");
    std::ofstream trace("test.tsv"),first("first.tsv");
    trace<<std::setprecision(17);
    first<<"arm\tpattern\tcorner\ttick\n";
    for (char arm:std::string("KRJ")) {
        int step;
        double threshold;
        char tag;
        check(bool(choices>>tag>>step>>threshold) && tag==arm && step>=0 && step<=5 &&
              threshold>0. && threshold<=1.,"arm data");
        const auto paths=readPaths(folder(step));
        for (bool back:{false,true}) {
            Experiment exp(stimuli(i,true),sample(i),"V20",design(paths),(back?28-gain:gain)/10.,true);
            check(paths==exp.paths(),"frozen paths");
            for (int k=back?24:0;k<(back?28:24);++k) {
                const auto r=exp.record(k,back?previous:threshold,trace,std::string(1,arm));
                const auto tick=std::find(r.out.begin(),r.out.end(),1.)-r.out.begin();
                first<<arm<<'\t'<<patterns[k/4]<<'\t'<<signs[k%4]<<'\t'<<tick<<'\n';
            }
        }
    }
    choices>>std::ws;
    first.close(); trace.close();
    check(choices.eof() && first.good() && trace.good(),"control logs");
}
} // namespace

int main(int argc,char** argv) {
    std::locale::global(std::locale::classic());
    try {
        contract();
        if (argc==2 && std::string(argv[1])=="--self-test") {
            std::cout<<"MARGIN_CONTRACT_PASS\n";
            return 0;
        }
        check(argc==4,"ID prior_dir train|test");
        const std::string key=argv[1],stage=argv[3];
        check(key.size()==5 && (key.substr(0,3)=="T12" || key.substr(0,3)=="T16"),"transition");
        const int i=std::stoi(key.substr(3))-1,gain=std::stoi(key.substr(1,2));
        check(i>=0 && i<28 && (stage=="train" || stage=="test"),"target or stage");
        check(!std::filesystem::exists(stage=="train"?"steps.tsv":"test.tsv"),"existing output");
        const auto src=std::string(argv[2])+"/"+key+"/A00/";
        double fixed,lo,hi,k2;
        std::ifstream t(src+"threshold.tsv");
        check(bool(t>>fixed>>lo>>hi>>k2) && fixed>0 && fixed<1.,"prior thresholds");
        NmsdkTests::SetPulseLibTestExecutable(argv[0]);
        if (stage=="train") train(i,gain,src,k2);
        else test(i,gain,fixed);
        NmsdkTests::ShutdownEngineForPulseLibTests();
        std::cout<<"MARGIN_PASS "<<key<<" "<<stage<<std::endl;
        return 0;
    } catch (const std::exception& e) {
        std::cerr<<"MARGIN ERROR "<<e.what()<<std::endl;
        return 1;
    }
}

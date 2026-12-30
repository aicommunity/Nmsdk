// U05.09: one shared bit and interval memory, compared with Q.
#include "NIntervalRelayLearner.h"
#include <type_traits>
#include "NOverlappingRelayLearner.h"
#include <memory>
#include "NToleranceThresholdLearner.h"
#include "../WidthExperiment.h"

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

using Stem=NActiveStemLearner;
using Calibrator=NToleranceThresholdLearner;
using Q=NOverlappingRelayLearner;
using Window=NIntervalRelayLearner;

void testContract() {
    using State=Window::State;
    const std::vector<Stem::Path> p{{12,400,25,2,3},{12,0,1,1,1}};
    const std::vector<int> ref{123,522};
    reject([&]{Window invalid(p,ref,1,4);});
    reject([&]{Window invalid(p,ref,0,1);});
    reject([&]{Window invalid(p,ref,2,1);});
    Window w(p,ref,1,3);
    reject([&]{w.Observe({30});});
    check(w.Observe({126,524})==State::Running && w.Signal()==1 && w.Paths()==p &&
          w.Lower()==1 && w.Upper()==2,"upper half");
    check(w.Observe({126,524})==State::Running && w.Signal()==0 &&
          w.Paths()[0].relays==2 && !w.Lower() && !w.Upper(),"lower half");
    check(w.Observe({125,524})==State::Aligned && !w.Signal(),"confirmation");
    reject([&]{w.Observe(ref);});
    Window budget(p,ref,1,2,1),missing(p,ref,1,2),outside(p,ref,1,1);
    check(budget.Observe({122,523})==State::Budget && budget.Paths()==p &&
          budget.Offset()==0 && budget.Lower()==1,"budget");
    check(missing.Observe({123,-1})==State::MissingEvent && missing.Paths()==p &&
          missing.Signal()==-1,"missing");
    check(outside.Observe({125,524})==State::Range && outside.Paths()==p,"range");
    auto high=p;
    high[1].relays=641;
    Window limit(high,ref,1,1);
    check(limit.Observe({126,522})==State::Limit && limit.Paths()==high &&
          limit.Offset()==0,"atomic limit");
    Window zero(p,ref,0,0);
    check(zero.Observe({124,522})==State::Running && zero.Signal()==1 &&
          zero.Paths()[0].relays==2 && zero.Observe(ref)==State::Aligned,"fixed clock");
}

std::pair<int,int> bounds(double gain) {
    std::ifstream in("../../../protocol/bounds.tsv");
    int key,lo,hi;
    while(in>>key>>lo>>hi) if(key==(gain==1.2?12:16)) return {lo,hi};
    throw std::runtime_error("missing calibration");
}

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
template<class Local> void run(const std::string& id) {
    check(id.size()==3 || id.size()==5,"model id");
    const auto suffix=id.substr(id.size()-2), scheme=id.substr(0,id.size()-2);
    check(scheme=="D" || scheme=="Q12" || scheme=="Q16" || scheme=="W12" || scheme=="W16","scheme");
    const int i=std::stoi(suffix)-1;
    check(i>=0 && i<28,"id");
    const auto dir="../D"+suffix+"/";
    const bool direct=scheme=="D";
    const double gain=direct?0.:(scheme.back()=='2'?1.2:1.6);
    constexpr int firstTest=9,total=38;
    const int own=firstTest+2*(i%4), firstCorner=22+4*(i%4);
    const auto waves=sample(i);
    std::string design=direct?"":readDesign(dir);
    if(!direct) {
        std::ifstream input(dir+"reference.tsv");
        std::vector<int> reference(6);
        for (auto& v:reference) check(bool(input>>v) && v>=0,"arrival reference");
        std::ofstream trace("iterations.tsv"),history("steps.tsv"),signalsFile("signals.tsv"),memory;
        if constexpr(std::is_same_v<Local,Window>) memory.open("memory.tsv");
        trace<<std::setprecision(17);
        std::unique_ptr<Local> learner;
        std::vector<Stem::Path> initial;
        Waves measured;
        do {
            Experiment probe(stimuli(i),waves,"V20",design,gain,true);
            if(!learner) {
                initial=probe.paths();
                if constexpr(std::is_same_v<Local,Window>) {
                    const auto range=bounds(gain);
                    learner=std::make_unique<Window>(initial,reference,range.first,range.second,40);
                } else learner=std::make_unique<Q>(initial,reference,Q::Policy::DeficitBand,40);
            }
            check(probe.paths()==learner->Paths() && learner->Design()==design,"current edit");
            const int step=learner->Presentations()+1, c=learner->Offset();
            const auto response=probe.record(own,1.,trace,"","iter"+std::string(step<10?"0":"")+std::to_string(step));
            if (step==1) measured=response.fronts;
            auto arrivals=assigned(response);
            if constexpr(std::is_same_v<Local,Window>)
                memory<<step<<'\t'<<learner->Lower()<<'\t'<<learner->Upper();
            const auto state=learner->Observe(arrivals);
            if constexpr(std::is_same_v<Local,Window>)
                memory<<'\t'<<learner->Lower()<<'\t'<<learner->Upper()<<'\n';
            signalsFile<<step<<'\t'<<learner->Signal()<<'\n';
            history<<step<<'\t'<<c<<'\t'<<learner->Offset()<<'\t'<<int(state==Local::State::Aligned);
            for(const auto& p:probe.paths()) history<<'\t'<<p.relays;
            for(int t:arrivals) history<<'\t'<<t;
            for(const auto& p:learner->Paths()) history<<'\t'<<p.relays;
            history<<'\n';
            check(probe.design()==design,"edit only after recording");
            design=learner->Design();
        } while (learner->Status()==Local::State::Running);
        trace.close();
        history.close();
        signalsFile.close();
        if constexpr(std::is_same_v<Local,Window>) {
            memory.close();
            check(memory.good(),"memory write");
        }
        check(trace.good() && history.good() && signalsFile.good(),"iterations write");
        if (learner->Status()!=Local::State::Aligned) {
            std::ofstream refusal("refused.txt");
            refusal<<int(learner->Status())<<'\n';
            refusal.close();
            check(refusal.good(),"refusal write");
            std::cout<<"RELAY_REFUSED "<<id<<std::endl;
            return;
        }
        // Use the initial stem trains only after the learner has stopped.
        auto target=Stem::Fit(initial,{{12,waves[0]},{73,waves[1]}},{{12,measured[0]},{73,measured[1]}});
        check(target.admitted && target.offset==learner->Offset() && target.paths==learner->Paths()
              && target.design==design,"U05.05 terminal control");
        std::cout<<"FIT_MATCH "<<id<<" "<<target.offset<<std::endl;
    }
    {
        Experiment exp(stimuli(i),waves,"V20",design,gain,true);
        if(direct) exp.grow("V20");
        const auto saved=exp.design();
        exp.save();
        std::ofstream trace("trace.tsv");
        trace<<std::setprecision(17)<<"trial\ttick\ta\tb\tsa\tsb\tv\tout\n";
        const auto positive=exp.record(own,1.,trace);
        if(direct) {
            auto ref=assigned(positive);
            std::ofstream reference("reference.tsv");
            for(size_t j=0;j<ref.size();++j) {
                check(ref[j]>=0,"direct event missing");
                reference<<(j?"\t":"")<<ref[j];
            }
            reference<<'\n';
            reference.close();
            check(reference.good(),"reference write");
        }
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
        const double calibrated=k2.admitted?k2.threshold:1.;
        double fixed=calibrated;
        if(!direct) {
            std::ifstream in(dir+"threshold.tsv");
            check(bool(in>>fixed) && fixed>0 && fixed<=1.,"original threshold");
        }
        std::ofstream scale("threshold.tsv");
        scale<<std::setprecision(17)<<fixed<<'\t'<<k2.lower<<'\t'<<k2.upper<<'\t'<<calibrated<<'\n';
        scale.close();
        check(scale.good(),"threshold write");
        for (int k=firstTest;k<total;++k)
            if (k!=own && (k<firstCorner || k>=firstCorner+4)) exp.record(k,1.,trace);
        for (int k=firstTest;k<total;++k) if(fixed<1.) exp.record(k,fixed,trace,"f_");
        for (int k=firstTest;k<total;++k) if(calibrated<1.) exp.record(k,calibrated,trace,"k_");
        trace.close();
        check(trace.good() && saved==exp.design(),"trace or geometry");
        exp.inspect();
    }
    {
        Experiment fresh(stimuli(i),waves,"V20",readDesign(""),gain,true);
        std::ofstream cold("cold.tsv");
        cold<<std::setprecision(17);
        fresh.record(own,1.,cold);
        cold.close();
        check(cold.good(),"cold write");
    }
    std::cout<<"RELAY_PASS "<<id<<std::endl;
}
} // namespace
int main(int argc,char** argv) {
    std::locale::global(std::locale::classic());
    NmsdkTests::SetPulseLibTestExecutable(argv[0]);
    try {
        check(argc==2,"expected ID");
        testContract();
        const std::string id=argv[1];
        check(!id.empty(),"model name");
        if (id.front()=='W') run<Window>(id);
        else run<Q>(id);
        NmsdkTests::ShutdownEngineForPulseLibTests();
        return 0;
    } catch (const std::exception& e) {
        std::cerr<<"RELAY ERROR "<<e.what()<<std::endl;
        NmsdkTests::ShutdownEngineForPulseLibTests();
        return 1;
    }
}

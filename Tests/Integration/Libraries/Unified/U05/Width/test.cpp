// Coupled width, timing and contact growth on two prespecified panels.
#include "../WidthExperiment.h"

using namespace WidthExperiment;
namespace {
const int cycle[][5]={{120,320,220,420,120},{145,355,235,405,145}};

Waves sample(int i,bool swap=false,int shift=0) {
    int a=cycle[i/4][i%4],b=cycle[i/4][i%4+1];
    if (swap) std::swap(a,b);
    return {Series{20+shift,a+shift,520+shift},Series{60+shift,b+shift,520+shift}};
}

std::string changeKey(int j,int delta) {
    return std::string(j?"B":"A")+(delta>0?"+":"")+std::to_string(delta);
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
    for (int j=0;j<2;++j) for (int delta:{-32,-5,5,32}) {
        auto copy=w;
        copy[j][1]+=delta;
        for (int k=i/4*4;k<i/4*4+4;++k)
            check(copy!=sample(k) && copy!=sample(k,true),"control collision");
        rows.push_back({changeKey(j,delta),copy});
    }
    for (int delta:{10,20,30,60}) {
        auto copy=w;
        copy[0][1]+=delta;
        copy[1][1]+=delta;
        rows.push_back({"X+"+std::to_string(delta),copy});
    }
    rows.push_back({"pulse",{Series{20},Series{20}}});
    return rows;
}

using Calibrator=NOmissionThresholdLearner;

void testContract() {
    Calibrator rule(2,.1,.6);
    rule.ObserveOmission(1,.2);
    reject([&]{rule.ObserveOmission(1,.3);});
    reject([&]{rule.ObserveOmission(2,.3);});
    reject([&]{rule.ObserveOmission(0,std::numeric_limits<double>::quiet_NaN());});
    bool incomplete=false;
    try { rule.Finish(); } catch (const std::logic_error&) { incomplete=true; }
    check(incomplete,"premature decision");
    rule.ObserveOmission(0,.4);
    auto decision=rule.Finish();
    check(decision.admitted && decision.threshold==.5 && decision.lower==.4,"calibration");
    check(!Calibrator::Midpoint(.5,.5).admitted &&
          !Calibrator::Midpoint(.5,std::nextafter(.5,1.)).admitted &&
          !Calibrator::Midpoint(.6,.5).admitted,"refusal");
}

void run(const std::string& id) {
    check(id.size()==3 || id.size()==5,"model id");
    auto scheme=id.substr(0,id.size()-2);
    check(scheme=="A" || scheme=="H" || scheme=="C10" || scheme=="V10" ||
          scheme=="C20" || scheme=="V20","unknown scheme");
    const int i=std::stoi(id.substr(id.size()-2))-1;
    check(i>=0 && i<8,"choose model 1..8");
    {
        Experiment exp(stimuli(i),sample(i),scheme,"");
        exp.grow(scheme);
        const auto saved=exp.design();
        exp.save();
        std::ofstream trace("trace.tsv");
        trace<<std::setprecision(17)<<"trial\ttick\ta\tb\tv\tout\n";
        constexpr int firstTest=9, total=30;
        const int own=firstTest+2*(i%4);
        const auto positive=exp.record(own,1.,trace);
        const double upper=positive.peak(520,1021);
        double lower=std::max(positive.peak(0,520),positive.peak(1021));
        for (int k=0;k<3;++k) lower=std::max(lower,exp.record(k,1.,trace).peak());
        auto base=Calibrator::Midpoint(lower,upper);
        Calibrator additional(6,lower,upper);
        for (int event=0;event<6;++event)
            additional.ObserveOmission(event,exp.record(event+3,1.,trace).peak());
        const auto augmented=additional.Finish();
        const auto threshold1=augmented.admitted?augmented.threshold:1.;
        std::ofstream scale("threshold.tsv");
        scale<<std::setprecision(17)<<lower<<'\t'<<upper<<'\t'<<(base.admitted?base.threshold:1.)<<'\t'
             <<augmented.lower<<'\t'<<upper<<'\t'<<threshold1<<'\n';
        scale.close();
        check(scale.good(),"threshold write");
        for (int k=firstTest;k<total;++k) if (k!=own) exp.record(k,1.,trace);
        if (base.admitted) for (int k=firstTest;k<total;++k) exp.record(k,base.threshold,trace,"k0_");
        if (augmented.admitted)
            for (int k=firstTest;k<total;++k) exp.record(k,threshold1,trace,"k1_");
        trace.close();
        check(trace.good() && saved==exp.design(),"trace or geometry");
        exp.inspect();
    }
    {
        std::ifstream in("design.txt");
        std::string saved;
        check(bool(std::getline(in,saved)) && !saved.empty(),"disk design");
        Experiment fresh(stimuli(i),sample(i),scheme,saved);
        std::ofstream cold("cold.tsv");
        cold<<std::setprecision(17);
        fresh.record(9+2*(i%4),1.,cold);
        cold.close();
        check(cold.good(),"cold write");
    }
    std::cout<<"WIDTH_PASS "<<id<<std::endl;
}
} // namespace
int main(int argc,char** argv) {
    std::locale::global(std::locale::classic());
    NmsdkTests::SetPulseLibTestExecutable(argv[0]);
    try {
        check(argc==2,"expected ID");
        testContract();
        run(argv[1]);
        NmsdkTests::ShutdownEngineForPulseLibTests();
        return 0;
    } catch (const std::exception& e) {
        std::cerr<<"WIDTH ERROR "<<e.what()<<std::endl;
        NmsdkTests::ShutdownEngineForPulseLibTests();
        return 1;
    }
}

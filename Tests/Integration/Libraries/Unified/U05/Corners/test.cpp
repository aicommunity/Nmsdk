// U05.04: identical V20 geometry for three thresholds on six cycles.
#include "NToleranceThresholdLearner.h"
#include "../WidthExperiment.h"

using namespace WidthExperiment;
namespace {
const int cycle[][5]={{120,320,220,420,120},{145,355,235,405,145},
    {130,340,245,425,130},{168,378,268,438,168},{115,291,193,393,115},{156,326,211,416,156}};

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
    for (int delta:{10,30,60}) {
        auto copy=w;
        copy[0][1]+=delta;
        copy[1][1]+=delta;
        rows.push_back({"X+"+std::to_string(delta),copy});
    }
    check(rows.size()==29,"corner offset");
    for (int k=i/4*4;k<i/4*4+4;++k) for (int dx:{-20,20}) for (int dy:{-20,20}) {
        auto shifted=sample(k);
        shifted[0][1]+=dx;
        shifted[1][1]+=dy;
        rows.push_back({"corner"+std::to_string(k+1)+"_"+(dx<0?"m":"p")+(dy<0?"m":"p"),shifted});
    }
    check(rows.size()==45,"evaluation rows");
    rows.push_back({"pulse",{Series{20},Series{20}}});
    return rows;
}

using Calibrator=NToleranceThresholdLearner;

void testContract() {
    reject([]{Calibrator bad(0,.1,.4);});
    reject([]{Calibrator bad(2,std::numeric_limits<double>::infinity(),.4);});
    Calibrator rule(2,0.,1.);
    rule.ObservePositive(1,.75,.125);
    reject([&]{rule.ObservePositive(1,.1,.2);});
    reject([&]{rule.ObservePositive(2,.1,.2);});
    reject([&]{rule.ObservePositive(0,std::numeric_limits<double>::quiet_NaN(),.1);});
    reject([&]{rule.ObservePositive(0,.1,std::numeric_limits<double>::infinity());});
    bool incomplete=false;
    try { rule.Finish(); } catch (const std::logic_error&) { incomplete=true; }
    check(incomplete,"premature decision");
    rule.ObservePositive(0,.375,.0625);
    auto r=rule.Finish();
    check(r.original.threshold==.5 && r.capped.admitted && r.capped.threshold==.3671875 &&
          r.midpoint.admitted && r.midpoint.threshold==.25,"cap or midpoint");
    Calibrator keep(1,0.,1.);
    keep.ObservePositive(0,.875,.125);
    check(keep.Finish().capped.admitted && keep.Finish().capped.threshold==.5,"unchanged");
    Calibrator high(1,0.,1.);
    high.ObservePositive(0,.875,.625);
    check(!high.Finish().capped.admitted && high.Finish().midpoint.admitted,"raised lower");
    for (double ceiling:{.25,.5,std::nextafter(.5,1.)}) {
        Calibrator gap(1,.5,1.);
        gap.ObservePositive(0,ceiling,.1);
        check(!gap.Finish().capped.admitted && !gap.Finish().midpoint.admitted,"refusal");
    }
}

void run(const std::string& id) {
    check(id.size()==5 && id.substr(0,3)=="V20" &&
          id.find_first_not_of("0123456789",3)==std::string::npos,"expected V20nn");
    const int i=std::stoi(id.substr(3))-1;
    check(i>=0 && i<24,"model number");
    constexpr int firstTest=9, total=45;
    const int own=firstTest+2*(i%4);
    const int firstCorner=29+4*(i%4);
    {
        Experiment exp(stimuli(i),sample(i),"V20","");
        exp.grow("V20");
        const auto saved=exp.design();
        exp.save();
        std::ofstream trace("trace.tsv");
        trace<<std::setprecision(17)<<"trial\ttick\ta\tb\tv\tout\n";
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
        const auto result=calibration.Finish();
        check(result.original.threshold==k1.threshold && result.original.admitted==k1.admitted,
              "K1 calibration");
        const std::array<Calibrator::Decision,3> rules{k1,result.capped,result.midpoint};
        std::ofstream scale("threshold.tsv");
        scale<<std::setprecision(17);
        for (size_t j=0;j<rules.size();++j) {
            const auto& d=rules[j];
            check(!d.admitted || d.threshold<1.,"threshold sentinel");
            if (j) scale<<'\t';
            scale<<d.lower<<'\t'<<d.upper<<'\t'<<(d.admitted?d.threshold:1.);
        }
        scale<<'\n';
        scale.close();
        check(scale.good(),"threshold write");
        // Only now expose the control records. Training responses are reused.
        for (int k=firstTest;k<total;++k)
            if (k!=own && (k<firstCorner || k>=firstCorner+4)) exp.record(k,1.,trace);
        for (size_t j=0;j<rules.size();++j) if (rules[j].admitted)
            for (int k=firstTest;k<total;++k)
                exp.record(k,rules[j].threshold,trace,"k"+std::to_string(j+1)+"_");
        trace.close();
        check(trace.good() && saved==exp.design(),"trace or geometry");
        exp.inspect();
    }
    {
        std::ifstream in("design.txt");
        std::string saved;
        check(bool(std::getline(in,saved)) && !saved.empty(),"disk design");
        Experiment fresh(stimuli(i),sample(i),"V20",saved);
        std::ofstream cold("cold.tsv");
        cold<<std::setprecision(17);
        fresh.record(own,1.,cold);
        cold.close();
        check(cold.good(),"cold write");
    }
    std::cout<<"CORNERS_PASS "<<id<<std::endl;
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
        std::cerr<<"CORNERS ERROR "<<e.what()<<std::endl;
        NmsdkTests::ShutdownEngineForPulseLibTests();
        return 1;
    }
}

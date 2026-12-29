// Standalone cold-restoration test of the two U05.02 threshold rules.
#include "NOmissionThresholdLearner.h"
#include <limits>
#include "NFixedTopologyLearner.h"
#include "NDatasetMatrix.h"
#include "NPulseLTZoneCommon.h"
#include "NPulseSynapse.h"
#include "NPulseChannel.h"
#include "ConsoleLikeInit.h"
#include <array>
#include <fstream>
#include <iomanip>
#include <iostream>
#include <locale>
#include <stdexcept>

using namespace RDK;
using namespace NMSDK;
namespace {
using Learner=NFixedTopologyLearner;
using Series=std::vector<int>;
using Waves=std::array<Series,2>;
constexpr int nTicks=1600, hz=20000;
const int cycle[]={120,320,220,420,120};

void check(bool value,const std::string& msg) {
    if (!value) throw std::runtime_error(msg);
}
template<class F> void reject(F fn) {
    try { fn(); }
    catch (const std::invalid_argument&) { return; }
    throw std::runtime_error("invalid control accepted");
}
void initTree(const UEPtr<UContainer>& node) {
    if (!node->IsInit()) node->Init();
    check(node->IsInit(),"init");
    for (int i=0;i<node->GetNumComponents();++i) initTree(node->GetComponentByIndex(i));
}

Waves sample(int i,bool swap=false,int shift=0) {
    int a=cycle[i],b=cycle[i+1];
    if (swap) std::swap(a,b);
    return {Series{20+shift,a+shift,520+shift},Series{60+shift,b+shift,520+shift}};
}

std::string changeKey(int j,int delta) {
    return std::string(j?"B":"A")+(delta>0?"+":"")+std::to_string(delta);
}

struct Trial { std::string name; Waves waves; };
std::vector<Trial> stimuli(int i) {
    const auto w=sample(i);
    std::vector<Trial> rows{{"quiet",{}},{"lineA",{w[0],{}}},{"lineB",{Series{},w[1]}}};
    for (int j=0;j<2;++j) for (int t=0;t<3;++t) {
        auto copy=w;
        copy[j].erase(copy[j].begin()+t);
        rows.push_back({"drop"+std::to_string(3*j+t+1),copy});
    }
    for (int k=0;k<4;++k) for (bool swap:{false,true})
        rows.push_back({std::string(swap?"refN":"refP")+std::to_string(k+1),sample(k,swap)});
    rows.push_back({"shiftP"+std::to_string(i+1),sample(i,false,37)});
    for (int j=0;j<2;++j) for (int delta:{-32,-5,5,32}) {
        auto copy=w;
        copy[j][1]+=delta;
        for (int k=0;k<4;++k)
            check(copy!=sample(k) && copy!=sample(k,true),"control collision");
        rows.push_back({changeKey(j,delta),copy});
    }
    return rows;
}

struct Cable {
    UEPtr<NPulseMembrane> soma;
    std::vector<UEPtr<NPulseSynapse>> contacts;
    int column,delay;
};
struct Response {
    std::vector<double> v,out;
    double peak(int start=0,int past=nTicks) const {
        return *std::max_element(v.begin()+start,v.begin()+past);
    }
};
class Experiment {
    UEPtr<UEnvironment> env;
    UEPtr<UNet> model;
    UEPtr<NDatasetMatrix> dataset;
    UEPtr<NPulseNeuron> neuron;
    UEPtr<Learner> learner;
    UEPtr<NPulseLTZoneCommon> zone;
    std::array<UEPtr<NPulseGeneratorTransit>,2> src;
    std::vector<Cable> cables;
    std::vector<Trial> rows;
public:
    Experiment(int i,const std::string& saved):rows(stimuli(i)) {
        const auto& core=NmsdkTests::InitEngineForPulseLibTests();
        env=core.environment;
        if (auto log=env->GetLogger()) {
            log->SetDebugMode(false);
            log->SetDebugSysEventsMask(0);
        }
        env->DestroyModel();
        env->SetUseIndTimeStepFlag(false);
        env->SetMinInterstepsInterval(0);
        env->SetMaxCalcTime(0);
        env->GetTime().SetTime(ULongTime(0));
        check(env->CreateModel("NModel"),"create model");
        model=dynamic_pointer_cast<UNet>(env->GetModel());
        check(bool(model),"model");
        model->SetGlobalTimeStep(hz);
        dataset=dynamic_pointer_cast<NDatasetMatrix>(core.storage->TakeObject("NDatasetMatrix"));
        learner=dynamic_pointer_cast<Learner>(core.storage->TakeObject("NFixedTopologyLearner"));
        check(bool(dataset) && bool(learner),"registration");
        const int n=int(rows.size());
        MDMatrix<double> matrix;
        matrix.Assign(3*n,2,-1.);
        MDMatrix<int> labels;
        labels.Assign(1,n,1);
        for (int r=0;r<n;++r) for (int j=0;j<2;++j) {
            double prior=0.;
            int k=0;
            for (int tick:rows[r].waves[j]) {
                const double time=tick/double(hz);
                matrix(3*r+k++,j)=time-prior;
                prior=time;
            }
        }
        dataset->Name="Dataset";
        dataset->SetEnvironment(env);
        dataset->SetGlobalTimeStep(hz);
        dataset->NumSamples=n;
        dataset->NumFeatures=2;
        dataset->MaxSpikesPerFeature=3;
        dataset->MatrixData=matrix;
        dataset->MatrixClasses=labels;
        dataset->Delay=.1;
        dataset->AdvanceSampleAfterBurst=true;
        dataset->LoopSamples=false;
        dataset->Iteration=0;
        dataset->StateGeneration=2;
        learner->Name="Segmented";
        learner->SetEnvironment(env);
        learner->SetGlobalTimeStep(hz);
        UEPtr<UContainer> data=dataset,component=learner;
        check(model->AddComponent(data)!=ForbiddenId && model->AddComponent(component)!=ForbiddenId,"attach");
        neuron=learner->RestoreDesign(saved);
        check(saved==design() && learner->Finished(),"frozen design");
        model->Init();
        for (int j=0;j<2;++j) {
            src[j]=dataset->GetComponentL<NPulseGeneratorTransit>("Generator"+std::to_string(j+1),true);
            check(bool(src[j]),"generator");
            src[j]->PulseLength=.001;
            src[j]->FrequencyDeviation=0.;
            src[j]->Amplitude=1.;
        }
        reject([&]{learner->Attach({{12,src[0]},{73,src[0]}});});
        learner->Attach({{73,src[1]},{12,src[0]}});
        model->Build();
        initTree(model);
        check(model->Reset(),"reset first");
        zone=neuron->GetComponentL<NPulseLTZoneCommon>("LTZone",true);
        check(bool(zone) && zone->Threshold.GetData()==1. && zone->UseAveragePotential.GetData(),"zone");
        inspect();
    }
    void inspect() {
        cables.clear();
        check(learner->Paths().size()==6 && neuron->NumSomaMembraneParts.GetData()==6,"six branches");
        size_t j=0;
        for (const auto& p:learner->Paths()) {
            const auto idx=std::to_string(++j);
            const auto prefix="Dendrite"+idx+"_";
            check(!neuron->GetComponentL<NPulseMembrane>(prefix+std::to_string(p.length+1),true),"long branch");
            const int column=p.address==12?0:1;
            Cable path{neuron->GetComponentL<NPulseMembrane>("Soma"+idx,true),{},column,p.relays};
            UEPtr<NSource> driver=src[column];
            if (p.relays) {
                auto relay=learner->GetComponentL<NAxoneRelayChain>("Relay"+idx,true);
                check(bool(relay) && int(relay->UnitLinkCount())==p.relays,"relay count");
                auto drivers=relay->Input.GetDataSources();
                check(drivers.size()==1 && drivers.front()==&src[column]->Output,"source to relay");
                driver=relay;
            }
            check(bool(path.soma),"soma");
            for (int n=1;n<=p.length;++n) {
                const auto key=prefix+std::to_string(n);
                auto m=neuron->GetComponentL<NPulseMembrane>(key,true);
                check(bool(m),"missing membrane "+key);
                auto exc=dynamic_cast<NPulseChannel*>(m->GetPosChannel(0));
                auto inh=dynamic_cast<NPulseChannel*>(m->GetNegChannel(0));
                check(exc && inh && exc->Capacity.GetData()==25.e-12 && inh->Capacity.GetData()==25.e-12 &&
                      exc->Resistance.GetData()==1.e7 && inh->Resistance.GetData()==1.e8 &&
                      m->FeedbackGain.GetData()==2.,"profile "+key);
                int count=int(m->NumExcitatorySynapses.GetData());
                check(count==(n==p.length?p.contacts:1),"bank "+key);
                for (int k=1;k<=count;++k) {
                    auto syn=m->GetComponentL<NPulseSynapse>("ExcSynapse"+std::to_string(k),true);
                    check(bool(syn) && syn->Resistance.GetData()==86.e6 && syn->SecretionTC.GetData()==.001 &&
                          syn->DissociationTC.GetData()==.001 && syn->UsePulseSignal.GetData(),"synapse");
                    if (n<p.length) check(!syn->Input.IsConnected(),"interior drive");
                    else {
                        auto links=syn->Input.GetDataSources();
                        check(links.size()==1 && links.front()==&driver->Output,"driver");
                        path.contacts.push_back(syn);
                    }
                }
            }
            cables.push_back(path);
        }
    }
    std::string design() const { return learner->Design.GetData(); }
    void save() const {
        std::ofstream f("paths.tsv"), g("design.txt");
        for (const auto& p:learner->Paths())
            f<<p.address<<'\t'<<p.lag<<'\t'<<p.length<<'\t'<<p.contacts<<'\t'<<p.relays<<'\n';
        g<<design()<<'\n';
        f.close(); g.close(); check(f.good() && g.good(),"design write");
    }
    ~Experiment() {
        model->BreakLinks();
        env->DestroyModel();
    }

    Response record(int r,double threshold,std::ostream& f,const std::string& prefix="") {
        const auto& trial=rows.at(r);
        const bool fire=threshold<1.;
        const std::string name=prefix+trial.name;
        env->GetTime().SetTime(ULongTime(0));
        dataset->Iteration=r;
        dataset->StateGeneration=2;
        zone->Threshold=threshold;
        check(model->Reset() && zone->Threshold.GetData()==threshold,"cold reset");
        const auto marker=model->OperationFailureSequence();
        Response response;
        std::array<Series,2> actual;

        for (int t=0;t<nTicks;++t) {
            model->Calculate();
            check(!model->HasOperationFailureSince(marker) && dataset->WasPlaybackHandledBeforeChildren() &&
                    env->GetTime().GetTime()==ULongTime(t)*50,"model step");
            f<<name<<'\t'<<t;
            for (int j=0;j<2;++j) {
                bool pulse=false;
                for (auto k:trial.waves[j]) if (t>=k && t<k+20) pulse=true;
                const double x=src[j]->Output(0,0);
                if (x!=double(pulse))
                    throw std::runtime_error(name+" input "+std::to_string(j)+" tick "+std::to_string(t));
                f<<'\t'<<x;
                actual[j].push_back(int(x));
            }
            const double v=zone->Potential.GetData(),out=neuron->Output(0,0);
            check(std::isfinite(v) && (out==0. || out==1.) && (fire || out==0.),"unexpected output");
            f<<'\t'<<v<<'\t'<<out;
            for (auto& c:cables) {
                const double level=t<c.delay?0.:actual[c.column][t-c.delay];
                for (const auto& contact:c.contacts)
                    if (contact->Input(0,0)!=level || contact->OutInCopy(0,0)!=level)
                        throw std::runtime_error(name+" undelivered "+std::to_string(t)+" path delay "+std::to_string(c.delay));
                double y=c.soma->SumPotential(0,0);
                check(std::isfinite(y),"nonfinite potential");
            }

            f<<'\n';
            response.v.push_back(v);
            response.out.push_back(out);
            env->IncreaseModelTimeByStep();
        }
        f.flush();
        check(f.good(),"recording failed");
        std::cout<<name<<" peak "<<response.peak()<<std::endl;
        return response;
    }

};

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

void run(int i,char mode,const std::string& baseline) {
    check(i>=0 && i<4,"choose model 1..4");
    std::ifstream in(baseline+"/design.txt");
    std::string saved;
    check(bool(std::getline(in,saved)) && saved.rfind("U05V1 "+std::string(1,mode)+" ",0)==0,"missing design");
    Experiment exp(i,saved);
    exp.save();
    std::ofstream trace("trace.tsv");
    trace<<std::setprecision(17)<<"trial\ttick\ta\tb\tv\tout\n";
    constexpr int firstTest=9, total=26;
    const int own=firstTest+2*i;
    const auto positive=exp.record(own,1.,trace);
    const double upper=positive.peak(520,1021);
    double lower=std::max(positive.peak(0,520),positive.peak(1021));
    for (int k=0;k<3;++k) lower=std::max(lower,exp.record(k,1.,trace).peak());
    auto base=Calibrator::Midpoint(lower,upper);
    std::ifstream previous(baseline+"/threshold.tsv");
    double l,h,t;
    check(bool(previous>>l>>h>>t) && base.admitted && l==lower && h==upper && t==base.threshold,
          "calibration mismatch against U05");
    Calibrator additional(6,lower,upper);
    for (int event=0;event<6;++event)
        additional.ObserveOmission(event,exp.record(event+3,1.,trace).peak());
    const auto augmented=additional.Finish();
    const auto threshold1=augmented.admitted?augmented.threshold:1.;
    std::ofstream scale("threshold.tsv");
    scale<<std::setprecision(17)<<lower<<'\t'<<upper<<'\t'<<base.threshold<<'\t'
         <<augmented.lower<<'\t'<<upper<<'\t'<<threshold1<<'\n';
    scale.close();
    check(scale.good(),"threshold write");
    for (int k=firstTest;k<total;++k) if (k!=own) exp.record(k,1.,trace);
    for (int k=firstTest;k<total;++k) exp.record(k,base.threshold,trace,"k0_");
    if (augmented.admitted)
        for (int k=firstTest;k<total;++k) exp.record(k,threshold1,trace,"k1_");
    trace.close();
    check(trace.good() && saved==exp.design(),"trace or geometry");
    exp.inspect();
    std::cout<<"THRESHOLD_PASS "<<mode<<"0"<<i+1<<std::endl;
}
} // namespace
int main(int argc,char** argv) {
    std::locale::global(std::locale::classic());
    NmsdkTests::SetPulseLibTestExecutable(argv[0]);
    try {
        check(argc==3 && std::string(argv[1]).size()==3,"expected ID and frozen folder");
        testContract();
        run(std::stoi(argv[1]+1)-1,argv[1][0],argv[2]);
        NmsdkTests::ShutdownEngineForPulseLibTests();
        return 0;
    } catch (const std::exception& e) {
        std::cerr<<"THRESHOLD ERROR "<<e.what()<<std::endl;
        NmsdkTests::ShutdownEngineForPulseLibTests();
        return 1;
    }
}

// Server-only open physical controls. No target schedule is wired to the neuron.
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
using MultiInput::Pattern;
using MultiInput::Availability;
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

Pattern example(int i) {
    const auto waves=sample(i);
    Pattern p{hz,640,{}};
    // Reversed input order exercises binding by address.
    for (int j:{1,0}) {
        MultiInput::Line line{j?73:12,Availability::Observed,{}};
        for (auto k:waves[j]) line.events.push_back({k,20,k/double(hz)});
        p.lines.push_back(line);
    }
    return p;
}

struct Trial { std::string name; Waves waves; };
std::vector<Trial> stimuli(int i) {
    const auto w=sample(i);
    std::vector<Trial> rows{{"quiet",{}},{"pulse",{Series{20},Series{20}}},
                            {"lineA",{w[0],{}}},{"lineB",{Series{},w[1]}}};
    for (int k=0;k<4;++k) for (bool swap:{false,true})
        rows.push_back({std::string(swap?"refN":"refP")+std::to_string(k+1),sample(k,swap)});
    rows.push_back({"shiftP"+std::to_string(i+1),sample(i,false,37)});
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
    Experiment(int i,char mode,const std::string& saved):rows(stimuli(i)) {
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
        if (saved.empty()) {
            auto bad=example(i);
            bad.hz=2000;
            reject([&]{learner->Begin(bad,mode);});
            neuron=learner->Begin(example(i),mode);
            reject([&]{learner->Begin(example(i),mode);});
        } else {
            reject([&]{learner->RestoreDesign(saved+" 0");});
            neuron=learner->RestoreDesign(saved);
            check(saved==design(),"cold design");
        }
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

    Response record(int r,double threshold,std::ostream& f,bool probe=false) {
        const auto& trial=rows.at(r);
        const bool fire=threshold<1.;
        const std::string name=probe?"step"+std::to_string(learner->Presentations()+1):(fire?"fire":"")+trial.name;
        env->GetTime().SetTime(ULongTime(0));
        dataset->Iteration=r;
        dataset->StateGeneration=2;
        zone->Threshold=threshold;
        check(model->Reset() && zone->Threshold.GetData()==threshold,"cold reset");
        const auto marker=model->OperationFailureSequence();
        Response response;
        std::array<Series,2> actual;
        if (probe) learner->StartProbe();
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
                f<<'\t'<<y;
            }
            if (probe) learner->ObserveProbe();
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

    void grow() {
        std::ofstream f("growth.tsv"),trace("probes.tsv");
        f<<std::setprecision(17)<<"step\tpath\taddress\tlag\td\ts\ta\tpeak_tick\tpeak\tdecision\tnew_d\tnew_s\tnew_a\n";
        trace<<std::setprecision(17);
        do {
            record(1,1.,trace,true);
            const auto old=learner->Paths();
            cables.clear();
            const auto marker=model->OperationFailureSequence();
            learner->Adjust({{12,src[0]},{73,src[1]}});
            initTree(model);
            inspect();
            check(!model->HasOperationFailureSince(marker),"native edit");
            for (size_t j=0;j<old.size();++j) {
                auto p=old[j],q=learner->Paths()[j];
                auto peak=learner->Peaks()[j];
                f<<learner->Presentations()<<'\t'<<j+1<<'\t'<<p.address<<'\t'<<p.lag
                 <<'\t'<<p.length<<'\t'<<p.contacts<<'\t'<<p.relays<<'\t'<<peak.tick<<'\t'<<peak.value
                 <<'\t'<<learner->Decisions()[j]<<'\t'<<q.length<<'\t'<<q.contacts<<'\t'<<q.relays<<'\n';
            }
            f.flush();
            check(f.good(),"growth log");
        } while (!learner->Finished());
    }
};

void run(int i,char mode) {
    check(i>=0 && i<4,"choose model 1..4");
    const int own=4+2*i;
    Response original;
    {
        Experiment exp(i,mode,"");
        exp.grow();
        exp.save();
        std::ofstream f("trace.tsv");
        f<<std::setprecision(17)<<"trial\ttick\ta\tb\tv\tout";
        for (int k=1;k<=6;++k) f<<"\tsoma"<<k;
        f<<'\n';
        exp.record(1,1.,f);
        original=exp.record(own,1.,f);
        double upper=original.peak(520,1021);
        double lower=std::max(original.peak(0,520),original.peak(1021));
        for (int k:{0,2,3}) lower=std::max(lower,exp.record(k,1.,f).peak());
        const double threshold=upper>lower?.5*(upper+lower):1.;
        check(threshold>0. && threshold<=1.,"threshold");
        std::ofstream scale("threshold.tsv");
        scale<<std::setprecision(17)<<lower<<'\t'<<upper<<'\t'<<threshold<<'\n';
        scale.close();
        check(scale.good(),"threshold write");
        for (int k=4;k<=12;++k) if (k!=own) exp.record(k,1.,f);
        if (threshold<1.) for (int k=4;k<=12;++k) exp.record(k,threshold,f);
        f.close();
        check(f.good(),"trace incomplete");
    }
    {
        std::ifstream f("design.txt");
        std::string saved;
        check(bool(std::getline(f,saved)),"read design");
        Experiment fresh(i,mode,saved);
        std::ofstream cold("cold.tsv");
        cold<<std::setprecision(17);
        auto replay=fresh.record(own,1.,cold);
        cold.close();
        check(cold.good() && original.v==replay.v && original.out==replay.out,"restore mismatch");
    }
    std::cout<<"U05_PASS "<<mode<<i<<std::endl;
}
} // namespace
int main(int argc,char** argv) {
    std::locale::global(std::locale::classic());
    NmsdkTests::SetPulseLibTestExecutable(argv[0]);
    try {
        check(argc==3 && std::string(argv[1]).size()==1,"expected mode and index");
        run(std::stoi(argv[2])-1,argv[1][0]);
        NmsdkTests::ShutdownEngineForPulseLibTests();
        return 0;
    } catch (const std::exception& e) {
        std::cerr<<"U05 ERROR "<<e.what()<<std::endl;
        NmsdkTests::ShutdownEngineForPulseLibTests();
        return 1;
    }
}

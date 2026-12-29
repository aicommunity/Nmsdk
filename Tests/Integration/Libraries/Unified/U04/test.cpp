// Server-only open physical controls. No target schedule is wired to the neuron.
#include "NSegmentedPatternLearner.h"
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
using Learner=NSegmentedPatternLearner;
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
    for (int j=0;j<2;++j) for (int k=0;k<3;++k) {
        Trial t{std::string(j?"b":"a")+std::to_string(k+1),{}};
        t.waves[j].push_back(w[j][k]);
        rows.push_back(t);
    }
    for (int shift:{0,37}) for (int k=0;k<4;++k) for (bool swap:{false,true})
        rows.push_back({std::string(shift?"shift":"ref")+(swap?"N":"P")+std::to_string(k+1),
                        sample(k,swap,shift)});
    return rows;
}

struct Cable {
    UEPtr<NPulseMembrane> tip,base,soma;
    UEPtr<NPulseSynapse> contact;
    int column;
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
        learner=dynamic_pointer_cast<Learner>(core.storage->TakeObject("NSegmentedPatternLearner"));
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
            reject([&]{learner->Form(bad);});
            neuron=learner->Form(example(i));
            reject([&]{learner->Form(example(i));});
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
        reject([&]{learner->ConnectInputs({{12,src[0]},{73,src[0]}});});
        learner->ConnectInputs({{73,src[1]},{12,src[0]}});
        model->Build();
        initTree(model);
        check(model->Reset(),"reset first");
        zone=neuron->GetComponentL<NPulseLTZoneCommon>("LTZone",true);
        check(bool(zone) && zone->Threshold.GetData()==1. && zone->UseAveragePotential.GetData(),"zone");
        check(learner->Paths().size()==6 && neuron->NumSomaMembraneParts.GetData()==6,"six branches");
        int j=0;
        for (const auto& path:learner->Paths()) {
            const auto idx=std::to_string(++j);
            const auto prefix="Dendrite"+idx+"_";
            auto membrane=[&](const std::string& name){
                auto m=neuron->GetComponentL<NPulseMembrane>(name,true);
                check(bool(m),"missing "+name);
                auto exc=dynamic_cast<NPulseChannel*>(m->GetPosChannel(0));
                auto inh=dynamic_cast<NPulseChannel*>(m->GetNegChannel(0));
                check(exc && inh && exc->Capacity.GetData()==25.e-12 && inh->Capacity.GetData()==25.e-12 &&
                      exc->Resistance.GetData()==1.e7 && inh->Resistance.GetData()==1.e8 &&
                      m->FeedbackGain.GetData()==2.,"profile "+name);
                return m;
            };
            check(!neuron->GetComponentL<NPulseMembrane>(prefix+std::to_string(path.length+1),true),"long branch");
            const int column=path.address==12?0:1;
            for (int k=1;k<path.length;++k) {
                auto interior=membrane(prefix+std::to_string(k));
                auto silent=interior->GetComponentL<NPulseSynapse>("ExcSynapse1",true);
                check(!silent || !silent->Input.IsConnected(),"interior drive");
            }
            auto tip=membrane(prefix+std::to_string(path.length));
            auto syn=tip->GetComponentL<NPulseSynapse>("ExcSynapse1",true);
            check(bool(syn) && syn->Resistance.GetData()==86.e6 && syn->SecretionTC.GetData()==.001 &&
                  syn->DissociationTC.GetData()==.001 && syn->UsePulseSignal.GetData(),"synapse");
            auto drivers=syn->Input.GetDataSources();
            check(drivers.size()==1 && drivers.front()==&src[column]->Output,"driver");
            cables.push_back({tip,membrane(prefix+"1"),membrane("Soma"+idx),syn,column});
        }
    }
    std::string design() const { return learner->Design.GetData(); }
    void paths(std::ostream& f) const {
        for (const auto& p:learner->Paths()) f<<p.address<<'\t'<<p.lag<<'\t'<<p.length<<'\n';
    }
    ~Experiment() {
        model->BreakLinks();
        env->DestroyModel();
    }

    Response record(int r,double threshold,std::ostream& f) {
        const auto& trial=rows.at(r);
        const bool fire=threshold<1.;
        const std::string name=(fire?"fire":"")+trial.name;
        env->GetTime().SetTime(ULongTime(0));
        dataset->Iteration=r;
        dataset->StateGeneration=2;
        zone->Threshold=threshold;
        check(model->Reset() && zone->Threshold.GetData()==threshold,"cold reset");
        const auto marker=model->OperationFailureSequence();
        Response response;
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
            }
            const double v=zone->Potential.GetData(),raw=zone->GetNeuralPotential(),out=neuron->Output(0,0);
            check(std::isfinite(raw) && std::isfinite(v) && (out==0. || out==1.) &&
                  (fire || out==0.),"unexpected output");
            f<<'\t'<<raw<<'\t'<<v<<'\t'<<out;
            for (auto& c:cables) {
                const double level=src[c.column]->Output(0,0);
                if (c.contact->Input(0,0)!=level || c.contact->OutInCopy(0,0)!=level)
                    throw std::runtime_error(name+" undelivered "+std::to_string(t));
                for (double y:{c.tip->SumPotential(0,0),c.base->SumPotential(0,0),c.soma->SumPotential(0,0)}) {
                    check(std::isfinite(y),"nonfinite potential");
                    f<<'\t'<<y;
                }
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

// Optional independent replay in a fresh process. Reads only the design file.
void replay(int i) {
    check(i>=0 && i<4,"choose model 1..4");
    const auto id="m0"+std::to_string(i+1);
    std::ifstream input(id+".design");
    std::string saved;
    check(bool(std::getline(input,saved)),"read design");
    Experiment fresh(i,saved);
    std::ofstream cold(id+".replay");
    cold<<std::setprecision(17);
    fresh.record(10+2*i,1.,cold);
    cold.close();
    check(cold.good(),"save replay");
    std::cout<<"U04_REPLAY "<<id<<std::endl;
}

void run(int i) {
    check(i>=0 && i<4,"choose model 1..4");
    const auto id="m0"+std::to_string(i+1);
    std::ofstream trace(id+".tsv");
    trace.imbue(std::locale::classic());
    trace<<std::setprecision(17)<<"trial\ttick\ta\tb\traw\tv\tout";
    for (int j=1;j<=6;++j) trace<<"\ttip"<<j<<"\tbase"<<j<<"\tsoma"<<j;
    trace<<'\n';
    const int own=10+2*i;
    Response original;
    double threshold=1.;
    // Exercise storage reuse before committing to the long recordings.
    std::string firstDesign;
    {
        Experiment seed(i,"");
        firstDesign=seed.design();
    }
    {
        Experiment reused(i,firstDesign);
        check(reused.design()==firstDesign,"storage reuse");
    }
    {
        Experiment exp(i,"");
        check(firstDesign==exp.design(),"repeated assembly");
        std::ofstream paths(id+".paths"),design(id+".design");
        exp.paths(paths);
        design<<exp.design()<<'\n';
        paths.close();
        design.close();
        check(paths.good() && design.good(),"save design");
        // Only the target, silence and its two line omissions calibrate the threshold.
        original=exp.record(own,1.,trace);
        const double upper=original.peak(520,1021);
        double lower=std::max(original.peak(0,520),original.peak(1021));
        for (int k:{0,2,3}) lower=std::max(lower,exp.record(k,1.,trace).peak());
        if (upper>lower) threshold=(upper+lower)*.5;
        check(threshold>0. && threshold<=1.,"threshold");
        std::ofstream scale(id+".threshold");
        scale<<std::setprecision(17)<<lower<<'\t'<<upper<<'\t'<<threshold<<'\n';
        scale.close();
        check(scale.good(),"threshold write");
        std::cout<<"threshold "<<threshold<<" gap "<<upper-lower<<std::endl;
        for (int k=1;k<26;++k)
            if (k!=own && k!=2 && k!=3) exp.record(k,1.,trace);
        if (threshold<1.) for (int k=10;k<26;++k) exp.record(k,threshold,trace);
    }
    {
        std::ifstream f(id+".design");
        std::string saved;
        check(bool(std::getline(f,saved)),"read design");
        Experiment fresh(i,saved);
        std::ofstream cold(id+".reload");
        cold<<std::setprecision(17);
        const auto result=fresh.record(own,1.,cold);
        cold.close();
        check(cold.good() && result.v==original.v && result.out==original.out,"reloaded response differs");
    }
    trace.close();
    check(trace.good(),"trace incomplete");
    std::cout<<"U04_PASS "<<id<<std::endl;
}
} // namespace
int main(int argc,char** argv) {
    std::locale::global(std::locale::classic());
    NmsdkTests::SetPulseLibTestExecutable(argv[0]);
    try {
        if (argc==3 && std::string(argv[1])=="replay") replay(std::stoi(argv[2])-1);
        else {
            check(argc==2,"expected model number");
            run(std::stoi(argv[1])-1);
        }
        NmsdkTests::ShutdownEngineForPulseLibTests();
        return 0;
    } catch (const std::exception& e) {
        std::cerr<<"U04 ERROR "<<e.what()<<std::endl;
        NmsdkTests::ShutdownEngineForPulseLibTests();
        return 1;
    }
}

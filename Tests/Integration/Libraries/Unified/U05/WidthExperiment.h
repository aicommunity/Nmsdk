#pragma once
// Common PulseLib fixture for fixed-topology width and threshold experiments.
#include "NOmissionThresholdLearner.h"
#include <limits>
#include "NResponseWidthLearner.h"
#include "NActiveStemLearner.h"
#include "NDatasetMatrix.h"
#include "NPulseLTZoneCommon.h"
#include "NPulseSynapse.h"
#include "NPulseChannel.h"
#include "ConsoleLikeInit.h"
#include <array>
#include <utility>
#include <fstream>
#include <iomanip>
#include <iostream>
#include <locale>
#include <stdexcept>

namespace WidthExperiment {
using namespace RDK;
using namespace NMSDK;
using Learner=NResponseWidthLearner;
using Series=std::vector<int>;
using Waves=std::array<Series,2>;
constexpr int nTicks=1600, hz=20000;

inline void check(bool value,const std::string& msg) {
    if (!value) throw std::runtime_error(msg);
}
template<class F> void reject(F fn) {
    try { fn(); }
    catch (const std::invalid_argument&) { return; }
    throw std::runtime_error("invalid control accepted");
}
inline void initTree(const UEPtr<UContainer>& node) {
    if (!node->IsInit()) node->Init();
    check(node->IsInit(),"init");
    for (int i=0;i<node->GetNumComponents();++i) initTree(node->GetComponentByIndex(i));
}

struct Trial { std::string name; Waves waves; };
struct Cable {
    UEPtr<NPulseMembrane> soma;
    std::vector<UEPtr<NPulseSynapse>> contacts;
    int column,delay;
};
struct Response {
    std::vector<double> v,out;
    Waves fronts;
    std::vector<Series> deliveries;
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
    std::array<UEPtr<NAxoneSegment>,2> stems{};
    std::vector<UEPtr<NAxoneSegment>> separate;
    double gain;
    bool traceStages;
    std::vector<Cable> cables;
    std::vector<Trial> rows;
public:
    Experiment(const Experiment&)=delete;
    Experiment& operator=(const Experiment&)=delete;
    Experiment(std::vector<Trial> trials,const Waves& waves,const std::string& scheme,
               const std::string& saved,double activeGain=0.,bool stages=false,bool perBranch=false):
               gain(activeGain),traceStages(stages),rows(std::move(trials)) {
        check(!rows.empty() && rows.back().name=="pulse","last row must be the growth probe");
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
        learner=dynamic_pointer_cast<Learner>(core.storage->TakeObject("NResponseWidthLearner"));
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
        check(model->AddComponent(data)!=ForbiddenId,"attach data");
        check(!perBranch || gain,"per-branch stages require active profile");
        if (gain) {
            check(!saved.empty() && traceStages,"active stage requires frozen paths");
            for (int j=0;j<2;++j) stems[j]=NActiveStemLearner::Create(*model,"Stem"+std::to_string(j+1),gain);
            if (perBranch) {
                for (int j=0;j<6;++j) {
                    auto node=j%3==0?stems[j/3]:NActiveStemLearner::Create(*model,"Private"+std::to_string(j+1),gain);
                    for (auto prior:separate) check(prior.Get()!=node.Get(),"distinct active nodes");
                    separate.push_back(node);
                }
            }
        }
        check(model->AddComponent(component)!=ForbiddenId,"attach receiver");
        if (saved.empty()) {
            MultiInput::Pattern example{hz,640,{}};
            for (int j:{1,0}) {
                MultiInput::Line line{j?73:12,MultiInput::Availability::Observed,{}};
                for (auto k:waves[j]) line.events.push_back({k,20,k/double(hz)});
                example.lines.push_back(line);
            }
            if (scheme=="H" || scheme=="A") neuron=learner->Begin(example,scheme[0]);
            else {
                const int a=std::stoi(scheme.substr(1));
                std::vector<int> targets(6,a);
                if (scheme[0]=='V') for (int j:{0,2,3,5}) targets[j]=0;
                reject([&]{learner->BeginWidth(example,{a});});
                reject([&]{learner->BeginWidth(example,std::vector<int>(6,40));});
                neuron=learner->BeginWidth(example,targets);
            }
        } else {
            reject([&]{learner->RestoreDesign(saved+" 0");});
            neuron=learner->RestoreDesign(saved);
            check(saved==design() && learner->Finished(),"frozen design");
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
        if (gain) NActiveStemLearner::Bind(*learner,{{73,src[1]},{12,src[0]}},{{12,stems[0]},{73,stems[1]}});
        else learner->Attach({{73,src[1]},{12,src[0]}});
        for (size_t j=0;j<separate.size();++j) {
            const auto column=j/3;
            check(learner->Paths().at(j).address==(column?73:12),"separate branch order");
            if (j%3==0) continue;
            auto node=separate[j];
            auto relay=learner->GetComponentL<NAxoneRelayChain>("Relay"+std::to_string(j+1),true);
            check(relay && !node->Input.IsConnected(),"private relay");
            auto dest=dynamic_pointer_cast<UConnector>(relay);
            stems[column]->Disconnect(dest,"Output","Input",0);
            check(!relay->Input.IsConnected(),"detach shared stage");
            int slot=0;
            check(src[column]->Connect(dynamic_pointer_cast<UConnector>(node),"Output","Input",slot),"private source");
            slot=0;
            check(node->Connect(dest,"Output","Input",slot),"private stage");
        }
        model->Build();
        initTree(model);
        check(model->Reset(),"reset first");
        zone=neuron->GetComponentL<NPulseLTZoneCommon>("LTZone",true);
        check(bool(zone) && zone->Threshold.GetData()==1. && zone->UseAveragePotential.GetData(),"zone");
        inspect();
    }
    void inspect() {
        cables.clear();
        if (gain) for (int j=0;j<2;++j) {
            NActiveStemLearner::Verify(stems[j],gain);
            const auto links=stems[j]->Input.GetDataSources();
            check(links.size()==1 && links.front()==&src[j]->Output,"stem driver");
        }
        check(learner->Paths().size()==6 && neuron->NumSomaMembraneParts.GetData()==6,"six branches");
        size_t j=0;
        for (const auto& p:learner->Paths()) {
            const auto idx=std::to_string(++j);
            const auto prefix="Dendrite"+idx+"_";
            check(!neuron->GetComponentL<NPulseMembrane>(prefix+std::to_string(p.length+1),true),"long branch");
            const int column=p.address==12?0:1;
            Cable path{neuron->GetComponentL<NPulseMembrane>("Soma"+idx,true),{},column,p.relays};
            UEPtr<NSource> driver=src[column];
            if (gain) driver=stems[column];
            if (!separate.empty()) {
                auto node=separate.at(j-1);
                NActiveStemLearner::Verify(node,gain);
                const auto links=node->Input.GetDataSources();
                check(links.size()==1 && links.front()==&src[column]->Output,"private input");
                driver=node;
            }
            if (p.relays) {
                auto relay=learner->GetComponentL<NAxoneRelayChain>("Relay"+idx,true);
                check(bool(relay) && int(relay->UnitLinkCount())==p.relays,"relay count");
                auto drivers=relay->Input.GetDataSources();
                check(drivers.size()==1 && drivers.front()==&driver->Output,"source to relay");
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
    const std::vector<Learner::Path>& paths() const { return learner->Paths(); }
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

    // Only the two shared regenerative stages change operating point.
    // The following record() resets dynamical state, retaining paths.
    void switchSharedGain(double next) {
        check(gain && separate.empty() && (next==1.2 || next==1.6),"shared gain transition");
        for (const auto& node:stems) {
            NActiveStemLearner::Verify(node,gain);
            node->Soma->FeedbackGain=next;
            NActiveStemLearner::Verify(node,next);
        }
        gain=next;
    }

    Response record(int r,double threshold,std::ostream& f,const std::string& prefix="",const std::string& label="") {
        const auto& trial=rows.at(r);
        const bool probe=trial.name=="pulse";
        const bool width=probe && design().rfind("U05W1",0)==0;
        const bool fire=threshold<1.;
        const std::string name=label.empty()?prefix+trial.name:label;
        env->GetTime().SetTime(ULongTime(0));
        dataset->Iteration=r;
        dataset->StateGeneration=2;
        zone->Threshold=threshold;
        check(model->Reset() && zone->Threshold.GetData()==threshold,"cold reset");
        const auto marker=model->OperationFailureSequence();
        Response response;
        if (traceStages && !probe) response.deliveries.resize(cables.size());
        std::vector<bool> high(cables.size());
        std::array<Series,2> actual;

        if (probe) {
            if (width) learner->StartWidthProbe();
            else learner->StartProbe();
        }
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
            for (int j=0;j<2;++j) {
                const double u=gain?stems[j]->Output(0,0):src[j]->Output(0,0);
                check(u==0. || u==1.,"binary branch input");
                if (gain) check(stems[j]->Input(0,0)==src[j]->Output(0,0),"stem input");
                if (traceStages && !probe) f<<'\t'<<u;
                if (u && (actual[j].empty() || !actual[j].back())) response.fronts[j].push_back(t);
                actual[j].push_back(int(u));
            }
            for (size_t j=0;j<separate.size();++j)
                check(separate[j]->Input(0,0)==src[j/3]->Output(0,0) &&
                      separate[j]->Output(0,0)==stems[j/3]->Output(0,0),"private transfer");
            const double v=zone->Potential.GetData(),out=neuron->Output(0,0);
            check(std::isfinite(v) && (out==0. || out==1.) && (fire || out==0.),"unexpected output");
            f<<'\t'<<v<<'\t'<<out;
            size_t branch=0;
            for (auto& c:cables) {
                const double level=t<c.delay?0.:actual[c.column][t-c.delay];
                for (const auto& contact:c.contacts)
                    if (contact->Input(0,0)!=level || contact->OutInCopy(0,0)!=level)
                        throw std::runtime_error(name+" undelivered "+std::to_string(t)+" path delay "+std::to_string(c.delay));
                if (!response.deliveries.empty()) {
                    const bool input=c.contacts.front()->Input(0,0)!=0.;
                    if (input && !high[branch]) response.deliveries[branch].push_back(t);
                    high[branch]=input;
                }
                ++branch;
                double y=c.soma->SumPotential(0,0);
                check(std::isfinite(y),"nonfinite potential");
                if (probe) f<<'\t'<<y;
            }

            f<<'\n';
            if (probe) {
                if (width) learner->ObserveWidthProbe();
                else learner->ObserveProbe();
            }
            response.v.push_back(v);
            response.out.push_back(out);
            env->IncreaseModelTimeByStep();
        }
        f.flush();
        check(f.good(),"recording failed");
        std::cout<<name<<" peak "<<response.peak()<<std::endl;
        return response;
    }

    void grow(const std::string& scheme) {
        const bool width=scheme[0]=='C' || scheme[0]=='V';
        std::ofstream f("growth.tsv"),trace("probes.tsv");
        f<<std::setprecision(17)<<"step\tpath\taddress\tlag\td\ts\ta\tpeak_tick\tpeak\twidth\tdecision\tnew_d\tnew_s\tnew_a\n";
        trace<<std::setprecision(17);
        do {
            record(int(rows.size())-1,1.,trace,"step"+std::to_string(learner->Presentations()+1)+"_");
            auto old=learner->Paths();
            cables.clear();
            const auto marker=model->OperationFailureSequence();
            const Learner::Drivers drivers{{12,src[0]},{73,src[1]}};
            if (width) learner->AdjustWidth(drivers);
            else learner->Adjust(drivers);
            initTree(model);
            inspect();
            check(!model->HasOperationFailureSince(marker),"native edit");
            for (size_t j=0;j<old.size();++j) {
                auto p=old[j],q=learner->Paths()[j];
                auto peak=learner->Peaks()[j];
                f<<learner->Presentations()<<'\t'<<j+1<<'\t'<<p.address<<'\t'<<p.lag
                 <<'\t'<<p.length<<'\t'<<p.contacts<<'\t'<<p.relays<<'\t'<<peak.tick<<'\t'<<peak.value
                 <<'\t'<<(width?learner->Widths()[j]:0.)<<'\t'<<learner->Decisions()[j]
                 <<'\t'<<q.length<<'\t'<<q.contacts<<'\t'<<q.relays<<'\n';
            }
        } while (!learner->Finished());
        f.close();
        trace.close();
        check(f.good() && trace.good(),"growth log");
    }
};

} // namespace WidthExperiment

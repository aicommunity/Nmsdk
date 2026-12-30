// Server-only replay of one addressed U05 task. Usage: Test_PulseLib_Scope INPUT OUTPUTDIR
#include "NFixedTopologyLearner.h"
#include "NDatasetMatrix.h"
#include "NPulseLTZoneCommon.h"
#include "NPulseSynapse.h"
#include "ConsoleLikeInit.h"
#include <algorithm>
#include <array>
#include <cmath>
#include <filesystem>
#include <fstream>
#include <iomanip>
#include <iostream>
#include <limits>
#include <locale>
#include <set>
#include <sstream>
#include <stdexcept>
#include <string>
#include <utility>
#include <vector>

using namespace RDK;
using namespace NMSDK;

namespace {
namespace fs=std::filesystem;
using Learner=NFixedTopologyLearner;
using Series=std::vector<int>;
using Waves=std::vector<Series>;
constexpr int hz=20000, width=20, window=800, ticks=1600, probeTick=20;

void check(bool value,const std::string& message) {
    if (!value) throw std::runtime_error(message);
}

struct Trial {
    std::string name;
    double threshold=1.;
    Waves waves;
};

struct Task {
    std::string command;
    std::vector<int> ids;
    std::vector<Trial> rows;
    int maxSpikes=1;

    bool training() const { return command.size()==1; }

    MultiInput::Pattern example() const {
        MultiInput::Pattern p{hz,window,{}};
        for (size_t j=0;j<ids.size();++j) {
            MultiInput::Line line{ids[j],MultiInput::Availability::Observed,{}};
            for (int t:rows.front().waves[j]) line.events.push_back({t,width,t/double(hz)});
            p.lines.push_back(std::move(line));
        }
        return p;
    }
};

Task readTask(const fs::path& file) {
    std::ifstream input(file);
    Task task;
    std::string line;
    check(bool(std::getline(input,line)),"missing command in "+file.string());
    if (line.rfind("\xef\xbb\xbf",0)==0) line.erase(0,3);
    auto first=line.find_first_not_of(" \t\r");
    check(first!=std::string::npos,"empty command");
    task.command=line.substr(first,line.find_last_not_of(" \t\r")-first+1);
    check(task.training() ? std::string("IFDSRAH").find(task.command[0])!=std::string::npos
                          : task.command.rfind("U05V1 ",0)==0,"expected IFDSRAH mode or U05V1 design");

    check(bool(std::getline(input,line)),"missing address schema");
    std::istringstream schema(line);
    int n=0;
    check(bool(schema>>n) && n>0,"invalid address count");
    for (int j=0;j<n;++j) {
        int id=0;
        check(bool(schema>>id) && id>=0 && (!j || task.ids.back()<id),"expected increasing addresses");
        task.ids.push_back(id);
    }
    schema>>std::ws;
    check(schema.eof(),"unexpected address data");
    std::set<std::string> names;
    while (std::getline(input,line)) {
        if (line.find_first_not_of(" \t\r")==std::string::npos) continue;
        std::istringstream row(line);
        Trial trial;
        check(bool(std::operator>>(row,trial.name)>>trial.threshold) && names.insert(trial.name).second &&
              trial.threshold>0. && trial.threshold<=1.,"invalid name or threshold at trial "+
              std::to_string(task.rows.size()+1));
        for (int id:task.ids) {
            const auto context=trial.name+" address "+std::to_string(id);
            int count=0;
            check(bool(row>>count) && count>=0 && count<=window/width,context+" invalid event count");
            task.maxSpikes=std::max(task.maxSpikes,count);
            auto& series=trial.waves.emplace_back();
            for (int k=0;k<count;++k) {
                int t=0;
                check(bool(row>>t) && t>=0 && t<=window-width &&
                      (series.empty() || t>series.back()+width),context+" invalid or touching pulse");
                series.push_back(t);
            }
        }
        row>>std::ws;
        check(row.eof(),trial.name+" unexpected fields");
        task.rows.push_back(std::move(trial));
    }
    check(input.eof() && !input.bad() && !task.rows.empty(),"incomplete trial file");
    if (task.training()) {
        check(task.rows.front().name=="center","first training trial must be center");
        int begin=window,end=-1;
        for (const auto& events:task.rows.front().waves) if (!events.empty()) {
            begin=std::min(begin,events.front());
            end=std::max(end,events.back());
        }
        check(end>=0 && end-begin<=572,"U05 requires non-silent center spanning at most 572 ticks");
        // This last dataset row is the only stimulus used by the iterative controller.
        task.rows.push_back({"probe",1.,Waves(task.ids.size(),Series{probeTick})});
    }
    check(task.rows.size()<=size_t(std::numeric_limits<int>::max()/task.maxSpikes/n),
          "dataset dimensions overflow");
    return task;
}

void initTree(const UEPtr<UContainer>& node) {
    if (!node->IsInit()) node->Init();
    check(node->IsInit(),"native initialization");
    for (int i=0;i<node->GetNumComponents();++i) initTree(node->GetComponentByIndex(i));
}

struct Cable {
    size_t column;
    int delay;
    std::vector<UEPtr<NPulseSynapse>> contacts;
};

class Experiment {
    const Task& task;
    UEPtr<UEnvironment> env;
    UEPtr<UNet> model;
    UEPtr<NDatasetMatrix> dataset;
    UEPtr<NPulseNeuron> neuron;
    UEPtr<Learner> learner;
    UEPtr<NPulseLTZoneCommon> zone;
    Learner::Drivers drivers;
    std::vector<UEPtr<NPulseGeneratorTransit>> sources;
    std::vector<Cable> cables;

    void configureDataset() {
        const int n=int(task.rows.size()),m=int(task.ids.size());
        MDMatrix<double> matrix;
        matrix.Assign(n*task.maxSpikes,m,-1.);
        MDMatrix<int> labels;
        labels.Assign(1,n,1);
        for (int r=0;r<n;++r) for (int j=0;j<m;++j) {
            double prior=0.;
            int k=r*task.maxSpikes;
            for (int t:task.rows[r].waves[j]) {
                const double time=t/double(hz);
                matrix(k++,j)=time-prior;
                prior=time;
            }
        }
        dataset->Name="Dataset";
        dataset->SetEnvironment(env);
        dataset->SetGlobalTimeStep(hz);
        dataset->NumSamples=n;
        dataset->NumFeatures=m;
        dataset->MaxSpikesPerFeature=task.maxSpikes;
        dataset->MatrixData=matrix;
        dataset->MatrixClasses=labels;
        dataset->Delay=.1; // Even an all-silent trial lasts less than this interval.
        dataset->AdvanceSampleAfterBurst=true;
        dataset->LoopSamples=false;
        dataset->Iteration=0;
        dataset->StateGeneration=2;
    }

    // A structural edit can replace the terminal membrane. Reacquire its
    // contacts and check that each contact sees the full addressed train.
    void inspect() {
        zone=neuron->GetComponentL<NPulseLTZoneCommon>("LTZone",true);
        check(zone && zone->Threshold.GetData()==1. && zone->ThresholdOff.GetData()==0. &&
              zone->UseAveragePotential.GetData(),"threshold profile");
        check(int(learner->Paths().size())==neuron->NumSomaMembraneParts.GetData(),"soma count");
        size_t branch=0;
        for (const auto& p:learner->Paths()) {
            const auto idx=std::to_string(++branch);
            const auto where=std::lower_bound(task.ids.begin(),task.ids.end(),p.address);
            check(where!=task.ids.end() && *where==p.address,"unknown path address");
            Cable cable{size_t(where-task.ids.begin()),p.relays,{}};
            UEPtr<NSource> driver=sources[cable.column];
            if (p.relays) {
                auto relay=learner->GetComponentL<NAxoneRelayChain>("Relay"+idx,true);
                check(relay && int(relay->UnitLinkCount())==p.relays,"relay count");
                const auto links=relay->Input.GetDataSources();
                check(links.size()==1 && links.front()==&driver->Output,"relay driver");
                driver=relay;
            }
            const auto name="Dendrite"+idx+"_"+std::to_string(p.length);
            auto tip=neuron->GetComponentL<NPulseMembrane>(name,true);
            check(tip && int(tip->NumExcitatorySynapses.GetData())==p.contacts,"terminal bank");
            for (int k=1;k<=p.contacts;++k) {
                auto syn=tip->GetComponentL<NPulseSynapse>("ExcSynapse"+std::to_string(k),true);
                check(syn && syn->UsePulseSignal.GetData() && syn->Resistance.GetData()==86.e6 &&
                      syn->SecretionTC.GetData()==.001 && syn->DissociationTC.GetData()==.001,
                      "terminal synapse");
                const auto links=syn->Input.GetDataSources();
                check(links.size()==1 && links.front()==&driver->Output,"synapse driver");
                cable.contacts.push_back(syn);
            }
            cables.push_back(std::move(cable));
        }
    }

    void present(int r,std::ostream* trace) {
        const auto& trial=task.rows.at(r);
        std::vector<std::array<unsigned char,ticks>> expected(task.ids.size());
        for (size_t j=0;j<task.ids.size();++j) {
            expected[j].fill(0);
            for (int t:trial.waves[j]) std::fill_n(expected[j].begin()+t,width,1);
        }
        env->GetTime().SetTime(ULongTime(0));
        dataset->Iteration=r;
        dataset->StateGeneration=2;
        zone->Threshold=trial.threshold;
        check(model->Reset() && zone->Threshold.GetData()==trial.threshold,"cold reset");
        const auto marker=model->OperationFailureSequence();
        if (!trace) learner->StartProbe();
        bool high=false;
        for (int t=0;t<ticks;++t) {
            model->Calculate();
            if (model->HasOperationFailureSince(marker) || !dataset->WasPlaybackHandledBeforeChildren() ||
                env->GetTime().GetTime()!=ULongTime(t)*50)
                throw std::runtime_error(trial.name+" native step "+std::to_string(t));
            for (size_t j=0;j<sources.size();++j) {
                if (sources[j]->Output(0,0)!=expected[j][t])
                    throw std::runtime_error(trial.name+" input "+std::to_string(task.ids[j])+
                                             " tick "+std::to_string(t));
            }
            for (auto& cable:cables) {
                const double level=t<cable.delay?0.:expected[cable.column][t-cable.delay];
                for (auto& syn:cable.contacts) {
                    if (syn->Input(0,0)!=level || syn->OutInCopy(0,0)!=level)
                        throw std::runtime_error(trial.name+" delivery "+std::to_string(task.ids[cable.column])+
                            " delay "+std::to_string(cable.delay)+" tick "+std::to_string(t));
                }
            }
            const double v=zone->Potential.GetData(),out=neuron->Output(0,0);
            high=v>=trial.threshold || (high && v>=0.);
            if (!std::isfinite(v) || out!=double(high) || (high && trial.threshold==1.))
                throw std::runtime_error(trial.name+" zone tick "+std::to_string(t));
            if (trace) *trace<<trial.name<<'\t'<<t<<'\t'<<v<<'\t'<<int(out)<<'\n';
            else learner->ObserveProbe();
            env->IncreaseModelTimeByStep();
        }
    }

public:
    explicit Experiment(const Task& input):task(input) {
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
        check(dataset && learner,"registration");
        configureDataset();
        learner->Name="Segmented";
        learner->SetEnvironment(env);
        learner->SetGlobalTimeStep(hz);
        UEPtr<UContainer> data=dataset,component=learner;
        check(model->AddComponent(data)!=ForbiddenId && model->AddComponent(component)!=ForbiddenId,"attach");
        if (task.training()) neuron=learner->Begin(task.example(),task.command[0]);
        else {
            neuron=learner->RestoreDesign(task.command);
            check(learner->Finished() && learner->Design.GetData()==task.command,"cold design");
        }
        model->Init();
        for (size_t j=0;j<task.ids.size();++j) {
            auto src=dataset->GetComponentL<NPulseGeneratorTransit>("Generator"+std::to_string(j+1),true);
            check(bool(src),"missing generator");
            src->PulseLength=.001;
            src->FrequencyDeviation=0.;
            src->Amplitude=1.;
            sources.push_back(src);
            drivers.emplace(task.ids[j],src);
        }
        learner->Attach(drivers);
        model->Build();
        initTree(model);
        check(model->Reset(),"initial reset");
        inspect();
    }

    ~Experiment() {
        model->BreakLinks();
        env->DestroyModel();
    }

    void run(const fs::path& out) {
        std::ofstream steps(out/"steps.txt");
        check(steps.good(),"open steps.txt");
        while (!learner->Finished()) {
            present(int(task.rows.size())-1,nullptr);
            cables.clear();
            const auto marker=model->OperationFailureSequence();
            learner->Adjust(drivers);
            initTree(model);
            inspect();
            check(!model->HasOperationFailureSince(marker),"native edit");
            steps<<learner->Design.GetData()<<'\n';
            steps.flush();
            check(steps.good(),"write steps.txt");
        }
        steps.close();
        check(steps.good(),"close steps.txt");
        const std::string frozen=learner->Design.GetData();
        std::ofstream trace(out/"trace.tsv");
        check(trace.good(),"open trace.tsv");
        trace<<std::setprecision(std::numeric_limits<double>::max_digits10)<<"name\ttick\tv\tout\n";
        const int n=int(task.rows.size())-int(task.training());
        for (int r=0;r<n;++r) {
            present(r,&trace);
            check(trace.good() && learner->Design.GetData()==frozen,"recording frozen design");
        }
        trace.close();
        check(trace.good(),"close trace.tsv");
        std::ofstream design(out/"final.txt");
        design<<frozen<<'\n';
        design.close();
        check(design.good(),"write final.txt");
        std::cout<<"Scope probes "<<learner->Presentations()<<" trials "<<n<<'\n';
    }
};
} // namespace

int main(int argc,char** argv) {
    std::locale::global(std::locale::classic());
    NmsdkTests::SetPulseLibTestExecutable(argv[0]);
    try {
        check(argc==3,"usage: Test_PulseLib_Scope INPUT OUTPUTDIR");
        const auto task=readTask(argv[1]);
        const auto output=fs::absolute(argv[2]);
        fs::create_directories(output);
        Experiment(task).run(output);
        NmsdkTests::ShutdownEngineForPulseLibTests();
        return 0;
    } catch (const std::exception& e) {
        std::cerr<<"Scope error: "<<e.what()<<std::endl;
        NmsdkTests::ShutdownEngineForPulseLibTests();
        return 1;
    }
}

// Server-only replay of one frozen U05 design with an optional U06 edit. Usage: Test_PulseLib_Topology INPUT OUTPUTDIR
#include "NFixedTopologyLearner.h"
#include "NDatasetMatrix.h"
#include "NPulseLTZoneCommon.h"
#include "NPulseSynapse.h"
#include "NPulseChannel.h"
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
constexpr int hz=20000, width=20, window=800, ticks=1600;

void check(bool value,const std::string& message) {
    if (!value) throw std::runtime_error(message);
}

struct Trial {
    std::string name;
    double threshold=1.;
    Waves waves;
};

struct Task {
    std::string edit,command;
    char mode=0;
    int index=0,address=0,delay=0,prefix=0;
    std::vector<int> ids;
    std::vector<Trial> rows;
    int maxSpikes=1;
};

Task readTask(const fs::path& file) {
    std::ifstream input(file);
    Task task;
    std::string line;
    check(bool(std::getline(input,line)),"missing command in "+file.string());
    if (line.rfind("\xef\xbb\xbf",0)==0) line.erase(0,3);
    auto first=line.find_first_not_of(" \t\r");
    check(first!=std::string::npos,"empty command");
    task.edit=line.substr(first,line.find_last_not_of(" \t\r")-first+1);
    std::istringstream edit(task.edit);
    check(bool(std::operator>>(edit,task.mode)>>task.index>>task.address>>task.delay>>task.prefix),
          "expected mode index address delay prefix");
    edit>>std::ws;
    check(edit.eof() && std::string("NSBX").find(task.mode)!=std::string::npos,"invalid edit");
    if (task.mode=='N')
        check(task.index==0 && task.address==0 && task.delay==0 && task.prefix==0,"baseline fields");
    else
        check(task.index>=0 && task.delay>=1 && task.delay<=1024 &&
              (task.mode=='X' ? task.prefix>0 && task.prefix<task.delay : task.prefix==0),
              "invalid path or delay");
    check(bool(std::getline(input,task.command)),"missing U05 design");
    task.command.erase(task.command.find_last_not_of(" \t\r")+1);
    check(task.command.rfind("U05V1 A ",0)==0,"expected U05V1 A design");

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
    check(task.mode=='N' || std::binary_search(task.ids.begin(),task.ids.end(),task.address),
          "unknown donor address");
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
    using Relay=UEPtr<NAxoneRelayChain>;
    Relay trunk,extra;
    size_t donor=0;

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

    Relay addRelay(const std::string& name,int count) {
        auto node=dynamic_pointer_cast<NAxoneRelayChain>(model->GetStorage()->TakeObject("NAxoneRelayChain"));
        check(bool(node),"missing relay class");
        node->Name=name;
        node->SetEnvironment(env);
        node->SetGlobalTimeStep(hz);
        node->RelayCount=count;
        check(node->Build() && int(node->UnitLinkCount())==count,"build "+name);
        UEPtr<UContainer> part=node;
        check(model->AddComponent(part)!=ForbiddenId,"attach "+name);
        return node;
    }

    static void link(UEPtr<NSource> from,UEPtr<UConnector> to) {
        int slot=0;
        check(from->Connect(to,"Output","Input",slot),"link driver");
    }

    Relay originalRelay(size_t i) {
        auto node=learner->GetComponentL<NAxoneRelayChain>("Relay"+std::to_string(i+1),true);
        check(bool(node),"missing original relay");
        return node;
    }

    static std::string tipName(size_t i) {
        return "Dendrite"+std::to_string(i+1)+"_1";
    }

    UEPtr<NPulseChannel> channel(const std::string& name) {
        auto c=neuron->GetComponentL<NPulseChannel>(name,true);
        check(bool(c),"missing channel "+name);
        return c;
    }

    // One more one-section cable joins the original soma. The two
    // membrane channels each average two inputs; the LT zone is unchanged.
    void branch() {
        neuron->StructureBuildMode=0;
        check(!neuron->StructureBuildMode.GetData(),"manual graph");
        auto original=neuron->GetComponentL<NPulseMembrane>(tipName(task.index),true);
        check(bool(original),"branch reference");
        auto side=neuron->AddMissingComponent<NPulseMembrane>("SideTip",
                  neuron->GetStorage()->FindClassName(original->GetClass()));
        check(side && side->BuildForWiring(),"side membrane");
        side->SetActivity(true);
        if (!side->IsInit()) side->Init();
        const auto join="Soma"+std::to_string(task.index+1);
        for (const std::string suffix:{".ExcChannel",".InhChannel"}) {
            const std::string generator=suffix==".ExcChannel"?"NegGenerator":"PosGenerator";
            const std::string leaf="SideTip"+suffix;
            auto src=channel(tipName(task.index)+suffix),dst=channel(leaf);
            dst->Capacity=src->Capacity.GetData();
            dst->Resistance=src->Resistance.GetData();
            dst->UseAveragePotential=src->UseAveragePotential.GetData();
            check(neuron->CreateLink(generator,"Output",leaf,"ChannelInputs") &&
                  neuron->CreateLink(leaf,"Output",join+suffix,"ChannelInputs"),"side channel links");
        }
        int position=0;
        neuron->SetComponentPosition("SideTip",position++);
        const auto n=learner->Paths().size();
        for (size_t j=0;j<n;++j) neuron->SetComponentPosition(tipName(j),position++);
        for (size_t j=0;j<n;++j) neuron->SetComponentPosition("Soma"+std::to_string(j+1),position++);
        neuron->SetComponentPosition("LTZone",position);
        check(neuron->Build(),"build manual neuron");
        neuron->Init();
    }

    // Attach first using the unmodified U05 design, then freeze the
    // controller. All physical changes belong to this external adapter.
    void applyEdit() {
        const auto& paths=learner->Paths();
        for (const auto& p:paths)
            check(p.length==1 && p.contacts==1 && p.relays>=1,"expected one-segment A paths");
        if (task.mode=='N') return;
        check(size_t(task.index)<paths.size(),"target path index");
        donor=size_t(std::lower_bound(task.ids.begin(),task.ids.end(),task.address)-task.ids.begin());
        UEPtr<NSource> driver=sources.at(donor);
        if (trunk) {
            link(driver,dynamic_pointer_cast<UConnector>(trunk));
            size_t shared=0;
            for (size_t i=0;i<paths.size();++i) if (paths[i].address==task.address) {
                check(paths[i].relays>task.prefix,"no positive original tail");
                auto node=originalRelay(i);
                auto dest=dynamic_pointer_cast<UConnector>(node);
                driver->Disconnect(dest,"Output","Input",0);
                check(!node->Input.IsConnected(),"detach old driver");
                node->RelayCount=paths[i].relays-task.prefix;
                check(node->Build(),"shorten original tail");
                link(trunk,dest);
                ++shared;
            }
            check(shared>0,"trunk has no original paths");
            driver=trunk;
        }
        link(driver,dynamic_pointer_cast<UConnector>(extra));
        if (task.mode=='B') branch();
        auto tip=neuron->GetComponentL<NPulseMembrane>(task.mode=='B'?"SideTip":tipName(task.index),true);
        check(tip && tip->NumExcitatorySynapses.GetData()==1,"edit site");
        if (task.mode!='B') {
            tip->NumExcitatorySynapses=2;
            check(tip->Build(),"extend contact bank");
        }
        auto syn=tip->GetComponentL<NPulseSynapse>(task.mode=='B'?"ExcSynapse1":"ExcSynapse2",true);
        check(syn && !syn->Input.IsConnected(),"new contact");
        link(extra,dynamic_pointer_cast<UConnector>(syn));
        neuron->InvalidateActiveComponentsCache();
    }

    void verifyBranch() {
        check(neuron->StructureBuildMode.GetData()==0 && neuron->UseAverageDendritesPotential.GetData(),
              "manual branch profile");
        int position=0;
        auto at=[&](const std::string& name) {
            auto part=neuron->GetComponentByIndex(position++);
            check(part && part->GetName()==name,"calculation order "+name);
        };
        at("SideTip");
        for (size_t j=0;j<learner->Paths().size();++j) at(tipName(j));
        for (size_t j=0;j<learner->Paths().size();++j) at("Soma"+std::to_string(j+1));
        at("LTZone");
        const auto join="Soma"+std::to_string(task.index+1);
        for (const std::string suffix:{".ExcChannel",".InhChannel"}) {
            auto src=channel(tipName(task.index)+suffix),side=channel("SideTip"+suffix);
            auto soma=channel(join+suffix);
            check(src->Capacity.GetData()==side->Capacity.GetData() &&
                  src->Resistance.GetData()==side->Resistance.GetData() &&
                  src->RestingResistance.GetData()==side->RestingResistance.GetData() &&
                  src->FBResistance.GetData()==side->FBResistance.GetData() &&
                  src->Type.GetData()==side->Type.GetData() &&
                  src->ChannelInputs.GetDataSources()==side->ChannelInputs.GetDataSources() &&
                  side->ChannelInputs.GetDataSources().size()==1,"side profile");
            const auto links=soma->ChannelInputs.GetDataSources();
            check(soma->UseAveragePotential.GetData() && links.size()==2 &&
                  std::find(links.begin(),links.end(),&src->Output)!=links.end() &&
                  std::find(links.begin(),links.end(),&side->Output)!=links.end(),"soma junction");
        }
    }

    static void verifyRelay(Relay node,int count,UEPtr<NSource> source) {
        const auto links=node->Input.GetDataSources();
        check(int(node->UnitLinkCount())==count && links.size()==1 && links.front()==&source->Output,
              "relay count or driver");
    }

    void verifyContact(const std::string& name,int count,int k,Relay node,size_t col,int delay) {
        auto tip=neuron->GetComponentL<NPulseMembrane>(name,true);
        check(tip && tip->NumExcitatorySynapses.GetData()==count,"terminal bank");
        auto exc=channel(name+".ExcChannel");
        check(!exc->UseAverageSynapsis.GetData() &&
              int(exc->SynapticInputs.GetDataSources().size())==count,"conductance sum");
        auto syn=tip->GetComponentL<NPulseSynapse>("ExcSynapse"+std::to_string(k),true);
        check(syn && syn->UsePulseSignal.GetData() && syn->Resistance.GetData()==86.e6 &&
              syn->SecretionTC.GetData()==.001 && syn->DissociationTC.GetData()==.001,"terminal synapse");
        const auto links=syn->Input.GetDataSources();
        check(links.size()==1 && links.front()==&node->Output,"synapse driver");
        cables.push_back({col,delay,{syn}});
    }

    void inspect() {
        zone=neuron->GetComponentL<NPulseLTZoneCommon>("LTZone",true);
        check(zone && zone->Threshold.GetData()==1. && zone->ThresholdOff.GetData()==0. &&
              zone->UseAveragePotential.GetData(),"threshold profile");
        check(int(learner->Paths().size())==neuron->NumSomaMembraneParts.GetData(),"soma count");
        if (task.mode=='B') verifyBranch();
        if (trunk) verifyRelay(trunk,task.prefix,sources[donor]);
        for (size_t i=0;i<learner->Paths().size();++i) {
            const auto& p=learner->Paths()[i];
            const auto where=std::lower_bound(task.ids.begin(),task.ids.end(),p.address);
            check(where!=task.ids.end() && *where==p.address,"unknown path address");
            const auto col=size_t(where-task.ids.begin());
            auto node=originalRelay(i);
            if (trunk && col==donor) verifyRelay(node,p.relays-task.prefix,trunk);
            else verifyRelay(node,p.relays,sources[col]);
            const bool two=(task.mode=='S' || task.mode=='X') && i==size_t(task.index);
            verifyContact(tipName(i),two?2:1,1,node,col,p.relays);
        }
        if (extra) {
            if (trunk) verifyRelay(extra,task.delay-task.prefix,trunk);
            else verifyRelay(extra,task.delay,sources[donor]);
            if (task.mode=='B') verifyContact("SideTip",1,1,extra,donor,task.delay);
            else verifyContact(tipName(task.index),2,2,extra,donor,task.delay);
        }
    }

    void present(int r,std::ostream& trace,std::ostream* arrivals) {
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
        // verifyContact appends one cable per contact in design order, then the added contact.
        std::vector<unsigned char> previous(arrivals?cables.size():0,0);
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
            if (trunk && trunk->Output(0,0)!=(t<task.prefix?0.:expected[donor][t-task.prefix]))
                throw std::runtime_error(trial.name+" trunk tick "+std::to_string(t));
            for (size_t i=0;i<cables.size();++i) {
                auto& cable=cables[i];
                const double level=t<cable.delay?0.:expected[cable.column][t-cable.delay];
                for (auto& syn:cable.contacts) {
                    const double observed=syn->OutInCopy(0,0);
                    if (syn->Input(0,0)!=level || observed!=level)
                        throw std::runtime_error(trial.name+" delivery "+std::to_string(task.ids[cable.column])+
                            " delay "+std::to_string(cable.delay)+" tick "+std::to_string(t));
                    if (arrivals) {
                        if (observed>0. && !previous[i])
                            *arrivals<<trial.name<<'\t'<<i<<'\t'<<t<<'\n';
                        previous[i]=observed>0.;
                    }
                }
            }
            const double v=zone->Potential.GetData(),out=neuron->Output(0,0);
            high=v>=trial.threshold || (high && v>=0.);
            if (!std::isfinite(v) || out!=double(high) || (high && trial.threshold==1.))
                throw std::runtime_error(trial.name+" zone tick "+std::to_string(t));
            trace<<trial.name<<'\t'<<t<<'\t'<<v<<'\t'<<int(out)<<'\n';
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
        // Native siblings advance once per tick in this order: generators,
        // optional shared trunk, new tail, then the original relays and neuron.
        check(model->AddComponent(data)!=ForbiddenId,"attach dataset");
        if (task.mode=='X') trunk=addRelay("Trunk",task.prefix);
        if (task.mode!='N') extra=addRelay("Extra",task.delay-task.prefix);
        check(model->AddComponent(component)!=ForbiddenId,"attach receiver");
        neuron=learner->RestoreDesign(task.command);
        check(learner->Finished() && learner->Design.GetData()==task.command,"cold design");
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
        auto marker=model->OperationFailureSequence();
        learner->Attach(drivers);
        applyEdit();
        check(model->Build(),"model build");
        initTree(model);
        check(model->Reset() && !model->HasOperationFailureSince(marker),"initial reset");
        inspect();
    }

    ~Experiment() {
        model->BreakLinks();
        env->DestroyModel();
    }

    void run(const fs::path& out,bool recordArrivals) {
        std::ofstream steps(out/"steps.txt");
        check(steps.good(),"open steps.txt");
        steps.close();
        check(steps.good(),"close steps.txt");
        const std::string frozen=learner->Design.GetData();
        std::ofstream trace(out/"trace.tsv");
        check(trace.good(),"open trace.tsv");
        trace<<std::setprecision(std::numeric_limits<double>::max_digits10)<<"name\ttick\tv\tout\n";
        std::ofstream arrivals;
        if (recordArrivals) {
            arrivals.open(out/"arrivals.tsv");
            check(arrivals.good(),"open arrivals.tsv");
            arrivals<<"name\tcontact\ttick\n";
        }
        const int n=int(task.rows.size());
        for (int r=0;r<n;++r) {
            present(r,trace,recordArrivals?&arrivals:nullptr);
            check(trace.good() && learner->Design.GetData()==frozen,"recording frozen design");
        }
        if (recordArrivals) {
            arrivals.close();
            check(arrivals.good(),"close arrivals.tsv");
        }
        trace.close();
        check(trace.good(),"close trace.tsv");
        std::ofstream design(out/"final.txt");
        design<<task.edit<<'\n'<<frozen<<'\n';
        design.close();
        check(design.good(),"write final.txt");
        std::cout<<"Topology "<<task.mode<<" trials "<<n<<'\n';
    }
};
} // namespace

int main(int argc,char** argv) {
    std::locale::global(std::locale::classic());
    NmsdkTests::SetPulseLibTestExecutable(argv[0]);
    try {
        const bool recordArrivals=argc==4 && std::string(argv[3])=="--arrivals";
        check(argc==3 || recordArrivals,"usage: Test_PulseLib_Topology INPUT OUTPUTDIR [--arrivals]");
        const auto task=readTask(argv[1]);
        const auto output=fs::absolute(argv[2]);
        fs::create_directories(output);
        Experiment(task).run(output,recordArrivals);
        NmsdkTests::ShutdownEngineForPulseLibTests();
        return 0;
    } catch (const std::exception& e) {
        std::cerr<<"Topology error: "<<e.what()<<std::endl;
        NmsdkTests::ShutdownEngineForPulseLibTests();
        return 1;
    }
}

#include <gtest/gtest.h>
#include "NNeuronTimeLearner.h"
#include "NPulseSynapseCommon.h"
#include "TimeLearner/StorageProfiles.h"
#include "TimeLearner/ModelInspection.h"
#include "TimeLearner/NativeTrainingBindings.h"
#include "../Support/ConsoleLikeInit.h"
#include <QDir>
#include <QFile>
#include <QJsonDocument>
#include <QJsonArray>
#include <algorithm>
#include <cmath>
#include <cstdlib>
#include <fstream>
#include <iomanip>
#include <iterator>
#include <locale>
#include <set>
#include <stdexcept>

namespace {
using namespace RDK;
using namespace NMSDK;
using namespace NMSDK::TimeLearner;

void RequireRouting(bool condition,const std::string& reason)
{if(!condition)throw std::runtime_error(reason);}

void WriteRouting(const QString& directory,const QString& name,const QJsonObject& value)
{
    QFile file(directory+"/"+name);
    RequireRouting(file.open(QIODevice::WriteOnly|QIODevice::NewOnly),"growth_routing_output_open");
    const auto data=QJsonDocument(value).toJson();
    RequireRouting(file.write(data)==data.size(),"growth_routing_output_write");
}

QJsonArray Strings(const std::set<std::string>& values)
{QJsonArray result;for(const auto& value:values)result.append(QString::fromStdString(value));return result;}

// Run actual legacy Calculate/growth; setting public lengths followed by a full
// learner Build recreates the neuron and cannot reproduce the retained-tip bug.
void CheckLegacyGrowthRouting(int normalization,const QString& output)
{
    constexpr unsigned frequency=2000;
    const auto& core=NmsdkTests::InitEngineForPulseLibTests();
    core.environment->DestroyModel();core.environment->SetUseIndTimeStepFlag(false);
    RequireRouting(core.environment->CreateModel("NModel"),"growth_routing_model");
    auto model=core.environment->GetModel();core.environment->GetTime().SetTime(0);
    const auto net=dynamic_pointer_cast<UNet>(model);RequireRouting(bool(net),"growth_routing_model_not_net");
    struct Cleanup {
        UEPtr<UEnvironment> environment;UEPtr<UNet> model;
        ~Cleanup(){model->BreakLinks();environment->DestroyModel();}
    } cleanup{core.environment,net};
    FeedbackStorageProfileSpec profile;profile.name="LegacyGrowthRoutingGen_"+std::to_string(normalization);
    profile.frequencyHz=frequency;profile.neuronBaseClass="NSPNeuronGen";
    const auto images=RegisterFeedbackStorageProfile(core.storage,core.environment,profile);
    auto owner=dynamic_pointer_cast<NNeuronTimeLearner>(core.storage->TakeObject("NNeuronTimeLearner"));
    RequireRouting(bool(owner),"growth_routing_learner");owner->Name="Learner";owner->SetEnvironment(core.environment);
    owner->ControllerVersion=1;owner->StructureBuildMode=1;owner->NumInputDendrite=4;
    owner->MaxDendriteLength=256;owner->NeuronClassName=images.neuronClass;
    owner->NormalizationMode=normalization;owner->DendriteLength=std::vector<int>(4,1);
    owner->NumSynapse=std::vector<int>(4,1);owner->SynapseResistanceBase=86e6;
    owner->TipSynapseResistance=std::vector<double>(4,86e6);
    owner->CalculateMode=0;owner->ExperimentMode=false;owner->EnablePostTrainTuning=false;
    owner->AutoCalibrateFixedLTZThreshold=false;owner->SyncCapacitanceTrim=0.;
    owner->EnableNextSegmentInhibition=false;owner->EnableSegExcInh=false;
    owner->TrainingLTZThreshold=100.;owner->FixedLTZThreshold=100.;
    owner->ResetNeuronBeforeTrainBurst=true;owner->SyncTolerance=.02;
    MDMatrix<double> pattern;pattern.Assign(4,1,0.);
    for(int i=0;i<4;++i)pattern(i,0)=std::vector<double>{.01,.08,.16,.24}[std::size_t(i)];
    owner->InputPattern=pattern;
    auto listener=dynamic_pointer_cast<NPulseSynapseCommon>(core.storage->TakeObject("NPSynapseBio"));
    auto foreign=dynamic_pointer_cast<NPulseSynapseCommon>(core.storage->TakeObject("NPSynapseBio"));
    RequireRouting(listener && foreign,"growth_routing_external_controls");
    listener->Name="ExternalListener";foreign->Name="ExternalSilentSource";
    for(UEPtr<UContainer> part:{UEPtr<UContainer>(owner),UEPtr<UContainer>(listener),UEPtr<UContainer>(foreign)})
        RequireRouting(model->AddComponent(part)!=ForbiddenId,"growth_routing_attach");
    model->SetGlobalTimeStep(frequency);model->Init();owner->ResetToUntrainedState=true;model->Reset();
    model->Calculate();core.environment->IncreaseModelTimeByStep();
    auto source=owner->GetComponentL<NPulseGeneratorTransit>("DatasetMatrix.Generator1",true);
    RequireRouting(source && source->PulseCounter.GetData()==0,"growth_routing_late_start");
    RequireRouting(net->CreateLink(source->GetLongName(net.Get()),"Output","ExternalListener","Input",-1,true),
        "growth_routing_attach_listener");
    RequireRouting(QDir().mkpath(output),"growth_routing_output_directory");
    std::ofstream trace((output+"/trace.csv").toStdString());trace.imbue(std::locale::classic());trace<<std::setprecision(17);
    trace<<"model_time,source_output,listener_input,foreign_output,soma1,soma2,soma3,soma4\n";
    std::vector<int> previous(4,1),moves(4,0);std::vector<int> previousCounts(4,1);
    unsigned checkpoints=0,sourcePulses=0;double secondMoveTime=-1.;bool foreignAttached=false;
    double previousSource=0.;std::vector<double> followingOnsets;
    NPulseSynapseCommon* protectedSynapse=nullptr;
    const double begun=core.environment->GetTime().GetDoubleTime(),wall=NativeTrainingWallTime();
    double lastObservedTime=begun;
    while(core.environment->GetTime().GetDoubleTime()-begun<25. && NativeTrainingWallTime()-wall<600.) {
        model->Calculate();const double time=core.environment->GetTime().GetDoubleTime();
        auto neuron=owner->GetComponentL<NPulseNeuron>("Neuron",true);
        RequireRouting(neuron && source.Get()==owner->GetComponentL<NPulseGeneratorTransit>("DatasetMatrix.Generator1",true).Get(),
            "growth_routing_replaced_generator");
        RequireRouting(owner->NativeTrainingController().State()==NativeTrainingState::Idle,"growth_routing_not_legacy");
        const auto lengths=owner->DendriteLength.GetData(),counts=owner->NumSynapse.GetData();
        RequireRouting(lengths.size()==4 && counts.size()==4,"growth_routing_dimension");
        for(unsigned i=0;i<4;++i)if(lengths[i]!=previous[i]) {
            ++moves[i];if(moves[i]>=2 && secondMoveTime<0.)secondMoveTime=time;
        }
        // A separate, silent source on an interior synapse must survive cleanup.
        // It is attached after the first real growth and before the next burst.
        if(!foreignAttached && lengths[0]>2) {
            protectedSynapse=neuron->GetComponentL<NPulseSynapseCommon>("Dendrite1_2.ExcSynapse1",true).Get();
            RequireRouting(protectedSynapse && source->Output(0,0)==0.,"growth_routing_foreign_boundary");
            RequireRouting(net->CreateLink("ExternalSilentSource","Output",protectedSynapse->GetLongName(net.Get()),"Input",-1,true),
                "growth_routing_attach_foreign");foreignAttached=true;
        }
        const auto listenerSources=listener->Input.GetDataSources();
        RequireRouting(listenerSources.size()==1 && listenerSources.front()==&source->Output,
            "growth_routing_external_listener_lost");
        if(foreignAttached) {
            const auto sources=protectedSynapse->Input.GetDataSources();
            RequireRouting(sources.size()==1 && sources.front()==&foreign->Output,"growth_routing_foreign_input_lost");
        }
        RequireRouting(source->Output.GetData().GetSize()==1 && listener->Input.GetData().GetSize()==1 &&
            std::isfinite(source->Output(0,0)) && listener->Input(0,0)==source->Output(0,0),"growth_routing_listener_readback");
        const double stimulus=source->Output(0,0);
        if(stimulus>0.) {
            ++sourcePulses;
            if(previousSource<=0. && secondMoveTime>=0. && time>secondMoveTime && followingOnsets.size()<4)
                followingOnsets.push_back(time);
        }
        previousSource=stimulus;
        trace<<time<<','<<source->Output(0,0)<<','<<listener->Input(0,0)<<','<<foreign->Output(0,0);
        for(unsigned i=0;i<4;++i) {
            auto soma=neuron->GetComponentL<NPulseMembrane>("Soma"+std::to_string(i+1),true);
            RequireRouting(soma && std::isfinite(soma->SumPotential(0,0)),"growth_routing_soma");trace<<','<<soma->SumPotential(0,0);
        }
        trace<<'\n';
        lastObservedTime=time;
        if(lengths!=previous || counts!=previousCounts || checkpoints==0) {
            std::set<std::string> expected,actual,extra,missing;
            for(unsigned i=0;i<4;++i)for(int k=1;k<=(normalization?1:counts[i]);++k)
                expected.insert("Dendrite"+std::to_string(i+1)+"_"+std::to_string(lengths[i])+".ExcSynapse"+std::to_string(k));
            std::vector<NameT> membranes;neuron->GetComponentsList(membranes);
            for(const auto& name:membranes) {
                if(name.rfind("Dendrite",0)!=0)continue;
                auto membrane=neuron->GetComponentL<NPulseMembrane>(name,true);if(!membrane)continue;
                std::vector<NameT> children;membrane->GetComponentsList(children);
                for(const auto& child:children)if(child.rfind("ExcSynapse",0)==0) {
                    auto synapse=membrane->GetComponentL<NPulseSynapseCommon>(child,true);if(!synapse)continue;
                    const auto sources=synapse->Input.GetDataSources();
                    if(std::find(sources.begin(),sources.end(),&source->Output)!=sources.end())actual.insert(name+"."+child);
                }
            }
            std::set_difference(actual.begin(),actual.end(),expected.begin(),expected.end(),std::inserter(extra,extra.end()));
            std::set_difference(expected.begin(),expected.end(),actual.begin(),actual.end(),std::inserter(missing,missing.end()));
            // The identity contract rejects unused boundary declarations. The
            // foreign port becomes part of the graph only after its attachment.
            const auto identity=foreignAttached
                ?NmsdkTools::IdentifyModel(neuron,{{&source->Output,"burst"},{&foreign->Output,"foreign"}})
                :NmsdkTools::IdentifyModel(neuron,{{&source->Output,"burst"}});
            WriteRouting(output,"routing-"+QString::number(checkpoints++)+".json",QJsonObject{{"model_time",time},
                {"expected",Strings(expected)},{"actual",Strings(actual)},{"extra",Strings(extra)},{"missing",Strings(missing)},
                {"foreign_control_attached",foreignAttached},{"identity",identity}});
            RequireRouting(identity["valid"].toBool(),"growth_routing_invalid_actual_graph");
            RequireRouting(extra.empty() && missing.empty(),"growth_routing_stale_or_missing_generator_input");
            previous=lengths;previousCounts=counts;
        }
        core.environment->IncreaseModelTimeByStep();
        if(followingOnsets.size()==4 && time>=followingOnsets.back()+.5)break;
    }
    trace.flush();RequireRouting(bool(trace),"growth_routing_trace_write");
    RequireRouting(secondMoveTime>=0. && foreignAttached && sourcePulses>0,"growth_routing_required_moves_or_stimulus_not_observed");
    RequireRouting(followingOnsets.size()==4 && lastObservedTime>=followingOnsets.back()+.5,
        "growth_routing_following_burst_not_observed_or_window_incomplete");
    const std::vector<double> expectedIsi{.08,.16,.24};
    for(unsigned i=1;i<4;++i)RequireRouting(std::fabs(followingOnsets[i]-followingOnsets[i-1]-expectedIsi[i-1])<=1./frequency+1e-12,
        "growth_routing_following_burst_pattern_mismatch");
    QJsonArray onsets;for(double value:followingOnsets)onsets.append(value);
    WriteRouting(output,"result.json",QJsonObject{{"kind","actual_legacy_growth_routing_regression"},{"schema_version",2},
        {"normalization",normalization?"Rs":"Ns"},{"ordinary_scheduler",true},{"two_tip_moves_observed",true},
        {"checkpoints",int(checkpoints)},{"source_positive_samples",int(sourcePulses)},
        {"external_listener_preserved",true},{"foreign_input_preserved",true},
        {"second_tip_move_model_time",secondMoveTime},{"following_burst_onsets",onsets},
        {"following_burst_observed",true},{"final_model_time",lastObservedTime},
        {"new_scientific_Train_credit",false},{"scientific_verdict",QJsonValue(QJsonValue::Null)}});
}

void RunLegacyGrowthRouting(int normalization)
{
    const auto root=std::getenv("TIMELEARNER_EXECUTION_OUTPUT");
    if(!root)GTEST_SKIP()<<"Explicit bounded legacy routing regression through native scheduler";
    try {CheckLegacyGrowthRouting(normalization,QString::fromLocal8Bit(root)+"/legacy-growth-routing/"+(normalization?"Rs":"Ns"));}
    catch(const UException& error){FAIL()<<error.what();}
    catch(const std::exception& error){FAIL()<<error.what();}
}
TEST(TimeLearnerLegacyGrowthRouting,ClassicNs){RunLegacyGrowthRouting(0);}
TEST(TimeLearnerLegacyGrowthRouting,ClassicRs){RunLegacyGrowthRouting(1);}
}

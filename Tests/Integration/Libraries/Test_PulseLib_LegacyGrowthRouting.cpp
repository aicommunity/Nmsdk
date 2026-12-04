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
#include <map>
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

struct InhibitionRoutingCase {
    bool next=false,segment=false;int delta=1;const char* name="Off";
};

// Run actual legacy Calculate/growth; setting public lengths followed by a full
// learner Build recreates the neuron and cannot reproduce the retained-tip bug.
void CheckLegacyGrowthRouting(int normalization,const QString& output,InhibitionRoutingCase inhibition={})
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
    FeedbackStorageProfileSpec profile;profile.name="LegacyGrowthRoutingGen_"+std::to_string(normalization)+inhibition.name;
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
    owner->EnableNextSegmentInhibition=inhibition.next;owner->EnableSegExcInh=inhibition.segment;
    owner->SegExcInhDelta=inhibition.delta;owner->SegExcInhAlpha=.1;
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
    std::ofstream inhibitoryTrace;
    const bool frozenProbe=inhibition.next || inhibition.segment;
    if(frozenProbe) {
        inhibitoryTrace.open((output+"/inhibitory-probe.csv").toStdString());
        inhibitoryTrace.imbue(std::locale::classic());inhibitoryTrace<<std::setprecision(17);
        RequireRouting(bool(inhibitoryTrace),"growth_routing_inhibitory_trace_open");
    }
    std::vector<int> previous(4,1),moves(4,0);std::vector<int> previousCounts(4,1);
    unsigned checkpoints=0,sourcePulses=0;double secondMoveTime=-1.;bool foreignAttached=false;
    double previousSource=0.;std::vector<double> followingOnsets;
    NPulseSynapseCommon* protectedSynapse=nullptr;
    std::map<std::string,double> inhibitoryRest,inhibitoryExcursion;
    std::set<std::string> inhibitoryStimulated;
    bool controlStopped=false,probeHeader=false,probeStimulated=false;
    std::vector<int> frozenLengths,frozenCounts;std::vector<double> frozenRs;
    std::set<std::string> frozenInhibitoryTargets;
    std::map<std::string,double> probeBaseline,probeExcursion;
    QJsonObject frozenIdentity;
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
        if(frozenProbe && secondMoveTime>=0. && !controlStopped) {
            // End the finite growth epoch at its declared boundary. Leaving
            // Training enabled would grow another input after the measured
            // following burst, so its new banks have never received a pulse.
            // Mode0 avoids the mode1 setter's ZeroingTrainingPattern path;
            // children and the original Dataset generator keep native ticks.
            RequireRouting(source->Output(0,0)==0. && foreignAttached && owner->CalculateMode.GetData()==0,
                "growth_routing_stop_not_at_declared_boundary");
            frozenLengths=lengths;frozenCounts=counts;frozenRs=owner->TipSynapseResistance.GetData();
            frozenIdentity=NmsdkTools::IdentifyModel(neuron,{{&source->Output,"burst"},{&foreign->Output,"foreign"}});
            RequireRouting(frozenIdentity["valid"].toBool(),"growth_routing_frozen_identity");
            owner->IsNeedToTrain=false;controlStopped=true;
            RequireRouting(!owner->IsNeedToTrain.GetData(),"growth_routing_external_stop_not_applied");
            const auto after=NmsdkTools::IdentifyModel(neuron,{{&source->Output,"burst"},{&foreign->Output,"foreign"}});
            RequireRouting(after["valid"].toBool() && after["sha256"].toString()==frozenIdentity["sha256"].toString(),
                "growth_routing_stop_changed_physical_model");
            WriteRouting(output,"frozen-graph.json",QJsonObject{{"model_time",time},{"identity",after}});
        }
        if(controlStopped)RequireRouting(!owner->IsNeedToTrain.GetData() && lengths==frozenLengths &&
            counts==frozenCounts && owner->TipSynapseResistance.GetData()==frozenRs,
            "growth_routing_following_probe_model_edited");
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
        std::set<std::string> expectedInhibitory,actualInhibitory;
        std::map<std::string,std::pair<double,double>> inhibitorySamples;
        for(unsigned i=0;i<4;++i) {
            const auto prefix="Dendrite"+std::to_string(i+1)+"_";
            if(inhibition.next)expectedInhibitory.insert(prefix+std::to_string(lengths[i]+1)+".InhSynapse1");
            if(inhibition.segment)expectedInhibitory.insert(prefix+std::to_string(lengths[i]+inhibition.delta)+".InhSynapse1");
        }
        // Inspect every inhibitory bank, including former attachment points.
        // A shared NextSeg/SegEI destination is one physical bank, not two.
        std::vector<NameT> inhibitoryMembranes;neuron->GetComponentsList(inhibitoryMembranes);
        for(const auto& name:inhibitoryMembranes) {
            if(name.rfind("Dendrite",0)!=0)continue;
            auto membrane=neuron->GetComponentL<NPulseMembrane>(name,true);if(!membrane)continue;
            std::vector<NameT> children;membrane->GetComponentsList(children);
            for(const auto& child:children)if(child.rfind("InhSynapse",0)==0) {
                auto synapse=membrane->GetComponentL<NPulseSynapseCommon>(child,true);if(!synapse)continue;
                const auto sources=synapse->Input.GetDataSources();
                if(std::find(sources.begin(),sources.end(),&source->Output)==sources.end())continue;
                const std::string path=name+"."+child;actualInhibitory.insert(path);
                RequireRouting(sources.size()==1 && synapse->Input.GetData().GetSize()==1 &&
                    synapse->Input(0,0)==stimulus,"growth_routing_inhibitory_input");
                RequireRouting(synapse->Output.GetData().GetSize()==1 && std::isfinite(synapse->Output(0,0)),
                    "growth_routing_inhibitory_output");
                inhibitorySamples[path]={synapse->Input(0,0),synapse->Output(0,0)};
                if(!inhibitoryStimulated.count(path)) {
                    if(stimulus<=0.)inhibitoryRest[path]=synapse->Output(0,0);
                    else {
                        RequireRouting(inhibitoryRest.count(path),"growth_routing_inhibitory_no_pre_stimulus_baseline");
                        inhibitoryStimulated.insert(path);
                    }
                }
                if(inhibitoryStimulated.count(path))inhibitoryExcursion[path]=std::max(inhibitoryExcursion[path],
                    std::fabs(synapse->Output(0,0)-inhibitoryRest[path]));
            }
        }
        RequireRouting(actualInhibitory==expectedInhibitory,"growth_routing_stale_or_missing_inhibitory_input");
        if(controlStopped) {
            if(!probeHeader) {
                frozenInhibitoryTargets=expectedInhibitory;
                inhibitoryTrace<<"model_time,source_output";
                for(const auto& path:frozenInhibitoryTargets)inhibitoryTrace<<','<<path<<":input,"<<path<<":output";
                inhibitoryTrace<<'\n';probeHeader=true;
            }
            RequireRouting(expectedInhibitory==frozenInhibitoryTargets,"growth_routing_probe_inhibitory_targets_changed");
            inhibitoryTrace<<time<<','<<stimulus;
            for(const auto& path:frozenInhibitoryTargets) {
                const auto sample=inhibitorySamples.at(path);
                inhibitoryTrace<<','<<sample.first<<','<<sample.second;
                if(!probeStimulated && stimulus<=0.)probeBaseline[path]=sample.second;
                if(probeStimulated || stimulus>0.) {
                    RequireRouting(probeBaseline.count(path),"growth_routing_probe_missing_baseline");
                    probeExcursion[path]=std::max(probeExcursion[path],std::fabs(sample.second-probeBaseline.at(path)));
                }
            }
            inhibitoryTrace<<'\n';if(stimulus>0.)probeStimulated=true;
        }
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
                {"inhibitory_expected",Strings(expectedInhibitory)},{"inhibitory_actual",Strings(actualInhibitory)},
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
    QJsonObject excursions;for(const auto& value:inhibitoryExcursion)excursions[QString::fromStdString(value.first)]=value.second;
    QJsonObject probeExcursions;
    for(const auto& value:probeExcursion)probeExcursions[QString::fromStdString(value.first)]=value.second;
    QJsonObject finalIdentity;
    if(inhibition.next || inhibition.segment) {
        RequireRouting(!inhibitoryExcursion.empty(),"growth_routing_no_inhibitory_bank_observed");
        RequireRouting(std::all_of(inhibitoryExcursion.begin(),inhibitoryExcursion.end(),
            [](const auto& value){return value.second>1e-12;}),"growth_routing_inhibitory_bank_never_responded");
        inhibitoryTrace.flush();RequireRouting(bool(inhibitoryTrace),"growth_routing_inhibitory_trace_write");
        RequireRouting(controlStopped && probeStimulated && probeExcursion.size()==frozenInhibitoryTargets.size() &&
            std::all_of(probeExcursion.begin(),probeExcursion.end(),[](const auto& value){return value.second>1e-12;}),
            "growth_routing_frozen_probe_inhibitory_bank_never_responded");
        auto finalNeuron=owner->GetComponentL<NPulseNeuron>("Neuron",true);
        finalIdentity=NmsdkTools::IdentifyModel(finalNeuron,{{&source->Output,"burst"},{&foreign->Output,"foreign"}});
        RequireRouting(finalIdentity["valid"].toBool() && finalIdentity["sha256"].toString()==frozenIdentity["sha256"].toString(),
            "growth_routing_final_model_changed");
        WriteRouting(output,"final-graph.json",QJsonObject{{"model_time",lastObservedTime},{"identity",finalIdentity}});
    }
    WriteRouting(output,"result.json",QJsonObject{{"kind","actual_legacy_growth_routing_regression"},{"schema_version",frozenProbe?4:3},
        {"normalization",normalization?"Rs":"Ns"},{"ordinary_scheduler",true},{"two_tip_moves_observed",true},
        {"inhibition_case",inhibition.name},{"next_segment_inhibition",inhibition.next},
        {"segment_ei",inhibition.segment},{"segment_ei_delta",inhibition.delta},{"inhibitory_output_excursions",excursions},
        {"frozen_following_probe",controlStopped},{"control_stop_kind",controlStopped?"external_stop_after_second_tip_move":"not_applied"},
        {"training_convergence_certified",false},{"frozen_model_revision",frozenIdentity["sha256"]},
        {"final_model_revision",finalIdentity["sha256"]},{"frozen_inhibitory_targets",Strings(frozenInhibitoryTargets)},
        {"frozen_inhibitory_output_excursions",probeExcursions},
        {"checkpoints",int(checkpoints)},{"source_positive_samples",int(sourcePulses)},
        {"external_listener_preserved",true},{"foreign_input_preserved",true},
        {"second_tip_move_model_time",secondMoveTime},{"following_burst_onsets",onsets},
        {"following_burst_observed",true},{"final_model_time",lastObservedTime},
        {"new_scientific_Train_credit",false},{"scientific_verdict",QJsonValue(QJsonValue::Null)}});
}

void RunLegacyGrowthRouting(int normalization,InhibitionRoutingCase inhibition={})
{
    const auto root=std::getenv("TIMELEARNER_EXECUTION_OUTPUT");
    if(!root)GTEST_SKIP()<<"Explicit bounded legacy routing regression through native scheduler";
    const auto suffix=inhibition.next || inhibition.segment?QString("-")+inhibition.name:QString();
    try {CheckLegacyGrowthRouting(normalization,QString::fromLocal8Bit(root)+"/legacy-growth-routing/"+(normalization?"Rs":"Ns")+suffix,inhibition);}
    catch(const UException& error){FAIL()<<error.what();}
    catch(const std::exception& error){FAIL()<<error.what();}
}
TEST(TimeLearnerLegacyGrowthRouting,ClassicNs){RunLegacyGrowthRouting(0);}
TEST(TimeLearnerLegacyGrowthRouting,ClassicRs){RunLegacyGrowthRouting(1);}
TEST(TimeLearnerLegacyGrowthRouting,ClassicNsNextSeg){RunLegacyGrowthRouting(0,{true,false,1,"NextSeg"});}
TEST(TimeLearnerLegacyGrowthRouting,ClassicRsNextSeg){RunLegacyGrowthRouting(1,{true,false,1,"NextSeg"});}
TEST(TimeLearnerLegacyGrowthRouting,ClassicNsSegEI){RunLegacyGrowthRouting(0,{false,true,2,"SegEI"});}
TEST(TimeLearnerLegacyGrowthRouting,ClassicRsSegEI){RunLegacyGrowthRouting(1,{false,true,2,"SegEI"});}
TEST(TimeLearnerLegacyGrowthRouting,ClassicNsBothDistinct){RunLegacyGrowthRouting(0,{true,true,2,"BothDistinct"});}
TEST(TimeLearnerLegacyGrowthRouting,ClassicRsBothDistinct){RunLegacyGrowthRouting(1,{true,true,2,"BothDistinct"});}
TEST(TimeLearnerLegacyGrowthRouting,ClassicNsBothCoincident){RunLegacyGrowthRouting(0,{true,true,1,"BothCoincident"});}
TEST(TimeLearnerLegacyGrowthRouting,ClassicRsBothCoincident){RunLegacyGrowthRouting(1,{true,true,1,"BothCoincident"});}
}

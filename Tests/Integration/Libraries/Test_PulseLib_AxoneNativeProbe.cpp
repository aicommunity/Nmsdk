#include <gtest/gtest.h>
#include "TimeLearner/AxoneNativeProbe.h"
#include "TimeLearner/AxoneNativeReadout.h"
#include "TimeLearner/AxoneTreeDependencies.h"
#include "TimeLearner/ModelArchive.h"
#include "TimeLearner/AxoneArborArchive.h"
#include "TimeLearner/AxoneArborSandbox.h"
#include "TimeLearner/AxoneArborReadout.h"
#include "TimeLearner/AxoneArborRecognitionCapture.h"
#include "TimeLearner/AxoneArborThresholdCalibration.h"
#include "TimeLearner/AxoneArborObservationStore.h"
#include "TimeLearner/AxoneArborIndependentEvaluation.h"
#include "TimeLearner/StrictNativeJson.h"
#include "TimeLearner/NativeRecognitionObservationValidation.h"
#include "TimeLearner/AxoneSharedDelayTransaction.h"
#include "TimeLearner/AxoneArborSharedTraining.h"
#include "TimeLearner/AxoneNativeModelBuilder.h"
#include "TimeLearner/AxoneNodeStorageProfile.h"
#include "TimeLearner/AxoneReceiverEdit.h"
#include "TimeLearner/AxoneArborAttachment.h"
#include "TimeLearner/AxoneArborTrainingBinding.h"
#include "TimeLearner/AxoneArborManagedSequence.h"
#include "TimeLearner/AxoneArborLocalSequence.h"
#include "TimeLearner/AxoneArborInterleavedTraining.h"
#include "TimeLearner/NativeOperationChecks.h"
#include "TimeLearner/AxoneDelayAuthority.h"
#include "TimeLearner/AxoneNetworkArchive.h"
#include "TimeLearner/NativeModelBuilder.h"
#include "TimeLearner/NativeModelEditor.h"
#include "TimeLearner/StorageProfiles.h"
#include "TimeLearner/ProbeEvidenceJson.h"
#include "TimeLearner/ModelIdentity.h"
#include "NPulseLTZone.h"
#include "NPulseChannel.h"
#include "NAxoneDelay.h"
#include "../../../Rdk/Core/Engine/UClassImageRegistry.h"
#include "../Support/ConsoleLikeInit.h"
#include "../Support/AxoneBankFeedbackControl.h"
#include <QJsonArray>
#include <type_traits>
#include <QJsonDocument>
#include <QDir>
#include <QFile>
#include <QCoreApplication>
#include <QCryptographicHash>
#include <QProcess>
#include <QProcessEnvironment>
#include <QTemporaryDir>
#include <cstdlib>
#include <limits>
#include <cmath>
#include <iomanip>
#include <locale>
#include <sstream>
#include <set>
#include <map>

namespace {
using namespace RDK;using namespace NMSDK;using namespace NMSDK::TimeLearner;
void Need(bool value,const char* reason){if(!value)throw std::runtime_error(reason);}
class AxoneNativeProbeCheck:public ::testing::Test {
protected:
    UEPtr<UStorage> storage;UEPtr<UEnvironment> environment;UEPtr<UNet> model;
    UEPtr<NDatasetMatrix> dataset;UEPtr<NPulseGeneratorTransit> source;UEPtr<NPulseNeuron> receiver;
    UEPtr<NAxoneTreeChain> tree;AxoneNativeProbeBindings bindings;AxoneNativeProbe probe;ULongTime originalTime=0;
    unsigned serial=0,artifactSerial=0;
    void SetUp()override{
        const auto& core=NmsdkTests::InitEngineForPulseLibTests();storage=core.storage;environment=core.environment;
        ASSERT_TRUE(storage);ASSERT_TRUE(environment);originalTime=environment->GetTime().GetTime();environment->DestroyModel();
        environment->SetUseIndTimeStepFlag(false);ASSERT_TRUE(environment->CreateModel("NModel"));
        model=dynamic_pointer_cast<UNet>(environment->GetModel());ASSERT_TRUE(model);model->SetGlobalTimeStep(2000);environment->GetTime().SetTime(0);
        const std::string suffix=::testing::UnitTest::GetInstance()->current_test_info()->name();
        StorageProfileSpec profile;profile.name="AxoneNativeProbe_"+suffix;profile.neuronBaseClass="NSPNeuronGen";profile.frequencyHz=2000;
        profile.initialThreshold=1.;profile.body.feedbackGain=2.;profile.body.excChannel.capacity=1e-9;profile.body.inhChannel.capacity=1e-9;
        const auto images=RegisterStorageProfile(storage,environment,profile);
        NativeModelSpec spec;spec.frequencyHz=2000;spec.neuronClass=images.neuronClass;spec.initialIsi={.01,.08};
        spec.inputs={{1,1,86e6},{1,1,86e6}};spec.allocatedCableLengths={1,1};spec.editPolicy.maximumCableLength=1;
        const auto built=ConstructNativeLearnerModel(*model,spec);ASSERT_EQ(built.status,NativeModelBuildStatus::Constructed)<<built.reason;
        dataset=model->GetComponentL<NDatasetMatrix>("DatasetMatrix",true);receiver=model->GetComponentL<NPulseNeuron>("Neuron",true);
        ASSERT_TRUE(dataset);ASSERT_TRUE(receiver);source=dataset->GetComponentL<NPulseGeneratorTransit>("Generator1",true);ASSERT_TRUE(source);
        dataset->StateGeneration=2;dataset->Delay=2.;dataset->LoopSamples=false;dataset->AdvanceSampleAfterBurst=false;
        source->Amplitude=1.;source->PulseLength=.001;source->FrequencyDeviation=0.;source->UseTransitSignal=false;source->UsePatternOutput=false;
        auto prototype=dynamic_pointer_cast<NPulseLTZone>(storage->TakeObject("NPLTZone"));ASSERT_TRUE(prototype);
        prototype->SetEnvironment(environment);prototype->SetGlobalTimeStep(2000);prototype->Threshold=.02;prototype->ThresholdOff=0.;
        prototype->UseSpikeStabilizer=true;prototype->UseLTZIntegtation=true;prototype->TimeConstant=.00144;prototype->PulseAmplitude=1.;
        prototype->Init();prototype->Reset();UEPtr<UContainer> image=prototype;const auto imageName="AxoneNativeStable_"+suffix;
        RegisterClassImage(storage,imageName,image);storage->ReturnObject(prototype);
        tree=dynamic_pointer_cast<NAxoneTreeChain>(storage->TakeObject("NAxoneTreeChain"));ASSERT_TRUE(tree);
        tree->Name="Axon";tree->SetEnvironment(environment);tree->SetGlobalTimeStep(2000);UEPtr<UContainer> base=tree;
        ASSERT_NE(model->AddComponent(base),ForbiddenId);
        tree->Topology=R"({"schema_version":1,"sections":[{"id":"Stem","parent":"","attach_segment":0,"carrier":"NAxoneChain","segments":1},{"id":"First","parent":"Stem","attach_segment":1,"carrier":"NAxoneChainAndDelay","segments":3,"internode_delay_s":0.002},{"id":"Last","parent":"Stem","attach_segment":1,"carrier":"NAxoneChainAndDelay","segments":3,"internode_delay_s":0.002}],"ports":{"first":"First","last":"Last"},"output_port":"last"})";
        tree->Build();auto stem=tree->GetComponentL<NAxoneChain>("Stem",true);ASSERT_TRUE(stem);stem->LTZoneClassName=imageName;stem->Build();
        for(const auto& port:{"first","last"}){auto chain=dynamic_pointer_cast<NAxoneChainAndDelay>(tree->GetPortComponent(port));ASSERT_TRUE(chain);
            chain->LTZoneClassName=imageName;chain->Build();}
        ASSERT_TRUE(model->CreateLink("DatasetMatrix.Generator1","Output","Axon","Input"));
        for(int i=0;i<2;++i){const auto destination="Neuron.Dendrite"+std::to_string(i+1)+"_1.ExcSynapse1";
            model->BreakLink("DatasetMatrix.Generator1","Output",destination,"Input");
            auto synapse=model->GetComponentL<NPulseSynapseCommon>(destination,true);ASSERT_TRUE(synapse);synapse->Input.DetachFrom();
            const auto path=tree->ResolvePortPath(i?"last":"first");const auto dot=path.rfind('.');
            ASSERT_NE(dot,std::string::npos);ASSERT_TRUE(model->CreateLink("Axon."+path.substr(0,dot),path.substr(dot+1),destination,"Input"));}
        ASSERT_TRUE(model->SetComponentPosition("DatasetMatrix",0));ASSERT_TRUE(model->SetComponentPosition("Axon",1));ASSERT_TRUE(model->SetComponentPosition("Neuron",2));
        model->Init();model->Reset();ASSERT_TRUE(model->IsReady());ASSERT_TRUE(model->IsInit());
        bindings.network=model;bindings.dataset=dataset;bindings.tree=tree;bindings.receiver=receiver;
        bindings.paths={{"path0","first","Dendrite1_1","Soma1"},{"path1","last","Dendrite2_1","Soma2"}};
    }
    void TearDown()override{if(model)model->BreakLinks();if(environment){environment->DestroyModel();environment->GetTime().SetTime(originalTime);}}
    void Save(const std::string& name,const QByteArray& bytes){
        const auto output=std::getenv("TIMELEARNER_EXECUTION_OUTPUT");if(!output)return;
        const auto folder=QDir(QString::fromLocal8Bit(output)).filePath("AxoneNativeProbe/"+QString::fromLatin1(::testing::UnitTest::GetInstance()->current_test_info()->name()));
        Need(QDir().mkpath(folder),"axone_probe_fixture_directory");QFile file(QDir(folder).filePath(QString::fromStdString(name)));
        Need(file.open(QIODevice::WriteOnly|QIODevice::NewOnly) && file.write(bytes)==bytes.size() && file.flush(),"axone_probe_fixture_output");
    }
    AxoneNativeProbeRequest Request(const std::string& input="path0"){
        AxoneNativeProbeRequest r;r.runId="physical_probe";r.trialId="trial"+std::to_string(serial++);r.inputId=input;r.endTick=600;r.sourceIsi={.01,.08};
        auto& p=r.protocol;p.schemaVersion=3;p.routing=ProbeRouting::AxoneFullBurst;p.revision="axone_external_sampler_v1";p.sampleId="two_events";
        p.patternHash=NmsdkTools::CanonicalModelDataSha256(QJsonArray{.01,.08}).toStdString();p.originStimulusId="pulse0";
        p.inputs={{"path0","pulse0"},{"path1","pulse1"}};p.stimulusIds={"pulse0","pulse1"};p.maximumSampleGap=.0005;
        p.stimulusProfile=StimulusProfile{source->GetCompClassName(),1.,.001,2000.,0.,false,false};
        p.waveAssignment=WaveAssignmentPolicy::OrderedWholeBurst;p.peakSelection=PeakSelectionPolicy::AssignedBurstWave;return r;
    }
    void Reset(){environment->GetTime().SetTime(0);model->Reset();}
    void Record(const AxoneNativeProbeResult& value,const std::string& name){
        NativeProbeResult transport;transport.status=value.captureComplete && value.packetPreserved?NativeProbeStatus::Completed:NativeProbeStatus::Rejected;
        transport.prepared=value.evidence.prepared;transport.observation=value.evidence.observation;transport.currentBaseRevision=value.evidence.prepared.baseModelRevision;
        transport.requestedSpecification=value.requestedSpecification;transport.reasons=value.reasons;
        transport.requiresFreshVerification=!value.captureComplete || !value.packetPreserved || !value.evidence.observation.valid;
        QJsonArray sourceEvents,outputs,reasons;for(const auto& event:value.sourceEvents)sourceEvents.append(int(event.onsetTick));
        for(const auto& events:value.terminalEvents){QJsonArray ticks;for(const auto& event:events)ticks.append(int(event.onsetTick));outputs.append(ticks);}
        for(const auto& reason:value.reasons)reasons.append(QString::fromStdString(reason));
        Save(name+".json",QJsonDocument(QJsonObject{{"kind","axone_external_probe_check"},{"schema_version",1},{"capture_complete",value.captureComplete},
            {"packet_preserved",value.packetPreserved},{"identity",value.identity},{"integration_admission",value.integrationAdmission},
            {"tree_model_identity",value.treeModelIdentity},{"receiver_model_identity",value.receiverModelIdentity},
            {"evidence",EncodeNativeProbeEvidence(transport)},{"source_onset_ticks",sourceEvents},{"terminal_onset_ticks",outputs},{"reasons",reasons},
            {"training",false},{"scientific_verdict",QJsonValue(QJsonValue::Null)}}).toJson());
    }
    AxoneNativeProbeResult Run(AxoneNativeProbeRequest request,std::function<void(const PreparedVerificationProbe&)> onPrepared={}){
        Reset();const auto artifact="probe"+std::to_string(artifactSerial++);std::ostringstream csv;csv.imbue(std::locale::classic());csv<<std::setprecision(17)<<"tick,time,source,path1,path2,soma1,soma2,lt_input,neuron_output\n";
        request.onSample=[&](const AxoneNativeSample& sample){csv<<sample.tick<<','<<sample.time<<','<<sample.source;
            for(double v:sample.terminals)csv<<','<<v;for(double v:sample.somas)csv<<','<<v;csv<<','<<sample.decisionPotential<<','<<sample.neuronOutput<<'\n';};
        const auto prepared=probe.Begin(bindings,std::move(request));if(onPrepared)onPrepared(prepared);
        for(unsigned tick=0;tick<=600;++tick){model->Calculate();if(!probe.Observe())break;environment->IncreaseModelTimeByStep();}
        auto value=probe.Finish();Record(value,artifact);Save(artifact+".csv",QByteArray::fromStdString(csv.str()));return value;
    }
};
class AxoneDependencyCheck:public AxoneNativeProbeCheck {
protected:
    UEPtr<NPulseNeuron> AddReceiver(const std::string& name){
        NmsdkTools::ModelBoundarySources sources{{&tree->GetPortComponent("first")->Output,"first"},
            {&tree->GetPortComponent("last")->Output,"last"}};
        auto copy=dynamic_pointer_cast<NPulseNeuron>(NmsdkTools::ClonePhysicalGraphForEdit(receiver.Get(),sources));
        Need(bool(copy),"dependency_clone_receiver");copy->Name=name;UEPtr<UContainer> child=copy;
        Need(model->AddComponent(child)!=ForbiddenId,"dependency_attach_receiver");return copy;
    }
    void AllBanks(UEPtr<NPulseNeuron> target,const std::string& sourcePath,const std::string& property="Output"){
        auto origin=sourcePath,signal=property;
        if(sourcePath=="Axon" && property!="Output"){
            const auto resolved=tree->ResolvePortPath(property);const auto dot=resolved.rfind('.');
            Need(dot!=std::string::npos && tree->ResolveAlias(property)==resolved,"dependency_fixture_port_resolution");
            origin+="."+resolved.substr(0,dot);signal=resolved.substr(dot+1);
        }
        for(int bank=1;bank<=2;++bank){const auto path=target->GetName()+".Dendrite"+std::to_string(bank)+"_1.ExcSynapse1";
            auto synapse=model->GetComponentL<NPulseSynapseCommon>(path,true);Need(bool(synapse),"dependency_bank");
            Need(model->BreakLink(bank==1?"Axon.First":"Axon.Last","Output",path,"Input"),"dependency_remove_original_bank_link");
            synapse->Input.DetachFrom();Need(model->CreateLink(origin,signal,path,"Input"),"dependency_bind_bank");}
    }
    void InitDependencies(){
        const auto marker=model->OperationFailureSequence();model->Init();Reset();
        Need(!model->HasOperationFailureSince(marker),"dependency_fixture_init");
    }
    AxoneTreeDependencyResult Audit(const std::string& section){
        auto object=tree->GetComponent(section,true);Need(bool(object),"dependency_changed_section");
        auto result=DiscoverAxoneTreeDependencies(*model,*tree,{object});
        Save(section+"-dependencies.json",QJsonDocument(result.evidence).toJson());return result;
    }
    std::set<std::string> Names(const AxoneTreeDependencyResult& result){
        std::set<std::string> out;for(const auto& item:result.affectedReceivers)out.insert(item->GetName());return out;
    }
    void Scale(unsigned count){
        for(unsigned i=2;i<=count;++i)AddReceiver("Receiver"+std::to_string(i));InitDependencies();
        const auto result=Audit("Stem");ASSERT_TRUE(result.complete);EXPECT_TRUE(result.feedForwardSafe);
        EXPECT_EQ(result.affectedReceivers.size(),count);EXPECT_EQ(Names(result).size(),count);
        EXPECT_EQ(result.evidence["receivers_discovered"].toInt(),int(count));
    }
};
TEST_F(AxoneDependencyCheck, PrivateSectionsFindActualRecipientsWithoutACallerList){
    auto other=AddReceiver("ReceiverB");AllBanks(receiver,"Axon.First");AllBanks(other,"Axon.Last");InitDependencies();
    const auto before=NmsdkTools::IdentifyModel(model.Get());const auto clock=environment->GetTime().GetTime();
    const auto first=Audit("First"),last=Audit("Last"),stem=Audit("Stem");
    ASSERT_TRUE(first.complete);ASSERT_TRUE(last.complete);ASSERT_TRUE(stem.complete);
    EXPECT_TRUE(first.feedForwardSafe);EXPECT_TRUE(last.feedForwardSafe);EXPECT_TRUE(stem.feedForwardSafe);
    EXPECT_EQ(Names(first),(std::set<std::string>{"Neuron"}));EXPECT_EQ(Names(last),(std::set<std::string>{"ReceiverB"}));
    EXPECT_EQ(Names(stem),(std::set<std::string>{"Neuron","ReceiverB"}));
    EXPECT_EQ(NmsdkTools::IdentifyModel(model.Get()),before);EXPECT_EQ(environment->GetTime().GetTime(),clock);
}
TEST_F(AxoneDependencyCheck, PrimaryTreeOutputIncludesTheKnownCopyFromTheLastSection){
    auto other=AddReceiver("ReceiverB");AllBanks(receiver,"Axon.First");AllBanks(other,"Axon");InitDependencies();
    const auto first=Audit("First"),last=Audit("Last");ASSERT_TRUE(first.complete);ASSERT_TRUE(last.complete);
    EXPECT_EQ(Names(first),(std::set<std::string>{"Neuron"}));EXPECT_EQ(Names(last),(std::set<std::string>{"ReceiverB"}));
}
TEST_F(AxoneDependencyCheck, StablePublicAliasesResolveToTheActualSectionOutput){
    auto other=AddReceiver("ReceiverB");AllBanks(receiver,"Axon","first");AllBanks(other,"Axon","last");InitDependencies();
    const auto first=Audit("First"),last=Audit("Last");ASSERT_TRUE(first.complete);ASSERT_TRUE(last.complete);
    EXPECT_EQ(Names(first),(std::set<std::string>{"Neuron"}));EXPECT_EQ(Names(last),(std::set<std::string>{"ReceiverB"}));
    tree->DelPropertyAlias("first");ASSERT_TRUE(tree->AddPropertyAlias("first","Last","Output",ptOutput|ptPubState));
    const auto redirected=DiscoverAxoneTreeDependencies(*model,*tree,{tree->GetComponent("First",true)});
    EXPECT_FALSE(redirected.complete);EXPECT_FALSE(redirected.feedForwardSafe);
    ASSERT_FALSE(redirected.reasons.empty());EXPECT_EQ(redirected.reasons.front(),"dependency_port_alias_mismatch");
    Save("redirected-alias.json",QJsonDocument(redirected.evidence).toJson());
}
TEST_F(AxoneDependencyCheck, ForeignBankConnectionAddsARecipientToTheAffectedSet){
    auto other=AddReceiver("ReceiverB");AllBanks(receiver,"Axon.First");AllBanks(other,"Axon.Last");
    auto synapse=receiver->GetComponentL<NPulseSynapseCommon>("Dendrite1_1.ExcSynapse1",true);ASSERT_TRUE(synapse);
    ASSERT_TRUE(model->BreakLink("Axon.First","Output","Neuron.Dendrite1_1.ExcSynapse1","Input"));
    synapse->Input.DetachFrom();ASSERT_TRUE(model->CreateLink("Axon.Last","Output","Neuron.Dendrite1_1.ExcSynapse1","Input"));InitDependencies();
    const auto last=Audit("Last");ASSERT_TRUE(last.complete);EXPECT_EQ(Names(last),(std::set<std::string>{"Neuron","ReceiverB"}));
}
TEST_F(AxoneDependencyCheck, ReceiverFeedbackIsReportedInsteadOfGrantingFeedForwardSafety){
    auto soma=tree->GetComponentL<NPulseMembrane>("Stem.Segment1.Soma",true);ASSERT_TRUE(soma);
    const auto bank=soma->NumExcitatorySynapses.GetData()+1;soma->NumExcitatorySynapses=bank;soma->Build();
    ASSERT_TRUE(model->CreateLink("Neuron","Output","Axon.Stem.Segment1.Soma.ExcSynapse"+std::to_string(bank),"Input"));InitDependencies();
    const auto result=Audit("First");ASSERT_TRUE(result.complete);EXPECT_FALSE(result.feedForwardSafe);
    EXPECT_TRUE(result.evidence["has_receiver_feedback_to_axon_or_source"].toBool());
}
TEST_F(AxoneDependencyCheck, MismatchedPhysicalAttachmentCannotBeHiddenByTheTopologyString){
    auto leaf=tree->GetComponentL<NAxoneChainAndDelay>("First",true);ASSERT_TRUE(leaf);leaf->Input.DetachFrom();
    ASSERT_TRUE(model->CreateLink("Axon.Last.Segment3","Output","Axon.First","Input"));InitDependencies();
    const auto result=Audit("First");EXPECT_FALSE(result.complete);EXPECT_FALSE(result.feedForwardSafe);EXPECT_TRUE(result.affectedReceivers.empty());
}
TEST_F(AxoneDependencyCheck, UnsupportedAdditionalPhysicalRootsRejectTheWholeAudit){
    auto object=dynamic_pointer_cast<NAxoneTreeChain>(storage->TakeObject("NAxoneTreeChain"));ASSERT_TRUE(object);
    object->Name="OtherTree";object->SetEnvironment(environment);object->SetGlobalTimeStep(2000);UEPtr<UContainer> child=object;
    ASSERT_NE(model->AddComponent(child),ForbiddenId);InitDependencies();const auto result=Audit("Stem");
    EXPECT_FALSE(result.complete);EXPECT_FALSE(result.feedForwardSafe);EXPECT_TRUE(result.affectedReceivers.empty());
}
TEST_F(AxoneDependencyCheck, InvalidChangeScopesNeverReturnAPartialParticipantList){
    auto first=tree->GetComponent("First",true);ASSERT_TRUE(first);
    for(const auto& objects:std::vector<std::vector<UEPtr<UContainer>>>{{},{receiver.Get()},{first,first}}){
        const auto result=DiscoverAxoneTreeDependencies(*model,*tree,objects);EXPECT_FALSE(result.complete);
        EXPECT_FALSE(result.feedForwardSafe);EXPECT_TRUE(result.affectedReceivers.empty());
    }
    Save("invalid-scopes.json",QJsonDocument(QJsonObject{{"kind","axone_dependency_invalid_scope_check"},
        {"empty_rejected",true},{"non_axon_rejected",true},{"duplicate_rejected",true},{"model_calculated",false}}).toJson());
}
TEST_F(AxoneDependencyCheck, DiscoversExactlyOneReceiver){Scale(1);}
TEST_F(AxoneDependencyCheck, DiscoversExactlyTwoReceivers){Scale(2);}
TEST_F(AxoneDependencyCheck, DiscoversExactlyFourReceivers){Scale(4);}
TEST_F(AxoneDependencyCheck, DiscoversExactlyEightReceivers){Scale(8);}
TEST_F(AxoneDependencyCheck, DiscoversExactlySixteenReceivers){Scale(16);}

class AxoneArborArchiveCheck:public AxoneDependencyCheck {
protected:
    AxoneArborBindings Arbor(unsigned count){
        AxoneArborBindings b;b.network=model;b.dataset=dataset;b.tree=tree;b.receivers.push_back({"r1",receiver,bindings.paths});
        for(unsigned i=2;i<=count;++i)b.receivers.push_back({"r"+std::to_string(i),AddReceiver("Receiver"+std::to_string(i)),bindings.paths});
        InitDependencies();return b;
    }
    void ColdArbor(AxoneArborBindings& b){
        b.receivers.clear();b.network=0;b.dataset=0;b.tree=0;bindings.paths.clear();bindings.network=0;bindings.dataset=0;bindings.tree=0;bindings.receiver=0;
        receiver=0;source=0;tree=0;dataset=0;model->BreakLinks();environment->DestroyModel();model=0;
        Need(environment->CreateModel("NModel"),"arbor_new_model");model=dynamic_pointer_cast<UNet>(environment->GetModel());
        Need(bool(model),"arbor_new_network");model->SetGlobalTimeStep(2000);environment->GetTime().SetTime(0);
    }
    void TraceHeader(const AxoneArborBindings& b,std::ostream& csv){
        csv<<"tick,time,source,first,last";
        for(const auto& item:b.receivers)csv<<','<<item.id<<"_soma1,"<<item.id<<"_soma2,"<<item.id<<"_decision,"<<item.id<<"_output";
        csv<<'\n';
    }
    void TraceRow(const AxoneArborBindings& b,unsigned tick,std::ostream& csv){
        auto generator=b.dataset->GetComponentL<NPulseGeneratorTransit>("Generator1",true);Need(bool(generator),"arbor_trace_source");
        const auto scalar=[](const MDMatrix<double>& value){Need(value.GetSize()==1 && std::isfinite(value(0,0)),"arbor_trace_scalar");return value(0,0);};
        csv<<tick<<','<<b.network->GetEnvironment()->GetTime().GetDoubleTime()<<','<<scalar(generator->Output.GetData())
                <<','<<scalar(b.tree->GetPortComponent("first")->Output.GetData())<<','<<scalar(b.tree->GetPortComponent("last")->Output.GetData());
        for(const auto& item:b.receivers){
            for(int index=1;index<=2;++index){auto soma=item.receiver->GetComponentL<NPulseMembrane>("Soma"+std::to_string(index),true);
                Need(bool(soma),"arbor_trace_soma");csv<<','<<scalar(soma->SumPotential.GetData());}
            auto zone=item.receiver->GetComponentL<NPulseLTZoneCommon>("LTZone",true);Need(bool(zone),"arbor_trace_decision");
            const double decision=zone->GetNeuralPotential();Need(std::isfinite(decision),"arbor_trace_nonfinite_decision");
            csv<<','<<decision<<','<<scalar(item.receiver->Output.GetData());
        }
        csv<<'\n';
    }
    std::string Trace(const AxoneArborBindings& b,const std::string& name,bool reset=true){
        const auto env=b.network->GetEnvironment();
        if(reset){env->GetTime().SetTime(0);b.network->Reset();}
        const auto marker=b.network->OperationFailureSequence();
        std::ostringstream csv;csv.imbue(std::locale::classic());csv<<std::setprecision(17);TraceHeader(b,csv);
        for(unsigned tick=0;tick<=600;++tick){
            b.network->Calculate();Need(!b.network->HasOperationFailureSince(marker),"arbor_trace_native_failure");
            TraceRow(b,tick,csv);env->IncreaseModelTimeByStep();
        }
        Save(name+".csv",QByteArray::fromStdString(csv.str()));return csv.str();
    }
    void Roundtrip(unsigned count,bool heterogeneous=false,bool primaryOutput=false){
        auto b=Arbor(count);
        if(heterogeneous){
            auto delay=tree->GetComponentL<NAxoneDelay>("First.Delay1",true);Need(bool(delay),"arbor_overlay_delay");delay->DelayTime=.007;
            auto synapse=b.receivers.back().receiver->GetComponentL<NPulseSynapseCommon>("Dendrite1_1.ExcSynapse1",true);
            Need(bool(synapse),"arbor_overlay_synapse");synapse->Resistance=43e6;InitDependencies();
        }
        if(primaryOutput){
            const auto path=b.receivers.back().receiver->GetName()+".Dendrite2_1.ExcSynapse1";
            Need(model->BreakLink("Axon.Last","Output",path,"Input"),"arbor_primary_disconnect");
            Need(model->CreateLink("Axon","Output",path,"Input"),"arbor_primary_connect");InitDependencies();
        }
        const auto archive=NmsdkTools::ExportAxoneArborArchive(b,QJsonObject{{"run_id","arbor_archive_engineering"}});
        Save("archive.json",QJsonDocument(archive).toJson());const auto original=Trace(b,"before_import");ColdArbor(b);
        b=NmsdkTools::ImportAxoneArborArchive(archive,*model);ASSERT_EQ(b.receivers.size(),count);
        const auto replay=Trace(b,"after_import");EXPECT_EQ(original,replay);
        EXPECT_FALSE(archive["training_attested"].toBool());EXPECT_FALSE(archive["classifier_attested"].toBool());EXPECT_FALSE(archive["dynamic_checkpoint"].toBool());
        Save("roundtrip.json",QJsonDocument(QJsonObject{{"kind","axone_arbor_archive_roundtrip"},{"receivers",int(count)},
            {"samples_per_window",601},{"bytewise_equal",original==replay},{"heterogeneous_overlay",heterogeneous},
            {"primary_tree_output_used",primaryOutput},{"new_training",false},{"dynamic_checkpoint",false}}).toJson());
    }
};
TEST_F(AxoneArborArchiveCheck, RoundtripsOneReceiver){Roundtrip(1);}
TEST_F(AxoneArborArchiveCheck, RoundtripsTwoReceivers){Roundtrip(2);}
TEST_F(AxoneArborArchiveCheck, RoundtripsFourReceivers){Roundtrip(4);}
TEST_F(AxoneArborArchiveCheck, RoundtripsEightReceivers){Roundtrip(8);}
TEST_F(AxoneArborArchiveCheck, RoundtripsSixteenReceivers){Roundtrip(16);}
TEST_F(AxoneArborArchiveCheck, PreservesIndividualDelayAndReceiverResistance){Roundtrip(2,true);}
TEST_F(AxoneArborArchiveCheck, PreservesPrimaryTreeOutputInsteadOfRewiringItToAnAlias){Roundtrip(2,false,true);}
TEST_F(AxoneArborArchiveCheck, ExportLeavesEveryLiveRootAndTheClockUnchanged){
    const auto b=Arbor(2);const auto before=NmsdkTools::IdentifyModel(model.Get());const auto life=model->ObserveLifecycle();
    const auto clock=environment->GetTime().GetTime();const auto first=tree->GetComponentL<NAxoneDelay>("First.Delay1",true);ASSERT_TRUE(first);
    const auto firstUse=first->ObserveIdentity();const auto archive=NmsdkTools::ExportAxoneArborArchive(b);
    EXPECT_EQ(NmsdkTools::IdentifyModel(model.Get()),before);EXPECT_TRUE(life.IsCurrent());EXPECT_TRUE(firstUse.IsCurrent());
    EXPECT_EQ(environment->GetTime().GetTime(),clock);EXPECT_EQ(tree->GetOwner(),model);EXPECT_EQ(b.receivers.back().receiver->GetOwner(),model);
    Save("archive.json",QJsonDocument(archive).toJson());Save("unchanged.json",QJsonDocument(QJsonObject{{"kind","axone_arbor_export_unchanged"},
        {"model_identity_unchanged",true},{"clock_unchanged",true},{"native_identity_unchanged",true}}).toJson());
}
TEST_F(AxoneArborArchiveCheck, SingleReceiverPhysicalSnapshotAgreesWithTheExistingArchive){
    auto b=Arbor(1);const auto old=NmsdkTools::ExportAxoneNetworkArchive(bindings);const auto all=NmsdkTools::ExportAxoneArborArchive(b);
    EXPECT_EQ(old["graph"].toObject()["identity"],all["graph"].toObject()["identity"]);
    EXPECT_EQ(old["image_definitions_sha256"],all["image_definitions_sha256"]);
    Save("legacy.json",QJsonDocument(old).toJson());Save("arbor.json",QJsonDocument(all).toJson());
}
TEST_F(AxoneArborArchiveCheck, CannotOmitAnotherReceiverFromTheWholeRoot){
    auto b=Arbor(2);b.receivers.pop_back();EXPECT_THROW(NmsdkTools::ExportAxoneArborArchive(b),std::exception);
    Save("rejection.json",QJsonDocument(QJsonObject{{"kind","axone_arbor_invalid_export"},{"omitted_receiver_rejected",true}}).toJson());
}
TEST_F(AxoneArborArchiveCheck, RequiresAnExplicitSourceResetAndNeverPerformsItForTheCaller){
    const auto b=Arbor(2);for(unsigned tick=0;tick<=20;++tick){model->Calculate();environment->IncreaseModelTimeByStep();}
    const auto time=environment->GetTime().GetTime();
    const auto before=NmsdkTools::IdentifyModel(model.Get());EXPECT_THROW(NmsdkTools::ExportAxoneArborArchive(b),std::exception);
    EXPECT_EQ(environment->GetTime().GetTime(),time);EXPECT_EQ(NmsdkTools::IdentifyModel(model.Get()),before);
    Save("rejection.json",QJsonDocument(QJsonObject{{"kind","axone_arbor_invalid_export"},{"active_source_rejected",true},{"caller_model_not_reset",true}}).toJson());
}
TEST_F(AxoneArborArchiveCheck, ImportRejectsALiveOwnerBeforeChangingItsPhysics){
    const auto b=Arbor(2);const auto archive=NmsdkTools::ExportAxoneArborArchive(b);const auto before=NmsdkTools::IdentifyModel(model.Get());
    const auto clock=environment->GetTime().GetTime();EXPECT_THROW(NmsdkTools::ImportAxoneArborArchive(archive,*model),std::exception);
    EXPECT_EQ(NmsdkTools::IdentifyModel(model.Get()),before);EXPECT_EQ(environment->GetTime().GetTime(),clock);
    Save("rejection.json",QJsonDocument(QJsonObject{{"kind","axone_arbor_invalid_import"},{"live_owner_rejected",true},{"model_unchanged",true}}).toJson());
}
TEST_F(AxoneArborArchiveCheck, RejectsAttestationsAndUnknownSchemaFieldsBeforeLoading){
    auto b=Arbor(1);const auto archive=NmsdkTools::ExportAxoneArborArchive(b);ColdArbor(b);
    for(const auto* field:{"training_attested","classifier_attested","dynamic_checkpoint","unexpected_field"}){
        auto invalid=archive;invalid[field]=true;invalid.remove("sha256");invalid["sha256"]=NmsdkTools::CanonicalModelDataSha256(invalid);
        EXPECT_THROW(NmsdkTools::ImportAxoneArborArchive(invalid,*model),std::exception);EXPECT_EQ(model->GetNumComponents(),0);
    }
    Save("rejection.json",QJsonDocument(QJsonObject{{"kind","axone_arbor_invalid_import"},{"four_invalid_headers_rejected",true},
        {"new_owner_stayed_empty",true}}).toJson());
}

class AxoneArborSandboxCheck:public AxoneArborArchiveCheck {
protected:
    std::string CandidateTrace(AxoneArborSandbox& sandbox){
        sandbox.BeginWindow(601);std::ostringstream csv;csv.imbue(std::locale::classic());csv<<std::setprecision(17);
        TraceHeader(sandbox.Bindings(),csv);
        for(unsigned tick=0;tick<=600;++tick){sandbox.Calculate();TraceRow(sandbox.Bindings(),tick,csv);sandbox.AdvanceTime();}
        const auto result=sandbox.FinishWindow();Need(result["complete"].toBool(),"sandbox_fixture_complete_window_required");
        Save("sandbox-window.json",QJsonDocument(result).toJson());Save("sandbox-trace.csv",QByteArray::fromStdString(csv.str()));return csv.str();
    }
    void Replay(unsigned count){
        const auto b=Arbor(count);const auto expected=Trace(b,"working_reference");Reset();
        const auto archive=NmsdkTools::ExportAxoneArborArchive(b);AxoneArborSandbox sandbox;sandbox.Load(archive,b);
        ASSERT_TRUE(sandbox.Loaded());EXPECT_NE(sandbox.Bindings().network,b.network);
        EXPECT_NE(sandbox.Bindings().network->GetEnvironment(),environment);
        EXPECT_EQ(environment->GetModel(),b.network);EXPECT_EQ(environment->GetTime().GetTime(),ULongTime(0));
        const auto candidate=CandidateTrace(sandbox);EXPECT_EQ(candidate,expected);EXPECT_TRUE(sandbox.WorkingUnchanged());
        // Preserve the live reset state while the private model advances. A
        // subsequent WITHOUT-reset replay also detects shared hidden dynamics.
        const auto liveAfter=Trace(b,"working_without_another_reset",false);EXPECT_EQ(liveAfter,expected);
        const auto time=environment->GetTime().GetTime();auto privateUse=sandbox.Bindings().network->ObserveIdentity();
        ASSERT_TRUE(sandbox.Clear());EXPECT_FALSE(privateUse.IsCurrent());EXPECT_EQ(environment->GetModel(),b.network);
        EXPECT_EQ(environment->GetTime().GetTime(),time);
        Save("sandbox-replay.json",QJsonDocument(QJsonObject{{"kind","axone_arbor_sandbox_replay"},{"receivers",int(count)},
            {"samples_per_window",601},{"private_trace_equal",candidate==expected},{"live_without_reset_trace_equal",liveAfter==expected},
            {"private_clock_distinct",true},{"working_root_retained",true},{"training_performed",false}}).toJson());
    }
};
TEST_F(AxoneArborSandboxCheck, ReplaysOneReceiverWithoutMovingTheWorkingClock){Replay(1);}
TEST_F(AxoneArborSandboxCheck, ReplaysTwoReceiversWithoutMovingTheWorkingClock){Replay(2);}
TEST_F(AxoneArborSandboxCheck, ReplaysFourReceiversWithoutMovingTheWorkingClock){Replay(4);}
TEST_F(AxoneArborSandboxCheck, ReplaysEightReceiversWithoutMovingTheWorkingClock){Replay(8);}
TEST_F(AxoneArborSandboxCheck, ReplaysSixteenReceiversWithoutMovingTheWorkingClock){Replay(16);}
TEST_F(AxoneArborSandboxCheck, CandidateDelayChangesDoNotModifyTheWorkingAxon){
    const auto b=Arbor(2);const auto archive=NmsdkTools::ExportAxoneArborArchive(b);AxoneArborSandbox sandbox;sandbox.Load(archive,b);
    auto privateDelay=sandbox.Bindings().tree->GetComponentL<NAxoneDelay>("First.Delay1",true);
    auto liveDelay=tree->GetComponentL<NAxoneDelay>("First.Delay1",true);ASSERT_TRUE(privateDelay);ASSERT_TRUE(liveDelay);
    const auto original=liveDelay->DelayTime.GetData();privateDelay->DelayTime=.007;privateDelay->Build();privateDelay->Init();privateDelay->Reset();
    EXPECT_EQ(liveDelay->DelayTime.GetData(),original);EXPECT_NE(privateDelay,liveDelay);EXPECT_TRUE(sandbox.WorkingUnchanged());
    CandidateTrace(sandbox);EXPECT_EQ(liveDelay->DelayTime.GetData(),original);EXPECT_TRUE(sandbox.WorkingUnchanged());
}
TEST_F(AxoneArborSandboxCheck, StaleArchiveCannotBecomeACandidateOfDifferentWorkingPhysics){
    const auto b=Arbor(1);const auto archive=NmsdkTools::ExportAxoneArborArchive(b);
    auto delay=tree->GetComponentL<NAxoneDelay>("First.Delay1",true);ASSERT_TRUE(delay);delay->DelayTime=.007;delay->Build();delay->Init();Reset();
    const auto before=NmsdkTools::IdentifyModel(model.Get());AxoneArborSandbox sandbox;
    EXPECT_THROW(sandbox.Load(archive,b),std::invalid_argument);EXPECT_FALSE(sandbox.Loaded());EXPECT_EQ(NmsdkTools::IdentifyModel(model.Get()),before);
    Save("rejection.json",QJsonDocument(QJsonObject{{"kind","axone_arbor_sandbox_invalid"},{"stale_archive_rejected",true},{"working_unchanged",true}}).toJson());
}
TEST_F(AxoneArborSandboxCheck, ReloadRequiresClearAndInvalidatesOnlyTheOldPrivateIdentity){
    const auto b=Arbor(1);const auto archive=NmsdkTools::ExportAxoneArborArchive(b);AxoneArborSandbox sandbox;sandbox.Load(archive,b);
    const auto use=sandbox.Bindings().network->ObserveIdentity();EXPECT_THROW(sandbox.Load(archive,b),std::invalid_argument);
    EXPECT_TRUE(use.IsCurrent());EXPECT_TRUE(sandbox.WorkingUnchanged());ASSERT_TRUE(sandbox.Clear());EXPECT_FALSE(use.IsCurrent());
    EXPECT_NO_THROW(sandbox.Load(archive,b));EXPECT_TRUE(sandbox.WorkingUnchanged());
    Save("lifetime.json",QJsonDocument(QJsonObject{{"kind","axone_arbor_sandbox_lifetime"},{"explicit_clear_required",true},
        {"old_private_identity_revoked",true},{"working_unchanged",true}}).toJson());
}
TEST_F(AxoneArborSandboxCheck, EnforcesSampleBudgetAndCalculateAdvanceOrder){
    const auto b=Arbor(1);AxoneArborSandbox sandbox;sandbox.Load(NmsdkTools::ExportAxoneArborArchive(b),b);sandbox.BeginWindow(3);
    EXPECT_THROW(sandbox.AdvanceTime(),std::invalid_argument);
    sandbox.Calculate();
    EXPECT_THROW(sandbox.Calculate(),std::invalid_argument);
    sandbox.AdvanceTime();for(int i=1;i<3;++i){sandbox.Calculate();sandbox.AdvanceTime();}
    EXPECT_THROW(sandbox.Calculate(),std::invalid_argument);const auto result=sandbox.FinishWindow();EXPECT_TRUE(result["complete"].toBool());
    EXPECT_EQ(result["samples"].toInt(),3);EXPECT_FALSE(result["classification_attested"].toBool());Save("budget.json",QJsonDocument(result).toJson());
}
TEST_F(AxoneArborSandboxCheck, PartialWindowsRemainIncomplete){
    const auto b=Arbor(1);AxoneArborSandbox sandbox;sandbox.Load(NmsdkTools::ExportAxoneArborArchive(b),b);sandbox.BeginWindow(10);
    sandbox.Calculate();sandbox.AdvanceTime();const auto result=sandbox.FinishWindow();EXPECT_FALSE(result["complete"].toBool());
    EXPECT_EQ(result["samples"].toInt(),1);EXPECT_TRUE(result["working_context_unchanged"].toBool());Save("partial.json",QJsonDocument(result).toJson());
    EXPECT_THROW(sandbox.FinishWindow(),std::invalid_argument);
}
TEST_F(AxoneArborSandboxCheck, RejectsASourceRepeatInsideTheDeclaredWindowBeforeReset){
    const auto b=Arbor(1);dataset->Delay=.2;InitDependencies();
    AxoneArborSandbox sandbox;sandbox.Load(NmsdkTools::ExportAxoneArborArchive(b),b);
    const auto privateRoot=sandbox.Bindings().network;const auto use=privateRoot->ObserveLifecycle();const auto time=privateRoot->GetEnvironment()->GetTime().GetTime();
    EXPECT_THROW(sandbox.BeginWindow(601),std::invalid_argument);
    EXPECT_TRUE(use.IsCurrent());EXPECT_EQ(privateRoot->GetEnvironment()->GetTime().GetTime(),time);EXPECT_TRUE(sandbox.WorkingUnchanged());
    Save("rejection.json",QJsonDocument(QJsonObject{{"kind","axone_arbor_sandbox_invalid"},{"repeat_inside_window_rejected",true},
        {"no_private_reset_on_rejection",true},{"working_unchanged",true}}).toJson());
}
TEST_F(AxoneArborSandboxCheck, ChangedWorkingModelInvalidatesTheCandidateBeforeItsNextWindow){
    const auto b=Arbor(1);AxoneArborSandbox sandbox;sandbox.Load(NmsdkTools::ExportAxoneArborArchive(b),b);
    auto zone=receiver->GetComponentL<NPulseLTZoneCommon>("LTZone",true);ASSERT_TRUE(zone);zone->Threshold=2.;
    EXPECT_FALSE(sandbox.WorkingUnchanged());const auto use=sandbox.Bindings().network->ObserveLifecycle();
    EXPECT_THROW(sandbox.BeginWindow(601),std::invalid_argument);EXPECT_TRUE(use.IsCurrent());
    Save("rejection.json",QJsonDocument(QJsonObject{{"kind","axone_arbor_sandbox_invalid"},{"working_change_detected",true},
        {"private_window_not_started",true}}).toJson());
}

class AxoneArborReadoutCheck:public AxoneArborArchiveCheck {
protected:
    std::string lastJointCsv;
    QJsonArray PulseJson(const std::vector<AxonePulseEvent>& events){
        QJsonArray out;for(const auto& event:events)out.append(QJsonObject{{"onset_tick",int(event.onsetTick)},
            {"end_tick",int(event.endTick)},{"peak",event.peak},{"right_censored",event.rightCensored}});return out;
    }
    void JointHeader(const AxoneArborBindings& b,std::ostream& out){
        out<<"tick,time,source";for(const auto& item:b.receivers){
            for(unsigned i=0;i<item.paths.size();++i)out<<','<<item.id<<"_terminal"<<i;
            for(unsigned i=0;i<item.paths.size();++i)out<<','<<item.id<<"_soma"<<i;
            out<<','<<item.id<<"_decision,"<<item.id<<"_output";}out<<'\n';
    }
    void JointRow(const AxoneArborSample& sample,std::ostream& out){
        out<<sample.tick<<','<<sample.time<<','<<sample.source;for(const auto& item:sample.receivers){
            for(const auto value:item.terminals)out<<','<<value;for(const auto value:item.somas)out<<','<<value;
            out<<','<<item.decisionPotential<<','<<item.neuronOutput;}out<<'\n';
    }
    AxoneArborReadoutRequest JointRequest(const AxoneArborBindings& b,const std::string& id){
        AxoneArborReadoutRequest q;q.runId="joint_arbor_readout";q.trialId=id;q.sourceIsi={.01,.08};q.expectedSourceTicks={20,180};q.endTick=600;
        q.expectedTreeSha256=NmsdkTools::IdentifyModel(b.tree.Get(),{{&source->Output,"source"}})["sha256"].toString().toStdString();
        const auto descriptions=NmsdkTools::InspectAxoneArborBindings(b)["receivers"].toArray();
        for(std::size_t i=0;i<b.receivers.size();++i){const auto& item=b.receivers[i];NmsdkTools::ModelBoundarySources ports;
            const auto paths=descriptions[int(i)].toObject()["paths"].toArray();
            for(std::size_t p=0;p<item.paths.size();++p){const auto& path=item.paths[p];
                const UIProperty* property=paths[int(p)].toObject()["source_endpoint"].toString()=="tree_output"?
                    static_cast<const UIProperty*>(&b.tree->Output):static_cast<const UIProperty*>(&b.tree->GetPortComponent(path.port)->Output);
                ports[property]=QString::fromStdString(path.id);}
            q.expectedReceiverSha256.push_back(NmsdkTools::IdentifyModel(item.receiver.Get(),ports)["sha256"].toString().toStdString());}
        return q;
    }
    void ReportJoint(const AxoneArborReadoutResult& result,const std::string& id){
        QJsonArray recipients,reasons;for(const auto& item:result.receivers){QJsonArray terminals;
            for(const auto& events:item.terminalEvents)terminals.append(PulseJson(events));
            recipients.append(QJsonObject{{"id",QString::fromStdString(item.id)},{"model_before",item.modelBefore},{"model_after",item.modelAfter},
                {"terminal_events",terminals},{"neuron_events",PulseJson(item.neuronEvents)}});}
        for(const auto& reason:result.reasons)reasons.append(QString::fromStdString(reason));
        Save(id+".json",QJsonDocument(QJsonObject{{"kind","axone_arbor_readout_check"},{"schema_version",1},{"capture_complete",result.captureComplete},
            {"samples",int(result.samples)},{"bindings",result.bindings},{"stimulus",result.stimulus},{"tree_before",result.treeBefore},{"tree_after",result.treeAfter},
            {"source_events",PulseJson(result.sourceEvents)},{"receivers",recipients},{"reasons",reasons},{"training_performed",false},{"classification_attested",false}}).toJson());
    }
    AxoneArborReadoutResult RunJoint(const AxoneArborBindings& b,AxoneArborReadoutRequest q,const std::string& id,
            const std::function<void()>& afterBegin={},bool badClock=false,bool badSink=false){
        Reset();std::ostringstream csv;csv.imbue(std::locale::classic());csv<<std::setprecision(17);JointHeader(b,csv);
        q.onSample=[&](const AxoneArborSample& sample){if(badSink)throw std::runtime_error("joint_fixture_sink_failure");JointRow(sample,csv);};
        AxoneArborReadout readout;readout.Begin(b,q);if(afterBegin)afterBegin();
        for(unsigned tick=0;tick<=q.endTick;++tick){
            b.network->Calculate();if(!readout.Observe())break;environment->IncreaseModelTimeByStep();
            if(badClock && tick==0)environment->IncreaseModelTimeByStep();
        }
        auto result=readout.Finish();lastJointCsv=csv.str();Save(id+".csv",QByteArray::fromStdString(lastJointCsv));ReportJoint(result,id);return result;
    }
    std::string DirectJoint(const AxoneArborBindings& b,const std::string& name="direct"){
        Reset();std::ostringstream csv;csv.imbue(std::locale::classic());csv<<std::setprecision(17);JointHeader(b,csv);
        const auto scalar=[](const MDMatrix<double>& value){Need(value.GetSize()==1 && std::isfinite(value(0,0)),"joint_direct_scalar");return value(0,0);};
        for(unsigned tick=0;tick<=600;++tick){model->Calculate();AxoneArborSample sample;sample.tick=tick;
            sample.time=environment->GetTime().GetDoubleTime();sample.source=scalar(source->Output.GetData());
            for(const auto& item:b.receivers){AxoneArborReceiverSample value;value.id=item.id;
                for(const auto& path:item.paths){value.terminals.push_back(scalar(b.tree->GetPortComponent(path.port)->Output.GetData()));
                    value.somas.push_back(scalar(item.receiver->GetComponentL<NPulseMembrane>(path.somaPath,true)->SumPotential.GetData()));}
                value.decisionPotential=item.receiver->GetComponentL<NPulseLTZoneCommon>("LTZone",true)->GetNeuralPotential();
                value.neuronOutput=scalar(item.receiver->Output.GetData());sample.receivers.push_back(std::move(value));}
            JointRow(sample,csv);environment->IncreaseModelTimeByStep();
        }
        Save(name+".csv",QByteArray::fromStdString(csv.str()));return csv.str();
    }
    void JointScale(unsigned count){
        const auto b=Arbor(count);const auto direct=DirectJoint(b);Reset();const auto result=RunJoint(b,JointRequest(b,"full"),"full");
        ASSERT_TRUE(result.captureComplete);EXPECT_EQ(result.samples,601u);EXPECT_EQ(result.receivers.size(),count);EXPECT_EQ(lastJointCsv,direct);
        ASSERT_EQ(result.sourceEvents.size(),2u);EXPECT_EQ(result.sourceEvents[0].onsetTick,20u);EXPECT_EQ(result.sourceEvents[1].onsetTick,180u);
        for(const auto& item:result.receivers)EXPECT_EQ(item.modelBefore,item.modelAfter);
    }
};
TEST_F(AxoneArborReadoutCheck, CapturesOneReceiverInOneSharedWindow){JointScale(1);}
TEST_F(AxoneArborReadoutCheck, CapturesTwoReceiversInOneSharedWindow){JointScale(2);}
TEST_F(AxoneArborReadoutCheck, CapturesFourReceiversInOneSharedWindow){JointScale(4);}
TEST_F(AxoneArborReadoutCheck, CapturesEightReceiversInOneSharedWindow){JointScale(8);}
TEST_F(AxoneArborReadoutCheck, CapturesSixteenReceiversInOneSharedWindow){JointScale(16);}
TEST_F(AxoneArborReadoutCheck, PreservesTheActualPrimaryTreeOutputBoundary){
    const auto b=Arbor(2);
    for(const auto& item:b.receivers){const auto path=item.receiver->GetName()+".Dendrite2_1.ExcSynapse1";
        ASSERT_TRUE(model->BreakLink("Axon.Last","Output",path,"Input"));
        ASSERT_TRUE(model->CreateLink("Axon","Output",path,"Input"));}
    InitDependencies();const auto result=RunJoint(b,JointRequest(b,"tree_output"),"tree_output");ASSERT_TRUE(result.captureComplete);
    const auto recipients=result.bindings["receivers"].toArray();for(const auto& value:recipients)
        EXPECT_EQ(value.toObject()["paths"].toArray()[1].toObject()["source_endpoint"].toString(),"tree_output");
}
TEST_F(AxoneArborReadoutCheck, SingleReceiverMatchesTheExistingPassiveReadout){
    const auto b=Arbor(1);auto q=JointRequest(b,"joint");const auto result=RunJoint(b,q,"joint");ASSERT_TRUE(result.captureComplete);const auto joint=lastJointCsv;
    Reset();std::ostringstream csv;csv.imbue(std::locale::classic());csv<<std::setprecision(17);JointHeader(b,csv);
    AxoneNativeReadoutRequest old;old.runId="old_single";old.trialId="same_window";old.sourceIsi=q.sourceIsi;old.endTick=q.endTick;
    old.expectedTreeSha256=q.expectedTreeSha256;old.expectedReceiverSha256=q.expectedReceiverSha256[0];
    old.onSample=[&](const AxoneNativeSample& sample){AxoneArborSample value;value.tick=sample.tick;value.time=sample.time;value.source=sample.source;
        value.receivers.push_back({"r1",sample.terminals,sample.somas,sample.decisionPotential,sample.neuronOutput});JointRow(value,csv);};
    AxoneNativeReadout single;single.Begin(bindings,old);for(unsigned tick=0;tick<=600;++tick){model->Calculate();ASSERT_TRUE(single.Observe());environment->IncreaseModelTimeByStep();}
    const auto legacy=single.Finish();ASSERT_TRUE(legacy.captureComplete);EXPECT_EQ(joint,csv.str());
    EXPECT_EQ(PulseJson(result.sourceEvents),PulseJson(legacy.sourceEvents));Save("legacy.csv",QByteArray::fromStdString(csv.str()));
}
class AxoneArborBindingCheck:public AxoneArborReadoutCheck {};
TEST_F(AxoneArborBindingCheck, PreservesEveryObjectParameterAndClockWithoutResetOrCalculation){
    const auto identity=NmsdkTools::IdentifyModel(model.Get());const auto life=model->ObserveLifecycle();
    const auto sourceLife=source->ObserveLifecycle();const auto time=environment->GetTime().GetTime();
    const auto b=NmsdkTools::BindSingleReceiverAxoneArbor(bindings,"trained_receiver");
    ASSERT_EQ(b.receivers.size(),1u);EXPECT_EQ(b.network,model);EXPECT_EQ(b.dataset,dataset);EXPECT_EQ(b.tree,tree);
    EXPECT_EQ(b.receivers[0].receiver,receiver);EXPECT_EQ(b.receivers[0].id,"trained_receiver");
    EXPECT_EQ(NmsdkTools::IdentifyModel(model.Get()),identity);EXPECT_EQ(environment->GetTime().GetTime(),time);
    EXPECT_TRUE(life.IsCurrent());EXPECT_TRUE(sourceLife.IsCurrent());
}
TEST_F(AxoneArborBindingCheck, KeepsTheExistingArchiveGraphAndImageClosure){
    const auto old=NmsdkTools::ExportAxoneNetworkArchive(bindings);
    const auto b=NmsdkTools::BindSingleReceiverAxoneArbor(bindings,"trained_receiver");
    const auto joint=NmsdkTools::ExportAxoneArborArchive(b);
    EXPECT_EQ(old["graph"],joint["graph"]);EXPECT_EQ(old["class_definitions"],joint["class_definitions"]);
    EXPECT_EQ(old["image_definitions_sha256"],joint["image_definitions_sha256"]);
    EXPECT_FALSE(joint["training_attested"].toBool());EXPECT_FALSE(joint["classifier_attested"].toBool());
}
TEST_F(AxoneArborBindingCheck, RejectsAnEmptyObservationIdentifierWithoutMutation){
    const auto before=NmsdkTools::IdentifyModel(model.Get());
    EXPECT_THROW(NmsdkTools::BindSingleReceiverAxoneArbor(bindings,""),std::exception);
    EXPECT_EQ(NmsdkTools::IdentifyModel(model.Get()),before);
}
TEST_F(AxoneArborBindingCheck, CannotHideAnAdditionalPhysicalReceiver){
    Arbor(2);const auto before=NmsdkTools::IdentifyModel(model.Get());
    EXPECT_THROW(NmsdkTools::BindSingleReceiverAxoneArbor(bindings,"trained_receiver"),std::exception);
    EXPECT_EQ(NmsdkTools::IdentifyModel(model.Get()),before);
}
TEST_F(AxoneArborBindingCheck, RejectsADuplicateReceivingPathInsteadOfRepairingIt){
    auto invalid=bindings;invalid.paths[1]=invalid.paths[0];const auto before=NmsdkTools::IdentifyModel(model.Get());
    EXPECT_THROW(NmsdkTools::BindSingleReceiverAxoneArbor(invalid,"trained_receiver"),std::exception);
    EXPECT_EQ(NmsdkTools::IdentifyModel(model.Get()),before);
}
TEST_F(AxoneArborBindingCheck, RequiresAnExplicitResetAndLeavesTheRunningPacketAlone){
    model->Calculate();environment->IncreaseModelTimeByStep();const auto time=environment->GetTime().GetTime();
    const auto before=NmsdkTools::IdentifyModel(model.Get());const auto life=source->ObserveLifecycle();
    EXPECT_THROW(NmsdkTools::BindSingleReceiverAxoneArbor(bindings,"trained_receiver"),std::exception);
    EXPECT_EQ(environment->GetTime().GetTime(),time);EXPECT_EQ(NmsdkTools::IdentifyModel(model.Get()),before);EXPECT_TRUE(life.IsCurrent());
}
TEST_F(AxoneArborBindingCheck, PreservesTheDeclaredPrimaryTreeOutputBoundary){
    const auto path="Neuron.Dendrite2_1.ExcSynapse1";
    ASSERT_TRUE(model->BreakLink("Axon.Last","Output",path,"Input"));
    ASSERT_TRUE(model->CreateLink("Axon","Output",path,"Input"));InitDependencies();
    const auto b=NmsdkTools::BindSingleReceiverAxoneArbor(bindings,"trained_receiver");
    const auto description=NmsdkTools::InspectAxoneArborBindings(b);
    EXPECT_EQ(description["receivers"].toArray()[0].toObject()["paths"].toArray()[1].toObject()["source_endpoint"],QJsonValue("tree_output"));
}
TEST_F(AxoneArborBindingCheck, KeepsTheWholeSingleReceiverWaveformInTheJointReadout){
    const auto b=NmsdkTools::BindSingleReceiverAxoneArbor(bindings,"r1");
    const auto direct=DirectJoint(b);Reset();const auto result=RunJoint(b,JointRequest(b,"promoted"),"promoted");
    ASSERT_TRUE(result.captureComplete);EXPECT_EQ(lastJointCsv,direct);EXPECT_EQ(result.samples,601u);
}

TEST_F(AxoneArborReadoutCheck, DetectsChangesInAnotherReceiversFrozenPhysics){
    const auto b=Arbor(2);const auto result=RunJoint(b,JointRequest(b,"receiver_change"),"receiver_change",[&]{
        b.receivers.back().receiver->GetComponentL<NPulseLTZoneCommon>("LTZone",true)->Threshold=2.;});EXPECT_FALSE(result.captureComplete);
}
TEST_F(AxoneArborReadoutCheck, DetectsCommonAxonChangesDuringTheWindow){
    const auto b=Arbor(2);const auto result=RunJoint(b,JointRequest(b,"axon_change"),"axon_change",[&]{
        tree->GetComponentL<NAxoneDelay>("First.Delay1",true)->DelayTime=.007;});EXPECT_FALSE(result.captureComplete);
}
TEST_F(AxoneArborReadoutCheck, ChangedExpectedSourceTickDoesNotPromoteActualCoverage){
    const auto b=Arbor(2);auto q=JointRequest(b,"wrong_source_tick");q.expectedSourceTicks[1]=181;
    const auto result=RunJoint(b,q,"wrong_source_tick");EXPECT_FALSE(result.captureComplete);EXPECT_EQ(result.samples,601u);
}
TEST_F(AxoneArborReadoutCheck, RootResetRevokesTheWholeJointWindow){
    const auto b=Arbor(2);const auto result=RunJoint(b,JointRequest(b,"root_reset"),"root_reset",[&]{model->Reset();});EXPECT_FALSE(result.captureComplete);
}
TEST_F(AxoneArborReadoutCheck, MissingClockSampleCannotBecomeACompleteWindow){
    const auto b=Arbor(2);const auto result=RunJoint(b,JointRequest(b,"missing_clock"),"missing_clock",{},true);EXPECT_FALSE(result.captureComplete);
}
TEST_F(AxoneArborReadoutCheck, FailedRawSinkLeavesTheCaptureIncomplete){
    const auto b=Arbor(2);const auto result=RunJoint(b,JointRequest(b,"sink_failure"),"sink_failure",{},false,true);EXPECT_FALSE(result.captureComplete);
}
TEST_F(AxoneArborReadoutCheck, ScalarAndEventBudgetsAreValidatedBeforeArming){
    const auto b=Arbor(2);Reset();const auto time=environment->GetTime().GetTime();AxoneArborReadout readout;
    auto q=JointRequest(b,"bad_budget");q.maximumScalarSamples=1;EXPECT_THROW(readout.Begin(b,q),std::invalid_argument);
    q=JointRequest(b,"bad_events");q.maximumRecordedEvents=0;EXPECT_THROW(readout.Begin(b,q),std::invalid_argument);
    EXPECT_FALSE(readout.Running());EXPECT_EQ(environment->GetTime().GetTime(),time);
    Save("limits.json",QJsonDocument(QJsonObject{{"kind","axone_arbor_readout_invalid_limits"},{"invalid_scalar_budget_rejected",true},
        {"invalid_event_budget_rejected",true},{"model_calculated",false}}).toJson());
}
TEST_F(AxoneArborReadoutCheck, RecordedEventLimitIsEnforcedDuringActualSampling){
    const auto b=Arbor(2);auto q=JointRequest(b,"event_limit");q.maximumRecordedEvents=1;
    const auto result=RunJoint(b,q,"event_limit");EXPECT_FALSE(result.captureComplete);EXPECT_LT(result.samples,601u);
}
TEST_F(AxoneArborReadoutCheck, ANewUnlistedReceiverInvalidatesTheArmedRoot){
    const auto b=Arbor(2);const auto result=RunJoint(b,JointRequest(b,"extra_root"),"extra_root",[&]{AddReceiver("LateReceiver");InitDependencies();});
    EXPECT_FALSE(result.captureComplete);
}
TEST_F(AxoneArborReadoutCheck, OneUlpSourceParameterMutationIsNotHiddenByTheJointObserver){
    const auto b=Arbor(2);const auto result=RunJoint(b,JointRequest(b,"one_ulp_source"),"one_ulp_source",[&]{
        source->AvgInterval=std::nextafter(source->AvgInterval.GetData(),std::numeric_limits<double>::infinity());});EXPECT_FALSE(result.captureComplete);
}

class AxoneSharedDelayTransactionCheck:public AxoneArborReadoutCheck {
protected:
    std::map<std::string,std::unique_ptr<std::ostringstream>> transactionTraces;
    AxoneSharedDelayConfig TransactionConfig(const AxoneArborBindings& b){
        AxoneSharedDelayConfig q;q.runId="shared_delay_engineering";
        q.edits={{"First.Delay1",std::nextafter(.002,std::numeric_limits<double>::infinity())}};
        q.trials={{"target","calibration",{.01,.08},{20,180},600},{"foil","calibration",{.01,.04,.08},{20,100,260},600}};
        const auto target=NmsdkTools::CanonicalModelDataSha256(QJsonArray{.01,.08}).toStdString();
        for(const auto& item:b.receivers)q.criteria.push_back({item.id,target,{}});
        q.requireCorrectBaseline=false;q.requireAnyImprovement=false;
        q.onSample=[&,b](const std::string& phase,const std::string& trial,const AxoneArborSample& sample,const std::vector<NativeRecognitionTrialSample>& frames){
            EXPECT_EQ(frames.size(),b.receivers.size());const auto key=phase+"_"+trial;auto& stream=transactionTraces[key];
            if(!stream){stream=std::make_unique<std::ostringstream>();stream->imbue(std::locale::classic());*stream<<std::setprecision(17);JointHeader(b,*stream);}
            JointRow(sample,*stream);
        };
        q.onWindow=[&,b](const std::string& phase,const std::string& trial,const AxoneArborReadoutResult& physical,const std::vector<NativeRecognitionTrialObservation>& native){
            const auto key=phase+"_"+trial;const auto found=transactionTraces.find(key);
            if(found!=transactionTraces.end())Save(key+".csv",QByteArray::fromStdString(found->second->str()));ReportJoint(physical,key);
            for(std::size_t i=0;i<native.size();++i)Save(key+"_"+b.receivers[i].id+"_native.json",QJsonDocument(NativeRecognitionTrialJson(native[i])).toJson());
        };
        return q;
    }
    void TransactionReport(AxoneSharedDelayTransaction& tx){Save("transaction.json",QJsonDocument(tx.Report()).toJson());}
    void TransactionScale(unsigned count){
        const auto b=Arbor(count);Reset();const auto time=environment->GetTime().GetTime();
        const auto delay=tree->GetComponentL<NAxoneDelay>("First.Delay1",true);const auto identity=delay->ObserveIdentity();
        AxoneSharedDelayTransaction tx(model.Get());const auto q=TransactionConfig(b);ASSERT_TRUE(tx.Evaluate(b,q))<<QJsonDocument(tx.Report()).toJson().constData();
        ASSERT_TRUE(tx.ReadyToCommit());EXPECT_EQ(delay->DelayTime.GetData(),.002);EXPECT_EQ(environment->GetTime().GetTime(),time);
        const auto report=tx.Report();ASSERT_EQ(report["baseline"].toArray().size(),int(2*count));ASSERT_EQ(report["candidate"].toArray().size(),int(2*count));
        EXPECT_TRUE(report["no_previously_correct_trial_lost"].toBool());ASSERT_TRUE(tx.Commit());EXPECT_EQ(delay->DelayTime.GetData(),q.edits[0].delaySeconds);
        EXPECT_TRUE(identity.IsCurrent());EXPECT_EQ(environment->GetTime().GetTime(),time);EXPECT_FALSE(tx.Report()["live_replay_verified"].toBool());
        EXPECT_FALSE(tx.Report()["training_attested"].toBool());AxoneDelayAuthority next(model.Get());EXPECT_TRUE(next.TryAcquire({delay}));TransactionReport(tx);
    }
};
TEST_F(AxoneSharedDelayTransactionCheck, PreservesDiagnosticOutcomesForOneReceiver){TransactionScale(1);}
TEST_F(AxoneSharedDelayTransactionCheck, PreservesDiagnosticOutcomesForTwoReceivers){TransactionScale(2);}
TEST_F(AxoneSharedDelayTransactionCheck, PreservesDiagnosticOutcomesForFourReceivers){TransactionScale(4);}
TEST_F(AxoneSharedDelayTransactionCheck, PreservesDiagnosticOutcomesForEightReceivers){TransactionScale(8);}
TEST_F(AxoneSharedDelayTransactionCheck, PreservesDiagnosticOutcomesForSixteenReceivers){TransactionScale(16);}
TEST_F(AxoneSharedDelayTransactionCheck, BusyDelayRejectsBeforePrivateCalculation){
    const auto b=Arbor(2);Reset();const auto before=NmsdkTools::IdentifyModel(model.Get());const auto delay=tree->GetComponentL<NAxoneDelay>("First.Delay1",true);
    AxoneDelayAuthority other(model.Get());ASSERT_TRUE(other.TryAcquire({delay}));AxoneSharedDelayTransaction tx(model.Get());
    EXPECT_FALSE(tx.Evaluate(b,TransactionConfig(b)));EXPECT_TRUE(tx.Report()["windows"].toArray().isEmpty());EXPECT_EQ(NmsdkTools::IdentifyModel(model.Get()),before);TransactionReport(tx);
}
TEST_F(AxoneSharedDelayTransactionCheck, MissingReceiverCriterionRejectsBeforePrivateCalculation){
    const auto b=Arbor(2);Reset();auto q=TransactionConfig(b);q.criteria.pop_back();AxoneSharedDelayTransaction tx(model.Get());
    EXPECT_FALSE(tx.Evaluate(b,q));EXPECT_TRUE(tx.Report()["windows"].toArray().isEmpty());EXPECT_EQ(tree->GetComponentL<NAxoneDelay>("First.Delay1",true)->DelayTime.GetData(),.002);TransactionReport(tx);
}
TEST_F(AxoneSharedDelayTransactionCheck, IndependentTestCannotSelectTheSharedEdit){
    const auto b=Arbor(2);Reset();auto q=TransactionConfig(b);q.trials[1].split="test";AxoneSharedDelayTransaction tx(model.Get());
    EXPECT_FALSE(tx.Evaluate(b,q));EXPECT_TRUE(tx.Report()["windows"].toArray().isEmpty());EXPECT_FALSE(tx.Report()["independent_test_evaluated"].toBool());TransactionReport(tx);
}
TEST_F(AxoneSharedDelayTransactionCheck, FailedRawSinkDoesNotChangeTheLiveDelay){
    const auto b=Arbor(2);Reset();const auto before=NmsdkTools::IdentifyModel(model.Get());auto q=TransactionConfig(b);
    q.onSample=[](const std::string&,const std::string&,const AxoneArborSample&,const std::vector<NativeRecognitionTrialSample>&){throw std::runtime_error("shared_fixture_raw_sink_failure");};
    AxoneSharedDelayTransaction tx(model.Get());EXPECT_FALSE(tx.Evaluate(b,q));EXPECT_FALSE(tx.ReadyToCommit());EXPECT_EQ(NmsdkTools::IdentifyModel(model.Get()),before);
    ASSERT_EQ(tx.Report()["windows"].toArray().size(),1);EXPECT_FALSE(tx.Report()["windows"].toArray()[0].toObject()["capture_complete"].toBool());TransactionReport(tx);
}
TEST_F(AxoneSharedDelayTransactionCheck, FailedLiveWriteAuditRollsBackEveryPhysicalParameter){
    const auto b=Arbor(2);Reset();const auto before=NmsdkTools::IdentifyModel(model.Get());const auto time=environment->GetTime().GetTime();auto q=TransactionConfig(b);
    q.edits.push_back({"Last.Delay1",std::nextafter(.002,std::numeric_limits<double>::infinity())});
    q.onCommitEdit=[](std::size_t index,const AxoneSharedDelayEdit&){if(index==0)throw std::runtime_error("shared_fixture_write_audit_failure");};
    AxoneSharedDelayTransaction tx(model.Get());ASSERT_TRUE(tx.Evaluate(b,q));EXPECT_FALSE(tx.Commit());EXPECT_EQ(tx.Report()["state"].toString(),"RolledBack");
    EXPECT_TRUE(tx.Report()["physical_rollback_verified"].toBool());EXPECT_EQ(NmsdkTools::IdentifyModel(model.Get()),before);EXPECT_EQ(environment->GetTime().GetTime(),time);
    AxoneDelayAuthority next(model.Get());EXPECT_TRUE(next.TryAcquire({tree->GetComponentL<NAxoneDelay>("First.Delay1",true),tree->GetComponentL<NAxoneDelay>("Last.Delay1",true)}));TransactionReport(tx);
}
TEST_F(AxoneSharedDelayTransactionCheck, ChangedWorkingPhysicsRevokesTheMeasuredCandidate){
    const auto b=Arbor(2);Reset();AxoneSharedDelayTransaction tx(model.Get());ASSERT_TRUE(tx.Evaluate(b,TransactionConfig(b)));
    auto zone=b.receivers.back().receiver->GetComponentL<NPulseLTZoneCommon>("LTZone",true);zone->Threshold=2.;
    EXPECT_FALSE(tx.Commit());EXPECT_EQ(zone->Threshold.GetData(),2.);EXPECT_EQ(tree->GetComponentL<NAxoneDelay>("First.Delay1",true)->DelayTime.GetData(),.002);
    EXPECT_FALSE(tx.Report()["rollback_attempted"].toBool());TransactionReport(tx);
}
TEST_F(AxoneSharedDelayTransactionCheck, WorkingRootResetRevokesTheMeasuredCandidate){
    const auto b=Arbor(2);Reset();AxoneSharedDelayTransaction tx(model.Get());ASSERT_TRUE(tx.Evaluate(b,TransactionConfig(b)));model->Reset();
    EXPECT_FALSE(tx.Commit());EXPECT_EQ(tree->GetComponentL<NAxoneDelay>("First.Delay1",true)->DelayTime.GetData(),.002);TransactionReport(tx);
}
TEST_F(AxoneSharedDelayTransactionCheck, StrictBaselineCriterionCannotBeSilentlyRelaxed){
    const auto b=Arbor(2);for(const auto& item:b.receivers)item.receiver->GetComponentL<NPulseLTZoneCommon>("LTZone",true)->Threshold=1000.;InitDependencies();Reset();
    auto q=TransactionConfig(b);q.requireCorrectBaseline=true;AxoneSharedDelayTransaction tx(model.Get());EXPECT_FALSE(tx.Evaluate(b,q));
    EXPECT_TRUE(tx.Report()["candidate_quality_evaluated"].toBool());EXPECT_FALSE(tx.Report()["baseline_all_correct"].toBool());EXPECT_FALSE(tx.Report()["physical_commit_performed"].toBool());TransactionReport(tx);
}
TEST_F(AxoneSharedDelayTransactionCheck, PooledAccuracyCannotHideTheLossOfAPreviouslyCorrectTarget){
    const auto b=Arbor(2);for(const auto& item:b.receivers)item.receiver->GetComponentL<NPulseLTZoneCommon>("LTZone",true)->Threshold=1e-6;
    InitDependencies();Reset();const auto before=NmsdkTools::IdentifyModel(model.Get());auto q=TransactionConfig(b);
    q.edits={{"First.Delay1",1.},{"Last.Delay1",1.}};
    for(auto& criterion:q.criteria){criterion.response.anchor=CalibrationAnchor::Onset;criterion.response.rejectTargetOutsideWindow=false;}
    AxoneSharedDelayTransaction tx(model.Get());EXPECT_FALSE(tx.Evaluate(b,q));const auto report=tx.Report();
    ASSERT_TRUE(report["candidate_quality_evaluated"].toBool());EXPECT_FALSE(report["no_previously_correct_trial_lost"].toBool());
    const auto baseline=report["baseline"].toArray(),candidate=report["candidate"].toArray();ASSERT_EQ(baseline.size(),4);ASSERT_EQ(candidate.size(),4);
    for(int i=0;i<2;++i){EXPECT_TRUE(baseline[i].toObject()["correct"].toBool());EXPECT_FALSE(candidate[i].toObject()["correct"].toBool());
        EXPECT_FALSE(baseline[i+2].toObject()["correct"].toBool());EXPECT_TRUE(candidate[i+2].toObject()["correct"].toBool());}
    EXPECT_EQ(NmsdkTools::IdentifyModel(model.Get()),before);EXPECT_FALSE(report["live_write_attempted"].toBool());TransactionReport(tx);
}

#include "../Support/AxoneArborSharedTrainingChecks.inc"
#include "../Support/AxoneArborSharedM4Checks.inc"

class AxoneArborAttachmentCheck:public AxoneArborReadoutCheck {
protected:
    QJsonObject Prepared(bool primary=false){
        const auto initial=Arbor(1);Reset();const auto archive=NmsdkTools::ExportAxoneArborArchive(initial);AxoneArborSandbox copy;copy.Load(archive,initial);
        const auto donor=copy.Bindings();donor.tree->GetComponentL<NAxoneDelay>("First.Delay1",true)->DelayTime=.007;
        donor.receivers[0].receiver->GetComponentL<NPulseSynapseCommon>("Dendrite1_1.ExcSynapse1",true)->Resistance=43e6;
        if(primary){const auto destination=donor.receivers[0].receiver->GetName()+".Dendrite2_1.ExcSynapse1";
            Need(donor.network->BreakLink("Axon.Last","Output",destination,"Input"),"prepared_primary_disconnect");
            Need(donor.network->CreateLink("Axon","Output",destination,"Input"),"prepared_primary_connect");}
        NmsdkTools::InitializeNative(donor.network.Get());donor.network->GetEnvironment()->GetTime().SetTime(0);donor.network->Reset();
        const auto prepared=NmsdkTools::ExportAxoneArborArchive(donor);Need(copy.WorkingUnchanged(),"prepared_donor_changed_working_root");
        Need(copy.Clear(),"prepared_donor_cleanup");Save("prepared-archive.json",QJsonDocument(prepared).toJson());return prepared;
    }
    AxoneArborAttachmentConfig AttachmentConfig(const QJsonObject& prepared){
        AxoneArborAttachmentConfig q;q.runId="prepared_attachment_engineering";q.prefix="Front";q.parentSection="Stem";q.attachSegment=1;
        q.receiverName="AddedNeuron";q.receiverId="added";q.preparedArchive=prepared;
        q.onArchive=[this](const std::string& stage,const QJsonObject& archive){Save(stage+"-archive.json",QJsonDocument(archive).toJson());};return q;
    }
    void AttachmentReport(const AxoneArborAttachmentResult& result){Save("attachment.json",QJsonDocument(result.report).toJson());}
    void AttachedScale(unsigned count,bool primary=false,bool interior=false){
        const auto prepared=Prepared(primary);const auto b=Arbor(count);const auto baseline=DirectJoint(b,"before_attachment");Reset();const auto time=environment->GetTime().GetTime();
        const auto first=tree->GetComponentL<NAxoneDelay>("First.Delay1",true);const auto firstUse=first->ObserveIdentity();const auto rootUse=tree->ObserveIdentity();
        auto q=AttachmentConfig(prepared);if(interior){q.parentSection="First";q.attachSegment=2;}
        const auto result=AxoneArborAttachment::Apply(b,q);AttachmentReport(result);ASSERT_TRUE(result.attached)<<QJsonDocument(result.report).toJson().constData();
        ASSERT_FALSE(result.recoveryRequired);ASSERT_EQ(result.bindings.receivers.size(),count+1);EXPECT_EQ(environment->GetTime().GetTime(),time);
        EXPECT_TRUE(firstUse.IsCurrent());EXPECT_TRUE(rootUse.IsCurrent());EXPECT_EQ(first->DelayTime.GetData(),.002);
        EXPECT_EQ(tree->GetComponentL<NAxoneDelay>("Front_First.Delay1",true)->DelayTime.GetData(),.007);
        EXPECT_EQ(tree->GetComponentL<NAxoneDelay>("Front_First.Delay2",true)->DelayTime.GetData(),.002);
        EXPECT_EQ(result.bindings.receivers.back().receiver->GetComponentL<NPulseSynapseCommon>("Dendrite1_1.ExcSynapse1",true)->Resistance.GetData(),43e6);
        const auto source=tree->GetComponentL<NAxoneSegment>(q.parentSection+".Segment"+std::to_string(q.attachSegment),true);
        const auto attached=tree->GetComponentL<NAxoneCommon>("Front_Stem",true)->Input.GetDataSources();ASSERT_EQ(attached.size(),1u);EXPECT_EQ(attached[0],&source->Output);
        EXPECT_EQ(NAxoneTreeChain::ParseTopology(tree->Topology.GetData()).outputPort,"last");EXPECT_EQ(DirectJoint(b,"after_attachment_direct"),baseline);
        const auto readout=RunJoint(result.bindings,JointRequest(result.bindings,"after_attachment"),"after_attachment");ASSERT_TRUE(readout.captureComplete);
        for(const auto& events:readout.receivers.back().terminalEvents)EXPECT_EQ(events.size(),2u);
        EXPECT_FALSE(result.report["training_attested"].toBool());EXPECT_FALSE(result.report["classification_verified"].toBool());
        if(primary)EXPECT_EQ(result.report["endpoint_mapping"].toArray()[1].toObject()["prepared_endpoint"].toString(),"tree_output");
    }
    void RollbackCase(unsigned stage){
        const auto prepared=Prepared();const auto b=Arbor(2);const auto baseline=DirectJoint(b,"before_rollback");Reset();const auto before=NmsdkTools::IdentifyModel(model.Get());
        const auto oldUse=tree->GetComponentL<NAxoneDelay>("First.Delay1",true)->ObserveIdentity();auto q=AttachmentConfig(prepared);
        if(stage==0)q.onSectionInstalled=[](std::size_t index){if(index==0)throw std::runtime_error("attachment_section_audit_failure");};
        if(stage==1)q.onInstalledAudit=[](){throw std::runtime_error("attachment_installed_audit_failure");};
        if(stage==2)q.onArchive=[this](const std::string& name,const QJsonObject& archive){
            if(name=="after")throw std::runtime_error("attachment_after_archive_sink_failure");Save(name+"-archive.json",QJsonDocument(archive).toJson());};
        const auto result=AxoneArborAttachment::Apply(b,q);AttachmentReport(result);EXPECT_FALSE(result.attached);EXPECT_TRUE(result.physicalRollbackVerified);
        EXPECT_FALSE(result.recoveryRequired);EXPECT_TRUE(oldUse.IsCurrent());EXPECT_EQ(NmsdkTools::IdentifyModel(model.Get()),before);
        EXPECT_FALSE(model->GetComponent("AddedNeuron",true));EXPECT_FALSE(tree->GetComponent("Front_Stem",true));EXPECT_EQ(DirectJoint(b,"after_rollback"),baseline);
    }
};
TEST_F(AxoneArborAttachmentCheck, AttachesToOneExistingReceiverWithoutChangingItsTrace){AttachedScale(1);}
TEST_F(AxoneArborAttachmentCheck, AttachesToTwoExistingReceiversWithoutChangingTheirTraces){AttachedScale(2);}
TEST_F(AxoneArborAttachmentCheck, AttachesToFourExistingReceiversWithoutChangingTheirTraces){AttachedScale(4);}
TEST_F(AxoneArborAttachmentCheck, AttachesToEightExistingReceiversWithoutChangingTheirTraces){AttachedScale(8);}
TEST_F(AxoneArborAttachmentCheck, AttachesTheSixteenthReceiverWithoutChangingExistingTraces){AttachedScale(15);}
TEST_F(AxoneArborAttachmentCheck, AttachesAtAnActualInteriorRegenerativeSegment){AttachedScale(2,false,true);}
TEST_F(AxoneArborAttachmentCheck, PreparedPrimaryOutputMappingIsExplicit){AttachedScale(2,true);}
TEST_F(AxoneArborAttachmentCheck, PartialSectionInstallationRollsBackBeforeAnyCalculation){RollbackCase(0);}
TEST_F(AxoneArborAttachmentCheck, CompleteInstallationAuditFailureRestoresThePreviousGraph){RollbackCase(1);}
TEST_F(AxoneArborAttachmentCheck, FailedFinalArchiveSinkRestoresThePreviousGraph){RollbackCase(2);}
TEST_F(AxoneArborAttachmentCheck, SeventeenthReceiverIsRejectedBeforeLiveMutation){
    const auto prepared=Prepared();const auto b=Arbor(16);Reset();const auto before=NmsdkTools::IdentifyModel(model.Get());
    const auto result=AxoneArborAttachment::Apply(b,AttachmentConfig(prepared));AttachmentReport(result);EXPECT_FALSE(result.attached);
    EXPECT_FALSE(result.recoveryRequired);EXPECT_EQ(result.report["state"].toString(),"Rejected");EXPECT_EQ(NmsdkTools::IdentifyModel(model.Get()),before);
}
TEST_F(AxoneArborAttachmentCheck, ExistingDelayPermissionBlocksStructuralInstallation){
    const auto prepared=Prepared();const auto b=Arbor(2);Reset();const auto before=NmsdkTools::IdentifyModel(model.Get());
    AxoneDelayAuthority other(model.Get());ASSERT_TRUE(other.TryAcquire({tree->GetComponentL<NAxoneDelay>("First.Delay1",true)}));
    const auto result=AxoneArborAttachment::Apply(b,AttachmentConfig(prepared));AttachmentReport(result);EXPECT_FALSE(result.attached);EXPECT_EQ(NmsdkTools::IdentifyModel(model.Get()),before);
}
TEST_F(AxoneArborAttachmentCheck, InvalidAttachmentSegmentIsRejectedBeforeLiveMutation){
    const auto prepared=Prepared();const auto b=Arbor(2);Reset();const auto before=NmsdkTools::IdentifyModel(model.Get());auto q=AttachmentConfig(prepared);q.attachSegment=2;
    const auto result=AxoneArborAttachment::Apply(b,q);AttachmentReport(result);EXPECT_FALSE(result.attached);EXPECT_EQ(result.report["state"].toString(),"Rejected");EXPECT_EQ(NmsdkTools::IdentifyModel(model.Get()),before);
}
TEST_F(AxoneArborAttachmentCheck, ReceiverNameCollisionDoesNotRenameOrReplaceAnOldNeuron){
    const auto prepared=Prepared();const auto b=Arbor(2);Reset();const auto before=NmsdkTools::IdentifyModel(model.Get());auto q=AttachmentConfig(prepared);q.receiverName=receiver->GetName();
    const auto result=AxoneArborAttachment::Apply(b,q);AttachmentReport(result);EXPECT_FALSE(result.attached);EXPECT_EQ(NmsdkTools::IdentifyModel(model.Get()),before);
}
TEST_F(AxoneArborAttachmentCheck, DifferentPreparedClockCannotBeSilentlyResampled){
    const auto prepared=Prepared();const auto b=Arbor(2);model->SetGlobalTimeStep(20000);InitDependencies();Reset();
    ASSERT_NO_THROW(NmsdkTools::InspectAxoneArborBindings(b));const auto before=NmsdkTools::IdentifyModel(model.Get());
    const auto result=AxoneArborAttachment::Apply(b,AttachmentConfig(prepared));AttachmentReport(result);EXPECT_FALSE(result.attached);
    EXPECT_EQ(result.report["reason"].toString(),"sandbox_prepared_branch_clock_mismatch");EXPECT_EQ(NmsdkTools::IdentifyModel(model.Get()),before);
}

#include "../Support/AxoneArborTrainingBindingChecks.inc"
#include "../Support/AxoneArborManagedSequenceChecks.inc"
#include "../Support/AxoneArborLocalRetentionChecks.inc"
#include "../Support/AxoneArborLocalSequenceChecks.inc"
#include "../Support/AxoneArborTrainingCohortChecks.inc"
#include "../Support/AxoneArborFeedbackCohortChecks.inc"
#include "../Support/AxonePrivateMutationLocalChecks.inc"
#include "../Support/AxonePrivatePeerContinuationChecks.inc"
#include "../Support/AxoneArborInterleavedTrainingChecks.inc"
#include "../Support/AxoneArborRecognitionCaptureChecks.inc"
#include "../Support/AxoneArborThresholdCalibrationChecks.inc"
#include "../Support/AxoneArborObservationStoreChecks.inc"
#include "../Support/AxoneArborIndependentEvaluationChecks.inc"

TEST_F(AxoneNativeProbeCheck, TypedSourceGuardAllowsNativeResetAndOnlyDefersTwoLiveValues){
    NmsdkTools::OneShotPulseSourceGuard guard;EXPECT_FALSE(guard.Unchanged(source.Get()));
    guard.Capture(source.Get());ASSERT_TRUE(guard.Unchanged(source.Get()));
    const auto oldFrequency=source->Frequency.GetData(),oldDelay=source->Delay.GetData();
    source->Frequency=17.;source->Delay=.25;source->Reset();EXPECT_TRUE(guard.Unchanged(source.Get()));
    source->Frequency=oldFrequency;source->Delay=oldDelay;EXPECT_TRUE(guard.Unchanged(source.Get()));
    dataset->Reset();EXPECT_FALSE(guard.Unchanged(source.Get()));
    guard.Clear();EXPECT_FALSE(guard.Unchanged(source.Get()));
    Save("typed-source-reset.json",QJsonDocument(QJsonObject{{"kind","axone_typed_source_guard_control"},
        {"case","native_reset_and_deferred_values"},{"source_calculated",false},{"valid",true}}).toJson());
}
TEST_F(AxoneNativeProbeCheck, TypedSourceGuardReadsExactSemanticAndPresentationParameters){
    NmsdkTools::OneShotPulseSourceGuard guard;guard.Capture(source.Get());QJsonArray rejected;
    const auto changed=[&](const char* name,const std::function<void()>& edit,const std::function<void()>& restore){
        ASSERT_TRUE(guard.Unchanged(source.Get()));edit();EXPECT_FALSE(guard.Unchanged(source.Get()))<<name;
        rejected.append(name);restore();EXPECT_TRUE(guard.Unchanged(source.Get()))<<name;
    };
    const auto amplitude=source->Amplitude.GetData();
    changed("amplitude_one_ulp",[&]{source->Amplitude=std::nextafter(amplitude,2.);},[&]{source->Amplitude=amplitude;});
    const auto interval=source->AvgInterval.GetData();
    changed("unused_interval_one_ulp",[&]{source->AvgInterval=std::nextafter(interval,std::numeric_limits<double>::infinity());},[&]{source->AvgInterval=interval;});
    const auto pattern=source->UsePatternOutput.GetData();
    changed("pattern_mode",[&]{source->UsePatternOutput=!pattern;},[&]{source->UsePatternOutput=pattern;});
    const auto duration=source->MaxCalculationDuration.GetData();
    changed("calculation_limit",[&]{source->MaxCalculationDuration=duration+1;},[&]{source->MaxCalculationDuration=duration;});
    const auto diagnostic=source->CalculationDurationThreshold.GetData();
    changed("diagnostic_limit",[&]{source->CalculationDurationThreshold=diagnostic+1;},[&]{source->CalculationDurationThreshold=diagnostic;});
    const auto mask=source->DebugSysEventsMask.GetData();
    changed("diagnostic_mask",[&]{source->DebugSysEventsMask=mask^1u;},[&]{source->DebugSysEventsMask=mask;});
    const auto coord=source->Coord.GetData();auto moved=coord;moved(0)+=1.;
    changed("coordinate",[&]{source->Coord=moved;},[&]{source->Coord=coord;});
    changed("nonfinite_amplitude",[&]{source->Amplitude=std::numeric_limits<double>::quiet_NaN();},[&]{source->Amplitude=amplitude;});
    Save("typed-source-values.json",QJsonDocument(QJsonObject{{"kind","axone_typed_source_guard_control"},
        {"case","exact_values"},{"rejected",rejected},{"source_calculated",false},{"valid",true}}).toJson());
}
TEST_F(AxoneNativeProbeCheck, TypedSourceGuardDistinguishesUnInitFromNativeReset){
    NmsdkTools::OneShotPulseSourceGuard guard;guard.Capture(source.Get());
    const auto identity=source->ObserveIdentity();const auto ownerLife=dataset->ObserveLifecycle();
    const auto before=NmsdkTools::IdentifyModel(source.Get());
    source->Reset();source->Build();EXPECT_TRUE(identity.IsCurrent());ASSERT_TRUE(guard.Unchanged(source.Get()));
    source->UnInit();source->Init();source->Reset();
    ASSERT_TRUE(identity.IsAlive());ASSERT_FALSE(identity.IsCurrent());ASSERT_TRUE(ownerLife.IsCurrent());
    ASSERT_EQ(NmsdkTools::IdentifyModel(source.Get()),before);EXPECT_FALSE(guard.Unchanged(source.Get()));
    guard.Capture(source.Get());EXPECT_TRUE(guard.Unchanged(source.Get()));
    Save("typed-source-uninit.json",QJsonDocument(QJsonObject{{"kind","axone_typed_source_binding_control"},
        {"case","uninit_identity"},{"source_calculated",false},{"same_model_readback",true},
        {"native_reset_preserved",true},{"old_guard_rejected",true},{"fresh_capture_accepted",true}}).toJson());
}
TEST_F(AxoneNativeProbeCheck, TypedSourceGuardRejectsSourceAndDriverOwnerRoundTrips){
    NmsdkTools::OneShotPulseSourceGuard guard;guard.Capture(source.Get());
    const auto before=NmsdkTools::IdentifyModel(source.Get());
    const auto ownerLife=dataset->ObserveLifecycle();source->SetOwner(0);source->SetOwner(dataset.Get());
    ASSERT_TRUE(ownerLife.IsCurrent());ASSERT_EQ(NmsdkTools::IdentifyModel(source.Get()),before);
    EXPECT_FALSE(guard.Unchanged(source.Get()));guard.Capture(source.Get());ASSERT_TRUE(guard.Unchanged(source.Get()));
    const auto sourceIdentity=source->ObserveIdentity();dataset->SetOwner(0);dataset->SetOwner(model.Get());
    ASSERT_TRUE(ownerLife.IsCurrent());ASSERT_TRUE(sourceIdentity.IsCurrent());
    ASSERT_EQ(NmsdkTools::IdentifyModel(source.Get()),before);EXPECT_FALSE(guard.Unchanged(source.Get()));
    guard.Capture(source.Get());EXPECT_TRUE(guard.Unchanged(source.Get()));
    Save("typed-source-owners.json",QJsonDocument(QJsonObject{{"kind","axone_typed_source_binding_control"},
        {"case","owner_round_trips"},{"source_calculated",false},{"same_model_readback",true},
        {"source_round_trip_rejected",true},{"driver_round_trip_rejected",true},{"fresh_capture_accepted",true}}).toJson());
}
TEST_F(AxoneNativeProbeCheck, TypedSourceGuardRejectsActualStorageReuseAtTheSameAddress){
    const std::string image="AxoneGuardPool_"+std::string(::testing::UnitTest::GetInstance()->current_test_info()->name());
    auto prototype=dynamic_pointer_cast<NPulseGeneratorTransit>(storage->TakeObject("NPulseGeneratorTransit"));ASSERT_TRUE(prototype);
    prototype->SetEnvironment(environment);prototype->SetGlobalTimeStep(2000);prototype->Init();prototype->Reset();
    RegisterClassImage(storage,image,UEPtr<UContainer>(prototype.Get()));storage->ReturnObject(prototype);prototype=0;
    const auto attach=[&](UEPtr<NPulseGeneratorTransit> node){
        node->Name="PooledGuardSource";node->SetEnvironment(environment);node->SetGlobalTimeStep(2000);
        UEPtr<UContainer> base=node.Get();Need(model->AddComponent(base)!=ForbiddenId,"guard_pool_attach");
        node->Build();node->Init();node->Reset();
    };
    auto pooled=dynamic_pointer_cast<NPulseGeneratorTransit>(storage->TakeObject(image));ASSERT_TRUE(pooled);attach(pooled);
    NmsdkTools::OneShotPulseSourceGuard guard;guard.Capture(pooled.Get());
    const auto address=pooled.Get();const auto identity=pooled->ObserveIdentity();
    const auto ownerLife=model->ObserveLifecycle();const auto before=NmsdkTools::IdentifyModel(pooled.Get());
    const auto pooledName=pooled->GetName();model->DelComponent(pooledName,true);pooled=0;
    ASSERT_TRUE(identity.IsAlive());ASSERT_FALSE(identity.IsCurrent());ASSERT_TRUE(ownerLife.IsCurrent());
    auto reused=dynamic_pointer_cast<NPulseGeneratorTransit>(storage->TakeObject(image));ASSERT_TRUE(reused);
    ASSERT_EQ(reused.Get(),address);attach(reused);ASSERT_TRUE(ownerLife.IsCurrent());
    ASSERT_EQ(NmsdkTools::IdentifyModel(reused.Get()),before);EXPECT_FALSE(guard.Unchanged(reused.Get()));
    guard.Capture(reused.Get());EXPECT_TRUE(guard.Unchanged(reused.Get()));
    Save("typed-source-pool.json",QJsonDocument(QJsonObject{{"kind","axone_typed_source_binding_control"},
        {"case","native_storage_same_address"},{"source_calculated",false},{"same_address",true},
        {"owner_lifecycle_current",true},{"same_model_readback",true},{"old_guard_rejected",true},{"fresh_capture_accepted",true}}).toJson());
}
TEST_F(AxoneNativeProbeCheck, TypedSourceGuardFreezesEvenDeferredValueBindingsAndPropertyMasks){
    NmsdkTools::OneShotPulseSourceGuard guard;guard.Capture(source.Get());
    source->Frequency.SetPointer(0,&source->PatternFrequency);EXPECT_FALSE(guard.Unchanged(source.Get()));
    source->Frequency.ResetPointer(0,&source->PatternFrequency);EXPECT_TRUE(guard.Unchanged(source.Get()));
    source->Delay.SetPointer(0,&source->PatternDuration);EXPECT_FALSE(guard.Unchanged(source.Get()));
    source->Delay.ResetPointer(0,&source->PatternDuration);EXPECT_TRUE(guard.Unchanged(source.Get()));
    const auto oldType=source->Amplitude.GetType();ASSERT_TRUE(source->ChangeLookupPropertyType("Amplitude",ptPubState));
    EXPECT_FALSE(guard.Unchanged(source.Get()));ASSERT_TRUE(source->ChangeLookupPropertyType("Amplitude",oldType));
    EXPECT_TRUE(guard.Unchanged(source.Get()));
    Save("typed-source-bindings.json",QJsonDocument(QJsonObject{{"kind","axone_typed_source_guard_control"},
        {"case","bindings_and_masks"},{"source_calculated",false},{"valid",true}}).toJson());
}
TEST_F(AxoneNativeProbeCheck, TypedSourceGuardRejectsRemovedSourceWithoutReadingStaleProperties){
    NmsdkTools::OneShotPulseSourceGuard guard;guard.Capture(source.Get());auto oldSource=source.Get();
    model->BreakLinks();dataset->DelComponent("Generator1",true);source=0;
    EXPECT_FALSE(guard.Unchanged(oldSource));
    Save("typed-source-removed.json",QJsonDocument(QJsonObject{{"kind","axone_typed_source_guard_control"},
        {"case","removed_source"},{"source_calculated",false},{"valid",true}}).toJson());
}
TEST_F(AxoneNativeProbeCheck, ProbeRejectsOneUlpSourceMutationAndUnexpectedDeferredValues){
    const auto amplitude=source->Amplitude.GetData();
    const auto frequency=source->Frequency.GetData(),delay=source->Delay.GetData();
    probe.Begin(bindings,Request());source->Amplitude=std::nextafter(amplitude,2.);
    model->Calculate();EXPECT_FALSE(probe.Observe());auto result=probe.Finish();Record(result,"one_ulp_source");
    EXPECT_FALSE(result.captureComplete);source->Amplitude=amplitude;
    Reset();probe.Begin(bindings,Request());model->Calculate();source->Frequency=17.;
    EXPECT_FALSE(probe.Observe());result=probe.Finish();Record(result,"wrong_frequency");EXPECT_FALSE(result.captureComplete);
    source->Frequency=frequency;
    Reset();probe.Begin(bindings,Request());model->Calculate();source->Delay=.1;
    EXPECT_FALSE(probe.Observe());result=probe.Finish();Record(result,"wrong_delay");EXPECT_FALSE(result.captureComplete);
    source->Delay=delay;
}
TEST_F(AxoneNativeProbeCheck, CapturesCompletePacketsAndMeasuredWavesWithoutRoutingOrOwnershipEdits){
    const auto sourceOwner=source->GetOwner(),treeOwner=tree->GetOwner(),receiverOwner=receiver->GetOwner();
    const auto result=Run(Request());Record(result,"complete");ASSERT_TRUE(result.captureComplete);ASSERT_TRUE(result.packetPreserved);
    ASSERT_TRUE(result.evidence.observation.valid);EXPECT_EQ(result.evidence.observation.sampleCount,601u);
    EXPECT_EQ(result.requestedSpecification.runId,result.evidence.observation.specification.runId);
    EXPECT_DOUBLE_EQ(result.requestedSpecification.begin,0.);EXPECT_DOUBLE_EQ(result.requestedSpecification.end,.3);
    ASSERT_EQ(result.sourceEvents.size(),2u);EXPECT_EQ(result.sourceEvents[0].onsetTick,20u);EXPECT_EQ(result.sourceEvents[1].onsetTick,180u);
    ASSERT_EQ(result.evidence.observation.burstAssignments.size(),2u);
    for(const auto& channel:result.evidence.observation.burstAssignments)EXPECT_EQ(channel.waves.size(),2u);
    EXPECT_EQ(source->GetOwner(),sourceOwner);EXPECT_EQ(tree->GetOwner(),treeOwner);EXPECT_EQ(receiver->GetOwner(),receiverOwner);
    EXPECT_EQ(model->GetNumComponents(),3);EXPECT_EQ(result.evidence.prepared.routing,ProbeRouting::AxoneFullBurst);
}
TEST_F(AxoneNativeProbeCheck, FreshPhysicalVerificationRejectsUnsynchronizedSelectedResponses){
    const auto request=Request();const auto protocol=request.protocol;std::vector<ReferenceEvidence> evidence;
    for(const auto& input:protocol.inputs){auto value=Run(Request(input.id));ASSERT_TRUE(value.captureComplete);ASSERT_TRUE(value.packetPreserved);
        ASSERT_TRUE(value.evidence.observation.valid);evidence.push_back(value.evidence);}
    const auto references=CapturedReferences::Capture(protocol,evidence);VerificationConfig config;
    config.runId="fresh_physical_final";config.currentModelRevision=evidence.front().prepared.baseModelRevision;config.maximumProbes=2;
    config.tolerances={1e-5,0.,.0001};FinalVerificationSession final(references,config);
    while(const auto next=final.NextRequest()){auto r=Request(next->inputId);r.runId=next->runId;r.trialId=next->trialId;r.modelEpoch=next->epoch;
        auto value=Run(std::move(r),[&](const PreparedVerificationProbe& prepared){final.Arm(prepared);});ASSERT_TRUE(value.evidence.observation.valid);
        final.Consume(value.evidence.observation,value.evidence.prepared.baseModelRevision);}
    EXPECT_EQ(final.Status(),VerificationStatus::OutsideTolerance);ASSERT_TRUE(final.Certificate());EXPECT_FALSE(final.Certificate()->Exact());
    Save("final_diagnostic.json",QJsonDocument(EncodeTrainingCertificate(*final.Certificate())).toJson());
}
TEST_F(AxoneNativeProbeCheck, RejectsReceiverBankConnectedToUpstreamSource){
    const auto path="Neuron.Dendrite1_1.ExcSynapse1";auto synapse=model->GetComponentL<NPulseSynapseCommon>(path,true);ASSERT_TRUE(synapse);
    const auto terminal=tree->ResolvePortPath("first");const auto dot=terminal.rfind('.');ASSERT_NE(dot,std::string::npos);
    model->BreakLink("Axon."+terminal.substr(0,dot),terminal.substr(dot+1),path,"Input");
    synapse->Input.DetachFrom();ASSERT_TRUE(model->CreateLink("DatasetMatrix.Generator1","Output",path,"Input"));
    EXPECT_THROW(probe.Begin(bindings,Request()),std::invalid_argument);EXPECT_FALSE(probe.Running());
}
TEST_F(AxoneNativeProbeCheck, DetectsDatasetPatternMutationDuringTrial){
    probe.Begin(bindings,Request());dataset->MatrixData(0,0)=.02;model->Calculate();EXPECT_FALSE(probe.Observe());
    const auto result=probe.Finish();Record(result,"pattern_change");EXPECT_FALSE(result.captureComplete);EXPECT_FALSE(result.evidence.observation.valid);
}
TEST_F(AxoneNativeProbeCheck, DetectsActualTreeParameterMutationDuringTrial){
    probe.Begin(bindings,Request());auto delay=tree->GetComponentL<NAxoneDelay>("First.Delay1",true);ASSERT_TRUE(delay);delay->DelayTime=.003;
    model->Calculate();EXPECT_FALSE(probe.Observe());const auto result=probe.Finish();Record(result,"tree_change");EXPECT_FALSE(result.evidence.observation.valid);
}
TEST_F(AxoneNativeProbeCheck, DetectsRootResetInsideAnArmedTrial){
    probe.Begin(bindings,Request());model->Reset();model->Calculate();EXPECT_FALSE(probe.Observe());
    const auto result=probe.Finish();Record(result,"root_reset");EXPECT_FALSE(result.evidence.observation.valid);
}
TEST_F(AxoneNativeProbeCheck, DuplicateAndSkippedSamplesCannotBecomeCompleteObservations){
    for(bool skip:{false,true}){Reset();probe.Begin(bindings,Request());model->Calculate();ASSERT_TRUE(probe.Observe());
        if(skip){environment->IncreaseModelTimeByStep();environment->IncreaseModelTimeByStep();model->Calculate();}
        EXPECT_FALSE(probe.Observe());const auto result=probe.Finish();Record(result,skip?"skipped":"duplicate");EXPECT_FALSE(result.evidence.observation.valid);}
}
TEST_F(AxoneNativeProbeCheck, RejectsWrongProtocolAndReusedTrialBeforeObservation){
    auto r=Request();auto wrong=r;wrong.protocol.routing=ProbeRouting::ClassicBurst;
    EXPECT_THROW(probe.Begin(bindings,std::move(wrong)),std::invalid_argument);EXPECT_FALSE(probe.Running());
    probe.Begin(bindings,r);const auto stopped=probe.Finish("external_stop");Record(stopped,"external_stop");EXPECT_FALSE(stopped.evidence.observation.valid);
    Reset();EXPECT_THROW(probe.Begin(bindings,r),std::invalid_argument);EXPECT_FALSE(probe.Running());
}
TEST_F(AxoneNativeProbeCheck, IncompleteWindowAndSinkFailureCannotEstablishReference){
    probe.Begin(bindings,Request());model->Calculate();ASSERT_TRUE(probe.Observe());auto shortResult=probe.Finish();Record(shortResult,"short_window");
    EXPECT_FALSE(shortResult.captureComplete);EXPECT_FALSE(shortResult.evidence.observation.valid);
    Reset();auto request=Request();request.onSample=[](const AxoneNativeSample&){throw std::runtime_error("fixture_sink_failure");};
    probe.Begin(bindings,request);model->Calculate();EXPECT_FALSE(probe.Observe());auto failed=probe.Finish();Record(failed,"sink_failure");
    EXPECT_FALSE(failed.evidence.observation.valid);EXPECT_FALSE(failed.reasons.empty());
}
TEST_F(AxoneNativeProbeCheck, ReportsSharedChannelIntegrationBoundsForBothPilotCapacities){
    model->SetGlobalTimeStep(20000);QJsonArray rows;
    for(double capacity:{1e-9,2.5e-11}){
        for(int i=0;i<receiver->GetNumComponents();++i)if(auto membrane=dynamic_pointer_cast<NPulseMembrane>(receiver->GetComponentByIndex(i)))
            for(const auto* name:{"ExcChannel","InhChannel"}){auto channel=membrane->GetComponentL<NPulseChannel>(name,true);ASSERT_TRUE(channel);channel->Capacity=capacity;}
        model->Init();model->Reset();const auto assessment=AssessNativeIntegration(receiver,1.);QJsonArray channels;
        for(const auto& channel:assessment.channels)channels.append(QJsonObject{{"path",QString::fromStdString(channel.path)},
            {"maximum_conductance",channel.maximumConductance},{"maximum_step_gain",channel.maximumStepGain}});
        rows.append(QJsonObject{{"capacity_f",capacity},{"valid",assessment.valid},{"reason",QString::fromStdString(assessment.reason)},{"channels",channels}});
        EXPECT_TRUE(assessment.valid)<<assessment.reason;
    }
    Save("integration_bounds.json",QJsonDocument(QJsonObject{{"kind","axone_pilot_channel_admission"},{"frequency_hz",20000},
        {"rows",rows},{"model_calculated",false},{"claim_scope","Shared explicit-channel coefficient bounds only; no global nonlinear stability or causal interpretation of negative excursions."}}).toJson());
}

class AxoneReadoutCheck:public AxoneNativeProbeCheck {
protected:
    AxoneNativeReadout readout;
    std::string lastReadoutCsv;
    const std::vector<double> evaluationIsi{.01,.04,.08};
    void EvaluationPattern(){
        MDMatrix<double> pattern;pattern.Assign(3,1,0.);for(int i=0;i<3;++i)pattern(i,0)=evaluationIsi[i];
        dataset->MaxSpikesPerFeature=3;dataset->MatrixData=pattern;dataset->Build();
        source=dataset->GetComponentL<NPulseGeneratorTransit>("Generator1",true);Need(bool(source),"readout_source_factory");
        dataset->StateGeneration=2;dataset->Delay=2.;dataset->LoopSamples=false;dataset->AdvanceSampleAfterBurst=false;
        source->Amplitude=1.;source->PulseLength=.001;source->FrequencyDeviation=0.;source->UseTransitSignal=false;source->UsePatternOutput=false;
        const auto marker=model->OperationFailureSequence();model->Init();Reset();Need(!model->HasOperationFailureSince(marker),"readout_pattern_initialization");
    }
    AxoneNativeReadoutRequest EvaluationRequest(){
        const auto frozen=InspectAxoneNativeModel(bindings);AxoneNativeReadoutRequest r;
        r.runId="readout_engineering";r.trialId="trial"+std::to_string(serial++);r.sourceIsi=evaluationIsi;r.endTick=600;
        r.expectedTreeSha256=frozen["tree_sha256"].toString().toStdString();r.expectedReceiverSha256=frozen["receiver_sha256"].toString().toStdString();return r;
    }
    QJsonArray EventJson(const std::vector<AxonePulseEvent>& events){
        QJsonArray result;for(const auto& event:events)result.append(QJsonObject{{"onset_tick",int(event.onsetTick)},
            {"end_tick",int(event.endTick)},{"peak",event.peak},{"right_censored",event.rightCensored}});return result;
    }
    void RecordReadout(const AxoneNativeReadoutResult& result,const std::string& artifact){
        QJsonArray terminals,reasons;for(const auto& events:result.terminalEvents)terminals.append(EventJson(events));
        for(const auto& reason:result.reasons)reasons.append(QString::fromStdString(reason));
        Save(artifact+".json",QJsonDocument(QJsonObject{{"kind","axone_native_readout_check"},{"schema_version",1},
            {"capture_complete",result.captureComplete},{"samples",int(result.samples)},{"identity",result.identity},
            {"tree_model_identity",result.treeModelIdentity},{"receiver_model_identity",result.receiverModelIdentity},
            {"tree_model_identity_after",result.treeModelIdentityAfter},{"receiver_model_identity_after",result.receiverModelIdentityAfter},
            {"stimulus",result.stimulus},{"source_events",EventJson(result.sourceEvents)},
            {"terminal_events",terminals},{"neuron_events",EventJson(result.neuronEvents)},{"reasons",reasons},
            {"training_performed",false},{"recognition_verdict",QJsonValue(QJsonValue::Null)},
            {"training_certificate_created",false}}).toJson());
    }
    AxoneNativeReadoutResult RunReadout(AxoneNativeReadoutRequest request,const std::string& artifact,
        std::function<void()> afterBegin={}){
        Reset();std::ostringstream csv;csv.imbue(std::locale::classic());csv<<std::setprecision(17)
            <<"tick,time,source,path1,path2,soma1,soma2,lt_input,neuron_output\n";
        request.onSample=[&](const AxoneNativeSample& sample){csv<<sample.tick<<','<<sample.time<<','<<sample.source;
            for(double value:sample.terminals)csv<<','<<value;for(double value:sample.somas)csv<<','<<value;
            csv<<','<<sample.decisionPotential<<','<<sample.neuronOutput<<'\n';};
        const auto end=request.endTick;readout.Begin(bindings,std::move(request));if(afterBegin)afterBegin();
        for(unsigned tick=0;tick<=end;++tick){model->Calculate();if(!readout.Observe())break;environment->IncreaseModelTimeByStep();}
        const auto result=readout.Finish();lastReadoutCsv=csv.str();Save(artifact+".csv",QByteArray::fromStdString(lastReadoutCsv));RecordReadout(result,artifact);return result;
    }
};
TEST_F(AxoneReadoutCheck, ReadoutRejectsOneUlpSourceMutationAndUnexpectedDeferredValues){
    EvaluationPattern();Reset();const auto old=source->AvgInterval.GetData();ASSERT_GT(old,0.);
    const auto frequency=source->Frequency.GetData(),delay=source->Delay.GetData();
    readout.Begin(bindings,EvaluationRequest());model->Calculate();
    source->AvgInterval=std::nextafter(old,std::numeric_limits<double>::infinity());
    EXPECT_FALSE(readout.Observe());auto result=readout.Finish();EXPECT_FALSE(result.captureComplete);RecordReadout(result,"one_ulp_source");
    source->AvgInterval=old;Reset();readout.Begin(bindings,EvaluationRequest());model->Calculate();source->Frequency=17.;
    EXPECT_FALSE(readout.Observe());result=readout.Finish();EXPECT_FALSE(result.captureComplete);RecordReadout(result,"wrong_frequency");
    source->Frequency=frequency;
    Reset();readout.Begin(bindings,EvaluationRequest());model->Calculate();source->Delay=.1;
    EXPECT_FALSE(readout.Observe());result=readout.Finish();EXPECT_FALSE(result.captureComplete);RecordReadout(result,"wrong_delay");
    source->Delay=delay;
}
TEST_F(AxoneReadoutCheck, LongWindowsRequireAnExplicitBoundBeforeObserving){
    EvaluationPattern();Reset();const auto before=InspectAxoneNativeModel(bindings);
    const auto clock=environment->GetTime().GetTime();auto request=EvaluationRequest();request.endTick=200001;
    EXPECT_THROW(readout.Begin(bindings,request),std::invalid_argument);EXPECT_FALSE(readout.Running());
    request.maximumSamples=200001;
    EXPECT_THROW(readout.Begin(bindings,request),std::invalid_argument);
    request.maximumSamples=AxoneNativeReadoutRequest::HardMaximumSamples+1;
    EXPECT_THROW(readout.Begin(bindings,request),std::invalid_argument);
    EXPECT_EQ(environment->GetTime().GetTime(),clock);EXPECT_EQ(InspectAxoneNativeModel(bindings),before);
    // The one-shot generator must also cover the declared long window.
    dataset->Delay=102.;const auto marker=model->OperationFailureSequence();model->Init();Reset();
    ASSERT_FALSE(model->HasOperationFailureSince(marker));request=EvaluationRequest();request.endTick=200001;request.maximumSamples=200002;
    readout.Begin(bindings,request);ASSERT_TRUE(readout.Running());
    // Arming a large window does not fabricate completed samples or run it.
    const auto result=readout.Finish();EXPECT_FALSE(result.captureComplete);EXPECT_EQ(result.samples,0u);
    EXPECT_EQ(environment->GetTime().GetTime(),clock);RecordReadout(result,"explicit_long_window_not_executed");
}
TEST_F(AxoneReadoutCheck, CapturesThirtyTwoEventsPastOriginalLimitWithOneReset){
    model->SetGlobalTimeStep(20000);std::vector<double> isi;
    for(unsigned block=0;block<8;++block){isi.push_back(block?3.:.01);isi.push_back(.08);isi.push_back(.16);isi.push_back(.24);}
    MDMatrix<double> pattern;pattern.Assign(32,1,0.);for(int i=0;i<32;++i)pattern(i,0)=isi[i];
    dataset->MaxSpikesPerFeature=32;dataset->MatrixData=pattern;dataset->Build();
    source=dataset->GetComponentL<NPulseGeneratorTransit>("Generator1",true);ASSERT_TRUE(source);
    dataset->StateGeneration=2;dataset->Delay=100.;dataset->LoopSamples=false;dataset->AdvanceSampleAfterBurst=false;
    source->Amplitude=1.;source->PulseLength=.001;source->FrequencyDeviation=0.;source->UseTransitSignal=false;source->UsePatternOutput=false;
    const auto marker=model->OperationFailureSequence();model->Init();Reset();ASSERT_FALSE(model->HasOperationFailureSince(marker));
    auto request=EvaluationRequest();request.sourceIsi=isi;request.endTick=527000;request.maximumSamples=527001;
    const auto before=InspectAxoneNativeModel(bindings);
    const auto result=RunReadout(request,"eight_bursts_one_continuous_capture");
    ASSERT_TRUE(result.captureComplete);ASSERT_EQ(result.sourceEvents.size(),32u);EXPECT_EQ(result.samples,527001u);
    const unsigned within[]={200,1800,5000,9800};
    for(unsigned block=0;block<8;++block)for(unsigned pulse=0;pulse<4;++pulse)
        EXPECT_EQ(result.sourceEvents[4*block+pulse].onsetTick,69600u*block+within[pulse]);
    EXPECT_EQ(result.treeModelIdentity,result.treeModelIdentityAfter);EXPECT_EQ(result.receiverModelIdentity,result.receiverModelIdentityAfter);
    EXPECT_EQ(InspectAxoneNativeModel(bindings),before);
}
TEST_F(AxoneReadoutCheck, CapturesThreeSourceEventsAcrossTwoFrozenLearnedPaths){
    EvaluationPattern();const auto before=InspectAxoneNativeModel(bindings);
    const auto result=RunReadout(EvaluationRequest(),"three_source_two_paths");
    ASSERT_TRUE(result.captureComplete);EXPECT_EQ(result.samples,601u);ASSERT_EQ(result.sourceEvents.size(),3u);
    EXPECT_EQ(result.sourceEvents[0].onsetTick,20u);EXPECT_EQ(result.sourceEvents[1].onsetTick,100u);EXPECT_EQ(result.sourceEvents[2].onsetTick,260u);
    EXPECT_EQ(result.terminalEvents.size(),2u);EXPECT_EQ(result.identity,before);EXPECT_EQ(InspectAxoneNativeModel(bindings),before);
    EXPECT_EQ(result.treeModelIdentity,result.treeModelIdentityAfter);EXPECT_EQ(result.receiverModelIdentity,result.receiverModelIdentityAfter);
    // The training probe retains its M-source/M-path admission requirements.
    Reset();auto training=Request();training.sourceIsi=evaluationIsi;
    EXPECT_THROW(probe.Begin(bindings,std::move(training)),std::invalid_argument);
}
TEST_F(AxoneReadoutCheck, SilentReceiverIsACompleteObservationWithNoRecognitionClaim){
    EvaluationPattern();auto zone=receiver->GetComponentL<NPulseLTZoneCommon>("LTZone",true);ASSERT_TRUE(zone);zone->Threshold=100.;model->Init();Reset();
    const auto result=RunReadout(EvaluationRequest(),"silent_receiver");
    ASSERT_TRUE(result.captureComplete);EXPECT_EQ(result.samples,601u);EXPECT_TRUE(result.neuronEvents.empty());EXPECT_TRUE(result.reasons.empty());
}
TEST_F(AxoneReadoutCheck, RejectsChangedFrozenReceiverBeforeObservation){
    EvaluationPattern();auto request=EvaluationRequest();auto zone=receiver->GetComponentL<NPulseLTZoneCommon>("LTZone",true);ASSERT_TRUE(zone);
    zone->Threshold=2.;model->Init();Reset();EXPECT_THROW(readout.Begin(bindings,std::move(request)),std::invalid_argument);EXPECT_FALSE(readout.Running());
}
TEST_F(AxoneReadoutCheck, DetectsPatternMutationDuringReadout){
    EvaluationPattern();const auto result=RunReadout(EvaluationRequest(),"pattern_mutation",[&]{dataset->MatrixData(1,0)=.03;});
    EXPECT_FALSE(result.captureComplete);EXPECT_FALSE(result.reasons.empty());
}
TEST_F(AxoneReadoutCheck, DetectsFrozenAxonEditDuringReadout){
    EvaluationPattern();const auto result=RunReadout(EvaluationRequest(),"axon_edit",[&]{
        auto delay=tree->GetComponentL<NAxoneDelay>("First.Delay1",true);Need(bool(delay),"readout_delay_fixture");delay->DelayTime=.003;});
    EXPECT_FALSE(result.captureComplete);EXPECT_FALSE(result.reasons.empty());
}
TEST_F(AxoneReadoutCheck, DetectsMissingTickAndRootReset){
    EvaluationPattern();readout.Begin(bindings,EvaluationRequest());model->Calculate();ASSERT_TRUE(readout.Observe());
    environment->IncreaseModelTimeByStep();environment->IncreaseModelTimeByStep();model->Calculate();EXPECT_FALSE(readout.Observe());
    const auto missed=readout.Finish();EXPECT_FALSE(missed.captureComplete);RecordReadout(missed,"missing_tick");
    Reset();readout.Begin(bindings,EvaluationRequest());model->Reset();model->Calculate();EXPECT_FALSE(readout.Observe());
    const auto reset=readout.Finish();EXPECT_FALSE(reset.captureComplete);RecordReadout(reset,"unexpected_reset");
}
TEST_F(AxoneReadoutCheck, IncompleteWindowSinkFailureAndReusedTrialRemainInvalid){
    EvaluationPattern();const auto request=EvaluationRequest();readout.Begin(bindings,request);model->Calculate();ASSERT_TRUE(readout.Observe());
    const auto partial=readout.Finish();EXPECT_FALSE(partial.captureComplete);RecordReadout(partial,"partial_window");
    Reset();EXPECT_THROW(readout.Begin(bindings,request),std::invalid_argument);auto failing=EvaluationRequest();
    failing.onSample=[](const AxoneNativeSample&){throw std::runtime_error("readout_fixture_sink_failure");};
    readout.Begin(bindings,failing);model->Calculate();EXPECT_FALSE(readout.Observe());
    const auto failed=readout.Finish();EXPECT_FALSE(failed.captureComplete);RecordReadout(failed,"sink_failure");
}

void ArchiveBytes(const QString& path,const QByteArray& bytes){
    QFile file(path);Need(file.open(QIODevice::WriteOnly|QIODevice::NewOnly) && file.write(bytes)==bytes.size() && file.flush(),"axone_archive_write");
}
QByteArray ArchiveRead(const QString& path){QFile file(path);Need(file.open(QIODevice::ReadOnly),"axone_archive_read");return file.readAll();}
QJsonObject ArchiveJson(const QString& path){
    QJsonParseError error;const auto document=QJsonDocument::fromJson(ArchiveRead(path),&error);
    Need(error.error==QJsonParseError::NoError && document.isObject(),"axone_archive_json");return document.object();
}
QString BytesSha(const QByteArray& bytes){return QString::fromLatin1(QCryptographicHash::hash(bytes,QCryptographicHash::Sha256).toHex());}
class AxoneNetworkArchiveCheck:public AxoneReadoutCheck {
protected:
    void Overlay(){
        EvaluationPattern();auto delay=tree->GetComponentL<NAxoneDelay>("First.Delay1",true);Need(bool(delay),"archive_delay");delay->DelayTime=.007;
        auto channel=receiver->GetComponentL<NPulseChannel>("Dendrite1_1.ExcChannel",true);Need(bool(channel),"archive_channel");channel->Capacity=2.5e-9;
        auto synapse=receiver->GetComponentL<NPulseSynapseCommon>("Dendrite2_1.ExcSynapse1",true);Need(bool(synapse),"archive_synapse");synapse->Resistance=43e6;
        const auto marker=model->OperationFailureSequence();model->Init();Reset();Need(!model->HasOperationFailureSince(marker),"archive_overlay_init");
    }
    QJsonObject Export(){
        return NmsdkTools::ExportAxoneNetworkArchive(bindings,QJsonObject{{"run_id","manual_overlay_archive_engineering"}});
    }
    void Cold(unsigned frequency=2000){
        if(model)model->BreakLinks();environment->DestroyModel();model=0;dataset=0;source=0;tree=0;receiver=0;
        bindings.network=0;bindings.dataset=0;bindings.tree=0;bindings.receiver=0;bindings.paths.clear();
        Need(environment->CreateModel("NModel"),"archive_new_model");model=dynamic_pointer_cast<UNet>(environment->GetModel());Need(bool(model),"archive_new_net");
        model->SetGlobalTimeStep(frequency);environment->GetTime().SetTime(0);Need(!model->IsInit() && model->GetNumComponents()==0,"archive_cold_owner");
    }
    void Import(const QJsonObject& archive){
        auto loaded=NmsdkTools::ImportAxoneNetworkArchive(archive,*model);bindings=loaded;
        dataset=bindings.dataset;tree=bindings.tree;receiver=bindings.receiver;
        source=dataset->GetComponentL<NPulseGeneratorTransit>("Generator1",true);Need(bool(source),"archive_imported_generator");
    }
    QString ArtifactDirectory(){
        if(const auto output=std::getenv("TIMELEARNER_EXECUTION_OUTPUT")){
            const auto folder=QDir(QString::fromLocal8Bit(output)).filePath("AxoneNativeProbe/"+QString::fromLatin1(::testing::UnitTest::GetInstance()->current_test_info()->name()));
            Need(QDir().mkpath(folder),"archive_artifact_directory");return folder;
        }
        return {};
    }
};
TEST_F(AxoneNetworkArchiveCheck, ExportLeavesLiveObjectsParametersAndClockUnchanged){
    Overlay();const auto before=NmsdkTools::IdentifyModel(model.Get());const auto life=model->ObserveLifecycle();const auto clock=environment->GetTime().GetTime();
    auto oldSource=source;auto oldTree=tree;auto oldReceiver=receiver;const auto archive=Export();
    EXPECT_EQ(NmsdkTools::IdentifyModel(model.Get()),before);EXPECT_TRUE(life.IsCurrent());EXPECT_EQ(environment->GetTime().GetTime(),clock);
    EXPECT_EQ(source,oldSource);EXPECT_EQ(tree,oldTree);EXPECT_EQ(receiver,oldReceiver);
    EXPECT_EQ(archive["training_attested"],QJsonValue(false));EXPECT_EQ(archive["dynamic_checkpoint"],QJsonValue(false));
    Save("archive.json",QJsonDocument(archive).toJson());Save("export-check.json",QJsonDocument(QJsonObject{{"kind","axone_network_export_check"},
        {"before",before},{"after",NmsdkTools::IdentifyModel(model.Get())},{"native_lifecycle_unchanged",life.IsCurrent()},
        {"clock_unchanged",environment->GetTime().GetTime()==clock},{"training_performed",false}}).toJson());
}
TEST_F(AxoneNetworkArchiveCheck, SameStorageRoundtripPreservesWholeGraphAndEveryActualSample){
    Overlay();const auto archive=Export();Save("archive.json",QJsonDocument(archive).toJson());
    const auto original=RunReadout(EvaluationRequest(),"before_import");ASSERT_TRUE(original.captureComplete);const auto raw=lastReadoutCsv;
    Cold();Import(archive);const auto importedIdentity=NmsdkTools::IdentifyModel(model.Get());
    EXPECT_EQ(importedIdentity,archive["graph"].toObject()["identity"].toObject());
    const auto imported=RunReadout(EvaluationRequest(),"after_import");ASSERT_TRUE(imported.captureComplete);EXPECT_EQ(lastReadoutCsv,raw);
    Save("roundtrip-check.json",QJsonDocument(QJsonObject{{"kind","axone_network_roundtrip_check"},{"schema_version",1},
        {"archive_sha256",archive["sha256"]},{"imported_identity",importedIdentity},{"all_raw_samples_equal",lastReadoutCsv==raw},
        {"samples_per_window",601},{"training_performed",false},{"fresh_process",false}}).toJson());
}
TEST_F(AxoneNetworkArchiveCheck, CorruptOuterOrNativeDigestAndUnknownFieldsRejectBeforeLoadingOwner){
    Overlay();const auto archive=Export();Cold();QJsonArray rejected;
    for(int mode=0;mode<3;++mode){auto broken=archive;
        if(mode==0)broken["sha256"]="unverified";
        if(mode==1){broken["unexpected"]=true;broken.remove("sha256");broken["sha256"]=NmsdkTools::CanonicalModelDataSha256(broken);}
        if(mode==2){auto graph=broken["graph"].toObject();graph["native_xml"]=graph["native_xml"].toString()+" ";broken["graph"]=graph;
            broken.remove("sha256");broken["sha256"]=NmsdkTools::CanonicalModelDataSha256(broken);}
        try{auto unexpected=NmsdkTools::ImportAxoneNetworkArchive(broken,*model);FAIL()<<"corrupt network archive accepted";}
        catch(const NmsdkTools::ModelArchiveError& error){rejected.append(QJsonObject{{"mode",mode},{"reason",QString::fromStdString(error.code)}});}
        EXPECT_EQ(model->GetNumComponents(),0);EXPECT_FALSE(model->IsInit());
    }
    Save("rejections.json",QJsonDocument(QJsonObject{{"kind","axone_network_archive_rejections"},{"rows",rejected},{"owner_children",model->GetNumComponents()}}).toJson());
}
TEST_F(AxoneNetworkArchiveCheck, RefusesPopulatedWrongClockAndInitializedImportOwners){
    Overlay();const auto archive=Export();const auto before=NmsdkTools::IdentifyModel(model.Get());
    EXPECT_THROW(NmsdkTools::ImportAxoneNetworkArchive(archive,*model),NmsdkTools::ModelArchiveError);EXPECT_EQ(NmsdkTools::IdentifyModel(model.Get()),before);
    Cold(4000);EXPECT_THROW(NmsdkTools::ImportAxoneNetworkArchive(archive,*model),NmsdkTools::ModelArchiveError);EXPECT_EQ(model->GetNumComponents(),0);
    model->SetGlobalTimeStep(2000);model->Init();ASSERT_TRUE(model->IsInit());
    EXPECT_THROW(NmsdkTools::ImportAxoneNetworkArchive(archive,*model),NmsdkTools::ModelArchiveError);EXPECT_EQ(model->GetNumComponents(),0);
}
TEST_F(AxoneNetworkArchiveCheck, TransfersDerivedImagesAndAllSignalsIntoFreshNativeProcess){
    Overlay();const auto archive=Export();const auto original=RunReadout(EvaluationRequest(),"before_child");ASSERT_TRUE(original.captureComplete);
    QTemporaryDir temporary;ASSERT_TRUE(temporary.isValid());const auto artifacts=ArtifactDirectory();const auto folder=artifacts.isEmpty()?temporary.path():artifacts;
    const auto package=folder+"/archive.json",expected=folder+"/expected.csv",actual=folder+"/child.csv",verification=folder+"/child-result.json";
    ArchiveBytes(package,QJsonDocument(archive).toJson());ArchiveBytes(expected,QByteArray::fromStdString(lastReadoutCsv));
    const auto childOutput=folder+"/fresh-child";ASSERT_TRUE(QDir().mkdir(childOutput));
    QProcess child;auto childEnvironment=QProcessEnvironment::systemEnvironment();
    childEnvironment.insert("TIMELEARNER_EXECUTION_OUTPUT",childOutput);childEnvironment.insert("TIMELEARNER_COMPOSITE_OUTPUT",childOutput+"/native-composite");
    childEnvironment.insert("AXONE_NETWORK_ARCHIVE_CHILD_INPUT",package);childEnvironment.insert("AXONE_NETWORK_ARCHIVE_CHILD_EXPECTED",expected);
    childEnvironment.insert("AXONE_NETWORK_ARCHIVE_CHILD_CSV",actual);childEnvironment.insert("AXONE_NETWORK_ARCHIVE_CHILD_RESULT",verification);
    child.setProcessEnvironment(childEnvironment);child.setProgram(QString::fromStdString(NmsdkTests::PulseLibTestExecutable()));
    child.setArguments({"--gtest_filter=AxoneNetworkArchiveProcess.FreshImport"});child.setProcessChannelMode(QProcess::MergedChannels);child.start();
    ASSERT_TRUE(child.waitForStarted(10000));if(!child.waitForFinished(120000)){child.kill();child.waitForFinished(5000);FAIL()<<"owned network archive child timed out";}
    const auto log=child.readAll();ArchiveBytes(folder+"/child.log",log);ASSERT_EQ(child.exitStatus(),QProcess::NormalExit)<<log.constData();ASSERT_EQ(child.exitCode(),0)<<log.constData();
    const auto result=ArchiveJson(verification);EXPECT_TRUE(result["complete"].toBool());EXPECT_GT(result["missing_derived_images_before"].toInt(),0);
    EXPECT_NE(result["pid"].toDouble(),double(QCoreApplication::applicationPid()));EXPECT_EQ(ArchiveRead(actual),ArchiveRead(expected));
}
TEST(AxoneNetworkArchiveProcess, FreshImport){
    const auto input=std::getenv("AXONE_NETWORK_ARCHIVE_CHILD_INPUT");if(!input)GTEST_SKIP()<<"Only the declared parent invokes this fresh process";
    const auto expectedPath=std::getenv("AXONE_NETWORK_ARCHIVE_CHILD_EXPECTED"),csvPath=std::getenv("AXONE_NETWORK_ARCHIVE_CHILD_CSV"),resultPath=std::getenv("AXONE_NETWORK_ARCHIVE_CHILD_RESULT");
    ASSERT_TRUE(expectedPath && csvPath && resultPath);const auto archive=ArchiveJson(QString::fromLocal8Bit(input));
    const auto& core=NmsdkTests::InitEngineForPulseLibTests();auto environment=core.environment;int missing=0;
    for(const auto& entry:archive["class_definitions"].toArray()){const auto definition=entry.toObject();const auto name=definition["name"].toString();
        if(name.startsWith("AxoneNativeProbe_") || name.startsWith("AxoneNativeStable_") ||
           name.startsWith("AxoneManaged_") || name.startsWith("AxoneManagedStable_")){ASSERT_FALSE(core.storage->CheckClass(name.toStdString()));++missing;}}
    ASSERT_GT(missing,0);environment->DestroyModel();environment->SetUseIndTimeStepFlag(false);ASSERT_TRUE(environment->CreateModel("NModel"));
    auto model=dynamic_pointer_cast<UNet>(environment->GetModel());ASSERT_TRUE(model);model->SetGlobalTimeStep(2000);environment->GetTime().SetTime(0);
    auto bindings=NmsdkTools::ImportAxoneNetworkArchive(archive,*model);AxoneNativeReadout readout;AxoneNativeReadoutRequest request;
    request.runId="fresh_network_import";request.trialId="readout0";request.endTick=600;request.sourceIsi={.01,.04,.08};
    const auto physical=archive["physical_identity"].toObject();request.expectedTreeSha256=physical["tree_sha256"].toString().toStdString();
    request.expectedReceiverSha256=physical["receiver_sha256"].toString().toStdString();
    std::ostringstream csv;csv.imbue(std::locale::classic());csv<<std::setprecision(17)<<"tick,time,source,path1,path2,soma1,soma2,lt_input,neuron_output\n";
    request.onSample=[&](const AxoneNativeSample& sample){csv<<sample.tick<<','<<sample.time<<','<<sample.source;
        for(double value:sample.terminals)csv<<','<<value;for(double value:sample.somas)csv<<','<<value;csv<<','<<sample.decisionPotential<<','<<sample.neuronOutput<<'\n';};
    readout.Begin(bindings,request);for(unsigned tick=0;tick<=600;++tick){model->Calculate();ASSERT_TRUE(readout.Observe());environment->IncreaseModelTimeByStep();}
    const auto result=readout.Finish();ASSERT_TRUE(result.captureComplete);const auto bytes=QByteArray::fromStdString(csv.str());
    const auto expected=ArchiveRead(QString::fromLocal8Bit(expectedPath));EXPECT_EQ(bytes,expected);ArchiveBytes(QString::fromLocal8Bit(csvPath),bytes);
    ArchiveBytes(QString::fromLocal8Bit(resultPath),QJsonDocument(QJsonObject{{"kind","axone_network_fresh_process_replay"},{"schema_version",1},
        {"complete",result.captureComplete && bytes==expected},{"samples",int(result.samples)},{"archive_sha256",archive["sha256"]},
        {"pid",double(QCoreApplication::applicationPid())},{"missing_derived_images_before",missing},{"csv_sha256",BytesSha(bytes)},
        {"imported_identity",NmsdkTools::IdentifyModel(model.Get())},{"tree_identity",result.treeModelIdentity},
        {"receiver_identity",result.receiverModelIdentity},{"training_performed",false},{"training_attested",false}}).toJson());
    model->BreakLinks();environment->DestroyModel();
}
}

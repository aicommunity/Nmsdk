#include <gtest/gtest.h>
#include "TimeLearner/AxoneNativeProbe.h"
#include "TimeLearner/AxoneNativeReadout.h"
#include "TimeLearner/AxoneNetworkArchive.h"
#include "TimeLearner/NativeModelBuilder.h"
#include "TimeLearner/NativeModelEditor.h"
#include "TimeLearner/StorageProfiles.h"
#include "TimeLearner/ProbeEvidenceJson.h"
#include "TimeLearner/ModelIdentity.h"
#include "TimeLearner/AxoneTreeAttachment.h"
#include "NPulseLTZone.h"
#include "NPulseChannel.h"
#include "NAxoneDelay.h"
#include "NNeuronAxoneTimeLearner.h"
#include "../../../Rdk/Core/Engine/UClassImageRegistry.h"
#include "../Support/ConsoleLikeInit.h"
#include <QJsonArray>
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
    RegisterClassImage(storage,image,UEPtr<UContainer>(source.Get()));
    const auto attach=[&](UEPtr<NPulseGeneratorTransit> node){
        node->Name="PooledGuardSource";node->SetEnvironment(environment);node->SetGlobalTimeStep(2000);
        UEPtr<UContainer> base=node.Get();Need(model->AddComponent(base)!=ForbiddenId,"guard_pool_attach");
        node->Build();node->Init();node->Reset();
    };
    auto pooled=dynamic_pointer_cast<NPulseGeneratorTransit>(storage->TakeObject(image));ASSERT_TRUE(pooled);attach(pooled);
    NmsdkTools::OneShotPulseSourceGuard guard;guard.Capture(pooled.Get());
    const auto address=pooled.Get();const auto identity=pooled->ObserveIdentity();
    const auto ownerLife=model->ObserveLifecycle();const auto before=NmsdkTools::IdentifyModel(pooled.Get());
    model->DelComponent(pooled.Get(),true);pooled=0;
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
    probe.Begin(bindings,Request());source->Amplitude=std::nextafter(amplitude,2.);
    model->Calculate();EXPECT_FALSE(probe.Observe());auto result=probe.Finish();Record(result,"one_ulp_source");
    EXPECT_FALSE(result.captureComplete);source->Amplitude=amplitude;
    Reset();probe.Begin(bindings,Request());model->Calculate();source->Frequency=17.;
    EXPECT_FALSE(probe.Observe());result=probe.Finish();Record(result,"wrong_frequency");EXPECT_FALSE(result.captureComplete);
    Reset();probe.Begin(bindings,Request());model->Calculate();source->Delay=.1;
    EXPECT_FALSE(probe.Observe());result=probe.Finish();Record(result,"wrong_delay");EXPECT_FALSE(result.captureComplete);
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
    readout.Begin(bindings,EvaluationRequest());model->Calculate();
    source->AvgInterval=std::nextafter(old,std::numeric_limits<double>::infinity());
    EXPECT_FALSE(readout.Observe());auto result=readout.Finish();EXPECT_FALSE(result.captureComplete);RecordReadout(result,"one_ulp_source");
    source->AvgInterval=old;Reset();readout.Begin(bindings,EvaluationRequest());model->Calculate();source->Frequency=17.;
    EXPECT_FALSE(readout.Observe());result=readout.Finish();EXPECT_FALSE(result.captureComplete);RecordReadout(result,"wrong_frequency");
    Reset();readout.Begin(bindings,EvaluationRequest());model->Calculate();source->Delay=.1;
    EXPECT_FALSE(readout.Observe());result=readout.Finish();EXPECT_FALSE(result.captureComplete);RecordReadout(result,"wrong_delay");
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
class AxoneTreeAttachmentCheck:public AxoneReadoutCheck {
protected:
    void TearDown()override{
        if(model)for(int i=0;i<model->GetNumComponents();++i)
            if(auto controller=dynamic_cast<NNeuronAxoneTimeLearner*>(model->GetComponentByIndex(i).Get()))controller->CancelSession("attachment_fixture_teardown");
        if(tree && tree->HasAttachmentFailure())tree->Default();
        AxoneReadoutCheck::TearDown();
    }
    NmsdkTools::ModelBoundarySources Ports(){return {{&source->Output,"source"}};}
    QJsonObject Snapshot(){return NmsdkTools::IdentifyModel(tree.Get(),Ports());}
    AxoneTreeAttachmentRequest Addition(const std::string& prefix="B",const std::string& carrier="NAxoneChainAndDelay"){
        QJsonParseError error;auto document=QJsonDocument::fromJson(QByteArray::fromStdString(tree->Topology.GetData()),&error).object();
        Need(error.error==QJsonParseError::NoError,"attachment_fixture_topology");
        auto sections=document["sections"].toArray();auto ports=document["ports"].toObject();const auto parent=sections[0].toObject()["id"].toString();
        const auto topology=NAxoneTreeChain::ParseTopology(tree->Topology.GetData());auto old=tree->GetPortComponent(topology.ports.begin()->first);
        AxoneAttachmentProfile profile;
        if(auto chain=dynamic_pointer_cast<NAxoneChainAndDelay>(old))profile={chain->MembraneClassName.GetData(),chain->LTZoneClassName.GetData(),chain->PosGeneratorClassName.GetData()};
        else if(auto chain=dynamic_pointer_cast<NAxoneChain>(old))profile={chain->MembraneClassName.GetData(),chain->LTZoneClassName.GetData(),chain->PosGeneratorClassName.GetData()};
        else Need(false,"attachment_fixture_profile");
        AxoneTreeAttachmentRequest request;request.boundarySources=Ports();request.maximumNewNodes=16;request.maximumNewDelaySamples=1024;
        for(int i=1;i<=2;++i){const auto id=prefix+std::to_string(i);QJsonObject section{{"id",QString::fromStdString(id)},
            {"parent",parent},{"attach_segment",1},{"carrier",QString::fromStdString(carrier)},{"segments",3}};
            if(carrier=="NAxoneChainAndDelay")section["internode_delay_s"]=.002;
            sections.append(section);ports[QString::fromStdString(id)]=QString::fromStdString(id);request.newSectionProfiles[id]=profile;
        }
        document["sections"]=sections;document["ports"]=ports;
        request.proposedTopology=QJsonDocument(document).toJson(QJsonDocument::Compact).toStdString();return request;
    }
    void RecordAttachment(const AxoneTreeAttachmentResult& result,const std::string& artifact,QJsonObject extra={}){
        QJsonArray ids;for(const auto& id:result.addedSections)ids.append(QString::fromStdString(id));
        extra.insert("kind","axone_tree_attachment_check");extra.insert("schema_version",1);
        extra.insert("status",int(result.status));extra.insert("reason",QString::fromStdString(result.reason));
        extra.insert("tree_identity_revoked",result.treeIdentityRevoked);extra.insert("rollback_verified",result.rollbackVerified);
        extra.insert("added_sections",ids);extra.insert("before_identity",result.beforeIdentity);extra.insert("after_identity",result.afterIdentity);
        extra.insert("before_network_identity",result.beforeNetworkIdentity);extra.insert("after_network_identity",result.afterNetworkIdentity);
        extra.insert("training_performed",false);Save(artifact+".json",QJsonDocument(extra).toJson());
    }
    std::string Capture(const std::string& artifact,const std::vector<std::string>& additional={}){
        auto request=EvaluationRequest();request.sourceIsi={.01,.08};Reset();std::ostringstream csv,extras;
        csv.imbue(std::locale::classic());extras.imbue(std::locale::classic());csv<<std::setprecision(17)
            <<"tick,time,source,path1,path2,soma1,soma2,lt_input,neuron_output\n";
        extras<<std::setprecision(17)<<"tick,time,source";for(const auto& port:additional)extras<<','<<port;extras<<'\n';
        request.onSample=[&](const AxoneNativeSample& s){csv<<s.tick<<','<<s.time<<','<<s.source;
            for(double x:s.terminals)csv<<','<<x;for(double x:s.somas)csv<<','<<x;csv<<','<<s.decisionPotential<<','<<s.neuronOutput<<'\n';
            extras<<s.tick<<','<<s.time<<','<<s.source;
            for(const auto& port:additional){const auto& value=tree->GetPortComponent(port)->Output.GetData();Need(value.GetSize()==1,"attachment_scalar_terminal");extras<<','<<value(0,0);}extras<<'\n';
        };
        readout.Begin(bindings,request);const auto marker=model->OperationFailureSequence();
        for(unsigned tick=0;tick<=600;++tick){model->Calculate();Need(!model->HasOperationFailureSince(marker) && readout.Observe(),"attachment_readout_invalid");environment->IncreaseModelTimeByStep();}
        const auto result=readout.Finish();Need(result.captureComplete && result.samples==601,"attachment_readout_incomplete");RecordReadout(result,artifact);
        Save(artifact+".csv",QByteArray::fromStdString(csv.str()));Save(artifact+"-additional.csv",QByteArray::fromStdString(extras.str()));return csv.str();
    }
    UEPtr<NNeuronAxoneTimeLearner> Controller(){
        auto controller=dynamic_pointer_cast<NNeuronAxoneTimeLearner>(storage->TakeObject("NNeuronAxoneTimeLearner"));Need(controller,"attachment_controller_factory");
        controller->Name="AttachmentTrainer";controller->SetEnvironment(environment);controller->SetGlobalTimeStep(2000);
        UEPtr<UContainer> base=controller.Get();Need(model->AddComponent(base)!=ForbiddenId,"attachment_controller_owner");
        controller->PathBindings=R"({"schema_version":1,"paths":[{"port":"first","membrane":"Dendrite1_1","internode":1},{"port":"last","membrane":"Dendrite2_1","internode":1}]})";
        controller->Init();return controller;
    }
    void RejectUnchanged(const AxoneTreeAttachmentRequest& request,const std::string& artifact){
        const auto before=Snapshot();const auto identity=tree->ObserveIdentity();const auto result=AxoneTreeAttachment::Append(*tree,request);
        EXPECT_EQ(result.status,AxoneTreeAttachmentStatus::Rejected)<<result.reason;EXPECT_TRUE(identity.IsCurrent());EXPECT_EQ(Snapshot(),before);
        RecordAttachment(result,artifact,{{"tree_identity_preserved",identity.IsCurrent()},{"source_calculated",false}});
    }
};
TEST_F(AxoneTreeAttachmentCheck, MeasuresActualOldPacketBeforeAndAfterAppendingPrivateLeaves){
    const auto before=Capture("before");auto first=tree->GetPortComponent("first");auto last=tree->GetPortComponent("last");
    const auto firstIdentity=first->ObserveIdentity(),oldTree=tree->ObserveIdentity();const auto result=AxoneTreeAttachment::Append(*tree,Addition());
    ASSERT_EQ(result.status,AxoneTreeAttachmentStatus::Applied)<<result.reason;
    EXPECT_EQ(tree->GetPortComponent("first"),first);EXPECT_EQ(tree->GetPortComponent("last"),last);
    EXPECT_TRUE(firstIdentity.IsCurrent());EXPECT_FALSE(oldTree.IsCurrent());
    const auto after=Capture("after",{"B1","B2"});
    RecordAttachment(result,"attachment",{{"old_packet_bytes_equal",before==after},{"source_m",2},{"windows",2}});
}
TEST_F(AxoneTreeAttachmentCheck, AppendsUnmyelinatedSectionsWithExplicitProfiles){
    const auto before=Capture("before");const auto result=AxoneTreeAttachment::Append(*tree,Addition("B","NAxoneChain"));
    ASSERT_EQ(result.status,AxoneTreeAttachmentStatus::Applied)<<result.reason;
    EXPECT_TRUE(dynamic_pointer_cast<NAxoneChain>(tree->GetPortComponent("B1")));
    const auto after=Capture("after",{"B1","B2"});RecordAttachment(result,"attachment",{{"old_packet_bytes_equal",before==after},{"source_m",2},{"windows",2}});
}
TEST_F(AxoneTreeAttachmentCheck, AddsAnotherGroupWithoutReservingTheFinalReceiverCount){
    const auto before=Capture("before");const auto first=AxoneTreeAttachment::Append(*tree,Addition("B"));
    ASSERT_EQ(first.status,AxoneTreeAttachmentStatus::Applied)<<first.reason;auto b=tree->GetPortComponent("B1");const auto use=b->ObserveIdentity();
    const auto middle=Capture("middle",{"B1","B2"});const auto second=AxoneTreeAttachment::Append(*tree,Addition("C"));
    ASSERT_EQ(second.status,AxoneTreeAttachmentStatus::Applied)<<second.reason;EXPECT_EQ(tree->GetPortComponent("B1"),b);EXPECT_TRUE(use.IsCurrent());
    const auto after=Capture("after",{"B1","B2","C1","C2"});
    RecordAttachment(first,"attachment-first",{{"old_packet_bytes_equal",before==middle},{"source_m",2},{"windows",3}});
    RecordAttachment(second,"attachment-second",{{"old_packet_bytes_equal",before==after},{"source_m",2},{"windows",3}});
}
TEST_F(AxoneTreeAttachmentCheck, ActiveTerminalDelayLeaseBlocksStructuralChanges){
    auto controller=Controller();controller->BeginSession("attachment_lease");ASSERT_TRUE(NNeuronAxoneTimeLearner::HasActiveTerminalDelayLeases(*tree));
    RejectUnchanged(Addition(),"leased");controller->CancelSession("attachment_boundary");
    ASSERT_FALSE(NNeuronAxoneTimeLearner::HasActiveTerminalDelayLeases(*tree));const auto result=AxoneTreeAttachment::Append(*tree,Addition());
    EXPECT_EQ(result.status,AxoneTreeAttachmentStatus::Applied)<<result.reason;RecordAttachment(result,"unleased",{{"source_calculated",false}});
}
TEST_F(AxoneTreeAttachmentCheck, RejectsGrowthOfAnOldSectionBeforeMutation){
    auto request=Addition();auto doc=QJsonDocument::fromJson(QByteArray::fromStdString(request.proposedTopology)).object();
    auto sections=doc["sections"].toArray();auto stem=sections[0].toObject();stem["segments"]=2;sections[0]=stem;doc["sections"]=sections;
    request.proposedTopology=QJsonDocument(doc).toJson(QJsonDocument::Compact).toStdString();RejectUnchanged(request,"old-growth");
}
TEST_F(AxoneTreeAttachmentCheck, RejectsRebindingOfAnExistingPortBeforeMutation){
    auto request=Addition();auto doc=QJsonDocument::fromJson(QByteArray::fromStdString(request.proposedTopology)).object();
    auto ports=doc["ports"].toObject();ports["first"]="Last";doc["ports"]=ports;
    request.proposedTopology=QJsonDocument(doc).toJson(QJsonDocument::Compact).toStdString();RejectUnchanged(request,"old-port");
}
TEST_F(AxoneTreeAttachmentCheck, RejectsMissingProfilesAndDeclaredResourceLimits){
    auto request=Addition();request.newSectionProfiles.clear();RejectUnchanged(request,"missing-profile");
    request=Addition();request.newSectionProfiles["B1"].membraneClass="MissingAttachmentMembrane";RejectUnchanged(request,"missing-profile-class");
    request=Addition();request.maximumNewNodes=1;RejectUnchanged(request,"node-budget");
    request=Addition();request.maximumNewDelaySamples=1;RejectUnchanged(request,"fifo-budget");
}
TEST_F(AxoneTreeAttachmentCheck, ParticipantRefusalRestoresTheOldPhysicalPacketAndRevokesAuthority){
    const auto before=Capture("before");const auto identity=tree->ObserveIdentity();
    const auto result=AxoneTreeAttachment::Append(*tree,Addition(),[](const auto& preview){return false;});
    ASSERT_EQ(result.status,AxoneTreeAttachmentStatus::RolledBack)<<result.reason;ASSERT_TRUE(result.rollbackVerified);EXPECT_FALSE(identity.IsCurrent());
    const auto after=Capture("after");EXPECT_EQ(before,after);
    RecordAttachment(result,"attachment",{{"old_packet_bytes_equal",before==after},{"source_m",2},{"windows",2}});
}
TEST_F(AxoneTreeAttachmentCheck, ParticipantExceptionRestoresConnectionsAndActualSamples){
    const auto before=Capture("before");const auto result=AxoneTreeAttachment::Append(*tree,Addition(),[](const auto&)->bool{throw std::runtime_error("participant_exception");});
    ASSERT_EQ(result.status,AxoneTreeAttachmentStatus::RolledBack)<<result.reason;ASSERT_TRUE(result.rollbackVerified);
    const auto after=Capture("after");EXPECT_EQ(before,after);
    RecordAttachment(result,"attachment",{{"old_packet_bytes_equal",before==after},{"source_m",2},{"windows",2}});
}
TEST_F(AxoneTreeAttachmentCheck, RejectsReentrantCalculationAndNewControllerDuringApproval){
    auto controller=Controller();const auto topology=tree->Topology.GetData();bool calculation=false,assignment=false,authority=false;
    const auto result=AxoneTreeAttachment::Append(*tree,Addition(),[&](const auto&){
        try{tree->Calculate();}catch(const std::exception&){calculation=true;}
        try{tree->Topology=topology;}catch(const std::exception&){assignment=true;}
        try{controller->BeginSession("reentrant_attachment");}catch(const std::exception&){authority=true;}
        return calculation && assignment && authority;
    });
    EXPECT_EQ(result.status,AxoneTreeAttachmentStatus::Applied)<<result.reason;
    RecordAttachment(result,"attachment",{{"calculation_rejected",calculation},{"topology_assignment_rejected",assignment},{"controller_rejected",authority},{"source_calculated",false}});
}
TEST_F(AxoneTreeAttachmentCheck, FailedRollbackBlocksCalculationUntilExplicitFactoryReset){
    auto delay=tree->GetComponentL<NAxoneDelay>("First.Delay1",true);ASSERT_TRUE(delay);
    const auto result=AxoneTreeAttachment::Append(*tree,Addition(),[&](const auto&){delay->DelayTime=delay->DelayTime.GetData()+.001;delay->Build();return true;});
    ASSERT_EQ(result.status,AxoneTreeAttachmentStatus::Inconsistent)<<result.reason;EXPECT_FALSE(result.rollbackVerified);
    EXPECT_TRUE(tree->HasAttachmentFailure());EXPECT_THROW(tree->Calculate(),std::exception);EXPECT_THROW(tree->Reset(),std::exception);
    tree->Default();tree->Init();EXPECT_FALSE(tree->HasAttachmentFailure());EXPECT_NO_THROW(tree->Calculate());
    RecordAttachment(result,"attachment",{{"factory_reset_recovered",!tree->HasAttachmentFailure()},{"source_calculated",false},{"standalone_tree_calculations",1}});
}
TEST_F(AxoneTreeAttachmentCheck, ForeignOldTerminalListenerLeavesTheFailureExplicit){
    auto listener=dynamic_pointer_cast<NAxoneDelay>(storage->TakeObject("NAxoneDelay"));ASSERT_TRUE(listener);
    listener->Name="ForeignAttachmentListener";listener->SetEnvironment(environment);listener->SetGlobalTimeStep(2000);
    UEPtr<UContainer> base=listener.Get();ASSERT_NE(model->AddComponent(base),ForbiddenId);listener->Init();
    const auto result=AxoneTreeAttachment::Append(*tree,Addition(),[&](const auto&){
        return model->CreateLink("Axon.First","Output","ForeignAttachmentListener","Input");
    });
    EXPECT_EQ(result.status,AxoneTreeAttachmentStatus::Inconsistent)<<result.reason;EXPECT_TRUE(tree->HasAttachmentFailure());
    EXPECT_THROW(tree->Calculate(),std::exception);RecordAttachment(result,"attachment",{{"external_participant_not_rolled_back",true},{"source_calculated",false}});
}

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

#include <gtest/gtest.h>
#include "TimeLearner/AxoneNativeProbe.h"
#include "TimeLearner/AxoneNativeReadout.h"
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
#include <QJsonArray>
#include <QJsonDocument>
#include <QDir>
#include <QFile>
#include <cstdlib>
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
        const auto result=readout.Finish();Save(artifact+".csv",QByteArray::fromStdString(csv.str()));RecordReadout(result,artifact);return result;
    }
};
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
}

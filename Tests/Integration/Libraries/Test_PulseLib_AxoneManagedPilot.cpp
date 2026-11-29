#include <gtest/gtest.h>
#include "TimeLearner/AxoneNativeModelBuilder.h"
#include "TimeLearner/StorageProfiles.h"
#include "TimeLearner/ModelIdentity.h"
#include "TimeLearner/ProbeEvidenceJson.h"
#include "NPulseLTZone.h"
#include "NPulseSynapseCommon.h"
#include "../../../Rdk/Core/Engine/UClassImageRegistry.h"
#include "../Support/ConsoleLikeInit.h"
#include "AxoneHistoricalTargets.inc"
#include <QDir>
#include <QFile>
#include <QJsonArray>
#include <QJsonDocument>
#include <cmath>
#include <cstdlib>
#include <iomanip>
#include <locale>
#include <sstream>
#include <stdexcept>

namespace {
using namespace RDK;using namespace NMSDK;using namespace NMSDK::TimeLearner;
constexpr unsigned Frequency=20000,EndTick=30000,Budget=128;
void Need(bool value,const char* reason){if(!value)throw std::runtime_error(reason);}
struct PilotCase {int spanMs;double receiverCapacity;std::string id;};
const std::vector<PilotCase> Cases{{25,1e-9,"span25_c1000pf"},{25,25e-12,"span25_c25pf"},
    {480,1e-9,"span480_c1000pf"},{480,25e-12,"span480_c25pf"}};
class AxoneManagedBuilderCheck:public ::testing::Test {
protected:
    UEPtr<UStorage> storage;UEPtr<UEnvironment> environment;UEPtr<UNet> model;ULongTime originalTime=0;
    AxoneNativeModelBuildResult built;
    void SetUp()override{
        const auto& core=NmsdkTests::InitEngineForPulseLibTests();storage=core.storage;environment=core.environment;
        ASSERT_TRUE(storage);ASSERT_TRUE(environment);originalTime=environment->GetTime().GetTime();environment->DestroyModel();
        environment->SetUseIndTimeStepFlag(false);ASSERT_TRUE(environment->CreateModel("NModel"));
        model=dynamic_pointer_cast<UNet>(environment->GetModel());ASSERT_TRUE(model);model->SetGlobalTimeStep(Frequency);environment->GetTime().SetTime(0);
    }
    void TearDown()override{
        if(built.trainer)built.trainer->CancelSession("pilot_teardown");if(model)model->BreakLinks();
        if(environment){environment->DestroyModel();environment->GetTime().SetTime(originalTime);}
    }
    AxoneNativeModelSpec Specification(const PilotCase& c){
        const std::string name="AxonePilot_"+std::string(::testing::UnitTest::GetInstance()->current_test_info()->test_suite_name())+"_"+c.id;
        // Class image IDs permit neither '/' nor parameterized suite punctuation.
        std::string safe=name;for(char& ch:safe)if(ch=='/' || ch=='.')ch='_';
        StorageProfileSpec p;p.name=safe;p.neuronBaseClass="NSPNeuronGen";p.frequencyHz=Frequency;
        p.initialThreshold=1.;p.body.feedbackGain=2.;p.body.excChannel.capacity=c.receiverCapacity;p.body.inhChannel.capacity=c.receiverCapacity;
        const auto images=RegisterStorageProfile(storage,environment,p);
        auto zone=dynamic_pointer_cast<NPulseLTZone>(storage->TakeObject("NPLTZone"));Need(bool(zone),"pilot_lt_factory");
        zone->SetEnvironment(environment);zone->SetGlobalTimeStep(Frequency);zone->Threshold=.02;zone->ThresholdOff=0.;
        zone->UseSpikeStabilizer=true;zone->UseLTZIntegtation=true;zone->TimeConstant=.00144;zone->PulseAmplitude=1.;
        const auto marker=zone->OperationFailureSequence();zone->Init();zone->Reset();
        Need(zone->IsReady() && zone->IsInit() && !zone->HasOperationFailureSince(marker),"pilot_lt_initialization");
        UEPtr<UContainer> image=zone;const auto ltName=safe+"_AxonLT";RegisterClassImage(storage,ltName,image);storage->ReturnObject(zone);
        AxoneNativeModelSpec spec;spec.receiver.frequencyHz=Frequency;spec.receiver.neuronClass=images.neuronClass;
        for(const auto& target:NmsdkTests::AxoneHistoricalTargets())if(target.spanMs==c.spanMs)
            spec.receiver.initialIsi.assign(target.isi.begin(),target.isi.end());
        Need(spec.receiver.initialIsi.size()==4,"pilot_historical_recipe");spec.receiver.inputs.assign(4,NativeInitialInput{1,1,86e6});
        spec.receiver.allocatedCableLengths={1,1,1,1};spec.receiver.editPolicy.maximumCableLength=1;
        spec.nodeLtZoneClass=ltName;spec.maximumPresentations=Budget;return spec;
    }
    void Save(const std::string& folder,const std::string& fileName,const QByteArray& bytes){
        const auto root=std::getenv("TIMELEARNER_EXECUTION_OUTPUT");if(!root)return;
        const auto path=QDir(QString::fromLocal8Bit(root)).filePath("AxoneManagedPilot/"+QString::fromStdString(folder));
        Need(QDir().mkpath(path),"pilot_output_directory");QFile file(QDir(path).filePath(QString::fromStdString(fileName)));
        Need(file.open(QIODevice::WriteOnly|QIODevice::NewOnly) && file.write(bytes)==bytes.size() && file.flush(),"pilot_output_write");
    }
};
TEST_F(AxoneManagedBuilderCheck, RejectsDendriticCableBeforeChangingTheColdNetwork){
    auto spec=Specification({480,1e-9,"invalid_cable"});spec.receiver.inputs[0].attachment=2;
    spec.receiver.allocatedCableLengths[0]=2;spec.receiver.editPolicy.maximumCableLength=2;
    built=ConstructAxoneLearnerModel(*model,spec);EXPECT_EQ(built.status,NativeModelBuildStatus::Rejected);
    EXPECT_FALSE(built.modelMayHaveChanged);EXPECT_EQ(model->GetNumComponents(),0);
    EXPECT_EQ(built.reason,"axone_builder_cable_must_remain_short");
}
TEST_F(AxoneManagedBuilderCheck, ConnectsEntireBanksAndKeepsTheNetworkOwnedGraphAcrossReset){
    auto spec=Specification({480,1e-9,"whole_banks"});spec.receiver.inputs[0].synapses=2;spec.receiver.inputs[2].synapses=3;
    built=ConstructAxoneLearnerModel(*model,spec);ASSERT_EQ(built.status,NativeModelBuildStatus::Constructed)<<built.reason;
    const auto& b=built.bindings;ASSERT_EQ(b.paths.size(),4);EXPECT_EQ(b.tree->GetOwner(),model);EXPECT_EQ(built.trainer->GetNumComponents(),0);
    for(std::size_t i=0;i<b.paths.size();++i){auto terminal=b.tree->GetPortComponent(b.paths[i].port);ASSERT_TRUE(terminal);
        for(int k=1;k<=spec.receiver.inputs[i].synapses;++k){
            auto synapse=b.receiver->GetComponentL<NPulseSynapseCommon>(b.paths[i].membranePath+".ExcSynapse"+std::to_string(k),true);
            ASSERT_TRUE(synapse);const auto sources=synapse->Input.GetDataSources();ASSERT_EQ(sources.size(),1);EXPECT_EQ(sources.front(),&terminal->Output);
        }
    }
    model->Reset();EXPECT_EQ(InspectAxoneNativeModel(b),built.identity);
}
class AxoneManagedPilot:public AxoneManagedBuilderCheck,public ::testing::WithParamInterface<PilotCase>{};
TEST_P(AxoneManagedPilot, CapturesDeclaredM4Attempt){
    const auto& c=GetParam();const auto spec=Specification(c);built=ConstructAxoneLearnerModel(*model,spec);
    ASSERT_EQ(built.status,NativeModelBuildStatus::Constructed)<<built.reason;
    auto trainer=built.trainer;const auto& b=built.bindings;
    auto source=b.dataset->GetComponentL<NPulseGeneratorTransit>("Generator1",true);ASSERT_TRUE(source);
    AxoneManagedTrainingConfig config;config.sourceIsi=spec.receiver.initialIsi;config.endTick=EndTick;
    config.maximumPresentations=Budget;config.maximumDelayTicks=12000;config.normalization=Normalization::SynapseCount;
    config.tolerances={1e-5,0.,.02};auto& protocol=config.protocol;
    protocol.schemaVersion=3;protocol.revision="managed_axone_M4_pilot_v1";protocol.sampleId=c.id;protocol.originStimulusId="pulse0";
    QJsonArray isi;for(double value:config.sourceIsi)isi.append(value);
    protocol.patternHash=NmsdkTools::CanonicalModelDataSha256(isi).toStdString();protocol.routing=ProbeRouting::AxoneFullBurst;
    for(unsigned i=0;i<4;++i){const auto stimulus="pulse"+std::to_string(i);protocol.inputs.push_back({b.paths[i].id,stimulus});protocol.stimulusIds.push_back(stimulus);}
    protocol.maximumSampleGap=1./Frequency;protocol.stimulusProfile=StimulusProfile{source->GetCompClassName(),1.,.001,double(Frequency),0.,false,false};
    protocol.waveAssignment=WaveAssignmentPolicy::OrderedWholeBurst;protocol.peakSelection=PeakSelectionPolicy::AssignedBurstWave;
    std::ostringstream csv;unsigned sampled=0;config.onSample=[&](const AxoneNativeSample& sample){
        Need(sample.tick==sampled++ && std::abs(sample.time-double(sample.tick)/Frequency)<1e-12,"pilot_sample_clock");
        Need(sample.terminals.size()==4 && sample.somas.size()==4,"pilot_sample_dimensions");
        for(double v:sample.somas)Need(std::isfinite(v),"pilot_nonfinite_soma");
        for(double v:sample.terminals)Need(v==0. || v==1.,"pilot_nonbinary_terminal");
        Need(std::isfinite(sample.source) && std::isfinite(sample.decisionPotential) && std::isfinite(sample.neuronOutput),"pilot_nonfinite_sample");
        csv<<sample.tick<<','<<sample.time<<','<<sample.source;for(double v:sample.terminals)csv<<','<<v;for(double v:sample.somas)csv<<','<<v;
        csv<<','<<sample.decisionPotential<<','<<sample.neuronOutput<<'\n';};
    Save(c.id,"initial-identity.json",QJsonDocument(built.identity).toJson());
    trainer->BeginManagedTraining(c.id,config);unsigned trials=0;bool physicalNegative=false;
    while(const auto request=trainer->NextManagedPresentation()){
        ASSERT_LT(trials,Budget);sampled=0;csv.str("");csv.clear();csv.imbue(std::locale::classic());csv<<std::setprecision(17);
        csv<<"tick,time,source,path1,path2,path3,path4,soma1,soma2,soma3,soma4,lt_input,neuron_output\n";
        environment->GetTime().SetTime(0);const auto resetMarker=model->OperationFailureSequence();model->Reset();
        ASSERT_FALSE(model->HasOperationFailureSince(resetMarker));trainer->BeginManagedPresentation();
        const auto calculationMarker=model->OperationFailureSequence();
        for(unsigned tick=0;tick<=EndTick;++tick){model->Calculate();environment->IncreaseModelTimeByStep();}
        auto result=trainer->FinishManagedPresentation();const auto name="probe"+std::to_string(trials++);
        NativeProbeResult transport;transport.status=result.captureComplete && result.packetPreserved?NativeProbeStatus::Completed:NativeProbeStatus::Rejected;
        transport.prepared=result.evidence.prepared;transport.observation=result.evidence.observation;
        transport.currentBaseRevision=result.evidence.prepared.baseModelRevision;transport.requestedSpecification=result.requestedSpecification;
        transport.reasons=result.reasons;transport.requiresFreshVerification=!result.captureComplete || !result.packetPreserved || !result.evidence.observation.valid;
        QJsonArray reasons;for(const auto& reason:result.reasons)reasons.append(QString::fromStdString(reason));
        Save(c.id,name+".json",QJsonDocument(QJsonObject{{"kind","axone_managed_native_probe"},{"evidence",EncodeNativeProbeEvidence(transport)},
            {"identity",result.identity},{"integration_admission",result.integrationAdmission},{"tree_model_identity",result.treeModelIdentity},
            {"receiver_model_identity",result.receiverModelIdentity},{"capture_complete",result.captureComplete},
            {"packet_preserved",result.packetPreserved},{"reasons",reasons},{"purpose",QString::fromStdString(request->purpose)}}).toJson());
        Save(c.id,name+".csv",QByteArray::fromStdString(csv.str()));
        ASSERT_FALSE(model->HasOperationFailureSince(calculationMarker));
        ASSERT_EQ(sampled,EndTick+1);ASSERT_TRUE(result.captureComplete);
        ASSERT_EQ(result.sourceEvents.size(),4);
        for(const auto& reason:result.reasons)ASSERT_EQ(reason,"axone_probe_terminal_packet_loss_extra_or_censored");
        if(result.packetPreserved){
            ASSERT_TRUE(result.evidence.observation.complete);
            for(const auto& reason:result.evidence.observation.reasons)
                ASSERT_TRUE(reason.rfind("burst_",0)==0 || reason.rfind("peak_",0)==0)<<reason;
        }
        if(!result.captureComplete || !result.packetPreserved || !result.evidence.observation.valid){physicalNegative=true;break;}
    }
    auto report=trainer->ManagedTrainingReport();report["pilot_case_id"]=QString::fromStdString(c.id);report["nominal_span_ms"]=c.spanMs;
    report["receiver_channel_capacity_f"]=c.receiverCapacity;report["physical_negative_observation"]=physicalNegative;
    report["saved_trials"]=int(trials);report["classification_evaluated"]=false;
    Save(c.id,"attempt.json",QJsonDocument(report).toJson());
    EXPECT_GT(trials,0);EXPECT_LE(trials,Budget);
    if(physicalNegative){EXPECT_FALSE(trainer->IsTrained());EXPECT_EQ(trainer->State.GetData(),"InvalidObservation");}
    else {EXPECT_NE(trainer->State.GetData(),"CapturingReferences");EXPECT_LE(trainer->RequestedPresentations.GetData(),int(Budget));}
}
INSTANTIATE_TEST_SUITE_P(P2ManagedM4,AxoneManagedPilot,::testing::ValuesIn(Cases),
    [](const ::testing::TestParamInfo<PilotCase>& info){return info.param.id;});
}

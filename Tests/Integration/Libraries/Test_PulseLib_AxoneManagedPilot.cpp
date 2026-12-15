#include <gtest/gtest.h>
#include "TimeLearner/AxoneNativeModelBuilder.h"
#include "TimeLearner/StorageProfiles.h"
#include "TimeLearner/ModelIdentity.h"
#include "TimeLearner/ProbeEvidenceJson.h"
#include "NPulseLTZone.h"
#include "NPulseSynapseCommon.h"
#include "../../../Rdk/Core/Engine/UClassImageRegistry.h"
#include "../../../Rdk/Core/Engine/UExceptionLogger.h"
#include "../Support/ConsoleLikeInit.h"
#include "../Support/AxoneP8ScientificModel.h"
#include "AxoneHistoricalTargets.inc"
#include <QDir>
#include <QFile>
#include <QJsonArray>
#include <QJsonDocument>
#include <QCryptographicHash>
#include <chrono>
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
TEST_F(AxoneManagedBuilderCheck, RejectsSubsampleRecoveryBeforeChangingTheColdNetwork){
    auto spec=Specification({50,25e-12,"bad_recovery"});
    spec.localRecoveryTau=.5/Frequency;
    built=ConstructAxoneLearnerModel(*model,spec);
    EXPECT_EQ(built.status,NativeModelBuildStatus::Rejected);
    EXPECT_FALSE(built.modelMayHaveChanged);
    EXPECT_EQ(built.reason,"axone_builder_recovery_time_step");
    EXPECT_EQ(model->GetNumComponents(),0);
}

TEST_F(AxoneManagedBuilderCheck, LocalRecoverySurvivesReinitializationOfAllThirteenNodes){
    auto spec=Specification({50,25e-12,"cold_recovery"});
    spec.localRecoveryTau=.00025;
    built=ConstructAxoneLearnerModel(*model,spec);
    ASSERT_EQ(built.status,NativeModelBuildStatus::Constructed)<<built.reason;
    model->UnInit();model->Init();model->Reset();
    const auto& b=built.bindings;
    auto stem=b.tree->GetComponentL<NAxoneChain>("Stem",true);
    ASSERT_TRUE(stem);
    CheckAxoneSectionRecovery(*stem,1,spec.localRecoveryTau);
    ASSERT_EQ(b.paths.size(),4u);
    for(const auto& path:b.paths){
        auto leaf=b.tree->GetPortComponent(path.port);
        ASSERT_TRUE(leaf);
        CheckAxoneSectionRecovery(*leaf,3,spec.localRecoveryTau);
    }
    EXPECT_EQ(InspectAxoneNativeModel(b),built.identity);
}

TEST_F(AxoneManagedBuilderCheck, RestoresPassiveArborWithoutAPresentation){
    const auto input=std::getenv("TIMELEARNER_A1_ARCHIVE");
    if(!input)GTEST_SKIP()<<"A1 requires a saved passive arbor";
    auto read=[&](const QString& name){
        QFile file(QDir(QString::fromLocal8Bit(input)).filePath(name));
        Need(file.open(QIODevice::ReadOnly),"a1_archive");
        return ParseStrictNativeJsonBytes(file.readAll(),32*1024*1024);
    };
    const auto archive=read("arbor.json");
    auto b=NmsdkTools::ImportAxoneArborArchive(archive,*model);
    NmsdkTools::VerifyModelIdentity(archive["graph"].toObject()["identity"].toObject(),model.Get());
    ASSERT_EQ(b.receivers.size(),1u);
    EXPECT_EQ(NmsdkTests::P8Scientific::Fingerprints(b),read("before.json"));
    EXPECT_EQ(environment->GetTime().GetTime(),0u);
}

// Explicit opt-in. The passive graph receives a single packet. No label,
// training step or threshold selection is available to the model.
TEST_F(AxoneManagedBuilderCheck, CapturesOnePassiveP8ConductionWindow){
    const auto input=std::getenv("TIMELEARNER_A1_INPUT");
    if(!input)GTEST_SKIP()<<"A1 requires a dedicated input directory";
    ASSERT_TRUE(std::getenv("TIMELEARNER_EXECUTION_OUTPUT"));
    namespace science=NmsdkTests::P8Scientific;
    auto read=[&](const QString& name){
        QFile file(QDir(QString::fromLocal8Bit(input)).filePath(name));
        Need(file.open(QIODevice::ReadOnly),"a1_input");
        const auto doc=QJsonDocument::fromJson(file.readAll());
        Need(doc.isObject(),"a1_input_json");return doc.object();
    };
    const auto binding=read("binding.json");
    ASSERT_EQ(binding["receiver_count"].toInt(),1);
    auto logger=environment->GetLogger();ASSERT_TRUE(logger);
    struct RestoreMask {
        UEPtr<UExceptionLogger> logger;
        unsigned mask;
        ~RestoreMask(){logger->SetDebugSysEventsMask(mask);}
    } restore{logger.Get(),logger->GetDebugSysEventsMask()};
    logger->SetDebugSysEventsMask(restore.mask & ~unsigned(RDK_SYS_DEBUG_PROPERTIES));
    auto b=science::ConstructPrivateArbor(*model,binding,read("receiver.json"),"A1Passive");
    // Keep the four-row source and its clock. For the archived 25 ms
    // control, move the omitted row beyond a short observation horizon.
    // A valid comparison requires all remaining measured ticks to match.
    unsigned last=EndTick;
    const auto omission=binding["omit_source_ordinal"];
    if(!omission.isUndefined()){
        const auto row=binding["receiver_targets"].toArray().at(0).toObject()["original_row"].toObject();
        ASSERT_EQ(row["isi_s"].toArray(),(QJsonArray{.000520833,.0208333,.00208333,.00208333}));
        ASSERT_TRUE(omission==QJsonValue(3) || omission==QJsonValue(4));
        auto isi=science::Doubles(row["isi_s"].toArray());
        if(omission==QJsonValue(3))isi[2]+=isi[3];
        isi[3]=.125;
        last=2000;
        science::Packet(b,isi);
    }
    science::Reset(b,true);
    const auto before=science::Fingerprints(b);
    const auto archive=NmsdkTools::ExportAxoneArborArchive(b);
    Save("conduction","arbor.json",QJsonDocument(archive).toJson(QJsonDocument::Compact));
    Save("conduction","before.json",QJsonDocument(before).toJson());
    auto source=b.dataset->GetComponentL<NPulseGeneratorTransit>("Generator1",true);
    auto& receiver=b.receivers.at(0);
    auto zone=receiver.receiver->GetComponentL<NPulseLTZoneCommon>("LTZone",true);
    ASSERT_TRUE(source&&zone);
    std::vector<UEPtr<NAxoneSegment>> segments;
    std::vector<UEPtr<NAxoneDelay>> delays;
    std::vector<UEPtr<NPulseMembrane>> somas;
    std::vector<UEPtr<NPulseSynapseCommon>> banks;
    std::vector<UEPtr<NAxoneCommon>> terminals;
    std::ostringstream csv;
    csv.imbue(std::locale::classic());
    csv<<std::setprecision(17)<<"tick,time,source";
    auto add=[&](const std::string& path){
        auto seg=b.tree->GetComponentL<NAxoneSegment>(path,true);
        Need(seg&&seg->Soma&&seg->LTZone&&seg->Inertial,"a1_segment");
        segments.push_back(seg);
        for(auto field:{"input","filter","feedback","soma","zone","output"})csv<<','<<path<<'.'<<field;
    };
    add("Stem.Segment1");
    for(std::size_t k=0;k<receiver.paths.size();++k){
        const auto& path=receiver.paths[k];
        const auto prefix="Leaf"+std::to_string(k+1)+".";
        for(int i=1;i<=3;++i)add(prefix+"Segment"+std::to_string(i));
        for(int i=1;i<=2;++i){
            auto delay=b.tree->GetComponentL<NAxoneDelay>(prefix+"Delay"+std::to_string(i),true);
            ASSERT_TRUE(delay);delays.push_back(delay);
        }
        auto end=b.tree->GetPortComponent(path.port);
        auto soma=receiver.receiver->GetComponentL<NPulseMembrane>(path.somaPath,true);
        auto bank=receiver.receiver->GetComponentL<NPulseSynapseCommon>(path.membranePath+".ExcSynapse1",true);
        ASSERT_TRUE(soma&&bank&&end);
        ASSERT_EQ(bank->Input.GetDataSources().size(),1u);
        ASSERT_EQ(bank->Input.GetDataSources().front(),&end->Output);
        somas.push_back(soma);banks.push_back(bank);terminals.push_back(end);
    }
    ASSERT_EQ(segments.size(),13u);
    for(unsigned i=1;i<=4;++i){
        for(int j=1;j<=2;++j)csv<<",Leaf"<<i<<".Delay"<<j<<".input,Leaf"<<i<<".Delay"<<j<<".output";
    }
    for(unsigned i=1;i<=4;++i)
        for(auto field:{"terminal","input","synapse","soma"})csv<<",Path"<<i<<'.'<<field;
    csv<<",potential,response\n";
    const auto marker=model->OperationFailureSequence();
    for(unsigned tick=0;tick<=last;++tick){
        const double now=environment->GetTime().GetDoubleTime();
        Need(std::abs(now-double(tick)/Frequency)<1e-12,"a1_clock");
        model->Calculate();
        Need(!model->HasOperationFailureSince(marker),"a1_calculate");
        csv<<tick<<','<<now;
        auto put=[&](double value){Need(std::isfinite(value),"a1_nonfinite");csv<<','<<value;};
        auto emitScalar=[&](const auto& property){put(science::Scalar(property.GetData()));};
        if(!omission.isUndefined()){
            const bool high=(tick>=11 && tick<31) || (tick>=428 && tick<448) ||
                (omission==QJsonValue(4)?(tick>=469 && tick<489):(tick>=511 && tick<531));
            Need(science::Scalar(source->Output.GetData())==double(high),"a1_omission_source_ticks");
        }
        emitScalar(source->Output);
        for(const auto& seg:segments){
            emitScalar(seg->Inertial->Input);emitScalar(seg->Inertial->Output);
            put(seg->Soma->Feedback.GetData());emitScalar(seg->Soma->SumPotential);
            emitScalar(seg->LTZone->Output);emitScalar(seg->Output);
        }
        for(const auto& delay:delays){emitScalar(delay->Input);emitScalar(delay->Output);}
        for(std::size_t i=0;i<terminals.size();++i){
            emitScalar(terminals[i]->Output);emitScalar(banks[i]->Input);
            emitScalar(banks[i]->Output);emitScalar(somas[i]->SumPotential);
        }
        put(zone->GetNeuralPotential());emitScalar(receiver.receiver->Output);csv<<'\n';
        environment->IncreaseModelTimeByStep();
    }
    Save("conduction","trace.csv",QByteArray::fromStdString(csv.str()));
    science::Reset(b,true);
    const auto after=science::Fingerprints(b);
    Save("conduction","after.json",QJsonDocument(after).toJson());
    EXPECT_EQ(before,after);
}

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

class AxoneProbeCostCheck:public AxoneManagedBuilderCheck {
protected:
    void MeasureCosts(bool comparePropertyLogging);
};
TEST_F(AxoneProbeCostCheck, PairedTimersPreserveEverySampleAndPhysicalGuard){MeasureCosts(false);}
class AxoneCalculationLoggingCheck:public AxoneProbeCostCheck{};
TEST_F(AxoneCalculationLoggingCheck, PropertyDumpPolicyPreservesEverySampleAndPhysicalGuard){MeasureCosts(true);}
void AxoneProbeCostCheck::MeasureCosts(bool comparePropertyLogging){
    constexpr unsigned lastTick=3000;
    const auto spec=Specification({25,25e-12,"probe_cost"});built=ConstructAxoneLearnerModel(*model,spec);
    ASSERT_EQ(built.status,NativeModelBuildStatus::Constructed)<<built.reason;
    const auto& b=built.bindings;auto source=b.dataset->GetComponentL<NPulseGeneratorTransit>("Generator1",true);ASSERT_TRUE(source);
    UEPtr<UExceptionLogger> logger(environment->GetLogger().Get());ASSERT_TRUE(logger);
    struct RestoreDiagnostics {
        UEPtr<UExceptionLogger> logger;unsigned mask;bool debug;
        ~RestoreDiagnostics(){logger->SetDebugSysEventsMask(mask);logger->SetDebugMode(debug);}
    } restore{logger.Get(),logger->GetDebugSysEventsMask(),logger->GetDebugMode()};
    if(comparePropertyLogging){ASSERT_TRUE(restore.debug);ASSERT_EQ(restore.mask,0xFFFFFFFFu);}
    const std::string folder=comparePropertyLogging?"calculate_logging_cost":"probe_cost";
    QJsonArray isi;for(double value:spec.receiver.initialIsi)isi.append(value);
    VerificationProtocol protocol;protocol.schemaVersion=3;protocol.revision="axone_probe_cost_v1";
    protocol.sampleId="span25_c25pf";protocol.originStimulusId="pulse0";
    protocol.patternHash=NmsdkTools::CanonicalModelDataSha256(isi).toStdString();protocol.routing=ProbeRouting::AxoneFullBurst;
    protocol.maximumSampleGap=1./Frequency;
    protocol.stimulusProfile=StimulusProfile{source->GetCompClassName(),1.,.001,double(Frequency),0.,false,false};
    protocol.waveAssignment=WaveAssignmentPolicy::OrderedWholeBurst;protocol.peakSelection=PeakSelectionPolicy::AssignedBurstWave;
    for(unsigned i=0;i<4;++i){const auto id="pulse"+std::to_string(i);protocol.inputs.push_back({b.paths[i].id,id});protocol.stimulusIds.push_back(id);}
    using Clock=std::chrono::steady_clock;
    const auto elapsed=[](Clock::time_point begin){return std::uint64_t(std::chrono::duration_cast<std::chrono::nanoseconds>(Clock::now()-begin).count());};
    const auto number=[](std::uint64_t value){return QString::number(qulonglong(value));};
    QByteArray reference;QJsonArray runs;
    Save(folder,"initial-identity.json",QJsonDocument(built.identity).toJson());
    for(unsigned index=0;index<6;++index){
        const bool timed=comparePropertyLogging || index%2!=0;const auto id="run"+std::to_string(index);
        const bool propertyDump=!comparePropertyLogging || index%2==0;
        if(comparePropertyLogging)logger->SetDebugSysEventsMask(propertyDump?restore.mask:restore.mask & ~unsigned(RDK_SYS_DEBUG_PROPERTIES));
        ASSERT_EQ(logger->GetDebugMode(),restore.debug);
        const auto resetStart=Clock::now();environment->GetTime().SetTime(0);const auto resetMarker=model->OperationFailureSequence();model->Reset();
        const auto resetNs=elapsed(resetStart);ASSERT_FALSE(model->HasOperationFailureSince(resetMarker));
        ASSERT_EQ(InspectAxoneNativeModel(b),built.identity);
        AxoneNativeProbe probe;AxoneNativeProbeRequest request;request.protocol=protocol;request.runId="axone_probe_cost_v1";
        request.trialId=id;request.inputId=b.paths.front().id;request.sourceIsi=spec.receiver.initialIsi;request.endTick=lastTick;request.collectCost=timed;
        std::ostringstream csv;csv.imbue(std::locale::classic());csv<<std::setprecision(17);
        csv<<"tick,time,source,path1,path2,path3,path4,soma1,soma2,soma3,soma4,lt_input,neuron_output\n";
        unsigned samples=0;request.onSample=[&](const AxoneNativeSample& sample){
            Need(sample.tick==samples++ && sample.terminals.size()==4 && sample.somas.size()==4,"cost_sample_shape");
            csv<<sample.tick<<','<<sample.time<<','<<sample.source;for(double v:sample.terminals)csv<<','<<v;for(double v:sample.somas)csv<<','<<v;
            csv<<','<<sample.decisionPotential<<','<<sample.neuronOutput<<'\n';
        };
        const auto beginStart=Clock::now();probe.Begin(b,std::move(request));const auto beginNs=elapsed(beginStart);
        std::uint64_t calculateNs=0,observeNs=0;
        const auto calculationMarker=model->OperationFailureSequence();
        for(unsigned tick=0;tick<=lastTick;++tick){
            auto start=Clock::now();model->Calculate();calculateNs+=elapsed(start);
            start=Clock::now();const bool observed=probe.Observe();observeNs+=elapsed(start);ASSERT_TRUE(observed);
            environment->IncreaseModelTimeByStep();
        }
        const auto finishStart=Clock::now();const auto result=probe.Finish();const auto finishNs=elapsed(finishStart);
        ASSERT_FALSE(model->HasOperationFailureSince(calculationMarker));ASSERT_EQ(samples,lastTick+1);
        ASSERT_TRUE(result.captureComplete);ASSERT_TRUE(result.packetPreserved);ASSERT_EQ(result.sourceEvents.size(),4);
        const auto bytes=QByteArray::fromStdString(csv.str());if(index==0)reference=bytes;else ASSERT_EQ(bytes,reference);
        ASSERT_EQ(InspectAxoneNativeModel(b),built.identity);
        const auto& cost=result.cost;ASSERT_EQ(cost.enabled,timed);
        if(timed){
            EXPECT_EQ(cost.checkCalls,lastTick+2);EXPECT_GT(cost.contextNanoseconds,0);EXPECT_GT(cost.treeRevisionNanoseconds,0);
            EXPECT_GT(cost.receiverRevisionNanoseconds,0);EXPECT_GT(cost.patternNanoseconds,0);
            EXPECT_GE(cost.treeFullReads,2);EXPECT_GE(cost.receiverFullReads,2);
        }else{
            EXPECT_EQ(cost.checkCalls,0);EXPECT_EQ(cost.contextNanoseconds,0);EXPECT_EQ(cost.treeRevisionNanoseconds,0);
            EXPECT_EQ(cost.receiverRevisionNanoseconds,0);EXPECT_EQ(cost.patternNanoseconds,0);
            EXPECT_EQ(cost.treeFullReads,0);EXPECT_EQ(cost.treeCacheHits,0);EXPECT_EQ(cost.receiverFullReads,0);EXPECT_EQ(cost.receiverCacheHits,0);
        }
        QJsonArray sourceTicks;for(const auto& event:result.sourceEvents)sourceTicks.append(int(event.onsetTick));
        runs.append(QJsonObject{{"id",QString::fromStdString(id)},{"pair",int(index/2)},{"timers_enabled",timed},
            {"property_dump_enabled",propertyDump},{"logger_debug_enabled",logger->GetDebugMode()},
            {"logger_system_mask",double(logger->GetDebugSysEventsMask())},
            {"samples",int(samples)},{"source_ticks",sourceTicks},{"csv_sha256",QString::fromLatin1(QCryptographicHash::hash(bytes,QCryptographicHash::Sha256).toHex())},
            {"reset_ns",number(resetNs)},{"begin_ns",number(beginNs)},{"calculate_ns",number(calculateNs)},
            {"observe_ns",number(observeNs)},{"finish_ns",number(finishNs)},
            {"checks",number(cost.checkCalls)},{"context_ns",number(cost.contextNanoseconds)},
            {"tree_revision_ns",number(cost.treeRevisionNanoseconds)},{"receiver_revision_ns",number(cost.receiverRevisionNanoseconds)},
            {"pattern_ns",number(cost.patternNanoseconds)},{"tree_full_reads",number(cost.treeFullReads)},
            {"tree_cache_hits",number(cost.treeCacheHits)},{"receiver_full_reads",number(cost.receiverFullReads)},
            {"receiver_cache_hits",number(cost.receiverCacheHits)}});
        Save(folder,id+".csv",bytes);
    }
    Save(folder,"cost.json",QJsonDocument(QJsonObject{{"kind",comparePropertyLogging?"axone_calculation_logging_cost_observation":"axone_probe_cost_observation"},{"schema_version",1},
        {"logging_contrast",comparePropertyLogging},{"original_logger_system_mask",double(restore.mask)},
        {"excluded_logger_system_mask",comparePropertyLogging?double(RDK_SYS_DEBUG_PROPERTIES):0.},
        {"frequency_hz",int(Frequency)},{"last_tick",int(lastTick)},{"runs",runs},{"all_samples_identical",true},
        {"training_performed",false},{"physical_identity_unchanged",InspectAxoneNativeModel(b)==built.identity}}).toJson());
}
}

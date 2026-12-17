#include <gtest/gtest.h>
#include "NNeuronTimeLearner.h"
#include "NNeuronTimeLearnerBranch.h"
#include "TimeLearner/NativePhysicalModelData.h"
#include "TimeLearner/NativeThresholdCandidate.h"
#include <limits>
#include "TimeLearner/NativeRecognitionState.h"
#include "TimeLearner/NativeRecognitionTrial.h"
#include "TimeLearner/NativeRecognitionObservationValidation.h"
#include "../Support/ConsoleLikeInit.h"
#include <QJsonArray>
#include <QJsonDocument>
#include <QCryptographicHash>
#include <QDir>
#include <QFile>
#include <algorithm>
#include <cmath>
#include <cstdlib>
#include <iomanip>
#include <sstream>
#include <type_traits>
#include <utility>
#include <functional>
#include <map>
#include <set>
#include <typeinfo>
#include <vector>

namespace {
using namespace RDK;
using namespace NMSDK;
using namespace NMSDK::TimeLearner;
constexpr const char* Implementation="physical-model-data-test-v1";
QJsonObject Signed(QJsonObject value)
{value.remove("sha256");value["sha256"]=NmsdkTools::CanonicalModelDataSha256(value);return value;}

struct Fixture {
    UEPtr<UStorage> storage;
    UEPtr<UEnvironment> environment;
    UEPtr<NPulseNeuron> sourceNeuron;
    UEPtr<NDatasetMatrix> sourceDataset;
    QJsonObject source,initialIdentity;
    ~Fixture()
    {
        if(environment)
        {
            if(auto net=dynamic_pointer_cast<UNet>(environment->GetModel()))net->BreakLinks();
            sourceNeuron=0;sourceDataset=0;environment->DestroyModel();
        }
    }
    template<class Owner> void Create(unsigned frequency=2000,Normalization normalization=Normalization::SynapseCount,
        bool exportHistory=true,std::size_t inputCount=2)
    {
        const bool branch=std::is_same_v<Owner,NNeuronTimeLearnerBranch>;
        const auto& core=NmsdkTests::InitEngineForPulseLibTests();storage=core.storage;environment=core.environment;
        environment->DestroyModel();environment->SetUseIndTimeStepFlag(false);environment->GetTime().SetTime(0);
        ASSERT_TRUE(environment->CreateModel("NModel"));auto model=environment->GetModel();model->SetGlobalTimeStep(frequency);
        auto owner=dynamic_pointer_cast<Owner>(storage->TakeObject(branch?"NNeuronTimeLearnerBranch":"NNeuronTimeLearner"));
        ASSERT_TRUE(owner);owner->Name="Source";UEPtr<UContainer> component=owner;
        ASSERT_NE(model->AddComponent(component),ForbiddenId);owner->SetGlobalTimeStep(frequency);
        ConfiguredNativeTraining configuration;auto& declaration=configuration.model;
        declaration.branch=branch;declaration.frequencyHz=frequency;declaration.neuronClass="NSPNeuronGen";
        declaration.normalization=normalization;declaration.inputs={{2,2,86e6},{1,1,91e6}};
        // N1 varies resistance with one synapse per bank. The asymmetric N0
        // fixture intentionally has two synapses in its first bank.
        if(normalization==Normalization::TipResistance)declaration.inputs.front().synapses=1;
        declaration.initialIsi={.01,.08};declaration.editPolicy.normalization=normalization;
        if(inputCount!=2) {
            declaration.inputs.clear();declaration.initialIsi.clear();
            for(std::size_t i=0;i<inputCount;++i) {
                declaration.inputs.push_back({int(inputCount-i),
                    normalization==Normalization::SynapseCount && i==0?2:1,86e6+double(i)*1e6});
                declaration.initialIsi.push_back(i==0?.01:.04);
            }
        }
        declaration.editPolicy.maximumCableLength=8;
        configuration.stimulusProfile={"NPulseGeneratorTransit",1.,.001,double(frequency),0.,false,false};
        configuration.runId=branch?"physical-data-branch":"physical-data-classic";
        configuration.protocolRevision="physical-data-reference-v1";configuration.duration=.3;
        configuration.maximumSampleGap=1./frequency;
        configuration.maximumSamples=std::max(std::size_t(1001),std::size_t(std::ceil(configuration.duration*frequency))+1);
        configuration.windows={{0.,.15},{.08,.25}};
        if(inputCount!=2) {
            configuration.windows.clear();double onset=0.;
            for(double isi:declaration.initialIsi){onset+=isi;configuration.windows.emplace_back(onset,.28);}
        }
        configuration.search.normalization=normalization;
        configuration.search.maximumProbes=32;configuration.search.maximumEdits=16;
        configuration.search.maximumCandidatesPerInput=4;configuration.search.maximumSweeps=1;
        configuration.search.bounds.assign(inputCount,{1,8,1,8,1e6,1e9});
        configuration.maximumReferenceProbes=inputCount;configuration.maximumModelSeconds=10.;configuration.maximumWallSeconds=60.;
        owner->ControllerVersion=2;owner->CalculateMode=1;owner->StructureBuildMode=1;
        owner->EnablePostTrainTuning=false;owner->AutoCalibrateFixedLTZThreshold=false;
        owner->ControllerConfiguration=QJsonDocument(EncodeConfiguredNativeTraining(configuration)).toJson(QJsonDocument::Compact).toStdString();
        owner->IsNeedToTrain=false;owner->Build();owner->Init();model->Init();model->Reset();
        ASSERT_TRUE(owner->ConfiguredModelInitialized.GetData())<<owner->NativeModelEditFailure();
        sourceNeuron=owner->template GetComponentL<NPulseNeuron>("Neuron",true);
        sourceDataset=owner->template GetComponentL<NDatasetMatrix>("DatasetMatrix",true);
        ASSERT_TRUE(sourceNeuron);ASSERT_TRUE(sourceDataset);
        auto generator=sourceDataset->template GetComponentL<NPulseGeneratorTransit>("Generator1",true);ASSERT_TRUE(generator);
        initialIdentity=NmsdkTools::IdentifyModel(sourceNeuron,{{&generator->Output,"burst"}});
        ASSERT_TRUE(initialIdentity["valid"].toBool());
        // A real, explicitly stopped native boundary. No made-up references,
        // spikes, fitted parameters or completed-training certificate.
        owner->BeginNativeTraining(MakeConfiguredNativeTrainingPlan(configuration));owner->IsNeedToTrain=false;
        ASSERT_EQ(owner->NativeTrainingController().State(),NativeTrainingState::Finished);
        ASSERT_EQ(owner->NativeTrainingController().Outcome(),TrainingStatus::ExternalStop);
        ASSERT_TRUE(owner->NativeTrainingController().ObservedPackets().empty());
        if(exportHistory) {
            source=owner->ExportNativeLearnedState(Implementation);
            ASSERT_EQ(source["kind"],QJsonValue("timelearner_stopped_state"));ASSERT_TRUE(source["certificate"].isNull());
        }
    }
    QJsonObject CurrentIdentity() const
    {
        auto generator=sourceDataset->GetComponentL<NPulseGeneratorTransit>("Generator1",true);
        return NmsdkTools::IdentifyModel(UEPtr<UContainer>(sourceNeuron.Get()),{{&generator->Output,"burst"}});
    }
};

template<class Owner> void Roundtrip(bool directSnapshot=false,bool withCapacitance=false)
{
    Fixture fixture;fixture.Create<Owner>(2000,Normalization::SynapseCount,!directSnapshot);ASSERT_FALSE(::testing::Test::HasFatalFailure());
    auto closedOwner=dynamic_pointer_cast<Owner>(fixture.sourceNeuron->GetOwner());ASSERT_TRUE(closedOwner);
    std::optional<NativeCapacitanceCorrection> capacitance;
    if(withCapacitance) {
        ASSERT_TRUE(directSnapshot);
        const auto baseline=closedOwner->CaptureBoundNativeCapacitanceBaseline();std::vector<RDK::NameT> names;
        fixture.sourceNeuron->GetComponentsList(names);std::vector<std::string> membranes;
        for(const auto& name:names)if(name.rfind("Dendrite",0)==0)membranes.push_back(name);
        ASSERT_GE(membranes.size(),2u);std::sort(membranes.begin(),membranes.end());
        // An external training stop does not consume a physical probe. The
        // native editor must reject this early edit, then accept the same
        // correction at a real closed/consumed probe boundary.
        const auto early=closedOwner->ApplyNativeCapacitanceScale(baseline,{{membranes.front(),1.07},{membranes.back(),.93}},.1);
        EXPECT_EQ(early.status,NativeEditStatus::Rejected);
        EXPECT_EQ(early.reason,"capacitance_edit_requires_consumed_probe_boundary");
        NativeProbeRequest boundary;boundary.routing=std::is_same_v<Owner,NNeuronTimeLearnerBranch>?
            ProbeRouting::BranchSoloBurst:ProbeRouting::ClassicBurst;
        boundary.activeInput=0;boundary.inputId="input0";boundary.protocolRevision="physical-data-capacitance-boundary-v1";
        boundary.baseModelRevision=fixture.initialIdentity["sha256"].toString().toStdString();boundary.expectedInputIsi={.01,.08};
        auto source=fixture.sourceDataset->template GetComponentL<NPulseGeneratorTransit>("Generator1",true);ASSERT_TRUE(source);
        boundary.readModelRevision=[&fixture,source] {
            return NmsdkTools::IdentifyModel(UEPtr<UContainer>(fixture.sourceNeuron.Get()),{{&source->Output,"burst"}})
                ["sha256"].toString().toStdString();
        };
        auto& spec=boundary.specification;spec.runId="physical-data-capacitance-boundary";
        spec.trialId=spec.runId+"/trial0";spec.sampleId="target";
        spec.patternHash=NmsdkTools::CanonicalModelDataSha256(QJsonArray{.01,.08}).toStdString();
        spec.end=.3;spec.maximumSampleGap=.0005;spec.maximumSamples=1002;
        spec.stimulusProfile=ParseConfiguredNativeTraining(closedOwner->ControllerConfiguration.GetData()).stimulusProfile;
        spec.expectedStimulusIds={"pulse0","pulse1"};spec.windows={{"input0",0,.009,.07,"pulse0"}};
        closedOwner->QueueNativeProbe(std::move(boundary));std::optional<NativeProbeResult> consumed;
        for(int tick=0;tick<1002 && !consumed;++tick) {
            fixture.environment->GetModel()->Calculate();fixture.environment->IncreaseModelTimeByStep();
            consumed=closedOwner->TakeNativeProbeResult();
        }
        ASSERT_TRUE(consumed);ASSERT_EQ(consumed->status,NativeProbeStatus::Completed);
        ASSERT_TRUE(consumed->observation);ASSERT_TRUE(consumed->observation->complete);
        EXPECT_EQ(fixture.CurrentIdentity(),fixture.initialIdentity);
        const auto edit=closedOwner->ApplyNativeCapacitanceScale(baseline,{{membranes.front(),1.07},{membranes.back(),.93}},.1);
        ASSERT_EQ(edit.status,NativeEditStatus::Applied)<<edit.reason;
        std::string revision;capacitance=ParseNativeCapacitanceState(
            QJsonDocument(closedOwner->OwnedNativeCapacitanceState()).toJson(QJsonDocument::Compact).toStdString(),revision);
        fixture.initialIdentity=fixture.CurrentIdentity();ASSERT_EQ(revision,fixture.initialIdentity["sha256"].toString().toStdString());
    }
    const auto model=directSnapshot?CaptureNativePhysicalModelDataAtBoundary(*closedOwner,
        ParseConfiguredNativeTraining(closedOwner->ControllerConfiguration.GetData()),closedOwner->NativeTrainingController(),
        closedOwner->ReadNativeParameters(),2,1,1,Implementation,capacitance?&*capacitance:nullptr):
        ExportNativePhysicalModelData(fixture.source,fixture.storage,fixture.environment,Implementation);
    EXPECT_EQ(model["source_boundary"].toObject()["sha256"],
        directSnapshot?model["capture_record"].toObject()["sha256"]:fixture.source["sha256"]);
    EXPECT_TRUE(model["data_only"].toBool());EXPECT_TRUE(model["certificate"].isNull());
    EXPECT_FALSE(model.contains("observed_packets"));EXPECT_FALSE(model.contains("measurement_archive"));
    EXPECT_FALSE(model.contains("source_solo"));EXPECT_FALSE(model.contains("search_history"));
    const auto restored=PrepareNativePhysicalModelData(model,fixture.storage,fixture.environment,Implementation);
    if(withCapacitance)EXPECT_EQ(restored->capacitanceState,closedOwner->OwnedNativeCapacitanceState());
    ASSERT_EQ(closedOwner->ReadNativeParameters().size(),2u);
    ASSERT_EQ(restored->parameters.size(),2u);
    EXPECT_EQ(restored->parameters[0],(InputParameters{2,2,86e6}));
    EXPECT_EQ(restored->parameters[1],(InputParameters{1,1,91e6}));
    auto generator=restored->dataset->template GetComponentL<NPulseGeneratorTransit>("Generator1",true);ASSERT_TRUE(generator);
    EXPECT_EQ(NmsdkTools::IdentifyModel(restored->neuron,{{&generator->Output,"burst"}}),fixture.initialIdentity);
    EXPECT_EQ(NmsdkTools::IdentifyModel(restored->dataset),NmsdkTools::IdentifyModel(fixture.sourceDataset));
    EXPECT_FALSE(restored->neuron->GetOwner());EXPECT_FALSE(restored->dataset->GetOwner());
    EXPECT_EQ(fixture.CurrentIdentity(),fixture.initialIdentity);
    EXPECT_THROW(PrepareNativeLearnedState(model,fixture.storage,fixture.environment,Implementation),std::invalid_argument);
    EXPECT_THROW(PrepareNativeRecognitionState(model,fixture.storage,fixture.environment,Implementation),std::invalid_argument);

    auto sourceOwner=dynamic_pointer_cast<Owner>(fixture.sourceNeuron->GetOwner());ASSERT_TRUE(sourceOwner);
    auto targetOwner=dynamic_pointer_cast<Owner>(fixture.storage->TakeObject(
        std::is_same_v<Owner,NNeuronTimeLearnerBranch>?"NNeuronTimeLearnerBranch":"NNeuronTimeLearner"));
    ASSERT_TRUE(targetOwner);targetOwner->Name="Target";targetOwner->SetEnvironment(fixture.environment);
    targetOwner->SetGlobalTimeStep(2000);targetOwner->ControllerVersion=2;targetOwner->CalculateMode=1;
    targetOwner->StructureBuildMode=1;targetOwner->EnablePostTrainTuning=false;targetOwner->AutoCalibrateFixedLTZThreshold=false;
    // Version 2 Build validates its declared configuration even for an already
    // installed graph. Supply the captured declaration before native Init;
    // an empty configuration is not a valid frozen model initialization path.
    targetOwner->ControllerConfiguration=QJsonDocument(EncodeConfiguredNativeTraining(restored->configuration))
        .toJson(QJsonDocument::Compact).toStdString();
    UEPtr<UContainer> targetComponent=targetOwner;
    ASSERT_NE(fixture.environment->GetModel()->AddComponent(targetComponent),ForbiddenId);
    const auto installed=targetOwner->InstallNativePreparedModel(restored->configuration.model,
        restored->neuron,restored->dataset,restored->parameters);
    ASSERT_EQ(installed.status,NativeModelBuildStatus::Adopted)<<installed.reason;
    targetOwner->Init();fixture.environment->GetModel()->Init();fixture.environment->GetModel()->Reset();
    ASSERT_TRUE(sourceOwner->NativeModelEditFailure().empty())<<sourceOwner->NativeModelEditFailure();
    ASSERT_TRUE(targetOwner->NativeModelEditFailure().empty())<<targetOwner->NativeModelEditFailure();
    EXPECT_EQ(targetOwner->NativeTrainingController().State(),NativeTrainingState::Idle);
    EXPECT_FALSE(targetOwner->NativeTrainingController().Certificate());
    std::vector<NativeProbeSample> sourceTrace,targetTrace;
    const auto request=[&](auto owner,const std::string& run,std::vector<NativeProbeSample>& trace) {
        NativeProbeRequest probe;probe.routing=std::is_same_v<Owner,NNeuronTimeLearnerBranch>?
            ProbeRouting::BranchSoloBurst:ProbeRouting::ClassicBurst;
        probe.activeInput=0;probe.inputId="input0";probe.protocolRevision="physical-data-roundtrip-burst-v1";
        probe.baseModelRevision=fixture.initialIdentity["sha256"].toString().toStdString();probe.expectedInputIsi={.01,.08};
        auto neuron=owner->template GetComponentL<NPulseNeuron>("Neuron",true);
        auto source=owner->template GetComponentL<NPulseGeneratorTransit>("DatasetMatrix.Generator1",true);
        probe.readModelRevision=[neuron,source] {
            return NmsdkTools::IdentifyModel(UEPtr<UContainer>(neuron.Get()),{{&source->Output,"burst"}})["sha256"].toString().toStdString();
        };
        probe.onSample=[&trace](const NativeProbeSample& sample){trace.push_back(sample);};
        auto& spec=probe.specification;spec.runId=run;spec.trialId=run+"/trial0";spec.sampleId="target";
        spec.patternHash=NmsdkTools::CanonicalModelDataSha256(QJsonArray{.01,.08}).toStdString();
        spec.end=.3;spec.maximumSampleGap=.0005;spec.maximumSamples=1002;
        spec.stimulusProfile=restored->configuration.stimulusProfile;spec.expectedStimulusIds={"pulse0","pulse1"};
        spec.windows={{"input0",0,.009,.07,"pulse0"}};return probe;
    };
    sourceOwner->QueueNativeProbe(request(sourceOwner,"source",sourceTrace));
    targetOwner->QueueNativeProbe(request(targetOwner,"target",targetTrace));
    std::optional<NativeProbeResult> sourceResult,targetResult;
    for(int tick=0;tick<1002 && (!sourceResult || !targetResult);++tick)
    {
        fixture.environment->GetModel()->Calculate();fixture.environment->IncreaseModelTimeByStep();
        if(!sourceResult)sourceResult=sourceOwner->TakeNativeProbeResult();
        if(!targetResult)targetResult=targetOwner->TakeNativeProbeResult();
    }
    ASSERT_TRUE(sourceResult);ASSERT_TRUE(targetResult);ASSERT_TRUE(sourceResult->observation);ASSERT_TRUE(targetResult->observation);
    EXPECT_EQ(sourceResult->status,NativeProbeStatus::Completed);EXPECT_EQ(targetResult->status,NativeProbeStatus::Completed);
    EXPECT_TRUE(sourceResult->observation->complete);EXPECT_TRUE(targetResult->observation->complete);
    // Transfer must preserve the actual response and its measurement status.
    // This native stock profile can have two peaks in the declared window;
    // ambiguity is an honest measurement result, not a failed model transfer.
    // Do not change its physics/window or silently turn ambiguity into valid.
    for(const auto* result:{&*sourceResult,&*targetResult})
        EXPECT_TRUE(result->observation->valid || result->observation->reasons==
            (std::vector<std::string>{"peak_ambiguous:input0"}));
    const auto comparableObservation=[](const NativeProbeResult& result) {
        auto observation=EncodeNativeProbeEvidence(result)["observation"].toObject();
        auto specification=observation["specification"].toObject();
        specification.remove("run_id");specification.remove("trial_id");
        observation["specification"]=specification;return observation;
    };
    EXPECT_EQ(comparableObservation(*sourceResult),comparableObservation(*targetResult));
    ASSERT_EQ(sourceTrace.size(),targetTrace.size());ASSERT_GT(sourceTrace.size(),500u);
    EXPECT_EQ(sourceTrace.size(),sourceResult->observation->sampleCount);
    double largestResponse=0.;
    for(std::size_t i=0;i<sourceTrace.size();++i)
    {
        EXPECT_EQ(sourceTrace[i].time,targetTrace[i].time);EXPECT_EQ(sourceTrace[i].stimulus,targetTrace[i].stimulus);
        ASSERT_EQ(sourceTrace[i].potentials.size(),targetTrace[i].potentials.size());
        EXPECT_EQ(sourceTrace[i].potentials,targetTrace[i].potentials);
        for(std::size_t channel=0;channel<sourceTrace[i].potentials.size();++channel)
        {
            ASSERT_TRUE(std::isfinite(sourceTrace[i].potentials[channel]));ASSERT_TRUE(std::isfinite(targetTrace[i].potentials[channel]));
            largestResponse=std::max(largestResponse,std::fabs(sourceTrace[i].potentials[channel]-sourceTrace.front().potentials[channel]));
        }
    }
    EXPECT_GT(largestResponse,1e-6);
    ASSERT_EQ(sourceResult->observation->stimuli.size(),2u);
    ASSERT_EQ(sourceResult->observation->stimuli.size(),targetResult->observation->stimuli.size());
    for(std::size_t i=0;i<2;++i)
    {
        EXPECT_EQ(sourceResult->observation->stimuli[i].id,targetResult->observation->stimuli[i].id);
        EXPECT_EQ(sourceResult->observation->stimuli[i].time,targetResult->observation->stimuli[i].time);
    }
    EXPECT_EQ(fixture.CurrentIdentity(),fixture.initialIdentity);
    if(const char* output=std::getenv("TIMELEARNER_EXECUTION_OUTPUT"))
    {
        const QString stem=(std::is_same_v<Owner,NNeuronTimeLearnerBranch>?
            QString("physical-model-roundtrip-Branch"):QString("physical-model-roundtrip-Classic"))+(withCapacitance?"-C0":"");
        std::ostringstream trace;trace<<std::setprecision(17)<<"time,actual_input";
        for(std::size_t channel=0;channel<sourceTrace.front().potentials.size();++channel)
            trace<<",source_soma"<<channel+1<<",restored_soma"<<channel+1;
        trace<<'\n';
        for(std::size_t i=0;i<sourceTrace.size();++i)
        {
            trace<<sourceTrace[i].time<<','<<sourceTrace[i].stimulus;
            for(std::size_t channel=0;channel<sourceTrace[i].potentials.size();++channel)
                trace<<','<<sourceTrace[i].potentials[channel]<<','<<targetTrace[i].potentials[channel];
            trace<<'\n';
        }
        const auto write=[&](const QString& suffix,const QByteArray& bytes) {
            QFile file(QDir(QString::fromLocal8Bit(output)).filePath(stem+suffix));
            ASSERT_TRUE(file.open(QIODevice::WriteOnly|QIODevice::NewOnly));ASSERT_EQ(file.write(bytes),bytes.size());
        };
        write(".csv",QByteArray::fromStdString(trace.str()));
        if(withCapacitance)write("-model-data.json",QJsonDocument(model).toJson(QJsonDocument::Compact));
        write(".json",QJsonDocument(QJsonObject{{"kind","timelearner_physical_model_roundtrip_fixture"},
            {"schema_version",1},{"model_revision",model["model_revision"]},{"source_boundary",model["source_boundary"]},
            {"source_probe",EncodeNativeProbeEvidence(*sourceResult)},{"restored_probe",EncodeNativeProbeEvidence(*targetResult)},
            {"trace",stem+".csv"},{"model_data_sha256",model["sha256"]},
            {"training_certificate_transferred",false},{"scientific_verdict",QJsonValue(QJsonValue::Null)}}).toJson());
    }
}

TEST(NativePhysicalModelData,ClassicCompleteGraphAndAsymmetricInputsRoundtripWithoutProofAuthority)
{Roundtrip<NNeuronTimeLearner>();}
TEST(NativePhysicalSnapshot,ClassicNativeBurstRoundtripWithoutHistoryExport)
{Roundtrip<NNeuronTimeLearner>(true);}
TEST(NativePhysicalSnapshot,BranchNativeBurstRoundtripWithoutHistoryExport)
{Roundtrip<NNeuronTimeLearnerBranch>(true);}
TEST(NativePhysicalSnapshot,ClassicIndividualCapacitanceAndBurstRoundtripWithoutHistoryExport)
{Roundtrip<NNeuronTimeLearner>(true,true);}
TEST(NativePhysicalSnapshot,BranchIndividualCapacitanceAndBurstRoundtripWithoutHistoryExport)
{Roundtrip<NNeuronTimeLearnerBranch>(true,true);}

template<class Owner> void ClosedSnapshot(unsigned frequency,Normalization normalization,std::size_t inputCount=2)
{
    Fixture fixture;fixture.Create<Owner>(frequency,normalization,false,inputCount);ASSERT_FALSE(::testing::Test::HasFatalFailure());
    auto owner=dynamic_pointer_cast<Owner>(fixture.sourceNeuron->GetOwner());ASSERT_TRUE(owner);
    QJsonObject captured;std::size_t delivered=0;bool fullStateDelivered=false;
    ConfiguredNativeEvidenceSinks sinks;
    sinks.onPhysicalModelSnapshot=[&](const QJsonObject& value) {
        captured=value;++delivered;
        // Simulate a persistence failure at the first export boundary. The
        // callback must precede all full-package delivery; the snapshot remains
        // physical DATA and cannot be promoted to a completed Train result.
        throw std::runtime_error("intentional_physical_snapshot_sink_failure");
    };
    owner->SetConfiguredNativeEvidenceSinks(sinks);
    try {
        owner->ExportNativeLearnedBoundary(Implementation,[&](const QJsonObject&){fullStateDelivered=true;});
        FAIL()<<"Snapshot sink failure must abort full export";
    } catch(const std::runtime_error& error) {
        EXPECT_STREQ(error.what(),"intentional_physical_snapshot_sink_failure");
    }
    owner->SetConfiguredNativeEvidenceSinks({});
    ASSERT_EQ(delivered,1u);ASSERT_FALSE(captured.isEmpty());EXPECT_FALSE(fullStateDelivered);
    EXPECT_EQ(captured["schema_version"],QJsonValue(4));EXPECT_TRUE(captured["certificate"].isNull());
    EXPECT_EQ(captured["source_boundary"].toObject()["kind"],QJsonValue("timelearner_closed_physical_snapshot"));
    EXPECT_EQ(captured["capture_record"].toObject()["training_outcome"],QJsonValue("external_stop"));
    EXPECT_EQ(captured["capture_record"].toObject()["run_id"],
        QJsonValue(QString::fromStdString(ParseConfiguredNativeTraining(owner->ControllerConfiguration.GetData()).runId)));
    EXPECT_EQ(captured["capture_record"].toObject()["session_run_id"],
        QJsonValue(QString::fromStdString(owner->NativeTrainingController().Plan().search.runId)));
    EXPECT_NE(captured["capture_record"].toObject()["run_id"],captured["capture_record"].toObject()["session_run_id"]);
    EXPECT_EQ(captured["model_revision"],fixture.initialIdentity["sha256"]);
    const auto prepared=PrepareNativePhysicalModelData(captured,fixture.storage,fixture.environment,Implementation);
    EXPECT_EQ(prepared->parameters,owner->ReadNativeParameters());EXPECT_TRUE(prepared->capacitanceState.isEmpty());
    EXPECT_THROW(PrepareNativeLearnedState(captured,fixture.storage,fixture.environment,Implementation),std::invalid_argument);
    EXPECT_THROW(PrepareNativeFrozenPhysicalModelData(captured,fixture.storage,fixture.environment,Implementation),std::invalid_argument);
    const auto recognition=ConvertNativeSoloPhysicalModelDataToRecognition(captured,{}, {},fixture.storage,fixture.environment,Implementation);
    EXPECT_EQ(recognition["source_model_data"],QJsonValue(captured));
    EXPECT_FALSE(recognition.contains("capture_record"));EXPECT_FALSE(recognition.contains("capacitance_state"));
    EXPECT_EQ(recognition["neuron"].toObject()["metadata"].toObject()["state_kind"],QJsonValue("diagnostic_recognition"));
    EXPECT_NO_THROW(PrepareNativeFrozenPhysicalModelData(recognition,fixture.storage,fixture.environment,Implementation));
    const auto candidate=CreateNativePhysicalThresholdCandidate(recognition,1e-5,fixture.storage,fixture.environment,Implementation);
    EXPECT_NO_THROW(PrepareNativeFrozenPhysicalModelData(candidate,fixture.storage,fixture.environment,Implementation));
    for(int fault=0;fault<4;++fault) {
        auto bad=captured;
        if(fault==0)bad["certificate"]=QJsonObject{};
        if(fault==1 || fault==2) {
            auto r=bad["capture_record"].toObject();
            if(fault==1)r["model_epoch"]=true;else r["dataset_sha256"]=QString(64,'0');
            bad["capture_record"]=Signed(r);auto b=bad["source_boundary"].toObject();
            b["sha256"]=bad["capture_record"].toObject()["sha256"];bad["source_boundary"]=b;
        }
        if(fault==3){auto b=bad["source_boundary"].toObject();b["kind"]="timelearner_stopped_state";bad["source_boundary"]=b;}
        bad=Signed(bad);EXPECT_THROW(PrepareNativePhysicalModelData(bad,fixture.storage,fixture.environment,Implementation),std::invalid_argument);
    }
    EXPECT_EQ(fixture.CurrentIdentity(),fixture.initialIdentity);
    if(const char* directory=std::getenv("TIMELEARNER_EXECUTION_OUTPUT")) {
        const QString stem=QString("physical-snapshot-%1-%2-%3").arg(std::is_same_v<Owner,NNeuronTimeLearnerBranch>?"Branch":"Classic")
            .arg(frequency).arg(normalization==Normalization::SynapseCount?"N0":"N1");
        const QString dimension=inputCount==2?QString():"-M"+QString::number(qulonglong(inputCount));
        for(const auto& item:std::vector<std::pair<QString,QJsonObject>>{{"-solo.json",captured},{"-recognition.json",recognition},{"-candidate.json",candidate}}) {
            QFile file(QDir(QString::fromLocal8Bit(directory)).filePath(stem+dimension+item.first));
            ASSERT_TRUE(file.open(QIODevice::WriteOnly|QIODevice::NewOnly));
            const auto bytes=QJsonDocument(item.second).toJson(QJsonDocument::Compact);ASSERT_EQ(file.write(bytes),bytes.size());
        }
    }
}
TEST(NativePhysicalSnapshot,ClassicN0At2000){ClosedSnapshot<NNeuronTimeLearner>(2000,Normalization::SynapseCount);}
TEST(NativePhysicalSnapshot,ClassicN1At2000){ClosedSnapshot<NNeuronTimeLearner>(2000,Normalization::TipResistance);}
TEST(NativePhysicalSnapshot,BranchN0At2000){ClosedSnapshot<NNeuronTimeLearnerBranch>(2000,Normalization::SynapseCount);}
TEST(NativePhysicalSnapshot,BranchN1At2000){ClosedSnapshot<NNeuronTimeLearnerBranch>(2000,Normalization::TipResistance);}
TEST(NativePhysicalSnapshot,ClassicN0At20000){ClosedSnapshot<NNeuronTimeLearner>(20000,Normalization::SynapseCount);}
TEST(NativePhysicalSnapshot,ClassicN1At20000){ClosedSnapshot<NNeuronTimeLearner>(20000,Normalization::TipResistance);}
TEST(NativePhysicalSnapshot,BranchN0At20000){ClosedSnapshot<NNeuronTimeLearnerBranch>(20000,Normalization::SynapseCount);}
TEST(NativePhysicalSnapshot,BranchN1At20000){ClosedSnapshot<NNeuronTimeLearnerBranch>(20000,Normalization::TipResistance);}
TEST(NativePhysicalSnapshot,ClassicM1){ClosedSnapshot<NNeuronTimeLearner>(2000,Normalization::SynapseCount,1);}
TEST(NativePhysicalSnapshot,BranchM1){ClosedSnapshot<NNeuronTimeLearnerBranch>(2000,Normalization::SynapseCount,1);}
TEST(NativePhysicalSnapshot,ClassicM4){ClosedSnapshot<NNeuronTimeLearner>(2000,Normalization::SynapseCount,4);}
TEST(NativePhysicalSnapshot,BranchM4){ClosedSnapshot<NNeuronTimeLearnerBranch>(2000,Normalization::SynapseCount,4);}
TEST(NativePhysicalSnapshot,ClassicM5){ClosedSnapshot<NNeuronTimeLearner>(2000,Normalization::SynapseCount,5);}
TEST(NativePhysicalSnapshot,BranchM5){ClosedSnapshot<NNeuronTimeLearnerBranch>(2000,Normalization::SynapseCount,5);}
TEST(NativePhysicalModelData,BranchCompleteGraphAndAsymmetricInputsRoundtripWithoutProofAuthority)
{Roundtrip<NNeuronTimeLearnerBranch>();}

TEST(NativePhysicalModelData,ResignedParameterOrClassContradictionsCannotReplaceTheNativeGraph)
{
    Fixture fixture;fixture.Create<NNeuronTimeLearner>();ASSERT_FALSE(::testing::Test::HasFatalFailure());
    const auto model=ExportNativePhysicalModelData(fixture.source,fixture.storage,fixture.environment,Implementation);
    auto changed=model;auto parameters=changed["parameters"].toArray();auto input=parameters[0].toObject();
    input["resistance"]=1.25*input["resistance"].toDouble();parameters[0]=input;changed["parameters"]=parameters;
    EXPECT_THROW(PrepareNativePhysicalModelData(Signed(changed),fixture.storage,fixture.environment,Implementation),std::invalid_argument);
    changed=model;auto configuration=changed["configuration"].toObject();auto declaration=configuration["model"].toObject();
    declaration["neuron_class"]="AClassDifferentFromTheArchivedNeuron";configuration["model"]=declaration;changed["configuration"]=configuration;
    EXPECT_THROW(PrepareNativePhysicalModelData(Signed(changed),fixture.storage,fixture.environment,Implementation),std::invalid_argument);
    EXPECT_EQ(fixture.CurrentIdentity(),fixture.initialIdentity);
}

TEST(NativePhysicalModelData,DataCannotAcquireCertificateCheckpointOrDifferentTrainingTargetByResigning)
{
    Fixture fixture;fixture.Create<NNeuronTimeLearnerBranch>();ASSERT_FALSE(::testing::Test::HasFatalFailure());
    const auto model=ExportNativePhysicalModelData(fixture.source,fixture.storage,fixture.environment,Implementation);
    for(const auto& field:{"certificate","dynamic_checkpoint","data_only"})
    {
        auto changed=model;changed[field]=QString::fromLatin1(field)=="certificate"?QJsonValue(QJsonObject{{"status","exact"}}):
            QJsonValue(QString::fromLatin1(field)=="dynamic_checkpoint");
        EXPECT_THROW(PrepareNativePhysicalModelData(Signed(changed),fixture.storage,fixture.environment,Implementation),std::invalid_argument);
    }
    auto changed=model;auto protocol=changed["protocol"].toObject();protocol["pattern_hash"]=QString(64,'0');changed["protocol"]=protocol;
    EXPECT_THROW(PrepareNativePhysicalModelData(Signed(changed),fixture.storage,fixture.environment,Implementation),std::invalid_argument);
    EXPECT_EQ(fixture.CurrentIdentity(),fixture.initialIdentity);
}

template<class Owner> void FrozenDataMatchesOriginalRecognition(bool explicitDataConversion=false,bool thresholdCandidate=false)
{
    Fixture fixture;fixture.Create<Owner>();ASSERT_FALSE(::testing::Test::HasFatalFailure());
    auto recognition=ConvertNativeStoppedToDiagnosticRecognition(fixture.source,NativeRecognitionSpec{},
        fixture.storage,fixture.environment,Implementation);
    auto data=explicitDataConversion?ConvertNativeSoloPhysicalModelDataToRecognition(
        ExportNativePhysicalModelData(fixture.source,fixture.storage,fixture.environment,Implementation),NativeRecognitionSpec{}, {},
        fixture.storage,fixture.environment,Implementation):
        ExportNativePhysicalModelData(recognition,fixture.storage,fixture.environment,Implementation);
    if(thresholdCandidate)
    {
        recognition=CreateNativeDiagnosticThresholdCandidate(recognition,1e-5,fixture.storage,fixture.environment,Implementation);
        data=CreateNativePhysicalThresholdCandidate(data,1e-5,fixture.storage,fixture.environment,Implementation);
    }
    const auto create=[&](const char* name) {
        auto owner=dynamic_pointer_cast<Owner>(fixture.storage->TakeObject(
            std::is_same_v<Owner,NNeuronTimeLearnerBranch>?"NNeuronTimeLearnerBranch":"NNeuronTimeLearner"));
        if(!owner)throw std::runtime_error("missing_frozen_fixture_owner");
        owner->Name=name;owner->SetEnvironment(fixture.environment);owner->SetGlobalTimeStep(2000);
        UEPtr<UContainer> component=owner;
        if(fixture.environment->GetModel()->AddComponent(component)==ForbiddenId)
            throw std::runtime_error("cannot_attach_frozen_fixture_owner");
        return owner;
    };
    auto original=create("FullSource"),restored=create("PhysicalData");
    auto result=original->ImportNativeDiagnosticRecognitionState(recognition,Implementation);
    ASSERT_EQ(result.status,NativeModelBuildStatus::Adopted)<<result.reason;
    result=restored->ImportNativePhysicalModelData(data,Implementation);
    ASSERT_EQ(result.status,NativeModelBuildStatus::Adopted)<<result.reason;
    // The fixture's parent model is already initialized. UModule::Init is
    // idempotent and does not initialize newly attached owners on a second
    // call. Initialize the two fresh components through their native lifecycle
    // before asking the existing scheduler to calculate them.
    original->Init();restored->Init();
    auto model=fixture.environment->GetModel();model->Init();model->Reset();
    ASSERT_TRUE(original->IsInit());ASSERT_TRUE(restored->IsInit());
    ASSERT_TRUE(original->NativeModelEditFailure().empty())<<original->NativeModelEditFailure();
    ASSERT_TRUE(restored->NativeModelEditFailure().empty())<<restored->NativeModelEditFailure();
    EXPECT_FALSE(original->HasNativePhysicalModelData());EXPECT_TRUE(restored->HasNativePhysicalModelData());
    EXPECT_EQ(restored->NativeTrainingController().State(),NativeTrainingState::Idle);
    EXPECT_FALSE(restored->NativeTrainingController().Certificate());EXPECT_FALSE(restored->IsNeedToTrain.GetData());
    EXPECT_EQ(restored->ExportNativePhysicalModelData(Implementation),data);
    EXPECT_THROW(restored->ExportNativeRecognitionState(Implementation),std::logic_error);
    EXPECT_THROW(restored->BeginNativeTraining(NativeTrainingPlan{}),std::logic_error);
    for(int pattern=0;pattern<2;++pattern)
    {
        NativeRecognitionTrialRequest request;request.runId="full-source";
        request.trialId="pattern"+std::to_string(pattern);request.sampleId=request.trialId;
        request.label=pattern?"foil":"target";request.pattern=original->InputPattern.GetData();
        if(pattern)request.pattern(1,0)*=2.;
        QJsonArray isi;for(int i=0;i<2;++i)isi.append(request.pattern(i,0));
        request.patternHash=NmsdkTools::CanonicalModelDataSha256(isi).toStdString();
        request.duration=.4;request.maximumSamples=1002;request.recordThresholdPotential=true;
        original->QueueNativeRecognitionTrial(request);request.runId="physical-data";
        restored->QueueNativeRecognitionTrial(request);
        // A queued trial must survive a refused replacement unchanged.
        const auto busy=restored->ImportNativePhysicalModelData(data,Implementation);
        EXPECT_EQ(busy.status,NativeModelBuildStatus::Rejected);EXPECT_FALSE(busy.modelMayHaveChanged);
        std::optional<NativeRecognitionTrialObservation> before,after;
        for(int tick=0;tick<1002 && (!before || !after);++tick)
        {
            model->Calculate();fixture.environment->IncreaseModelTimeByStep();
            if(!before)before=original->TakeNativeRecognitionTrialResult();
            if(!after)after=restored->TakeNativeRecognitionTrialResult();
        }
        ASSERT_TRUE(before);ASSERT_TRUE(after);
        ASSERT_TRUE(before->complete)<<before->reason;ASSERT_TRUE(after->complete)<<after->reason;
        ASSERT_TRUE(before->valid)<<before->reason;ASSERT_TRUE(after->valid)<<after->reason;
        EXPECT_EQ(before->stimulusTimes.size(),2u);EXPECT_EQ(before->samples.size(),801u);
        EXPECT_EQ(before->modelBefore,before->modelAfter);EXPECT_EQ(before->modelBefore,after->modelBefore);
        EXPECT_EQ(after->modelBefore,after->modelAfter);
        const auto comparable=[](const NativeRecognitionTrialObservation& observation) {
            auto value=NativeRecognitionTrialJson(observation);value.remove("run_id");return value;
        };
        EXPECT_EQ(comparable(*before),comparable(*after));
        if(thresholdCandidate)EXPECT_GT(NativeRecognitionTrialJson(*before)["spike_count"].toInt(),0);
        EXPECT_EQ(restored->ExportNativePhysicalModelData(Implementation),data);
        EXPECT_EQ(original->ExportNativeRecognitionState(Implementation),recognition);
        if(const char* output=std::getenv("TIMELEARNER_EXECUTION_OUTPUT"))
        {
            const QString stem=QString(thresholdCandidate?"physical-data-threshold-":explicitDataConversion?"physical-data-converted-":"physical-data-frozen-")+
                (std::is_same_v<Owner,NNeuronTimeLearnerBranch>?"Branch":"Classic")+(pattern?"-foil":"-target");
            QFile json(QDir(QString::fromLocal8Bit(output)).filePath(stem+".json"));
            ASSERT_TRUE(json.open(QIODevice::WriteOnly|QIODevice::NewOnly));
            const auto bytes=QJsonDocument(QJsonObject{{"kind","timelearner_frozen_physical_data_fixture"},
                {"schema_version",1},{"source_boundary",data["source_boundary"]},{"model_data_sha256",data["sha256"]},
                {"full_source",NativeRecognitionTrialJson(*before)},{"physical_data",NativeRecognitionTrialJson(*after)},
                {"training_certificate_transferred",false},{"scientific_verdict",QJsonValue(QJsonValue::Null)}}).toJson();
            ASSERT_EQ(json.write(bytes),bytes.size());
            if(pattern==0)
            {
                const auto prefix=QString(thresholdCandidate?"physical-data-threshold-":explicitDataConversion?"physical-data-converted-":"physical-data-frozen-")+
                    (std::is_same_v<Owner,NNeuronTimeLearnerBranch>?"Branch":"Classic");
                for(const auto& item:{std::make_pair("-model-data.json",data),std::make_pair("-source.json",recognition)})
                {
                    QFile artifact(QDir(QString::fromLocal8Bit(output)).filePath(prefix+item.first));
                    ASSERT_TRUE(artifact.open(QIODevice::WriteOnly|QIODevice::NewOnly));
                    const auto raw=QJsonDocument(item.second).toJson();ASSERT_EQ(artifact.write(raw),raw.size());
                }
            }
            std::ostringstream trace;trace<<std::setprecision(17)<<"time,actual_input,full_lt,restored_lt,full_lt_potential,restored_lt_potential";
            for(std::size_t channel=0;channel<before->samples.front().somaPotentials.size();++channel)
                trace<<",full_soma"<<channel+1<<",restored_soma"<<channel+1;
            trace<<'\n';ASSERT_EQ(before->samples.size(),after->samples.size());
            for(std::size_t i=0;i<before->samples.size();++i)
            {
                const auto& a=before->samples[i];const auto& b=after->samples[i];
                trace<<a.time<<','<<a.stimulus<<','<<a.ltOutput<<','<<b.ltOutput<<','<<a.thresholdPotential<<','<<b.thresholdPotential;
                ASSERT_EQ(a.somaPotentials.size(),b.somaPotentials.size());
                for(std::size_t channel=0;channel<a.somaPotentials.size();++channel)
                    trace<<','<<a.somaPotentials[channel]<<','<<b.somaPotentials[channel];
                trace<<'\n';
            }
            QFile csv(QDir(QString::fromLocal8Bit(output)).filePath(stem+".csv"));
            ASSERT_TRUE(csv.open(QIODevice::WriteOnly|QIODevice::NewOnly));const auto raw=trace.str();
            ASSERT_EQ(csv.write(raw.data(),qint64(raw.size())),qint64(raw.size()));
        }
    }
}

TEST(NativePhysicalModelData,ClassicFrozenDataMatchesFullSourceTargetAndFoilWithoutProofAuthority)
{FrozenDataMatchesOriginalRecognition<NNeuronTimeLearner>();}
TEST(NativePhysicalModelData,BranchFrozenDataMatchesFullSourceTargetAndFoilWithoutProofAuthority)
{FrozenDataMatchesOriginalRecognition<NNeuronTimeLearnerBranch>();}

template<class Owner> void FrozenPhysicalDynamicsContinuity(unsigned frequency)
{
    Fixture fixture;fixture.Create<Owner>(frequency);ASSERT_FALSE(::testing::Test::HasFatalFailure());
    constexpr bool branch=std::is_same_v<Owner,NNeuronTimeLearnerBranch>;
    const auto recognition=ConvertNativeStoppedToDiagnosticRecognition(fixture.source,NativeRecognitionSpec{},
        fixture.storage,fixture.environment,Implementation);
    const auto data=ExportNativePhysicalModelData(recognition,fixture.storage,fixture.environment,Implementation);
    auto model=fixture.environment->GetModel();
    const auto create=[&](const char* name) {
        auto owner=dynamic_pointer_cast<Owner>(fixture.storage->TakeObject(branch?
            "NNeuronTimeLearnerBranch":"NNeuronTimeLearner"));
        if(!owner)throw std::runtime_error("continuity_fixture_owner_missing");
        owner->Name=name;owner->SetEnvironment(fixture.environment);owner->SetGlobalTimeStep(frequency);
        UEPtr<UContainer> component=owner;
        if(model->AddComponent(component)==ForbiddenId)throw std::runtime_error("continuity_fixture_attach_failed");
        const auto installed=owner->ImportNativePhysicalModelData(data,Implementation);
        if(installed.status!=NativeModelBuildStatus::Adopted)throw std::runtime_error(installed.reason);
        owner->Init();return owner;
    };
    auto reset=create("ResetControl"),preserve=create("PreservedControl");
    model->Init();model->Reset();
    // End just after the second physical pulse. A long quiet tail would erase
    // the positive control and could not distinguish a real preserve from reset.
    const std::size_t trialTicks=std::size_t(frequency)*91/1000+4;
    const double duration=double(trialTicks)/frequency;
    const auto request=[&](const std::string& run,int index,RecognitionResetPolicy policy) {
        NativeRecognitionTrialRequest q;q.runId=run;q.trialId=run+"/"+std::to_string(index);
        q.sampleId="target";q.label="target";q.pattern.Assign(2,1,0.);
        q.pattern(0,0)=.01;q.pattern(1,0)=.08;
        q.patternHash=NmsdkTools::CanonicalModelDataSha256(QJsonArray{.01,.08}).toStdString();
        q.duration=duration;q.maximumSamples=trialTicks+1;q.resetPolicy=policy;q.recordThresholdPotential=true;
        return q;
    };
    const auto somas=[&](UEPtr<Owner> owner) {
        auto neuron=owner->template GetComponentL<NPulseNeuron>("Neuron",true);
        if(!neuron)throw std::runtime_error("continuity_fixture_neuron_missing");
        std::vector<double> values;
        for(std::size_t i=0;i<(branch?1u:2u);++i)
        {
            auto soma=neuron->template GetComponentL<NPulseMembrane>("Soma"+std::to_string(i+1),true);
            if(!soma || soma->SumPotential.GetRows()!=1 || soma->SumPotential.GetCols()!=1)
                throw std::runtime_error("continuity_fixture_soma_missing");
            values.push_back(soma->SumPotential(0,0));
        }
        return values;
    };
    QJsonArray observations;std::vector<double> baseline,priorEnd;
    double preservedDifference=0.;
    for(int iteration=0;iteration<2;++iteration)
    {
        const auto a=request("reset",iteration,RecognitionResetPolicy::PerTrial);
        const auto b=request("preserve",iteration,iteration==0?RecognitionResetPolicy::PerTrial:
                                                                     RecognitionResetPolicy::PreserveNeuronDynamics);
        reset->QueueNativeRecognitionTrial(a);preserve->QueueNativeRecognitionTrial(b);
        std::optional<NativeRecognitionTrialObservation> left,right;
        std::vector<std::vector<double>> independentLeft,independentRight;
        std::vector<double> independentTimes;
        for(std::size_t tick=0;tick<trialTicks+2 && (!left || !right);++tick)
        {
            const double time=fixture.environment->GetTime().GetDoubleTime();
            model->Calculate(); // One parent tick; neither owner is calculated separately.
            independentTimes.push_back(time);independentLeft.push_back(somas(reset));independentRight.push_back(somas(preserve));
            fixture.environment->IncreaseModelTimeByStep();
            if(!left)left=reset->TakeNativeRecognitionTrialResult();
            if(!right)right=preserve->TakeNativeRecognitionTrialResult();
        }
        ASSERT_TRUE(left);ASSERT_TRUE(right);ASSERT_TRUE(left->valid)<<left->reason;ASSERT_TRUE(right->valid)<<right->reason;
        ValidateNativeRecognitionObservation(a,*left);ValidateNativeRecognitionObservation(b,*right);
        ASSERT_EQ(left->samples.size(),trialTicks+1);ASSERT_EQ(right->samples.size(),left->samples.size());
        ASSERT_EQ(independentTimes.size(),left->samples.size());
        for(std::size_t i=0;i<left->samples.size();++i)
        {
            EXPECT_DOUBLE_EQ(left->samples[i].time,independentTimes[i]);
            EXPECT_DOUBLE_EQ(right->samples[i].time,independentTimes[i]);
            EXPECT_EQ(left->samples[i].somaPotentials,independentLeft[i]);
            EXPECT_EQ(right->samples[i].somaPotentials,independentRight[i]);
            if(iteration==0)EXPECT_EQ(left->samples[i].somaPotentials,right->samples[i].somaPotentials);
        }
        EXPECT_EQ(left->modelBefore,data["model_revision"].toString().toStdString());
        EXPECT_EQ(left->modelAfter,left->modelBefore);EXPECT_EQ(right->modelBefore,left->modelBefore);
        EXPECT_EQ(right->modelAfter,left->modelBefore);
        if(iteration==0)
        {
            baseline=left->samples.front().somaPotentials;priorEnd=left->samples.back().somaPotentials;
            double signal=0.;
            for(std::size_t i=0;i<baseline.size();++i)signal=std::max(signal,std::abs(priorEnd[i]-baseline[i]));
            ASSERT_GT(signal,1.e-6)<<"No residual physical response at the declared boundary";
        }
        else
        {
            EXPECT_EQ(left->samples.front().somaPotentials,baseline); // Model-native rest, not an assumed zero.
            for(std::size_t i=0;i<baseline.size();++i)
                preservedDifference=std::max(preservedDifference,std::abs(right->samples.front().somaPotentials[i]-baseline[i]));
            EXPECT_GT(preservedDifference,1.e-6)<<"Preserve did not retain the measured physical dynamics";
            const auto previous=observations.first().toObject()["reset"].toObject();
            EXPECT_NEAR(left->begin,previous["end"].toDouble()+1./frequency,1.e-12);
            EXPECT_NEAR(right->begin,left->begin,1.e-12);
            EXPECT_EQ(left->samples.front().stimulus,0.);EXPECT_EQ(right->samples.front().stimulus,0.);
        }
        EXPECT_EQ(reset->ExportNativePhysicalModelData(Implementation),data);
        EXPECT_EQ(preserve->ExportNativePhysicalModelData(Implementation),data);
        EXPECT_EQ(reset->NativeTrainingController().State(),NativeTrainingState::Idle);
        EXPECT_EQ(preserve->NativeTrainingController().State(),NativeTrainingState::Idle);
        EXPECT_FALSE(reset->IsNeedToTrain.GetData());EXPECT_FALSE(preserve->IsNeedToTrain.GetData());
        observations.append(QJsonObject{{"reset",NativeRecognitionTrialJson(*left)},
                                       {"preserve",NativeRecognitionTrialJson(*right)}});
    }
    if(const char* output=std::getenv("TIMELEARNER_EXECUTION_OUTPUT"))
    {
        const auto stem=QString("physical-continuity-")+(branch?"Branch":"Classic")+"-"+QString::number(frequency);
        QFile file(QDir(QString::fromLocal8Bit(output)).filePath(stem+".json"));
        ASSERT_TRUE(file.open(QIODevice::WriteOnly|QIODevice::NewOnly));
        const auto bytes=QJsonDocument(QJsonObject{{"kind","timelearner_physical_dynamics_continuity_fixture"},
            {"schema_version",1},{"frequency_hz",double(frequency)},{"model_data_sha256",data["sha256"]},
            {"model_revision",data["model_revision"]},{"observations",observations},
            {"preserved_first_sample_difference",preservedDifference},
            {"new_training_performed",false},{"production_continuous_wrapper_verified",false},
            {"scientific_verdict",QJsonValue(QJsonValue::Null)}}).toJson();
        ASSERT_EQ(file.write(bytes),bytes.size());
    }
}

template<class Owner> void ExplicitDataConversionPostTuneAndNoProof()
{
    Fixture fixture;fixture.Create<Owner>();ASSERT_FALSE(::testing::Test::HasFatalFailure());
    const auto solo=ExportNativePhysicalModelData(fixture.source,fixture.storage,fixture.environment,Implementation);
    const auto originalSolo=solo;const auto originalSource=fixture.source;
    const auto base=ConvertNativeSoloPhysicalModelDataToRecognition(solo,{}, {},fixture.storage,fixture.environment,Implementation);
    EXPECT_EQ(base["schema_version"],QJsonValue(2));EXPECT_EQ(base["source_boundary"],solo["source_boundary"]);
    EXPECT_EQ(base["source_model_data"],solo);EXPECT_TRUE(base["certificate"].isNull());
    EXPECT_EQ(base,ConvertNativeSoloPhysicalModelDataToRecognition(solo,{}, {},fixture.storage,fixture.environment,Implementation));
    EXPECT_THROW(ConvertNativeSoloPhysicalModelDataToRecognition(base,{}, {},fixture.storage,fixture.environment,Implementation),std::invalid_argument);
    EXPECT_THROW(ConvertNativeSoloPhysicalModelDataToRecognition(solo,{}, {1.,2.},fixture.storage,fixture.environment,Implementation),std::invalid_argument);
    EXPECT_THROW(PrepareNativeLearnedState(base,fixture.storage,fixture.environment,Implementation),std::invalid_argument);
    EXPECT_THROW(PrepareNativeDiagnosticRecognitionState(base,fixture.storage,fixture.environment,Implementation),std::invalid_argument);
    for(auto mode:{NativePostTuneMode::Off,NativePostTuneMode::KeepDone,NativePostTuneMode::CanonRmin,
                  NativePostTuneMode::FlatLastR,NativePostTuneMode::SearchSyntheticCandidate})
    {
        SCOPED_TRACE(int(mode));NativeRecognitionSpec spec;NativePostTuneSpec post;
        post.mode=mode;post.sourceModelRevision=base["model_revision"].toString().toStdString();
        if(mode==NativePostTuneMode::CanonRmin){post.canonicalFloor=30e6;post.canonicalLast=50e6;}
        if(mode==NativePostTuneMode::FlatLastR)post.canonicalLast=50e6;
        if(mode==NativePostTuneMode::SearchSyntheticCandidate)post.requestedResistances={40e6,60e6};
        if(mode!=NativePostTuneMode::Off && mode!=NativePostTuneMode::KeepDone)post.resistanceBounds={{1e6,1e9},{1e6,1e9}};
        spec.postTune=post;
        const auto converted=ConvertNativeSoloPhysicalModelDataToRecognition(solo,spec,{},fixture.storage,fixture.environment,Implementation);
        const auto full=ConvertNativeStoppedToDiagnosticRecognition(fixture.source,spec,fixture.storage,fixture.environment,Implementation);
        EXPECT_EQ(converted["neuron"],full["neuron"]);EXPECT_EQ(converted["model_revision"],full["model_revision"]);
        EXPECT_EQ(converted["parameters"],full["recognition_inputs"]);EXPECT_EQ(converted["conversion_record"],full["conversion_record"]);
        if(const char* output=std::getenv("TIMELEARNER_EXECUTION_OUTPUT"))
        {
            const QString name=QString("physical-data-post-")+(std::is_same_v<Owner,NNeuronTimeLearnerBranch>?"Branch":"Classic")+
                "-"+QString::number(int(mode))+".json";
            QFile file(QDir(QString::fromLocal8Bit(output)).filePath(name));ASSERT_TRUE(file.open(QIODevice::WriteOnly|QIODevice::NewOnly));
            const auto raw=QJsonDocument(converted).toJson();ASSERT_EQ(file.write(raw),raw.size());
        }
        const auto frozen=PrepareNativeFrozenPhysicalModelData(converted,fixture.storage,fixture.environment,Implementation);
        EXPECT_EQ(frozen->modelRevision,converted["model_revision"].toString().toStdString());
        EXPECT_FALSE(frozen->calibrationConfirmed);EXPECT_FALSE(frozen->configuration.model.allowMutedInputBaseline);
        EXPECT_EQ(solo,originalSolo);EXPECT_EQ(fixture.source,originalSource);EXPECT_EQ(fixture.CurrentIdentity(),fixture.initialIdentity);
    }
}
TEST(NativePhysicalDataConversion,ClassicPostTuneAllModesMatchFullNativeConversionWithoutHistoryOrAuthority)
{ExplicitDataConversionPostTuneAndNoProof<NNeuronTimeLearner>();}
TEST(NativePhysicalDataConversion,BranchPostTuneAllModesMatchFullNativeConversionWithoutHistoryOrAuthority)
{ExplicitDataConversionPostTuneAndNoProof<NNeuronTimeLearnerBranch>();}
TEST(NativePhysicalDataConversion,ClassicTargetAndFoilMatchFullNativeConversion)
{FrozenDataMatchesOriginalRecognition<NNeuronTimeLearner>(true);}
TEST(NativePhysicalDataConversion,BranchTargetAndFoilMatchFullNativeConversion)
{FrozenDataMatchesOriginalRecognition<NNeuronTimeLearnerBranch>(true);}
TEST(NativePhysicalDataConversion,ResignedTransitionCannotChangeGraphSourceOrAcquireAuthority)
{
    Fixture fixture;fixture.Create<NNeuronTimeLearnerBranch>();ASSERT_FALSE(::testing::Test::HasFatalFailure());
    const auto solo=ExportNativePhysicalModelData(fixture.source,fixture.storage,fixture.environment,Implementation);
    const auto converted=ConvertNativeSoloPhysicalModelDataToRecognition(solo,{}, {},fixture.storage,fixture.environment,Implementation);
    for(int fault=0;fault<7;++fault)
    {
        SCOPED_TRACE(fault);auto damaged=converted;
        if(fault==0)damaged["certificate"]=QJsonObject{};
        if(fault==1)damaged["data_only"]=false;
        if(fault==2)damaged["source_model_data"]=converted;
        if(fault==3){auto parameters=damaged["parameters"].toArray();auto input=parameters[0].toObject();input["resistance"]=77e6;parameters[0]=input;damaged["parameters"]=parameters;}
        if(fault==4){auto boundary=damaged["source_boundary"].toObject();boundary["kind"]="timelearner_recognition_state";boundary["state_kind"]="recognition";damaged["source_boundary"]=boundary;}
        if(fault==5){auto record=damaged["conversion_record"].toObject();record["source_solo_sha256"]=QString(64,'0');damaged["conversion_record"]=record;}
        if(fault==6)damaged["reference_amplitudes"]=QJsonArray{1.,2.};
        EXPECT_THROW(PrepareNativeFrozenPhysicalModelData(Signed(damaged),fixture.storage,fixture.environment,Implementation),std::invalid_argument);
        EXPECT_EQ(fixture.CurrentIdentity(),fixture.initialIdentity);
    }
}
TEST(NativePhysicalDataConversion,BranchN1UsesDeclaredReferenceDataAndNativeBounds)
{
    Fixture fixture;fixture.Create<NNeuronTimeLearnerBranch>(2000,Normalization::TipResistance);ASSERT_FALSE(::testing::Test::HasFatalFailure());
    const auto solo=ExportNativePhysicalModelData(fixture.source,fixture.storage,fixture.environment,Implementation);
    NativeRecognitionSpec specification;specification.mode=RecognitionConversionMode::HistoricalBranchN1;
    specification.resistanceBounds={{1e6,120e6},{1e6,150e6}};
    EXPECT_THROW(ConvertNativeSoloPhysicalModelDataToRecognition(solo,specification,{},fixture.storage,fixture.environment,Implementation),std::invalid_argument);
    // Explicit test DATA for the physical transform; no measured-reference or
    // training certificate is claimed by this stopped, zero-observation fixture.
    const auto result=ConvertNativeSoloPhysicalModelDataToRecognition(solo,specification,{1.,2.},fixture.storage,fixture.environment,Implementation);
    EXPECT_TRUE(result["certificate"].isNull());EXPECT_EQ(result["reference_amplitudes"],QJsonValue(QJsonArray{1.,2.}));
    const auto decisions=result["conversion_record"].toObject()["decisions"].toArray();ASSERT_EQ(decisions.size(),2);
    EXPECT_EQ(decisions[0].toObject()["factor"],QJsonValue(2.));EXPECT_EQ(decisions[1].toObject()["factor"],QJsonValue(4.));
    EXPECT_EQ(result["parameters"].toArray()[0].toObject()["resistance"],QJsonValue(120e6));
    EXPECT_EQ(result["parameters"].toArray()[1].toObject()["resistance"],QJsonValue(150e6));
    if(const char* output=std::getenv("TIMELEARNER_EXECUTION_OUTPUT"))
    {
        QFile file(QDir(QString::fromLocal8Bit(output)).filePath("physical-data-historical-Branch.json"));
        ASSERT_TRUE(file.open(QIODevice::WriteOnly|QIODevice::NewOnly));const auto raw=QJsonDocument(result).toJson();
        ASSERT_EQ(file.write(raw),raw.size());
    }
    const auto frozen=PrepareNativeFrozenPhysicalModelData(result,fixture.storage,fixture.environment,Implementation);
    EXPECT_EQ(frozen->modelRevision,result["model_revision"].toString().toStdString());
    EXPECT_EQ(result,ConvertNativeSoloPhysicalModelDataToRecognition(solo,specification,{1.,2.},fixture.storage,fixture.environment,Implementation));
    EXPECT_EQ(fixture.CurrentIdentity(),fixture.initialIdentity);
}

TEST(NativePhysicalThresholdCandidate,NativeData1AndData2MatchFullCandidateGraphAndKeepOriginalBoundary)
{
    for(bool branch:{false,true})for(bool convertedSource:{false,true})
    {
        Fixture fixture;if(branch)fixture.Create<NNeuronTimeLearnerBranch>();else fixture.Create<NNeuronTimeLearner>();
        ASSERT_FALSE(::testing::Test::HasFatalFailure());
        const auto recognition=ConvertNativeStoppedToDiagnosticRecognition(fixture.source,{},fixture.storage,fixture.environment,Implementation);
        const auto source=convertedSource?ConvertNativeSoloPhysicalModelDataToRecognition(
            ExportNativePhysicalModelData(fixture.source,fixture.storage,fixture.environment,Implementation),{}, {},
            fixture.storage,fixture.environment,Implementation):ExportNativePhysicalModelData(recognition,fixture.storage,fixture.environment,Implementation);
        for(double threshold:{-1e-3,0.,1e-5,100.})
        {
            const auto full=CreateNativeDiagnosticThresholdCandidate(recognition,threshold,fixture.storage,fixture.environment,Implementation);
            const auto candidate=CreateNativePhysicalThresholdCandidate(source,threshold,fixture.storage,fixture.environment,Implementation);
            EXPECT_EQ(candidate["schema_version"],QJsonValue(3));EXPECT_TRUE(candidate["certificate"].isNull());
            EXPECT_EQ(candidate["source_boundary"],source["source_boundary"]);EXPECT_EQ(candidate["source_recognition_data"],QJsonValue(source));
            EXPECT_EQ(candidate["parameters"],source["parameters"]);EXPECT_EQ(candidate["model_revision"],full["model_revision"]);
            EXPECT_EQ(candidate["neuron"].toObject()["graph"].toObject()["identity"],full["neuron"].toObject()["graph"].toObject()["identity"]);
            EXPECT_FALSE(candidate["candidate_record"].toObject()["calibrated"].toBool(true));
            const auto restored=PrepareNativeFrozenPhysicalModelData(candidate,fixture.storage,fixture.environment,Implementation);
            EXPECT_EQ(restored->modelRevision,candidate["model_revision"].toString().toStdString());
            EXPECT_EQ(candidate,CreateNativePhysicalThresholdCandidate(source,threshold,fixture.storage,fixture.environment,Implementation));
            EXPECT_EQ(fixture.CurrentIdentity(),fixture.initialIdentity);
        }
    }
}
TEST(NativePhysicalThresholdCandidate,RejectsSoloChainingNonfiniteAndResignedExtraEdits)
{
    Fixture fixture;fixture.Create<NNeuronTimeLearnerBranch>();ASSERT_FALSE(::testing::Test::HasFatalFailure());
    const auto solo=ExportNativePhysicalModelData(fixture.source,fixture.storage,fixture.environment,Implementation);
    EXPECT_THROW(CreateNativePhysicalThresholdCandidate(solo,1e-5,fixture.storage,fixture.environment,Implementation),std::invalid_argument);
    const auto source=ConvertNativeSoloPhysicalModelDataToRecognition(solo,{}, {},fixture.storage,fixture.environment,Implementation);
    const auto candidate=CreateNativePhysicalThresholdCandidate(source,1e-5,fixture.storage,fixture.environment,Implementation);
    EXPECT_THROW(CreateNativePhysicalThresholdCandidate(candidate,2e-5,fixture.storage,fixture.environment,Implementation),std::invalid_argument);
    EXPECT_THROW(CreateNativePhysicalThresholdCandidate(source,std::numeric_limits<double>::infinity(),fixture.storage,fixture.environment,Implementation),std::invalid_argument);
    for(int fault=0;fault<5;++fault)
    {
        auto damaged=candidate;
        if(fault==0)damaged["threshold"]=2e-5;
        if(fault==1)damaged["source_recognition_data"]=candidate;
        if(fault==2)damaged["certificate"]=QJsonObject{};
        if(fault==3){auto boundary=damaged["source_boundary"].toObject();boundary["kind"]="timelearner_recognition_state";boundary["state_kind"]="recognition";damaged["source_boundary"]=boundary;}
        if(fault==4){auto archive=damaged["neuron"].toObject();auto metadata=archive["metadata"].toObject();auto verification=metadata["recognition_verification"].toObject();verification["status"]="verified";verification["certificate"]=QJsonObject{};metadata["recognition_verification"]=verification;archive["metadata"]=metadata;damaged["neuron"]=Signed(archive);}
        EXPECT_THROW(PrepareNativeFrozenPhysicalModelData(Signed(damaged),fixture.storage,fixture.environment,Implementation),std::invalid_argument);
        EXPECT_EQ(fixture.CurrentIdentity(),fixture.initialIdentity);
    }
}
TEST(NativePhysicalThresholdCandidate,ClassicTargetAndFoilMatchFullCandidateWithActualSpikes)
{FrozenDataMatchesOriginalRecognition<NNeuronTimeLearner>(true,true);}
TEST(NativePhysicalThresholdCandidate,BranchTargetAndFoilMatchFullCandidateWithActualSpikes)
{FrozenDataMatchesOriginalRecognition<NNeuronTimeLearnerBranch>(true,true);}

TEST(NativePhysicalDynamicsContinuity,Classic2000){FrozenPhysicalDynamicsContinuity<NNeuronTimeLearner>(2000);}
TEST(NativePhysicalDynamicsContinuity,Branch2000){FrozenPhysicalDynamicsContinuity<NNeuronTimeLearnerBranch>(2000);}
TEST(NativePhysicalDynamicsContinuity,Classic20000){FrozenPhysicalDynamicsContinuity<NNeuronTimeLearner>(20000);}
TEST(NativePhysicalDynamicsContinuity,Branch20000){FrozenPhysicalDynamicsContinuity<NNeuronTimeLearnerBranch>(20000);}

TEST(NativePhysicalModelData,FrozenDataRejectsSoloAndResignedThresholdMetadata)
{
    Fixture fixture;fixture.Create<NNeuronTimeLearner>();ASSERT_FALSE(::testing::Test::HasFatalFailure());
    const auto solo=ExportNativePhysicalModelData(fixture.source,fixture.storage,fixture.environment,Implementation);
    EXPECT_THROW(PrepareNativeFrozenPhysicalModelData(solo,fixture.storage,fixture.environment,Implementation),std::invalid_argument);
    const auto recognition=ConvertNativeStoppedToDiagnosticRecognition(fixture.source,NativeRecognitionSpec{},
        fixture.storage,fixture.environment,Implementation);
    auto data=ExportNativePhysicalModelData(recognition,fixture.storage,fixture.environment,Implementation);
    auto neuron=data["neuron"].toObject(),metadata=neuron["metadata"].toObject(),calibration=metadata["calibration"].toObject();
    calibration["threshold"]=calibration["threshold"].toDouble()+1.;metadata["calibration"]=calibration;neuron["metadata"]=metadata;
    // Keep both digests valid: a checksum is not proof that metadata matches physics.
    neuron=Signed(neuron);data["neuron"]=neuron;data=Signed(data);
    try
    {
        PrepareNativeFrozenPhysicalModelData(data,fixture.storage,fixture.environment,Implementation);
        FAIL()<<"Contradictory threshold metadata was accepted";
    }
    catch(const NmsdkTools::ModelArchiveError& error)
    {
        // The shared archive validator rejects the contradiction before the
        // frozen DATA adapter. Preserve its typed diagnostic contract.
        EXPECT_EQ(error.code,"calibration_model_mismatch");
        EXPECT_NE(std::string(error.what()).find("$.LTZone"),std::string::npos);
    }
    EXPECT_EQ(fixture.CurrentIdentity(),fixture.initialIdentity);
}
}

namespace {
using XmlEdit=std::function<void(RDK::USerStorageXML&,std::size_t&)>;
void EditXmlTree(RDK::USerStorageXML& xml,const XmlEdit& edit,std::size_t& changes)
{
    edit(xml,changes);
    const int children=xml.GetNumNodes();
    for(int index=0;index<children;++index)
    {
        if(!xml.SelectNode(index))throw std::logic_error("portable_fixture_child");
        EditXmlTree(xml,edit,changes);xml.SelectUp();
    }
}
QJsonObject EditSnapshotXml(QJsonObject snapshot,const XmlEdit& edit,std::size_t& changes)
{
    RDK::USerStorageXML xml;
    if(!xml.Load(snapshot["native_xml"].toString().toStdString(),"TimeLearnerNativeGraph"))
        throw std::logic_error("portable_fixture_xml");
    EditXmlTree(xml,edit,changes);std::string encoded;
    if(!xml.Save(encoded))throw std::logic_error("portable_fixture_save");
    snapshot["native_xml"]=QString::fromStdString(encoded);
    snapshot["native_xml_sha256"]=QString::fromLatin1(QCryptographicHash::hash(
        QByteArray::fromStdString(encoded),QCryptographicHash::Sha256).toHex());
    return snapshot;
}
QJsonObject EditDataArchive(QJsonObject data,const XmlEdit& edit,bool definitionsOnly=false)
{
    auto archive=data["neuron"].toObject();std::size_t changes=0;
    if(!definitionsOnly)archive["graph"]=EditSnapshotXml(archive["graph"].toObject(),edit,changes);
    auto definitions=archive["class_definitions"].toArray();
    for(int index=0;index<definitions.size();++index)
    {
        auto definition=definitions[index].toObject();
        definition["snapshot"]=EditSnapshotXml(definition["snapshot"].toObject(),edit,changes);
        definitions[index]=definition;
    }
    if(!changes)throw std::logic_error("portable_fixture_did_not_edit_xml");
    archive["class_definitions"]=definitions;data["neuron"]=Signed(archive);return Signed(data);
}
const XmlEdit OtherCompilerScalarSpellings=[](RDK::USerStorageXML& xml,std::size_t& changes) {
    // Test input only. Use real production XML and native import; alter only
    // compiler spellings. Unknown/container types retain their original bytes.
    const std::map<std::string,std::string> aliases{{"b","bool"},{"bool","b"},
        {"i","int"},{"int","i"},{"j","unsigned int"},{"unsigned int","j"},
        {"d","double"},{"double","d"}};
    for(const auto* name:{"Type","elemType","elemVecType"})
    {
        const auto found=aliases.find(xml.GetNodeAttribute(name));
        if(found!=aliases.end())
        {if(!xml.SetNodeAttribute(name,found->second))throw std::logic_error("portable_fixture_attribute");++changes;}
    }
};

const XmlEdit OtherCompilerContainerSpellings=[](RDK::USerStorageXML& xml,std::size_t& changes) {
    OtherCompilerScalarSpellings(xml,changes);
    const auto vector=[](std::string type,unsigned depth) {
        for(unsigned i=0;i<depth;++i)type="class std::vector<"+type+",class std::allocator<"+type+"> >";
        return type;
    };
    using V3=std::vector<std::vector<std::vector<int>>>;
    using V4=std::vector<V3>;
    const std::string v3="St6vectorIS_IS_IiSaIiEESaIS1_EESaIS3_EE";
    const std::string v4="St6vectorIS_IS_IS_IiSaIiEESaIS1_EESaIS3_EESaIS5_EE";
    const std::map<std::string,std::string> aliases{
        {"MVector<d>","MVector<double>"},{"MVector<double>","MVector<d>"},
        {"MDMatrix<d>","MDMatrix<double>"},{"MDMatrix<double>","MDMatrix<d>"},
        {"MDMatrix<i>","MDMatrix<int>"},{"MDMatrix<int>","MDMatrix<i>"},
        {typeid(RDK::MDMatrix<double>).name(),std::string(typeid(RDK::MDMatrix<double>).name())=="N3RDK8MDMatrixIdEE"?"class RDK::MDMatrix<double>":"N3RDK8MDMatrixIdEE"},
        {typeid(V3).name(),std::string(typeid(V3).name())==v3?vector("int",3):v3},
        {typeid(V4).name(),std::string(typeid(V4).name())==v4?vector("int",4):v4},
        {"x","__int64"},{"__int64","x"},{"y","unsigned __int64"},{"unsigned __int64","y"}};
    for(const auto* name:{"Type","elemType","elemVecType"})
    {
        const auto found=aliases.find(xml.GetNodeAttribute(name));
        if(found!=aliases.end())
        {if(!xml.SetNodeAttribute(name,found->second))throw std::logic_error("portable_container_fixture_attribute");++changes;}
    }
    // size_t has different nominal C++ types in LP64 and LLP64. These are
    // real NNet size_t parameters, declared as unsigned_integer in identity;
    // no untyped state or other arbitrary ulong field is rewritten here.
    static const std::set<std::string> sizes{"NumLayers","LayerWidth","LayerHeight",
        "ReceptorFieldWidth","ReceptorFieldHeight","LinkOrganizationMode"};
    if(sizes.count(xml.GetNodeName()))
    {
        const auto type=xml.GetNodeAttribute("Type");
        if(type=="m" || type=="y" || type=="unsigned __int64")
        {if(!xml.SetNodeAttribute("Type",type=="m"?"unsigned __int64":"m"))throw std::logic_error("portable_size_fixture_attribute");++changes;}
    }
};

template<class Owner> void PortableDataRoundtrip(Normalization normalization)
{
    Fixture fixture;fixture.Create<Owner>(2000,normalization);ASSERT_FALSE(::testing::Test::HasFatalFailure());
    const auto solo=ExportNativePhysicalModelData(fixture.source,fixture.storage,fixture.environment,Implementation);
    const auto source=ConvertNativeSoloPhysicalModelDataToRecognition(solo,{}, {},fixture.storage,fixture.environment,Implementation);
    const auto candidate=CreateNativePhysicalThresholdCandidate(source,1e-5,fixture.storage,fixture.environment,Implementation);
    for(const auto& original:{source,candidate})
    {
        const auto foreign=EditDataArchive(original,OtherCompilerContainerSpellings);
        ASSERT_NE(foreign,original);
        EXPECT_TRUE(NmsdkTools::SamePortableModelArchive(original["neuron"].toObject(),foreign["neuron"].toObject()));
        const auto imported=PrepareNativeFrozenPhysicalModelData(foreign,fixture.storage,fixture.environment,Implementation);
        EXPECT_EQ(imported->modelRevision,original["model_revision"].toString().toStdString());
        EXPECT_EQ(imported->sourceBoundary,original["source_boundary"].toObject());
        EXPECT_FALSE(imported->calibrationConfirmed);EXPECT_TRUE(foreign["certificate"].isNull());
        EXPECT_EQ(foreign["source_solo_revision"],original["source_solo_revision"]);
        EXPECT_EQ(fixture.CurrentIdentity(),fixture.initialIdentity);
        EXPECT_EQ(original["sha256"],Signed(original)["sha256"]);
    }
    // An actual DATA3 generated from an already foreign-spelled DATA2 also
    // keeps the exact immutable nested source and passes native reconstruction.
    const auto foreignSource=EditDataArchive(source,OtherCompilerContainerSpellings);
    const auto fromForeign=CreateNativePhysicalThresholdCandidate(foreignSource,1e-5,
        fixture.storage,fixture.environment,Implementation);
    EXPECT_EQ(fromForeign["source_recognition_data"],QJsonValue(foreignSource));
    EXPECT_EQ(fromForeign["model_revision"],candidate["model_revision"]);
    EXPECT_NO_THROW(PrepareNativeFrozenPhysicalModelData(fromForeign,fixture.storage,fixture.environment,Implementation));
    EXPECT_EQ(fixture.CurrentIdentity(),fixture.initialIdentity);
}
TEST(NativePhysicalPortableData,ClassicN0ImportsConvertedAndThresholdDataWithOtherCompilerSpellings)
{PortableDataRoundtrip<NMSDK::NNeuronTimeLearner>(NMSDK::TimeLearner::Normalization::SynapseCount);}
TEST(NativePhysicalPortableData,ClassicN1ImportsConvertedAndThresholdDataWithOtherCompilerSpellings)
{PortableDataRoundtrip<NMSDK::NNeuronTimeLearner>(NMSDK::TimeLearner::Normalization::TipResistance);}
TEST(NativePhysicalPortableData,BranchN0ImportsConvertedAndThresholdDataWithOtherCompilerSpellings)
{PortableDataRoundtrip<NMSDK::NNeuronTimeLearnerBranch>(NMSDK::TimeLearner::Normalization::SynapseCount);}
TEST(NativePhysicalPortableData,BranchN1ImportsConvertedAndThresholdDataWithOtherCompilerSpellings)
{PortableDataRoundtrip<NMSDK::NNeuronTimeLearnerBranch>(NMSDK::TimeLearner::Normalization::TipResistance);}

TEST(NativePhysicalPortableData,ResignedDifferentXmlTypesAreRejectedInGraphAndStorageImages)
{
    Fixture fixture;fixture.Create<NMSDK::NNeuronTimeLearnerBranch>();ASSERT_FALSE(::testing::Test::HasFatalFailure());
    const auto source=ConvertNativeSoloPhysicalModelDataToRecognition(
        ExportNativePhysicalModelData(fixture.source,fixture.storage,fixture.environment,Implementation),{}, {},
        fixture.storage,fixture.environment,Implementation);
    const auto candidate=CreateNativePhysicalThresholdCandidate(source,1e-5,fixture.storage,fixture.environment,Implementation);
    const XmlEdit wrongType=[](RDK::USerStorageXML& xml,std::size_t& changes) {
        const auto type=xml.GetNodeAttribute("Type");
        if(type=="d" || type=="double")
        {if(!xml.SetNodeAttribute("Type","int"))throw std::logic_error("portable_fixture_attribute");++changes;}
    };
    for(const auto& original:{source,candidate})for(bool imagesOnly:{false,true})
    {
        const auto corrupted=EditDataArchive(original,wrongType,imagesOnly);
        EXPECT_FALSE(NmsdkTools::SamePortableModelArchive(original["neuron"].toObject(),corrupted["neuron"].toObject()));
        EXPECT_THROW(PrepareNativeFrozenPhysicalModelData(corrupted,fixture.storage,fixture.environment,Implementation),std::invalid_argument);
    }
    EXPECT_EQ(fixture.CurrentIdentity(),fixture.initialIdentity);
}

TEST(NativePhysicalPortableData,OriginalArchiveAndXmlDigestsRemainMandatory)
{
    Fixture fixture;fixture.Create<NMSDK::NNeuronTimeLearner>();ASSERT_FALSE(::testing::Test::HasFatalFailure());
    const auto original=ConvertNativeSoloPhysicalModelDataToRecognition(
        ExportNativePhysicalModelData(fixture.source,fixture.storage,fixture.environment,Implementation),{}, {},
        fixture.storage,fixture.environment,Implementation);
    for(int fault=0;fault<3;++fault)
    {
        auto corrupted=EditDataArchive(original,OtherCompilerScalarSpellings);auto archive=corrupted["neuron"].toObject();
        if(fault==0)archive["sha256"]=QString(64,'0');
        if(fault==1)
        {
            auto graph=archive["graph"].toObject();graph["native_xml_sha256"]=QString(64,'0');
            archive["graph"]=graph;archive=Signed(archive);
        }
        if(fault==2)
        {
            auto graph=archive["graph"].toObject();graph["native_xml"]=graph["native_xml"].toString()+"corrupt";
            archive["graph"]=graph;archive=Signed(archive);
        }
        corrupted["neuron"]=archive;corrupted=Signed(corrupted);
        EXPECT_FALSE(NmsdkTools::SamePortableModelArchive(original["neuron"].toObject(),archive));
        EXPECT_THROW(PrepareNativeFrozenPhysicalModelData(corrupted,fixture.storage,fixture.environment,Implementation),std::invalid_argument);
    }
    EXPECT_EQ(fixture.CurrentIdentity(),fixture.initialIdentity);
}

TEST(NativePhysicalPortableData,ResignedData1ScalarDeclarationsMustMatchTypedIdentityBeforeLoad)
{
    Fixture fixture;fixture.Create<NMSDK::NNeuronTimeLearner>();ASSERT_FALSE(::testing::Test::HasFatalFailure());
    const auto solo=ExportNativePhysicalModelData(fixture.source,fixture.storage,fixture.environment,Implementation);
    const XmlEdit wrong=[](RDK::USerStorageXML& xml,std::size_t& changes) {
        const auto type=xml.GetNodeAttribute("Type");
        if(type=="d" || type=="double")
        {if(!xml.SetNodeAttribute("Type","int"))throw std::logic_error("portable_data1_fixture_attribute");++changes;}
    };
    for(bool imagesOnly:{false,true})
    {
        const auto bad=EditDataArchive(solo,wrong,imagesOnly);
        try
        {
            ConvertNativeSoloPhysicalModelDataToRecognition(bad,{}, {},fixture.storage,fixture.environment,Implementation);
            FAIL()<<"Contradictory DATA1 scalar declaration was accepted";
        }
        catch(const NmsdkTools::ModelArchiveError& error)
        {EXPECT_EQ(error.code,"archive_parameter_type_or_value_mismatch");}
        EXPECT_EQ(fixture.CurrentIdentity(),fixture.initialIdentity);
    }
}
}

#include "TimeLearner/CapacitanceRegion.h"

namespace {
// Opt-in development experiment. Accept only the signed D15 or D20
// construction job. No previously trained state or responses are loaded.
TEST(NativePhysicalSnapshot,BranchDistalRegionAtTwentyKHz)
{
    const auto jobPath=qEnvironmentVariable("NMSDK_BRANCH_REGION_JOB");
    if(jobPath.isEmpty()) GTEST_SKIP()<<"Development construction job not supplied";
    const auto output=qEnvironmentVariable("NMSDK_BRANCH_REGION_OUTPUT");
    ASSERT_FALSE(output.isEmpty());
    ASSERT_TRUE(QDir().mkdir(output))<<"A fresh output directory is required";
    auto save=[&](const QString& name,const QJsonObject& value) {
        QFile f(QDir(output).filePath(name));
        const auto data=QJsonDocument(value).toJson(QJsonDocument::Compact);
        if(!f.open(QIODevice::WriteOnly|QIODevice::NewOnly) || f.write(data)!=data.size() || !f.flush())
            throw std::runtime_error("region_output_failed");
        f.close();
        if(!f.open(QIODevice::ReadOnly))throw std::runtime_error("region_read_failed");
        const auto reloaded=QJsonDocument::fromJson(f.readAll()).object();
        if(reloaded!=value)throw std::runtime_error("region_json_roundtrip_failed");
        return reloaded;
    };
    QFile input(jobPath);
    ASSERT_TRUE(input.open(QIODevice::ReadOnly));
    const auto selection=qEnvironmentVariable("NMSDK_BRANCH_REGION_PAIR");
    const bool distalOnly=selection=="D59";
    const bool guarded=selection=="guarded-reference";
    // A distinct distal site and a single middle synapse are independent
    // choices. Only the explicit combined request may use both at once.
    // The second probe is opt-in. Existing reference requests keep their
    // original budget of one isolated presentation before the edit.
    const bool measureMiddle=selection=="single-extended-measure-middle";
    const bool fourSites=selection=="single-extended-reference" || measureMiddle;
    const bool extended=selection=="extended-reference" || guarded || fourSites;
    const bool singleShared=selection=="single-shared-reference";
    const bool shared=selection=="shared-reference" || singleShared;
    const bool single=selection=="single-reference" || fourSites || singleShared;
    const bool reference=selection=="reference" || extended || shared || single;
    const bool development=selection=="development" || reference;
    ASSERT_TRUE(selection.isEmpty() || selection=="D43" || selection=="D50" || distalOnly || development);
    const auto bytes=input.readAll();
    const auto document=reference ? ParseStrictNativeJsonBytes(bytes,256u*1024u*1024u) :
                                  QJsonDocument::fromJson(bytes).object();
    ASSERT_EQ(Signed(document),document);
    auto configuration=document["configuration"].toObject();
    if(reference) {
        // Match common_dendritic_fit.recipe before changing any physics.
        // Only the run name, source intervals and windows depend on the target.
        ASSERT_EQ(document["sha256"].toString().toLatin1(),qgetenv("NMSDK_BRANCH_REGION_INITIAL_SHA256"));
        auto recipe=document;
        recipe.remove("sha256");
        auto cfg=configuration;
        ASSERT_FALSE(cfg.take("run_id").toString().trimmed().isEmpty());
        cfg.remove("windows");
        auto model=cfg["model"].toObject();
        model.remove("initial_isi");
        cfg["model"]=model;
        recipe["configuration"]=cfg;
        ASSERT_EQ(NmsdkTools::CanonicalModelDataSha256(recipe),
                  QStringLiteral("e796144c2c9099def3066741f9086701857aeb78b95ef09d2a145e265cb126b7"));
        // End the controller before its first search group, as for a cold snapshot.
        auto measurement=configuration["composite_measurement"].toObject();
        measurement["maximum_total_primary_bytes"]=1;
        configuration["composite_measurement"]=measurement;
    } else {
        ASSERT_EQ(document["sha256"],QJsonValue((distalOnly || development) ?
            "3d888a74374717f78bd49e9b0174ae266327fbc0ff8ff3f8b0cbc08e6f9c6a64" :
            "89740af5dd951b80190a2d9b1b9eed7739bd34601ebb408b8e909aaa9356c52e"));
    }
    auto config=DecodeConfiguredNativeTraining(configuration);
    const auto implementation=document["implementation_id"].toString().toStdString();
    ASSERT_TRUE(config.model.branch);
    ASSERT_EQ(config.model.frequencyHz,20000u);
    ASSERT_EQ(config.model.inputs.size(),4u);
    const bool corrected=selection=="D50";
    const bool paired=selection=="D43" || corrected || development;
    constexpr double originalDistal=1.0062069788596226;
    int distal=distalOnly ? 109 : 105;
    int firstSite=0;
    double tipResistance=86e6;
    int middleSite=distalOnly ? 71 : 63;
    double resistance=distalOnly ? 59404377. : (corrected ? 62717816. : 62068322.);
    double scale=distalOnly ? 1.0233574593222557 :
                 (paired ? 1.020892332568987 : originalDistal);
    double middle=paired ? .9889206889693831 : 1.;
    double threshold=distalOnly ? .1356904452181812 :
                     corrected ? .13308410270317067 :
                     (paired ? .13357919030213278 : .13299789731909967);
    const double limit=(distalOnly || development) ? .04 : (paired ? .021 : .02);

    // Start from the same unscaled 25 pF profile as D59. Accept exactly
    // one externally committed development proposal, with no native search.
    if(development) {
        const auto bytes=qgetenv("NMSDK_BRANCH_REGION_PROPOSAL");
        ASSERT_EQ(QCryptographicHash::hash(bytes,QCryptographicHash::Sha256).toHex(),
                  qgetenv("NMSDK_BRANCH_REGION_SHA256"));
        const auto proposal=ParseStrictNativeJsonBytes(bytes,4096);
        const int fields=7+int(extended)+int(guarded)+int(shared)+int(single);
        ASSERT_EQ(proposal.size(),fields);
        if(single) {
            ASSERT_EQ(proposal["middle_contacts"],QJsonValue(1));
        }
        const auto ticks=proposal["ticks"].toArray();
        ASSERT_EQ(ticks.size(),4);
        ASSERT_EQ(ticks[0].toInt(),20);
        ASSERT_EQ(ticks[3].toInt(),520);
        const auto initial=configuration["model"].toObject()["initial_isi"].toArray();
        const auto windows=configuration["windows"].toArray();
        if(reference) {
            ASSERT_EQ(initial.size(),4);
            ASSERT_EQ(windows.size(),4);
        }
        config.model.initialIsi.clear();
        config.windows.clear();
        config.runId="development/branch-region";
        int previous=0;
        for(int i=0;i<4;++i) {
            const int tick=ticks[i].toInt(-1);
            ASSERT_LE(tick,520);
            ASSERT_GE(tick,previous+(i ? 40 : 20));
            if(reference) {
                ASSERT_EQ(initial.at(i),QJsonValue((tick-previous)/20000.));
                const QJsonObject interval{{"begin",tick/20000.-.001},{"end",tick/20000.+.06}};
                ASSERT_EQ(windows.at(i),QJsonValue(interval));
            }
            config.model.initialIsi.push_back((tick-previous)/20000.);
            config.windows.emplace_back(tick/20000.-.001,tick/20000.+.06);
            previous=tick;
        }
        distal=proposal["length"].toInt();
        middleSite=proposal["site"].toInt();
        resistance=proposal["resistance"].toInt();
        scale=proposal["distal_scale"].toDouble();
        middle=proposal["middle_scale"].toDouble();
        threshold=proposal["threshold"].toDouble();
        ASSERT_GE(middleSite,2);
        ASSERT_GT(distal,middleSite);
        ASSERT_LE(distal,512);
        if(shared) {
            tipResistance=proposal["shared_resistance"].toInt();
            ASSERT_GE(tipResistance,8.6e6);
            ASSERT_LE(tipResistance,86e6);
        }
        if(extended) {
            firstSite=proposal["tip"].toInt();
            ASSERT_GT(firstSite,distal);
            ASSERT_LE(firstSite,512);
            if(guarded) {
                tipResistance=proposal["tip_resistance"].toInt();
                ASSERT_GE(tipResistance,8.6e6);
                ASSERT_LE(tipResistance,86e6);
            }
        }
        ASSERT_GE(resistance,8.6e6);
        ASSERT_LE(resistance,86e6);
        ASSERT_GT(threshold,0.);
        ASSERT_LT(threshold,1.);
        config.model.inputs[2].attachment=middleSite;
    }
    // Only the first input moves onto the nominal extension.
    // Input 1 still bounds the scaled region above input 2.
    if(!extended)firstSite=distal;
    if(guarded || shared) {
        // Both logical inputs name the same physical bank in shared mode.
        const int count=shared ? 2 : 1;
        for(int i=0;i<count;++i) {
            auto& bounds=config.search.bounds.at(i);
            ASSERT_EQ(bounds.minimumResistance,86e6);
            ASSERT_EQ(bounds.maximumResistance,86e6);
            ASSERT_EQ(config.model.inputs.at(i).synapses,1);
            config.model.inputs.at(i).resistance=tipResistance;
            bounds.minimumResistance=bounds.maximumResistance=tipResistance;
        }
    }
    config.model.inputs[0].attachment=firstSite;
    config.model.inputs[1].attachment=distal;
    config.model.allocatedCableLengths={firstSite};
    if(corrected || development) {
        auto& bounds=config.search.bounds.at(2);
        if(reference) {
            ASSERT_EQ(bounds.minimumResistance,86e6);
            ASSERT_EQ(config.model.inputs[2].synapses,1);
            if(!single)config.model.inputs[2].synapses=2;
        } else {
            ASSERT_EQ(bounds.minimumResistance,development ? 59404377. : 62068322.);
        }
        ASSERT_EQ(bounds.maximumResistance,bounds.minimumResistance);
        config.model.inputs[2].resistance=resistance;
        bounds.minimumResistance=bounds.maximumResistance=resistance;
    }
    const std::vector<InputParameters> expected={{firstSite,1,tipResistance},{distal,1,shared ? tipResistance : 86e6},{middleSite,single ? 1 : 2,resistance},{1,1,86e6}};
    ASSERT_LE(std::abs(middle-1.),.02);
    // D43 and D50 are bounded relative to D32.
    if(distalOnly || development) { ASSERT_LE(std::abs(scale-1.),limit); }
    else { ASSERT_LE(std::abs(scale/originalDistal-1.),.02); }
    const auto region=SelectCapacitanceRegion(ProbeRouting::BranchSoloBurst,expected,1);
    ASSERT_EQ(region.first,middleSite+1);ASSERT_EQ(region.last,distal);
    std::map<std::string,double> scales;
    for(int k=region.first;k<=region.last;++k)scales.emplace("Dendrite1_"+std::to_string(k),scale);
    if(paired){
        for(int k=2;k<region.first;++k)scales.emplace("Dendrite1_"+std::to_string(k),middle);
        ASSERT_EQ(scales.size(),static_cast<std::size_t>(distal-1));
    }

    Fixture f;
    const auto& core=NmsdkTests::InitEngineForPulseLibTests();
    f.storage=core.storage;f.environment=core.environment;
    f.environment->DestroyModel();f.environment->SetUseIndTimeStepFlag(false);
    f.environment->GetTime().SetTime(0);
    ASSERT_TRUE(f.environment->CreateModel("NModel"));
    auto model=f.environment->GetModel();model->SetGlobalTimeStep(20000);
    for(const auto& item:document["profile_archives"].toArray()) {
        auto profile=item.toObject();
        NmsdkTools::PrepareModelArchive(profile,f.storage,f.environment,
            profile["metadata"].toObject()["implementation_id"].toString());
    }
    auto owner=dynamic_pointer_cast<NNeuronTimeLearnerBranch>(f.storage->TakeObject("NNeuronTimeLearnerBranch"));
    ASSERT_TRUE(owner);owner->Name="TrainingOwner";
    UEPtr<UContainer> part=owner;
    ASSERT_NE(model->AddComponent(part),ForbiddenId);owner->SetGlobalTimeStep(20000);
    owner->ControllerVersion=2;owner->CalculateMode=0;owner->StructureBuildMode=1;
    owner->SyncCapacitanceTrim=0;owner->EnablePostTrainTuning=false;owner->AutoCalibrateFixedLTZThreshold=false;
    owner->ControllerConfiguration=QJsonDocument(EncodeConfiguredNativeTraining(config)).toJson(QJsonDocument::Compact).toStdString();
    owner->IsNeedToTrain=false;owner->Build();owner->Init();model->Init();model->Reset();
    ASSERT_TRUE(owner->ConfiguredModelInitialized.GetData())<<owner->NativeModelEditFailure();
    f.sourceNeuron=owner->GetComponentL<NPulseNeuron>("Neuron",true);
    f.sourceDataset=owner->GetComponentL<NDatasetMatrix>("DatasetMatrix",true);
    ASSERT_TRUE(f.sourceNeuron);ASSERT_TRUE(f.sourceDataset);
    const auto before=save("initial.json",f.CurrentIdentity());
    ASSERT_TRUE(before["valid"].toBool());
    ASSERT_EQ(owner->ReadNativeParameters(),expected);
    owner->BeginNativeTraining(MakeConfiguredNativeTrainingPlan(config));owner->IsNeedToTrain=false;
    const auto& controller=owner->NativeTrainingController();
    ASSERT_EQ(controller.State(),NativeTrainingState::Finished);
    ASSERT_TRUE(controller.ObservedPackets().empty());
    const auto baseline=owner->CaptureBoundNativeCapacitanceBaseline();
    ASSERT_EQ(baseline["schema_version"],QJsonValue(2));
    ASSERT_EQ(f.CurrentIdentity(),before);
    save("ready.json",{{"revision",before["sha256"]},{"scale",scale},{"threshold",threshold},{"middle",middle},{"limit",limit},
                       {"controller_observations",0},{"baseline",baseline["sha256"]}});
    if(qEnvironmentVariable("NMSDK_BRANCH_REGION_PRESENT")!="1")return;

    auto probe=[&](const QJsonObject& identity,bool middlePath,QJsonArray& samples) {
        const int active=middlePath ? 2 : 0;
        NativeProbeRequest req;
        req.routing=ProbeRouting::BranchSoloBurst;req.activeInput=active;req.inputId=middlePath ? "input2" : "input0";
        req.protocolRevision=middlePath ? "branch-middle-correction-v1" : "branch-distal-capacitance-boundary-v1";
        req.baseModelRevision=identity["sha256"].toString().toStdString();
        req.expectedInputIsi=config.model.initialIsi;
        auto generator=f.sourceDataset->GetComponentL<NPulseGeneratorTransit>("Generator1",true);
        ASSERT_TRUE(generator);
        NmsdkTools::ModelRevisionObserver observer;
        auto revision=[&](bool full) {
            return observer.Read(f.sourceNeuron,{{&generator->Output,"burst"}},full).toStdString();
        };
        req.readModelRevision=[&]{return revision(false);};
        req.readFullModelRevision=[&]{return revision(true);};
        QJsonArray isi;
        for(double interval:req.expectedInputIsi)isi.append(interval);
        auto& spec=req.specification;
        spec.runId=middlePath ? "middle-correction" : "distal-region-boundary";spec.trialId=spec.runId+"/first";spec.sampleId=config.sampleId;
        spec.patternHash=NmsdkTools::CanonicalModelDataSha256(isi).toStdString();
        spec.end=.1;spec.maximumSampleGap=.00005;spec.maximumSamples=2001;
        spec.stimulusProfile=config.stimulusProfile;
        spec.expectedStimulusIds={"pulse0","pulse1","pulse2","pulse3"};
        if(middlePath)spec.windows={{"input2",0,0.,.061,"pulse2"}};
        else spec.windows={{"input0",0,0.,.061,"pulse0"}};
        req.onSample=[&](const NativeProbeSample& x) {
            if(x.potentials.size()!=1)throw std::runtime_error("region_unexpected_soma_count");
            samples.append(QJsonArray{x.time,x.stimulus,x.potentials.front()});
        };
        save(middlePath ? "middle-issued.json" : "issued.json",{{"base",identity["sha256"]},{"active_input",active},{"max_samples",2001}});
        owner->QueueNativeProbe(std::move(req));
        std::optional<NativeProbeResult> consumed;
        for(int tick=0;tick<2001 && !consumed;++tick) {
            model->Calculate();f.environment->IncreaseModelTimeByStep();
            consumed=owner->TakeNativeProbeResult();
        }
        QJsonArray reasons;
        if(consumed)for(const auto& reason:consumed->reasons)reasons.append(QString::fromStdString(reason));
        save(middlePath ? "middle.json" : "boundary.json",{{"samples",samples},{"reasons",reasons},{"consumed",bool(consumed)}});
        ASSERT_TRUE(consumed);
        ASSERT_EQ(consumed->status,NativeProbeStatus::Completed)<<QJsonDocument(reasons).toJson().toStdString();
        ASSERT_TRUE(consumed->observation && consumed->observation->complete);
        ASSERT_EQ(samples.size(),2001);
        ASSERT_EQ(f.CurrentIdentity(),identity);
    };
    QJsonArray samples;
    ASSERT_NO_FATAL_FAILURE(probe(before,false,samples));
    const auto edit=owner->ApplyNativeCapacitanceScale(baseline,scales,limit);
    ASSERT_EQ(edit.status,NativeEditStatus::Applied)<<edit.reason;
    const auto after=save("changed.json",f.CurrentIdentity());
    ASSERT_NE(after["sha256"],before["sha256"]);
    if(corrected || measureMiddle) {
        QJsonArray response;
        ASSERT_NO_FATAL_FAILURE(probe(after,true,response));
    }
    std::string id;
    const auto correction=ParseNativeCapacitanceState(
        QJsonDocument(owner->OwnedNativeCapacitanceState()).toJson(QJsonDocument::Compact).toStdString(),id);
    ASSERT_EQ(id,after["sha256"].toString().toStdString());
    ASSERT_EQ(owner->ReadNativeParameters(),expected);
    const auto solo=save("solo.json",CaptureNativePhysicalModelDataAtBoundary(*owner,
        config,controller,expected,2,0,1,implementation,&correction));
    ASSERT_TRUE(solo["data_only"].toBool() && solo["certificate"].isNull());
    const auto restored=PrepareNativePhysicalModelData(solo,f.storage,f.environment,implementation);
    ASSERT_EQ(restored->capacitanceState,owner->OwnedNativeCapacitanceState());
    ASSERT_EQ(restored->modelRevision,id);ASSERT_EQ(restored->parameters,expected);
    const auto recognition=save("recognition.json",ConvertNativeSoloPhysicalModelDataToRecognition(
        solo,{}, {},f.storage,f.environment,implementation));
    if(reference) {
        // The proposed development threshold must never enter calibration DATA.
        const auto frozen=PrepareNativeFrozenPhysicalModelData(recognition,f.storage,f.environment,implementation);
        ASSERT_EQ(frozen->parameters,expected);
        ASSERT_EQ(frozen->modelRevision,recognition["model_revision"].toString().toStdString());
        ASSERT_FALSE(recognition.contains("threshold"));
        const auto metadata=recognition["neuron"].toObject()["metadata"].toObject();
        ASSERT_EQ(metadata["calibration"].toObject()["threshold"],QJsonValue(1.));
        ASSERT_FALSE(frozen->calibrationConfirmed);
        ASSERT_EQ(f.CurrentIdentity(),after);
        if(single) {
            ASSERT_EQ(samples.size(),2001);
            ASSERT_TRUE(controller.ObservedPackets().empty());
            const auto candidate=save("candidate.json",CreateNativePhysicalThresholdCandidate(
                recognition,threshold,f.storage,f.environment,implementation));
            const auto checked=PrepareNativeFrozenPhysicalModelData(candidate,f.storage,f.environment,implementation);
            ASSERT_EQ(checked->parameters,expected);
            ASSERT_EQ(checked->modelRevision,candidate["model_revision"].toString().toStdString());
            ASSERT_EQ(candidate["threshold"].toDouble(),threshold);
            ASSERT_FALSE(checked->calibrationConfirmed);
            ASSERT_EQ(f.CurrentIdentity(),after);
        }
        save("complete.json",{{"samples",samples.size()},{"presentations_before_edit",1},
            {"presentations_after_edit",int(measureMiddle)},{"threshold",1.},{"certificate",false},
            {"calibration_confirmed",false},{"solo_revision",solo["model_revision"]},
            {"recognition_revision",recognition["model_revision"]}});
        return;
    }
    const auto candidate=save("candidate.json",CreateNativePhysicalThresholdCandidate(
        recognition,threshold,f.storage,f.environment,implementation));
    const auto frozen=PrepareNativeFrozenPhysicalModelData(candidate,f.storage,f.environment,implementation);
    ASSERT_EQ(frozen->parameters,expected);
    ASSERT_EQ(candidate["threshold"].toDouble(),threshold);
    ASSERT_EQ(frozen->modelRevision,candidate["model_revision"].toString().toStdString());
    ASSERT_FALSE(frozen->calibrationConfirmed);
    ASSERT_EQ(f.CurrentIdentity(),after);
    save("complete.json",{{"scale",scale},{"threshold",threshold},{"samples",samples.size()},
        {"presentations_before_edit",1},{"presentations_after_edit",int(corrected)},{"certificate",false},
        {"calibration_confirmed",false},{"solo_revision",solo["model_revision"]},{"candidate_revision",candidate["model_revision"]}});
}
}

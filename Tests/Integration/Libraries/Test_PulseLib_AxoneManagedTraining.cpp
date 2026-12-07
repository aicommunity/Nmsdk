#include <gtest/gtest.h>
#include "NNeuronAxoneTimeLearner.h"
#include "TimeLearner/NativeModelBuilder.h"
#include "TimeLearner/StorageProfiles.h"
#include "TimeLearner/ProbeEvidenceJson.h"
#include "TimeLearner/ModelIdentity.h"
#include "TimeLearner/AxoneNativeReadout.h"
#include "TimeLearner/AxoneNetworkArchive.h"
#include "TimeLearner/AxoneThresholdCalibration.h"
#include "NPulseLTZone.h"
#include "NPulseSynapseCommon.h"
#include "../../../Rdk/Core/Engine/UClassImageRegistry.h"
#include "../Support/ConsoleLikeInit.h"
#include "../Support/AxoneBankFeedbackControl.h"
#include <QJsonArray>
#include <QJsonDocument>
#include <QDir>
#include <QFile>
#include <QCoreApplication>
#include <QCryptographicHash>
#include <QJsonParseError>
#include <QProcess>
#include <QProcessEnvironment>
#include <QTemporaryDir>
#include <algorithm>
#include <cstdlib>
#include <functional>
#include <cmath>
#include <iomanip>
#include <locale>
#include <sstream>
#include <stdexcept>
#include <type_traits>

namespace {
using namespace RDK;using namespace NMSDK;using namespace NMSDK::TimeLearner;
void Need(bool value,const char* reason){if(!value)throw std::runtime_error(reason);}
class AxoneManagedTrainingCheck:public ::testing::Test {
protected:
    UEPtr<UStorage> storage;UEPtr<UEnvironment> environment;UEPtr<UNet> model;
    UEPtr<NDatasetMatrix> dataset;UEPtr<NPulseGeneratorTransit> source;UEPtr<NPulseNeuron> receiver;
    UEPtr<NAxoneTreeChain> tree;UEPtr<NNeuronAxoneTimeLearner> trainer;ULongTime originalTime=0;
    std::ostringstream csv;unsigned artifact=0;
    virtual double ReceiverFeedbackGain()const{return 2.;}
    template<class T> UEPtr<T> Take(const char* image,const char* name){
        auto result=dynamic_pointer_cast<T>(storage->TakeObject(image));Need(bool(result),"managed_fixture_factory");
        result->Name=name;result->SetEnvironment(environment);result->SetGlobalTimeStep(2000);
        UEPtr<UContainer> base=result;Need(model->AddComponent(base)!=ForbiddenId,"managed_fixture_attach");return result;
    }
    void SetUp()override{
        const auto& core=NmsdkTests::InitEngineForPulseLibTests();storage=core.storage;environment=core.environment;
        ASSERT_TRUE(storage);ASSERT_TRUE(environment);originalTime=environment->GetTime().GetTime();environment->DestroyModel();
        environment->SetUseIndTimeStepFlag(false);ASSERT_TRUE(environment->CreateModel("NModel"));
        model=dynamic_pointer_cast<UNet>(environment->GetModel());ASSERT_TRUE(model);model->SetGlobalTimeStep(2000);environment->GetTime().SetTime(0);
        const std::string suffix=::testing::UnitTest::GetInstance()->current_test_info()->name();
        StorageProfileSpec profile;profile.name="AxoneManaged_"+suffix;profile.neuronBaseClass="NSPNeuronGen";profile.frequencyHz=2000;
        profile.initialThreshold=1.;profile.body.feedbackGain=ReceiverFeedbackGain();profile.body.excChannel.capacity=1e-9;profile.body.inhChannel.capacity=1e-9;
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
        prototype->Init();prototype->Reset();UEPtr<UContainer> image=prototype;const auto imageName="AxoneManagedStable_"+suffix;
        RegisterClassImage(storage,imageName,image);storage->ReturnObject(prototype);
        tree=Take<NAxoneTreeChain>("NAxoneTreeChain","Axon");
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
        trainer=Take<NNeuronAxoneTimeLearner>("NNeuronAxoneTimeLearner","Trainer");trainer->ControllerVersion=2;
        trainer->PathBindings=R"({"schema_version":1,"paths":[{"port":"first","membrane":"Dendrite1_1","internode":1},{"port":"last","membrane":"Dendrite2_1","internode":1}]})";
        ASSERT_TRUE(model->SetComponentPosition("DatasetMatrix",0));ASSERT_TRUE(model->SetComponentPosition("Axon",1));
        ASSERT_TRUE(model->SetComponentPosition("Neuron",2));ASSERT_TRUE(model->SetComponentPosition("Trainer",3));
        model->Init();model->Reset();ASSERT_TRUE(model->IsReady());ASSERT_TRUE(model->IsInit());
    }
    void TearDown()override{if(trainer)trainer->CancelSession("fixture_teardown");if(model)model->BreakLinks();
        if(environment){environment->DestroyModel();environment->GetTime().SetTime(originalTime);}}
    void Save(const std::string& name,const QByteArray& bytes){
        const auto output=std::getenv("TIMELEARNER_EXECUTION_OUTPUT");if(!output)return;
        const auto folder=QDir(QString::fromLocal8Bit(output)).filePath("AxoneManagedTraining/"+QString::fromLatin1(::testing::UnitTest::GetInstance()->current_test_info()->name()));
        Need(QDir().mkpath(folder),"managed_fixture_directory");QFile file(QDir(folder).filePath(QString::fromStdString(name)));
        Need(file.open(QIODevice::WriteOnly|QIODevice::NewOnly) && file.write(bytes)==bytes.size() && file.flush(),"managed_fixture_output");
    }
    AxoneManagedTrainingConfig Configuration(unsigned budget=32,Normalization mode=Normalization::SynapseCount){
        AxoneManagedTrainingConfig c;c.endTick=600;c.sourceIsi={.01,.08};c.maximumPresentations=budget;c.maximumDelayTicks=1200;
        c.normalization=mode;c.tolerances={.001,0.,.001};auto& p=c.protocol;
        p.schemaVersion=3;p.routing=ProbeRouting::AxoneFullBurst;p.revision="managed_axone_engineering_v1";p.sampleId="two_events";
        p.patternHash=NmsdkTools::CanonicalModelDataSha256(QJsonArray{.01,.08}).toStdString();p.originStimulusId="pulse0";
        p.inputs={{"axon_first","pulse0"},{"axon_last","pulse1"}};p.stimulusIds={"pulse0","pulse1"};p.maximumSampleGap=.0005;
        p.stimulusProfile=StimulusProfile{source->GetCompClassName(),1.,.001,2000.,0.,false,false};
        p.waveAssignment=WaveAssignmentPolicy::OrderedWholeBurst;p.peakSelection=PeakSelectionPolicy::AssignedBurstWave;
        c.onSample=[this](const AxoneNativeSample& sample){csv<<sample.tick<<','<<sample.time<<','<<sample.source;
            for(double v:sample.terminals)csv<<','<<v;for(double v:sample.somas)csv<<','<<v;
            csv<<','<<sample.decisionPotential<<','<<sample.neuronOutput<<'\n';};return c;
    }
    void Start(AxoneManagedTrainingConfig c){trainer->MaximumPresentations=int(c.maximumPresentations);trainer->BeginManagedTraining("managed_physical_attempt",std::move(c));}
    AxoneNativeProbeResult Trial(){
        csv.str("");csv.clear();csv.imbue(std::locale::classic());csv<<std::setprecision(17)<<"tick,time,source,path1,path2,soma1,soma2,lt_input,neuron_output\n";
        environment->GetTime().SetTime(0);model->Reset();trainer->BeginManagedPresentation();
        for(unsigned tick=0;tick<=600;++tick){model->Calculate();environment->IncreaseModelTimeByStep();}
        auto result=trainer->FinishManagedPresentation();const auto name="probe"+std::to_string(artifact++);
        NativeProbeResult transport;transport.status=result.captureComplete && result.packetPreserved?NativeProbeStatus::Completed:NativeProbeStatus::Rejected;
        transport.prepared=result.evidence.prepared;transport.observation=result.evidence.observation;
        transport.currentBaseRevision=result.evidence.prepared.baseModelRevision;transport.requestedSpecification=result.requestedSpecification;
        transport.reasons=result.reasons;transport.requiresFreshVerification=!result.captureComplete || !result.packetPreserved || !result.evidence.observation.valid;
        Save(name+".json",QJsonDocument(QJsonObject{{"kind","axone_managed_native_probe"},{"evidence",EncodeNativeProbeEvidence(transport)},
            {"identity",result.identity},{"integration_admission",result.integrationAdmission},
            {"tree_model_identity",result.treeModelIdentity},{"receiver_model_identity",result.receiverModelIdentity},
            {"capture_complete",result.captureComplete},{"packet_preserved",result.packetPreserved}}).toJson());
        Save(name+".csv",QByteArray::fromStdString(csv.str()));return result;
    }
    QJsonObject Run(){
        while(trainer->NextManagedPresentation()){
            const auto result=Trial();Need(result.captureComplete && result.packetPreserved && result.evidence.observation.valid,"managed_fixture_invalid_physical_measurement");}
        const auto report=trainer->ManagedTrainingReport();Save("attempt.json",QJsonDocument(report).toJson());return report;
    }
};
TEST_F(AxoneManagedTrainingCheck, CompleteAttemptKeepsFullPacketsAndSeparatesFreshVerification){
    const auto owner=tree->GetOwner();const double fixed=tree->GetComponentL<NAxoneDelay>("Last.Delay1",true)->DelayTime.GetData();
    Start(Configuration());const auto report=Run();
    EXPECT_LE(trainer->RequestedPresentations.GetData(),32);EXPECT_EQ(trainer->ActualPresentations.GetData(),trainer->CompletedObservations.GetData());
    EXPECT_EQ(tree->GetOwner(),owner);EXPECT_EQ(trainer->GetNumComponents(),0);
    EXPECT_DOUBLE_EQ(tree->GetComponentL<NAxoneDelay>("Last.Delay1",true)->DelayTime.GetData(),fixed);
    ASSERT_TRUE(report["final_certificate"].isObject());bool changed=false,finalSeen=false;
    for(const auto& row:report["journal"].toArray()){const auto e=row.toObject();changed=changed || e["parameter_changed"].toBool();
        finalSeen=finalSeen || e["purpose"]==QJsonValue("FinalVerification");}
    EXPECT_TRUE(changed);EXPECT_TRUE(finalSeen);
    EXPECT_EQ(trainer->IsTrained(),report["final_certificate"].toObject()["exact"].toBool());
}
TEST_F(AxoneManagedTrainingCheck, MinimumBudgetPreservesCompleteFreshNegativePassWithoutEditing){
    auto c=Configuration(4);c.tolerances.sync=.0001;Start(c);const auto report=Run();
    EXPECT_EQ(trainer->RequestedPresentations.GetData(),4);EXPECT_EQ(trainer->ActualPresentations.GetData(),4);
    EXPECT_EQ(trainer->State.GetData(),"BudgetExhausted");EXPECT_FALSE(trainer->IsTrained());
    ASSERT_TRUE(report["final_certificate"].isObject());EXPECT_FALSE(report["final_certificate"].toObject()["exact"].toBool());
    EXPECT_DOUBLE_EQ(tree->GetComponentL<NAxoneDelay>("First.Delay1",true)->DelayTime.GetData(),.002);
}
TEST_F(AxoneManagedTrainingCheck, AlreadyAlignedEngineeringGraphNeedsFreshPassAndLosesCertificateAfterMutation){
    auto delay=tree->GetComponentL<NAxoneDelay>("First.Delay1",true);ASSERT_TRUE(delay);delay->DelayTime=.082;delay->Build();model->Reset();
    Start(Configuration(4));const auto report=Run();
    EXPECT_EQ(trainer->RequestedPresentations.GetData(),4);EXPECT_TRUE(trainer->IsTrained())<<QJsonDocument(report).toJson().toStdString();
    dataset->Iteration=1;EXPECT_FALSE(trainer->IsTrained());dataset->Iteration=0;EXPECT_TRUE(trainer->IsTrained());
    delay->DelayTime=.083;EXPECT_FALSE(trainer->IsTrained());
}
TEST_F(AxoneManagedTrainingCheck, PatternMutationStopsPhysicalObservationAndCannotCreateCertificate){
    Start(Configuration());ASSERT_TRUE(trainer->NextManagedPresentation());environment->GetTime().SetTime(0);model->Reset();trainer->BeginManagedPresentation();
    dataset->MatrixData(0,0)=.02;model->Calculate();const auto result=trainer->FinishManagedPresentation();
    EXPECT_FALSE(result.evidence.observation.valid);EXPECT_FALSE(trainer->IsTrained());EXPECT_EQ(trainer->State.GetData(),"InvalidObservation");
    Save("attempt.json",QJsonDocument(trainer->ManagedTrainingReport()).toJson());
}
TEST_F(AxoneManagedTrainingCheck, ExistingPrivateDelayAuthorityRejectsSecondManagedController){
    auto second=Take<NNeuronAxoneTimeLearner>("NNeuronAxoneTimeLearner","SecondTrainer");second->ControllerVersion=2;
    second->PathBindings=trainer->PathBindings.GetData();second->MaximumPresentations=32;second->Init();
    Start(Configuration());EXPECT_THROW(second->BeginManagedTraining("conflict",Configuration()),std::invalid_argument);
    EXPECT_TRUE(trainer->NextManagedPresentation());second->CancelSession("fixture_complete");
}
TEST_F(AxoneManagedTrainingCheck, CancellationReleasesAuthorityAndRetainsNetworkOwnedPhysics){
    auto second=Take<NNeuronAxoneTimeLearner>("NNeuronAxoneTimeLearner","SecondTrainer");second->ControllerVersion=2;
    second->PathBindings=trainer->PathBindings.GetData();second->MaximumPresentations=32;second->Init();
    Start(Configuration());trainer->CancelSession("handoff");EXPECT_FALSE(trainer->IsTrained());
    EXPECT_NO_THROW(second->BeginManagedTraining("handoff_next",Configuration()));second->CancelSession("fixture_complete");
    EXPECT_EQ(tree->GetOwner(),model);EXPECT_EQ(receiver->GetOwner(),model);EXPECT_EQ(source->GetOwner(),dataset);
}
TEST_F(AxoneManagedTrainingCheck, CoordinatorMustResetBeforeEveryArmedPresentation){
    Start(Configuration());const auto request=trainer->NextManagedPresentation();ASSERT_TRUE(request);
    EXPECT_FALSE(bool(request->request.onSample));const auto repeated=trainer->NextManagedPresentation();ASSERT_TRUE(repeated);
    EXPECT_EQ(repeated->request.trialId,request->request.trialId);EXPECT_EQ(trainer->RequestedPresentations.GetData(),1);
    EXPECT_THROW(trainer->BeginManagedPresentation(),std::invalid_argument);EXPECT_EQ(trainer->ActualPresentations.GetData(),0);
    environment->GetTime().SetTime(0);model->Reset();auto delay=tree->GetComponentL<NAxoneDelay>("First.Delay1",true);ASSERT_TRUE(delay);
    delay->DelayTime=.003;EXPECT_THROW(trainer->BeginManagedPresentation(),std::invalid_argument);
    EXPECT_EQ(trainer->State.GetData(),"InvalidObservation");
    auto second=Take<NNeuronAxoneTimeLearner>("NNeuronAxoneTimeLearner","SecondTrainer");second->ControllerVersion=2;
    second->PathBindings=trainer->PathBindings.GetData();second->MaximumPresentations=32;second->Init();
    EXPECT_NO_THROW(second->BeginManagedTraining("after_begin_failure",Configuration()));second->CancelSession("fixture_boundary");
    Start(Configuration());delay->DelayTime=.004;EXPECT_THROW(trainer->NextManagedPresentation(),std::invalid_argument);
    EXPECT_EQ(trainer->State.GetData(),"InvalidObservation");
    EXPECT_NO_THROW(second->BeginManagedTraining("after_request_failure",Configuration()));second->CancelSession("fixture_complete");
}
TEST_F(AxoneManagedTrainingCheck, ResistanceSearchRetainsOneSynapseAndFixedReference){
    auto c=Configuration(16,Normalization::TipResistance);c.tolerances.amplitudeAbsolute=0.;Start(c);const auto report=Run();
    EXPECT_LE(trainer->RequestedPresentations.GetData(),16);EXPECT_FALSE(report["portable_training_proof"].toBool());
    for(int i=1;i<=2;++i){auto membrane=receiver->GetComponentL<NPulseMembrane>("Dendrite"+std::to_string(i)+"_1",true);
        ASSERT_TRUE(membrane);EXPECT_EQ(membrane->NumExcitatorySynapses.GetData(),1);}
    EXPECT_DOUBLE_EQ(receiver->GetComponentL<NPulseSynapseCommon>("Dendrite2_1.ExcSynapse1",true)->Resistance.GetData(),86e6);
    ASSERT_TRUE(report["final_certificate"].isObject());
}

#include "../Support/AxoneFeedbackFeasibilityChecks.inc"
#include "../Support/AxonePrivateMutationManagedChecks.inc"

QString LearnedBytesSha(const QByteArray& bytes){return QString::fromLatin1(QCryptographicHash::hash(bytes,QCryptographicHash::Sha256).toHex());}
void LearnedWrite(const QString& path,const QByteArray& bytes){QFile file(path);Need(file.open(QIODevice::WriteOnly|QIODevice::NewOnly) &&
    file.write(bytes)==bytes.size() && file.flush(),"learned_replay_write");}
QByteArray LearnedRead(const QString& path){QFile file(path);Need(file.open(QIODevice::ReadOnly),"learned_replay_read");return file.readAll();}
QJsonObject LearnedJson(const QString& path){QJsonParseError error;auto doc=QJsonDocument::fromJson(LearnedRead(path),&error);
    Need(error.error==QJsonParseError::NoError && doc.isObject(),"learned_replay_json");return doc.object();}
QJsonArray LearnedEvents(const std::vector<AxonePulseEvent>& events){QJsonArray result;for(const auto& e:events)
    result.append(QJsonObject{{"onset_tick",int(e.onsetTick)},{"end_tick",int(e.endTick)},{"peak",e.peak},{"right_censored",e.rightCensored}});return result;}
struct LearnedPassiveCapture {QJsonObject metadata;QByteArray raw;};
class AxoneLearnedReadoutCheck:public AxoneManagedTrainingCheck {
protected:
    AxoneNativeProbeBindings physical;QJsonObject frozen,lineage,transition;
    AxoneNativeProbeBindings Bindings(){AxoneNativeProbeBindings b;b.network=model;b.dataset=dataset;b.tree=tree;b.receiver=receiver;
        b.paths={{"axon_first","first","Dendrite1_1","Soma1"},{"axon_last","last","Dendrite2_1","Soma2"}};return b;}
    QJsonObject Detach(const QJsonObject& report,bool exact){
        Need(trainer->IsTrained()==exact,"learned_transition_training_claim");physical=Bindings();
        const auto before=InspectAxoneNativeModel(physical);const auto fullBefore=NmsdkTools::IdentifyModel(model.Get());
        const auto sourceLife=source->ObserveLifecycle(),treeLife=tree->ObserveLifecycle(),receiverLife=receiver->ObserveLifecycle();
        const auto reportBytes=QJsonDocument(report).toJson();
        lineage={{"run_id",report["run_id"]},{"training_report_sha256",LearnedBytesSha(reportBytes)}};
        const auto marker=model->OperationFailureSequence();trainer->CancelSession("freeze_for_independent_readout");model->DelComponent("Trainer",true);trainer=0;
        environment->GetTime().SetTime(0);model->Init();model->Reset();
        Need(!model->HasOperationFailureSince(marker) && model->IsReady() && model->IsInit(),"learned_transition_passive_initialization");
        frozen=InspectAxoneNativeModel(physical);auto permitted=before;permitted["root_order"]=frozen["root_order"];
        Need(permitted==frozen && frozen["root_order"].toArray()==QJsonArray{"DatasetMatrix","Axon","Neuron"},"learned_transition_changed_physical_model");
        Need(sourceLife.IsAlive() && treeLife.IsAlive() && receiverLife.IsAlive() &&
            model->GetComponentL<NPulseGeneratorTransit>("DatasetMatrix.Generator1",true)==source &&
            model->GetComponentL<NAxoneTreeChain>("Axon",true)==tree && model->GetComponentL<NPulseNeuron>("Neuron",true)==receiver,
            "learned_transition_replaced_physical_object");
        const auto archive=NmsdkTools::ExportAxoneNetworkArchive(physical,lineage);
        Need(archive["training_attested"]==QJsonValue(false) && archive["physical_identity"]==QJsonValue(frozen),"learned_transition_archive_claim");
        transition={{"kind","axone_training_to_passive_transition"},{"schema_version",1},{"training_complete_before_detach",exact},
            {"training_report_sha256",LearnedBytesSha(reportBytes)},{"training_physical_identity",before},{"passive_physical_identity",frozen},
            {"training_full_identity",fullBefore},{"passive_full_identity",NmsdkTools::IdentifyModel(model.Get())},
            {"native_physical_objects_retained",true},{"archive_sha256",archive["sha256"]},{"restored_training_certificate",false},
            {"classification_evaluated",false}};
        Save("transition.json",QJsonDocument(transition).toJson());Save("archive.json",QJsonDocument(archive).toJson());return archive;
    }
    LearnedPassiveCapture Readout(const std::vector<double>& isi,const std::string& name){
        const auto marker=model->OperationFailureSequence();
        MDMatrix<double> pattern;pattern.Assign(int(isi.size()),1,0.);for(std::size_t i=0;i<isi.size();++i)pattern(int(i),0)=isi[i];
        dataset->MaxSpikesPerFeature=int(isi.size());dataset->MatrixData=pattern;dataset->Build();
        Need(dataset->GetComponentL<NPulseGeneratorTransit>("Generator1",true)==source,"learned_readout_replaced_source");
        model->Init();environment->GetTime().SetTime(0);model->Reset();
        Need(!model->HasOperationFailureSince(marker),"learned_readout_pattern_initialization");
        AxoneNativeReadoutRequest request;request.runId="frozen_managed_graph";request.trialId=name;request.sourceIsi=isi;request.endTick=600;
        request.expectedTreeSha256=frozen["tree_sha256"].toString().toStdString();request.expectedReceiverSha256=frozen["receiver_sha256"].toString().toStdString();
        std::ostringstream raw;raw.imbue(std::locale::classic());raw<<std::setprecision(17)<<"tick,time,source,path1,path2,soma1,soma2,lt_input,neuron_output\n";
        request.onSample=[&](const AxoneNativeSample& sample){raw<<sample.tick<<','<<sample.time<<','<<sample.source;
            for(double value:sample.terminals)raw<<','<<value;for(double value:sample.somas)raw<<','<<value;
            raw<<','<<sample.decisionPotential<<','<<sample.neuronOutput<<'\n';};
        AxoneNativeReadout readout;readout.Begin(physical,std::move(request));
        for(unsigned tick=0;tick<=600;++tick){model->Calculate();Need(readout.Observe(),"learned_readout_observation_failed");environment->IncreaseModelTimeByStep();}
        const auto result=readout.Finish();Need(result.captureComplete && result.samples==601 && result.reasons.empty(),"learned_readout_incomplete_window");
        // A novel packet may lose, add or censor terminal events. Preserve
        // those physical outcomes; passive replay must not demand training's
        // complete-packet admission or invent an ordinal correspondence.
        QJsonArray terminals;for(const auto& events:result.terminalEvents)terminals.append(LearnedEvents(events));
        LearnedPassiveCapture capture;capture.raw=QByteArray::fromStdString(raw.str());capture.metadata={{"kind","axone_native_readout_check"},{"schema_version",1},
            {"capture_complete",result.captureComplete},{"samples",int(result.samples)},{"identity",result.identity},{"stimulus",result.stimulus},
            {"tree_model_identity",result.treeModelIdentity},{"receiver_model_identity",result.receiverModelIdentity},
            {"tree_model_identity_after",result.treeModelIdentityAfter},{"receiver_model_identity_after",result.receiverModelIdentityAfter},
            {"source_events",LearnedEvents(result.sourceEvents)},{"terminal_events",terminals},{"neuron_events",LearnedEvents(result.neuronEvents)},
            {"reasons",QJsonArray{}},{"training_performed",false},{"training_certificate_created",false},{"recognition_verdict",QJsonValue()}};
        Save(name+".csv",capture.raw);Save(name+".json",QJsonDocument(capture.metadata).toJson());return capture;
    }
    void ColdImport(const QJsonObject& archive){
        model->BreakLinks();model=0;source=0;dataset=0;tree=0;receiver=0;physical=AxoneNativeProbeBindings{};
        environment->DestroyModel();Need(environment->CreateModel("NModel"),"learned_replay_new_root");
        model=dynamic_pointer_cast<UNet>(environment->GetModel());Need(bool(model),"learned_replay_model_type");model->SetGlobalTimeStep(2000);environment->GetTime().SetTime(0);
        auto imported=NmsdkTools::ImportAxoneNetworkArchive(archive,*model);physical=imported;
        dataset=physical.dataset;tree=physical.tree;receiver=physical.receiver;source=dataset->GetComponentL<NPulseGeneratorTransit>("Generator1",true);
        Need(bool(source),"learned_replay_imported_source");
    }
    QString Folder(){
        if(const auto output=std::getenv("TIMELEARNER_EXECUTION_OUTPUT"))return QDir(QString::fromLocal8Bit(output)).filePath(
            "AxoneManagedTraining/"+QString::fromLatin1(::testing::UnitTest::GetInstance()->current_test_info()->name()));return {};
    }
};
TEST_F(AxoneLearnedReadoutCheck, ManagedExactSurvivesDetachAndSameStorageReplay){
    Start(Configuration());const auto report=Run();ASSERT_TRUE(trainer->IsTrained());const auto finalRaw=QByteArray::fromStdString(csv.str());
    const auto archive=Detach(report,true);const auto target=Readout({.01,.08},"target_before_import");EXPECT_EQ(target.raw,finalRaw);
    const auto prefix=Readout({.01},"prefix");EXPECT_EQ(prefix.metadata["source_events"].toArray().size(),1);
    ColdImport(archive);EXPECT_EQ(NmsdkTools::IdentifyModel(model.Get()),archive["graph"].toObject()["identity"].toObject());
    const auto restored=Readout({.01,.08},"target_after_import");EXPECT_EQ(restored.raw,target.raw);
    Save("roundtrip.json",QJsonDocument(QJsonObject{{"kind","axone_learned_graph_roundtrip"},{"schema_version",1},
        {"training_report_sha256",lineage["training_report_sha256"]},{"archive_sha256",archive["sha256"]},
        {"last_training_csv_sha256",LearnedBytesSha(finalRaw)},{"passive_target_csv_sha256",LearnedBytesSha(target.raw)},
        {"restored_target_csv_sha256",LearnedBytesSha(restored.raw)},{"all_actual_samples_equal",target.raw==restored.raw && target.raw==finalRaw},
        {"restored_training_certificate",false},{"classification_evaluated",false}}).toJson());
}
TEST_F(AxoneLearnedReadoutCheck, BudgetExhaustedRemainsDiagnosticAfterDetach){
    auto config=Configuration(4);config.tolerances.sync=.0001;Start(config);const auto report=Run();ASSERT_FALSE(trainer->IsTrained());
    ASSERT_EQ(report["state"],QJsonValue("BudgetExhausted"));const auto archive=Detach(report,false);const auto target=Readout({.01,.08},"diagnostic_target");
    EXPECT_EQ(archive["training_attested"],QJsonValue(false));EXPECT_FALSE(transition["training_complete_before_detach"].toBool());
    EXPECT_TRUE(target.metadata["recognition_verdict"].isNull());EXPECT_FALSE(target.metadata["training_certificate_created"].toBool());
}
TEST_F(AxoneLearnedReadoutCheck, FreshProcessReplaysLearnedPhysicsWithThreeSourceEvents){
    Start(Configuration());const auto report=Run();ASSERT_TRUE(trainer->IsTrained());const auto trainedArchive=Detach(report,true);
    const auto observed=Readout({.01,.04,.08},"novel_packet");environment->GetTime().SetTime(0);model->Reset();
    const auto archive=NmsdkTools::ExportAxoneNetworkArchive(physical,lineage);
    EXPECT_EQ(archive["physical_identity"].toObject()["tree_sha256"],trainedArchive["physical_identity"].toObject()["tree_sha256"]);
    EXPECT_EQ(archive["physical_identity"].toObject()["receiver_sha256"],trainedArchive["physical_identity"].toObject()["receiver_sha256"]);
    Save("evaluation-archive.json",QJsonDocument(archive).toJson());QTemporaryDir temporary;ASSERT_TRUE(temporary.isValid());
    const auto folder=Folder().isEmpty()?temporary.path():Folder();const auto package=folder+"/child-input.json",expected=folder+"/child-expected.csv";
    const auto actual=folder+"/child.csv",verification=folder+"/child-result.json",childFolder=folder+"/fresh-child";
    LearnedWrite(package,QJsonDocument(archive).toJson());LearnedWrite(expected,observed.raw);ASSERT_TRUE(QDir().mkdir(childFolder));
    QProcess child;auto childEnvironment=QProcessEnvironment::systemEnvironment();childEnvironment.insert("TIMELEARNER_EXECUTION_OUTPUT",childFolder);
    childEnvironment.insert("TIMELEARNER_COMPOSITE_OUTPUT",childFolder+"/native-composite");childEnvironment.insert("AXONE_NETWORK_ARCHIVE_CHILD_INPUT",package);
    childEnvironment.insert("AXONE_NETWORK_ARCHIVE_CHILD_EXPECTED",expected);childEnvironment.insert("AXONE_NETWORK_ARCHIVE_CHILD_CSV",actual);
    childEnvironment.insert("AXONE_NETWORK_ARCHIVE_CHILD_RESULT",verification);child.setProcessEnvironment(childEnvironment);
    child.setProgram(QString::fromStdString(NmsdkTests::PulseLibTestExecutable()));child.setArguments({"--gtest_filter=AxoneNetworkArchiveProcess.FreshImport"});
    child.setProcessChannelMode(QProcess::MergedChannels);child.start();ASSERT_TRUE(child.waitForStarted(10000));
    if(!child.waitForFinished(120000)){child.kill();child.waitForFinished(5000);FAIL()<<"owned learned replay child timed out";}
    const auto log=child.readAll();LearnedWrite(folder+"/child.log",log);ASSERT_EQ(child.exitStatus(),QProcess::NormalExit)<<log.constData();ASSERT_EQ(child.exitCode(),0)<<log.constData();
    const auto result=LearnedJson(verification);EXPECT_TRUE(result["complete"].toBool());EXPECT_GT(result["missing_derived_images_before"].toInt(),0);
    EXPECT_NE(result["pid"].toDouble(),double(QCoreApplication::applicationPid()));EXPECT_EQ(LearnedRead(actual),observed.raw);
    Save("fresh-replay.json",QJsonDocument(QJsonObject{{"kind","axone_learned_fresh_process_replay"},{"schema_version",1},
        {"training_report_sha256",lineage["training_report_sha256"]},{"training_archive_sha256",trainedArchive["sha256"]},
        {"evaluation_archive_sha256",archive["sha256"]},{"parent_csv_sha256",LearnedBytesSha(observed.raw)},
        {"child_csv_sha256",LearnedBytesSha(LearnedRead(actual))},{"all_actual_samples_equal",LearnedRead(actual)==observed.raw},
        {"training_complete_before_detach",true},{"restored_training_certificate",false},{"classification_evaluated",false}}).toJson());
}

class AxoneCalibrationCheck:public AxoneLearnedReadoutCheck {
protected:
    std::ostringstream calibrationCsv;unsigned calibrationSamples=0;double largestInputDecisionDifference=0.;
    NativeRecognitionTrialRequest RecognitionRequest(const std::string& id,const std::string& label,double second){
        NativeRecognitionTrialRequest q;q.runId="declared_calibration_template";q.trialId=id;q.sampleId=id;q.label=label;
        q.pattern.Assign(2,1,0.);q.pattern(0,0)=.01;q.pattern(1,0)=second;
        q.patternHash=NmsdkTools::CanonicalModelDataSha256(QJsonArray{.01,second}).toStdString();
        q.duration=.3;q.maximumSamples=601;q.recordThresholdPotential=true;q.resetPolicy=RecognitionResetPolicy::PerTrial;return q;
    }
    AxoneThresholdCalibrationConfig CalibrationConfig(unsigned budget=32,double lower=1e-9,double upper=1.){
        AxoneThresholdCalibrationConfig c;c.runId=::testing::UnitTest::GetInstance()->current_test_info()->name();
        c.trainingPatternHash=NmsdkTools::CanonicalModelDataSha256(QJsonArray{.01,.08}).toStdString();
        c.trials={RecognitionRequest("target","target",.08),RecognitionRequest("foil40","foil",.04),RecognitionRequest("foil120","foil",.12)};
        c.maximumPresentations=budget;c.minimumThreshold=lower;c.maximumThreshold=upper;
        c.window.anchor=CalibrationAnchor::LastStimulus;c.window.beginOffset=0.;c.window.endOffset.reset();c.window.rejectTargetOutsideWindow=true;
        c.onSample=RecognitionSink();return c;
    }
    AxoneRecognitionCapture::Sink RecognitionSink(){return [this](const AxoneNativeSample& raw,const NativeRecognitionTrialSample& native){
        Need(raw.tick==calibrationSamples++,"calibration_fixture_tick");
        largestInputDecisionDifference=std::max(largestInputDecisionDifference,std::abs(raw.decisionPotential-native.thresholdPotential));
        calibrationCsv<<raw.tick<<','<<raw.time<<','<<raw.source;for(double v:raw.terminals)calibrationCsv<<','<<v;
        for(double v:raw.somas)calibrationCsv<<','<<v;calibrationCsv<<','<<raw.decisionPotential<<','<<native.thresholdPotential<<','<<native.ltOutput<<','<<raw.neuronOutput<<'\n';};}
    void PreparePattern(const NativeRecognitionTrialRequest& q){
        const auto marker=model->OperationFailureSequence();dataset->MaxSpikesPerFeature=q.pattern.GetRows();dataset->MatrixData=q.pattern;dataset->Build();
        Need(dataset->GetComponentL<NPulseGeneratorTransit>("Generator1",true)==source,"calibration_fixture_source_replaced");
        model->Init();model->Reset();Need(!model->HasOperationFailureSince(marker),"calibration_fixture_source_preparation");
        calibrationSamples=0;calibrationCsv.str("");calibrationCsv.clear();calibrationCsv.imbue(std::locale::classic());
        calibrationCsv<<std::setprecision(17)<<"tick,time,source,path1,path2,soma1,soma2,lt_input,lt_decision,lt_output,neuron_output\n";
    }
    void RecordRecognition(const std::string& name,const std::string& purpose,double threshold,const AxoneRecognitionCaptureResult& result){
        Need(result.physical.captureComplete && result.observation.complete && result.observation.valid && calibrationSamples==601,
            "calibration_fixture_incomplete_native_observation");
        Save(name+".csv",QByteArray::fromStdString(calibrationCsv.str()));
        Save(name+".json",QJsonDocument(QJsonObject{{"kind","axone_calibration_native_capture"},{"schema_version",1},
            {"purpose",QString::fromStdString(purpose)},{"threshold",threshold},{"observation",NativeRecognitionTrialJson(result.observation)},
            {"physical_identity",result.physical.identity},{"tree_model_identity",result.physical.treeModelIdentity},
            {"receiver_model_identity",result.physical.receiverModelIdentity},{"tree_model_identity_after",result.physical.treeModelIdentityAfter},
            {"receiver_model_identity_after",result.physical.receiverModelIdentityAfter},{"source_events",LearnedEvents(result.physical.sourceEvents)},
            {"neuron_output_events",LearnedEvents(result.physical.neuronEvents)}}).toJson());
    }
    std::vector<QByteArray> lastCalibrationTraces;
    QJsonObject Calibrate(AxoneThresholdCalibrationConfig config,const std::string& prefix=""){
        lastCalibrationTraces.clear();
        AxoneThresholdCalibration calibration(physical,config);unsigned count=0;
        while(const auto presentation=calibration.Next()){
            Need(count<config.maximumPresentations,"calibration_fixture_budget");PreparePattern(presentation->request);calibration.Begin();
            for(unsigned tick=0;tick<=600;++tick){model->Calculate();Need(calibration.Observe(),"calibration_fixture_observation");environment->IncreaseModelTimeByStep();}
            auto measured=calibration.Finish();lastCalibrationTraces.push_back(QByteArray::fromStdString(calibrationCsv.str()));
            RecordRecognition(prefix+"calibration-probe"+std::to_string(count++),presentation->purpose,presentation->threshold,measured);
        }
        // Explicit source restoration is outside the observer and is not an
        // uncounted evaluation. The selected model has a fresh resting source.
        PreparePattern(config.trials[0]);const auto report=calibration.Report();Save(prefix+"calibration.json",QJsonDocument(report).toJson());
        Need(report["actual_presentations"].toInt()==int(count) && report["completed_observations"].toInt()==int(count),"calibration_fixture_actual_counts");return report;
    }
    std::pair<std::vector<QByteArray>,QJsonObject> IndependentMatrix(const std::string& phase){
        std::vector<NativeRecognitionTrialRequest> requests{RecognitionRequest("test_target","target",.08),
            RecognitionRequest("test_foil60","foil",.06),RecognitionRequest("test_foil100","foil",.10)};
        std::vector<NativeRecognitionTrialObservation> observations;std::vector<QByteArray> raw;
        environment->GetTime().SetTime(0);AxoneRecognitionCapture capture;
        for(auto& q:requests){q.runId=phase;PreparePattern(q);capture.Begin(physical,q,RecognitionSink());
            for(unsigned tick=0;tick<=600;++tick){model->Calculate();Need(capture.Observe(),"calibration_fixture_independent_observation");environment->IncreaseModelTimeByStep();}
            auto measured=capture.Finish();const auto threshold=receiver->GetComponentL<NPulseLTZoneCommon>("LTZone",true)->Threshold.GetData();
            RecordRecognition(phase+"_"+q.sampleId,"independent_frozen_test",threshold,measured);
            raw.push_back(QByteArray::fromStdString(calibrationCsv.str()));observations.push_back(std::move(measured.observation));
        }
        const auto assessment=AssessNativeThresholdResponses(requests,observations,requests[0].patternHash,CalibrationConfig().window);
        Save(phase+"-assessment.json",QJsonDocument(assessment.evidence).toJson());return {raw,assessment.evidence};
    }
};
TEST_F(AxoneCalibrationCheck, ExternalJournalPreservesEveryTraceDecisionAndArchiveLineage){
    Start(Configuration());const auto trained=Run();ASSERT_TRUE(trainer->IsTrained());const auto original=Detach(trained,true);
    const auto full=Calibrate(CalibrationConfig(),"retained-");const auto fullTraces=lastCalibrationTraces;
    ColdImport(original);auto config=CalibrationConfig();config.retainFullJournal=false;
    const auto external=Calibrate(config,"external-");
    ASSERT_TRUE(full["calibration_complete"].toBool());ASSERT_TRUE(external["calibration_complete"].toBool());
    EXPECT_EQ(fullTraces,lastCalibrationTraces);
    auto expected=full;QJsonArray journal;
    for(const auto& row:full["journal"].toArray()) {
        auto entry=row.toObject();entry["observation_sha256"]=NmsdkTools::CanonicalModelDataSha256(entry["observation"]);
        entry.remove("observation");journal.append(entry);
    }
    expected["journal"]=journal;EXPECT_EQ(expected,external);
    auto parents=lineage;parents["source_input_fingerprint_sha256"]=QString(64,QLatin1Char('c'));
    parents["parent_training_manifest_sha256"]=QString(64,QLatin1Char('a'));
    parents["parent_training_analysis_sha256"]=QString(64,QLatin1Char('b'));
    const auto archived=NmsdkTools::ExportAxoneNetworkArchive(physical,parents);
    Save("evaluation-archive.json",QJsonDocument(archived).toJson());ColdImport(archived);
    EXPECT_EQ(NmsdkTools::ExportAxoneNetworkArchive(physical,parents)["lineage"],QJsonValue(parents));
    auto invalid=parents;invalid["parent_training_analysis_sha256"]="invalid";
    EXPECT_THROW(NmsdkTools::ExportAxoneNetworkArchive(physical,invalid),NmsdkTools::ModelArchiveError);
    invalid=parents;invalid["undeclared_parent"]=QString(64,QLatin1Char('a'));
    EXPECT_THROW(NmsdkTools::ExportAxoneNetworkArchive(physical,invalid),NmsdkTools::ModelArchiveError);
    invalid=parents;invalid["source_input_fingerprint_sha256"]=QString(63,QLatin1Char('a'));
    EXPECT_THROW(NmsdkTools::ExportAxoneNetworkArchive(physical,invalid),NmsdkTools::ModelArchiveError);
    invalid=parents;invalid["training_exact"]=true;
    EXPECT_THROW(NmsdkTools::ExportAxoneNetworkArchive(physical,invalid),NmsdkTools::ModelArchiveError);
}
TEST_F(AxoneCalibrationCheck, SharedMeasuredProposalNeedsActualSpikesAndFreshFullConfirmation){
    Start(Configuration());const auto trained=Run();ASSERT_TRUE(trainer->IsTrained());const auto original=Detach(trained,true);
    const auto calibration=Calibrate(CalibrationConfig());ASSERT_TRUE(calibration["calibration_complete"].toBool());EXPECT_TRUE(calibration["export_ready"].toBool());
    EXPECT_EQ(calibration["actual_presentations"].toInt(),9);EXPECT_DOUBLE_EQ(largestInputDecisionDifference,0.);
    const double threshold=calibration["proposed_threshold"].toDouble();EXPECT_GT(threshold,0.);EXPECT_LT(threshold,1.);
    const auto archived=NmsdkTools::ExportAxoneNetworkArchive(physical,lineage);Save("calibrated-archive.json",QJsonDocument(archived).toJson());
    EXPECT_EQ(archived["physical_identity"].toObject()["tree_sha256"],original["physical_identity"].toObject()["tree_sha256"]);
    EXPECT_NE(archived["physical_identity"].toObject()["receiver_sha256"],original["physical_identity"].toObject()["receiver_sha256"]);
    const auto before=IndependentMatrix("heldout_before");ColdImport(archived);const auto after=IndependentMatrix("heldout_after");
    ASSERT_EQ(before.first.size(),3u);EXPECT_EQ(before.first,after.first);
    EXPECT_EQ(before.second["pooled_counts"],after.second["pooled_counts"]);
    Save("calibration-replay.json",QJsonDocument(QJsonObject{{"kind","axone_calibrated_frozen_replay"},{"schema_version",1},
        {"original_archive_sha256",original["sha256"]},{"calibrated_archive_sha256",archived["sha256"]},
        {"calibration_report_sha256",LearnedBytesSha(QJsonDocument(calibration).toJson())},{"all_test_csv_bytes_equal",before.first==after.first},
        {"pooled_counts",before.second["pooled_counts"]},{"engineering_only",true},{"main_M4_test_performed",false},
        {"restored_training_certificate",false}}).toJson());
}
TEST_F(AxoneCalibrationCheck, RestrictedHighThresholdKeepsNoMeasuredGapAsAnHonestOutcome){
    Start(Configuration());const auto trained=Run();ASSERT_TRUE(trainer->IsTrained());Detach(trained,true);
    const auto calibration=Calibrate(CalibrationConfig(32,1.,1.));EXPECT_EQ(calibration["state"],QJsonValue("NoMeasuredGap"));
    EXPECT_FALSE(calibration["calibration_complete"].toBool());EXPECT_EQ(calibration["actual_presentations"].toInt(),3);
    EXPECT_TRUE(calibration["threshold_edit"].toObject().isEmpty());EXPECT_DOUBLE_EQ(calibration["expected_current_threshold"].toDouble(),1.);
}
TEST_F(AxoneCalibrationCheck, ReservesTheCompleteCandidateAndConfirmationInsideItsOwnBudget){
    Start(Configuration());const auto trained=Run();ASSERT_TRUE(trainer->IsTrained());Detach(trained,true);
    const auto calibration=Calibrate(CalibrationConfig(3));EXPECT_EQ(calibration["state"],QJsonValue("BudgetExhausted"));
    EXPECT_FALSE(calibration["calibration_complete"].toBool());EXPECT_EQ(calibration["actual_presentations"].toInt(),3);
    EXPECT_TRUE(calibration["threshold_edit"].toObject().isEmpty());EXPECT_DOUBLE_EQ(calibration["expected_current_threshold"].toDouble(),1.);
}
TEST_F(AxoneCalibrationCheck, RejectsAnUnrelatedSynapticEditBeforeCharacterization){
    Start(Configuration());const auto trained=Run();ASSERT_TRUE(trainer->IsTrained());Detach(trained,true);
    const auto before=InspectAxoneNativeModel(physical);const auto beforeFull=NmsdkTools::IdentifyModel(model.Get());
    AxoneThresholdCalibration calibration(physical,CalibrationConfig());auto synapse=receiver->GetComponentL<NPulseSynapseCommon>("Dendrite1_1.ExcSynapse1",true);
    ASSERT_TRUE(synapse);synapse->Resistance=43e6;EXPECT_THROW(calibration.Next(),std::invalid_argument);EXPECT_FALSE(calibration.Confirmed());
    const auto report=calibration.Report();EXPECT_EQ(report["state"],QJsonValue("InvalidObservation"));EXPECT_EQ(report["actual_presentations"].toInt(),0);
    Save("calibration-invalid.json",QJsonDocument(report).toJson());
    Save("calibration-invalid-edit.json",QJsonDocument(QJsonObject{{"kind","axone_calibration_foreign_edit"},{"schema_version",1},
        {"before",before},{"after",InspectAxoneNativeModel(physical)},{"before_full_identity",beforeFull},
        {"after_full_identity",NmsdkTools::IdentifyModel(model.Get())},{"resistance_before",86e6},{"resistance_after",synapse->Resistance.GetData()},
        {"presentations_after_edit",0},{"calibration_complete",calibration.Confirmed()}}).toJson());
}
TEST_F(AxoneCalibrationCheck, IntegratedComparatorIsNotReplacedByItsRawInput){
    auto old=receiver->GetComponentL<NPulseLTZoneCommon>("LTZone",true);ASSERT_TRUE(old);
    auto zone=dynamic_pointer_cast<NPulseLTZone>(storage->TakeObject("NPLTZone"));ASSERT_TRUE(zone);
    zone->SetEnvironment(environment);zone->SetGlobalTimeStep(2000);zone->Threshold=1.;zone->ThresholdOff=0.;
    zone->UseAveragePotential=old->UseAveragePotential.GetData();zone->NumChannelsInGroup=old->NumChannelsInGroup.GetData();
    zone->UseLTZIntegtation=true;zone->UseSpikeStabilizer=true;zone->TimeConstant=.00144;zone->PulseAmplitude=1.;zone->PulseLength=.001;
    zone->Init();zone->Reset();const std::string imageName="AxoneCalibrationIntegrated_Comparator";UEPtr<UContainer> image=zone;
    RegisterClassImage(storage,imageName,image);storage->ReturnObject(zone);receiver->LTZoneClassName=imageName;receiver->Build();
    // The enclosing model is already initialized. Its Init() is a no-op and
    // does not initialize this newly replaced child; initialize that child explicitly.
    auto integratedZone=receiver->GetComponentL<NPulseLTZone>("LTZone",true);ASSERT_TRUE(integratedZone);
    integratedZone->Init();model->Init();model->Reset();ASSERT_TRUE(integratedZone->IsInit());
    QJsonArray lifecycle;
    std::function<void(UEPtr<UContainer>)> recordLifecycle=[&](UEPtr<UContainer> node){
        lifecycle.append(QJsonObject{{"path",QString::fromStdString(node->GetLongName(model.Get()))},
            {"class",QString::fromStdString(node->GetCompClassName())},{"initialized",node->IsInit()},{"ready",node->IsReady()},
            {"frequency_hz",double(node->GetTimeStep())}});
        for(int index=0;index<node->GetNumComponents();++index)recordLifecycle(node->GetComponentByIndex(index));};
    recordLifecycle(model.Get());
    Save("integrated-lifecycle.json",QJsonDocument(QJsonObject{{"kind","axone_integrated_lifecycle_diagnostic"},{"schema_version",1},
        {"before_training",true},{"nodes",lifecycle}}).toJson());
    ASSERT_TRUE(receiver->GetComponentL<NPulseLTZone>("LTZone",true));Start(Configuration());const auto trained=Run();ASSERT_TRUE(trainer->IsTrained());
    Detach(trained,true);const auto calibration=Calibrate(CalibrationConfig());ASSERT_TRUE(calibration["calibration_complete"].toBool());
    EXPECT_EQ(calibration["actual_presentations"].toInt(),9);EXPECT_GT(largestInputDecisionDifference,1e-8);
    Save("integrated-calibration-check.json",QJsonDocument(QJsonObject{{"kind","axone_integrated_calibration_check"},{"schema_version",1},
        {"largest_raw_input_decision_difference",largestInputDecisionDifference},{"receiver_lt_class",QString::fromStdString(imageName)},
        {"time_constant_s",.00144},{"calibration_complete",true},{"separate_engineering_profile",true}}).toJson());
}
}

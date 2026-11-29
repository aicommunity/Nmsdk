#include <gtest/gtest.h>
#include "NNeuronAxoneTimeLearner.h"
#include "TimeLearner/NativeModelBuilder.h"
#include "TimeLearner/StorageProfiles.h"
#include "TimeLearner/ProbeEvidenceJson.h"
#include "TimeLearner/ModelIdentity.h"
#include "NPulseLTZone.h"
#include "NPulseSynapseCommon.h"
#include "../../../Rdk/Core/Engine/UClassImageRegistry.h"
#include "../Support/ConsoleLikeInit.h"
#include <QJsonArray>
#include <QJsonDocument>
#include <QDir>
#include <QFile>
#include <cstdlib>
#include <cmath>
#include <iomanip>
#include <locale>
#include <sstream>
#include <stdexcept>

namespace {
using namespace RDK;using namespace NMSDK;using namespace NMSDK::TimeLearner;
void Need(bool value,const char* reason){if(!value)throw std::runtime_error(reason);}
class AxoneManagedTrainingCheck:public ::testing::Test {
protected:
    UEPtr<UStorage> storage;UEPtr<UEnvironment> environment;UEPtr<UNet> model;
    UEPtr<NDatasetMatrix> dataset;UEPtr<NPulseGeneratorTransit> source;UEPtr<NPulseNeuron> receiver;
    UEPtr<NAxoneTreeChain> tree;UEPtr<NNeuronAxoneTimeLearner> trainer;ULongTime originalTime=0;
    std::ostringstream csv;unsigned artifact=0;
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
}

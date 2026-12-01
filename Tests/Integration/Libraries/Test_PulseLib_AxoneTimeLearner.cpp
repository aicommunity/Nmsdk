#include <gtest/gtest.h>
#include "NNeuronAxoneTimeLearner.h"
#include "NAxoneTreeChain.h"
#include "NAxoneDelay.h"
#include "NPulseLTZone.h"
#include "NPulseNeuron.h"
#include "NPulseMembrane.h"
#include "NPulseSynapseCommon.h"
#include "NPulseGenerator.h"
#include "NDatasetMatrix.h"
#include "TimeLearner/NativeModelBuilder.h"
#include "TimeLearner/AxoneDelayAuthority.h"
#include "TimeLearner/ModelIdentity.h"
#include "TimeLearner/StorageProfiles.h"
#include "../../../Rdk/Core/Engine/UClassImageRegistry.h"
#include "../Support/ConsoleLikeInit.h"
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
using namespace RDK;
using namespace NMSDK;
using namespace NMSDK::TimeLearner;
void Need(bool value,const char* reason){if(!value)throw std::runtime_error(reason);}
void Save(const std::string& name,const QByteArray& bytes){
    const auto output=std::getenv("TIMELEARNER_EXECUTION_OUTPUT");if(!output)return;
    const auto* info=::testing::UnitTest::GetInstance()->current_test_info();
    const auto folder=QDir(QString::fromLocal8Bit(output)).filePath("AxoneTimeLearner/"+QString::fromLatin1(info->name()));
    Need(QDir().mkpath(folder),"axon_trainer_output_directory");
    QFile file(QDir(folder).filePath(QString::fromStdString(name)));
    Need(file.open(QIODevice::WriteOnly|QIODevice::NewOnly),"axon_trainer_output_exists");
    Need(file.write(bytes)==bytes.size() && file.flush(),"axon_trainer_output_write");
}
class AxoneTimeLearner:public ::testing::Test {
protected:
    UEPtr<UEnvironment> environment;UEPtr<UStorage> storage;UEPtr<UNet> model;
    UEPtr<NPulseNeuron> neuron;UEPtr<NDatasetMatrix> dataset;UEPtr<NPulseGeneratorTransit> source;
    UEPtr<NAxoneTreeChain> tree;UEPtr<NNeuronAxoneTimeLearner> trainer;
    ULongTime originalTime=0;
    void SetUp()override{
        const auto& core=NmsdkTests::InitEngineForPulseLibTests();storage=core.storage;environment=core.environment;
        ASSERT_TRUE(storage);ASSERT_TRUE(environment);originalTime=environment->GetTime().GetTime();
        environment->DestroyModel();environment->SetUseIndTimeStepFlag(false);
        ASSERT_TRUE(environment->CreateModel("NModel"));model=dynamic_pointer_cast<UNet>(environment->GetModel());
        ASSERT_TRUE(model);model->SetGlobalTimeStep(2000);environment->GetTime().SetTime(0);
    }
    void TearDown()override{
        if(trainer)trainer->CancelSession("fixture_teardown");
        if(model)model->BreakLinks();if(environment){environment->DestroyModel();environment->GetTime().SetTime(originalTime);}
    }
    template<class T> UEPtr<T> Take(const char* image,const char* name){
        auto result=dynamic_pointer_cast<T>(storage->TakeObject(image));Need(bool(result),"axon_trainer_factory");
        result->Name=name;result->SetEnvironment(environment);result->SetGlobalTimeStep(2000);
        UEPtr<UContainer> base=result;Need(model->AddComponent(base)!=ForbiddenId,"axon_trainer_attach");return result;
    }
    void LinkTerminal(const std::string& port,const std::string& destination){
        // UNet aliases are descriptors, not ordinary FindProperty entries.
        // Resolve the stable port through the tree's public API before wiring.
        const auto path=tree->ResolvePortPath(port);const auto dot=path.rfind('.');
        Need(dot!=std::string::npos && model->CreateLink("Axon."+path.substr(0,dot),path.substr(dot+1),destination,"Input"),
             "axon_trainer_terminal_link");
    }
    void Physical(){
        const auto* info=::testing::UnitTest::GetInstance()->current_test_info();const std::string suffix=info->name();
        StorageProfileSpec profile;profile.name="AxonDiagnostic_"+suffix;profile.neuronBaseClass="NSPNeuronGen";
        profile.frequencyHz=2000;profile.initialThreshold=.0117;
        const auto images=RegisterStorageProfile(storage,environment,profile);
        NativeModelSpec specification;specification.frequencyHz=2000;specification.neuronClass=images.neuronClass;
        specification.inputs={{1,1,{}},{1,1,{}}};specification.initialIsi={.01,.08};
        specification.allocatedCableLengths={1,1};specification.editPolicy.maximumCableLength=1;
        const auto built=ConstructNativeLearnerModel(*model,specification);
        Need(built.status==NativeModelBuildStatus::Constructed,built.reason.c_str());
        neuron=model->GetComponentL<NPulseNeuron>("Neuron",true);dataset=model->GetComponentL<NDatasetMatrix>("DatasetMatrix",true);
        source=dataset->GetComponentL<NPulseGeneratorTransit>("Generator1",true);Need(neuron && dataset && source,"axon_trainer_physics");
        dataset->StateGeneration=1;dataset->TimeGeneration=1.;dataset->Delay=2.;dataset->LoopSamples=false;
        source->Amplitude=1.;source->PulseLength=.001;source->FrequencyDeviation=0.;
        source->UseTransitSignal=false;source->UsePatternOutput=false;
        auto prototype=dynamic_pointer_cast<NPulseLTZone>(storage->TakeObject("NPLTZone"));Need(bool(prototype),"axon_trainer_ltzone");
        prototype->SetEnvironment(environment);prototype->SetGlobalTimeStep(2000);
        prototype->Threshold=.02;prototype->ThresholdOff=0.;prototype->UseSpikeStabilizer=true;
        prototype->UseLTZIntegtation=true;prototype->TimeConstant=.00144;prototype->PulseAmplitude=1.;prototype->Init();prototype->Reset();
        const auto image="AxonDiagnosticStable_"+suffix;UEPtr<UContainer> base=prototype;
        RegisterClassImage(storage,image,base);storage->ReturnObject(prototype);
        tree=Take<NAxoneTreeChain>("NAxoneTreeChain","Axon");
        tree->Topology=R"({"schema_version":1,"sections":[{"id":"Stem","parent":"","attach_segment":0,"carrier":"NAxoneChain","segments":1},{"id":"First","parent":"Stem","attach_segment":1,"carrier":"NAxoneChainAndDelay","segments":3,"internode_delay_s":0.002},{"id":"Last","parent":"Stem","attach_segment":1,"carrier":"NAxoneChainAndDelay","segments":3,"internode_delay_s":0.002}],"ports":{"first":"First","last":"Last"},"output_port":"last"})";
        tree->Build();
        auto stem=tree->GetComponentL<NAxoneChain>("Stem",true);Need(bool(stem),"axon_trainer_stem");
        stem->LTZoneClassName=image;stem->Build();
        for(const auto& port:{"first","last"}){
            auto path=dynamic_pointer_cast<NAxoneChainAndDelay>(tree->GetPortComponent(port));Need(bool(path),"axon_trainer_terminal");
            path->LTZoneClassName=image;path->Build();
        }
        Need(model->CreateLink("DatasetMatrix.Generator1","Output","Axon","Input"),"axon_trainer_input_link");
        for(int i=0;i<2;++i){
            auto synapse=neuron->GetComponentL<NPulseSynapseCommon>("Dendrite"+std::to_string(i+1)+"_1.ExcSynapse1",true);
            Need(bool(synapse),"axon_trainer_synapse");
            source->Disconnect(synapse,"Output","Input",0);
            LinkTerminal(i?"last":"first","Neuron.Dendrite"+std::to_string(i+1)+"_1.ExcSynapse1");
        }
        trainer=Take<NNeuronAxoneTimeLearner>("NNeuronAxoneTimeLearner","Trainer");
        trainer->PathBindings=R"({"schema_version":1,"paths":[{"port":"first","membrane":"Dendrite1_1","internode":1},{"port":"last","membrane":"Dendrite2_1","internode":1}]})";
        Need(model->SetComponentPosition("DatasetMatrix",0) && model->SetComponentPosition("Axon",1) &&
             model->SetComponentPosition("Neuron",2) && model->SetComponentPosition("Trainer",3),"axon_trainer_scheduler_order");
        const auto marker=model->OperationFailureSequence();model->Init();model->Reset();
        Need(model->IsReady() && model->IsInit() && !model->HasOperationFailureSince(marker),"axon_trainer_initialization");
    }
    void ResetPhysical(){environment->GetTime().SetTime(0);model->Reset();}
    QJsonObject Presentation(unsigned index,bool verification=false){
        ResetPhysical();trainer->BeginPresentation({20,180},600,verification);
        Need(trainer->State.GetData()=="Observing","axon_trainer_presentation_not_started");
        const auto marker=model->OperationFailureSequence();
        for(unsigned tick=0;tick<=600;++tick){model->Calculate();
            Need(!model->HasOperationFailureSince(marker),"axon_trainer_calculate_failure");
            Need(trainer->State.GetData()=="Observing","axon_trainer_invalid_observation");environment->IncreaseModelTimeByStep();}
        const auto result=trainer->FinishPresentation();
        Save("presentation"+std::to_string(index)+".json",QJsonDocument(result).toJson());return result;
    }
    QJsonObject CapturePresentation(unsigned index,bool verification=false){
        std::ostringstream csv;csv.imbue(std::locale::classic());csv<<std::setprecision(17)<<"tick,time,source,first,last,soma1,soma2,lt_input\n";
        trainer->SetSampleSink([&](const AxoneLearnerSample& sample){
            Need(sample.terminalOutputs.size()==2 && sample.somaPotentials.size()==2,"axon_trainer_sample_dimension");
            csv<<sample.tick<<','<<sample.time<<','<<sample.source;
            for(double value:sample.terminalOutputs)csv<<','<<value;
            for(double value:sample.somaPotentials)csv<<','<<value;csv<<','<<sample.receiverDecisionPotential<<'\n';
        });
        try{const auto result=Presentation(index,verification);trainer->SetSampleSink({});
            Save("presentation"+std::to_string(index)+".csv",QByteArray::fromStdString(csv.str()));return result;}
        catch(...){Save("presentation"+std::to_string(index)+".partial.csv",QByteArray::fromStdString(csv.str()));
            Save("presentation"+std::to_string(index)+".failure.json",QJsonDocument(trainer->LastPresentation()).toJson());throw;}
    }
};

TEST_F(AxoneTimeLearner,FactoryHasNoPhysicalChildrenAndRejectsMissingBindings){
    trainer=Take<NNeuronAxoneTimeLearner>("NNeuronAxoneTimeLearner","Trainer");trainer->Init();
    EXPECT_EQ(trainer->GetNumComponents(),0);EXPECT_FALSE(trainer->IsTrained());
    EXPECT_THROW(trainer->BeginSession("missing"),std::invalid_argument);EXPECT_EQ(trainer->State.GetData(),"InvalidBinding");
}
TEST_F(AxoneTimeLearner,ManagedTerminalAlignmentRequiresFreshVerification){
    Physical();const auto sourceOwner=source->GetOwner();const auto treeOwner=tree->GetOwner();
    const auto sourceLife=source->ObserveLifecycle(),treeLife=tree->ObserveLifecycle(),receiverLife=neuron->ObserveLifecycle();
    const NmsdkTools::ModelBoundarySources terminals{{&tree->GetPortComponent("first")->Output,"axon_first"},{&tree->GetPortComponent("last")->Output,"axon_last"}};
    const auto receiverBefore=NmsdkTools::IdentifyModel(neuron,terminals);
    trainer->BeginSession("native_managed_terminal_diagnostic_v1");
    const auto initial=CapturePresentation(0);EXPECT_FALSE(initial["terminal_alignment_within_tolerance"].toBool());
    EXPECT_TRUE(trainer->CommitProposedDelays());EXPECT_FALSE(trainer->HasVerifiedTerminalAlignment());
    const auto aligned=CapturePresentation(1);ASSERT_TRUE(aligned["terminal_alignment_within_tolerance"].toBool());
    EXPECT_FALSE(trainer->HasVerifiedTerminalAlignment());EXPECT_FALSE(trainer->IsTrained());
    const auto verified=CapturePresentation(2,true);EXPECT_TRUE(verified["joint_verification"].toBool());
    EXPECT_TRUE(trainer->HasVerifiedTerminalAlignment());EXPECT_EQ(trainer->State.GetData(),"TerminalVerified");
    EXPECT_EQ(trainer->RequestedPresentations.GetData(),3);EXPECT_EQ(trainer->ActualPresentations.GetData(),3);
    EXPECT_EQ(trainer->CompletedObservations.GetData(),3);EXPECT_FALSE(trainer->IsTrained());
    EXPECT_EQ(trainer->GetNumComponents(),0);EXPECT_EQ(source->GetOwner(),sourceOwner);EXPECT_EQ(tree->GetOwner(),treeOwner);
    EXPECT_EQ(NmsdkTools::IdentifyModel(neuron,terminals),receiverBefore);
    EXPECT_DOUBLE_EQ(source->Amplitude.GetData(),1.);EXPECT_DOUBLE_EQ(source->PulseLength.GetData(),.001);
    auto delay=tree->GetComponentL<NAxoneDelay>("First.Delay1",true);ASSERT_TRUE(delay);
    delay->DelayTime=delay->DelayTime.GetData()+.001;delay->Build();
    EXPECT_FALSE(trainer->HasVerifiedTerminalAlignment());model->Calculate();
    EXPECT_FALSE(trainer->TerminalAlignmentVerified.GetData());EXPECT_EQ(trainer->State.GetData(),"InvalidObservation");
    Save("verification-invalidation.json",QJsonDocument(trainer->LastPresentation()).toJson());
    model->DelComponent("Trainer",true);trainer=0;
    ASSERT_TRUE(sourceLife.IsAlive());ASSERT_TRUE(treeLife.IsAlive());ASSERT_TRUE(receiverLife.IsAlive());
    EXPECT_EQ(model->GetComponentL<NPulseGeneratorTransit>("DatasetMatrix.Generator1",true),source);
    EXPECT_EQ(model->GetComponentL<NAxoneTreeChain>("Axon",true),tree);EXPECT_EQ(model->GetComponentL<NPulseNeuron>("Neuron",true),neuron);
    auto reused=Take<NNeuronAxoneTimeLearner>("NNeuronAxoneTimeLearner","ReusedTrainer");
    EXPECT_EQ(reused->GetNumComponents(),0);EXPECT_FALSE(reused->HasVerifiedTerminalAlignment());
    EXPECT_TRUE(reused->LastPresentation().isEmpty());EXPECT_EQ(reused->RequestedPresentations.GetData(),0);
}
TEST_F(AxoneTimeLearner,RejectsForeignTerminalConsumer){
    Physical();auto listener=Take<NAxoneDelay>("NAxoneDelay","OtherReceiver");listener->Init();
    LinkTerminal("first","OtherReceiver");
    EXPECT_THROW(trainer->BeginSession("foreign_consumer"),std::invalid_argument);
    EXPECT_EQ(trainer->State.GetData(),"InvalidBinding");EXPECT_FALSE(trainer->IsTrained());
    listener->BreakLinks();model->DelComponent("OtherReceiver",true);listener=0;
    auto primary=Take<NAxoneDelay>("NAxoneDelay","PrimaryOutputReceiver");primary->Init();
    Need(model->CreateLink("Axon","Output","PrimaryOutputReceiver","Input"),"axon_trainer_primary_output_listener");
    EXPECT_THROW(trainer->BeginSession("foreign_primary_consumer"),std::invalid_argument);
    EXPECT_EQ(trainer->State.GetData(),"InvalidBinding");
}
TEST_F(AxoneTimeLearner,TerminalDelayLeaseIsExclusiveAndReleasedByCancellation){
    Physical();auto second=Take<NNeuronAxoneTimeLearner>("NNeuronAxoneTimeLearner","SecondTrainer");
    second->PathBindings=trainer->PathBindings.GetData();second->Init();trainer->BeginSession("first_owner");
    EXPECT_THROW(second->BeginSession("conflicting_owner"),std::invalid_argument);
    trainer->CancelSession("handoff_private_terminal");EXPECT_NO_THROW(second->BeginSession("second_owner"));
    second->CancelSession("test_complete");EXPECT_EQ(tree->GetOwner(),model);EXPECT_EQ(neuron->GetOwner(),model);
}
TEST_F(AxoneTimeLearner,SharedAuthorityAndTrainerUseTheSameRegistry){
    Physical();auto coordinator=Take<NNeuronAxoneTimeLearner>("NNeuronAxoneTimeLearner","Coordinator");coordinator->Init();
    auto first=tree->GetComponentL<NAxoneDelay>("First.Delay1",true);ASSERT_TRUE(first);
    AxoneDelayAuthority common(coordinator.Get());trainer->BeginSession("private_first");
    EXPECT_FALSE(common.TryAcquire({first}));EXPECT_EQ(common.Size(),0u);
    trainer->CancelSession("explicit_handoff");ASSERT_TRUE(common.TryAcquire({first}));
    EXPECT_THROW(trainer->BeginSession("common_is_busy"),std::invalid_argument);
    EXPECT_TRUE(common.IsCurrent());common.Release();
    EXPECT_NO_THROW(trainer->BeginSession("private_again"));trainer->CancelSession("complete");
    Save("authority.json",QJsonDocument(QJsonObject{{"kind","axone_shared_delay_authority_check"},
        {"private_blocks_common",true},{"common_blocks_private",true},{"training_performed",false}}).toJson());
}
TEST_F(AxoneTimeLearner,SharedAuthorityAcquiresAllOrNone){
    Physical();auto first=tree->GetComponentL<NAxoneDelay>("First.Delay1",true);
    auto last=tree->GetComponentL<NAxoneDelay>("Last.Delay1",true);ASSERT_TRUE(first);ASSERT_TRUE(last);
    auto other=Take<NNeuronAxoneTimeLearner>("NNeuronAxoneTimeLearner","Coordinator");other->Init();
    auto third=Take<NNeuronAxoneTimeLearner>("NNeuronAxoneTimeLearner","ThirdCoordinator");third->Init();
    AxoneDelayAuthority occupied(trainer.Get()),candidate(other.Get()),witness(third.Get());
    ASSERT_TRUE(occupied.TryAcquire({first}));EXPECT_FALSE(candidate.TryAcquire({last,first}));
    EXPECT_EQ(candidate.Size(),0u);EXPECT_TRUE(occupied.IsCurrent());ASSERT_TRUE(witness.TryAcquire({last}));
    Save("authority.json",QJsonDocument(QJsonObject{{"kind","axone_shared_delay_authority_check"},
        {"failed_batch_claimed_nothing",true},{"previous_owner_unchanged",true},{"training_performed",false}}).toJson());
}
TEST_F(AxoneTimeLearner,SharedAuthorityTokensCannotAliasThroughTheSameOwner){
    Physical();auto first=tree->GetComponentL<NAxoneDelay>("First.Delay1",true);ASSERT_TRUE(first);
    AxoneDelayAuthority a(trainer.Get()),b(trainer.Get());ASSERT_TRUE(a.TryAcquire({first}));
    EXPECT_FALSE(b.TryAcquire({first}));b.Release();EXPECT_TRUE(a.Owns(first.Get()));
    a.Release();ASSERT_TRUE(b.TryAcquire({first}));a.Release();EXPECT_TRUE(b.IsCurrent());
    Save("authority.json",QJsonDocument(QJsonObject{{"kind","axone_shared_delay_authority_check"},
        {"same_owner_distinct_tokens_exclusive",true},{"unrelated_release_preserves_claim",true},{"training_performed",false}}).toJson());
}
TEST_F(AxoneTimeLearner,SharedAuthorityResetAndIdenticalReacquisitionPreserveTheClaim){
    Physical();auto first=tree->GetComponentL<NAxoneDelay>("First.Delay1",true);
    auto last=tree->GetComponentL<NAxoneDelay>("Last.Delay1",true);ASSERT_TRUE(first);ASSERT_TRUE(last);
    AxoneDelayAuthority authority(trainer.Get());ASSERT_TRUE(authority.TryAcquire({first,last}));ResetPhysical();
    EXPECT_TRUE(authority.IsCurrent());EXPECT_TRUE(authority.TryAcquire({last,first}));EXPECT_EQ(authority.Size(),2u);
    EXPECT_FALSE(authority.TryAcquire({first}));EXPECT_EQ(authority.Size(),2u);EXPECT_TRUE(authority.Owns(last.Get()));
    Save("authority.json",QJsonDocument(QJsonObject{{"kind","axone_shared_delay_authority_check"},
        {"reset_preserves_claim",true},{"same_scope_idempotent",true},{"scope_change_requires_release",true},{"training_performed",false}}).toJson());
}
TEST_F(AxoneTimeLearner,SharedAuthorityStaleDelayCannotEraseItsNewOwner){
    Physical();auto first=tree->GetComponentL<NAxoneDelay>("First.Delay1",true);ASSERT_TRUE(first);
    auto other=Take<NNeuronAxoneTimeLearner>("NNeuronAxoneTimeLearner","Coordinator");other->Init();
    auto third=Take<NNeuronAxoneTimeLearner>("NNeuronAxoneTimeLearner","ThirdCoordinator");third->Init();
    AxoneDelayAuthority old(trainer.Get()),fresh(other.Get()),witness(third.Get());ASSERT_TRUE(old.TryAcquire({first}));
    const auto value=first->DelayTime.GetData();first->UnInit();first->Init();EXPECT_FALSE(old.IsCurrent());
    ASSERT_TRUE(fresh.TryAcquire({first}));old.Release();EXPECT_TRUE(fresh.IsCurrent());EXPECT_FALSE(witness.TryAcquire({first}));
    EXPECT_EQ(first->DelayTime.GetData(),value);
    Save("authority.json",QJsonDocument(QJsonObject{{"kind","axone_shared_delay_authority_check"},
        {"identical_delay_reinit_revokes_old_claim",true},{"stale_release_preserves_new_owner",true},{"training_performed",false}}).toJson());
}
TEST_F(AxoneTimeLearner,SharedAuthorityStaleOwnerRequiresAFreshToken){
    Physical();auto first=tree->GetComponentL<NAxoneDelay>("First.Delay1",true);ASSERT_TRUE(first);
    auto coordinator=Take<NNeuronAxoneTimeLearner>("NNeuronAxoneTimeLearner","Coordinator");coordinator->Init();
    AxoneDelayAuthority old(coordinator.Get());ASSERT_TRUE(old.TryAcquire({first}));coordinator->UnInit();coordinator->Init();
    EXPECT_FALSE(old.IsCurrent());EXPECT_FALSE(old.TryAcquire({first}));
    AxoneDelayAuthority fresh(coordinator.Get());ASSERT_TRUE(fresh.TryAcquire({first}));old.Release();EXPECT_TRUE(fresh.IsCurrent());
    Save("authority.json",QJsonDocument(QJsonObject{{"kind","axone_shared_delay_authority_check"},
        {"owner_reinit_revokes_old_claim",true},{"fresh_owner_identity_required",true},{"training_performed",false}}).toJson());
}
TEST_F(AxoneTimeLearner,SharedAuthorityRejectsMalformedScopesWithoutChangingItsCurrentClaim){
    Physical();auto first=tree->GetComponentL<NAxoneDelay>("First.Delay1",true);ASSERT_TRUE(first);
    AxoneDelayAuthority authority(trainer.Get());ASSERT_TRUE(authority.TryAcquire({first}));
    EXPECT_THROW(authority.TryAcquire({}),std::invalid_argument);
    EXPECT_THROW(authority.TryAcquire({first,first}),std::invalid_argument);
    EXPECT_THROW(authority.TryAcquire({UEPtr<NAxoneDelay>()}),std::invalid_argument);
    EXPECT_TRUE(authority.IsCurrent());EXPECT_EQ(authority.Size(),1u);
    Save("authority.json",QJsonDocument(QJsonObject{{"kind","axone_shared_delay_authority_check"},
        {"malformed_scope_preserves_existing_claim",true},{"training_performed",false}}).toJson());
}
TEST_F(AxoneTimeLearner,SharedAuthorityLifetimeLeavesPhysicsAndClockUnchanged){
    Physical();auto first=tree->GetComponentL<NAxoneDelay>("First.Delay1",true);ASSERT_TRUE(first);
    const auto identity=NmsdkTools::IdentifyModel(model.Get());const auto clock=environment->GetTime().GetTime();
    {AxoneDelayAuthority authority(trainer.Get());ASSERT_TRUE(authority.TryAcquire({first}));EXPECT_TRUE(authority.IsCurrent());}
    AxoneDelayAuthority after(trainer.Get());EXPECT_TRUE(after.TryAcquire({first}));after.Release();
    EXPECT_EQ(NmsdkTools::IdentifyModel(model.Get()),identity);EXPECT_EQ(environment->GetTime().GetTime(),clock);
    EXPECT_EQ(tree->GetOwner(),model);EXPECT_EQ(neuron->GetOwner(),model);EXPECT_EQ(first,tree->GetComponentL<NAxoneDelay>("First.Delay1",true));
    Save("authority.json",QJsonDocument(QJsonObject{{"kind","axone_shared_delay_authority_check"},
        {"physical_identity_before",identity},{"physical_identity_after",NmsdkTools::IdentifyModel(model.Get())},
        {"clock_unchanged",true},{"destructor_releases_permission_only",true},{"training_performed",false}}).toJson());
}
TEST_F(AxoneTimeLearner,RequiresExternalResetAndRejectsResetInsideObservation){
    Physical();trainer->BeginSession("reset_contract");
    EXPECT_THROW(trainer->BeginPresentation({20,180},600),std::invalid_argument);
    ResetPhysical();trainer->BeginPresentation({20,180},600);model->Calculate();model->Reset();
    EXPECT_EQ(trainer->State.GetData(),"InvalidObservation");EXPECT_FALSE(trainer->HasVerifiedTerminalAlignment());
    trainer->BeginSession("driver_reset_contract");ResetPhysical();trainer->BeginPresentation({20,180},600);
    dataset->Reset();model->Calculate();EXPECT_EQ(trainer->State.GetData(),"InvalidObservation");
}
TEST_F(AxoneTimeLearner,RejectsSourceProfileMutationDuringObservation){
    Physical();trainer->BeginSession("source_profile");ResetPhysical();trainer->BeginPresentation({20,180},600);
    source->PulseLength=.002;model->Calculate();
    EXPECT_EQ(trainer->State.GetData(),"InvalidObservation");EXPECT_FALSE(trainer->IsTrained());
    EXPECT_NE(trainer->FailureReason.GetData().find("source_profile_changed"),std::string::npos);
}
TEST_F(AxoneTimeLearner,DelayUnInitCannotPreserveAuthorityThroughIdenticalReadback){
    Physical();trainer->BeginSession("delay_identity");
    const NmsdkTools::ModelBoundarySources boundary{{&source->Output,"source"}};
    const auto before=NmsdkTools::IdentifyModel(tree,boundary);
    auto delay=tree->GetComponentL<NAxoneDelay>("First.Delay1",true);ASSERT_TRUE(delay);
    const auto original=delay->ObserveIdentity();delay->UnInit();delay->Init();delay->Reset();
    EXPECT_TRUE(original.IsAlive());EXPECT_FALSE(original.IsCurrent());
    ASSERT_EQ(NmsdkTools::IdentifyModel(tree,boundary),before);
    ResetPhysical();EXPECT_THROW(trainer->BeginPresentation({20,180},600),std::invalid_argument);
    EXPECT_EQ(trainer->ActualPresentations.GetData(),0);
    trainer->CancelSession("explicit_rebind_required");
    EXPECT_NO_THROW(trainer->BeginSession("new_delay_identity"));
    ResetPhysical();EXPECT_NO_THROW(trainer->BeginPresentation({20,180},600));
}
TEST_F(AxoneTimeLearner,SourceOwnerRoundTripCannotRestoreAnOldBinding){
    Physical();trainer->BeginSession("source_identity");const auto original=source->ObserveIdentity();
    const auto before=NmsdkTools::IdentifyModel(tree,{{&source->Output,"source"}});
    source->SetOwner(0);source->SetOwner(dataset.Get());
    ASSERT_FALSE(original.IsCurrent());ASSERT_TRUE(original.IsAlive());
    ASSERT_EQ(NmsdkTools::IdentifyModel(tree,{{&source->Output,"source"}}),before);
    ResetPhysical();EXPECT_THROW(trainer->BeginPresentation({20,180},600),std::invalid_argument);
    EXPECT_EQ(trainer->ActualPresentations.GetData(),0);
}
TEST_F(AxoneTimeLearner,ReceivingSynapseOwnerRoundTripRequiresRebinding){
    Physical();trainer->BeginSession("receiving_identity");
    auto membrane=neuron->GetComponentL<NPulseMembrane>("Dendrite1_1",true);ASSERT_TRUE(membrane);
    auto synapse=membrane->GetComponentL<NPulseSynapseCommon>("ExcSynapse1",true);ASSERT_TRUE(synapse);
    const auto original=synapse->ObserveIdentity();synapse->SetOwner(0);synapse->SetOwner(membrane.Get());
    ASSERT_FALSE(original.IsCurrent());ResetPhysical();
    EXPECT_THROW(trainer->BeginPresentation({20,180},600),std::invalid_argument);
    EXPECT_EQ(trainer->ActualPresentations.GetData(),0);
}
TEST_F(AxoneTimeLearner,NativeDetachAndReattachRevokesDelayBinding){
    Physical();trainer->BeginSession("native_delay_detach");
    auto chain=dynamic_pointer_cast<NAxoneChainAndDelay>(tree->GetPortComponent("first"));ASSERT_TRUE(chain);
    auto delay=chain->GetComponentL<NAxoneDelay>("Delay1",true);ASSERT_TRUE(delay);
    const auto original=delay->ObserveIdentity();const auto name=delay->GetName();
    std::vector<NameT> order;chain->GetComponentsList(order);
    chain->DelComponent(name,false);ASSERT_FALSE(original.IsCurrent());
    UEPtr<UContainer> base=delay.Get();ASSERT_NE(chain->AddComponent(base),ForbiddenId);
    for(std::size_t i=0;i<order.size();++i)ASSERT_TRUE(chain->SetComponentPosition(order[i],int(i)));
    ASSERT_EQ(chain->GetComponentL<NAxoneDelay>(name,true),delay);
    model->Init();ResetPhysical();
    EXPECT_THROW(trainer->BeginPresentation({20,180},600),std::invalid_argument);
}
TEST_F(AxoneTimeLearner,ResetPreservesLeaseButUnInitAllowsExplicitNewController){
    Physical();auto second=Take<NNeuronAxoneTimeLearner>("NNeuronAxoneTimeLearner","SecondTrainer");
    auto third=Take<NNeuronAxoneTimeLearner>("NNeuronAxoneTimeLearner","ThirdTrainer");
    second->PathBindings=trainer->PathBindings.GetData();third->PathBindings=trainer->PathBindings.GetData();
    second->Init();third->Init();trainer->BeginSession("old_owner");ResetPhysical();
    EXPECT_THROW(second->BeginSession("reset_keeps_lease"),std::invalid_argument);
    auto delay=tree->GetComponentL<NAxoneDelay>("First.Delay1",true);ASSERT_TRUE(delay);
    delay->UnInit();delay->Init();
    // Both private delays belong to the session; revoke the second as well.
    auto last=tree->GetComponentL<NAxoneDelay>("Last.Delay1",true);ASSERT_TRUE(last);last->UnInit();last->Init();
    EXPECT_NO_THROW(second->BeginSession("new_owner_after_uninit"));
    trainer->CancelSession("stale_release_must_not_erase_new_owner");
    EXPECT_THROW(third->BeginSession("new_owner_still_exclusive"),std::invalid_argument);
    second->CancelSession("explicit_handoff");EXPECT_NO_THROW(third->BeginSession("third_owner"));
    third->CancelSession("test_complete");
}
TEST_F(AxoneTimeLearner,PresentationBudgetTerminatesBeforeAnotherPhysicalRun){
    Physical();trainer->MaximumPresentations=1;trainer->BeginSession("finite_budget");
    CapturePresentation(0);trainer->CommitProposedDelays();ResetPhysical();trainer->BeginPresentation({20,180},600);
    EXPECT_EQ(trainer->State.GetData(),"BudgetExhausted");EXPECT_EQ(trainer->RequestedPresentations.GetData(),1);
    EXPECT_EQ(trainer->ActualPresentations.GetData(),1);EXPECT_FALSE(trainer->IsTrained());
}
TEST_F(AxoneTimeLearner,RejectsUnsupportedVersionAndSubTickDelayLimit){
    Physical();trainer->ControllerVersion=99;EXPECT_THROW(trainer->BeginSession("unknown_version"),std::invalid_argument);
    trainer->ControllerVersion=1;trainer->MaximumInternodeDelay=.0001;
    EXPECT_THROW(trainer->BeginSession("sub_tick_limit"),std::invalid_argument);
}
}

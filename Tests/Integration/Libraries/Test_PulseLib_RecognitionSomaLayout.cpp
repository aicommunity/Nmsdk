#include <gtest/gtest.h>
#include "TimeLearner/NativeModelBuilder.h"
#include "TimeLearner/StorageProfiles.h"
#include "TimeLearner/NativeRecognitionTrial.h"
#include "TimeLearner/ModelIdentity.h"
#include "../Support/ConsoleLikeInit.h"
#include "../Support/AxoneStudyArtifacts.h"
#include <QJsonArray>
#include <utility>

namespace {
using namespace RDK;using namespace NMSDK;using namespace NMSDK::TimeLearner;
class RecognitionSomaLayoutCheck:public ::testing::Test {
protected:
    UEPtr<UStorage> storage;UEPtr<UEnvironment> env;UEPtr<UNet> model;
    UEPtr<NPulseNeuron> neuron;UEPtr<NDatasetMatrix> dataset;UEPtr<NPulseGeneratorTransit> source;
    NativeProbeBindings bindings;NativeRecognitionTrialRequest request;ULongTime oldTime=0;
    void SetUp()override{
        const auto& core=NmsdkTests::InitEngineForPulseLibTests();storage=core.storage;env=core.environment;
        ASSERT_TRUE(storage);ASSERT_TRUE(env);oldTime=env->GetTime().GetTime();env->DestroyModel();env->SetUseIndTimeStepFlag(false);
        ASSERT_TRUE(env->CreateModel("NModel"));model=dynamic_pointer_cast<UNet>(env->GetModel());ASSERT_TRUE(model);
        model->SetGlobalTimeStep(20000);env->GetTime().SetTime(0);
        StorageProfileSpec profile;profile.name="RecognitionSomaLayout";profile.neuronBaseClass="NSPNeuronGen";
        profile.frequencyHz=20000;profile.initialThreshold=1.;const auto images=RegisterStorageProfile(storage,env,profile);
        NativeModelSpec spec;spec.frequencyHz=20000;spec.neuronClass=images.neuronClass;
        spec.inputs.assign(4,NativeInitialInput{1,1,86e6});spec.initialIsi={.01,.08,.16,.24};
        spec.allocatedCableLengths.assign(4,1);spec.editPolicy.maximumCableLength=1;
        const auto built=ConstructNativeLearnerModel(*model,spec);ASSERT_EQ(built.status,NativeModelBuildStatus::Constructed)<<built.reason;
        neuron=model->GetComponentL<NPulseNeuron>("Neuron",true);dataset=model->GetComponentL<NDatasetMatrix>("DatasetMatrix",true);
        ASSERT_TRUE(neuron);ASSERT_TRUE(dataset);source=dataset->GetComponentL<NPulseGeneratorTransit>("Generator1",true);ASSERT_TRUE(source);
        request.pattern.Assign(1,1,.01);dataset->MaxSpikesPerFeature=1;dataset->MatrixData=request.pattern;dataset->Build();
        ASSERT_EQ(dataset->GetComponentL<NPulseGeneratorTransit>("Generator1",true),source);
        dataset->StateGeneration=2;dataset->Delay=2.;dataset->LoopSamples=false;dataset->AdvanceSampleAfterBurst=false;
        source->Amplitude=1.;source->PulseLength=.001;source->FrequencyDeviation=0.;source->UseTransitSignal=false;source->UsePatternOutput=false;
        model->Init();model->Reset();ASSERT_TRUE(model->IsReady());ASSERT_TRUE(model->IsInit());
        bindings.owner=model.Get();bindings.neuron=neuron;bindings.dataset=dataset;bindings.inputCount=1;
        for(int i=1;i<=4;++i){auto soma=neuron->GetComponentL<NPulseMembrane>("Soma"+std::to_string(i),true);ASSERT_TRUE(soma);bindings.somas.push_back(soma);}
        const auto* info=::testing::UnitTest::GetInstance()->current_test_info();request.runId="recognition-soma-layout";request.trialId=info->name();
        request.sampleId="single";request.label="target";request.patternHash=NmsdkTools::CanonicalModelDataSha256(QJsonArray{.01}).toStdString();
        request.duration=.1;request.maximumSamples=2001;request.recordThresholdPotential=true;
        request.somaLayout=RecognitionSomaLayout::FullPhysicalReceiver;
    }
    void TearDown()override{if(model)model->BreakLinks();if(env){env->DestroyModel();env->GetTime().SetTime(oldTime);}}
    void Reject(const std::string& reason){
        const NmsdkTools::ModelBoundarySources ports{{&source->Output,"burst"}};
        const auto before=NmsdkTools::IdentifyModel(model.Get());const auto clock=env->GetTime().GetTime();
        NmsdkTools::ModelRevisionObserver observer;NativeRecognitionTrialExecutor executor;executor.Queue(request);unsigned prepared=0;
        executor.BeforeChildren(bindings,0.,[&](const auto&){++prepared;},
            [&](bool full){return observer.Read(neuron.Get(),ports,full).toStdString();});
        auto result=executor.TakeResult();ASSERT_TRUE(result);EXPECT_EQ(result->reason,reason);EXPECT_FALSE(result->armed);
        EXPECT_FALSE(result->complete);EXPECT_FALSE(result->valid);EXPECT_TRUE(result->samples.empty());EXPECT_EQ(prepared,0u);
        EXPECT_EQ(env->GetTime().GetTime(),clock);EXPECT_EQ(NmsdkTools::IdentifyModel(model.Get()),before);
        NmsdkTests::AxoneStudyArtifacts files("RecognitionSomaLayout/"+request.trialId);
        files.Json("observation.json",NativeRecognitionTrialJson(*result));
        files.Finish(QJsonObject{{"kind","recognition_soma_layout_rejection"},{"complete",true},
            {"reason",QString::fromStdString(reason)},{"native_calculate_calls",0},{"presentation_edits",int(prepared)},
            {"model_unchanged",NmsdkTools::IdentifyModel(model.Get())==before},{"clock_unchanged",env->GetTime().GetTime()==clock}});
    }
    void RejectBindingDrift(bool changeCount){
        const NmsdkTools::ModelBoundarySources ports{{&source->Output,"burst"}};
        const auto before=NmsdkTools::IdentifyModel(model.Get());const auto clock=env->GetTime().GetTime();
        NmsdkTools::ModelRevisionObserver observer;NativeRecognitionTrialExecutor executor;executor.Queue(request);unsigned prepared=0;
        const auto prepare=[&](const auto&){++prepared;};
        const auto revision=[&](bool full){return observer.Read(neuron.Get(),ports,full).toStdString();};
        executor.BeforeChildren(bindings,0.,prepare,revision);ASSERT_TRUE(executor.Busy());ASSERT_FALSE(executor.HasResult());
        if(changeCount)bindings.inputCount=2;else bindings.branch=true;
        executor.BeforeChildren(bindings,0.,prepare,revision);auto result=executor.TakeResult();ASSERT_TRUE(result);
        EXPECT_TRUE(result->armed);EXPECT_FALSE(result->complete);EXPECT_FALSE(result->valid);EXPECT_TRUE(result->samples.empty());
        EXPECT_EQ(result->reason,"recognition_trial_graph_or_lifecycle_changed");EXPECT_EQ(prepared,1u);
        EXPECT_EQ(env->GetTime().GetTime(),clock);EXPECT_EQ(NmsdkTools::IdentifyModel(model.Get()),before);
        NmsdkTests::AxoneStudyArtifacts files("RecognitionSomaLayout/"+request.trialId);
        files.Json("observation.json",NativeRecognitionTrialJson(*result));
        files.Finish(QJsonObject{{"kind","recognition_soma_layout_binding_drift"},{"complete",true},
            {"reason","recognition_trial_graph_or_lifecycle_changed"},{"native_calculate_calls",0},{"presentation_edits",int(prepared)},
            {"model_unchanged",NmsdkTools::IdentifyModel(model.Get())==before},{"clock_unchanged",env->GetTime().GetTime()==clock}});
    }
};
TEST_F(RecognitionSomaLayoutCheck,RejectsMissingReceivingChannel){bindings.somas.pop_back();Reject("recognition_full_receiver_soma_count");}
TEST_F(RecognitionSomaLayoutCheck,RejectsDuplicateReceivingChannel){bindings.somas[3]=bindings.somas[0];Reject("recognition_full_receiver_soma_binding");}
TEST_F(RecognitionSomaLayoutCheck,RejectsReorderedReceivingChannels){std::swap(bindings.somas[0],bindings.somas[1]);Reject("recognition_full_receiver_soma_binding");}
TEST_F(RecognitionSomaLayoutCheck,RejectsForeignMembrane){
    auto foreign=dynamic_pointer_cast<NPulseMembrane>(storage->TakeObject("NPMembraneBio"));ASSERT_TRUE(foreign);
    bindings.somas[0]=foreign;Reject("recognition_full_receiver_soma_binding");
}
TEST_F(RecognitionSomaLayoutCheck,KeepsExistingLearnerTopologyContract){
    request.somaLayout=RecognitionSomaLayout::LearnerTopology;Reject("missing_recognition_somas");
}
TEST_F(RecognitionSomaLayoutCheck,RejectsUnknownLayoutBeforeTakingControl){
    request.somaLayout=static_cast<RecognitionSomaLayout>(-1);NativeRecognitionTrialExecutor executor;
    const auto before=NmsdkTools::IdentifyModel(model.Get());const auto clock=env->GetTime().GetTime();
    try{executor.Queue(request);FAIL()<<"Unknown layout was accepted";}
    catch(const std::runtime_error& error){EXPECT_STREQ(error.what(),"invalid_recognition_soma_layout");}
    EXPECT_FALSE(executor.Busy());EXPECT_FALSE(executor.HasResult());
    EXPECT_EQ(NmsdkTools::IdentifyModel(model.Get()),before);EXPECT_EQ(env->GetTime().GetTime(),clock);
    NmsdkTests::AxoneStudyArtifacts files("RecognitionSomaLayout/"+request.trialId);
    files.Finish(QJsonObject{{"kind","recognition_soma_layout_rejection"},{"complete",true},
        {"reason","invalid_recognition_soma_layout"},{"native_calculate_calls",0},{"presentation_edits",0},
        {"model_unchanged",NmsdkTools::IdentifyModel(model.Get())==before},{"clock_unchanged",env->GetTime().GetTime()==clock}});
}
TEST_F(RecognitionSomaLayoutCheck,RejectsInputCountDriftBeforeNextCalculation){RejectBindingDrift(true);}
TEST_F(RecognitionSomaLayoutCheck,RejectsTopologyDriftBeforeNextCalculation){RejectBindingDrift(false);}
}

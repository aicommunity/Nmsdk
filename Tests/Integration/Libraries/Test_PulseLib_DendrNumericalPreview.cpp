#include <gtest/gtest.h>
#include "TimeLearner/NativeModelBuilder.h"
#include "TimeLearner/StorageProfiles.h"
#include "TimeLearner/ModelIdentity.h"
#include "../Support/ConsoleLikeInit.h"
#include <QJsonObject>
#include <stdexcept>

namespace {
using namespace RDK;
using namespace NMSDK;
using namespace NMSDK::TimeLearner;
struct NumericalFixture {
    UEPtr<UStorage> storage;
    UEPtr<UEnvironment> environment;
    UEPtr<UNet> model;
    ULongTime oldTime;
    NumericalFixture() {
        const auto& core=NmsdkTests::InitEngineForPulseLibTests();storage=core.storage;environment=core.environment;
        oldTime=environment->GetTime().GetTime();environment->DestroyModel();environment->SetUseIndTimeStepFlag(false);
        environment->GetTime().SetTime(0);
        if(!environment->CreateModel("NModel"))throw std::runtime_error("numerical_fixture_model_unavailable");
        model=dynamic_pointer_cast<UNet>(environment->GetModel());model->SetGlobalTimeStep(2000);
    }
    ~NumericalFixture(){if(model)model->BreakLinks();environment->DestroyModel();environment->GetTime().SetTime(oldTime);}
    NativeModelSpec Specification(bool branch,double capacity,const std::string& suffix) {
        StorageProfileSpec profile;profile.name="DendrNumericalPreview_"+suffix;
        profile.neuronBaseClass="NSPNeuronGen";profile.frequencyHz=2000;profile.initialThreshold=1.;
        profile.body.feedbackGain=2.;profile.body.excChannel.capacity=profile.body.inhChannel.capacity=capacity;
        const auto images=RegisterStorageProfile(storage,environment,profile);
        NativeModelSpec s;s.branch=branch;s.frequencyHz=2000;s.neuronClass=images.neuronClass;
        s.normalization=Normalization::TipResistance;s.editPolicy.normalization=s.normalization;
        s.editPolicy.maximumCableLength=4;s.inputs={{1,1,86e6},{1,1,86e6}};s.initialIsi={.01,.08};
        s.allocatedCableLengths.assign(branch?1:2,1);return s;
    }
    StimulusProfile Source() const{return {"NPulseGeneratorTransit",1.,.001,2000.,0.,false,false};}
};
void StrictPreview(bool branch) {
    for(bool unsafe:{false,true}) {
        NumericalFixture f;const auto s=f.Specification(branch,unsafe?25e-12:1e-9,
            std::string(branch?"Branch":"Classic")+(unsafe?"Unsafe":"Safe"));
        const auto preview=PreviewNativeLearnerNumerics(*f.model,s,f.Source());
        ASSERT_TRUE(preview.complete)<<preview.reason;ASSERT_TRUE(preview.ownerUnchanged);
        EXPECT_EQ(preview.integration.valid,!unsafe);
        EXPECT_EQ(preview.reason,unsafe?"channel_step_not_certified_strictly_stable":"");
        EXPECT_EQ(preview.identity["valid"],QJsonValue(true));EXPECT_EQ(preview.parameters.size(),2u);
        EXPECT_EQ(preview.stimulusProfile,f.Source());EXPECT_EQ(f.environment->GetTime().GetTime(),ULongTime(0));
        EXPECT_FALSE(f.model->GetComponent("Neuron",true));EXPECT_FALSE(f.model->GetComponent("DatasetMatrix",true));
        const auto built=ConstructNativeLearnerModel(*f.model,s);
        if(unsafe) {
            EXPECT_EQ(built.status,NativeModelBuildStatus::Rejected);EXPECT_FALSE(built.modelMayHaveChanged);
            EXPECT_EQ(built.reason,"channel_step_not_certified_strictly_stable");
            EXPECT_FALSE(f.model->GetComponent("Neuron",true));EXPECT_FALSE(f.model->GetComponent("DatasetMatrix",true));
            const auto repeated=PreviewNativeLearnerNumerics(*f.model,s,f.Source());
            ASSERT_TRUE(repeated.complete)<<repeated.reason;EXPECT_TRUE(repeated.ownerUnchanged);
            EXPECT_EQ(repeated.identity,preview.identity);
        } else EXPECT_EQ(built.status,NativeModelBuildStatus::Constructed)<<built.reason;
        EXPECT_EQ(f.environment->GetTime().GetTime(),ULongTime(0));
    }
}
void OccupiedPreview(bool branch) {
    NumericalFixture f;const auto s=f.Specification(branch,1e-9,branch?"BranchOccupied":"ClassicOccupied");
    const auto built=ConstructNativeLearnerModel(*f.model,s);ASSERT_EQ(built.status,NativeModelBuildStatus::Constructed)<<built.reason;
    const auto before=NmsdkTools::IdentifyModel(f.model.Get());
    const auto preview=PreviewNativeLearnerNumerics(*f.model,s,f.Source());
    EXPECT_FALSE(preview.complete);EXPECT_TRUE(preview.ownerUnchanged);
    EXPECT_EQ(preview.reason,"native_construction_requires_empty_named_slots");
    EXPECT_EQ(NmsdkTools::IdentifyModel(f.model.Get()),before);
    EXPECT_EQ(f.environment->GetTime().GetTime(),ULongTime(0));
}
TEST(DendrNumericalPreview,ClassicSafeAndUnsafeRemainStrict){StrictPreview(false);}
TEST(DendrNumericalPreview,BranchSafeAndUnsafeRemainStrict){StrictPreview(true);}
TEST(DendrNumericalPreview,ClassicOccupiedOwnerIsUnchanged){OccupiedPreview(false);}
TEST(DendrNumericalPreview,BranchOccupiedOwnerIsUnchanged){OccupiedPreview(true);}
}

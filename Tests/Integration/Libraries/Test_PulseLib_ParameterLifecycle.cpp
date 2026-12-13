#include <gtest/gtest.h>
#include "../Support/ConsoleLikeInit.h"
#include "../../../Libraries/Nmsdk-PulseLib/Core/NPulseSynapse.h"
#include "../../../Libraries/Nmsdk-PulseLib/Core/NPulseChannel.h"
#include "../../../Libraries/Nmsdk-PulseLib/Core/NPulseMembraneCommon.h"
#include "../../../Libraries/Nmsdk-PulseLib/Core/NPulseNeuron.h"

namespace {
using namespace RDK;
using namespace NMSDK;

struct Coefficients final : NPulseSynapse {
    double release() const { return VSecretionTC; }
    double decay() const { return VDissociationTC; }
};

TEST(PulseParameterLifecycle, TimeConstantsAreRecomputedAfterFrequencyChanges) {
    const auto& env=NmsdkTests::InitEngineForPulseLibTests();
    Coefficients syn;
    syn.SetStorage(env.storage);
    syn.SetEnvironment(env.environment);
    syn.Default();
    syn.Activity=true;
    syn.SecretionTC=.001;
    syn.DissociationTC=.005;
    syn.SetGlobalTimeStep(2000);
    syn.Init();
    ASSERT_TRUE(syn.IsInit());
    for(int rate : {2000,8000,20000,32000,2000}) {
        SCOPED_TRACE(rate);
        syn.SetGlobalTimeStep(rate);
        syn.Reset();
        EXPECT_DOUBLE_EQ(rate*.001,syn.release());
        EXPECT_DOUBLE_EQ(rate*.005,syn.decay());
        EXPECT_DOUBLE_EQ(.001,syn.SecretionTC.GetData());
        EXPECT_DOUBLE_EQ(.005,syn.DissociationTC.GetData());
    }
}

TEST(PulseParameterLifecycle, StoredBioChannelsRetainSpecializedParameters) {
    auto storage=NmsdkTests::InitEngineForPulseLibTests().storage;
    ASSERT_TRUE(storage);
    for(int cycle=0;cycle<3;++cycle) {
        SCOPED_TRACE(cycle);
        for(bool second : {false,true}) {
            const char *name=second?"NSPNeuronBio2":"NSPNeuronBio";
            SCOPED_TRACE(name);
            auto neuron=dynamic_pointer_cast<NPulseNeuron>(storage->TakeObject(name));
            ASSERT_TRUE(neuron);
            auto soma=neuron->GetComponentL<NPulseMembraneCommon>("Soma1",true);
            ASSERT_TRUE(soma);
            for(int sign : {-1,1}) {
                SCOPED_TRACE(sign);
                auto channel=soma->GetComponentL<NPulseChannel>(sign<0?"ExcChannel":"InhChannel",true);
                ASSERT_TRUE(channel);
                EXPECT_DOUBLE_EQ(sign,channel->Type.GetData());
                EXPECT_DOUBLE_EQ(second?2.5e-10:1.e-9,channel->Capacity.GetData());
                EXPECT_DOUBLE_EQ(second?16.e6:1.e7,channel->Resistance.GetData());
                EXPECT_DOUBLE_EQ(second?3.e6:1.e7,channel->RestingResistance.GetData());
                EXPECT_DOUBLE_EQ(second?3.e6:1.e7,channel->FBResistance.GetData());
                size_t matches=0;
                for(size_t j=0;j<soma->GetNumChannels();++j)
                    if(soma->GetChannel(j)==channel.Get())++matches;
                EXPECT_EQ(1u,matches);
            }
            storage->ReturnObject(neuron);
        }
    }
}
struct StepProbe final : UNet {
    std::string calls;
    void changeStructure() { Ready=false; }
    bool ABuild() override { calls+='B'; return UNet::ABuild(); }
    bool AReset() override { calls+='R'; return UNet::AReset(); }
    bool ABeforeCalculate() override { calls+='<'; return true; }
    bool ACalculate() override { calls+='C'; return true; }
    bool AAfterCalculate() override { calls+='>'; return true; }
};

TEST(PulseParameterLifecycle, RebuildOnlyAfterStructureChangeAndResetBeforeNextStep) {
    const auto& env=NmsdkTests::InitEngineForPulseLibTests();
    env.environment->CreateModel("NModel");
    env.environment->ModelInit();
    auto model=env.environment->GetModel();
    ASSERT_TRUE(model);
    UEPtr<StepProbe> probe(new StepProbe);
    probe->SetStorage(env.storage);
    probe->SetEnvironment(env.environment);
    probe->Default();
    probe->Activity=true;
    probe->SetName("StepProbe");
    ASSERT_NE(ForbiddenId,model->AddComponent(probe));
    probe->SetGlobalTimeStep(model->GetTimeStep());
    probe->Init();
    EXPECT_TRUE(probe->IsInit());
    for(int cycle=0;cycle<2;++cycle) {
        SCOPED_TRACE(cycle);
        probe->calls.clear();
        probe->Build();
        EXPECT_TRUE(probe->calls.empty());
        probe->changeStructure();
        probe->Build();
        EXPECT_EQ("BR",probe->calls);
        for(int tick=0;tick<3;++tick) {
            model->Calculate();
            env.environment->IncreaseModelTimeByStep();
        }
        EXPECT_EQ("BR<C><C><C>",probe->calls);
    }
    model->DelComponent("StepProbe",false);
}
} // namespace

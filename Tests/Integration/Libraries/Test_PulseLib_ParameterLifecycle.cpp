#include <gtest/gtest.h>
#include <limits>
#include "../../../Libraries/Nmsdk-PulseLib/Core/AmplitudeNormalization.h"
#include "../../../Libraries/Nmsdk-PulseLib/Core/NNeuronTrainer.h"
#include "../Support/ConsoleLikeInit.h"
#include "../../../Libraries/Nmsdk-PulseLib/Core/NPulseSynapse.h"
#include "../../../Libraries/Nmsdk-PulseLib/Core/NPulseChannel.h"
#include "../../../Libraries/Nmsdk-PulseLib/Core/NPulseChannelCable.h"
#include "../../../Libraries/Nmsdk-PulseLib/Core/NPulseMembrane.h"
#include "../../../Libraries/Nmsdk-PulseLib/Core/NPulseNeuron.h"

#include "../../../Libraries/Nmsdk-PulseLib/Core/NArticleNeuron.h"

namespace {
using namespace RDK;
using namespace NMSDK;

TEST(AmplitudeNormalization, LegacyBoundaryAndSample22) {
    using namespace NMSDK::amplitude;
    constexpr double target=.015781441626411152, low=.01520651025629105, high=.015836372053817271;
    EXPECT_EQ(Add,Decide(Legacy,0.,target,target,14,false,0.));
    EXPECT_EQ(Add,Decide(Legacy,0.,target+1.e-7,target,14,true,-.001));
    EXPECT_EQ(Finish,Decide(NearestAmplitude,1.e-6,target+1.e-7,target,14,true,-.001));
    EXPECT_EQ(RemoveAndFinish,Decide(NotAboveTarget,1.e-6,target+1.e-7,target,14,true,-.001));
    EXPECT_EQ(RemoveAndFinish,Decide(Legacy,0.,target+.000005,target,15,true,low-target));
    EXPECT_EQ(RemoveAndFinish,Decide(Legacy,0.,high,target,15,true,low-target));
    EXPECT_EQ(Finish,Decide(NearestAmplitude,1e-6,high,target,15,true,low-target));
    EXPECT_EQ(RemoveAndFinish,Decide(NotAboveTarget,1e-3,high,target,15,true,low-target));
}

TEST(AmplitudeNormalization, BoundsTiesAndZeroHistory) {
    using namespace NMSDK::amplitude;
    EXPECT_FALSE(Crossed(0.,-1.));
    EXPECT_FALSE(Crossed(-1.,0.));
    EXPECT_TRUE(Crossed(-1.,1.));
    EXPECT_TRUE(Crossed(1.,-1.));
    EXPECT_EQ(Add,Decide(NearestAmplitude,0.,.75,1.,2,false,0.));
    EXPECT_EQ(Finish,Decide(NearestAmplitude,0.,1.25,1.,3,true,-.25));
    EXPECT_EQ(RemoveAndFinish,Decide(NearestAmplitude,0.,1.5,1.,3,true,-.25));
    EXPECT_EQ(Finish,Decide(NotAboveTarget,.25,.75,1.,2,true,-.5));
    EXPECT_EQ(Finish,Decide(NotAboveTarget,0.,1.25,1.,1,false,0.));
    EXPECT_EQ(Finish,Decide(NearestAmplitude,0.,1.,1.,1,false,0.));
    EXPECT_FALSE(ValidTolerance(std::numeric_limits<double>::quiet_NaN()));
    EXPECT_FALSE(ValidTolerance(std::numeric_limits<double>::infinity()));
    EXPECT_FALSE(ValidTolerance(-.01));
    EXPECT_FALSE(ValidMode(-1));
    EXPECT_FALSE(ValidMode(3));
}

TEST(AmplitudeNormalization, PublicParameters) {
    const auto& env=NmsdkTests::InitEngineForPulseLibTests();
    NNeuronTrainer t;
    t.SetStorage(env.storage);
    t.SetEnvironment(env.environment);
    t.SetLogger(env.environment->GetLogger());
    ASSERT_TRUE(t.Default());
    EXPECT_DOUBLE_EQ(1e-6,t.AmplitudeNormalizationTolerance.GetData());
    EXPECT_EQ(0,t.MaxNormalizationSynapses.GetData());
    EXPECT_FALSE(t.NormalizationLimited.GetData());
    for(int mode=0;mode<=2;++mode) {
        t.AmplitudeNormalizationMode=mode;
        EXPECT_EQ(mode,t.AmplitudeNormalizationMode.GetData());
    }
    t.AmplitudeNormalizationTolerance=.000005;
    t.MaxNormalizationSynapses=8;
    EXPECT_EQ(8,t.MaxNormalizationSynapses.GetData());
    EXPECT_DOUBLE_EQ(.000005,t.AmplitudeNormalizationTolerance.GetData());
}

class CableSample : public NPulseChannelCable {
public:
    using NPulseChannelCable::ABuild;
    using NPulseChannelCable::AReset;
    using NPulseChannelCable::ACalculate2;
    using NPulseChannelCable::t_points_number;
    using NPulseChannelCable::x_points_number;
    using NPulseChannelCable::Vm;
};

TEST(PulseParameterLifecycle, CableClockAfterBuild) {
    const auto& env=NmsdkTests::InitEngineForPulseLibTests();
    CableSample c;
    c.SetStorage(env.storage);
    ASSERT_TRUE(c.Default());
    c.SumSynapticInput->Assign(1,1,0.);
    c.Output->Assign(1,1,0.);
    c.CalcMode=true;
    c.D=2e-5;
    c.Rm=1000.;
    c.Ri=1e5;
    c.Cm=250e-12;
    c.dx=1e-5;
    c.ModelMaxLength=.0002;
    c.TimeStep=2000;
    ASSERT_TRUE(c.ABuild());
    for(int hz:{2000,8000,32000,4000,2000}) {
        c.TimeStep=hz;
        ASSERT_TRUE(c.AReset());
        EXPECT_DOUBLE_EQ(1./hz,c.ModelMaxTime.GetData());
        EXPECT_EQ(int(1./hz/c.dt.GetData()),c.t_points_number);
        EXPECT_EQ(c.t_points_number+1,c.Vm->GetRows());
        EXPECT_EQ(20,c.x_points_number);
        EXPECT_DOUBLE_EQ(0.,c.Output(0,0));
        c.SumSynapticInput(0,0)=c.Cm.GetData();
        ASSERT_TRUE(c.ACalculate2());
        if(hz==32000) EXPECT_DOUBLE_EQ(c.EL.GetData(),c.Output(0,0));
        if(hz==2000) EXPECT_GT(c.Output(0,0),c.EL.GetData()+.02);
    }
}

TEST(PulseParameterLifecycle, CableProfileSurvivesOnlyUntilReset) {
    const auto& env=NmsdkTests::InitEngineForPulseLibTests();
    CableSample c;
    c.SetStorage(env.storage);
    ASSERT_TRUE(c.Default());
    EXPECT_FALSE(c.ContinuousCable.GetData());
    c.CalcMode=true;
    c.D=2e-5;
    c.Rm=1000.;
    c.Ri=1e5;
    c.Cm=250e-12;
    c.dx=1e-5;
    c.ModelMaxLength=.0002;
    c.TimeStep=32000;
    c.SumSynapticInput->Assign(1,1,0.);
    c.ContinuousCable=true;
    ASSERT_TRUE(c.ABuild());
    ASSERT_TRUE(c.AReset());
    EXPECT_EQ(16,c.t_points_number);
    EXPECT_DOUBLE_EQ(1./32000,c.t_points_number*c.dt.GetData());
    for(int tick=0;tick<16;++tick) {
        c.SumSynapticInput(0,0)=c.Cm.GetData();
        ASSERT_TRUE(c.ACalculate2());
        if(!tick) EXPECT_DOUBLE_EQ(c.EL.GetData(),c.Output(0,0));
    }
    EXPECT_GT(c.Output(0,0),c.EL.GetData()+.02);
    ASSERT_TRUE(c.AReset());
    EXPECT_DOUBLE_EQ(c.EL.GetData(),c.Output(0,0));
    ASSERT_TRUE(c.ACalculate2());
    EXPECT_DOUBLE_EQ(c.EL.GetData(),c.Output(0,0));
}

TEST(PulseParameterLifecycle, InvalidReferenceClearsStateAndRecovers) {
    const auto& env=NmsdkTests::InitEngineForPulseLibTests();
    NArticleNeuron neuron;
    neuron.SetStorage(env.storage);
    neuron.SetEnvironment(env.environment);
    neuron.Default();
    neuron.Activity=true;
    neuron.Nd=1;
    neuron.SetGlobalTimeStep(8000);
    neuron.Init();
    ASSERT_TRUE(neuron.Build());
    ASSERT_TRUE(neuron.Reset());
    ASSERT_TRUE(neuron.ConfigurationValid.GetData());
    ASSERT_GT(neuron.MembraneTau.GetData(),0.);
    ASSERT_GT(neuron.DendriteTau.GetData(),0.);
    for(int cycle=0;cycle<2;++cycle) {
        neuron.Transmitter(0,0)=.7;
        neuron.Conductance(0,0)=.6;
        neuron.EventCount=2;
        neuron.GeneratorPotential=.1;
        neuron.Ns=0;
        EXPECT_FALSE(neuron.ConfigurationValid.GetData());
        EXPECT_FALSE(neuron.Build());
        EXPECT_FALSE(neuron.Build());
        EXPECT_FALSE(neuron.Reset());
        EXPECT_FALSE(neuron.ConfigurationValid.GetData());
        EXPECT_DOUBLE_EQ(-1.,neuron.Output(0,2));
        EXPECT_DOUBLE_EQ(0.,neuron.Transmitter(0,0));
        EXPECT_DOUBLE_EQ(0.,neuron.Conductance(0,0));
        EXPECT_DOUBLE_EQ(0.,neuron.Channels(0,0));
        EXPECT_DOUBLE_EQ(0.,neuron.MembraneTau.GetData());
        EXPECT_DOUBLE_EQ(0.,neuron.DendriteTau.GetData());
        EXPECT_DOUBLE_EQ(0.,neuron.GeneratorPotential.GetData());
        EXPECT_EQ(0,neuron.EventCount.GetData());
        neuron.Ns=2;
        ASSERT_TRUE(neuron.Build());
        ASSERT_TRUE(neuron.Reset());
        EXPECT_TRUE(neuron.ConfigurationValid.GetData());
        EXPECT_EQ(6,neuron.Channels->GetCols());
        EXPECT_DOUBLE_EQ(.01,neuron.MembraneTau.GetData());
    }
}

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
struct WiringProbe final : NPulseMembrane {
    int builds=0;
    void dropChannelIndex() { Channels.clear(); }
    bool ABuild() override { ++builds; return NPulseMembrane::ABuild(); }
};

TEST(PulseParameterLifecycle, WiringRepairsIndexWithoutReplacingExistingChildren) {
    const auto& env=NmsdkTests::InitEngineForPulseLibTests();
    UEPtr<WiringProbe> part(new WiringProbe);
    part->SetStorage(env.storage);
    part->SetEnvironment(env.environment);
    part->Default();
    part->Activity=true;
    part->SetGlobalTimeStep(8000);
    ASSERT_TRUE(part->BuildForWiring());
    ASSERT_EQ(2u,part->GetNumChannels());
    auto exc=part->GetComponentL<NPulseChannel>("ExcChannel",true);
    auto inh=part->GetComponentL<NPulseChannel>("InhChannel",true);
    ASSERT_TRUE(exc);
    ASSERT_TRUE(inh);
    exc->Capacity=2.5e-10;
    auto first=part->GetComponent("ExcSynapse1",true);
    ASSERT_TRUE(first);
    exc->SetCoord(RDK::MVector<double,3>(0,0,0));
    first->SetCoord(RDK::MVector<double,3>(12.75,24,0));
    for(int count : {1,3,2,1}) {
        part->NumExcitatorySynapses=count;
        ASSERT_TRUE(part->BuildForWiring());
        EXPECT_EQ(count,part->GetNumExcitatorySynapses());
        const int before=part->builds;
        part->dropChannelIndex();
        ASSERT_TRUE(part->IsReady());
        ASSERT_TRUE(part->BuildForWiring());
        ASSERT_TRUE(part->BuildForWiring());
        EXPECT_EQ(before+1,part->builds);
        EXPECT_EQ(count,part->NumExcitatorySynapses.GetData());
        EXPECT_EQ(first.Get(),part->GetComponent("ExcSynapse1",true).Get());
        EXPECT_DOUBLE_EQ(0.,exc->GetCoord()(0));
        EXPECT_DOUBLE_EQ(0.,exc->GetCoord()(1));
        EXPECT_DOUBLE_EQ(12.75,first->GetCoord()(0));
        EXPECT_DOUBLE_EQ(24.,first->GetCoord()(1));
        if(count>1) {
            auto second=part->GetComponent("ExcSynapse2",true);
            auto inhibitory=part->GetComponent("InhSynapse1",true);
            ASSERT_TRUE(second);
            ASSERT_TRUE(inhibitory);
            EXPECT_NE(second->GetCoord()(1),inhibitory->GetCoord()(1));
        }
        EXPECT_DOUBLE_EQ(2.5e-10,exc->Capacity.GetData());
        ASSERT_EQ(2u,part->GetNumChannels());
        for(auto channel:{exc.Get(),inh.Get()})
            EXPECT_EQ(1,int(channel==part->GetChannel(0))+int(channel==part->GetChannel(1)));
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
TEST(PulseParameterLifecycle, SeparateActiveInputsBySynapseType) {
    auto storage=NmsdkTests::InitEngineForPulseLibTests().storage;
    auto neuron=dynamic_pointer_cast<NPulseNeuron>(storage->TakeObject("NSPNeuronGen"));
    ASSERT_TRUE(neuron);
    neuron->SetGlobalTimeStep(8000);
    neuron->SetEnvironment(NmsdkTests::InitEngineForPulseLibTests().environment);
    neuron->Init();
    ASSERT_TRUE(neuron->IsInit());
    ASSERT_TRUE(neuron->Build());
    auto soma=neuron->GetComponentL<NPulseMembrane>("Soma1",true);
    ASSERT_TRUE(soma);
    auto exc=soma->GetComponentL<NPulseSynapse>("ExcSynapse1",true);
    auto inh=soma->GetComponentL<NPulseSynapse>("InhSynapse1",true);
    ASSERT_TRUE(exc);
    ASSERT_TRUE(inh);
    ASSERT_EQ(-1.,exc->Type.GetData());
    ASSERT_EQ(1.,inh->Type.GetData());
    for(int mask : {0,1,2,3,2}) {
        SCOPED_TRACE(mask);
        neuron->ActivePosInputs(0,0)=3.;
        neuron->ActiveNegInputs(0,0)=2.;
        neuron->ActiveOutputs(0,0)=1.;
        ASSERT_TRUE(neuron->Reset());
        EXPECT_DOUBLE_EQ(0.,neuron->ActivePosInputs(0,0));
        EXPECT_DOUBLE_EQ(0.,neuron->ActiveNegInputs(0,0));
        EXPECT_DOUBLE_EQ(0.,neuron->ActiveOutputs(0,0));
        for(auto syn : {exc,inh}) {
            syn->UsePulseSignal=true;
            syn->TypicalPulseDuration=.001;
            syn->Activity=true;
            syn->SetGlobalTimeStep(8000);
            ASSERT_TRUE(syn->Build());
            ASSERT_TRUE(syn->Reset());
            ASSERT_FALSE(syn->Input.IsConnected());
            (*syn->Input)(0,0)=double((mask & (syn==exc ? 1 : 2))!=0);
            syn->Calculate();
        }
        EXPECT_DOUBLE_EQ(double((mask&1)!=0),neuron->NumActivePosInputs.GetData());
        EXPECT_DOUBLE_EQ(double((mask&2)!=0),neuron->NumActiveNegInputs.GetData());
    }
    storage->ReturnObject(neuron);
}
} // namespace

#include "../../../Libraries/Nmsdk-PulseLib/Core/NDataset.h"
#include "../../../Libraries/Nmsdk-PulseLib/Core/NPulseGenerator.h"
#include <QTemporaryDir>
#include <QFile>

namespace {
struct FileDatasetProbe : NMSDK::NDataset {
    using NDataset::PrepareDataset;
    using NDataset::ACalculate;
};
TEST(PulseParameterLifecycle, InvalidFileReloadDoesNotPlayOrReplaceThePreviousDataset) {
    const auto& env=NmsdkTests::InitEngineForPulseLibTests();
    QTemporaryDir tmp(QStringLiteral("./dataset-XXXXXX"));
    ASSERT_TRUE(tmp.isValid());
    FileDatasetProbe data;
    data.SetStorage(env.storage);
    data.SetEnvironment(env.environment);
    data.SetLogger(env.environment->GetLogger());
    data.Default();
    data.UseRelativePathFromConfig=false;
    data.UseRelativePathFromWorkDir=false;
    const auto name=tmp.filePath("data.txt");
    auto write=[&](const QByteArray& raw) {
        QFile f(name);
        ASSERT_TRUE(f.open(QIODevice::WriteOnly | QIODevice::Truncate));
        ASSERT_EQ(raw.size(),f.write(raw));
        f.close();
        data.FileName=name.toStdString();
        data.ReloadDataset=true;
    };
    write("class;x\n1;0.0025\n");
    ASSERT_TRUE(data.PrepareDataset());
    ASSERT_DOUBLE_EQ(.0025,data.MatrixData.GetData()(0,0));
    NMSDK::NPulseGeneratorTransit generator;
    generator.SetStorage(env.storage);
    generator.SetEnvironment(env.environment);
    generator.Default();
    data.Generators.push_back(&generator);
    for(const char* raw:{"class;x\n1;0.12bad\n", "class;x\nX;1\n", "class;x\n1;2;3\n",
                        "class;x\n1;nan\n", "class;x\n1;\n", "# NDataset MaxSpikes=1x\nclass;x\n1;2\n"}) {
        SCOPED_TRACE(raw);
        write(raw);
        generator.Frequency=10.;
        EXPECT_FALSE(data.PrepareDataset());
        EXPECT_DOUBLE_EQ(.0025,data.MatrixData.GetData()(0,0));
        EXPECT_TRUE(data.ReloadDataset.GetData());
        EXPECT_EQ(0.,generator.Frequency.GetData());
    }
    write("class;x\n1;\n");
    generator.Frequency=10.;
    // In develop, playback reload goes through Build. The protected hook
    // must signal an invalid rebuild before advancing the previous pattern.
    EXPECT_THROW(data.ACalculate(), EStringError);
    EXPECT_FALSE(data.IsReady());
    EXPECT_TRUE(data.ReloadDataset.GetData());
    EXPECT_DOUBLE_EQ(.0025,data.MatrixData.GetData()(0,0));
    EXPECT_EQ(0.,generator.Frequency.GetData());
    data.Generators.clear();
    write("class;x\n1;1e-9\n");
    EXPECT_TRUE(data.PrepareDataset());
    EXPECT_DOUBLE_EQ(1e-9,data.MatrixData.GetData()(0,0));
    write("#NDataset;MaxSpikes=2\nclass;x;y\n1;0,25;1e-5\n;-1;0.125\n");
    ASSERT_TRUE(data.PrepareDataset());
    EXPECT_DOUBLE_EQ(.25,data.MatrixData.GetData()(0,0));
    EXPECT_DOUBLE_EQ(.125,data.MatrixData.GetData()(1,1));
}
} // namespace

#include <gtest/gtest.h>
#include "TimeLearner/StorageProfiles.h"
#include "TimeLearner/ModelArchive.h"
#include "TimeLearner/ModelInspection.h"
#include "TimeLearner/ModelIdentity.h"
#include "NPulseNeuron.h"
#include "NPulseMembrane.h"
#include "NPulseChannel.h"
#include "NPulseSynapse.h"
#include "../Support/ConsoleLikeInit.h"
#include <QDir>
#include <QFile>
#include <QJsonArray>
#include <QJsonDocument>
#include <QJsonParseError>
#include <cstdlib>
#include <string>
#include <vector>

namespace {
using namespace RDK;
using namespace NMSDK;
using namespace NMSDK::TimeLearner;

// These are explicit, proposed reconstructions of the historical recipes.
// Creating an archive does not prove legacy waveform equivalence or admit Train.
StorageProfileSpec Recipe(const char* name,double capacity,bool asymmetric,double dissociation)
{
    StorageProfileSpec p;
    p.name=name;p.frequencyHz=2000;p.neuronBaseClass="NSPNeuronGen";
    p.ltZoneBaseClass="NPulseLTZoneThreshold";
    p.positiveGeneratorBaseClass="NPNeuronPosCGenerator";
    p.negativeGeneratorBaseClass="NPNeuronNegCGenerator";
    p.initialThreshold=.0117;p.ltMembrane.reset();
    p.body.baseClass="NPMembraneBio";p.body.useAveragePotential=true;p.body.feedbackGain=2.;
    p.body.excChannel={"NPExcChannelBio",capacity,1e7,1e7};
    p.body.inhChannel={"NPInhChannelBio",capacity,asymmetric?1e8:1e7,asymmetric?1e8:1e7};
    p.body.excSynapse={"NPSynapseBio",86e6,.001,dissociation,.001,1.,true,false,0.};
    p.body.inhSynapse={"NPSynapseBio",asymmetric?86e7:86e6,.001,dissociation,.001,1.,true,false,0.};
    return p;
}

void CheckTreeFrequency(UEPtr<UContainer> node,unsigned expected)
{
    ASSERT_TRUE(node);
    EXPECT_EQ(node->GetTimeStep(),expected)<<node->GetFullName();
    EXPECT_TRUE(node->IsReady())<<node->GetFullName();
    EXPECT_TRUE(node->IsInit())<<node->GetFullName();
    std::vector<NameT> children;node->GetComponentsList(children);
    for(const auto& name:children)CheckTreeFrequency(node->GetComponent(name,true),expected);
}

void CheckPhysics(UEPtr<NPulseNeuron> neuron,const StorageProfileSpec& recipe)
{
    ASSERT_TRUE(neuron);
    EXPECT_FALSE(neuron->UseElementDefaults.GetData());
    EXPECT_DOUBLE_EQ(neuron->MembraneCapacity.GetData(),0.);
    EXPECT_FALSE(neuron->GetComponent("LTMembrane",true));
    ASSERT_TRUE(neuron->LTZone);
    EXPECT_DOUBLE_EQ(neuron->LTZone->Threshold.GetData(),recipe.initialThreshold);
    CheckTreeFrequency(neuron,recipe.frequencyHz);
    std::vector<NameT> names;neuron->GetComponentsList(names);unsigned membranes=0,synapses=0;
    for(const auto& name:names)
    {
        const auto membrane=dynamic_pointer_cast<NPulseMembrane>(neuron->GetComponent(name,true));
        if(!membrane)continue;
        ++membranes;
        EXPECT_TRUE(membrane->UseAveragePotential.GetData());
        EXPECT_DOUBLE_EQ(membrane->FeedbackGain.GetData(),*recipe.body.feedbackGain);
        for(const auto& role:{std::string("Exc"),std::string("Inh")})
        {
            const auto& cp=role=="Exc"?recipe.body.excChannel:recipe.body.inhChannel;
            const auto& sp=role=="Exc"?recipe.body.excSynapse:recipe.body.inhSynapse;
            const auto channel=membrane->GetComponentL<NPulseChannel>(role+"Channel",true);
            ASSERT_TRUE(channel);
            EXPECT_DOUBLE_EQ(channel->Capacity.GetData(),cp.capacity);
            EXPECT_DOUBLE_EQ(channel->Resistance.GetData(),cp.resistance);
            EXPECT_DOUBLE_EQ(channel->RestingResistance.GetData(),cp.restingResistance);
            EXPECT_DOUBLE_EQ(channel->FBResistance.GetData(),1e7);
            EXPECT_EQ(channel->Type.GetData(),role=="Exc"?-1:1);
            const auto count=role=="Exc"?membrane->GetNumExcitatorySynapses():membrane->GetNumInhibitorySynapses();
            EXPECT_GT(count,0u);
            for(unsigned i=1;i<=count;++i)
            {
                const auto synapse=membrane->GetComponentL<NPulseSynapse>(role+"Synapse"+std::to_string(i),true);
                ASSERT_TRUE(synapse);++synapses;
                EXPECT_EQ(synapse->Type.GetData(),role=="Exc"?-1:1);
                EXPECT_DOUBLE_EQ(synapse->Resistance.GetData(),sp.resistance);
                EXPECT_DOUBLE_EQ(synapse->SecretionTC.GetData(),sp.secretionTC);
                EXPECT_DOUBLE_EQ(synapse->DissociationTC.GetData(),sp.dissociationTC);
                EXPECT_DOUBLE_EQ(synapse->TypicalPulseDuration.GetData(),sp.pulseDuration);
                EXPECT_DOUBLE_EQ(synapse->PulseAmplitude.GetData(),sp.pulseAmplitude);
                EXPECT_EQ(synapse->UsePulseSignal.GetData(),sp.usePulseSignal);
                EXPECT_EQ(synapse->UsePresynapticInhibition.GetData(),sp.usePresynapticInhibition);
                EXPECT_DOUBLE_EQ(synapse->InhibitionCoeff.GetData(),sp.inhibitionCoefficient);
            }
        }
    }
    EXPECT_GT(membranes,0u);EXPECT_GE(synapses,2u*membranes);
    const auto graph=NmsdkTools::InspectModel(neuron);
    EXPECT_TRUE(graph["valid"].toBool())<<QJsonDocument(graph["diagnostics"].toArray()).toJson().constData();
}

void BuildAndExport(const StorageProfileSpec& recipe)
{
    const auto& core=NmsdkTests::InitEngineForPulseLibTests();
    const auto profile=RegisterStorageProfile(core.storage,core.environment,recipe);
    const auto repeated=RegisterStorageProfile(core.storage,core.environment,recipe);
    ASSERT_EQ(profile.classNames,repeated.classNames);
    for(int reuse=0;reuse<2;++reuse)
    {
        auto neuron=dynamic_pointer_cast<NPulseNeuron>(core.storage->TakeObject(profile.neuronClass));
        ASSERT_TRUE(neuron);
        neuron->SetEnvironment(core.environment);neuron->SetGlobalTimeStep(recipe.frequencyHz);neuron->Init();
        CheckPhysics(neuron,recipe); // Check Take before any growth can mask the image.
        neuron->StructureBuildMode=2;neuron->NumSomaMembraneParts=1;
        for(const auto length:{3,1,2})
        {
            neuron->NumDendriteMembranePartsVec=std::vector<int>{length};
            neuron->Build();neuron->Init();
            ASSERT_TRUE(neuron->GetComponent("Dendrite1_"+std::to_string(length),true));
            CheckPhysics(neuron,recipe);neuron->Reset();CheckPhysics(neuron,recipe);
        }
        if(reuse==0 && !::testing::Test::HasFailure())
        {
            const QJsonObject metadata{{"implementation_id","timelearner-additional-storage-profile-v1"},
                {"state_kind","model_spec"},{"training",QJsonObject{{"status","not_trained"}}},
                {"calibration",QJsonObject{{"status","fixed"},{"protocol","profile-default-not-calibrated"},
                    {"threshold",recipe.initialThreshold},{"ltzone_path","$.LTZone"}}},
                {"conversion",QJsonObject{{"mode","none"}}}};
            const auto archive=NmsdkTools::ExportModelArchive(neuron,metadata,{},profile.classNames);
            ASSERT_EQ(archive["kind"],QJsonValue("timelearner_model_archive"));
            // Publish only into the declared fixture artifact directory. No
            // archive, generated model, or runtime is written into the SDK/Git.
            if(const auto* output=std::getenv("TIMELEARNER_PROFILE_TEST_DIR"))
            {
                const QDir directory(QString::fromLocal8Bit(output));ASSERT_TRUE(directory.exists());
                QFile file(directory.filePath(QString::fromStdString(recipe.name)+".json"));
                ASSERT_TRUE(file.open(QIODevice::WriteOnly|QIODevice::NewOnly));
                const auto bytes=QJsonDocument(archive).toJson();
                ASSERT_LE(bytes.size(),4*1024*1024);
                ASSERT_EQ(file.write(bytes),bytes.size());ASSERT_TRUE(file.flush());
            }
        }
        core.storage->ReturnObject(neuron);
    }
}

void ImportIntoFreshStorageAndGrow(const StorageProfileSpec& recipe)
{
    // Run each import case in its own process. The input archives come from
    // BuildAndExport; they must not be generated by this importing process.
    const auto* input=std::getenv("TIMELEARNER_ARCHIVE_TEST_DIR");
    if(!input) GTEST_SKIP() << "Run explicitly in a fresh process with external profile archives";
    const auto& core=NmsdkTests::InitEngineForPulseLibTests();
    const auto className=recipe.name+"_Neuron";
    ASSERT_FALSE(core.storage->CheckClass(className));
    QFile file(QDir(QString::fromLocal8Bit(input)).filePath(
        QString::fromStdString(recipe.name)+".json"));
    ASSERT_TRUE(file.open(QIODevice::ReadOnly));
    ASSERT_GT(file.size(),0);ASSERT_LE(file.size(),4*1024*1024);
    QJsonParseError error;
    const auto document=QJsonDocument::fromJson(file.readAll(),&error);
    ASSERT_EQ(error.error,QJsonParseError::NoError);
    ASSERT_TRUE(document.isObject());
    const auto archive=document.object();
    const auto metadata=archive["metadata"].toObject();
    ASSERT_EQ(metadata["state_kind"],QJsonValue("model_spec"));
    ASSERT_EQ(metadata["training"].toObject()["status"],QJsonValue("not_trained"));
    auto imported=NmsdkTools::ImportModelArchive(archive,core.storage,
        core.environment,"timelearner-additional-storage-profile-v1");
    auto neuron=dynamic_pointer_cast<NPulseNeuron>(imported);
    ASSERT_TRUE(neuron);
    EXPECT_TRUE(core.storage->CheckClass(className));
    EXPECT_TRUE(NmsdkTools::VerifyModelIdentity(
        archive["graph"].toObject()["identity"].toObject(),neuron)["match"].toBool());
    CheckPhysics(neuron,recipe);
    EXPECT_EQ(neuron->StructureBuildMode.GetData(),2);
    // The exported instance ended at L=2. Growth must use the imported private
    // image closure, including images that were not instantiated in that graph.
    neuron->NumDendriteMembranePartsVec=std::vector<int>{4};
    neuron->Build();neuron->Init();
    ASSERT_TRUE(neuron->GetComponent("Dendrite1_4",true));
    CheckPhysics(neuron,recipe);neuron->Reset();CheckPhysics(neuron,recipe);
    core.storage->ReturnObject(neuron);
}

TEST(NativeAdditionalStorageProfiles,AsymRmD001C1e9F2000)
{BuildAndExport(Recipe("TLAdditionalAsymRmD001C1e9F2000",1e-9,true,.001));}
TEST(NativeAdditionalStorageProfiles,TauH0C25e11F2000)
{BuildAndExport(Recipe("TLAdditionalTauH0C25e11F2000",2.5e-10,true,.001));}
TEST(NativeAdditionalStorageProfiles,SymInhC1e9F2000)
{BuildAndExport(Recipe("TLAdditionalSymInhC1e9F2000",1e-9,false,.005));}

TEST(NativeAdditionalStorageProfileFreshImport,AsymRmD001C1e9F2000)
{ImportIntoFreshStorageAndGrow(Recipe("TLAdditionalAsymRmD001C1e9F2000",1e-9,true,.001));}
TEST(NativeAdditionalStorageProfileFreshImport,TauH0C25e11F2000)
{ImportIntoFreshStorageAndGrow(Recipe("TLAdditionalTauH0C25e11F2000",2.5e-10,true,.001));}
TEST(NativeAdditionalStorageProfileFreshImport,SymInhC1e9F2000)
{ImportIntoFreshStorageAndGrow(Recipe("TLAdditionalSymInhC1e9F2000",1e-9,false,.005));}
}

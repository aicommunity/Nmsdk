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
#include <QFileInfo>
#include <QJsonArray>
#include <QJsonDocument>
#include <QJsonParseError>
#include <cstdlib>
#include <algorithm>
#include <array>
#include <cmath>
#include <iomanip>
#include <locale>
#include <sstream>
#include <stdexcept>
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

StorageProfileSpec AdditionalLtRecipe()
{
    auto p=Recipe("TLAdditionalAsymRmC1e9LtExc3e10Inh4e10F2000",1e-9,true,.001);
    // The body is exactly the declared AsymRm control. Only the optional
    // downstream membrane is added; no live prototype or parent override.
    p.ltMembrane=p.body;
    p.ltMembrane->excChannel.capacity=.3e-9;
    p.ltMembrane->inhChannel.capacity=.4e-9;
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
    EXPECT_EQ(bool(neuron->GetComponent("LTMembrane",true)),bool(recipe.ltMembrane));
    ASSERT_TRUE(neuron->LTZone);
    EXPECT_DOUBLE_EQ(neuron->LTZone->Threshold.GetData(),recipe.initialThreshold);
    CheckTreeFrequency(neuron,recipe.frequencyHz);
    std::vector<NameT> names;neuron->GetComponentsList(names);unsigned membranes=0,synapses=0;
    for(const auto& name:names)
    {
        const auto membrane=dynamic_pointer_cast<NPulseMembrane>(neuron->GetComponent(name,true));
        if(!membrane)continue;
        ++membranes;
        const auto& membraneRecipe=name=="LTMembrane"?recipe.ltMembrane.value():recipe.body;
        EXPECT_TRUE(membrane->UseAveragePotential.GetData());
        EXPECT_DOUBLE_EQ(membrane->FeedbackGain.GetData(),*membraneRecipe.feedbackGain);
        for(const auto& role:{std::string("Exc"),std::string("Inh")})
        {
            const auto& cp=role=="Exc"?membraneRecipe.excChannel:membraneRecipe.inhChannel;
            const auto& sp=role=="Exc"?membraneRecipe.excSynapse:membraneRecipe.inhSynapse;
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
    QString inputFile;
    if(const auto* output=std::getenv("TIMELEARNER_EXECUTION_OUTPUT"))
    {
        // NativeGate captures declared, hash-verified input files here. Prefer
        // those immutable staged bytes to an inherited artifact selector.
        const auto staged=QDir(QString::fromLocal8Bit(output)).filePath(
            "../native-inputs/"+QString::fromStdString(recipe.name)+".json");
        if(QFileInfo::exists(staged))inputFile=staged;
    }
    if(inputFile.isEmpty())
    {
        if(!input) GTEST_SKIP() << "Run explicitly in a fresh process with external profile archives";
        inputFile=QDir(QString::fromLocal8Bit(input)).filePath(QString::fromStdString(recipe.name)+".json");
    }
    const auto& core=NmsdkTests::InitEngineForPulseLibTests();
    const auto className=recipe.name+"_Neuron";
    ASSERT_FALSE(core.storage->CheckClass(className));
    QFile file(inputFile);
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
TEST(NativeAdditionalStorageProfiles,AsymRmC1e9LtExc3e10Inh4e10F2000)
{BuildAndExport(AdditionalLtRecipe());}

TEST(NativeAdditionalStorageProfileFreshImport,AsymRmD001C1e9F2000)
{ImportIntoFreshStorageAndGrow(Recipe("TLAdditionalAsymRmD001C1e9F2000",1e-9,true,.001));}
TEST(NativeAdditionalStorageProfileFreshImport,TauH0C25e11F2000)
{ImportIntoFreshStorageAndGrow(Recipe("TLAdditionalTauH0C25e11F2000",2.5e-10,true,.001));}
TEST(NativeAdditionalStorageProfileFreshImport,SymInhC1e9F2000)
{ImportIntoFreshStorageAndGrow(Recipe("TLAdditionalSymInhC1e9F2000",1e-9,false,.005));}
TEST(NativeAdditionalStorageProfileFreshImport,AsymRmC1e9LtExc3e10Inh4e10F2000)
{ImportIntoFreshStorageAndGrow(AdditionalLtRecipe());}

using ProfileFrame=std::vector<double>;

QJsonArray BodyPhysics(UEPtr<NPulseNeuron> neuron)
{
    QJsonArray rows;
    std::vector<NameT> names;neuron->GetComponentsList(names);
    for(const auto& name:names)
    {
        const auto m=dynamic_pointer_cast<NPulseMembrane>(neuron->GetComponent(name,true));
        if(!m)continue;
        QJsonArray row{QString::fromStdString(name),double(m->GetTimeStep()),
            m->FeedbackGain.GetData(),m->UseAveragePotential.GetData()};
        for(const auto& role:{std::string("Exc"),std::string("Inh")})
        {
            const auto c=m->GetComponentL<NPulseChannel>(role+"Channel",true);
            if(!c)throw std::runtime_error("profile waveform channel unavailable");
            row.append(QJsonArray{double(c->GetTimeStep()),c->Capacity.GetData(),
                c->Resistance.GetData(),c->RestingResistance.GetData(),
                c->FBResistance.GetData(),c->Type.GetData()});
            const auto count=role=="Exc"?m->GetNumExcitatorySynapses():m->GetNumInhibitorySynapses();
            row.append(int(count));
            for(unsigned i=1;i<=count;++i)
            {
                const auto s=m->GetComponentL<NPulseSynapse>(role+"Synapse"+std::to_string(i),true);
                if(!s)throw std::runtime_error("profile waveform synapse unavailable");
                row.append(QJsonArray{double(s->GetTimeStep()),s->Resistance.GetData(),
                    s->SecretionTC.GetData(),s->DissociationTC.GetData(),
                    s->TypicalPulseDuration.GetData(),s->PulseAmplitude.GetData(),
                    s->UsePulseSignal.GetData(),s->UsePresynapticInhibition.GetData(),
                    s->InhibitionCoeff.GetData(),s->Type.GetData()});
            }
        }
        rows.append(row);
    }
    return rows;
}

std::vector<ProfileFrame> ProfileWaveform(UEPtr<NPulseNeuron> neuron,bool branch,int protocol)
{
    const auto& core=NmsdkTests::InitEngineForPulseLibTests();
    const auto before=BodyPhysics(neuron);
    core.environment->DestroyModel();
    if(!core.environment->CreateModel("NModel"))throw std::runtime_error("profile model unavailable");
    const auto model=dynamic_pointer_cast<UNet>(core.environment->GetModel());
    if(!model || model->AddComponent(neuron)==ForbiddenId)
        throw std::runtime_error("profile model attachment failed");
    model->SetEnvironment(core.environment);model->SetGlobalTimeStep(2000);model->Init();
    // This is a declared subthreshold characterization, not threshold selection.
    neuron->LTZone->Threshold=100.;model->Reset();core.environment->GetTime().SetTime(0);
    if(BodyPhysics(neuron)!=before)throw std::runtime_error("model Init/Reset changed body physics");
    std::vector<UEPtr<NPulseMembrane>> somas;
    std::vector<std::array<UEPtr<NPulseChannel>,2>> channels;
    for(int i=1;i<=neuron->NumSomaMembraneParts.GetData();++i)
    {
        auto soma=neuron->GetComponentL<NPulseMembrane>("Soma"+std::to_string(i),true);
        if(!soma)throw std::runtime_error("profile soma unavailable");
        auto exc=soma->GetComponentL<NPulseChannel>("ExcChannel",true);
        auto inh=soma->GetComponentL<NPulseChannel>("InhChannel",true);
        if(!exc||!inh)throw std::runtime_error("profile soma channels unavailable");
        somas.push_back(soma);channels.push_back({exc,inh});
    }
    std::vector<UEPtr<NPulseSynapse>> excitatory,inhibitory;
    std::vector<NameT> names;neuron->GetComponentsList(names);
    for(const auto& name:names)
    {
        const auto m=dynamic_pointer_cast<NPulseMembrane>(neuron->GetComponent(name,true));
        if(!m)continue;
        for(const auto& role:{std::string("Exc"),std::string("Inh")})
        {
            const auto count=role=="Exc"?m->GetNumExcitatorySynapses():m->GetNumInhibitorySynapses();
            for(unsigned i=1;i<=count;++i)
            {
                auto s=m->GetComponentL<NPulseSynapse>(role+"Synapse"+std::to_string(i),true);
                if(s->Input.IsConnected())throw std::runtime_error("unexpected external stimulus binding");
                s->Input.Assign(1,1,0.);
            }
        }
    }
    for(unsigned i=1;i<=4;++i)
    {
        const auto point=branch?"Dendrite1_"+std::to_string(i):
            "Dendrite"+std::to_string(i)+"_"+std::to_string(i);
        auto e=neuron->GetComponentL<NPulseSynapse>(point+".ExcSynapse1",true);
        auto h=neuron->GetComponentL<NPulseSynapse>(point+".InhSynapse1",true);
        if(!e || !h)throw std::runtime_error("profile attachment point unavailable");
        excitatory.push_back(e);inhibitory.push_back(h);
    }
    std::vector<ProfileFrame> frames;frames.reserve(2000);
    for(unsigned tick=0;tick<2000;++tick)
    {
        // Integer ticks define exactly two samples per 1-ms input pulse.
        const bool e=(tick>=20 && tick<22) || (protocol>0 &&
            ((tick>=180 && tick<182)||(tick>=500 && tick<502)||(tick>=980 && tick<982)));
        const bool h=protocol==2 && ((tick>=100 && tick<102)||(tick>=580 && tick<582));
        for(auto s:excitatory)s->Input.Assign(1,1,double(e));
        for(auto s:inhibitory)s->Input.Assign(1,1,double(h));
        const double time=core.environment->GetTime().GetDoubleTime();
        if(!std::isfinite(time)||std::abs(time-double(tick)/2000)>1e-12)
            throw std::runtime_error("profile native clock mismatch");
        model->Calculate();
        ProfileFrame frame{time,excitatory.front()->Input(0,0),inhibitory.front()->Input(0,0)};
        for(std::size_t i=0;i<somas.size();++i)
            frame.insert(frame.end(),{somas[i]->SumPotential(0,0),
                channels[i][0]->Output(0,0),channels[i][1]->Output(0,0)});
        frame.push_back(neuron->LTZone->Potential.GetData());
        frame.push_back(neuron->LTZone->Output(0,0));
        for(const auto value:frame)if(!std::isfinite(value))throw std::runtime_error("nonfinite profile waveform");
        if(frame[1]!=double(e)||frame[2]!=double(h))throw std::runtime_error("profile actual input mismatch");
        frames.push_back(frame);core.environment->IncreaseModelTimeByStep();
    }
    model->DelComponent(neuron->GetName(),false);core.environment->DestroyModel();
    return frames;
}

void CompareLegacyWaveforms(StorageProfileSpec recipe,const char* legacy,bool branch)
{
    const auto& core=NmsdkTests::InitEngineForPulseLibTests();
    const auto profile=RegisterStorageProfile(core.storage,core.environment,recipe);
    auto original=dynamic_pointer_cast<NPulseNeuron>(core.storage->TakeObject(legacy));
    auto rebuilt=dynamic_pointer_cast<NPulseNeuron>(core.storage->TakeObject(profile.neuronClass));
    ASSERT_TRUE(original);ASSERT_TRUE(rebuilt);
    for(auto neuron:{original,rebuilt})
    {
        neuron->SetEnvironment(core.environment);neuron->SetGlobalTimeStep(2000);
        neuron->StructureBuildMode=2;neuron->NumSomaMembraneParts=branch?1:4;
        neuron->NumDendriteMembranePartsVec=branch?std::vector<int>{4}:std::vector<int>{1,2,3,4};
        neuron->Build();neuron->Init();CheckTreeFrequency(neuron,2000);
        ASSERT_FALSE(neuron->GetComponent("LTMembrane",true));
        ASSERT_TRUE(neuron->LTZone);neuron->LTZone->Threshold=recipe.initialThreshold;
    }
    CheckPhysics(rebuilt,recipe);
    ASSERT_EQ(BodyPhysics(original),BodyPhysics(rebuilt))
        <<"legacy="<<QJsonDocument(BodyPhysics(original)).toJson(QJsonDocument::Compact).constData()
        <<" private="<<QJsonDocument(BodyPhysics(rebuilt)).toJson(QJsonDocument::Compact).constData();
    for(int protocol=0;protocol<3;++protocol)
    {
        const auto a=ProfileWaveform(original,branch,protocol),b=ProfileWaveform(rebuilt,branch,protocol);
        ASSERT_EQ(a.size(),b.size());ASSERT_EQ(a.size(),2000u);
        ASSERT_EQ(a.front().size(),std::size_t(branch?8:17));
        ASSERT_EQ(a.front().size(),b.front().size());
        double error=0.,peak=0.;
        for(std::size_t tick=0;tick<a.size();++tick)
            for(std::size_t column=0;column<a[tick].size();++column)
            {
                error=std::max(error,std::abs(a[tick][column]-b[tick][column]));
                if(column==3)peak=std::max(peak,std::abs(a[tick][column]-a.front()[column]));
            }
        EXPECT_GT(peak,1e-6);EXPECT_LE(error,1e-12)<<"protocol="<<protocol;
        if(const auto* output=std::getenv("TIMELEARNER_PROFILE_TEST_DIR"))
            for(int version=0;version<2;++version)
            {
                const auto& frames=version?b:a;std::ostringstream text;text.imbue(std::locale::classic());
                text<<std::setprecision(17)<<"time,actual_exc,actual_inh";
                for(int i=1;i<=(branch?1:4);++i)
                    text<<",soma"<<i<<",exc_output"<<i<<",inh_output"<<i;
                text<<",lt_potential,lt_output\n";
                for(const auto& row:frames){for(std::size_t c=0;c<row.size();++c)text<<(c?",":"")<<row[c];text<<'\n';}
                const auto name=recipe.name+(branch?"-Branch-":"-Classic-")+std::to_string(protocol)+(version?"-private.csv":"-legacy.csv");
                QFile file(QDir(QString::fromLocal8Bit(output)).filePath(QString::fromStdString(name)));
                ASSERT_TRUE(file.open(QIODevice::WriteOnly|QIODevice::NewOnly));const auto bytes=QByteArray::fromStdString(text.str());
                ASSERT_EQ(file.write(bytes),bytes.size());
            }
    }
    core.storage->ReturnObject(original);core.storage->ReturnObject(rebuilt);
}

class AdditionalProfileWaveform:public ::testing::TestWithParam<bool>{};
TEST_P(AdditionalProfileWaveform,AsymRm)
{CompareLegacyWaveforms(Recipe("TLAdditionalAsymRmD001C1e9F2000",1e-9,true,.001),"NSPNeuronGenAsymRmD001C1e9",GetParam());}
TEST_P(AdditionalProfileWaveform,TauH0)
{CompareLegacyWaveforms(Recipe("TLAdditionalTauH0C25e11F2000",2.5e-10,true,.001),"NSPNeuronGenAsymRmD001C25e11TauH0_S100",GetParam());}
TEST_P(AdditionalProfileWaveform,SymInh)
{CompareLegacyWaveforms(Recipe("TLAdditionalSymInhC1e9F2000",1e-9,false,.005),"NSPNeuronGenSymInhC1e9",GetParam());}
TEST_P(AdditionalProfileWaveform,Fast3)
{CompareLegacyWaveforms(Recipe("TLAdditionalFast3WaveformF2000",2.5e-10,false,.002),"NSPNeuronGenD002C25e11",GetParam());}
INSTANTIATE_TEST_SUITE_P(ClassicAndBranch,AdditionalProfileWaveform,::testing::Values(false,true));
}

#include <gtest/gtest.h>
#include "TimeLearner/AxoneNodeStorageProfile.h"
#include "TimeLearner/ModelIdentity.h"
#include "TimeLearner/AxoneConductionObservation.h"
#include "NAxoneChain.h"
#include "NAxoneChainAndDelay.h"
#include "NDatasetMatrix.h"
#include "NPulseChannel.h"
#include "NPulseMembrane.h"
#include "NPulseGenerator.h"
#include "NPulseLTZone.h"
#include "../Support/ConsoleLikeInit.h"
#include "AxoneHistoricalTargets.inc"
#include <QDir>
#include <QFile>
#include <QJsonArray>
#include <QJsonDocument>
#include <cmath>
#include <array>
#include <cstdlib>
#include <iomanip>
#include <locale>
#include <map>
#include <sstream>
#include <stdexcept>

namespace {
using namespace RDK;using namespace NMSDK;using namespace NMSDK::TimeLearner;
constexpr unsigned Frequency=20000,EndTick=5000;
void Need(bool value,const char* reason){if(!value)throw std::runtime_error(reason);}
class AxoneNodeStorageProfileCheck:public ::testing::Test {
protected:
    UEPtr<UStorage> storage;UEPtr<UEnvironment> environment;UEPtr<UNet> model;ULongTime oldTime=0;
    void SetUp()override{
        const auto& core=NmsdkTests::InitEngineForPulseLibTests();storage=core.storage;environment=core.environment;
        ASSERT_TRUE(storage);ASSERT_TRUE(environment);oldTime=environment->GetTime().GetTime();environment->DestroyModel();
        environment->SetUseIndTimeStepFlag(false);ASSERT_TRUE(environment->CreateModel("NModel"));
        model=dynamic_pointer_cast<UNet>(environment->GetModel());ASSERT_TRUE(model);model->SetGlobalTimeStep(Frequency);environment->GetTime().SetTime(0);
    }
    void TearDown()override{if(model)model->BreakLinks();if(environment){environment->DestroyModel();environment->GetTime().SetTime(oldTime);}}
    template<class T> UEPtr<T> Take(const std::string& image,const std::string& name){
        auto node=dynamic_pointer_cast<T>(storage->TakeObject(image));Need(bool(node),"uniform_profile_factory");
        node->Name=name;node->SetEnvironment(environment);node->SetGlobalTimeStep(Frequency);
        UEPtr<UContainer> base=node;Need(model->AddComponent(base)!=ForbiddenId,"uniform_profile_attach");return node;
    }
    std::string BaseDescriptor(){
        auto base=dynamic_pointer_cast<UContainer>(storage->TakeObject("NPMembraneBio"));Need(bool(base),"uniform_base_membrane");
        base->SetEnvironment(environment);base->SetGlobalTimeStep(Frequency);base->Init();base->Reset();
        const auto result=DescribeClassImage(base);storage->ReturnObject(base);return result;
    }
    void Save(const std::string& folder,const std::string& name,const QByteArray& bytes){
        const auto root=std::getenv("TIMELEARNER_EXECUTION_OUTPUT");if(!root)return;
        const auto path=QDir(QString::fromLocal8Bit(root)).filePath("AxoneNodeStorageProfile/"+QString::fromStdString(folder));
        Need(QDir().mkpath(path),"uniform_profile_directory");QFile file(QDir(path).filePath(QString::fromStdString(name)));
        Need(file.open(QIODevice::WriteOnly|QIODevice::NewOnly) && file.write(bytes)==bytes.size() && file.flush(),"uniform_profile_save");
    }
};
TEST_F(AxoneNodeStorageProfileCheck, PreservesBaseImagesAndRejectsDifferentRecipeAtSameNames){
    const auto before=BaseDescriptor();AxoneNodeStorageProfileSpec spec;spec.name="AxoneUniformImmutability";
    const auto first=RegisterAxoneNodeStorageProfile(storage,environment,spec);
    const auto second=RegisterAxoneNodeStorageProfile(storage,environment,spec);
    EXPECT_EQ(first.classNames,second.classNames);EXPECT_EQ(BaseDescriptor(),before);
    spec.capacity=1e-9;EXPECT_THROW(RegisterAxoneNodeStorageProfile(storage,environment,spec),ClassImageError);
    EXPECT_EQ(BaseDescriptor(),before);EXPECT_EQ(model->GetNumComponents(),0);
}
TEST_F(AxoneNodeStorageProfileCheck, InvalidRecipePublishesNoImages){
    AxoneNodeStorageProfileSpec spec;spec.name="AxoneUniformInvalid";spec.thresholdOff=spec.threshold;
    EXPECT_THROW(RegisterAxoneNodeStorageProfile(storage,environment,spec),ClassImageError);
    for(const auto& suffix:{"_ExcChannel","_InhChannel","_Membrane","_LTZone"})EXPECT_FALSE(storage->CheckClass(spec.name+suffix));
    EXPECT_EQ(model->GetNumComponents(),0);
}
struct Carrier {std::string image,id;};
class AxoneNodeProfileGrowth:public AxoneNodeStorageProfileCheck,public ::testing::WithParamInterface<Carrier> {
protected:
    QJsonObject Normalized(QJsonObject identity,const RegisteredAxoneNodeStorageProfile& profile){
        auto semantic=identity["model"].toObject();auto nodes=semantic["nodes"].toArray();
        const std::map<QString,QString> names{{QString::fromStdString(profile.membraneClass),QString::fromStdString(profile.membraneBaseClass)},
            {QString::fromStdString(profile.excChannelClass),QString::fromStdString(profile.excChannelBaseClass)},
            {QString::fromStdString(profile.inhChannelClass),QString::fromStdString(profile.inhChannelBaseClass)}};
        for(int i=0;i<nodes.size();++i){auto node=nodes[i].toObject();const auto found=names.find(node["class"].toString());if(found!=names.end())node["class"]=found->second;
            auto parameters=node["parameters"].toObject();
            for(const auto& key:{"MembraneClassName","ExcChannelClassName","InhChannelClassName"})if(parameters.contains(key)){
                auto parameter=parameters[key].toObject();auto data=parameter["data"].toObject();const auto image=names.find(data["value"].toString());
                if(image!=names.end()){Need(data["type"]==QJsonValue("utf8") && parameter["binding"]==QJsonValue(false),"uniform_profile_name_binding");
                    data["value"]=image->second;parameter["data"]=data;parameters[key]=parameter;}}
            node["parameters"]=parameters;nodes[i]=node;}
        semantic["nodes"]=nodes;return semantic;
    }
    void CheckNodes(UEPtr<NAxoneCommon> axon,int count){
        for(int i=1;i<=count;++i){const auto prefix="Segment"+std::to_string(i);
            auto soma=axon->GetComponentL<NPulseMembrane>(prefix+".Soma",true);auto zone=axon->GetComponentL<NPulseLTZone>(prefix+".LTZone",true);
            ASSERT_TRUE(soma);ASSERT_TRUE(zone);ASSERT_TRUE(soma->IsReady() && soma->IsInit());ASSERT_TRUE(zone->IsReady() && zone->IsInit());
            auto exc=dynamic_cast<NPulseChannel*>(soma->GetPosChannel(0));auto inh=dynamic_cast<NPulseChannel*>(soma->GetNegChannel(0));
            ASSERT_TRUE(exc);ASSERT_TRUE(inh);EXPECT_DOUBLE_EQ(exc->Capacity.GetData(),25e-12);EXPECT_DOUBLE_EQ(inh->Capacity.GetData(),25e-12);
            EXPECT_DOUBLE_EQ(zone->TimeConstant.GetData(),.00144);EXPECT_DOUBLE_EQ(zone->Threshold.GetData(),.02);EXPECT_DOUBLE_EQ(zone->ThresholdOff.GetData(),0.);
            EXPECT_TRUE(zone->UseLTZIntegtation.GetData());EXPECT_TRUE(zone->UseSpikeStabilizer.GetData());EXPECT_EQ(zone->GetTimeStep(),Frequency);
        }
    }
};
TEST_P(AxoneNodeProfileGrowth, PreservesDirectOverlayPhysicsAndInheritsProfileDuringGrowth){
    const auto& carrier=GetParam();AxoneNodeStorageProfileSpec specification;specification.name="AxoneUniform_"+carrier.id;
    const auto profile=RegisterAxoneNodeStorageProfile(storage,environment,specification);
    auto dataset=Take<NDatasetMatrix>("NDatasetMatrix","Source");dataset->NumSamples=1;dataset->NumFeatures=1;dataset->MaxSpikesPerFeature=4;
    dataset->PulseGeneratorClassName="NPulseGeneratorTransit";MDMatrix<double> pattern;pattern.Assign(4,1,0.);
    const auto target=NmsdkTests::AxoneHistoricalTargets().front();for(int i=0;i<4;++i)pattern(i,0)=target.isi[i];
    MDMatrix<int> labels;labels.Assign(1,1,1);dataset->MatrixData=pattern;dataset->MatrixClasses=labels;dataset->Iteration=0;
    dataset->Delay=2.;dataset->AdvanceSampleAfterBurst=false;dataset->LoopSamples=false;dataset->StateGeneration=1;dataset->TimeGeneration=1.;dataset->Build();
    auto source=dataset->GetComponentL<NPulseGeneratorTransit>("Generator1",true);ASSERT_TRUE(source);
    source->Amplitude=1.;source->PulseLength=.001;source->FrequencyDeviation=0.;source->UseTransitSignal=false;source->UsePatternOutput=false;
    auto control=Take<NAxoneCommon>(carrier.image,"Control");auto inherited=Take<NAxoneCommon>(carrier.image,"Profile");
    const auto configure=[&](UEPtr<NAxoneCommon> axon,bool useImage){
        if(auto chain=dynamic_pointer_cast<NAxoneChain>(axon)){chain->NumSegments=3;chain->LTZoneClassName=profile.ltZoneClass;if(useImage)chain->MembraneClassName=profile.membraneClass;}
        if(auto chain=dynamic_pointer_cast<NAxoneChainAndDelay>(axon)){chain->NumNodes=3;chain->InternodeDelayTime=.002;chain->LTZoneClassName=profile.ltZoneClass;if(useImage)chain->MembraneClassName=profile.membraneClass;}
        axon->Build();if(!useImage)for(int i=1;i<=3;++i){auto soma=axon->GetComponentL<NPulseMembrane>("Segment"+std::to_string(i)+".Soma",true);Need(bool(soma),"uniform_overlay_soma");
            auto exc=dynamic_cast<NPulseChannel*>(soma->GetPosChannel(0));auto inh=dynamic_cast<NPulseChannel*>(soma->GetNegChannel(0));Need(exc && inh,"uniform_overlay_channels");exc->Capacity=25e-12;inh->Capacity=25e-12;}
    };configure(control,false);configure(inherited,true);
    ASSERT_TRUE(model->CreateLink("Source.Generator1","Output","Control","Input"));ASSERT_TRUE(model->CreateLink("Source.Generator1","Output","Profile","Input"));
    const auto initMarker=model->OperationFailureSequence();model->Init();model->Reset();ASSERT_FALSE(model->HasOperationFailureSince(initMarker));CheckNodes(inherited,3);
    const NmsdkTools::ModelBoundarySources ports{{&source->Output,"source"}};
    const auto before=NmsdkTools::IdentifyModel(inherited,ports),reference=NmsdkTools::IdentifyModel(control,ports);
    ASSERT_TRUE(before["valid"].toBool());ASSERT_TRUE(reference["valid"].toBool());ASSERT_EQ(Normalized(before,profile),Normalized(reference,profile));
    const auto capture=[&](const char* name,int nodes,bool requireEqual){
        environment->GetTime().SetTime(0);model->Reset();std::ostringstream csv;csv.imbue(std::locale::classic());csv<<std::setprecision(17)<<"tick,time,source,control,profile";
        for(int i=1;i<=3;++i)csv<<",control_node"<<i<<",control_node"<<i<<"_soma,control_node"<<i<<"_lt";
        for(int i=1;i<=nodes;++i)csv<<",node"<<i<<",node"<<i<<"_soma,node"<<i<<"_lt";
        csv<<'\n';std::vector<double> input,output;bool equal=true,prefixEqual=true;
        const auto scalar=[](const MDMatrix<double>& value){Need(value.GetSize()==1 && std::isfinite(value(0,0)),"uniform_nonfinite_sample");return value(0,0);};
        const auto values=[&](UEPtr<NAxoneSegment> node){
            auto soma=node->GetComponentL<NPulseMembrane>("Soma",true);auto zone=node->GetComponentL<NPulseLTZone>("LTZone",true);Need(soma && zone,"uniform_capture_children");
            std::array<double,3> result{scalar(node->Output.GetData()),scalar(soma->SumPotential.GetData()),zone->GetNeuralPotential()};
            for(double value:result)Need(std::isfinite(value),"uniform_nonfinite_node_state");return result;
        };
        const auto marker=model->OperationFailureSequence();
        for(unsigned tick=0;tick<=EndTick;++tick){model->Calculate();Need(!model->HasOperationFailureSince(marker),"uniform_native_calculation");
            const double time=environment->GetTime().GetDoubleTime();Need(std::abs(time-double(tick)/Frequency)<=1e-12,"uniform_native_clock");
            const double a=scalar(source->Output.GetData()),b=scalar(control->Output.GetData()),c=scalar(inherited->Output.GetData());
            input.push_back(a);output.push_back(c);equal=equal && b==c;csv<<tick<<','<<time<<','<<a<<','<<b<<','<<c;
            std::array<std::array<double,3>,3> controlValues;
            for(int i=1;i<=3;++i){controlValues[i-1]=values(control->GetComponentL<NAxoneSegment>("Segment"+std::to_string(i),true));
                for(double value:controlValues[i-1])csv<<','<<value;}
            for(int i=1;i<=nodes;++i){const auto actual=values(inherited->GetComponentL<NAxoneSegment>("Segment"+std::to_string(i),true));
                for(double value:actual)csv<<','<<value;if(i<=3)prefixEqual=prefixEqual && actual==controlValues[i-1];}
            csv<<'\n';environment->IncreaseModelTimeByStep();}
        Save(carrier.id,std::string(name)+".csv",QByteArray::fromStdString(csv.str()));
        const auto inputEvents=ExtractAxonePulseEvents(input,.5),outputEvents=ExtractAxonePulseEvents(output,.5);
        EXPECT_EQ(inputEvents.size(),4);EXPECT_TRUE(prefixEqual);if(requireEqual){EXPECT_TRUE(equal);EXPECT_EQ(outputEvents.size(),4);}
        return QJsonObject{{"samples",int(input.size())},{"source_events",int(inputEvents.size())},{"output_events",int(outputEvents.size())},
            {"control_waveform_equal",equal},{"prefix_waveforms_equal",prefixEqual}};
    };
    const auto baseline=capture("before",3,true);std::vector<UEPtr<NAxoneSegment>> oldNodes;
    for(int i=1;i<=3;++i)oldNodes.push_back(inherited->GetComponentL<NAxoneSegment>("Segment"+std::to_string(i),true));
    const auto growthMarker=inherited->OperationFailureSequence();
    if(auto chain=dynamic_pointer_cast<NAxoneChain>(inherited))chain->NumSegments=7;
    if(auto chain=dynamic_pointer_cast<NAxoneChainAndDelay>(inherited))chain->NumNodes=7;
    inherited->Build();ASSERT_TRUE(inherited->IsReady());ASSERT_FALSE(inherited->HasOperationFailureSince(growthMarker));
    for(int i=1;i<=3;++i)EXPECT_EQ(inherited->GetComponentL<NAxoneSegment>("Segment"+std::to_string(i),true),oldNodes[i-1]);
    environment->GetTime().SetTime(0);const auto grownInitMarker=model->OperationFailureSequence();model->Init();model->Reset();
    ASSERT_TRUE(model->IsReady() && model->IsInit());ASSERT_FALSE(model->HasOperationFailureSince(grownInitMarker));CheckNodes(inherited,7);
    const auto after=NmsdkTools::IdentifyModel(inherited,ports);ASSERT_TRUE(after["valid"].toBool());const auto grown=capture("after",7,false);
    Save(carrier.id,"result.json",QJsonDocument(QJsonObject{{"kind","axone_uniform_node_growth"},{"schema_version",1},
        {"carrier",QString::fromStdString(carrier.image)},{"baseline",baseline},{"grown",grown},{"initial_profile_identity",before},
        {"direct_overlay_identity",reference},{"grown_identity",after},{"training_performed",false},{"connected_receiver_edit",false}}).toJson());
}
INSTANTIATE_TEST_SUITE_P(P2UniformAxoneNodes,AxoneNodeProfileGrowth,
    ::testing::Values(Carrier{"NAxoneChain","chain"},Carrier{"NAxoneChainAndDelay","chain_delay"}),
    [](const ::testing::TestParamInfo<Carrier>& info){return info.param.id;});
}

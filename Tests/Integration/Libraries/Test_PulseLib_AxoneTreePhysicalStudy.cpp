#include <gtest/gtest.h>
#include "NAxoneTreeChain.h"
#include "NDatasetMatrix.h"
#include "NPulseChannel.h"
#include "NPulseGenerator.h"
#include "NPulseLTZone.h"
#include "TimeLearner/AxoneNodeStorageProfile.h"
#include "TimeLearner/ModelIdentity.h"
#include "TimeLearner/NativeCalculationPolicy.h"
#include "../../../Rdk/Core/Engine/UExceptionLogger.h"
#include "../Support/AxoneStudyArtifacts.h"
#include "../Support/ConsoleLikeInit.h"
#include "AxoneHistoricalTargets.inc"
#include <QFile>
#include <QDir>
#include <QJsonArray>
#include <algorithm>
#include <bit>
#include <cmath>
#include <cstdint>
#include <exception>
#include <functional>
#include <iomanip>
#include <locale>
#include <map>
#include <optional>
#include <set>
#include <sstream>
#include <vector>

namespace {
using namespace RDK;using namespace NMSDK;using namespace NMSDK::TimeLearner;
void Need(bool value,const char* reason){if(!value)throw std::runtime_error(reason);}
double Scalar(const MDMatrix<double>& value){Need(value.GetSize()==1 && std::isfinite(value(0,0)),"tree_physical_invalid_scalar");return value(0,0);}
bool Bits(double a,double b){return std::bit_cast<std::uint64_t>(a)==std::bit_cast<std::uint64_t>(b);}
QJsonArray Numbers(const std::vector<double>& values){QJsonArray a;for(double v:values)a.append(v);return a;}
struct StudyCase {std::string id,kind;int span;unsigned frequency;bool grow=false;};
std::vector<StudyCase> Cases(){
    std::vector<StudyCase> result;
    for(const std::string kind:{"chain","chain_delay","mixed"})for(int span:{25,480})for(unsigned f:{20000u,40000u})
        result.push_back({kind+"_span"+std::to_string(span)+"_f"+std::to_string(f),kind,span,f,false});
    for(const std::string kind:{"chain","chain_delay"})for(unsigned f:{20000u,40000u})
        result.push_back({kind+"_growth_span25_f"+std::to_string(f),kind,25,f,true});
    return result;
}
struct Section {std::string id,parent,carrier;int count=1,tap=0;double firstDelay=.002;};
std::vector<Section> Sections(const StudyCase& c,bool grown=false){
    if(c.kind=="mixed")return {{"Root","","NAxoneChain",1,0},
        {"Leaf1","Root","NAxoneChainAndDelay",3,1,.027},{"Leaf2","Root","NAxoneChainAndDelay",3,1,.02275},
        {"Leaf3","Root","NAxoneChainAndDelay",3,1,.01465},{"Leaf4","Root","NAxoneChainAndDelay",3,1,.002}};
    const std::string carrier=c.kind=="chain"?"NAxoneChain":"NAxoneChainAndDelay";
    return {{"Root","",carrier,2,0},{"Left","Root",carrier,grown?7:3,1},{"Right","Root",carrier,2,2}};
}
std::map<std::string,std::string> Ports(const StudyCase& c){
    if(c.kind=="mixed")return {{"main","Leaf4"},{"p1","Leaf1"},{"p2","Leaf2"},{"p3","Leaf3"},{"p4","Leaf4"},{"trunk","Root"}};
    return {{"left","Left"},{"main","Left"},{"right","Right"},{"trunk","Root"}};
}
std::string Topology(const StudyCase& c,bool grown=false){
    QJsonArray sections;QJsonObject ports;
    for(const auto& s:Sections(c,grown)){
        QJsonObject section{{"id",QString::fromStdString(s.id)},{"parent",QString::fromStdString(s.parent)},
            {"carrier",QString::fromStdString(s.carrier)},{"segments",s.count},{"attach_segment",s.tap}};
        if(s.carrier=="NAxoneChainAndDelay")section["internode_delay_s"]=.002;sections.append(section);
    }
    for(const auto& p:Ports(c))ports[QString::fromStdString(p.first)]=QString::fromStdString(p.second);
    return QJsonDocument(QJsonObject{{"schema_version",1},{"sections",sections},{"ports",ports},{"output_port","main"}}).toJson(QJsonDocument::Compact).toStdString();
}
struct SignalPair {std::string treeName,explicitName;std::function<double()> treeValue,explicitValue;bool binary=false;};
struct Window {std::vector<std::string> columns;std::vector<std::vector<double>> values;QJsonObject summary;};
class AxoneTreePhysicalStudy:public ::testing::Test,public ::testing::WithParamInterface<StudyCase>{
protected:
    UEPtr<UStorage> storage;UEPtr<UEnvironment> env;UEPtr<UNet> model;UEPtr<NDatasetMatrix> dataset;
    UEPtr<NPulseGeneratorTransit> source;UEPtr<NAxoneTreeChain> tree;UEPtr<UExceptionLogger> logger;
    std::map<std::string,UEPtr<NAxoneCommon>> explicitSections;
    RegisteredAxoneNodeStorageProfile profile;ULongTime oldTime=0;unsigned oldMask=0;
    void SetUp()override{
        const auto& core=NmsdkTests::InitEngineForPulseLibTests();storage=core.storage;env=core.environment;
        ASSERT_TRUE(storage);ASSERT_TRUE(env);oldTime=env->GetTime().GetTime();env->DestroyModel();env->SetUseIndTimeStepFlag(false);
        ASSERT_TRUE(env->CreateModel("NModel"));model=dynamic_pointer_cast<UNet>(env->GetModel());ASSERT_TRUE(model);
        model->SetGlobalTimeStep(GetParam().frequency);env->GetTime().SetTime(0);
        logger=UEPtr<UExceptionLogger>(env->GetLogger().Get());ASSERT_TRUE(logger);oldMask=logger->GetDebugSysEventsMask();
        logger->SetDebugSysEventsMask(oldMask & ~unsigned(RDK_SYS_DEBUG_PROPERTIES));
    }
    void TearDown()override{
        if(logger)logger->SetDebugSysEventsMask(oldMask);if(model)model->BreakLinks();
        if(env){env->DestroyModel();env->GetTime().SetTime(oldTime);}
    }
    template<class T> UEPtr<T> Take(const std::string& image,const std::string& name){
        auto object=dynamic_pointer_cast<T>(storage->TakeObject(image));Need(bool(object),"tree_physical_factory");
        object->Name=name;object->SetEnvironment(env);object->UnInit();object->SetGlobalTimeStep(GetParam().frequency);
        UEPtr<UContainer> base(object.Get());Need(model->AddComponent(base)!=ForbiddenId,"tree_physical_attach");return object;
    }
    static void Built(UContainer* object){const auto marker=object->OperationFailureSequence();object->Build();
        Need(object->IsReady() && !object->HasOperationFailureSince(marker),"tree_physical_build_failure");}
    void Configure(NAxoneCommon* object,const Section& s){
        if(auto chain=dynamic_cast<NAxoneChain*>(object)){
            chain->NumSegments=s.count;chain->MembraneClassName=profile.membraneClass;chain->LTZoneClassName=profile.ltZoneClass;
        }else if(auto chain=dynamic_cast<NAxoneChainAndDelay*>(object)){
            chain->NumNodes=s.count;chain->InternodeDelayTime=.002;chain->MembraneClassName=profile.membraneClass;chain->LTZoneClassName=profile.ltZoneClass;
        }else Need(false,"tree_physical_unknown_carrier");
        Built(object);
        if(s.carrier=="NAxoneChainAndDelay"){
            auto delay=object->GetComponentL<NAxoneDelay>("Delay1",true);Need(bool(delay),"tree_physical_first_delay_missing");delay->DelayTime=s.firstDelay;
        }
    }
    void Initialize(){
        const auto marker=model->OperationFailureSequence();model->Init();model->Reset();
        Need(model->IsReady() && model->IsInit() && !model->HasOperationFailureSince(marker),"tree_physical_init_failure");
    }
    static UIProperty* Property(UContainer* object,const std::string& path){
        const auto dot=path.rfind('.');Need(dot!=std::string::npos,"tree_physical_invalid_property_path");
        auto owner=object->GetComponentL(path.substr(0,dot),true);Need(bool(owner),"tree_physical_property_owner");
        const auto property=owner->FindProperty(path.substr(dot+1));Need(bool(property),"tree_physical_property_missing");return property.Get();
    }
    static double Read(UIProperty* property){
        if(auto p=dynamic_cast<UVBaseDataProperty<double>*>(property)){const double v=p->GetData();Need(std::isfinite(v),"tree_physical_nonfinite");return v;}
        if(auto p=dynamic_cast<UVBaseDataProperty<MDMatrix<double>>*>(property))return Scalar(p->GetData());
        throw std::runtime_error("tree_physical_unsupported_trace_property");
    }
    std::vector<SignalPair> Pairs(bool grown){
        std::vector<SignalPair> result;
        const auto add=[&](const std::string& label,const std::string& a,const std::string& b,bool binary){
            const auto left=Property(model.Get(),a),right=Property(model.Get(),b);
            result.push_back({"tree_"+label,"explicit_"+label,[left]{return Read(left);},[right]{return Read(right);},binary});};
        for(const auto& s:Sections(GetParam(),grown)){
            const auto a="Tree."+s.id,b="Explicit"+s.id;
            add(s.id+"_input",a+".Input",b+".Input",true);add(s.id+"_output",a+".Output",b+".Output",true);
            for(int i=1;i<=s.count;++i){
                const auto suffix=".Segment"+std::to_string(i),label=s.id+"_node"+std::to_string(i);
                for(const auto& p:std::vector<std::pair<std::string,bool>>{{"Input",true},{"Output",true},{"Soma.SumPotential",false},
                    {"LTZone.Potential",false},{"LTZone.Output",true},{"Inertial.Output",false}})
                    add(label+"_"+(p.first=="Input"?"input":p.first=="Output"?"output":p.first=="Soma.SumPotential"?"membrane":
                        p.first=="LTZone.Potential"?"decision":p.first=="LTZone.Output"?"lt_output":"inertial"),a+suffix+"."+p.first,b+suffix+"."+p.first,p.second);
                auto treeZone=model->GetComponentL<NPulseLTZoneCommon>(a+suffix+".LTZone",true);
                auto explicitZone=model->GetComponentL<NPulseLTZoneCommon>(b+suffix+".LTZone",true);Need(treeZone && explicitZone,"tree_physical_lt_input_missing");
                result.push_back({"tree_"+label+"_lt_input","explicit_"+label+"_lt_input",
                    [treeZone]{return treeZone->GetNeuralPotential();},[explicitZone]{return explicitZone->GetNeuralPotential();},false});
            }
            if(s.carrier=="NAxoneChainAndDelay")for(int i=1;i<s.count;++i){
                const auto suffix=".Delay"+std::to_string(i),label=s.id+"_delay"+std::to_string(i);
                add(label+"_input",a+suffix+".Input",b+suffix+".Input",true);
                add(label+"_output",a+suffix+".Output",b+suffix+".Output",true);
            }
        }
        for(const auto& port:Ports(GetParam()))add("port_"+port.first,"Tree."+port.first,"Explicit"+port.second+".Output",true);
        add("main_output","Tree.Output","Explicit"+Ports(GetParam()).at("main")+".Output",true);
        return result;
    }
    void CheckNodeProfile(bool grown){
        for(const auto& s:Sections(GetParam(),grown))for(int i=1;i<=s.count;++i)for(const auto& prefix:{"Tree."+s.id,"Explicit"+s.id}){
            const auto path=prefix+".Segment"+std::to_string(i);auto node=model->GetComponentL<NAxoneSegment>(path,true);
            auto zone=model->GetComponentL<NPulseLTZone>(path+".LTZone",true);Need(node && zone && node->IsReady() && node->IsInit() &&
                zone->IsReady() && zone->IsInit() && node->GetTimeStep()==GetParam().frequency && zone->GetTimeStep()==GetParam().frequency,"tree_physical_profile_node");
            Need(node->Soma && node->LTZone && node->Inertial && node->PosGenerator &&
                node->Soma.Get()==model->GetComponentL(path+".Soma",true).Get() && node->LTZone.Get()==zone.Get() &&
                node->Inertial.Get()==model->GetComponentL(path+".Inertial",true).Get() &&
                node->PosGenerator.Get()==model->GetComponentL(path+".PosGenerator",true).Get(),"tree_physical_stale_native_node_cache");
            auto exc=dynamic_cast<NPulseChannel*>(node->Soma->GetPosChannel(0));auto inh=dynamic_cast<NPulseChannel*>(node->Soma->GetNegChannel(0));
            Need(exc==model->GetComponentL(path+".Soma.ExcChannel",true).Get() &&
                inh==model->GetComponentL(path+".Soma.InhChannel",true).Get(),"tree_physical_stale_native_channel_cache");
            Need(exc && inh && exc->Capacity.GetData()==25e-12 && inh->Capacity.GetData()==25e-12 &&
                zone->TimeConstant.GetData()==.00144 && zone->Threshold.GetData()==.02 && zone->ThresholdOff.GetData()==0. &&
                zone->UseLTZIntegtation.GetData() && zone->UseSpikeStabilizer.GetData(),"tree_physical_profile_drift");
        }
    }
    Window Capture(NmsdkTests::AxoneStudyArtifacts& files,const std::string& phase,bool grown){
        const auto& c=GetParam();env->GetTime().SetTime(0);dataset->StateGeneration=2;model->Reset();CheckNodeProfile(grown);
        RequireNativeCalculationScheduleAncestors(*model);std::set<UContainer*> scheduleNodes;
        RequireNativeCalculationScheduleTree(*model,scheduleNodes);Need(dataset->StateGeneration.GetData()==2,"tree_physical_source_mode_reset");
        const auto before=NmsdkTools::IdentifyModel(model.Get());Need(before["valid"].toBool(),"tree_physical_identity_invalid");
        files.Json(phase+"-model.json",before);const auto pairs=Pairs(grown);Window window;window.columns={"tick","time","source","tree_input"};
        for(const auto& p:pairs){window.columns.push_back(p.treeName);window.columns.push_back(p.explicitName);}
        std::vector<std::size_t> binaryColumns{2,3};
        for(std::size_t i=0;i<pairs.size();++i)if(pairs[i].binary){binaryColumns.push_back(4+2*i);binaryColumns.push_back(5+2*i);}
        std::map<std::string,unsigned> fronts;std::vector<bool> high(binaryColumns.size(),false);
        std::ostringstream csv;csv.imbue(std::locale::classic());csv<<std::setprecision(17);
        for(std::size_t i=0;i<window.columns.size();++i)csv<<(i?",":"")<<window.columns[i];csv<<'\n';
        std::vector<double> sourceTimes;std::optional<double> watermark;const auto marker=model->OperationFailureSequence();
        const unsigned last=c.frequency*3/2;
        std::exception_ptr failure;std::string failureReason;QJsonObject afterModel;
        try{for(unsigned tick=0;tick<=last;++tick){
            model->Calculate();Need(!model->HasOperationFailureSince(marker),"tree_physical_calculation_failure");
            const double time=env->GetTime().GetDoubleTime();Need(std::abs(time-double(tick)/c.frequency)<=1e-12,"tree_physical_clock_drift");
            std::vector<double> row{double(tick),time,Scalar(source->Output.GetData()),Scalar(tree->Input.GetData())};
            bool equal=Bits(row[2],row[3]) && (row[2]==0. || row[2]==1.);
            for(const auto& p:pairs){const double a=p.treeValue(),b=p.explicitValue();Need(std::isfinite(a) && std::isfinite(b),"tree_physical_nonfinite_paired_signal");row.push_back(a);row.push_back(b);
                equal=equal && Bits(a,b) && (!p.binary || a==0. || a==1.);}
            for(std::size_t i=0;i<binaryColumns.size();++i){const auto column=binaryColumns[i];const bool now=row[column]==1.;
                if(now && !high[i])++fronts[window.columns[column]];high[i]=now;}
            for(std::size_t i=0;i<row.size();++i)csv<<(i?",":"")<<row[i];csv<<'\n';window.values.push_back(std::move(row));
            Need(equal,"tree_physical_paired_signal_mismatch");
            const auto& history=source->OutputPulseTimes.GetData();Need(history.GetRows()==1,"tree_physical_source_history_shape");
            std::optional<double> previous;
            for(int i=0;i<history.GetCols();++i){const double event=history(0,i);Need(std::isfinite(event) && event<=time &&
                (!previous || event>*previous),"tree_physical_source_history_order");if(!watermark || event>*watermark)sourceTimes.push_back(event);previous=event;}
            if(previous && (!watermark || *previous>*watermark))watermark=previous;
            env->IncreaseModelTimeByStep();
        }
        Need(window.values.size()==last+1 && sourceTimes.size()==4 && fronts["source"]==4 &&
            std::none_of(high.begin(),high.end(),[](bool v){return v;}),"tree_physical_incomplete_source_window");
        for(const auto& s:Sections(c,grown))Need(fronts["tree_"+s.id+"_output"]>0,"tree_physical_equivalence_has_silent_terminal");
        CheckNodeProfile(grown);afterModel=NmsdkTools::IdentifyModel(model.Get());Need(afterModel==before,"tree_physical_model_changed_in_window");
        }catch(const std::exception& error){failure=std::current_exception();failureReason=error.what();}
        catch(...){failure=std::current_exception();failureReason="tree_physical_unknown_failure";}
        files.Write(phase+".csv",QByteArray::fromStdString(csv.str()));
        if(afterModel.isEmpty())afterModel=NmsdkTools::IdentifyModel(model.Get());files.Json(phase+"-model-after.json",afterModel);
        QJsonArray columns;for(const auto& name:window.columns)columns.append(QString::fromStdString(name));
        QJsonObject counts;for(const auto column:binaryColumns)counts[QString::fromStdString(window.columns[column])]=int(fronts[window.columns[column]]);
        window.summary={{"phase",QString::fromStdString(phase)},{"samples",int(window.values.size())},{"columns",columns},
            {"source_times",Numbers(sourceTimes)},{"front_counts",counts},{"source_state_generation_begin",2},
            {"source_state_generation_end",dataset->StateGeneration.GetData()},{"complete",!failure},
            {"failure",QString::fromStdString(failureReason)},{"all_paired_signals_binary64_equal",!failure},
            {"nontrivial_section_terminals",!failure},{"native_node_caches_match_membership",!failure},{"model_unchanged",afterModel==before}};
        files.Json(phase+"-observation.json",window.summary);if(failure)std::rethrow_exception(failure);return window;
    }
};
TEST_P(AxoneTreePhysicalStudy,ComparesEveryNodeAndPreservesQuietGrowth){
    const auto c=GetParam();NmsdkTests::AxoneStudyArtifacts files("AxoneTreePhysicalStudy/"+c.id);
    QJsonObject report{{"kind","axone_tree_physical_equivalence_study"},{"schema_version",1},{"id",QString::fromStdString(c.id)},
        {"complete",false},{"training_performed",false},{"classification_evaluated",false},{"growth",c.grow}};
    try{
        const auto configPath=QDir(QString::fromUtf8(NMSDK_AXONE_CORPUS_ROOT)).filePath("Bin/Configs/SpikeSamples/StructTrain/AxoneTimeLearner/P2/tree-physical-equivalence-v1/conditions.json");
        QFile file(configPath);Need(file.open(QIODevice::ReadOnly),"tree_physical_condition_missing");const auto configRaw=file.readAll();
        QJsonParseError error;const auto config=QJsonDocument::fromJson(configRaw,&error).object();Need(error.error==QJsonParseError::NoError &&
            config["kind"]==QJsonValue("axone_tree_physical_equivalence_conditions") && config["schema_version"].toInt()==1 &&
            config["node_capacity_f"].toDouble()==25e-12 && config["node_lt_time_constant_s"].toDouble()==.00144 &&
            config["source_amplitude"].toDouble()==1. && config["source_width_s"].toDouble()==.001 &&
            config["duration_s"].toDouble()==1.5 && config["cases"].toArray().size()==16,"tree_physical_condition_invalid");
        QJsonObject condition;for(const auto& item:config["cases"].toArray())if(item.toObject()["id"]==QString::fromStdString(c.id)){
            Need(condition.isEmpty(),"tree_physical_duplicate_case");condition=item.toObject();}
        Need(!condition.isEmpty() && condition["frequency_hz"].toInt()==int(c.frequency) && condition["span_ms"].toInt()==c.span &&
            condition["topology_kind"]==QString::fromStdString(c.kind) && condition["grow_left"].isBool() && condition["grow_left"].toBool()==c.grow &&
            condition["topology_before"].toObject()==QJsonDocument::fromJson(QByteArray::fromStdString(Topology(c))).object(),"tree_physical_case_changed");
        if(c.grow)Need(condition["topology_after"].toObject()==QJsonDocument::fromJson(QByteArray::fromStdString(Topology(c,true))).object(),"tree_physical_growth_changed");
        files.Write("condition.json",configRaw,false);
        AxoneNodeStorageProfileSpec spec;spec.name="AxoneTreePhysical_v1_f"+std::to_string(c.frequency);spec.frequencyHz=c.frequency;
        profile=RegisterAxoneNodeStorageProfile(storage,env,spec);
        dataset=Take<NDatasetMatrix>("NDatasetMatrix","Source");dataset->NumSamples=1;dataset->NumFeatures=1;dataset->MaxSpikesPerFeature=4;
        dataset->PulseGeneratorClassName="NPulseGeneratorTransit";MDMatrix<double> pattern;pattern.Assign(4,1,0.);
        bool found=false;for(const auto& target:NmsdkTests::AxoneHistoricalTargets())if(target.spanMs==c.span){for(int i=0;i<4;++i)pattern(i,0)=target.isi[i];found=true;}
        Need(found && condition["source_isi_s"].toArray().size()==4,"tree_physical_historical_target_missing");
        for(int i=0;i<4;++i)Need(condition["source_isi_s"].toArray()[i].toDouble()==pattern(i,0),"tree_physical_declared_source_changed");
        MDMatrix<int> labels;labels.Assign(1,1,1);dataset->MatrixData=pattern;dataset->MatrixClasses=labels;
        dataset->Iteration=0;dataset->Delay=2.;dataset->AdvanceSampleAfterBurst=false;dataset->LoopSamples=false;dataset->StateGeneration=2;Built(dataset.Get());
        source=dataset->GetComponentL<NPulseGeneratorTransit>("Generator1",true);Need(bool(source),"tree_physical_generator_missing");
        source->Amplitude=1.;source->PulseLength=.001;source->FrequencyDeviation=0.;source->Delay=0.;source->UseTransitSignal=false;source->UsePatternOutput=false;
        tree=Take<NAxoneTreeChain>("NAxoneTreeChain","Tree");tree->Topology=Topology(c);Built(tree.Get());
        for(const auto& s:Sections(c)){
            auto member=tree->GetComponentL<NAxoneCommon>(s.id,true);Need(bool(member),"tree_physical_section_missing");Configure(member.Get(),s);
            auto explicitMember=Take<NAxoneCommon>(s.carrier,"Explicit"+s.id);Configure(explicitMember.Get(),s);explicitSections[s.id]=explicitMember;
        }
        Need(model->CreateLink("Source.Generator1","Output","Tree","Input"),"tree_physical_source_link");
        Need(model->CreateLink("Source.Generator1","Output","ExplicitRoot","Input"),"tree_physical_explicit_source_link");
        for(const auto& s:Sections(c))if(!s.parent.empty())Need(model->CreateLink("Explicit"+s.parent+".Segment"+std::to_string(s.tap),
            "Output","Explicit"+s.id,"Input"),"tree_physical_explicit_branch_link");
        Initialize();std::map<std::string,UIProperty*> portPointers;
        for(const auto& p:Ports(c)){portPointers[p.first]=tree->FindProperty(p.first).Get();Need(portPointers[p.first]!=nullptr,"tree_physical_port_missing");}
        const auto before=Capture(files,"before",false);QJsonArray windows{before.summary};
        if(c.grow){
            struct OldMember {std::string path;UContainer* pointer;UModuleLifecycleObservation lifetime;};std::vector<OldMember> members;
            std::function<void(UContainer*,const std::string&)> remember=[&](UContainer* node,const std::string& path){
                Need(node!=nullptr,"tree_physical_missing_old_member");members.push_back({path,node,node->ObserveLifecycle()});
                std::vector<NameT> names;node->GetComponentsList(names);for(const auto& name:names)remember(node->GetComponent(name,true).Get(),path.empty()?name:path+"."+name);
            };remember(model.Get(),"");
            tree->Topology=Topology(c,true);Built(tree.Get());
            const auto grown=Sections(c,true);for(const auto& s:grown)if(s.id=="Left")Configure(explicitSections.at("Left").Get(),s);
            Initialize();for(const auto& old:members)Need(old.lifetime.IsAlive() &&
                (old.path.empty()?model.Get():model->GetComponentL(old.path,true).Get())==old.pointer,"tree_physical_old_node_or_child_replaced");
            for(const auto& port:portPointers)Need(tree->FindProperty(port.first).Get()==port.second,"tree_physical_port_endpoint_replaced");
            const auto after=Capture(files,"after",true);windows.append(after.summary);std::map<std::string,std::size_t> positions;
            for(std::size_t i=0;i<after.columns.size();++i)positions[after.columns[i]]=i;
            Need(before.values.size()==after.values.size(),"tree_physical_growth_window_size");unsigned compared=0;
            for(std::size_t column=0;column<before.columns.size();++column){const auto& name=before.columns[column];
                if(name=="tree_Left_output" || name=="explicit_Left_output" || name=="tree_main_output" || name=="explicit_main_output" ||
                    name=="tree_port_left" || name=="explicit_port_left" || name=="tree_port_main" || name=="explicit_port_main")continue;
                Need(positions.count(name)==1,"tree_physical_old_trace_missing");++compared;
                for(std::size_t tick=0;tick<before.values.size();++tick)Need(Bits(before.values[tick][column],after.values[tick][positions.at(name)]),"tree_physical_old_prefix_changed");
            }
            report["old_nodes_and_port_endpoints_preserved"]=true;report["unchanged_prefix_trace_columns"]=int(compared);
        }
        report["complete"]=true;report["windows"]=windows;report["frequency_hz"]=int(c.frequency);report["span_ms"]=c.span;
        report["topology_kind"]=QString::fromStdString(c.kind);report["logger_system_mask"]=double(logger->GetDebugSysEventsMask());files.Finish(report);
    }catch(const std::exception& error){report["failure"]=QString::fromUtf8(error.what());files.Finish(report);throw;}
}
INSTANTIATE_TEST_SUITE_P(A2Physical,AxoneTreePhysicalStudy,::testing::ValuesIn(Cases()),
    [](const ::testing::TestParamInfo<StudyCase>& info){return info.param.id;});
}

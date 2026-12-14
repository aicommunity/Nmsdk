// Included after the existing native composite fixture and policy foundation.
#include "DendriticMainTrainingPlan.h"
namespace {
const QString DendriticMainBase="Bin/Configs/SpikeSamples/StructTrain/AxoneTimeLearner";
QJsonObject DendriticMainRead(const QDir& root,const QString& relative){
    Require(!relative.contains("..") && !relative.contains('\\') && !QDir::isAbsolutePath(relative),"main_dendritic_path");
    QFile f(root.filePath(relative));Require(f.open(QIODevice::ReadOnly),"main_dendritic_open");QJsonParseError e;
    const auto d=QJsonDocument::fromJson(f.readAll(),&e);Require(e.error==QJsonParseError::NoError && d.isObject(),"main_dendritic_json");return d.object();
}
QJsonObject DendriticMainDeclared(const QDir& root,const QJsonObject& r){
    const auto path=r["workspace_path"].toString();Require(path.startsWith(DendriticMainBase+"/"),"main_dendritic_source_scope");
    QFile f(root.filePath(path));Require(f.open(QIODevice::ReadOnly),"main_dendritic_source_open");const auto raw=f.readAll().replace("\r\n","\n");
    Require(raw.size()==r["canonical_lf_bytes"].toInt() && QString::fromLatin1(QCryptographicHash::hash(raw,QCryptographicHash::Sha256).toHex())==r["canonical_lf_sha256"],
        "main_dendritic_source_changed");return DendriticMainRead(root,path);
}
void DendriticMainPrerequisite(const QDir& data,const QJsonObject& record,bool native){
    const auto relative=record["archive_relative"].toString();Require(relative.startsWith("Seals/") && relative.endsWith("/pointer.archive.json") &&
        !relative.contains("..") && !relative.contains('\\'),"main_dendritic_prerequisite_path");
    if(native)Require(relative.startsWith("Seals/main-dendritic-admission-full-"),"main_dendritic_full_admission_required");
    else Require(relative=="Seals/dendritic-policy-full-8bc08af9-01-analysis-01/pointer.archive.json","main_dendritic_policy_analysis_required");
    QFile f(data.filePath(relative));Require(f.open(QIODevice::ReadOnly),"main_dendritic_prerequisite_open");const auto raw=f.readAll();
    Require(QString::fromLatin1(QCryptographicHash::hash(raw,QCryptographicHash::Sha256).toHex())==record["sha256"],"main_dendritic_prerequisite_changed");
    const auto value=QJsonDocument::fromJson(raw).object(),s=value["status"].toObject();
    Require(value["archive_id"]==QJsonValue("7d37d9df-beda-4bdd-9cc2-7068e364f154") && value["volume_serial"]==QJsonValue("CC129017"),
        "main_dendritic_prerequisite_storage");
    if(native){const auto process=s["process_evidence"].toObject();
        Require(s["role"]==QJsonValue("native") && s["complete"]==QJsonValue(true) && s["native_checks_passed"]==QJsonValue(true) &&
            s["process_closure"]==QJsonValue("bound_windows_job_closed") && process["runtime_provenance"]==QJsonValue("loaded_files_captured") &&
            process["cooperative_capture"]==QJsonValue("completed"),"main_dendritic_closed_native_admission");}
    else Require(s["role"]==QJsonValue("analysis") && s["analysis_complete"]==QJsonValue(true),"main_dendritic_closed_policy_analysis");
}
struct DendriticMainExample {QJsonObject config,input,corpus;};
DendriticMainExample DendriticMainSource(const std::string& id,bool runtime=false){
    const QDir root(QString::fromUtf8(NMSDK_AXONE_CORPUS_ROOT));DendriticMainExample e;
    if(runtime){const auto index=DendriticMainRead(root,DendriticMainBase+"/P4/main-dendritic-training-index.json");
        Require(index["kind"]==QJsonValue("dendritic_main_training_index") && index["schema_version"].toInt()==1 &&
            index["runtime_execution_allowed"]==QJsonValue(true),"main_dendritic_index_unbound");
        e.config=DendriticMainDeclared(root,index["configurations"].toObject()[QString::fromStdString(id)].toObject());}
    else e.config=DendriticMainRead(root,DendriticMainBase+"/P4/main-dendritic-training-source-v1/"+QString::fromStdString(id)+".json");
    e.input=DendriticMainDeclared(root,e.config["source_condition_record"].toObject());e.corpus=DendriticMainDeclared(root,e.config["corpus_record"].toObject());return e;
}
DendriticMainExample DendriticMainDomain(const std::string& id){auto e=DendriticMainSource(id);
    e.config["kind"]="dendritic_main_training_configuration";e.config["runtime_execution_allowed"]=true;
    e.config["execution_limits"]=QJsonObject{{"maximum_wall_seconds",86400.},{"maximum_retained_primary_bytes",double(256u*1024*1024)}};return e;}
TEST(P4DendriticPlan,AdmitsCanonicalClassic){const auto e=DendriticMainDomain("classic_span25_c25pf_ns_canonical_b128");
    const auto p=NmsdkTests::DecodeDendriticMainTrainingPlan(e.config,e.input,e.corpus);EXPECT_EQ(p.allocation.groups,21u);EXPECT_EQ(p.allocation.search,17u);}
TEST(P4DendriticPlan,AdmitsCanonicalBranchAliases){const auto e=DendriticMainDomain("branch_span25_c25pf_rs_canonical_b128");
    const auto p=NmsdkTests::DecodeDendriticMainTrainingPlan(e.config,e.input,e.corpus);EXPECT_EQ(p.attachments,(std::vector<int>{1,1,1,1}));EXPECT_TRUE(p.branch);}
TEST(P4DendriticPlan,AdmitsHeterogeneousMappedState){const auto e=DendriticMainDomain("branch_span480_c1000pf_ns_hetero_s00_b2048");
    const auto p=NmsdkTests::DecodeDendriticMainTrainingPlan(e.config,e.input,e.corpus);EXPECT_EQ(p.maximumLength,128u);EXPECT_EQ(p.allocation.search,337u);}
TEST(P4DendriticPlan,RejectsUnboundSource){const auto e=DendriticMainSource("classic_span25_c25pf_ns_canonical_b128");
    EXPECT_THROW(NmsdkTests::DecodeDendriticMainTrainingPlan(e.config,e.input,e.corpus),std::runtime_error);}
TEST(P4DendriticPlan,RejectsScalarBudgetConversion){auto e=DendriticMainDomain("classic_span25_c25pf_ns_canonical_b128");
    auto b=e.config["composite_budget"].toObject();b["search_logical_probes"]=124;e.config["composite_budget"]=b;
    EXPECT_THROW(NmsdkTests::DecodeDendriticMainTrainingPlan(e.config,e.input,e.corpus),std::runtime_error);}
TEST(P4DendriticPlan,RejectsTargetOnlyClaim){auto e=DendriticMainDomain("classic_span25_c25pf_ns_canonical_b128");
    auto p=e.config["effective_training_contract"].toObject();p["only_target_presented"]=true;e.config["effective_training_contract"]=p;
    EXPECT_THROW(NmsdkTests::DecodeDendriticMainTrainingPlan(e.config,e.input,e.corpus),std::runtime_error);}
TEST(P4DendriticPlan,RejectsBranchAllBankTrainingClaim){auto e=DendriticMainDomain("branch_span25_c25pf_ns_canonical_b128");
    auto p=e.config["effective_training_contract"].toObject();p["all_banks_receive_each_training_packet"]=true;e.config["effective_training_contract"]=p;
    EXPECT_THROW(NmsdkTests::DecodeDendriticMainTrainingPlan(e.config,e.input,e.corpus),std::runtime_error);}
TEST(P4DendriticPlan,RejectsChangedAnchor){auto e=DendriticMainDomain("classic_span25_c25pf_ns_canonical_b128");
    auto s=e.input["initial_state"].toObject();auto a=s["passive_attachments"].toArray();a[3]=2;s["passive_attachments"]=a;e.input["initial_state"]=s;
    EXPECT_THROW(NmsdkTests::DecodeDendriticMainTrainingPlan(e.config,e.input,e.corpus),std::runtime_error);}
TEST(P4DendriticPlan,RejectsChangedPhysicalBudget){auto e=DendriticMainDomain("classic_span25_c25pf_ns_canonical_b128");
    auto b=e.config["composite_budget"].toObject();b["physical_packet_limit"]=132;e.config["composite_budget"]=b;
    EXPECT_THROW(NmsdkTests::DecodeDendriticMainTrainingPlan(e.config,e.input,e.corpus),std::runtime_error);}

std::vector<std::string> DendriticMainIds(){std::vector<std::string> out;
    for(const auto method:{"classic","branch"})for(const auto span:{25,50,100,200,480})for(const auto cap:{"c1000pf","c25pf"})for(const auto norm:{"ns","rs"}){
        const std::string prefix=std::string(method)+"_span"+std::to_string(span)+"_"+cap+"_"+norm;
        for(const auto budget:{128,512,2048})out.push_back(prefix+"_canonical_b"+std::to_string(budget));
        for(int seed=0;seed<10;++seed)out.push_back(prefix+"_hetero_s0"+std::to_string(seed)+"_b2048");}
    return out;
}
template<class Owner> void RunDendriticMainTraining(const std::string& id){
    const auto e=DendriticMainSource(id,true);const auto p=NmsdkTests::DecodeDendriticMainTrainingPlan(e.config,e.input,e.corpus);
    Require(p.id==id && p.branch==NativeCompositeFixture<Owner>::branch,"main_dendritic_owner_family");
    const auto* output=std::getenv("TIMELEARNER_EXECUTION_OUTPUT");Require(output && *output,"main_dendritic_external_output");
    const QDir directory(QDir(QString::fromLocal8Bit(output)).filePath("DendriticMainTraining/"+QString::fromStdString(id)));
    Require(!directory.exists() && QDir().mkpath(directory.path()),"main_dendritic_fresh_output");QJsonArray artifacts,windows;
    auto write=[&](const QString& name,const QByteArray& raw){Require(!name.isEmpty() && !QDir::isAbsolutePath(name) && !name.contains('\\') &&
        !name.contains(':') && !name.split('/').contains(".."),"main_dendritic_output_path");const auto path=directory.filePath(name);
        Require(QDir().mkpath(QFileInfo(path).absolutePath()),"main_dendritic_output_directory");QFile f(path);
        Require(f.open(QIODevice::WriteOnly|QIODevice::NewOnly) && f.write(raw)==raw.size() && f.flush(),"main_dendritic_output_write");
        artifacts.append(QJsonObject{{"path",name},{"bytes",double(raw.size())},{"sha256",QString::fromLatin1(QCryptographicHash::hash(raw,QCryptographicHash::Sha256).toHex())}});};
    QJsonObject summary{{"kind","dendritic_main_training_observation"},{"schema_version",1},{"id",QString::fromStdString(id)},
        {"complete",false},{"classification_evaluated",false},{"physical_source_presentations",0},{"scientific_verdict",QJsonValue()}};
    unsigned actual=0;std::size_t currentSamples=0;bool sawSource=false;QJsonObject current;
    try{
        Require(std::getenv("COMPUTERNAME") && std::string(std::getenv("COMPUTERNAME"))=="AQUA3060","main_dendritic_server15");
        const QDir data(e.config["data_root"].toString());const auto marker=DendriticMainRead(data,"archive.root.json");
        Require(marker["archive_id"]==e.config["archive_id"] && marker["archive_id"]==QJsonValue("7d37d9df-beda-4bdd-9cc2-7068e364f154") &&
            marker["computer"]==QJsonValue("AQUA3060") && marker["volume_serial"]==QJsonValue("CC129017") && marker["file_system"]==QJsonValue("NTFS"),"main_dendritic_data_marker");
        DendriticMainPrerequisite(data,e.config["native_declaration_admission_pointer"].toObject(),true);
        DendriticMainPrerequisite(data,e.config["required_policy_analysis_pointer"].toObject(),false);
        NativeCompositeFixture<Owner> f(20000,false,p.allocation.groups,false,p.synapseCount,false,4,p.wall,false,1.5,int(p.maximumLength),1,&p.model,p.capacity);
        auto c=ActualCold7Declaration(f);c.runId=id;c.search.runId=id;c.protocolRevision="main-dendritic-declared-envelope-v1";
        c.sampleId=e.corpus["target"].toObject()["id"].toString().toStdString();
        c.search.maximumProbes=p.allocation.search;c.search.maximumEdits=p.allocation.search;
        c.search.maximumCandidatesPerInput=p.allocation.search;c.search.maximumSweeps=1;c.search.maximumInvalidObservations=p.allocation.search;
        c.search.inputTraversal=InputTraversalPolicy::Sequential;c.search.tolerances={1e-5,0.,p.sync};
        c.search.invalidMeasurementRecovery=InvalidMeasurementRecovery::AdvanceRejectedCandidateWindow;
        c.search.normalization=p.synapseCount?Normalization::SynapseCount:Normalization::TipResistance;
        c.maximumReferenceProbes=4;c.maximumInvalidReferenceProbes=0;c.maximumWallSeconds=p.wall;c.maximumModelSeconds=double(p.budget)*2.+60.;
        c.duration=1.5;c.maximumSamples=30001;c.maximumSampleGap=1./20000;c.windows.clear();double onset=0.;
        for(int i=0;i<4;++i){onset+=p.isi[i];c.windows.emplace_back(std::max(0.,onset-.001),std::min(1.5,onset+.06));
            auto& b=c.search.bounds[i];b.minimumLength=1;b.maximumLength=i==3?1:int(p.maximumLength);
            b.minimumSynapses=1;b.maximumSynapses=i==3 || !p.synapseCount?1:128;
            b.minimumResistance=i==3 || p.synapseCount?86e6:8.6e6;b.maximumResistance=i==3 || p.synapseCount?86e6:860e6;}
        auto& policy=*c.candidateWindowPolicy;policy.schemaVersion=2;policy.policyId="declared-native-envelope-window-v2";policy.coordinateMode="declared_native_frame_interval";
        for(auto& input:policy.inputs){input=CandidateInputWindowPolicy{};input.hardFirstFrame=1;input.hardLastFrame=30000;input.maximumWindowFrames=30000;}
        auto& limits=*c.composite;limits.maximumGroups=p.allocation.groups;limits.maximumNativeProbes=p.budget;limits.maximumTotalSamples=std::size_t(p.budget)*30001;
        limits.contextPolicy.maximumSamples=30001;limits.contextPolicy.maximumTotalSamples=6u*30001;limits.contextPolicy.maximumNativeProbes=6;
        limits.geometryPolicy.maximumSamples=30001;limits.geometryPolicy.maximumTotalSamples=6u*30001;limits.maximumTotalPrimaryBytes=p.primaryBytes;
        limits.maximumGroupModelSeconds=10.;limits.maximumGroupWallSeconds=p.wall;
        auto plan=MakeConfiguredNativeTrainingPlan(c);
        plan.probe.onPrepared=[&](const auto&,const ProbeSpec& spec){if(!current.isEmpty()){current["samples"]=double(currentSamples);current["source_seen"]=sawSource;windows.append(current);}
            ++f.preparations;currentSamples=0;sawSource=false;current=QJsonObject{{"run_id",QString::fromStdString(spec.runId)},
                {"trial_id",QString::fromStdString(spec.trialId)},{"expected_source_events",int(spec.expectedStimulusIds.size())}};};
        plan.probe.onSample=[&](const NativeProbeSample& sample){++f.rawSamples;++currentSamples;
            if(sample.stimulus>.5 && !sawSource){sawSource=true;++actual;Require(actual<=p.budget,"main_dendritic_physical_budget_exceeded");}};
        write("configuration.json",QJsonDocument(e.config).toJson());write("input-condition.json",QJsonDocument(e.input).toJson());
        write("configured-native-training.json",QJsonDocument(EncodeConfiguredNativeTraining(c)).toJson());write("before.json",QJsonDocument(NmsdkTools::IdentifyModel(f.owner.Get())).toJson());
        f.attempt.reset();f.owner->BeginNativeTraining(std::move(plan));const auto logger=f.environment->GetLogger();const auto previousMask=logger?logger->GetDebugSysEventsMask():0u;
        struct RestoreMainDendriticLogger{decltype(logger) value;unsigned mask;~RestoreMainDendriticLogger(){if(value)value->SetDebugSysEventsMask(mask);}}restore{logger,previousMask};
        if(logger)logger->SetDebugSysEventsMask(previousMask & ~unsigned(RDK_SYS_DEBUG_PROPERTIES));
        std::size_t ticks=0;const auto maxTicks=std::size_t(c.maximumModelSeconds*20000.);
        while(f.owner->NativeTrainingController().State()!=NativeTrainingState::Finished && ticks<maxTicks){f.model->Calculate();f.environment->IncreaseModelTimeByStep();++ticks;}
        if(f.owner->NativeTrainingController().State()!=NativeTrainingState::Finished){f.owner->IsNeedToTrain=false;
            for(unsigned i=0;i<32 && f.owner->NativeTrainingController().State()!=NativeTrainingState::Finished;++i){f.model->Calculate();f.environment->IncreaseModelTimeByStep();}}
        auto& service=f.owner->NativeTrainingController();Require(service.State()==NativeTrainingState::Finished,"main_dendritic_service_not_terminal");
        if(!current.isEmpty()){current["samples"]=double(currentSamples);current["source_seen"]=sawSource;windows.append(current);current={};}
        const auto archive=EncodeNativeCandidateWindowServiceArchive(service);for(const auto& [path,raw]:archive.primary)write(path,raw);
        write("composite-measurements/index.json",QJsonDocument(archive.document).toJson());write("runtime-plan.json",QJsonDocument(EncodeCandidateWindowRuntimePlan(service.Plan())).toJson());
        write("after.json",QJsonDocument(NmsdkTools::IdentifyModel(f.owner.Get())).toJson());
        const auto exported=f.owner->ExportNativeLearnedBoundary("dendritic-main-M4-v1");
        write("learned-state.json",QJsonDocument(exported.learnedState).toJson());write("training-summary.json",QJsonDocument(exported.summary).toJson());
        Require(actual<=f.preparations && f.preparations<=service.CompositeNativeProbes() && service.CompositeNativeProbes()<=p.budget,"main_dendritic_counter_consistency");
        summary["complete"]=true;summary["state"]=QString::fromStdString(TrainingStatusName(service.Outcome()));summary["reason"]=QString::fromStdString(service.Reason());
        summary["native_issued_presentations"]=double(service.CompositeNativeProbes());summary["prepared_windows"]=double(f.preparations);
        summary["sampled_frames"]=double(f.rawSamples);summary["logical_reference_probes"]=double(service.IssuedReferenceProbes());
        summary["composite_groups"]=double(service.CompositeGroups());summary["primary_retained_bytes"]=double(service.CompositePrimaryBytes());
        summary["model_epoch"]=double(service.ModelEpoch());summary["portable_training_proof_is_live_authority"]=false;
    }catch(const std::exception& error){summary["failure"]=QString::fromUtf8(error.what());
        if(!current.isEmpty()){current["samples"]=double(currentSamples);current["source_seen"]=sawSource;windows.append(current);}}
    summary["physical_source_presentations"]=int(actual);summary["window_counters"]=windows;summary["artifacts"]=artifacts;
    write("study.json",QJsonDocument(summary).toJson());Require(summary["complete"]==QJsonValue(true),"main_dendritic_attempt_incomplete");
}
class MainDendriticStudy:public ::testing::TestWithParam<std::string>{};
TEST_P(MainDendriticStudy,TrainAndExportDeclaredCondition){const auto id=GetParam();
    if(id.rfind("classic_",0)==0)RunDendriticMainTraining<NNeuronTimeLearner>(id);else RunDendriticMainTraining<NNeuronTimeLearnerBranch>(id);}
INSTANTIATE_TEST_SUITE_P(P4Dendritic,MainDendriticStudy,::testing::ValuesIn(DendriticMainIds()),
    [](const ::testing::TestParamInfo<std::string>& info){return info.param;});
}

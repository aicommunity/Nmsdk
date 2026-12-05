// Actual P7 execution. Parent admission and all declarations precede NModel.
#include "AxoneRobustnessWindowPlan.h"
#include "TimeLearner/AxoneNativeReadout.h"
namespace {
const QString RobustnessBase="Bin/Configs/SpikeSamples/StructTrain/AxoneTimeLearner/P7/";
QString RobustnessRelative(const QJsonValue& value,const QString& prefix){
    const auto path=value.toString();
    Need(!path.isEmpty() && path.startsWith(prefix) && !path.contains("..") && !path.contains('\\') &&
        !path.contains(':') && !QDir::isAbsolutePath(path) && QDir::cleanPath(path)==path,"P7_relative_path_invalid");return path;
}
QByteArray RobustnessDeclared(const QDir& root,const QJsonObject& record){
    const auto path=RobustnessRelative(record["workspace_path"],RobustnessBase);
    const auto raw=Read(root.filePath(path));
    Need(raw.size()==record["bytes"].toInt() && Sha(raw)==record["sha256"].toString(),"P7_declared_file_changed");return raw;
}
QJsonObject RobustnessTaskRecord(const QDir& root,const std::string& id){
    const auto selector=Json(Read(root.filePath(RobustnessBase+"window-batches-v1/index.json")));
    Need(selector["kind"]==QJsonValue("axone_robustness_runtime_index") && selector["runtime_execution_allowed"]==QJsonValue(true),"P7_bound_index_required");
    QJsonObject record;unsigned matches=0;
    for(const auto& item:selector["shards"].toArray()){
        const auto shard=Json(RobustnessDeclared(root,item.toObject()));
        for(const auto& value:shard["tasks"].toArray())if(value.toObject()["id"]==QString::fromStdString(id)){record=value.toObject()["record"].toObject();++matches;}
    }
    Need(matches==1,"P7_task_not_uniquely_declared");return record;
}
std::vector<std::string> RobustnessTaskIds(){
    const QDir root(QString::fromUtf8(NMSDK_AXONE_CORPUS_ROOT));
    if(!QFile::exists(root.filePath(RobustnessBase+"window-batches-v1/index.json")))return {};
    const auto selector=Json(Read(root.filePath(RobustnessBase+"window-batches-v1/index.json")));
    Need(selector["kind"]==QJsonValue("axone_robustness_runtime_index") && selector["runtime_execution_allowed"]==QJsonValue(true),"P7_bound_index_required");
    std::vector<std::string> ids;QSet<QString> seen;
    for(const auto& item:selector["shards"].toArray()){
        const auto shard=Json(RobustnessDeclared(root,item.toObject()));
        Need(shard["kind"]==QJsonValue("axone_robustness_runtime_task_shard") && shard["tasks"].toArray().size()<=256,"P7_invalid_runtime_shard");
        for(const auto& value:shard["tasks"].toArray()){
            const auto id=value.toObject()["id"].toString();Need(NmsdkTests::AxoneRobustnessPlan::Id(id) && !seen.contains(id),"P7_invalid_or_repeated_task");
            seen.insert(id);ids.push_back(id.toStdString());}
    }
    Need(!ids.empty(),"P7_empty_runtime_index");return ids;
}
class AxoneRobustnessWindowBatch:public AxoneLocalM4Evaluation {
protected:
    virtual std::string SelectedCaseId()const{return GetParam();}
    QJsonObject condition,binding,plan,partition,corpus,locked,evaluationAnalysis,evaluationArchive,p6Study,p6Corpus;
    QByteArray conditionRaw,bindingRaw,archiveRaw;
    QJsonObject ParentPointer(const QDir& data,const QJsonObject& record,bool native){
        const auto path=RobustnessRelative(record["archive_relative"],"Seals/");
        Need(path.endsWith("/pointer.archive.json"),"P7_parent_pointer_name");
        const auto raw=Read(data.filePath(path));const auto pointer=Json(raw);
        Need(Sha(raw)==record["sha256"].toString() && pointer["manifest"].toObject()["sha256"]==record["manifest_sha256"] &&
            pointer["archive_id"]==QJsonValue("7d37d9df-beda-4bdd-9cc2-7068e364f154") &&
            pointer["volume_serial"]==QJsonValue("CC129017"),"P7_parent_pointer_changed");
        NmsdkTests::AxoneRobustnessPlan::PointerStatus(pointer["status"].toObject(),native);return pointer;
    }
    QByteArray ParentFile(const QDir& data,const QJsonObject& pointer,const QJsonObject& record){
        const auto manifestPath=RobustnessRelative(pointer["manifest_relative"],"Seals/");
        const auto manifestRaw=Read(data.filePath(manifestPath));const auto manifest=Json(manifestRaw);
        Need(Sha(manifestRaw)==pointer["manifest"].toObject()["sha256"].toString() &&
            manifestRaw.size()==pointer["manifest"].toObject()["bytes"].toInt() &&
            manifest["attempt_relative"]==pointer["attempt_relative"],"P7_parent_manifest_changed");
        const auto base=RobustnessRelative(pointer["attempt_relative"],"")+"/";
        const auto relative=RobustnessRelative(record["data_relative_path"],base);
        const auto declared=manifest["files"].toObject()[relative.mid(base.size())].toObject();
        Need(declared["sha256"]==record["stored_sha256"] && declared["bytes"]==record["stored_bytes"],"P7_parent_file_not_in_manifest");
        const auto stored=Read(data.filePath(relative));
        Need(stored.size()==record["stored_bytes"].toInt() && Sha(stored)==record["stored_sha256"].toString() &&
            record["raw_bytes"].toDouble()>0 && record["raw_bytes"].toDouble()<=512*1024*1024,"P7_parent_payload_changed");
        QByteArray raw;
        if(record["encoding"]==QJsonValue("identity"))raw=stored;
        else{
            Need(record["encoding"]==QJsonValue("qt-qcompress-zlib-v1") && stored.size()>4 &&
                qFromBigEndian<quint32>(reinterpret_cast<const uchar*>(stored.constData()))==quint32(record["raw_bytes"].toInt()),"P7_parent_compression_invalid");
            raw=qUncompress(stored);
        }
        Need(raw.size()==record["raw_bytes"].toInt() && Sha(raw)==record["raw_sha256"].toString(),"P7_parent_raw_digest_changed");return raw;
    }
    void SetUp()override{
        const QDir root(QString::fromUtf8(NMSDK_AXONE_CORPUS_ROOT));
        conditionRaw=RobustnessDeclared(root,RobustnessTaskRecord(root,SelectedCaseId()));condition=Json(conditionRaw);
        Need(condition["id"]==QString::fromStdString(SelectedCaseId()),"P7_selected_task_changed");
        bindingRaw=RobustnessDeclared(root,condition["parent_binding_record"].toObject());binding=Json(bindingRaw);
        plan=Json(RobustnessDeclared(root,condition["plan_record"].toObject()));
        partition=Json(RobustnessDeclared(root,condition["batch_source_record"].toObject()));
        corpus=Json(RobustnessDeclared(root,condition["corpus_record"].toObject()));
        Need(condition["data_root"]==QJsonValue("E:\\Nmsdk-AxoneTimeLearner-Data"),"P7_data_root_changed");const QDir data(condition["data_root"].toString());
        const auto native=ParentPointer(data,binding["evaluation_native_pointer"].toObject(),true);
        const auto analysis=ParentPointer(data,binding["evaluation_analysis_pointer"].toObject(),false);
        Need(binding["evaluation_analysis_result"].toObject()["data_relative_path"].toString()==analysis["attempt_relative"].toString()+"/result.json",
             "P7_parent_analysis_member_changed");
        evaluationAnalysis=Json(ParentFile(data,analysis,binding["evaluation_analysis_result"].toObject()));
        archiveRaw=ParentFile(data,native,binding["evaluation_archive"].toObject());evaluationArchive=Json(archiveRaw);
        locked=Json(ParentFile(data,native,binding["pre_test_lock"].toObject()));
        p6Study=Json(ParentFile(data,native,binding["evaluation_native_study"].toObject()));
        const auto corpusRaw=ParentFile(data,native,binding["evaluation_corpus"].toObject());p6Corpus=Json(corpusRaw);
        Need(evaluationAnalysis["native_manifest_sha256"]==native["manifest"].toObject()["sha256"],"P7_parent_case_digest_changed");
        NmsdkTests::AxoneRobustnessPlan::ParentCorpus(Read(root.filePath(NmsdkTests::AxoneRobustnessPlan::CorpusPath(corpus))),corpus,p6Corpus);
        NmsdkTests::AxoneRobustnessPlan::Runtime(condition,binding,plan,partition,corpus,locked,evaluationAnalysis,evaluationArchive,p6Study,p6Corpus);
        // The entire declaration/parent check above creates no neural model.
        AxoneCanonicalStudy::SetUp();
    }
    void PrepareWindow(const QJsonObject& w){
        using NmsdkTests::AxoneRobustnessPlan::Integer;
        using NmsdkTests::AxoneRobustnessPlan::Resolve;
        const auto values=Resolve(corpus,w["source_isi_pointer"].toString()).toArray();
        MDMatrix<double> pattern;pattern.Assign(values.size(),1,0.);
        for(int i=0;i<values.size();++i)pattern(i,0)=values[i].toDouble();
        const auto marker=model->OperationFailureSequence();
        b.dataset->MaxSpikesPerFeature=values.size();b.dataset->MatrixData=pattern;b.dataset->Iteration=0;
        b.dataset->StateGeneration=2;b.dataset->Delay=double(Integer(w["local_end_tick"])+3)/Frequency;
        b.dataset->LoopSamples=false;b.dataset->AdvanceSampleAfterBurst=false;b.dataset->Build();
        Need(b.dataset->GetComponentL<NPulseGeneratorTransit>("Generator1",true)==source,"P7_generator_replaced");
        Need(source->Amplitude.GetData()==1. && source->PulseLength.GetData()==.001 && source->FrequencyDeviation.GetData()==0. &&
            !source->UseTransitSignal.GetData() && !source->UsePatternOutput.GetData(),"P7_generator_profile_changed");
        model->Init();model->Reset();
        Need(!model->HasOperationFailureSince(marker) && model->IsReady() && model->IsInit() &&
            std::abs(env->GetTime().GetDoubleTime()-double(Integer(w["clock_origin_tick"]))/Frequency)<1e-12,"P7_reset_or_absolute_clock_changed");
    }
    QJsonObject RunWindow(NmsdkTests::AxoneStudyArtifacts& files,const QJsonObject& group,const QJsonObject& w,unsigned ordinal){
        using NmsdkTests::AxoneRobustnessPlan::Integer;
        PrepareWindow(w);const auto before=InspectAxoneNativeModel(b);const auto frozen=locked["identity"].toObject();
        Need(before["tree_sha256"]==frozen["tree_sha256"] && before["receiver_sha256"]==frozen["receiver_sha256"] &&
            zone->Threshold.GetData()==locked["threshold"].toDouble(),"P7_frozen_graph_or_threshold_changed");
        const auto prefix="window"+std::to_string(ordinal);const auto maximum=Integer(w["maximum_samples"]);
        auto stream=files.BeginFramed(prefix+".csv",std::uint64_t(maximum)*512+512);
        stream->Append("tick,time,source,path1,path2,path3,path4,soma1,soma2,soma3,soma4,lt_input,lt_decision,lt_output,neuron_output\n");
        AxoneNativeReadoutRequest request;request.runId=condition["id"].toString().toStdString();request.trialId=w["id"].toString().toStdString();
        request.expectedTreeSha256=frozen["tree_sha256"].toString().toStdString();request.expectedReceiverSha256=frozen["receiver_sha256"].toString().toStdString();
        request.endTick=Integer(w["local_end_tick"]);request.maximumSamples=maximum;
        for(const auto& value:NmsdkTests::AxoneRobustnessPlan::Resolve(corpus,w["source_isi_pointer"].toString()).toArray())request.sourceIsi.push_back(value.toDouble());
        unsigned rows=0;std::ostringstream line;line.imbue(std::locale::classic());
        request.onSample=[&](const AxoneNativeSample& sample){
            Need(sample.tick==rows++ && sample.terminals.size()==4 && sample.somas.size()==4,"P7_sample_clock_or_shape");
            const auto& out=zone->Output.GetData();const double decision=zone->Potential.GetData();
            Need(out.GetSize()==1 && std::isfinite(out(0,0)) && std::isfinite(decision),"P7_nonfinite_LT_output");
            line.str("");line.clear();line<<std::setprecision(17)<<sample.tick<<','<<sample.time<<','<<sample.source;
            for(double value:sample.terminals)line<<','<<value;for(double value:sample.somas)line<<','<<value;
            line<<','<<sample.decisionPotential<<','<<decision<<','<<out(0,0)<<','<<sample.neuronOutput<<'\n';
            const auto raw=QByteArray::fromStdString(line.str());Need(raw.size()<=512,"P7_numeric_row_budget_exceeded");stream->Append(raw);
        };
        AxoneNativeReadout observer;observer.Begin(b,request);const auto marker=model->OperationFailureSequence();
        bool interrupted=false;
        for(unsigned tick=0;tick<=request.endTick;++tick){model->Calculate();
            const bool observed=observer.Observe();
            if(!observed || model->HasOperationFailureSince(marker)){interrupted=true;break;}
            env->IncreaseModelTimeByStep();}
        const auto result=observer.Finish(interrupted?"capture_interrupted":"window_closed");QJsonArray terminals,reasons;
        for(const auto& values:result.terminalEvents)terminals.append(Events(values));for(const auto& value:result.reasons)reasons.append(QString::fromStdString(value));
        const auto physical=files.Json(prefix+"-physical.json",QJsonObject{{"identity",result.identity},
            {"tree_model_identity",result.treeModelIdentity},{"receiver_model_identity",result.receiverModelIdentity},
            {"tree_model_identity_after",result.treeModelIdentityAfter},{"receiver_model_identity_after",result.receiverModelIdentityAfter},
            {"stimulus",result.stimulus},{"source_events",Events(result.sourceEvents)},{"terminal_events",terminals},
            {"neuron_events",Events(result.neuronEvents)},{"capture_complete",result.captureComplete},{"samples",int(result.samples)},
            {"reasons",reasons},{"threshold",zone->Threshold.GetData()}});
        Need(result.captureComplete && result.samples==maximum && rows==maximum && result.reasons.empty(),"P7_actual_window_incomplete");
        const auto expected=w["expected_local_source_ticks"].toArray();Need(result.sourceEvents.size()==std::size_t(expected.size()),"P7_actual_source_event_count");
        for(int i=0;i<expected.size();++i)Need(result.sourceEvents[std::size_t(i)].onsetTick==Integer(expected[i]),"P7_actual_source_tick_changed");
        const auto trace=files.FinishFramed(*stream);
        return QJsonObject{{"id",w["id"]},{"group_id",group["id"]},{"window",w},{"threshold",zone->Threshold.GetData()},
            {"trace",trace},{"physical",physical},{"samples",int(rows)}};
    }
    void RunWholeBatch(const std::string& category,const QJsonObject& extra=QJsonObject()){
    NmsdkTests::AxoneStudyArtifacts files(category+GetParam());
    QJsonObject study{{"kind","axone_robustness_window_batch_observation"},{"schema_version",1},{"id",condition["id"]},
        {"complete",false},{"training_performed",false},{"calibration_performed",false},{"classification_calculated",false}};
    for(const auto& key:extra.keys())study[key]=extra[key];
    QJsonArray index;unsigned ordinal=0,samples=0;
    try{
        files.Write("condition.json",conditionRaw,false);files.Write("parent-binding.json",bindingRaw);
        files.Write("parent-evaluation-archive.json",archiveRaw);files.Json("parent-pre-test-lock.json",locked);
        ColdImport(evaluationArchive);Need(InspectAxoneNativeModel(b)==locked["identity"].toObject() &&
            zone->Threshold.GetData()==locked["threshold"].toDouble(),"P7_cold_parent_changed");
        for(const auto& selected:condition["group_indices"].toArray()){
            const auto group=plan["groups"].toArray()[selected.toInt()].toObject();env->GetTime().SetTime(0);
            for(const auto& value:group["windows"].toArray()){
                const auto row=RunWindow(files,group,value.toObject(),ordinal++);samples+=unsigned(row["samples"].toInt());index.append(row);}
        }
        Need(ordinal==unsigned(condition["root_windows"].toInt()) && samples==unsigned(condition["samples"].toInt()),"P7_batch_actual_count_changed");
        study["complete"]=true;study["index"]=index;study["model_id"]=binding["model_id"];study["batch_id"]=condition["batch_id"];
        study["actual_windows"]=int(ordinal);study["actual_samples"]=int(samples);study["parent_source_family"]=binding["source_family"];
        study["classifier_accepted_before_test"]=locked["classifier_accepted_before_test"];study["diagnostic_evaluation"]=locked["diagnostic_evaluation"];
        files.Finish(study);
    }catch(const std::exception& error){study["failure"]=QString::fromUtf8(error.what());study["index"]=index;
        study["actual_complete_windows"]=index.size();study["actual_complete_window_samples"]=int(samples);
        study["partial_current_stream_may_lack_final_buffer"]=true;files.Finish(study);throw;}
    }
};
TEST_P(AxoneRobustnessWindowBatch,ExecutesEveryWholeDeclaredConditionOnItsFrozenParent){
    RunWholeBatch("AxoneRobustnessWindowBatch/");
}
INSTANTIATE_TEST_SUITE_P(P7Windows,AxoneRobustnessWindowBatch,::testing::ValuesIn(RobustnessTaskIds()),
    [](const ::testing::TestParamInfo<std::string>& info){return info.param;});
GTEST_ALLOW_UNINSTANTIATED_PARAMETERIZED_TEST(AxoneRobustnessWindowBatch);

const QString RobustnessControlPlanPath=RobustnessBase+"window-control-v1/plan.json";
QJsonObject RobustnessControlPlan(){
    const QDir root(QString::fromUtf8(NMSDK_AXONE_CORPUS_ROOT));
    const auto plan=Json(Read(root.filePath(RobustnessControlPlanPath)));
    QJsonArray expected;expected.append("serial_0");for(int i=0;i<10;++i)expected.append("parallel_"+QString::number(i));
    Need(plan["kind"]==QJsonValue("axone_robustness_window_control_plan") && plan["schema_version"]==QJsonValue(1) &&
        plan["runtime_execution_allowed"]==QJsonValue(true) && plan["engineering_only"]==QJsonValue(true) &&
        plan["primary_scientific_replicates"]==QJsonValue(0) && plan["case_ids"].toArray()==expected,"P7_control_plan_scope");return plan;
}
std::vector<std::string> RobustnessControlIds(){
    const QDir root(QString::fromUtf8(NMSDK_AXONE_CORPUS_ROOT));
    if(!QFile::exists(root.filePath(RobustnessControlPlanPath)))return {};
    std::vector<std::string> ids;for(const auto& id:RobustnessControlPlan()["case_ids"].toArray())ids.push_back(id.toString().toStdString());return ids;
}
class AxoneRobustnessWindowControl:public AxoneRobustnessWindowBatch {
protected:
    std::string SelectedCaseId()const override{
        const auto control=RobustnessControlPlan();const QDir root(QString::fromUtf8(NMSDK_AXONE_CORPUS_ROOT));
        Need(control["case_ids"].toArray().contains(QString::fromStdString(GetParam())),"P7_control_alias_not_declared");
        const auto id=control["controlled_condition_id"].toString();
        Need(NmsdkTests::AxoneRobustnessPlan::Id(id) &&
            control["condition_record"].toObject()==RobustnessTaskRecord(root,id.toStdString()),"P7_control_condition_record_changed");
        return id.toStdString();
    }
    void RunControl(){
        const QDir root(QString::fromUtf8(NMSDK_AXONE_CORPUS_ROOT));const auto raw=Read(root.filePath(RobustnessControlPlanPath));
        RunWholeBatch("AxoneRobustnessWindowControl/",QJsonObject{{"engineering_control",true},
            {"control_case_id",QString::fromStdString(GetParam())},{"primary_scientific_replicates",0},
            {"control_plan_record",QJsonObject{{"workspace_path",RobustnessControlPlanPath},{"bytes",raw.size()},{"sha256",Sha(raw)}}}});
    }
};
TEST_P(AxoneRobustnessWindowControl,ReplaysOneWholeFrozenParentBatch){RunControl();}
INSTANTIATE_TEST_SUITE_P(P7Control,AxoneRobustnessWindowControl,::testing::ValuesIn(RobustnessControlIds()),
    [](const ::testing::TestParamInfo<std::string>& info){return info.param;});
GTEST_ALLOW_UNINSTANTIATED_PARAMETERIZED_TEST(AxoneRobustnessWindowControl);
}

// Actual P7 execution. Parent admission and all declarations precede NModel.
#include "AxoneRobustnessWindowPlan.h"
#include "AxoneRetainedP7ParentPlan.h"
#include "AxoneRetainedPostCalP7ParentPlan.h"
#include "AxoneAccountedParentCatalogPlan.h"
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
    QJsonObject accountedCatalog,accountedRow;
    QByteArray conditionRaw,bindingRaw,archiveRaw;
    QJsonObject ReadParentPointer(const QDir& data,const QJsonObject& record,unsigned role){
        NmsdkTests::AxoneRetainedP7Plan::PointerReference(record);
        const auto path=RobustnessRelative(record["archive_relative"],"Seals/");
        Need(path.endsWith("/pointer.archive.json"),"P7_parent_pointer_name");
        const auto raw=Read(data.filePath(path));const auto pointer=Json(raw);
        Need(raw.size()==record["bytes"].toInt() && Sha(raw)==record["sha256"].toString() && pointer["manifest"].toObject()["sha256"]==record["manifest_sha256"] &&
            pointer["archive_id"]==QJsonValue("7d37d9df-beda-4bdd-9cc2-7068e364f154") &&
            pointer["volume_serial"]==QJsonValue("CC129017"),"P7_parent_pointer_changed");
        Need(role<=2,"P7_parent_pointer_role");
        if(role==2)NmsdkTests::AxoneRetainedP7Plan::OriginalFailedPointerStatus(pointer["status"].toObject());
        else NmsdkTests::AxoneRobustnessPlan::PointerStatus(pointer["status"].toObject(),role==1);
        return pointer;
    }
    QJsonObject ParentPointer(const QDir& data,const QJsonObject& record,bool native){return ReadParentPointer(data,record,native?1:0);}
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
    QByteArray PlainParentResult(const QDir& data,const QJsonObject& pointer){
        const auto manifestPath=RobustnessRelative(pointer["manifest_relative"],"Seals/");
        const auto raw=Read(data.filePath(manifestPath));const auto record=pointer["manifest"].toObject();
        Need(raw.size()==record["bytes"].toInt() && Sha(raw)==record["sha256"].toString(),"P7_plain_result_manifest_changed");
        const auto declared=Json(raw)["files"].toObject()["result.json"].toObject();
        Need(NmsdkTests::AxoneRobustnessPlan::Integer(declared["bytes"],512*1024*1024)>0 &&
            NmsdkTests::AxoneRobustnessPlan::Hash(declared["sha256"]),"P7_plain_result_manifest_member");
        return ParentFile(data,pointer,QJsonObject{{"data_relative_path",pointer["attempt_relative"].toString()+"/result.json"},
            {"encoding","identity"},{"stored_bytes",declared["bytes"]},{"stored_sha256",declared["sha256"]},
            {"raw_bytes",declared["bytes"]},{"raw_sha256",declared["sha256"]}});
    }
    void AccountedParent(const QDir& root,const QDir& data,const QJsonObject& reference){
        namespace a=NmsdkTests::AxoneAccountedCatalogue;
        NmsdkTests::AxoneAccountedReference::Shape(reference);
        const auto pointer=ParentPointer(data,reference["pointer"].toObject(),false);
        accountedCatalog=Json(PlainParentResult(data,pointer));
        const auto originalPlan=Json(Read(root.filePath("Bin/Configs/SpikeSamples/StructTrain/AxoneTimeLearner/P6/main-matrix-26x10-v1/plan.json")));
        accountedRow=a::Catalog(accountedCatalog,reference,originalPlan,binding["model_id"].toString());
        auto source=Read(root.filePath("Scripts/StructTrain/AxoneTimeLearner/accounted_parent_catalog.py"));source.replace("\r\n","\n");
        Need(Sha(source)==accountedCatalog["reader_canonical_lf_sha256"].toString(),"P7_accounted_published_reader");
        const auto controls=accountedCatalog["control_records"].toObject();Need(controls.size()==6,"P7_accounted_six_controls");
        const QMap<QString,QString> expected{
            {"queue","C:/Projects/nmsdk-axone-control/peer-main-queue319-authority-n15-01/result.json"},
            {"owner","C:/Projects/nmsdk-axone-control/closed-reader319-runtime-owner-01/result.json"},
            {"plan","E:/Nmsdk-AxoneTimeLearner-Exchange/Control/peer-main-queue-v1/plan.json"},
            {"authority_source","C:/Projects/nmsdk-axone-control/closed-reader319-source-01/source.json"},
            {"authority_qualification","E:/Nmsdk-AxoneTimeLearner-Data/Reviews/closed-reader319-source-01/verification.json"},
            {"authority_qualification_owner","C:/Projects/nmsdk-axone-control/closed-reader319-source-owner-01/result.json"}};
        QMap<QString,QJsonObject> documents;
        for(auto it=expected.cbegin();it!=expected.cend();++it){const auto r=controls[it.key()].toObject();
            Need(QDir::fromNativeSeparators(r["path"].toString())==it.value(),"P7_accounted_exact_control_path");
            documents[it.key()]=Json(PostcalRecord(r));}
        const auto queue=documents["queue"],owner=documents["owner"],frozenPlan=documents["plan"];
        a::Terminal(queue,owner,frozenPlan);
        const auto producer=documents["authority_source"],qualified=documents["authority_qualification"],qualOwner=documents["authority_qualification_owner"];
        Need(producer["root_commit"]==queue["authority_implementation_commit"] && qualified["producer_root"]==producer["root_commit"] &&
            qualified["complete"]==QJsonValue(true) && qualified["tests"]==QJsonValue(QJsonObject{{"tests_run",18},{"failures",0},{"errors",0},{"skipped",0}}) &&
            qualOwner["complete"]==QJsonValue(true) && a::Natural(qualOwner["owned_job"].toObject()),"P7_accounted_actual319_qualification");
        const auto proofRef=controls["authority_qualification"].toObject(),ownerRef=qualOwner["verification"].toObject();
        Need(proofRef["bytes"]==ownerRef["bytes"] && proofRef["sha256"]==ownerRef["sha256"] &&
            QDir::fromNativeSeparators(proofRef["path"].toString())==QDir::fromNativeSeparators(ownerRef["path"].toString()),"P7_accounted_qualification_bound");
        unsigned matchedEntry=0;for(const auto& item:producer["files"].toArray()){const auto r=item.toObject();
            if(r["name"]==QJsonValue("Run-Server15PeerMainClosedReaderQueue.py")){
                Need(r["bytes"]==QJsonValue(14525) && r["sha256"]==QJsonValue("5d373f967ed4f270b471d4cfb6fe68bc25c597c3c44f302f7cf1ebb4a87ac271"),
                    "P7_accounted_exact319_entry");++matchedEntry;}}
        Need(matchedEntry==1,"P7_accounted_unique319_entry");
        QMap<QString,QJsonObject> finals;
        for(const auto& item:queue["groups"].toArray()){const auto g=item.toObject();
            if(g["phase"]==QJsonValue("technical_closed")){
                Need(Json(PostcalRecord(g["technical_closure_reference"].toObject()))==g["technical_closure_evidence"].toObject(),"P7_accounted_technical_receipt");continue;}
            const auto final=Json(PostcalRecord(g["finalizer"].toObject()));a::Group(g,final);
            for(const auto& value:final["cases"].toArray()){const auto c=value.toObject();finals[c["case_id"].toString()]=c;}}
        for(const auto& item:accountedCatalog["parents"].toArray()){const auto row=item.toObject();const auto kind=row["evidence_kind"].toString();
            if(kind=="retained_composite"){
                const auto outcome=row["retained_outcome"].toObject(),refs=outcome["references"].toObject();
                ReadParentPointer(data,refs["original_native_pointer"].toObject(),2);
                const auto partial=Json(PlainParentResult(data,ParentPointer(data,refs["partial_analysis_pointer"].toObject(),false)));
                ParentPointer(data,refs["tail_native_pointer"].toObject(),true);
                const auto tail=Json(PlainParentResult(data,ParentPointer(data,refs["tail_analysis_pointer"].toObject(),false)));
                Need(outcome["calibration"]==partial["calibration"] && outcome["independent_counts"]==tail["independent_counts"] &&
                    outcome["historical_counts"]==tail["historical_counts"] && outcome["actual_samples"]==tail["composite_samples"] &&
                    outcome["quantities"].toObject()["original_windows"]==partial["actual_windows"] &&
                    outcome["quantities"].toObject()["new_windows"]==tail["new_windows"],"P7_accounted_actual_composite_values");
            }else{
                const auto b=row["parent_binding"].toObject();
                if(kind=="retained_postcal_partial"){
                    const auto e=b["retained_postcal_parent_evidence"].toObject(),s=e["state"].toObject();
                    PostcalOriginalPointer(data,b["evaluation_native_pointer"].toObject(),NmsdkTests::AxoneRobustnessPlan::Integer(s["ordinal"]));
                    ParentPointer(data,b["evaluation_analysis_pointer"].toObject(),false);
                }else{
                    ParentPointer(data,b["evaluation_native_pointer"].toObject(),true);
                    const auto actual=Json(PlainParentResult(data,ParentPointer(data,b["evaluation_analysis_pointer"].toObject(),false)));
                    a::DirectValues(row,actual);
                    if(row["source_family"]==QJsonValue("P4")){const auto final=finals[row["model_id"].toString()];
                        for(const auto& pair:{std::pair<const char*,const char*>{"evaluation_native_pointer","native_pointer"},{"evaluation_analysis_pointer","analysis_pointer"}})
                            for(const auto& key:{"archive_relative","bytes","sha256"})Need(b[pair.first].toObject()[key]==final[pair.second].toObject()[key],"P7_accounted_same_finalizer_parent");}
                }
            }
        }
        if(NmsdkTests::AxoneRobustnessPlan::Integer(binding["schema_version"])==2){
            Need(accountedRow["evidence_kind"]==QJsonValue("retained_composite"),"P7_accounted_selected_composite");
            const auto refs=accountedRow["retained_outcome"].toObject()["references"].toObject();
            const auto evidence=binding["retained_parent_evidence"].toObject();
            Need(evidence["completed_main_catalog"]==QJsonValue(reference),"P7_accounted_same_inner_reference");
            for(const auto& key:{"original_native_pointer","partial_analysis_pointer","tail_native_pointer","tail_analysis_pointer"})
                Need(refs[key]==evidence["pointers"].toObject()[key],"P7_accounted_same_selected_composite");
        }else Need(accountedRow["parent_binding"]==QJsonValue(binding),"P7_accounted_exact_selected_binding");
    }
    void RetainedParent(const QDir& root,const QDir& data,const QJsonObject& native){
        namespace retained=NmsdkTests::AxoneRetainedP7Plan;
        retained::Shape(binding);const auto evidence=binding["retained_parent_evidence"].toObject(),pointers=evidence["pointers"].toObject();
        const auto originalPointer=ReadParentPointer(data,pointers["original_native_pointer"].toObject(),2),
            partialPointer=ParentPointer(data,pointers["partial_analysis_pointer"].toObject(),false);
        Need(evidence["partial_analysis_result"].toObject()["data_relative_path"].toString()==partialPointer["attempt_relative"].toString()+"/result.json" &&
            evidence["evaluation_native_result"].toObject()["data_relative_path"].toString()==native["attempt_relative"].toString()+"/result.json",
            "P7_retained_result_member_scope");
        const auto partial=Json(ParentFile(data,partialPointer,evidence["partial_analysis_result"].toObject())),
            copiedPartial=Json(ParentFile(data,native,evidence["copied_partial_analysis"].toObject())),
            continuation=Json(ParentFile(data,native,evidence["continuation_configuration"].toObject())),
            original=Json(ParentFile(data,native,evidence["original_configuration"].toObject())),
            actualNative=Json(ParentFile(data,native,evidence["evaluation_native_result"].toObject()));
        Need(partial==copiedPartial && actualNative["kind"]==QJsonValue("axone_retained_main_native_result") &&
            actualNative["compiled_root_commit"]==evidence["continuation_root_commit"] && actualNative["case_id"]==binding["model_id"] &&
            actualNative["training_executed"]==QJsonValue(false) && actualNative["calibration_executed"]==QJsonValue(false),"P7_retained_actual_continuation");
        Need(evaluationAnalysis["kind"]==QJsonValue("axone_retained_main_continuation_analysis") && evaluationAnalysis["source_commit"]==evidence["continuation_root_commit"] &&
            evaluationAnalysis["native_pointer"].toObject()["sha256"]==binding["evaluation_native_pointer"].toObject()["sha256"] &&
            evaluationAnalysis["original_native_pointer"].toObject()["sha256"]==pointers["original_native_pointer"].toObject()["sha256"] &&
            evaluationAnalysis["partial_pointer"].toObject()["sha256"]==pointers["partial_analysis_pointer"].toObject()["sha256"] &&
            partial["native_pointer_sha256"]==pointers["original_native_pointer"].toObject()["sha256"],"P7_retained_same_four_pointers");
        for(const auto& key:{"original_native_pointer","partial_analysis_pointer"})for(const auto& field:{"archive_relative","bytes","sha256"})
            Need(continuation[key].toObject()[field]==pointers[key].toObject()[field],"P7_retained_continuation_pointer_binding");
        const auto oldArchive=ParentFile(data,originalPointer,continuation["post_cal_archive"].toObject()),
            oldLock=ParentFile(data,originalPointer,continuation["pre_test_lock"].toObject());
        Need(oldArchive==archiveRaw && Json(oldLock)==locked && Sha(oldLock)==binding["pre_test_lock"].toObject()["raw_sha256"].toString(),"P7_retained_unchanged_original_postcal");
        const auto training=original["training_binding"].toObject();const auto trainingNative=ParentPointer(data,training["native_pointer"].toObject(),true),
            trainingAnalysis=ParentPointer(data,training["analysis_pointer"].toObject(),false);
        const auto trainingRaw=PlainParentResult(data,trainingAnalysis);const auto trainingResult=Json(trainingRaw),trainingRef=training["training_analysis"].toObject();
        Need(trainingRef["data_relative_path"].toString()==trainingAnalysis["attempt_relative"].toString()+"/result.json" &&
            trainingRaw.size()==trainingRef["bytes"].toInt() && Sha(trainingRaw)==trainingRef["sha256"].toString() &&
            trainingResult["kind"]==QJsonValue("axone_main_training_analysis") && trainingResult["analysis_complete"]==QJsonValue(true) &&
            trainingResult["native_execution_verified"]==QJsonValue(true) && trainingResult["case_id"]==binding["model_id"] &&
            trainingResult["input_manifest_sha256"]==trainingNative["manifest"].toObject()["sha256"],"P7_retained_independent_original_train");
        const auto catalogReference=evidence["completed_main_catalog"].toObject(),catalogPointer=ParentPointer(data,catalogReference["pointer"].toObject(),false);
        if(NmsdkTests::AxoneAccountedReference::Is(catalogReference)){
            Need(condition["accounted_parent_catalog"]==QJsonValue(catalogReference) && !accountedRow.isEmpty(),"P7_accounted_global_admission_required");
            retained::SelectedCoreOutcome(accountedRow["retained_outcome"].toObject(),continuation,original,partial,evaluationAnalysis);
            retained::Runtime(condition,binding,plan,partition,corpus,locked,evaluationAnalysis,evaluationArchive,p6Study,p6Corpus,continuation,original,partial);return;
        }
        const auto catalog=Json(PlainParentResult(data,catalogPointer));
        const auto originalPlan=Json(Read(root.filePath("Bin/Configs/SpikeSamples/StructTrain/AxoneTimeLearner/P6/main-matrix-26x10-v1/plan.json")));
        const auto selected=retained::Catalog(catalog,binding,originalPlan);retained::SelectedOutcome(selected,continuation,original,partial,evaluationAnalysis);
        const auto controls=catalog["control_records"].toArray();Need(controls.size()==2,"P7_retained_exact_control_records");QJsonObject queue;
        for(int i=0;i<2;++i){const auto record=controls[i].toObject();const auto path=QDir::fromNativeSeparators(record["path"].toString());
            Need(path==retained::ControlPath(unsigned(i)),"P7_retained_actual_control_path");const auto raw=Read(path);
            Need(raw.size()==record["bytes"].toInt() && Sha(raw)==record["sha256"].toString(),"P7_retained_actual_control_bytes");
            const auto value=Json(raw);retained::Control(unsigned(i),value,originalPlan);if(i==0)queue=value;}
        const auto records=catalog["authority_evidence_records"].toArray();Need(records.size()==int(retained::AuthorityEvidenceCount),"P7_retained_exact_authority_evidence_records");QJsonArray documents;
        for(int i=0;i<int(retained::AuthorityEvidenceCount);++i){const auto record=records[i].toObject();const auto path=QDir::fromNativeSeparators(record["path"].toString());
            Need(path==retained::AuthorityEvidencePath(unsigned(i)),"P7_retained_actual_authority_evidence_path");const auto raw=Read(path);
            Need(raw.size()==record["bytes"].toInt() && Sha(raw)==record["sha256"].toString(),"P7_retained_actual_authority_evidence_bytes");documents.append(Json(raw));}
        retained::AuthorityEvidence(queue,documents,records,originalPlan);
        retained::Runtime(condition,binding,plan,partition,corpus,locked,evaluationAnalysis,evaluationArchive,p6Study,p6Corpus,continuation,original,partial);
    }
    QByteArray PostcalRecord(const QJsonObject& ref){
        const auto path=QDir::fromNativeSeparators(ref["path"].toString());
        Need(QDir::isAbsolutePath(path) && !path.contains("..") &&
            NmsdkTests::AxoneRobustnessPlan::Integer(ref["bytes"],1048576)>0 &&
            NmsdkTests::AxoneRobustnessPlan::Hash(ref["sha256"]),"P7_postcal_absolute_record");
        const auto raw=Read(path);Need(raw.size()==ref["bytes"].toInt() && Sha(raw)==ref["sha256"].toString(),"P7_postcal_record_changed");
        return raw;
    }
    QJsonObject PostcalOriginalPointer(const QDir& data,const QJsonObject& record,unsigned ordinal){
        NmsdkTests::AxoneRetainedP7Plan::PointerReference(record);
        const auto path=RobustnessRelative(record["archive_relative"],"Seals/");
        Need(path.endsWith("/pointer.archive.json"),"P7_postcal_pointer_name");
        const auto raw=Read(data.filePath(path));const auto p=Json(raw);
        Need(raw.size()==record["bytes"].toInt() && Sha(raw)==record["sha256"].toString() &&
            p["manifest"].toObject()["sha256"]==record["manifest_sha256"] &&
            p["archive_id"]==QJsonValue("7d37d9df-beda-4bdd-9cc2-7068e364f154") &&
            p["volume_serial"]==QJsonValue("CC129017"),"P7_postcal_pointer_changed");
        NmsdkTests::AxoneRetainedPostCalImport::OriginalStatus(p["status"].toObject(),ordinal);return p;
    }
    void PostcalParent(const QDir& root,const QDir& data){
        namespace typed=NmsdkTests::AxoneRetainedPostCalP7;
        typed::Shape(binding);
        const auto e=binding["retained_postcal_parent_evidence"].toObject(),state=e["state"].toObject();
        const auto ordinal=NmsdkTests::AxoneRobustnessPlan::Integer(state["ordinal"]);
        const auto native=PostcalOriginalPointer(data,binding["evaluation_native_pointer"].toObject(),ordinal);
        const auto analysis=ParentPointer(data,binding["evaluation_analysis_pointer"].toObject(),false);
        evaluationAnalysis=Json(ParentFile(data,analysis,binding["evaluation_analysis_result"].toObject()));
        archiveRaw=ParentFile(data,native,binding["evaluation_archive"].toObject());evaluationArchive=Json(archiveRaw);
        locked=Json(ParentFile(data,native,binding["pre_test_lock"].toObject()));
        p6Study=Json(ParentFile(data,native,binding["evaluation_native_study"].toObject()));
        p6Corpus=Json(ParentFile(data,native,binding["evaluation_corpus"].toObject()));
        const auto cold=e["cold_import_admission"].toObject();
        const auto coldOwner=Json(PostcalRecord(cold["owner"].toObject())),coldProof=Json(PostcalRecord(cold["proof"].toObject()));
        typed::Cold(coldOwner,coldProof);Need(coldOwner["verification"]==cold["proof"],"P7_postcal_exact_cold_reader_record");
        const auto coldRef=cold["pointer"].toObject();const auto coldRaw=PostcalRecord(coldRef);const auto coldValue=Json(coldRaw);
        const auto coldPath=data.relativeFilePath(QDir::fromNativeSeparators(coldRef["path"].toString()));
        const auto coldNative=ParentPointer(data,QJsonObject{{"archive_relative",coldPath},{"bytes",coldRef["bytes"]},
            {"sha256",coldRef["sha256"]},{"manifest_sha256",coldValue["manifest"].toObject()["sha256"]}},true);
        const auto coldFolder="native-gate/native/AxoneRetainedPostCalColdImport/"+state["model_id"].toString()+"/";
        const auto studyRef=coldProof["cases"].toArray()[int(ordinal)-60].toObject()["study_record"].toObject();
        const auto coldStudy=Json(ParentFile(data,coldNative,QJsonObject{
            {"data_relative_path",coldNative["attempt_relative"].toString()+"/"+coldFolder+"study.json"},{"encoding","identity"},
            {"raw_bytes",studyRef["bytes"]},{"stored_bytes",studyRef["bytes"]},
            {"raw_sha256",studyRef["sha256"]},{"stored_sha256",studyRef["sha256"]}}));
        QJsonObject stateRef;unsigned statesFound=0;
        for(const auto& item:coldStudy["artifacts"].toArray())if(item.toObject()["path"]==QJsonValue("parent-state.json")){
            stateRef=item.toObject();++statesFound;}
        Need(statesFound==1 && stateRef["encoding"]==QJsonValue("identity"),"P7_postcal_unique_cold_source_state");
        stateRef["data_relative_path"]=coldNative["attempt_relative"].toString()+"/"+coldFolder+"parent-state.json";stateRef.remove("path");
        Need(Json(ParentFile(data,coldNative,stateRef))==state,"P7_postcal_exact_cold_source_state");
        const auto audit=state["audit_reference"].toObject();
        const auto policy=Json(PostcalRecord(e["audit_policy"].toObject()));
        Need(policy["kind"]==QJsonValue("axone_retained_postcal_documents_audit_protocol") &&
            policy["schema_version"]==QJsonValue(2) && policy["compiled_root_commit"]==state["original_compiled_root_commit"],
            "P7_postcal_original_audit_policy");
        const QJsonObject capsule{{"state",state},{"native_status",native["status"]},
            {"original_job",Json(ParentFile(data,native,e["original_native_job_record"].toObject()))},
            {"partial",evaluationAnalysis},{"condition",Json(ParentFile(data,native,e["original_configuration"].toObject()))},
            {"corpus",p6Corpus},{"study",p6Study},{"lock",locked},{"archive",evaluationArchive},
            {"calibration",Json(ParentFile(data,native,e["calibration"].toObject()))},
            {"audit_owner",Json(PostcalRecord(audit["owner"].toObject()))},{"audit_proof",Json(PostcalRecord(audit["proof"].toObject()))}};
        NmsdkTests::AxoneRobustnessPlan::ParentCorpus(Read(root.filePath(NmsdkTests::AxoneRobustnessPlan::CorpusPath(corpus))),corpus,p6Corpus);
        typed::Runtime(condition,binding,plan,partition,corpus,capsule);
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
        const auto index=Json(Read(root.filePath(RobustnessBase+"window-batches-v1/index.json")));
        Need(index.contains("accounted_parent_catalog")==condition.contains("accounted_parent_catalog") &&
            index["accounted_parent_catalog"]==condition["accounted_parent_catalog"],"P7_accounted_index_condition_reference");
        if(condition.contains("accounted_parent_catalog"))AccountedParent(root,data,condition["accounted_parent_catalog"].toObject());
        if(NmsdkTests::AxoneRobustnessPlan::Integer(binding["schema_version"])==3){
            PostcalParent(root,data);AxoneCanonicalStudy::SetUp();return;
        }
        const auto native=ParentPointer(data,binding["evaluation_native_pointer"].toObject(),true);
        const auto analysis=ParentPointer(data,binding["evaluation_analysis_pointer"].toObject(),false);
        Need(binding["evaluation_analysis_result"].toObject()["data_relative_path"].toString()==analysis["attempt_relative"].toString()+"/result.json",
             "P7_parent_analysis_member_changed");
        evaluationAnalysis=Json(ParentFile(data,analysis,binding["evaluation_analysis_result"].toObject()));
        archiveRaw=ParentFile(data,native,binding["evaluation_archive"].toObject());evaluationArchive=Json(archiveRaw);
        locked=Json(ParentFile(data,native,binding["pre_test_lock"].toObject()));
        p6Study=Json(ParentFile(data,native,binding["evaluation_native_study"].toObject()));
        const auto corpusRaw=ParentFile(data,native,binding["evaluation_corpus"].toObject());p6Corpus=Json(corpusRaw);
        NmsdkTests::AxoneRobustnessPlan::ParentCorpus(Read(root.filePath(NmsdkTests::AxoneRobustnessPlan::CorpusPath(corpus))),corpus,p6Corpus);
        if(NmsdkTests::AxoneRobustnessPlan::Integer(binding["schema_version"])==2)RetainedParent(root,data,native);
        else{
            Need(evaluationAnalysis["native_manifest_sha256"]==native["manifest"].toObject()["sha256"],"P7_parent_case_digest_changed");
            NmsdkTests::AxoneRobustnessPlan::Runtime(condition,binding,plan,partition,corpus,locked,evaluationAnalysis,evaluationArchive,p6Study,p6Corpus);
        }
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

// Actual archived metadata only. No NModel and no P7 scientific admission.
#include "AxoneRetainedP7ParentPlan.h"
#include <QCryptographicHash>
#include <QDir>
#include <QFile>
#include <QFileInfo>
#include <QJsonDocument>
#include <QtEndian>
#include <iostream>
#ifdef Q_OS_WIN
#include <Windows.h>
#endif
namespace {
using namespace NmsdkTests::AxoneRetainedP7Plan;
QJsonArray checks;
QString Sha(const QByteArray& raw){return QString::fromLatin1(QCryptographicHash::hash(raw,QCryptographicHash::Sha256).toHex());}
QByteArray Read(const QString& path){QFile file(path);Need(file.open(QIODevice::ReadOnly) && file.size()>0 && file.size()<=32*1024*1024,"retained_probe_metadata_file");return file.readAll();}
QJsonObject Json(const QByteArray& raw){QJsonParseError error;const auto doc=QJsonDocument::fromJson(raw,&error);
    Need(error.error==QJsonParseError::NoError && doc.isObject(),"retained_probe_json_object");return doc.object();}
QString Member(const QDir& root,const QString& name){
    Need(!name.isEmpty() && !QDir::isAbsolutePath(name) && !name.contains('\\') && !name.contains(':') &&
        !name.split('/').contains("..") && QDir::cleanPath(name)==name,"retained_probe_member_relative");
    const QFileInfo file(root.filePath(name));Need(file.isFile() && !file.isSymLink() &&
        file.canonicalFilePath().startsWith(root.canonicalPath()+"/",Qt::CaseInsensitive),"retained_probe_member_scope");return file.absoluteFilePath();
}
QJsonObject Pointer(const QDir& data,const QJsonObject& ref,int role){
    PointerReference(ref);const auto raw=Read(Member(data,ref["archive_relative"].toString()));const auto value=Json(raw);
    Need(raw.size()==ref["bytes"].toInt() && Sha(raw)==ref["sha256"].toString() &&
        value["manifest"].toObject()["sha256"]==ref["manifest_sha256"] &&
        value["archive_id"]==QJsonValue("7d37d9df-beda-4bdd-9cc2-7068e364f154") && value["volume_serial"]==QJsonValue("CC129017"),"retained_probe_pointer_identity");
    if(role==0)OriginalFailedPointerStatus(value["status"].toObject());else PointerStatus(value["status"].toObject(),role==2);
    return value;
}
QByteArray Stored(const QDir& data,const QJsonObject& proof,const QString& relative){
    const auto manifestRaw=Read(Member(data,proof["manifest_relative"].toString()));const auto record=proof["manifest"].toObject();
    Need(manifestRaw.size()==record["bytes"].toInt() && Sha(manifestRaw)==record["sha256"].toString(),"retained_probe_manifest_identity");
    const auto manifest=Json(manifestRaw);Need(manifest["attempt_relative"]==proof["attempt_relative"],"retained_probe_manifest_attempt");
    const auto base=proof["attempt_relative"].toString()+"/";Need(relative.startsWith(base),"retained_probe_artifact_attempt");
    const auto declared=manifest["files"].toObject()[relative.mid(base.size())].toObject();const auto raw=Read(Member(data,relative));
    Need(raw.size()==declared["bytes"].toInt() && Sha(raw)==declared["sha256"].toString(),"retained_probe_manifest_member");return raw;
}
QJsonObject Artifact(const QDir& data,const QJsonObject& proof,const QString& folder,const QJsonObject& study,const QString& name){
    QJsonObject ref;unsigned found=0;
    for(const auto& item:study["artifacts"].toArray()){const auto row=item.toObject();if(row["path"]==QJsonValue(name) || row["path"]==QJsonValue(name+".zlib")){ref=row;++found;}}
    Need(found==1,"retained_probe_unique_artifact");const auto stored=Stored(data,proof,folder+"/"+ref["path"].toString());
    Need(stored.size()==ref["stored_bytes"].toInt() && Sha(stored)==ref["stored_sha256"].toString(),"retained_probe_stored_artifact");
    const auto maximum=Integer(ref["raw_bytes"],32*1024*1024);Need(maximum>0,"retained_probe_raw_budget");QByteArray raw;
    if(ref["encoding"]==QJsonValue("identity"))raw=stored;
    else{Need(ref["encoding"]==QJsonValue("qt-qcompress-zlib-v1") && stored.size()>4 &&
        qFromBigEndian<quint32>(reinterpret_cast<const uchar*>(stored.constData()))==maximum,"retained_probe_compression");raw=qUncompress(stored);}
    Need(raw.size()==int(maximum) && Sha(raw)==ref["raw_sha256"].toString(),"retained_probe_raw_artifact");return Json(raw);
}
struct Fixture {
    QJsonObject condition,original,partial,tail,lock,archive,corpus,study,pointers,oldStatus;
    void Validate()const{Semantic(condition,original,partial,tail,lock,archive,corpus,study);}
};
Fixture Load(const QDir& data,const QJsonObject& row){
    Fixture value;value.pointers=row["references"].toObject();
    const auto old=Pointer(data,value.pointers["original_native_pointer"].toObject(),0),prefix=Pointer(data,value.pointers["partial_analysis_pointer"].toObject(),1),
        native=Pointer(data,value.pointers["tail_native_pointer"].toObject(),2),analysis=Pointer(data,value.pointers["tail_analysis_pointer"].toObject(),1);
    value.oldStatus=old["status"].toObject();const auto result=Json(Stored(data,native,native["attempt_relative"].toString()+"/result.json"));
    Need(result["case_id"]==row["case_id"] && result["compiled_root_commit"]==QJsonValue("63e99adf89d52de7105113ad8878ad35d3f44142") &&
        result["training_executed"]==QJsonValue(false) && result["calibration_executed"]==QJsonValue(false),"retained_probe_actual_native_result");
    const auto folder=native["attempt_relative"].toString()+"/native-gate/native/AxoneRetainedMainEvaluation/"+row["case_id"].toString();
    value.study=Json(Stored(data,native,folder+"/study.json"));
    value.condition=Artifact(data,native,folder,value.study,"condition.json");value.original=Artifact(data,native,folder,value.study,"original-condition.json");
    value.partial=Json(Stored(data,prefix,prefix["attempt_relative"].toString()+"/result.json"));
    Need(value.partial==Artifact(data,native,folder,value.study,"partial-analysis.json"),"retained_probe_same_partial");
    value.tail=Json(Stored(data,analysis,analysis["attempt_relative"].toString()+"/result.json"));
    value.lock=Artifact(data,native,folder,value.study,"pre-test-lock.json");value.archive=Artifact(data,native,folder,value.study,"post-cal-archive.json");
    value.corpus=Artifact(data,native,folder,value.study,"corpus.json");return value;
}
QJsonObject Binding(const Fixture& value){
    const QJsonObject fakePointer{{"archive_relative","Seals/metadata-fixture-not-evidence/pointer.archive.json"},{"bytes",100},{"sha256",QString(64,'a')},{"manifest_sha256",QString(64,'b')}};
    const QJsonObject fakeCatalog{{"kind","axone_distributed_main_completion_reference"},{"schema_version",1},{"complete_original_runtime_attestation",false},
        {"original_runtime_uncertainty_preserved",true},{"reader_producer_root",QString(40,'a')},{"pointer",fakePointer}};
    const QJsonObject evidence{{"kind","axone_retained_main_p6_parent_evidence"},{"schema_version",1},{"original_root_commit","0af2f8e0f6a6b10e2d2a55b6dd1eed0965b0f49e"},
        {"continuation_root_commit","63e99adf89d52de7105113ad8878ad35d3f44142"},{"original_native_execution_verified",false},{"composite_native_execution_verified",false},
        {"new_tail_native_execution_verified",true},{"original_runtime_uncertainty_preserved",true},{"pointers",value.pointers},{"completed_main_catalog",fakeCatalog}};
    return QJsonObject{{"kind","axone_robustness_frozen_parent_binding"},{"schema_version",2},{"evidence_kind","retained_main_composite"},{"source_family","P4"},
        {"model_id",value.condition["id"]},{"span_ms",100},{"classifier_accepted_before_test",false},{"evaluation_native_pointer",value.pointers["tail_native_pointer"]},
        {"evaluation_analysis_pointer",value.pointers["tail_analysis_pointer"]},{"retained_parent_evidence",evidence}};
}
struct RuntimeFixture {
    Fixture parent;QJsonObject c,binding,plan,partition,corpus;
    void Validate()const{NmsdkTests::AxoneRetainedP7Plan::Runtime(c,binding,plan,partition,corpus,parent.lock,parent.tail,parent.archive,parent.study,
        parent.corpus,parent.condition,parent.original,parent.partial);}
};
RuntimeFixture MakeRuntime(const Fixture& parent,const QDir& root,unsigned ordinal=0){
    RuntimeFixture value;value.parent=parent;value.binding=Binding(parent);const QString base="Bin/Configs/SpikeSamples/StructTrain/AxoneTimeLearner/P7/";
    value.plan=Json(Read(root.filePath(base+"all-spans-robustness-execution-source-v1/span100_f20000.json")));
    value.partition=Json(Read(root.filePath(base+"window-batch-source-v1/span100_f20000.json")));
    value.corpus=Json(Read(root.filePath(value.plan["corpus_record"].toObject()["workspace_path"].toString())));
    const auto batches=value.partition["batches"].toArray();Need(ordinal<unsigned(batches.size()),"retained_probe_batch_ordinal");const auto batch=batches[int(ordinal)].toObject();
    value.c={{"kind","axone_robustness_window_batch_configuration"},{"schema_version",1},{"runtime_execution_allowed",true},
        {"id",parent.condition["id"].toString()+"__"+batch["id"].toString()},{"model_id",parent.condition["id"]},{"batch_id",batch["id"]},
        {"data_root","E:\\Nmsdk-AxoneTimeLearner-Data"},{"plan_record",value.partition["execution_plan_record"]},{"corpus_record",value.plan["corpus_record"]},
        {"group_indices",batch["group_indices"]},{"samples",batch["samples"]},{"root_windows",batch["root_windows"]}};return value;
}
QJsonObject CatalogFixture(const Fixture& first,const QJsonObject& originalPlan){
    const auto expected=ExpectedCases(originalPlan);QJsonArray groups,rows;
    for(int i=1;i<=25;++i){QJsonArray cases;for(int j=0;j<10;++j)cases.append(expected[i*10+j]);
        groups.append(QJsonObject{{"group_ordinal",i},{"cases",cases},{"execution_node","AQUA3060"},{"all_owned_jobs_closed",true}});}
    const unsigned oldCounts[]={229,233,230,230,225,223,229,228,228,228};
    for(int i=0;i<260;++i){const auto name=expected[i].toString();const auto span=QRegularExpression("^axone_span(25|50|100|200|480)_").match(name).captured(1).toInt();
        QJsonObject row{{"case_id",name},{"span_ms",span},{"complete_numeric_observations",true},{"classifier_accepted_before_test",false},{"diagnostic_evaluation",true},
            {"source_training_complete",true},{"source_training_native_execution_verified",true},{"training_parent_provenance","direct_training_v1"},
            {"actual_windows",283},{"actual_samples",283*30001},{"calibration",first.partial["calibration"]},
            {"independent_counts",first.tail["independent_counts"]},{"historical_counts",first.tail["historical_counts"]}};
        if(i<10){auto refs=first.pointers;for(const auto& key:{"post_cal_archive","pre_test_lock","original_configuration_record","corpus_record"})refs[key]=first.condition[key];
            row["evidence_kind"]="retained_composite";row["original_root_commit"]="0af2f8e0f6a6b10e2d2a55b6dd1eed0965b0f49e";
            row["continuation_root_commit"]="63e99adf89d52de7105113ad8878ad35d3f44142";row["original_native_execution_verified"]=false;
            row["composite_native_execution_verified"]=false;row["new_tail_native_execution_verified"]=true;row["original_runtime_uncertainty_preserved"]=true;row["references"]=refs;
            row["quantities"]=QJsonObject{{"original_windows",int(oldCounts[i])},{"new_windows",int(283-oldCounts[i])},{"complete_windows",283},
                {"original_samples",int(oldCounts[i]*30001)},{"new_samples",int((283-oldCounts[i])*30001)},{"complete_samples",283*30001}};
        }else{row["evidence_kind"]="direct_main";row["compiled_root_commit"]="b80d969ba8fdd93227673bb6a48047aa28b70c42";
            row["original_native_execution_verified"]=true;row["group_ordinal"]=i/10;row["execution_node"]="AQUA3060";}
        rows.append(row);}
    return QJsonObject{{"kind","axone_completed_distributed_main_evaluation_matrix"},{"schema_version",1},{"analysis_complete",true},{"evaluation_matrix_complete",true},
        {"models_executed_by_reader",false},{"training_repeated",false},{"original_g00_repeated",false},{"complete_original_runtime_attestation",false},
        {"original_runtime_uncertainty_preserved",true},{"reader_producer_root",QString(40,'a')},{"reader_canonical_lf_sha256",QString(64,'a')},{"cases",rows},{"groups",groups}};
}
void Check(const QString& name,bool passed){Need(passed,"retained_probe_check_failed");checks.append(name);}
template<class Change>void Reject(const char* name,const Fixture& original,Change change){auto value=original;change(value);bool rejected=false;
    try{value.Validate();}catch(const std::runtime_error&){rejected=true;}Check(name,rejected);}
template<class F>void ExpectReject(const char* name,F operation){bool rejected=false;try{operation();}catch(const std::runtime_error&){rejected=true;}Check(name,rejected);}
}
int main(int argc,char** argv){try{
    Need(argc==4,"retained_probe_data_join_and_source_required");const QDir data(QString::fromLocal8Bit(argv[1])),root(QString::fromLocal8Bit(argv[3]));
    Need(data.canonicalPath().compare("E:/Nmsdk-AxoneTimeLearner-Data",Qt::CaseInsensitive)==0,"retained_probe_authoritative_root");
    const auto join=Json(Read(QString::fromLocal8Bit(argv[2])));Need(join["finished"]==QJsonValue(true) && join["complete"]==QJsonValue(true),"retained_probe_closed_join");
    const auto rows=join["cases"].toArray();Need(rows.size()==10,"retained_probe_all_ten");Fixture first;QSet<QString> seen;
    unsigned runtimeBatches=0;
    for(int i=0;i<rows.size();++i){auto value=Load(data,rows[i].toObject());value.Validate();const auto id=value.condition["id"].toString();
        Need(!seen.contains(id),"retained_probe_repeated_case");seen.insert(id);Check("actual_parent_"+id,true);
        for(unsigned batch=0;batch<54;++batch){MakeRuntime(value,root,batch).Validate();++runtimeBatches;}
        Check("schema2_all54_batches_"+id,true);if(i==0)first=value;}
    Reject("original_native_not_promoted",first,[](Fixture& x){x.partial["native_execution_verified"]=true;});
    Reject("composite_native_not_promoted",first,[](Fixture& x){x.tail["composite_native_execution_verified"]=true;});
    Reject("new_tail_capture_required",first,[](Fixture& x){x.tail["new_native_execution_verified"]=false;});
    Reject("diagnostic_classifier_not_promoted",first,[](Fixture& x){x.lock["classifier_accepted_before_test"]=true;});
    for(const auto& key:{"trace","observation","physical"})Reject((QString("changed_")+key+"_digest_rejected").toUtf8().constData(),first,[key](Fixture& x){
        auto ledger=x.partial["derived_window_ledger"].toArray();auto row=ledger[0].toObject();auto artifact=row[key].toObject();artifact["raw_sha256"]=QString(64,'0');row[key]=artifact;ledger[0]=row;x.partial["derived_window_ledger"]=ledger;});
    Reject("changed_prefix_chronology_rejected",first,[](Fixture& x){auto rows=x.partial["checked_windows"].toArray();const QJsonValue first=rows.at(0);rows[0]=rows.at(1);rows[1]=first;x.partial["checked_windows"]=rows;});
    Reject("missing_tail_window_rejected",first,[](Fixture& x){auto rows=x.tail["checked_new_windows"].toArray();rows.removeLast();x.tail["checked_new_windows"]=rows;});
    Reject("different_original_train_rejected",first,[](Fixture& x){auto train=x.original["training_binding"].toObject();auto pointer=train["native_pointer"].toObject();pointer["manifest_sha256"]=QString(64,'0');train["native_pointer"]=pointer;x.original["training_binding"]=train;});
    Reject("changed_postcal_graph_rejected",first,[](Fixture& x){x.archive["physical_identity"]=QJsonObject();});
    Reject("different_frequency_rejected",first,[](Fixture& x){x.corpus["frequency_hz"]=40000;});
    QJsonObject binding=Binding(first),evidence=binding["retained_parent_evidence"].toObject(),fakeCatalog=evidence["completed_main_catalog"].toObject();
    Shape(binding);Check("schema2_shape_is_not_catalog_admission",true);
    auto changed=binding;changed["evaluation_native_pointer"]=first.pointers["original_native_pointer"];bool rejected=false;
    try{Shape(changed);}catch(const std::runtime_error&){rejected=true;}Check("original_not_renamed_to_tail",rejected);
    changed=binding;auto e=evidence,cat=fakeCatalog;cat["complete_original_runtime_attestation"]=true;e["completed_main_catalog"]=cat;changed["retained_parent_evidence"]=e;rejected=false;
    try{Shape(changed);}catch(const std::runtime_error&){rejected=true;}Check("global_original_attestation_not_promoted",rejected);
    auto status=first.oldStatus;status["native_checks_passed"]=true;rejected=false;
    try{OriginalFailedPointerStatus(status);}catch(const std::runtime_error&){rejected=true;}Check("original_pointer_stays_failed",rejected);
    const auto runtime=MakeRuntime(first,root);
    ExpectReject("schema2_dropped_batch_group_rejected",[&]{auto x=runtime;auto a=x.c["group_indices"].toArray();a.removeLast();x.c["group_indices"]=a;x.Validate();});
    ExpectReject("schema2_wrong_sample_count_rejected",[&]{auto x=runtime;x.c["samples"]=1;x.Validate();});
    ExpectReject("schema2_changed_corpus_rejected",[&]{auto x=runtime;x.corpus["nominal_target_exact"]=QJsonObject();x.Validate();});
    ExpectReject("schema2_wrong_span_rejected",[&]{auto x=runtime;x.binding["span_ms"]=25;x.Validate();});
    ExpectReject("schema2_different_selected_model_rejected",[&]{auto x=runtime;x.c["model_id"]="other";x.Validate();});
    ExpectReject("schema2_missing_window_reset_rejected",[&]{auto x=runtime;auto groups=x.plan["groups"].toArray();auto group=groups[0].toObject();auto rows=group["windows"].toArray();auto row=rows[0].toObject();row["reset_before_window"]=false;rows[0]=row;group["windows"]=rows;groups[0]=group;x.plan["groups"]=groups;x.Validate();});
    const auto originalPlan=Json(Read(root.filePath("Bin/Configs/SpikeSamples/StructTrain/AxoneTimeLearner/P6/main-matrix-26x10-v1/plan.json"))),catalog=CatalogFixture(first,originalPlan);
    const auto selected=Catalog(catalog,binding,originalPlan);Check("catalog_shape_is_not_actual_Native_admission",true);
    ExpectReject("catalog_missing_case_rejected",[&]{auto v=catalog;auto a=v["cases"].toArray();a.removeLast();v["cases"]=a;Catalog(v,binding,originalPlan);});
    ExpectReject("catalog_duplicate_case_rejected",[&]{auto v=catalog;auto a=v["cases"].toArray();a[1]=a.at(0);v["cases"]=a;Catalog(v,binding,originalPlan);});
    ExpectReject("catalog_missing_group_rejected",[&]{auto v=catalog;auto a=v["groups"].toArray();a.removeLast();v["groups"]=a;Catalog(v,binding,originalPlan);});
    ExpectReject("catalog_unclosed_group_rejected",[&]{auto v=catalog;auto a=v["groups"].toArray();auto g=a[0].toObject();g["all_owned_jobs_closed"]=false;a[0]=g;v["groups"]=a;Catalog(v,binding,originalPlan);});
    ExpectReject("catalog_old_native_promotion_rejected",[&]{auto v=catalog;auto a=v["cases"].toArray();auto r=a[0].toObject();r["original_native_execution_verified"]=true;a[0]=r;v["cases"]=a;Catalog(v,binding,originalPlan);});
    ExpectReject("catalog_classifier_promotion_rejected",[&]{auto v=catalog;auto a=v["cases"].toArray();auto r=a[0].toObject();r["classifier_accepted_before_test"]=true;a[0]=r;v["cases"]=a;Catalog(v,binding,originalPlan);});
    ExpectReject("catalog_different_selected_pointer_rejected",[&]{auto b=binding;auto e=b["retained_parent_evidence"].toObject();auto refs=e["pointers"].toObject();auto p=refs["original_native_pointer"].toObject();p["sha256"]=QString(64,'0');refs["original_native_pointer"]=p;e["pointers"]=refs;b["retained_parent_evidence"]=e;Catalog(catalog,b,originalPlan);});
    ExpectReject("catalog_changed_original_plan_rejected",[&]{auto p=originalPlan;auto groups=p["groups"].toArray();auto g=groups[0].toObject();auto a=g["condition_ids"].toArray();a[0]="other_case";g["condition_ids"]=a;groups[0]=g;p["groups"]=groups;Catalog(catalog,binding,p);});
    ExpectReject("catalog_wrong_direct_kernel_rejected",[&]{auto v=catalog;auto a=v["cases"].toArray();auto r=a[10].toObject();r["compiled_root_commit"]="wrong";a[10]=r;v["cases"]=a;Catalog(v,binding,originalPlan);});
    QJsonArray queueGroups;for(int i=1;i<=25;++i)queueGroups.append(QJsonObject{{"group_ordinal",i},{"phase","complete"}});
    const auto liveQueue=Json(Read(ControlPath(0)));QJsonArray authorityDocuments,authorityRecords;
    for(unsigned i=0;i<AuthorityEvidenceCount;++i){const auto path=AuthorityEvidencePath(i);const auto raw=Read(path);authorityDocuments.append(Json(raw));
        authorityRecords.append(QJsonObject{{"path",path},{"bytes",raw.size()},{"sha256",Sha(raw)}});}
    // Keep the exact path spelling in the immutable predecessor reference.
    authorityRecords[0]=authorityDocuments[3].toObject()["predecessor"];
    authorityRecords[3]=liveQueue["predecessor"];authorityRecords[6]=liveQueue["observer_fence"];
    {const auto ref=authorityRecords[0].toObject();const auto raw=Read(AuthorityEvidencePath(0));auto path=ref["path"].toString();path.replace('\\','/');
        Need(ref.size()==3 && path==AuthorityEvidencePath(0) && raw.size()==ref["bytes"].toInt() && Sha(raw)==ref["sha256"].toString(),"retained_probe_actual_predecessor_bytes");}
    AuthorityEvidence(liveQueue,authorityDocuments,authorityRecords,originalPlan);Check("actual_successor_provenance_without_queue_completion",true);
    Check("CPP_control_path_uses_qualified_successor",ControlPath(0)==QString("C:/Projects/nmsdk-axone-control/peer-main-queue250-authority-n15-01/result.json"));
    auto queue=liveQueue;queue["finished"]=true;queue["complete"]=true;queue["groups"]=queueGroups;
    const QJsonObject closedJob{{"execution","completed"},{"validity","valid"},{"returncode",0},{"all_processes_closed",true},{"descendants_terminated",false}};
    QJsonArray tailCases;const auto expected=ExpectedCases(originalPlan);for(int i=0;i<10;++i)tailCases.append(QJsonObject{{"case_id",expected[i]},{"native_checks_passed",true},{"reader_complete",true},{"reader_owned_job",closedJob}});
    const QJsonObject owner{{"kind","axone_retained_main_group_owner"},{"finished",true},{"complete",true},{"all_owned_worker_jobs_closed",true},
        {"original_native_execution_verified",false},{"original_runtime_uncertainty_preserved",true},{"training_repeated",false},{"calibration_repeated",false},{"cases",tailCases}};
    Control(0,queue,originalPlan);Check("queue_control_shape_only_supported",true);Control(1,owner,originalPlan);Check("retained_control_shape_only_supported",true);
    Control(1,Json(Read(ControlPath(1))),originalPlan);Check("actual_closed_retained_owner_control",true);
    ExpectReject("successor_changed_predecessor_digest_rejected",[&]{auto v=liveQueue;auto r=v["predecessor"].toObject();r["sha256"]=QString(64,'0');v["predecessor"]=r;AuthorityEvidence(v,authorityDocuments,authorityRecords,originalPlan);});
    ExpectReject("failed_predecessor_cannot_be_promoted",[&]{auto a=authorityDocuments;auto v=a[0].toObject();v["complete"]=true;a[0]=v;AuthorityEvidence(liveQueue,a,authorityRecords,originalPlan);});
    ExpectReject("foreign_authority_implementation_rejected",[&]{auto v=liveQueue;v["authority_implementation_commit"]=QString(40,'0');AuthorityEvidence(v,authorityDocuments,authorityRecords,originalPlan);});
    ExpectReject("under_enrolled_authority_qualification_rejected",[&]{auto a=authorityDocuments;auto v=a[1].toObject();v["tests_passed"]=8;a[1]=v;AuthorityEvidence(liveQueue,a,authorityRecords,originalPlan);});
    ExpectReject("terminated_authority_qualification_rejected",[&]{auto a=authorityDocuments;auto v=a[1].toObject();auto j=v["test_owned_job"].toObject();j["descendants_terminated"]=true;v["test_owned_job"]=j;a[1]=v;AuthorityEvidence(liveQueue,a,authorityRecords,originalPlan);});
    ExpectReject("running_old_authority_launch_fence_rejected",[&]{auto a=authorityDocuments;auto v=a[2].toObject();v["original_task_not_running"]=false;a[2]=v;AuthorityEvidence(liveQueue,a,authorityRecords,originalPlan);});
    ExpectReject("changed_launch_fence_predecessor_rejected",[&]{auto a=authorityDocuments;auto v=a[2].toObject();v["predecessor_record"]=QJsonObject();a[2]=v;AuthorityEvidence(liveQueue,a,authorityRecords,originalPlan);});
    ExpectReject("different_bootstrap_node_rejected",[&]{auto a=authorityDocuments;auto v=a[0].toObject();auto g=v["groups"].toArray();auto r=g[0].toObject();r["execution_node"]="AQUA3060";g[0]=r;v["groups"]=g;a[0]=v;AuthorityEvidence(liveQueue,a,authorityRecords,originalPlan);});
    ExpectReject("foreign_authority_evidence_path_rejected",[&]{auto a=authorityRecords;auto r=a[1].toObject();r["path"]="C:/foreign/result.json";a[1]=r;AuthorityEvidence(liveQueue,authorityDocuments,a,originalPlan);});
    ExpectReject("missing_authority_evidence_rejected",[&]{auto a=authorityDocuments;a.removeLast();AuthorityEvidence(liveQueue,a,authorityRecords,originalPlan);});
    ExpectReject("science_execution_by_authority_rejected",[&]{auto v=liveQueue;v["models_executed_by_authority"]=true;AuthorityEvidence(v,authorityDocuments,authorityRecords,originalPlan);});
    ExpectReject("incomplete_queue_control_rejected",[&]{auto v=queue;v["finished"]=false;Control(0,v,originalPlan);});
    ExpectReject("duplicate_queue_group_rejected",[&]{auto v=queue;auto a=v["groups"].toArray();a[1]=a.at(0);v["groups"]=a;Control(0,v,originalPlan);});
    ExpectReject("tail_owner_original_promotion_rejected",[&]{auto v=owner;v["original_native_execution_verified"]=true;Control(1,v,originalPlan);});
    ExpectReject("terminated_tail_reader_rejected",[&]{auto v=owner;auto a=v["cases"].toArray();auto r=a[0].toObject();auto j=r["reader_owned_job"].toObject();j["descendants_terminated"]=true;r["reader_owned_job"]=j;a[0]=r;v["cases"]=a;Control(1,v,originalPlan);});
    ExpectReject("missing_tail_reader_rejected",[&]{auto v=owner;auto a=v["cases"].toArray();a.removeLast();v["cases"]=a;Control(1,v,originalPlan);});
    Check("CPP_pipeline_has_eight_immutable_proofs",AuthorityEvidenceCount==8);
    ExpectReject("pipeline246_failure_cannot_disappear",[&]{auto a=authorityDocuments;auto v=a[3].toObject();v["failures"]=QJsonArray();a[3]=v;AuthorityEvidence(liveQueue,a,authorityRecords,originalPlan);});
    ExpectReject("pipeline246_foreign_failure_rejected",[&]{auto a=authorityDocuments;auto v=a[3].toObject();auto f=v["failures"].toArray();auto r=f[0].toObject();r["error"]="foreign";f[0]=r;v["failures"]=f;a[3]=v;AuthorityEvidence(liveQueue,a,authorityRecords,originalPlan);});
    ExpectReject("pipeline246_finished_cannot_be_rewritten",[&]{auto a=authorityDocuments;auto v=a[3].toObject();v["finished"]=true;a[3]=v;AuthorityEvidence(liveQueue,a,authorityRecords,originalPlan);});
    ExpectReject("pipeline235_finished_cannot_be_rewritten",[&]{auto a=authorityDocuments;auto v=a[4].toObject();v["finished"]=true;a[4]=v;AuthorityEvidence(liveQueue,a,authorityRecords,originalPlan);});
    ExpectReject("pipeline_numeric_barrier_cannot_be_waived",[&]{auto v=liveQueue;v["full_numeric_reading_still_required_for_every_group"]=false;AuthorityEvidence(v,authorityDocuments,authorityRecords,originalPlan);});
    ExpectReject("pipeline_under_enrolled_source_rejected",[&]{auto a=authorityDocuments;auto v=a[5].toObject();v["source_tests_passed"]=31;a[5]=v;AuthorityEvidence(liveQueue,a,authorityRecords,originalPlan);});
    ExpectReject("pipeline_changed_release_digest_rejected",[&]{auto a=authorityDocuments;auto v=a[5].toObject();v["g01_transport_release_record"]=QJsonObject();a[5]=v;AuthorityEvidence(liveQueue,a,authorityRecords,originalPlan);});
    ExpectReject("pipeline_model_stops_rejected",[&]{auto a=authorityDocuments;auto v=a[6].toObject();v["models_stopped"]=true;a[6]=v;AuthorityEvidence(liveQueue,a,authorityRecords,originalPlan);});
    ExpectReject("pipeline_foreign_observer_pid_rejected",[&]{auto a=authorityDocuments;auto v=a[6].toObject();auto t=v["targets"].toArray();auto r=t[0].toObject();r["pid"]=1;t[0]=r;v["targets"]=t;a[6]=v;AuthorityEvidence(liveQueue,a,authorityRecords,originalPlan);});
    ExpectReject("pipeline_reused_observer_pid_rejected",[&]{auto a=authorityDocuments;auto v=a[6].toObject();auto t=v["targets"].toArray();auto r=t[0].toObject();r["identity"]=QJsonObject();t[0]=r;v["targets"]=t;a[6]=v;AuthorityEvidence(liveQueue,a,authorityRecords,originalPlan);});
    ExpectReject("pipeline_reader249_stop_rejected",[&]{auto a=authorityDocuments;auto v=a[6].toObject();v["separate_g01_reader_not_touched"]=false;a[6]=v;AuthorityEvidence(liveQueue,a,authorityRecords,originalPlan);});
    ExpectReject("pipeline_changed235_bytes_rejected",[&]{auto a=authorityDocuments;auto v=a[6].toObject();v["first235_record"]=QJsonObject();a[6]=v;AuthorityEvidence(liveQueue,a,authorityRecords,originalPlan);});
    ExpectReject("pipeline_release_not_numeric_attestation",[&]{auto a=authorityDocuments;auto v=a[7].toObject();v["full_numeric_reading_attested"]=true;a[7]=v;AuthorityEvidence(liveQueue,a,authorityRecords,originalPlan);});
    ExpectReject("pipeline_release_not_classifier_attestation",[&]{auto a=authorityDocuments;auto v=a[7].toObject();v["classification_attested"]=true;a[7]=v;AuthorityEvidence(liveQueue,a,authorityRecords,originalPlan);});
    ExpectReject("pipeline_missing_native_transport_case_rejected",[&]{auto a=authorityDocuments;auto v=a[7].toObject();auto r=v["cases"].toArray();r.removeLast();v["cases"]=r;a[7]=v;AuthorityEvidence(liveQueue,a,authorityRecords,originalPlan);});
    SelectedOutcome(selected,first.condition,first.original,first.partial,first.tail);Check("catalog_selected_observations_bound",true);
    ExpectReject("catalog_different_counts_rejected",[&]{auto v=selected;v["independent_counts"]=QJsonObject();SelectedOutcome(v,first.condition,first.original,first.partial,first.tail);});
    ExpectReject("catalog_different_physical_archive_rejected",[&]{auto v=selected;auto r=v["references"].toObject();r["post_cal_archive"]=QJsonObject();v["references"]=r;SelectedOutcome(v,first.condition,first.original,first.partial,first.tail);});
    ExpectReject("catalog_different_train_status_rejected",[&]{auto v=selected;v["source_training_complete"]=false;SelectedOutcome(v,first.condition,first.original,first.partial,first.tail);});
    ExpectReject("actual_unclosed_main_queue_blocks_CPP_admission",[&]{Control(0,liveQueue,originalPlan);});
    Need(checks.size()==78 && runtimeBatches==540,"retained_probe_exact_checks");QString loadedQt;
#ifdef Q_OS_WIN
    wchar_t module[32768];const auto n=GetModuleFileNameW(GetModuleHandleW(L"Qt5Core.dll"),module,32768);Need(n>0 && n<32768,"retained_probe_qt_capture");loadedQt=QString::fromWCharArray(module,int(n));
#endif
    std::cout<<QJsonDocument(QJsonObject{{"kind","axone_retained_p7_parent_metadata_probe"},{"checks",checks},{"checks_passed",checks.size()},
        {"actual_retained_parents",10},{"schema2_batches_checked",int(runtimeBatches)},{"models_created",0},{"P7_native_binding_admitted",false},{"global_catalog_fixture_is_source_only",true},{"loaded_qt_core",loadedQt}}).toJson(QJsonDocument::Compact).constData()<<'\n';return 0;
}catch(const std::exception& error){std::cerr<<error.what()<<'\n';return 1;}}

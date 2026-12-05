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
void Check(const QString& name,bool passed){Need(passed,"retained_probe_check_failed");checks.append(name);}
template<class Change>void Reject(const char* name,const Fixture& original,Change change){auto value=original;change(value);bool rejected=false;
    try{value.Validate();}catch(const std::runtime_error&){rejected=true;}Check(name,rejected);}
}
int main(int argc,char** argv){try{
    Need(argc==3,"retained_probe_data_and_join_required");const QDir data(QString::fromLocal8Bit(argv[1]));
    Need(data.canonicalPath().compare("E:/Nmsdk-AxoneTimeLearner-Data",Qt::CaseInsensitive)==0,"retained_probe_authoritative_root");
    const auto join=Json(Read(QString::fromLocal8Bit(argv[2])));Need(join["finished"]==QJsonValue(true) && join["complete"]==QJsonValue(true),"retained_probe_closed_join");
    const auto rows=join["cases"].toArray();Need(rows.size()==10,"retained_probe_all_ten");Fixture first;QSet<QString> seen;
    for(int i=0;i<rows.size();++i){auto value=Load(data,rows[i].toObject());value.Validate();const auto id=value.condition["id"].toString();
        Need(!seen.contains(id),"retained_probe_repeated_case");seen.insert(id);Check("actual_parent_"+id,true);if(i==0)first=value;}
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
    const QJsonObject fakeCatalogPointer{{"archive_relative","Seals/metadata-fixture-not-evidence/pointer.archive.json"},{"bytes",100},{"sha256",QString(64,'a')},{"manifest_sha256",QString(64,'b')}};
    const QJsonObject fakeCatalog{{"kind","axone_distributed_main_completion_reference"},{"schema_version",1},{"complete_original_runtime_attestation",false},
        {"original_runtime_uncertainty_preserved",true},{"reader_producer_root",QString(40,'a')},{"pointer",fakeCatalogPointer}};
    QJsonObject evidence{{"kind","axone_retained_main_p6_parent_evidence"},{"schema_version",1},{"original_root_commit","0af2f8e0f6a6b10e2d2a55b6dd1eed0965b0f49e"},
        {"continuation_root_commit","63e99adf89d52de7105113ad8878ad35d3f44142"},{"original_native_execution_verified",false},{"composite_native_execution_verified",false},
        {"new_tail_native_execution_verified",true},{"original_runtime_uncertainty_preserved",true},{"pointers",first.pointers},{"completed_main_catalog",fakeCatalog}};
    QJsonObject binding{{"kind","axone_robustness_frozen_parent_binding"},{"schema_version",2},{"evidence_kind","retained_main_composite"},{"source_family","P4"},
        {"model_id",first.condition["id"]},{"span_ms",100},{"classifier_accepted_before_test",false},{"evaluation_native_pointer",first.pointers["tail_native_pointer"]},
        {"evaluation_analysis_pointer",first.pointers["tail_analysis_pointer"]},{"retained_parent_evidence",evidence}};
    Shape(binding);Check("schema2_shape_is_not_catalog_admission",true);
    auto changed=binding;changed["evaluation_native_pointer"]=first.pointers["original_native_pointer"];bool rejected=false;
    try{Shape(changed);}catch(const std::runtime_error&){rejected=true;}Check("original_not_renamed_to_tail",rejected);
    changed=binding;auto e=evidence,cat=fakeCatalog;cat["complete_original_runtime_attestation"]=true;e["completed_main_catalog"]=cat;changed["retained_parent_evidence"]=e;rejected=false;
    try{Shape(changed);}catch(const std::runtime_error&){rejected=true;}Check("global_original_attestation_not_promoted",rejected);
    auto status=first.oldStatus;status["native_checks_passed"]=true;rejected=false;
    try{OriginalFailedPointerStatus(status);}catch(const std::runtime_error&){rejected=true;}Check("original_pointer_stays_failed",rejected);
    Need(checks.size()==26,"retained_probe_exact_checks");QString loadedQt;
#ifdef Q_OS_WIN
    wchar_t module[32768];const auto n=GetModuleFileNameW(GetModuleHandleW(L"Qt5Core.dll"),module,32768);Need(n>0 && n<32768,"retained_probe_qt_capture");loadedQt=QString::fromWCharArray(module,int(n));
#endif
    std::cout<<QJsonDocument(QJsonObject{{"kind","axone_retained_p7_parent_metadata_probe"},{"checks",checks},{"checks_passed",checks.size()},
        {"actual_retained_parents",10},{"models_created",0},{"P7_native_binding_admitted",false},{"global_catalog_fixture_is_source_only",true},{"loaded_qt_core",loadedQt}}).toJson(QJsonDocument::Compact).constData()<<'\n';return 0;
}catch(const std::exception& error){std::cerr<<error.what()<<'\n';return 1;}}

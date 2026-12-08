#pragma once
#include "AxoneRetainedPostCalImportPlan.h"
#include "AxoneRetainedP7ParentPlan.h"
#include <QDir>
#include <utility>

namespace NmsdkTests::AxoneRetainedPostCalP7 {
using namespace NmsdkTests::AxoneRobustnessPlan;
inline void FixedReference(const QJsonObject& r,const char* path,unsigned bytes,const char* sha){
    Need(r.size()==3 && QDir::fromNativeSeparators(r["path"].toString())==QString::fromLatin1(path) &&
        Integer(r["bytes"])==bytes && r["sha256"]==QJsonValue(sha),"P7_postcal_exact_actual_reference");
}
inline void ColdReferences(const QJsonObject& r){
    Need(r.size()==3,"P7_postcal_cold_reference_set");
    FixedReference(r["owner"].toObject(),"C:/Projects/nmsdk-axone-control/postcal-cold366-reading-owner-01/result.json",1276,
        "f3c42c7c25a9a62797502595b5017af148361c776204c3edea14ec16e7ec71e4");
    FixedReference(r["proof"].toObject(),"E:/Nmsdk-AxoneTimeLearner-Data/Reviews/postcal-cold366-reading-01/verification.json",5927,
        "d57e6f831f347cdabe652648a0cc71319034322e32b9b5694cedbce0de6f574c");
    FixedReference(r["pointer"].toObject(),"E:/Nmsdk-AxoneTimeLearner-Data/Seals/postcal-cold10-11f9820c-n15-01/pointer.archive.json",1055,
        "bf7fb032fc494069396ae6fbc8427d9615b2dc7a4ad2697fb65f714b271bd17c");
}
inline void IdentityMember(const QJsonObject& artifact,const QJsonObject& record){
    Need(artifact["encoding"]==QJsonValue("identity") && artifact["raw_bytes"]==record["bytes"] &&
        artifact["stored_bytes"]==record["bytes"] && artifact["raw_sha256"]==record["sha256"] &&
        artifact["stored_sha256"]==record["sha256"] &&
        QDir::fromNativeSeparators(record["path"].toString())=="E:/Nmsdk-AxoneTimeLearner-Data/"+artifact["data_relative_path"].toString(),
        "P7_postcal_same_original_identity_member");
}
inline void Shape(const QJsonObject& b){
    const auto e=b["retained_postcal_parent_evidence"].toObject(),s=e["state"].toObject();
    AxoneRetainedPostCalImport::State(s);
    const auto calibration=s["calibration"].toObject();
    Need(calibration["state"]==QJsonValue("NoMeasuredGap") && calibration["confirmed"]==QJsonValue(false) &&
        calibration["threshold"]==QJsonValue(1.),"P7_postcal_original_calibration");
    Need(b["kind"]==QJsonValue("axone_robustness_frozen_parent_binding") && Integer(b["schema_version"])==3 &&
        b["evidence_kind"]==QJsonValue("retained_postcal_partial") && b["model_id"]==s["model_id"] &&
        b["source_family"]==QJsonValue("P4") && Integer(b["span_ms"])==200 &&
        b["classifier_accepted_before_test"]==QJsonValue(false) &&
        e["kind"]==QJsonValue("axone_retained_postcal_p7_parent_evidence") && Integer(e["schema_version"])==1,
        "P7_postcal_finite_binding_scope");
    FixedReference(e["audit_policy"].toObject(),"C:/Projects/nmsdk-axone-control/retained-postcal355-source-01/protocol.json",13335,
        "2d1eb0ca36fd5288a636067c8254cd0e8c4b62719f2d8ca5fd937f6d9eb1ee62");
    ColdReferences(e["cold_import_admission"].toObject());
    Need(e["actual_cold_import_verified"]==QJsonValue(true) &&
        e["original_runtime_uncertainty_preserved"]==QJsonValue(true) &&
        e["original_runtime_status"]==QJsonValue(Integer(s["ordinal"])<69?"captured_failed":"unknown"),
        "P7_postcal_preserve_distinct_original_runtime");
    for(const auto& key:{"original_p6_native_execution_verified","original_p6_complete_test_attested","global_p7_matrix_admitted"})
        Need(e[key]==QJsonValue(false),"P7_postcal_no_historical_or_global_promotion");
    const auto a=s["artifacts"].toObject();
    Need(b["evaluation_archive"]==a["evaluation-archive.json"] && b["pre_test_lock"]==a["pre-test-lock.json"] &&
        b["evaluation_corpus"]==a["corpus.json"],"P7_postcal_same_frozen_artifacts");
    IdentityMember(e["original_native_job_record"].toObject(),s["original_native_job_record"].toObject());
    IdentityMember(b["evaluation_analysis_result"].toObject(),s["existing_numeric_result"].toObject());
    for(const auto& pair:{std::pair<const char*,const char*>{"evaluation_native_pointer","original_native_pointer"},
                         {"evaluation_analysis_pointer","existing_numeric_pointer"}}){
        const auto ref=b[pair.first].toObject(),original=s[pair.second].toObject();
        AxoneRetainedP7Plan::PointerReference(ref);
        Need(ref["bytes"]==original["bytes"] && ref["sha256"]==original["sha256"] &&
            QDir::fromNativeSeparators(original["path"].toString())=="E:/Nmsdk-AxoneTimeLearner-Data/"+ref["archive_relative"].toString(),
            "P7_postcal_same_original_pointer");
    }
}
inline void Cold(const QJsonObject& owner,const QJsonObject& proof){
    const auto j=owner["owned_job"].toObject();
    Need(owner["kind"]==QJsonValue("axone_retained_postcal_cold10_independent_reading_owner") &&
        owner["finished"]==QJsonValue(true) && owner["complete"]==QJsonValue(true) &&
        j["execution"]==QJsonValue("completed") && j["validity"]==QJsonValue("valid") && Integer(j["returncode"])==0 &&
        j["all_processes_closed"]==QJsonValue(true) && j["descendants_terminated"]==QJsonValue(false),"P7_postcal_closed_cold_reader");
    Need(proof["kind"]==QJsonValue("axone_retained_postcal_cold10_independent_reading") &&
        proof["producer_root"]==QJsonValue("39d881857ebe660e101a9a267db8c2ebc30ffcef") &&
        proof["complete"]==QJsonValue(true) && proof["actual_cold_import_verified"]==QJsonValue(true) &&
        proof["full_seal_verified_before_and_after"]==QJsonValue(true) &&
        proof["original_p6_uncertainty_preserved"]==QJsonValue(true) && proof["base_sdk_unchanged"]==QJsonValue(true) &&
        Integer(proof["model_calculate_calls"])==0,"P7_postcal_actual_cold_reading");
    for(const auto& key:{"models_repeated","training_performed","calibration_performed","full_P7_accepted"})
        Need(proof[key]==QJsonValue(false),"P7_postcal_cold_reading_scope");
    const auto rows=proof["cases"].toArray();Need(rows.size()==10,"P7_postcal_all_ten_cold_rows");
    for(int i=0;i<rows.size();++i){const auto r=rows[i].toObject();
        Need(r["model_id"]==QJsonValue(AxoneRetainedPostCalImport::Cases()[i]) &&
            r["complete"]==QJsonValue(true) && r["actual_cold_import_verified"]==QJsonValue(true),"P7_postcal_exact_cold_row");}
}
inline void Runtime(const QJsonObject& condition,const QJsonObject& binding,const QJsonObject& plan,
    const QJsonObject& partition,const QJsonObject& corpus,const QJsonObject& capsule){
    Shape(binding);AxoneRetainedPostCalImport::Semantic(capsule);
    Need(capsule["state"]==binding["retained_postcal_parent_evidence"].toObject()["state"],"P7_postcal_exact_runtime_state");
    RuntimeDeclaration(condition,binding,plan,partition,corpus,capsule["corpus"].toObject(),3);
    RuntimeWindows(condition,plan,corpus);
}
}

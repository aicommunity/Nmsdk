#pragma once
#include "AxoneRobustnessWindowPlan.h"
#include <QStringList>

namespace NmsdkTests::AxoneRetainedPostCalImport {
using namespace NmsdkTests::AxoneRobustnessPlan;
inline QStringList Cases(){return {
    "axone_span200_c1000pf_ns_hetero_s05_b2048","axone_span200_c1000pf_ns_hetero_s06_b2048",
    "axone_span200_c1000pf_ns_hetero_s07_b2048","axone_span200_c1000pf_ns_hetero_s08_b2048",
    "axone_span200_c1000pf_ns_hetero_s09_b2048","axone_span200_c1000pf_rs_canonical_b128",
    "axone_span200_c1000pf_rs_canonical_b2048","axone_span200_c1000pf_rs_canonical_b512",
    "axone_span200_c1000pf_rs_hetero_s00_b2048","axone_span200_c1000pf_rs_hetero_s01_b2048"};}
inline void OriginalStatus(const QJsonObject& s,unsigned ordinal){
    Need(ordinal>=60 && ordinal<70 && s["role"]==QJsonValue("native") &&
        s["native_checks_passed"]==QJsonValue(false) && s["process_closure"]==QJsonValue("bound_windows_job_closed"),
        "postcal_original_failed_pointer");
    const auto p=s["process_evidence"].toObject();Need(p["execution"]==QJsonValue("process_error"),"postcal_original_error_execution");
    if(ordinal<69)Need(s["complete"]==QJsonValue(true) && s["validity"]==QJsonValue("valid") &&
        p["runtime_provenance"]==QJsonValue("loaded_files_captured") && p["cooperative_capture"]==QJsonValue("completed"),
        "postcal_preserve_captured_runtime");
    else Need(s["complete"]==QJsonValue(false) && s.contains("validity") && s["validity"].isNull() &&
        p["validity"]==QJsonValue("invalid_or_incomplete") && p.contains("runtime_provenance") &&
        p["runtime_provenance"].isNull() && p.contains("cooperative_capture") && p["cooperative_capture"].isNull(),
        "postcal_preserve_missing_runtime_metadata");
}
inline void State(const QJsonObject& s){
    const auto ordinal=Integer(s["ordinal"]);const auto names=Cases();
    Need(s["kind"]==QJsonValue("axone_retained_postcal_parent_state") && Integer(s["schema_version"])==1 &&
        ordinal>=60 && ordinal<70 && s["model_id"]==QJsonValue(names[int(ordinal)-60]) &&
        s["source_family"]==QJsonValue("P4") && Integer(s["span_ms"])==200 && Integer(s["frequency_hz"])==20000 &&
        Integer(s["M"])==4 && s["original_compiled_root_commit"]==QJsonValue("b80d969ba8fdd93227673bb6a48047aa28b70c42") &&
        s["restoration"]==QJsonValue("persistent_parameters_into_reset_dynamics") &&
        s["potential_units"]==QJsonValue("arbitrary_model_units"),"postcal_state_domain");
    for(const auto& key:{"dynamic_checkpoint","classifier_accepted_before_test","original_p6_native_execution_verified",
        "original_p6_complete_test_attested","actual_cold_import_verified","p7_parent_admitted",
        "new_p7_native_authorized","global_p7_catalog_supplied"})
        Need(s[key]==QJsonValue(false),"postcal_source_state_must_not_promote_history");
    for(const auto& key:{"training_complete","training_native_execution_verified","diagnostic_evaluation","original_runtime_uncertainty_preserved"})
        Need(s[key]==QJsonValue(true),"postcal_actual_state_evidence");
    const auto old=Integer(s["original_complete_numeric_windows"]),missing=Integer(s["original_missing_windows"]);
    Need(old>17 && old<283 && missing>0 && old+missing==283 &&
        s["original_rejected_windows"].isArray() && s["original_clock_gaps"].isArray() &&
        Integer(s["full_p7_scope_parents"])==310 && Integer(s["full_p7_scope_batches"])==16740,"postcal_keep_full_scope_and_partial_windows");
}
inline void Audit(const QJsonObject& s,const QJsonObject& owner,const QJsonObject& proof){
    State(s);const auto ref=s["audit_reference"].toObject(),job=owner["owned_job"].toObject();
    Need(ref["producer_root"]==QJsonValue("330aa62370da43acf2d2a693e739ad605716b472") &&
        owner["kind"]==QJsonValue("axone_retained_postcal355_owner") && owner["producer_root"]==ref["producer_root"] &&
        owner["verification"]==ref["proof"] && owner["finished"]==QJsonValue(true) && owner["complete"]==QJsonValue(true) &&
        job["execution"]==QJsonValue("completed") && job["validity"]==QJsonValue("valid") && Integer(job["returncode"])==0 &&
        job["all_processes_closed"]==QJsonValue(true) && job["descendants_terminated"]==QJsonValue(false),
        "postcal_actual_closed_document_audit");
    Need(proof["kind"]==QJsonValue("axone_retained_postcal_documents_audit") && Integer(proof["schema_version"])==1 &&
        proof["finished"]==QJsonValue(true) && proof["complete"]==QJsonValue(true) && proof["compiled_sdk_unchanged"]==QJsonValue(true) &&
        Integer(proof["full_p7_scope_parents"])==310 && Integer(proof["full_p7_scope_batches"])==16740,"postcal_full_document_audit");
    for(const auto& key:{"models_executed","numeric_trace_audit_repeated","p7_parent_admitted","full_p6_test_attested"})
        Need(proof[key]==QJsonValue(false),"postcal_audit_is_not_native_admission");
    const auto rows=proof["cases"].toArray();Need(rows.size()==10,"postcal_all_ten_audit_rows");
    QJsonObject selected;
    for(int i=0;i<rows.size();++i){const auto r=rows[i].toObject();
        Need(Integer(r["ordinal"])==unsigned(60+i) && r["case_id"]==QJsonValue(Cases()[i]),"postcal_exact_audit_case_order");
        if(r["case_id"]==s["model_id"])selected=r;}
    Need(selected["frozen_postcal_documents_verified"]==QJsonValue(true) &&
        selected["calibration_measurements_verified"]==QJsonValue(true),"postcal_selected_document_evidence");
    for(const auto& key:{"original_native_pointer","existing_numeric_pointer","existing_numeric_result","original_native_job_record",
        "original_complete_numeric_windows","original_missing_windows","original_rejected_windows","original_clock_gaps","original_reconstruction_field"})
        Need(selected[key]==s[key],"postcal_selected_state_matches_audit");
}
inline void Semantic(const QJsonObject& x){
    const auto s=x["state"].toObject();Audit(s,x["audit_owner"].toObject(),x["audit_proof"].toObject());
    OriginalStatus(x["native_status"].toObject(),Integer(s["ordinal"]));
    const auto job=x["original_job"].toObject(),p=x["partial"].toObject(),lock=x["lock"].toObject(),
        archive=x["archive"].toObject(),condition=x["condition"].toObject(),corpus=x["corpus"].toObject(),
        study=x["study"].toObject(),calibration=x["calibration"].toObject();
    Need(job["execution"]==QJsonValue("process_error") && Integer(job["returncode"])==1 &&
        job["all_processes_closed"]==QJsonValue(true) && job["descendants_terminated"]==QJsonValue(false),"postcal_closed_original_error");
    Need(study["kind"]==QJsonValue("axone_main_evaluation_observation") && study["complete"]==QJsonValue(false) &&
        study["id"]==s["model_id"] && condition["id"]==s["model_id"] && p["case_id"]==s["model_id"] &&
        p["analysis_complete"]==QJsonValue(true) && p["finished"]==QJsonValue(true) &&
        p["numeric_identity_audit_complete"]==QJsonValue(true) &&
        p["original_runtime_provenance_status_unchanged"]==QJsonValue(true),"postcal_actual_incomplete_original");
    for(const auto& key:{"model_executed","new_training","new_calibration","native_execution_verified","complete_test_attested",
        "classification_attested","new_native_execution_authorized"})Need(p[key]==QJsonValue(false),"postcal_numeric_readback_not_promoted");
    Need(p["actual_windows"]==s["original_complete_numeric_windows"] &&
        p["missing_windows"].toArray().size()==int(Integer(s["original_missing_windows"])) &&
        p["rejected_windows"].toArray()==s["original_rejected_windows"].toArray() &&
        p["clock_gaps"].toArray()==s["original_clock_gaps"].toArray(),"postcal_same_partial_quantities");
    const auto outcome=p["calibration"].toObject(),training=condition["training_binding"].toObject(),lineage=archive["lineage"].toObject();
    Need(outcome["state"]==QJsonValue("NoMeasuredGap") && outcome["confirmed"]==QJsonValue(false) &&
        outcome["threshold"]==QJsonValue(1.) && calibration["state"]==outcome["state"] &&
        calibration["expected_current_threshold"]==outcome["threshold"] && lock["threshold"]==outcome["threshold"] &&
        lock["calibration_complete"]==QJsonValue(false) && lock["training_complete"]==QJsonValue(true) &&
        lock["training_native_execution_verified"]==QJsonValue(true) && lock["classifier_accepted_before_test"]==QJsonValue(false) &&
        lock["diagnostic_evaluation"]==QJsonValue(true),"postcal_frozen_diagnostic_lock");
    Need(Integer(corpus["frequency_hz"])==20000 && Integer(corpus["M"])==4 && Integer(corpus["nominal_span_ms"])==200 &&
        Integer(condition["frequency_hz"])==20000 && Integer(lock["identity"].toObject()["frequency_hz"])==20000 &&
        archive["kind"]==QJsonValue("axone_network_archive") && Integer(archive["schema_version"])==1 &&
        archive["training_attested"]==QJsonValue(false) && archive["dynamic_checkpoint"]==QJsonValue(false) &&
        archive["physical_identity"]==lock["identity"] && lineage["run_id"]==s["model_id"] &&
        training["training_complete"]==QJsonValue(true) &&
        lineage["parent_training_manifest_sha256"]==lock["parent_native_manifest_sha256"] &&
        lineage["parent_training_analysis_sha256"]==lock["parent_analysis_manifest_sha256"] &&
        lock["parent_native_manifest_sha256"]==training["native_pointer"].toObject()["manifest_sha256"] &&
        lock["parent_analysis_manifest_sha256"]==training["analysis_pointer"].toObject()["manifest_sha256"],
        "postcal_static_graph_training_lineage_and_clock");
}
}

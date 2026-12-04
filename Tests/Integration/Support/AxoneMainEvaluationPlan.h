#pragma once
#include "AxoneMainTrainingPlan.h"

namespace NmsdkTests {
inline void ValidateAxoneMainEvaluationPointerStatus(const QJsonObject& s,bool native){
    if(native){
        const auto process=s["process_evidence"].toObject();
        MainPlanNeed(s["role"]==QJsonValue("native") && s["complete"]==QJsonValue(true) &&
            s["native_checks_passed"]==QJsonValue(true) && s["validity"]==QJsonValue("valid") &&
            s["process_closure"]==QJsonValue("bound_windows_job_closed") &&
            process["runtime_provenance"]==QJsonValue("loaded_files_captured") &&
            process["cooperative_capture"]==QJsonValue("completed"),"main_eval_closed_captured_training_process_required");
    }else MainPlanNeed(s["role"]==QJsonValue("analysis") && s["analysis_complete"]==QJsonValue(true),
        "main_eval_completed_training_audit_required");
}
// Pure declaration check. File membership and real closed process evidence
// are checked by the launcher and again by the native artifact loader.
inline void ValidateAxoneMainEvaluationPlan(const QJsonObject& c,const QJsonObject& input,const QJsonObject& corpus){
    MainPlanNeed(c["kind"]==QJsonValue("axone_main_evaluation_configuration") && c["schema_version"].toInt()==1 &&
        c["runtime_execution_allowed"]==QJsonValue(true),"main_eval_bound_configuration_required");
    MainPlanNeed(input["kind"]==QJsonValue("axone_main_matrix_input_condition") && input["method"]==QJsonValue("axone") &&
        c["id"]==input["id"] && c["source_input_fingerprint_sha256"]==input["input_fingerprint_sha256"] &&
        MainPlanSha256(input["input_fingerprint_sha256"].toString()) && c["corpus_record"]==input["corpus_record"] &&
        corpus["kind"]==QJsonValue("axone_main_input_corpus") && c["frequency_hz"].toInt()==20000 &&
        input["frequency_hz"].toInt()==20000 && corpus["frequency_hz"].toInt()==20000 && c["end_tick"].toInt()==30000,
        "main_eval_input_binding_changed");
    MainPlanNeed(corpus["calibration_foils"].toArray().size()==16 && corpus["independent_test_foils"].toArray().size()==256 &&
        corpus["historical_matrix"].toArray().size()==8 && c["maximum_calibration_presentations"].toInt()==51 &&
        c["test_windows"].toInt()==257 && c["historical_windows"].toInt()==8 && c["cold_target_replay_windows"].toInt()==1 &&
        c["minimum_threshold"].toDouble()==1e-9 && c["maximum_threshold"].toDouble()==1. &&
        c["evaluate_failed_training_as_diagnostic"]==QJsonValue(true) && c["test_used_for_selection"]==QJsonValue(false) &&
        c["training_attestation_transferred"]==QJsonValue(false),"main_eval_scope_or_threshold_policy_changed");
    const auto b=c["training_binding"].toObject();
    const auto kind=b["provenance_kind"];
    MainPlanNeed(kind.isUndefined() || kind==QJsonValue("direct_training_v1") || kind==QJsonValue("physical_reconstruction_v1"),
        "main_eval_unknown_parent_provenance");
    MainPlanNeed(b["analysis_complete"]==QJsonValue(true) && b["case_id"]==c["id"] && b["training_complete"].isBool() &&
        b["source_input_fingerprint_sha256"]==input["input_fingerprint_sha256"],"main_eval_independent_training_audit_required");
}
}

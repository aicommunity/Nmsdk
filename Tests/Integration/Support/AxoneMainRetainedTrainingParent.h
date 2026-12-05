#pragma once
#include "AxoneMainEvaluationEvidence.h"

namespace NmsdkTests {
inline bool AxoneMainRetainedParent(const QJsonObject& b){
    return b["provenance_kind"]==QJsonValue("retained_training_payload_v1");
}
inline void ValidateAxoneMainRetainedParentScope(const QJsonObject& b){
    const auto id=b["case_id"].toString();
    MainPlanNeed(AxoneMainRetainedParent(b) &&
        (id=="axone_span200_c25pf_ns_hetero_s04_b2048" || id=="axone_span200_c25pf_ns_hetero_s05_b2048") &&
        b["analysis_complete"]==QJsonValue(true) && b["training_native_execution_verified"]==QJsonValue(false) &&
        b["diagnostic_due_to_parent_capture"]==QJsonValue(true),"main_eval_retained_parent_finite_diagnostic_required");
}
inline void ValidateAxoneMainRetainedParent(const QJsonObject& b,const QJsonObject& native,const QJsonObject& analysis,
    const QJsonObject& checked,const QJsonObject& archive){
    ValidateAxoneMainRetainedParentScope(b);
    const bool seed4=b["case_id"]==QJsonValue("axone_span200_c25pf_ns_hetero_s04_b2048");
    const QString nativeHash=seed4?"8064c4f69662ea6f7f5f8e01d1e3752a4ff1b169df1a79733b939303548f204f":
        "bc0c3bdde5efefa9d9487b0b38180af5832ef958fae9b3e2dfb59ae9e100510b";
    const QString analysisHash=seed4?"984d78317c452d18121436834ee94af69cbd7acd1a9554a268f2d750804283a7":
        "e6be30ec72494747af8d63b2d789b5d33678035cb88de708ff7fddc7cc5c494e";
    const auto status=native["status"].toObject(),p=status["process_evidence"].toObject();
    ValidateAxoneMainEvaluationPointerStatus(analysis["status"].toObject(),false);
    MainPlanNeed(native["manifest"].toObject()["sha256"]==nativeHash &&
        analysis["manifest"].toObject()["sha256"]==analysisHash &&
        b["native_pointer"].toObject()["manifest_sha256"]==nativeHash &&
        b["analysis_pointer"].toObject()["manifest_sha256"]==analysisHash &&
        native["attempt_relative"]==QJsonValue(seed4?"NativeChecks/am-11b4de07-189-01":"NativeChecks/am-11b4de07-190-01") &&
        status["role"]==QJsonValue("native") && status["native_checks_passed"]==QJsonValue(false) &&
        status["complete"]==QJsonValue(true) && status["process_closure"]==QJsonValue("bound_windows_job_closed") &&
        p["execution"]==QJsonValue("process_error") && p["validity"]==QJsonValue("invalid_or_incomplete") &&
        p["runtime_provenance"].isNull() && p["cooperative_capture"].isNull(),
        "main_eval_retained_original_capture_must_remain_unknown");
    const auto e=b["retained_evidence"].toObject(),bundle=checked["input_bundle"].toObject(),process=checked["original_process"].toObject();
    MainPlanNeed(e["original_training_root"]==QJsonValue("11b4de07979ee7cf3f16d844e80a670a31b5f70a") &&
        e["payload_reader_root"]==QJsonValue("87247e0f0a0e26de7b0ac83597b2523832623dd8") &&
        e["original_native_failure_promoted"]==QJsonValue(false) && e["new_training"]==QJsonValue(false) &&
        e["model_reconstructed"]==QJsonValue(false) && e["original_runtime_capture_verified"]==QJsonValue(false) &&
        e["original_inner_inputs_after_present"]==QJsonValue(false) &&
        checked["kind"]==QJsonValue("axone_capture_failed_training_payload_analysis") && checked["analysis_complete"]==QJsonValue(true) &&
        checked["training_payload_audit_complete"]==QJsonValue(true) && checked["native_execution_verified"]==QJsonValue(false) &&
        checked["original_native_failure_promoted"]==QJsonValue(false) && checked["new_training_performed"]==QJsonValue(false) &&
        checked["model_executed"]==QJsonValue(false) && checked["classification_evaluated"]==QJsonValue(false) &&
        checked["case_id"]==b["case_id"] && checked["source_manifest_sha256"]==nativeHash &&
        checked["producer_sha256"]==QJsonValue("a098161a53d6f8307388190308ec7704cf3edc34db7c5ec4a64624c645c20992") &&
        checked["original_native_status"]==status && bundle["original_inner_before_present"]==QJsonValue(true) &&
        bundle["original_inner_after_present"]==QJsonValue(false) && bundle["full_original_inner_input_capture_verified"]==QJsonValue(false) &&
        bundle["saved_staged_copy_equal"]==QJsonValue(true) && process["all_processes_closed"]==QJsonValue(true) &&
        process["execution"]==QJsonValue("process_error") &&
        (process["runtime_provenance"].isUndefined() || process["runtime_provenance"].isNull()) &&
        (process["cooperative_capture"].isUndefined() || process["cooperative_capture"].isNull()) &&
        process["reason"].toString().contains("[Errno 13] Permission denied:") &&
        process["reason"].toString().endsWith("capture-ready.json'"),"main_eval_retained_readback_scope_changed");
    const auto training=checked["training"].toObject(),physics=checked["archive"].toObject();
    MainPlanNeed(training["exact"]==b["training_complete"] && training["state"]==b["training_state"] &&
        training["presentations"]==b["training_presentations"] && physics["sha256"]==archive["sha256"] &&
        physics["matches_final_training_nodes"]==QJsonValue(true) && archive["training_attested"]==QJsonValue(false) &&
        archive["dynamic_checkpoint"]==QJsonValue(false),"main_eval_retained_graph_or_observed_outcome_changed");
}
}

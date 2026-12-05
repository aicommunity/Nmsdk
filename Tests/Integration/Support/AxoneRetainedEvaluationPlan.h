#pragma once
#include "AxoneMainEvaluationPlan.h"
#include <cmath>

namespace NmsdkTests {
inline QJsonArray RetainedMainExpectedWindows(const QJsonObject& corpus,unsigned completedTests){
    MainPlanNeed(completedTests>0 && completedTests<257,"retained_main_partial_test_prefix_required");
    QJsonArray tests;tests.append(corpus["target"]);for(const auto& row:corpus["independent_test_foils"].toArray())tests.append(row);
    const auto history=corpus["historical_matrix"].toArray();
    MainPlanNeed(tests.size()==257 && history.size()==8,"retained_main_original_corpus_required");
    QJsonArray result;
    const auto append=[&](const QString& id,const QString& phase,const QJsonObject& row){
        result.append(QJsonObject{{"id",id},{"phase",phase},{"corpus_id",row["id"]},{"role",row["role"]}});
    };
    for(unsigned i=completedTests;i<257;++i)append("test"+QString::number(i),"independent_Test",tests[int(i)].toObject());
    for(int i=0;i<8;++i)append("historical"+QString::number(i),"historical_matrix",history[i].toObject());
    append("target-replay","cold_target_replay",corpus["target"].toObject());return result;
}
inline unsigned RetainedMainCompletedTests(const QJsonObject& c){
    const auto n=c["completed_test_windows"];
    MainPlanNeed(n.isDouble() && std::isfinite(n.toDouble()) && n.toDouble()==std::floor(n.toDouble()) &&
        n.toDouble()>0 && n.toDouble()<257,"retained_main_integer_partial_test_prefix");return unsigned(n.toDouble());
}
inline void ValidateRetainedMainPlan(const QJsonObject& c,const QJsonObject& original,const QJsonObject& corpus){
    MainPlanNeed(c["kind"]==QJsonValue("axone_retained_main_p6_continuation_condition") && c["schema_version"].toInt()==1 &&
        c["id"]==original["id"] && c["original_runtime_root"]==QJsonValue("0af2f8e0f6a6b10e2d2a55b6dd1eed0965b0f49e"),
        "retained_main_condition_identity");
    MainPlanNeed(c["training_repeated"]==QJsonValue(false) && c["calibration_repeated"]==QJsonValue(false) &&
        c["complete_old_windows_repeated"]==QJsonValue(false) && c["original_native_execution_verified"]==QJsonValue(false) &&
        c["original_runtime_uncertainty_preserved"]==QJsonValue(true) && c["dynamic_checkpoint"]==QJsonValue(false) &&
        c["classifier_accepted"]==QJsonValue(false) && c["reset_policy"]==QJsonValue("cold_import_then_per_trial_reset"),
        "retained_main_scope_not_checkpoint_or_success");
    MainPlanNeed(c["completed_calibration_windows"].toInt()==17 && c["calibration_state"]==QJsonValue("NoMeasuredGap") &&
        c["threshold"]==QJsonValue(1.) && c["frequency_hz"].toInt()==20000 && c["end_tick"].toInt()==30000,
        "retained_main_original_calibration_and_clock");
    const auto expected=RetainedMainExpectedWindows(corpus,RetainedMainCompletedTests(c));
    MainPlanNeed(c["windows"].isArray() && c["windows"].toArray()==expected &&
        c["maximum_new_presentations"].toInt()==expected.size(),"retained_main_exact_missing_windows");
    MainPlanNeed(c["completed_prefix_windows"].toInt()==17+int(RetainedMainCompletedTests(c)) &&
        c["completed_prefix_windows"].toInt()+expected.size()==283,"retained_main_total_inventory");
}
inline void ValidateRetainedMainPartialReader(const QJsonObject& r,const QJsonObject& c){
    MainPlanNeed(r["kind"]==QJsonValue("axone_retained_partial_main_evaluation_analysis") && r["case_id"]==c["id"] &&
        r["analysis_complete"]==QJsonValue(true) && r["numeric_identity_audit_complete"]==QJsonValue(true) &&
        r["native_execution_verified"]==QJsonValue(false) && r["complete_test_attested"]==QJsonValue(false) &&
        r["classification_attested"]==QJsonValue(false) && r["original_failure_preserved"]==QJsonValue(true) &&
        r["original_runtime_provenance_status_unchanged"]==QJsonValue(true),"retained_main_actual_partial_reader_required");
    MainPlanNeed(r["original_runtime_root"]==c["original_runtime_root"] &&
        r["actual_windows"]==c["completed_prefix_windows"] && r["actual_samples"].toDouble()==c["completed_prefix_windows"].toDouble()*30001. &&
        r["calibration"].toObject()["state"]==QJsonValue("NoMeasuredGap") && r["calibration"].toObject()["threshold"]==QJsonValue(1.),
        "retained_main_partial_reader_inventory");
    const auto missing=r["missing_windows"].toArray(),windows=c["windows"].toArray();
    MainPlanNeed(missing.size()==windows.size(),"retained_main_missing_count");
    for(int i=0;i<windows.size();++i){const auto a=missing[i].toObject(),b=windows[i].toObject();
        MainPlanNeed(a["id"]==b["id"] && a["phase"]==b["phase"] && a["corpus_id"]==b["corpus_id"],"retained_main_missing_reader_order");}
}
inline void ValidateRetainedMainOriginalStatus(const QJsonObject& status){
    const auto p=status["process_evidence"].toObject();
    MainPlanNeed(status["role"]==QJsonValue("native") && status["native_checks_passed"]==QJsonValue(false) &&
        status["process_closure"]==QJsonValue("bound_windows_job_closed") && p["execution"]==QJsonValue("timeout") &&
        p["validity"]==QJsonValue("provenance_missing") && p["cooperative_capture"]!=QJsonValue("completed"),
        "retained_main_closed_original_timeout_required");
}
}

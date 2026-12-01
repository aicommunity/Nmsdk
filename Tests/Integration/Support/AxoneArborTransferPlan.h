#pragma once
#include "AxoneLocalEvaluationPlan.h"

namespace NmsdkTests::AxoneArborTransferPlan {
inline void Design(const QJsonObject& c,const QJsonObject& training,const QJsonObject& corpus){
    using namespace AxoneLocalEvaluationPlan;
    Need(c["schema_version"]==QJsonValue(1) && c["id"]==training["id"] &&
        Span(c["span_ms"].toInt()) && c["span_ms"]==training["span_ms"] && c["span_ms"]==corpus["nominal_span_ms"] &&
        c["method"]==training["method"] && c["role"]==training["role"] && c["plasticity_enabled"]==training["plasticity_enabled"],
        "arbor_transfer_training_factors_changed");
    Need(c["M"]==QJsonValue(4) && c["frequency_hz"]==QJsonValue(20000) && c["end_tick"]==QJsonValue(30000) &&
        training["M"]==QJsonValue(4) && training["frequency_hz"]==c["frequency_hz"] && corpus["frequency_hz"]==c["frequency_hz"] &&
        SameNumbers(c["source_isi_s"],training["source_isi_s"]) && SameNumbers(c["source_isi_s"],corpus["target"].toObject()["isi_s"]) &&
        SameNumbers(c["expected_source_ticks"],training["expected_source_ticks"]) &&
        SameNumbers(c["expected_source_ticks"],corpus["target"].toObject()["expected_source_ticks"]),"arbor_transfer_exact_source_changed");
    Need(c["windows_per_condition"]==QJsonValue(3) && c["expected_samples_per_window"]==QJsonValue(30001) &&
        c["new_training"]==QJsonValue(false) && c["threshold_selection"]==QJsonValue(false) &&
        c["classification_evaluated"]==QJsonValue(false) && c["include_failed_training"]==QJsonValue(true) &&
        c["training_attestation_transferred"]==QJsonValue(false),"arbor_transfer_observation_scope_changed");
}
inline void Source(const QJsonObject& c){
    AxoneLocalEvaluationPlan::Need(c["kind"]==QJsonValue("axone_trained_arbor_transfer_source") &&
        c["runtime_execution_allowed"]==QJsonValue(false) && c["training_binding"].isNull(),"arbor_transfer_unbound_source_required");
}
inline void Runtime(const QJsonObject& c){
    using AxoneLocalEvaluationPlan::Need;
    Need(c["kind"]==QJsonValue("axone_trained_arbor_transfer_condition") && c["runtime_execution_allowed"]==QJsonValue(true) &&
        c["training_binding"].isObject(),"arbor_transfer_bound_runtime_required");
    const auto b=c["training_binding"].toObject();
    Need(b["id"]==c["id"] && b["training_complete"].isBool() && b["training_state"].isString() &&
        b["training_presentations"].isDouble() && b["native_pointer"].isObject() && b["analysis_pointer"].isObject() &&
        b["archive"].isObject() && b["training_report"].isObject(),"arbor_transfer_real_training_parents_required");
}
}

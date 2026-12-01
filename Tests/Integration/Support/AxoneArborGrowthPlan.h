#pragma once
#include "AxoneArborTransferPlan.h"
#include <QStringList>

namespace NmsdkTests::AxoneArborGrowthPlan {
inline QJsonArray Donors(const QString& host){
    using AxoneLocalEvaluationPlan::Need;
    const auto split=host.indexOf('_');Need(split>0,"arbor_growth_invalid_host");const auto prefix=host.left(split+1);
    const QStringList methods={"uniform_managed","uniform_teacher_plastic","uniform_teacher_frozen","uniform_activity_plastic","uniform_activity_frozen",
        "hetero_managed","hetero_teacher_plastic","hetero_teacher_frozen","hetero_activity_plastic","hetero_activity_frozen"};
    const auto offset=methods.indexOf(host.mid(split+1));Need(offset>=0,"arbor_growth_unknown_host");
    QJsonArray result;for(int i=1;i<=15;++i)result.append(prefix+methods[(offset+i)%methods.size()]);return result;
}
inline void Design(const QJsonObject& c,const QJsonObject& host){
    using namespace AxoneLocalEvaluationPlan;
    Need(c["schema_version"]==QJsonValue(1) && c["id"]==host["id"] && Span(c["span_ms"].toInt()) &&
        c["span_ms"]==host["span_ms"] && c["M"]==QJsonValue(4) && c["frequency_hz"]==QJsonValue(20000) &&
        c["end_tick"]==QJsonValue(30000) && SameNumbers(c["source_isi_s"],host["source_isi_s"]) &&
        SameNumbers(c["expected_source_ticks"],host["expected_source_ticks"]),"arbor_growth_host_source_changed");
    Need(c["donor_ids"].toArray()==Donors(c["id"].toString()),"arbor_growth_all_actual_outcomes_required");
    Need(c["receiver_checkpoints"].toArray()==QJsonArray{1,2,4,8,16} && c["attachment_segment"]==QJsonValue(1) &&
        c["attachment_section_policy"]==QJsonValue("original_host_root_section") &&
        c["rollback_before_each_attachment"]==QJsonValue(true) && c["retention_after_every_attachment"]==QJsonValue(true) &&
        c["cold_replay_at_each_checkpoint"]==QJsonValue(true) && c["windows_per_condition"]==QJsonValue(36) &&
        c["receiver_windows_per_condition"]==QJsonValue(287) && c["expected_samples_per_window"]==QJsonValue(30001),
        "arbor_growth_complete_retention_inventory_required");
    Need(c["include_failed_training"]==QJsonValue(true) && c["copies_are_independent_training_replicates"]==QJsonValue(false) &&
        c["new_training"]==QJsonValue(false) && c["threshold_selection"]==QJsonValue(false) &&
        c["classification_evaluated"]==QJsonValue(false) && c["training_attestation_transferred"]==QJsonValue(false),
        "arbor_growth_scope_changed");
}
inline void Source(const QJsonObject& c){
    AxoneLocalEvaluationPlan::Need(c["kind"]==QJsonValue("axone_trained_arbor_growth_source") &&
        c["runtime_execution_allowed"]==QJsonValue(false) && c["training_bindings"].isNull() && c["transfer_bindings"].isNull(),
        "arbor_growth_unbound_source_required");
}
inline void Runtime(const QJsonObject& c){
    using AxoneLocalEvaluationPlan::Need;
    Need(c["kind"]==QJsonValue("axone_trained_arbor_growth_condition") && c["runtime_execution_allowed"]==QJsonValue(true) &&
        c["training_bindings"].isObject() && c["transfer_bindings"].isObject(),"arbor_growth_actual_bound_parents_required");
    const auto training=c["training_bindings"].toObject(),transfers=c["transfer_bindings"].toObject();
    Need(training.size()==10 && transfers.size()==10,"arbor_growth_all_ten_parents_required");
    auto ids=Donors(c["id"].toString());ids.append(c["id"]);
    for(const auto& id:ids){const auto key=id.toString();const auto p=training[key].toObject(),t=transfers[key].toObject();
        Need(p["id"]==id && p["training_complete"].isBool() && p["training_state"].isString() &&
            p["native_pointer"].isObject() && p["analysis_pointer"].isObject() && p["archive"].isObject() && p["training_report"].isObject() &&
            t["id"]==id && t["native_pointer"].isObject() && t["analysis_pointer"].isObject() && t["arbor_archive"].isObject(),
            "arbor_growth_missing_actual_parent");}
}
}

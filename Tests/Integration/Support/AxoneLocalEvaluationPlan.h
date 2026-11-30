#pragma once
#include <QJsonArray>
#include <QJsonObject>
#include <QString>
#include <cmath>
#include <cstdint>
#include <cstring>
#include <stdexcept>

namespace NmsdkTests::AxoneLocalEvaluationPlan {
inline void Need(bool value,const char* reason){if(!value)throw std::runtime_error(reason);}
inline bool Span(int value){return value==25 || value==50 || value==100 || value==200 || value==480;}
inline bool SameNumbers(const QJsonValue& left,const QJsonValue& right){
    if(!left.isArray() || !right.isArray())return false;
    const auto a=left.toArray(),b=right.toArray();if(a.size()!=4 || b.size()!=4)return false;
    for(int i=0;i<4;++i){
        if(!a[i].isDouble() || !b[i].isDouble())return false;
        const double x=a[i].toDouble(),y=b[i].toDouble();std::uint64_t xb=0,yb=0;
        if(!std::isfinite(x) || !std::isfinite(y))return false;
        std::memcpy(&xb,&x,sizeof(x));std::memcpy(&yb,&y,sizeof(y));if(xb!=yb)return false;
    }
    return true;
}
inline void Design(const QJsonObject& c,const QJsonObject& training,const QJsonObject& corpus){
    const int span=c["span_ms"].toInt();const auto id=c["id"].toString();
    Need(c["schema_version"].toInt()==1 && Span(span) && span==training["span_ms"].toInt() &&
        span==corpus["nominal_span_ms"].toInt() && id==training["id"].toString() &&
        id.startsWith("span"+QString::number(span)+"_") && !id.contains('/') && !id.contains('\\') && !id.contains(".."),
        "all_span_eval_case_or_duration_changed");
    Need(c["method"]==training["method"] && c["role"]==training["role"] && c["plasticity_enabled"]==training["plasticity_enabled"] &&
        c["frequency_hz"].toInt()==20000 && c["end_tick"].toInt()==30000 &&
        training["frequency_hz"].toInt()==20000 && training["end_tick"].toInt()==30000 && corpus["frequency_hz"].toInt()==20000 &&
        SameNumbers(c["source_isi_s"],training["source_isi_s"]) && SameNumbers(c["source_isi_s"],corpus["target"].toObject()["isi_s"]) &&
        SameNumbers(c["expected_source_ticks"],training["expected_source_ticks"]) &&
        SameNumbers(c["expected_source_ticks"],corpus["target"].toObject()["expected_source_ticks"]),
        "all_span_eval_input_or_training_factors_changed");
    Need(corpus["calibration_foils"].toArray().size()==16 && corpus["independent_test_foils"].toArray().size()==256 &&
        corpus["historical_matrix"].toArray().size()==8 && c["maximum_calibration_presentations"].toInt()==51 &&
        c["test_windows"].toInt()==257 && c["historical_windows"].toInt()==8 && c["cold_target_replay_windows"].toInt()==1 &&
        c["minimum_threshold"].toDouble()==1e-9 && c["maximum_threshold"].toDouble()==1. &&
        c["test_used_for_selection"]==QJsonValue(false) && c["evaluate_failed_training_as_diagnostic"]==QJsonValue(true) &&
        c["training_attestation_transferred"]==QJsonValue(false),"all_span_eval_selection_or_evaluation_scope_changed");
    const auto window=c["response_window"].toObject();
    Need(window["anchor"]==QJsonValue("last_stimulus") && window["begin_offset_s"]==QJsonValue(0.) &&
        window["end_offset_s"].isNull() && window["reject_target_outside_window"]==QJsonValue(true),
        "all_span_eval_response_window_changed");
}
inline void Source(const QJsonObject& c,const QJsonObject& training,const QJsonObject& corpus){
    Need(c["kind"]==QJsonValue("axone_all_spans_local_m4_evaluation_source_configuration") &&
        c["runtime_execution_allowed"]==QJsonValue(false) && c["training_inputs_record"].isNull() &&
        c["training_condition_record"].isNull(),"all_span_eval_unbound_source_required");
    Design(c,training,corpus);
}
inline void Runtime(const QJsonObject& c){
    Need(c["kind"]==QJsonValue("axone_all_spans_local_m4_evaluation_condition") &&
        c["runtime_execution_allowed"]==QJsonValue(true),"all_span_eval_bound_runtime_required");
    Need(c["training_inputs_record"].isObject() && c["training_condition_record"].isObject() &&
        c["training_condition_sha256"].isString() && c["training_condition_sha256"].toString().size()==64,
        "all_span_eval_bound_training_required");
    const int span=c["span_ms"].toInt();
    Need(Span(span) && c["id"].toString().startsWith("span"+QString::number(span)+"_"),"all_span_eval_case_or_duration_changed");
}
}

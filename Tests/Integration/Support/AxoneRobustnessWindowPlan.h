#pragma once
#include <QJsonArray>
#include <QJsonObject>
#include <QRegularExpression>
#include <QSet>
#include <cmath>
#include <stdexcept>

namespace NmsdkTests::AxoneRobustnessPlan {
inline void Need(bool value,const char* reason){if(!value)throw std::runtime_error(reason);}
inline unsigned Integer(const QJsonValue& value,unsigned maximum=1000001){
    const double n=value.toDouble(-1.);
    Need(value.isDouble() && std::isfinite(n) && n>=0 && n<=maximum && n==std::floor(n),"P7_integer_required");return unsigned(n);
}
inline bool Id(const QString& name){return name.size()<=180 && QRegularExpression("^[A-Za-z0-9_]+$").match(name).hasMatch();}
inline bool Hash(const QJsonValue& value){return value.isString() &&
    QRegularExpression("^[0-9a-f]{64}$").match(value.toString()).hasMatch();}
inline bool Span(const QJsonValue& value){const auto n=Integer(value);return n==25 || n==50 || n==100 || n==200 || n==480;}
inline bool Boolean(const QJsonValue& value){Need(value.isBool(),"P7_boolean_required");return value.toBool();}
inline QJsonValue Resolve(QJsonValue root,const QString& pointer){
    Need(pointer.startsWith('/') && !pointer.contains('~'),"P7_corpus_pointer_invalid");
    for(const auto& token:pointer.mid(1).split('/')){
        if(root.isObject()){const auto object=root.toObject();Need(object.contains(token),"P7_corpus_pointer_missing");root=object.value(token);}
        else{bool valid=false;const int index=token.toInt(&valid);const auto array=root.toArray();
            Need(root.isArray() && valid && token==QString::number(index) && index>=0 && index<array.size(),"P7_corpus_pointer_index");root=array[index];}
    }
    return root;
}
inline void Window(const QJsonObject& w,const QJsonObject& corpus){
    Need(Id(w["id"].toString()) && w["reset_before_window"]==QJsonValue(true),"P7_window_identity_or_reset");
    const auto start=Integer(w["clock_origin_tick"]),end=Integer(w["end_tick"]),local=Integer(w["local_end_tick"]),samples=Integer(w["maximum_samples"]);
    Need(end>start && end-start==local && samples==local+1 && samples<=1000001,"P7_window_clock_or_budget");
    const auto raw=Resolve(corpus,w["source_isi_pointer"].toString());
    const auto isi=raw.toArray(),actual=w["expected_absolute_source_ticks"].toArray(),relative=w["expected_local_source_ticks"].toArray();
    Need(raw.isArray() && !isi.isEmpty() && isi.size()<=32 && actual.size()==isi.size() && relative.size()==isi.size(),"P7_source_shape");
    unsigned previous=0;
    for(int i=0;i<isi.size();++i){
        Need(isi[i].isDouble() && std::isfinite(isi[i].toDouble()) && isi[i].toDouble()>0.,"P7_source_interval_invalid");
        const auto tick=Integer(relative[i]);Need(tick>previous && tick<=local && Integer(actual[i])==start+tick,"P7_source_clock_invalid");previous=tick;
    }
}
inline void PointerStatus(const QJsonObject& status,bool native){
    if(native){const auto process=status["process_evidence"].toObject();
        Need(status["role"]==QJsonValue("native") && status["complete"]==QJsonValue(true) &&
            status["native_checks_passed"]==QJsonValue(true) && status["validity"]==QJsonValue("valid") &&
            status["process_closure"]==QJsonValue("bound_windows_job_closed") &&
            process["runtime_provenance"]==QJsonValue("loaded_files_captured") && process["cooperative_capture"]==QJsonValue("completed"),
            "P7_closed_native_parent_required");
    }else Need(status["role"]==QJsonValue("analysis") && status["analysis_complete"]==QJsonValue(true),"P7_independent_parent_required");
}
inline void Runtime(const QJsonObject& c,const QJsonObject& binding,const QJsonObject& plan,const QJsonObject& partition,const QJsonObject& corpus,
    const QJsonObject& lock,const QJsonObject& analysis,const QJsonObject& archive,const QJsonObject& nativeStudy,const QJsonObject& p6Corpus){
    Need(c["kind"]==QJsonValue("axone_robustness_window_batch_configuration") && Integer(c["schema_version"])==1 &&
        c["runtime_execution_allowed"]==QJsonValue(true) && Id(c["id"].toString()) &&
        c["data_root"]==QJsonValue("E:\\Nmsdk-AxoneTimeLearner-Data"),"P7_bound_runtime_required");
    const auto family=binding["source_family"].toString();const bool main=family=="P4";
    Need(binding["kind"]==QJsonValue("axone_robustness_frozen_parent_binding") && Integer(binding["schema_version"])==1 &&
        (main || family=="P5") && Id(binding["model_id"].toString()) && binding["model_id"]==c["model_id"] &&
        Span(binding["span_ms"]) && binding["span_ms"]==plan["span_ms"] && plan["span_ms"]==corpus["span_ms"] &&
        plan["kind"]==QJsonValue("axone_all_spans_robustness_execution_source_plan") &&
        plan["runtime_execution_allowed"]==QJsonValue(false) && plan["parent_models_bound"]==QJsonValue(false) &&
        corpus["kind"]==QJsonValue("axone_all_spans_robustness_source_corpus") &&
        Integer(plan["frequency_hz"])==20000 && Integer(corpus["frequency_hz"])==20000 &&
        corpus["nominal_target_exact"]==p6Corpus["target"] && corpus["historical_matrix_exact"]==p6Corpus["historical_matrix"],
        "P7_parent_family_or_exact_corpus_changed");
    Need(partition["kind"]==QJsonValue("axone_robustness_batch_source_plan") && partition["span_ms"]==plan["span_ms"] &&
        partition["runtime_execution_allowed"]==QJsonValue(false) && partition["parent_models_bound"]==QJsonValue(false) &&
        partition["execution_plan_record"]==c["plan_record"] && plan["corpus_record"]==c["corpus_record"] &&
        c["id"].toString()==binding["model_id"].toString()+"__"+c["batch_id"].toString(),"P7_batch_source_or_identity_changed");
    QJsonObject declaredBatch;unsigned matchingBatches=0;
    for(const auto& value:partition["batches"].toArray())if(value.toObject()["id"]==c["batch_id"]){declaredBatch=value.toObject();++matchingBatches;}
    Need(matchingBatches==1 && declaredBatch["group_indices"]==c["group_indices"] &&
        declaredBatch["samples"]==c["samples"] && declaredBatch["root_windows"]==c["root_windows"],"P7_declared_batch_changed");
    Need(analysis["kind"]==QJsonValue(main?"axone_main_evaluation_analysis":"axone_all_spans_local_m4_evaluation_analysis") &&
        nativeStudy["kind"]==QJsonValue(main?"axone_main_evaluation_observation":"axone_all_spans_local_m4_evaluation_observation") &&
        analysis["analysis_complete"]==QJsonValue(true) && analysis["native_execution_verified"]==QJsonValue(true) &&
        analysis["classification_evaluated"]==QJsonValue(true) && analysis["case_id"]==binding["model_id"] &&
        nativeStudy["complete"]==QJsonValue(true) && nativeStudy["id"]==binding["model_id"],"P7_real_completed_P6_required");
    const bool trained=Boolean(analysis[main?"source_training_complete":"training_complete"]);
    const auto calibration=analysis["calibration"].toObject();const bool confirmed=Boolean(calibration["confirmed"]),accepted=trained && confirmed;
    Need(Boolean(lock["training_complete"])==trained && Boolean(lock["calibration_complete"])==confirmed &&
        Boolean(lock["classifier_accepted_before_test"])==accepted && Boolean(lock["diagnostic_evaluation"])==!accepted &&
        Boolean(analysis["classifier_accepted_before_test"])==accepted && Boolean(analysis["diagnostic_evaluation"])==!accepted &&
        Boolean(binding["classifier_accepted_before_test"])==accepted &&
        lock["threshold"].isDouble() && std::isfinite(lock["threshold"].toDouble()) && lock["threshold"].toDouble()>0. &&
        lock["threshold"]==calibration["threshold"] && archive["physical_identity"]==lock["identity"] &&
        Hash(lock["identity"].toObject()["tree_sha256"]) && Hash(lock["identity"].toObject()["receiver_sha256"]) &&
        archive["kind"]==QJsonValue("axone_network_archive") && archive["training_attested"]==QJsonValue(false) &&
        archive["dynamic_checkpoint"]==QJsonValue(false),"P7_frozen_classifier_or_diagnostic_role_changed");
    const auto lineage=archive["lineage"].toObject();
    Need(Hash(analysis["native_manifest_sha256"]) && Hash(analysis["parent_native_manifest_sha256"]) &&
        Hash(analysis["parent_analysis_manifest_sha256"]) && lineage["run_id"]==binding["model_id"] &&
        lineage["parent_training_manifest_sha256"]==analysis["parent_native_manifest_sha256"] &&
        lineage["parent_training_analysis_sha256"]==analysis["parent_analysis_manifest_sha256"],"P7_training_lineage_changed");
    const auto selected=c["group_indices"].toArray(),groups=plan["groups"].toArray();
    Need(!selected.isEmpty() && c["group_indices"].isArray(),"P7_empty_batch");
    unsigned samples=0,windows=0;QSet<unsigned> seen;QSet<QString> windowIds;
    for(const auto& value:selected){const auto index=Integer(value);Need(index<unsigned(groups.size()) && !seen.contains(index),"P7_duplicate_or_unknown_group");seen.insert(index);
        const auto group=groups[int(index)].toObject();const auto rows=group["windows"].toArray();Need(!rows.isEmpty(),"P7_empty_group");unsigned previousEnd=0;
        for(int i=0;i<rows.size();++i){const auto w=rows[i].toObject();Window(w,corpus);
            Need(!windowIds.contains(w["id"].toString()),"P7_duplicate_window_id");windowIds.insert(w["id"].toString());
            Need(Integer(w["clock_origin_tick"])==(i?previousEnd+1:0),"P7_group_reset_coverage_changed");
            previousEnd=Integer(w["end_tick"]);samples+=Integer(w["maximum_samples"]);++windows;}}
    Need(samples<=600000 && samples==Integer(c["samples"]) && windows==Integer(c["root_windows"]),"P7_batch_inventory_or_budget_changed");
}
}

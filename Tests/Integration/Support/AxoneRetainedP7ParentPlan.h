#pragma once
#include "AxoneRobustnessWindowPlan.h"
#include <QMap>

namespace NmsdkTests::AxoneRetainedP7Plan {
using namespace NmsdkTests::AxoneRobustnessPlan;
inline bool Case(const QString& name){return QRegularExpression(
    "^axone_span100_c1000pf_ns_(canonical_b(128|512|2048)|hetero_s0[0-6]_b2048)$").match(name).hasMatch();}
inline void OriginalFailedPointerStatus(const QJsonObject& status){
    Need(status["role"]==QJsonValue("native") && status["native_checks_passed"]==QJsonValue(false) &&
        status["process_closure"]==QJsonValue("bound_windows_job_closed") &&
        status["process_evidence"].toObject()["runtime_provenance"].isString() &&
        status["process_evidence"].toObject()["runtime_provenance"]!=QJsonValue("loaded_files_captured"),
        "P7_retained_original_must_remain_unknown");
}
inline void PointerReference(const QJsonObject& value){
    const auto path=value["archive_relative"].toString();
    Need(value.size()==4 && path.startsWith("Seals/") && path.endsWith("/pointer.archive.json") &&
        !path.contains('\\') && !path.contains(':') && !path.contains("//") &&
        !path.split('/').contains("..") && !path.split('/').contains(".") &&
        Integer(value["bytes"],1048576)>0 && Hash(value["sha256"]) && Hash(value["manifest_sha256"]),"P7_retained_pointer_reference");
}
inline void Shape(const QJsonObject& binding){
    Need(binding["kind"]==QJsonValue("axone_robustness_frozen_parent_binding") && Integer(binding["schema_version"])==2 &&
        binding["evidence_kind"]==QJsonValue("retained_main_composite") && binding["source_family"]==QJsonValue("P4") &&
        Case(binding["model_id"].toString()) && Integer(binding["span_ms"])==100 &&
        binding["classifier_accepted_before_test"]==QJsonValue(false),"P7_retained_binding_scope");
    const auto e=binding["retained_parent_evidence"].toObject();
    Need(e["kind"]==QJsonValue("axone_retained_main_p6_parent_evidence") && Integer(e["schema_version"])==1 &&
        e["original_root_commit"]==QJsonValue("0af2f8e0f6a6b10e2d2a55b6dd1eed0965b0f49e") &&
        e["continuation_root_commit"]==QJsonValue("63e99adf89d52de7105113ad8878ad35d3f44142") &&
        e["original_native_execution_verified"]==QJsonValue(false) && e["composite_native_execution_verified"]==QJsonValue(false) &&
        e["new_tail_native_execution_verified"]==QJsonValue(true) && e["original_runtime_uncertainty_preserved"]==QJsonValue(true),
        "P7_retained_binding_provenance");
    const auto pointers=e["pointers"].toObject();Need(pointers.size()==4,"P7_retained_four_pointers");
    for(const auto& key:{"original_native_pointer","partial_analysis_pointer","tail_native_pointer","tail_analysis_pointer"})
        PointerReference(pointers[key].toObject());
    Need(binding["evaluation_native_pointer"]==pointers["tail_native_pointer"] &&
        binding["evaluation_analysis_pointer"]==pointers["tail_analysis_pointer"],"P7_retained_tail_not_original");
    const auto catalog=e["completed_main_catalog"].toObject();
    Need(catalog["kind"]==QJsonValue("axone_distributed_main_completion_reference") && Integer(catalog["schema_version"])==1 &&
        catalog["complete_original_runtime_attestation"]==QJsonValue(false) && catalog["original_runtime_uncertainty_preserved"]==QJsonValue(true) &&
        QRegularExpression("^[0-9a-f]{40}$").match(catalog["reader_producer_root"].toString()).hasMatch(),"P7_retained_typed_catalog");
    PointerReference(catalog["pointer"].toObject());
}
inline void Semantic(const QJsonObject& condition,const QJsonObject& original,const QJsonObject& partial,const QJsonObject& tail,
    const QJsonObject& lock,const QJsonObject& archive,const QJsonObject& corpus,const QJsonObject& study){
    const auto name=condition["id"].toString();
    Need(Case(name) && original["id"]==condition["id"] && partial["case_id"]==condition["id"] && tail["case_id"]==condition["id"] &&
        study["kind"]==QJsonValue("axone_retained_main_p6_continuation_observation") && study["complete"]==QJsonValue(true) &&
        study["id"]==condition["id"] && study["original_native_execution_verified"]==QJsonValue(false),"P7_retained_actual_tail_study");
    Need(condition["original_runtime_root"]==QJsonValue("0af2f8e0f6a6b10e2d2a55b6dd1eed0965b0f49e"),"P7_retained_original_root");
    for(const auto& key:{"training_repeated","calibration_repeated","complete_old_windows_repeated","original_native_execution_verified","classifier_accepted"})
        Need(condition[key]==QJsonValue(false),"P7_retained_no_original_repetition");
    for(const auto& key:{"analysis_complete","numeric_identity_audit_complete","original_runtime_provenance_status_unchanged"})
        Need(partial[key]==QJsonValue(true),"P7_retained_audited_prefix");
    for(const auto& key:{"native_execution_verified","complete_test_attested","classification_attested"})
        Need(partial[key]==QJsonValue(false),"P7_retained_prefix_not_promoted");
    for(const auto& key:{"analysis_complete","new_native_execution_verified","diagnostic_evaluation","sample_audit_complete","classification_counts_computed"})
        Need(tail[key]==QJsonValue(true),"P7_retained_complete_tail");
    for(const auto& key:{"original_native_execution_verified","composite_native_execution_verified","classifier_accepted"})
        Need(tail[key]==QJsonValue(false),"P7_retained_composite_not_promoted");
    const auto old=partial["checked_windows"].toArray(),planned=condition["windows"].toArray(),actual=tail["checked_new_windows"].toArray(),ledger=partial["derived_window_ledger"].toArray();
    const unsigned oldCount=unsigned(old.size()),newCount=unsigned(planned.size()),testCount=Integer(condition["completed_test_windows"]);
    Need(Integer(condition["completed_calibration_windows"])==17 && oldCount==17+testCount && oldCount+newCount==283 &&
        oldCount==Integer(partial["actual_windows"]) && oldCount==Integer(condition["completed_prefix_windows"]) &&
        newCount==Integer(condition["maximum_new_presentations"]) && newCount==unsigned(actual.size()) &&
        newCount==Integer(tail["new_windows"]) && Integer(tail["composite_windows"])==283 &&
        Integer(partial["actual_samples"],1000000000)==oldCount*30001 && Integer(tail["new_samples"],1000000000)==newCount*30001 &&
        Integer(tail["composite_samples"],1000000000)==283*30001,"P7_retained_partition_quantities");
    QMap<QString,QJsonObject> byId;for(const auto& item:ledger){const auto row=item.toObject();const auto id=row["id"].toString();
        Need(!id.isEmpty() && !byId.contains(id),"P7_retained_ledger_duplicate");byId.insert(id,row);}
    Need(byId.size()==old.size(),"P7_retained_ledger_size");QSet<QString> seen;
    for(int i=0;i<old.size();++i){const auto row=old[i].toObject();const auto id=row["id"].toString();
        const auto expected=(i<17?QString("cal"):QString("test"))+QString::number(i<17?i:i-17);
        Need(id==expected && row["phase"]==QJsonValue(i<17?"Characterization":"independent_Test") && byId.contains(id),"P7_retained_prefix_chronology");
        const auto evidence=byId.value(id);
        const char* fields[][2]={{"raw_sha256","trace"},{"observation_sha256","observation"},{"physical_sha256","physical"}};
        for(const auto& pair:fields)Need(Hash(row[pair[0]]) && row[pair[0]]==evidence[pair[1]].toObject()["raw_sha256"],"P7_retained_ledger_raw_identity");
        Need(!seen.contains(id),"P7_retained_repeated_original_window");seen.insert(id);}
    const auto missing=partial["missing_windows"].toArray();Need(missing.size()==planned.size(),"P7_retained_missing_window_count");
    for(int i=0;i<planned.size();++i){const auto row=planned[i].toObject(),measured=actual[i].toObject(),requested=missing[i].toObject();const auto id=row["id"].toString();
        Need(!id.isEmpty() && !seen.contains(id) && measured["id"]==row["id"] && measured["phase"]==row["phase"] &&
            requested["id"]==row["id"] && requested["phase"]==row["phase"] && requested["corpus_id"]==row["corpus_id"],"P7_retained_missing_order_or_overlap");seen.insert(id);}
    Need(seen.size()==283,"P7_retained_full_partition");
    const auto calibration=partial["calibration"].toObject(),training=original["training_binding"].toObject();
    Need(calibration["confirmed"]==QJsonValue(false) && calibration["state"]==QJsonValue("NoMeasuredGap") &&
        calibration["threshold"]==QJsonValue(1.) && condition["threshold"]==QJsonValue(1.) && lock["threshold"]==QJsonValue(1.) &&
        (!training.contains("provenance_kind") || training["provenance_kind"].isString()) &&
        training.value("provenance_kind").toString("direct_training_v1")=="direct_training_v1" &&
        Boolean(lock["training_complete"])==Boolean(training["training_complete"]) && lock["training_native_execution_verified"]==QJsonValue(true) &&
        lock["calibration_complete"]==QJsonValue(false) && lock["classifier_accepted_before_test"]==QJsonValue(false) &&
        lock["diagnostic_evaluation"]==QJsonValue(true),"P7_retained_frozen_diagnostic_lock");
    const auto lineage=archive["lineage"].toObject();
    Need(Hash(lock["parent_native_manifest_sha256"]) && Hash(lock["parent_analysis_manifest_sha256"]) &&
        lock["parent_native_manifest_sha256"]==training["native_pointer"].toObject()["manifest_sha256"] &&
        lock["parent_analysis_manifest_sha256"]==training["analysis_pointer"].toObject()["manifest_sha256"] &&
        archive["kind"]==QJsonValue("axone_network_archive") && archive["training_attested"]==QJsonValue(false) && archive["dynamic_checkpoint"]==QJsonValue(false) &&
        archive["physical_identity"]==lock["identity"] && lineage["run_id"]==condition["id"] &&
        lineage["parent_training_manifest_sha256"]==lock["parent_native_manifest_sha256"] &&
        lineage["parent_training_analysis_sha256"]==lock["parent_analysis_manifest_sha256"],"P7_retained_frozen_training_lineage");
    Need(Integer(original["frequency_hz"])==20000 && Integer(corpus["frequency_hz"])==20000 &&
        Integer(lock["identity"].toObject()["frequency_hz"])==20000,"P7_retained_physical_frequency");
}
}

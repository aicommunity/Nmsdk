#pragma once
#include "AxoneRobustnessWindowPlan.h"
#include "AxoneAccountedParentReference.h"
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
    if(NmsdkTests::AxoneAccountedReference::Is(catalog))NmsdkTests::AxoneAccountedReference::Shape(catalog);
    else Need(catalog["kind"]==QJsonValue("axone_distributed_main_completion_reference") && Integer(catalog["schema_version"])==1 &&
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
inline void Runtime(const QJsonObject& c,const QJsonObject& binding,const QJsonObject& plan,const QJsonObject& partition,const QJsonObject& corpus,
    const QJsonObject& lock,const QJsonObject& tail,const QJsonObject& archive,const QJsonObject& study,const QJsonObject& p6Corpus,
    const QJsonObject& continuation,const QJsonObject& original,const QJsonObject& partial){
    Shape(binding);RuntimeDeclaration(c,binding,plan,partition,corpus,p6Corpus,2);
    Need(continuation["id"]==binding["model_id"] && Hash(lock["identity"].toObject()["tree_sha256"]) &&
        Hash(lock["identity"].toObject()["receiver_sha256"]),"P7_retained_selected_frozen_identity");
    Semantic(continuation,original,partial,tail,lock,archive,p6Corpus,study);RuntimeWindows(c,plan,corpus);
}
inline QJsonArray ExpectedCases(const QJsonObject& plan){
    Need(plan["kind"]==QJsonValue("axone_main_evaluation_matrix_plan") && Integer(plan["condition_count"])==260 &&
        Integer(plan["group_count"])==26 && plan["runtime_execution_allowed"]==QJsonValue(false),"P7_retained_original_matrix_plan");
    const auto groups=plan["groups"].toArray();Need(groups.size()==26,"P7_retained_original_matrix_groups");QJsonArray expected;QSet<QString> seen;
    for(int i=0;i<groups.size();++i){const auto group=groups[i].toObject();const auto rows=group["condition_ids"].toArray();
        Need(Integer(group["ordinal"])==unsigned(i) && rows.size()==10,"P7_retained_original_matrix_group");
        for(const auto& item:rows){const auto id=item.toString();Need(Id(id) && !seen.contains(id),"P7_retained_original_matrix_case");seen.insert(id);expected.append(id);}}
    return expected;
}
inline QJsonObject Catalog(const QJsonObject& value,const QJsonObject& binding,const QJsonObject& originalPlan){
    Shape(binding);const auto expected=ExpectedCases(originalPlan),rows=value["cases"].toArray(),groups=value["groups"].toArray();
    Need(value["kind"]==QJsonValue("axone_completed_distributed_main_evaluation_matrix") && Integer(value["schema_version"])==1 &&
        value["analysis_complete"]==QJsonValue(true) && value["evaluation_matrix_complete"]==QJsonValue(true) &&
        value["models_executed_by_reader"]==QJsonValue(false) && value["training_repeated"]==QJsonValue(false) &&
        value["original_g00_repeated"]==QJsonValue(false) && value["complete_original_runtime_attestation"]==QJsonValue(false) &&
        value["original_runtime_uncertainty_preserved"]==QJsonValue(true) && rows.size()==260 && groups.size()==25,"P7_retained_complete_catalog");
    const auto evidence=binding["retained_parent_evidence"].toObject(),reference=evidence["completed_main_catalog"].toObject();
    Need(value["reader_producer_root"]==reference["reader_producer_root"] && Hash(value["reader_canonical_lf_sha256"]),"P7_retained_catalog_reader");
    for(int i=0;i<groups.size();++i){const auto group=groups[i].toObject();QJsonArray cases;for(int j=0;j<10;++j)cases.append(expected[(i+1)*10+j]);
        Need(Integer(group["group_ordinal"])==unsigned(i+1) && group["cases"]==QJsonValue(cases) &&
            group["all_owned_jobs_closed"]==QJsonValue(true) &&
            (group["execution_node"]==QJsonValue("AQUA3060") || group["execution_node"]==QJsonValue("MINIPC") || group["execution_node"]==QJsonValue("RYZEN7-5825U")),"P7_retained_catalog_closed_groups");}
    QJsonObject selected;unsigned selectedCount=0,originalWindows=0,newWindows=0;
    for(int i=0;i<rows.size();++i){const auto row=rows[i].toObject();const bool accepted=Boolean(row["classifier_accepted_before_test"]),trained=Boolean(row["source_training_complete"]),
        captured=Boolean(row["source_training_native_execution_verified"]),confirmed=Boolean(row["calibration"].toObject()["confirmed"]);
        const auto windows=Integer(row["actual_windows"]);const auto counts=row["independent_counts"].toObject(),history=row["historical_counts"].toObject();
        const auto calibration=row["calibration"].toObject();const auto trainingKind=row["training_parent_provenance"].toString();
        const auto match=QRegularExpression("^axone_span(25|50|100|200|480)_").match(row["case_id"].toString());
        Need(row["case_id"]==expected[i] && row["complete_numeric_observations"]==QJsonValue(true) && Boolean(row["diagnostic_evaluation"])==!accepted &&
            match.hasMatch() && Integer(row["span_ms"])==match.captured(1).toUInt() &&
            (trainingKind=="direct_training_v1" || trainingKind=="physical_reconstruction_v1" || trainingKind=="retained_training_payload_v1") &&
            calibration["threshold"].isDouble() && std::isfinite(calibration["threshold"].toDouble()) && calibration["threshold"].toDouble()>0 &&
            accepted==(trained && captured && confirmed) && (windows==283 || windows==300 || windows==317) &&
            Integer(row["actual_samples"],1000000000)==windows*30001 && Integer(counts["TP"])+Integer(counts["FN"])==1 &&
            Integer(counts["FP"])+Integer(counts["TN"])==256 && Integer(history["TP"])+Integer(history["FN"])+Integer(history["FP"])+Integer(history["TN"])==8,
            "P7_retained_catalog_case_outcomes");
        if(i<10){const auto q=row["quantities"].toObject();originalWindows+=Integer(q["original_windows"]);newWindows+=Integer(q["new_windows"]);
            Need(row["evidence_kind"]==QJsonValue("retained_composite") && row["original_root_commit"]==evidence["original_root_commit"] &&
                row["continuation_root_commit"]==evidence["continuation_root_commit"] && row["original_native_execution_verified"]==QJsonValue(false) &&
                row["composite_native_execution_verified"]==QJsonValue(false) && row["new_tail_native_execution_verified"]==QJsonValue(true) &&
                row["original_runtime_uncertainty_preserved"]==QJsonValue(true) && !accepted && !confirmed && windows==283 && calibration["state"]==QJsonValue("NoMeasuredGap") &&
                Integer(q["original_windows"])+Integer(q["new_windows"])==283,"P7_retained_catalog_original_not_promoted");
        }else{const auto group=groups[i/10-1].toObject();
            Need(row["evidence_kind"]==QJsonValue("direct_main") && row["compiled_root_commit"]==QJsonValue("b80d969ba8fdd93227673bb6a48047aa28b70c42") &&
                row["original_native_execution_verified"]==QJsonValue(true) && Integer(row["group_ordinal"])==unsigned(i/10) &&
                row["execution_node"]==group["execution_node"],"P7_retained_catalog_actual_direct_cases");}
        if(row["case_id"]==binding["model_id"]){selected=row;++selectedCount;}}
    Need(originalWindows==2283 && newWindows==547 && selectedCount==1,"P7_retained_catalog_exact_partition");
    const auto refs=selected["references"].toObject(),pointers=evidence["pointers"].toObject();
    for(const auto& key:{"original_native_pointer","partial_analysis_pointer","tail_native_pointer","tail_analysis_pointer"})
        Need(refs[key]==pointers[key],"P7_retained_catalog_selected_four_pointers");
    return selected;
}
inline void SelectedCoreOutcome(const QJsonObject& row,const QJsonObject& continuation,const QJsonObject& original,const QJsonObject& partial,const QJsonObject& tail){
    const auto quantities=row["quantities"].toObject(),references=row["references"].toObject();
    Need(row["case_id"]==continuation["id"] && row["source_training_complete"]==original["training_binding"].toObject()["training_complete"] &&
        row["source_training_native_execution_verified"]==QJsonValue(true) && row["training_parent_provenance"]==QJsonValue("direct_training_v1") &&
        row["calibration"]==partial["calibration"] && row["independent_counts"]==tail["independent_counts"] && row["historical_counts"]==tail["historical_counts"] &&
        Integer(quantities["original_windows"])==Integer(partial["actual_windows"]) && Integer(quantities["new_windows"])==Integer(tail["new_windows"]) &&
        Integer(quantities["complete_windows"])==283 && Integer(quantities["original_samples"],1000000000)==Integer(partial["actual_samples"],1000000000) &&
        Integer(quantities["new_samples"],1000000000)==Integer(tail["new_samples"],1000000000) && Integer(quantities["complete_samples"],1000000000)==283*30001,
        "P7_retained_catalog_same_observations_and_model");
}
inline void SelectedOutcome(const QJsonObject& row,const QJsonObject& continuation,const QJsonObject& original,const QJsonObject& partial,const QJsonObject& tail){
    SelectedCoreOutcome(row,continuation,original,partial,tail);const auto references=row["references"].toObject();
    Need(references["post_cal_archive"]==continuation["post_cal_archive"] && references["pre_test_lock"]==continuation["pre_test_lock"] &&
        references["original_configuration_record"]==continuation["original_configuration_record"] && references["corpus_record"]==continuation["corpus_record"],
        "P7_retained_catalog_same_observations_and_model");
}
inline QString ControlPath(unsigned index){
    Need(index<2,"P7_retained_control_index");return QString("C:/Projects/nmsdk-axone-control/")+
        (index==0?"peer-main-queue250-authority-n15-01/result.json":"qualified-science235-retained-first-owner-01/result.json");
}
inline constexpr unsigned AuthorityEvidenceCount=8;
inline QString AuthorityEvidencePath(unsigned index){
    Need(index<AuthorityEvidenceCount,"P7_retained_authority_evidence_index");
    const char* names[]={"peer-main-queue236-authority-n15-01/result.json",
        "queue-authority246-source-qualification-01/result.json","queue-authority246-source-qualification-01/launch-fence.json",
        "peer-main-queue246-authority-n15-01/result.json","qualified-science235-first-finalization-01/result.json",
        "queue-pipeline250-source-qualification-03/result.json","queue-pipeline250-fence-02/result.json",
        "queue-pipeline250-g01-transport-release-03/transport-complete.json"};
    return QString("C:/Projects/nmsdk-axone-control/")+names[index];
}
inline void RecoveryScope(const QJsonObject& value){
    Need(value["kind"]==QJsonValue("axone_peer_main_dynamic_queue") &&
        value["queue_source_commit"]==QJsonValue("174170e8c61427766897a4c3b658dc0b8ef3a3a1") &&
        value["scientific_producer_root"]==QJsonValue("2d04f864c50668c291dc60a165a0fe94d2f7835a") &&
        value["compiled_root_commit"]==QJsonValue("b80d969ba8fdd93227673bb6a48047aa28b70c42") &&
        value["authority_implementation_commit"]==QJsonValue("d7e6a143cdc0507bc57c9b835a68b9f55789abb8") &&
        value["observer_recovery_only"]==QJsonValue(true) && value["original_failed_authority_preserved"]==QJsonValue(true) &&
        value["training_repeated"]==QJsonValue(false) && value["original_g00_repeated"]==QJsonValue(false) &&
        value["original_runtime_uncertainty_preserved"]==QJsonValue(true) && value["models_executed_by_authority"]==QJsonValue(false),
        "P7_retained_authority_successor_scope");
}
inline void RecoveryEvidence(const QJsonObject& queue,const QJsonArray& documents,const QJsonArray& records,const QJsonObject& originalPlan){
    // Provenance only: a live successor is never a completed P6 queue.
    RecoveryScope(queue);Need(documents.size()==3 && records.size()==3,"P7_retained_authority_evidence_inventory");
    for(unsigned i=0;i<3;++i){const auto ref=records[int(i)].toObject();auto path=ref["path"].toString();path.replace('\\','/');
        Need(ref.size()==3 && path==AuthorityEvidencePath(i) && Integer(ref["bytes"],1048576)>0 && Hash(ref["sha256"]),"P7_retained_authority_evidence_reference");}
    Need(queue["predecessor"]==records[0],"P7_retained_authority_predecessor_bytes");
    const auto old=documents[0].toObject(),qualification=documents[1].toObject(),fence=documents[2].toObject();
    const auto first=records[0].toObject();const QJsonObject oldRecord{{"bytes",first["bytes"]},{"sha256",first["sha256"]}};
    Need(old["kind"]==QJsonValue("axone_peer_main_dynamic_queue") && old["finished"]==QJsonValue(true) && old["complete"]==QJsonValue(false) &&
        old["queue_source_commit"]==queue["queue_source_commit"] && old["scientific_producer_root"]==queue["scientific_producer_root"] &&
        old["compiled_root_commit"]==queue["compiled_root_commit"] && old["last_bin_commit"]==QJsonValue("9b515db21b73d03de3cb59d4ea59e97133222918") &&
        old["training_repeated"]==QJsonValue(false) && old["original_g00_repeated"]==QJsonValue(false) &&
        old["models_executed_by_authority"]==QJsonValue(false) && old["original_runtime_uncertainty_preserved"]==QJsonValue(true) &&
        old["failures"]==QJsonValue(QJsonArray{}) && old["reader_jobs"]==QJsonValue(QJsonObject{}) &&
        old["error"].toString().contains("PermissionError") && old["error"].toString().contains("availability.json"),"P7_retained_original_authority_failure_preserved");
    const auto groups=old["groups"].toArray(),expected=ExpectedCases(originalPlan);Need(groups.size()==3,"P7_retained_only_original_bootstrap");
    const char* nodes[]={"RYZEN7-5825U","MINIPC","AQUA3060"};
    for(int i=0;i<3;++i){QJsonArray cases;for(int j=0;j<10;++j)cases.append(expected[(i+1)*10+j]);
        const QJsonObject row{{"group_ordinal",i+1},{"execution_node",nodes[i]},{"condition_ids",cases},{"phase","bootstrap"}};
        Need(groups[i]==QJsonValue(row),"P7_retained_same_bootstrap");}
    const auto job=qualification["test_owned_job"].toObject();
    Need(qualification["kind"]==QJsonValue("axone_queue_authority_recovery_source_qualification") && qualification["finished"]==QJsonValue(true) &&
        qualification["complete"]==QJsonValue(true) && qualification["models_executed"]==QJsonValue(false) && Integer(qualification["tests_passed"])==9 &&
        qualification["actual_Windows_sharing_violation_and_recovery_tested"]==QJsonValue(true) &&
        qualification["original_three_groups_preserved"]==QJsonValue(true) && qualification["no_new_dispatch_tickets_or_node_claims"]==QJsonValue(true) &&
        qualification["compiled_source_unchanged"]==QJsonValue(true) && qualification["producer_source_commit"]==queue["authority_implementation_commit"] &&
        qualification["original_queue_source_commit"]==queue["queue_source_commit"] && qualification["scientific_producer_root"]==queue["scientific_producer_root"] &&
        qualification["predecessor_record"]==QJsonValue(oldRecord) && job["execution"]==QJsonValue("completed") && job["validity"]==QJsonValue("valid") &&
        Integer(job["returncode"])==0 && job["all_processes_closed"]==QJsonValue(true) && job["descendants_terminated"]==QJsonValue(false),"P7_retained_actual_authority_qualification");
    Need(fence["kind"]==QJsonValue("axone_queue_authority_bootstrap_fence") && fence["complete"]==QJsonValue(true) && fence["models_executed"]==QJsonValue(false) &&
        fence["original_task_not_running"]==QJsonValue(true) && fence["original_process_absent"]==QJsonValue(true) &&
        Integer(fence["original_task_result"])==1 && Integer(fence["original_task_state"])==3 && fence["predecessor_record"]==QJsonValue(oldRecord) &&
        fence["private_bin_commit"]==QJsonValue("9b515db21b73d03de3cb59d4ea59e97133222918"),"P7_retained_actual_authority_launch_fence");
}
inline QJsonObject ShortRecord(const QJsonValue& value){const auto r=value.toObject();return {{"bytes",r["bytes"]},{"sha256",r["sha256"]}};}
inline void SuccessorScope(const QJsonObject& value){
    Need(value["kind"]==QJsonValue("axone_peer_main_dynamic_queue") &&
        value["queue_source_commit"]==QJsonValue("174170e8c61427766897a4c3b658dc0b8ef3a3a1") &&
        value["scientific_producer_root"]==QJsonValue("2d04f864c50668c291dc60a165a0fe94d2f7835a") &&
        value["compiled_root_commit"]==QJsonValue("b80d969ba8fdd93227673bb6a48047aa28b70c42") &&
        value["authority_implementation_commit"]==QJsonValue("23eb8c3bd86a2ba7d3d4e65f1834786e20a3d431") &&
        value["metadata_pipeline_recovery_only"]==QJsonValue(true) && value["original_failed_authorities_preserved"]==QJsonValue(true) &&
        value["full_numeric_reading_still_required_for_every_group"]==QJsonValue(true) &&
        value["training_repeated"]==QJsonValue(false) && value["original_g00_repeated"]==QJsonValue(false) &&
        value["original_runtime_uncertainty_preserved"]==QJsonValue(true) && value["models_executed_by_authority"]==QJsonValue(false),
        "P7_retained_pipeline_scope");
}
inline void AuthorityEvidence(const QJsonObject& queue,const QJsonArray& documents,const QJsonArray& records,const QJsonObject& originalPlan){
    SuccessorScope(queue);Need(documents.size()==int(AuthorityEvidenceCount) && records.size()==int(AuthorityEvidenceCount),"P7_retained_pipeline_inventory");
    for(unsigned i=0;i<AuthorityEvidenceCount;++i){const auto r=records[int(i)].toObject();auto path=r["path"].toString();path.replace('\\','/');
        Need(r.size()==3 && path==AuthorityEvidencePath(i) && Integer(r["bytes"],1048576)>0 && Hash(r["sha256"]),"P7_retained_pipeline_reference");}
    const auto old=documents[3].toObject(),observer=documents[4].toObject(),qualification=documents[5].toObject(),fence=documents[6].toObject(),release=documents[7].toObject();
    QJsonArray oldDocs,oldRefs;for(int i=0;i<3;++i){oldDocs.append(documents[i]);oldRefs.append(records[i]);}
    RecoveryEvidence(old,oldDocs,oldRefs,originalPlan);
    const auto oldFailures=old["failures"].toArray();
    Need(old["finished"]==QJsonValue(false) && old["complete"]==QJsonValue(false) && oldFailures.size()==1 &&
        Integer(oldFailures[0].toObject()["group"])==1 && oldFailures[0].toObject()["error"].toString().contains("peer_main_evaluation_queue_reader_owner_not_closed") &&
        old["reader_jobs"]==QJsonValue(QJsonObject{}),"P7_retained_pipeline246_not_rewritten");
    const auto groups=old["groups"].toArray(),prior=documents[0].toObject()["groups"].toArray();Need(groups.size()==3,"P7_retained_pipeline_bootstrap_count");
    for(int i=0;i<3;++i){const auto g=groups[i].toObject(),p=prior[i].toObject();
        Need(g["phase"]==QJsonValue(i==0?"review":"bootstrap") && g["group_ordinal"]==p["group_ordinal"] &&
            g["execution_node"]==p["execution_node"] && g["condition_ids"]==p["condition_ids"],"P7_retained_pipeline_same_groups");}
    const QJsonArray pending{QJsonObject{{"group",2},{"node","n08"}},QJsonObject{{"group",3},{"node","n15"}}};
    const auto failures=observer["failures"].toArray();
    Need(observer["kind"]==QJsonValue("axone_first_scientific_groups_independent_reading") && observer["finished"]==QJsonValue(false) &&
        observer["complete"]==QJsonValue(false) && observer["models_executed"]==QJsonValue(false) && observer["readings"]==QJsonValue(QJsonArray{}) &&
        observer["pending"]==QJsonValue(pending) && failures.size()==1 && Integer(failures[0].toObject()["group_ordinal"])==1 &&
        failures[0].toObject()["owned_job"].toObject()["all_processes_closed"]==QJsonValue(true),"P7_retained_pipeline235_failure_retained");
    Need(queue["predecessor"]==records[3] && queue["observer_fence"]==records[6],"P7_retained_pipeline_chain_bytes");
    Need(qualification["kind"]==QJsonValue("axone_peer_main_pipeline_queue_source_qualification") && qualification["finished"]==QJsonValue(true) &&
        qualification["complete"]==QJsonValue(true) && qualification["models_executed"]==QJsonValue(false) &&
        qualification["producer_source_commit"]==queue["authority_implementation_commit"] && Integer(qualification["source_tests_passed"])==32 &&
        qualification["actual_ten_Native_archive_and_transport_release_verified"]==QJsonValue(true) &&
        qualification["g01_transport_release_record"]==QJsonValue(ShortRecord(records[7])) &&
        qualification["compiled_source_unchanged"]==QJsonValue(true) && qualification["original_sources_unchanged"]==QJsonValue(true) &&
        qualification["source_projection_unchanged"]==QJsonValue(true) && qualification["no_new_dispatch_tickets_or_node_claims"]==QJsonValue(true),
        "P7_retained_pipeline_source_qualification");
    const auto stages=qualification["stages"].toArray();Need(stages.size()==2,"P7_retained_pipeline_source_stages");
    const char* stageNames[]={"source_tests","actual_ten_saved_archives_and_transport"};
    for(int i=0;i<2;++i){const auto s=stages[i].toObject(),job=s["owned_job"].toObject();
        Need(s["stage"]==QJsonValue(stageNames[i]) && job["execution"]==QJsonValue("completed") && job["validity"]==QJsonValue("valid") &&
            Integer(job["returncode"])==0 && job["all_processes_closed"]==QJsonValue(true) && job["descendants_terminated"]==QJsonValue(false),
            "P7_retained_pipeline_natural_qualification");}
    Need(fence["kind"]==QJsonValue("axone_queue_pipeline_exact_observer_fence") && fence["finished"]==QJsonValue(true) && fence["complete"]==QJsonValue(true) &&
        fence["models_stopped"]==QJsonValue(false) && fence["Native_restarted"]==QJsonValue(false) && fence["old_original_results_modified"]==QJsonValue(false) &&
        fence["producer_source_commit"]==queue["authority_implementation_commit"] && fence["no_new_execution_tickets"]==QJsonValue(true) &&
        fence["separate_g01_reader_not_touched"]==QJsonValue(true) && fence["old_files_retained_with_original_finished_false"]==QJsonValue(true) &&
        fence["queue246_record"]==QJsonValue(ShortRecord(records[3])) && fence["first235_record"]==QJsonValue(ShortRecord(records[4])),"P7_retained_pipeline_fence");
    const auto targets=fence["targets"].toArray();Need(targets.size()==2,"P7_retained_pipeline_exact_observer_count");
    const char* roles[]={"queue246","first235"};const unsigned pids[]={14896,5264};const char* creation[]={"134409946345126803","134409772357409098"};
    for(int i=0;i<2;++i){const auto t=targets[i].toObject();Need(t["role"]==QJsonValue(roles[i]) && Integer(t["pid"])==pids[i] &&
        t["identity"].toObject()["creation_filetime"]==QJsonValue(creation[i]) && t["suspended"]==QJsonValue(true) && t["terminated"]==QJsonValue(true) &&
        t["no_worker_children_verified"]==QJsonValue(true) && Integer(t["controlled_exit_code"])==9001 && t["console_closed_naturally"]==QJsonValue(true),
        "P7_retained_pipeline_exact_metadata_identity");}
    Need(release["kind"]==QJsonValue("axone_peer_main_native_transport_release") && Integer(release["schema_version"])==1 && release["complete"]==QJsonValue(true) &&
        release["models_executed"]==QJsonValue(false) && release["compiled_root_commit"]==queue["compiled_root_commit"] &&
        release["scientific_producer_root"]==queue["scientific_producer_root"] && release["metadata_producer_root"]==queue["authority_implementation_commit"] &&
        Integer(release["group_ordinal"])==1 && release["execution_node"]==QJsonValue("RYZEN7-5825U") && release["all_owned_native_jobs_closed"]==QJsonValue(true) &&
        release["full_numeric_reading_attested"]==QJsonValue(false) && release["classification_attested"]==QJsonValue(false) &&
        release["training_repeated"]==QJsonValue(false) && release["original_g00_repeated"]==QJsonValue(false),"P7_retained_pipeline_release_not_numeric");
    const auto cases=release["cases"].toArray(),expected=ExpectedCases(originalPlan);Need(cases.size()==10,"P7_retained_pipeline_release_count");
    for(int i=0;i<10;++i){const auto r=cases[i].toObject();Need(r["case_id"]==expected[i+10] && r["native_checks_passed"]==QJsonValue(true) &&
        r["transport_audit_complete"]==QJsonValue(true),"P7_retained_pipeline_release_cases");}
}
inline void Control(unsigned index,const QJsonObject& value,const QJsonObject& originalPlan){
    Need(index<2 && value["finished"]==QJsonValue(true) && value["complete"]==QJsonValue(true),"P7_retained_actual_control_closed");
    if(index==0){SuccessorScope(value);const auto groups=value["groups"].toArray();Need(groups.size()==25 &&
        value["compiled_root_commit"]==QJsonValue("b80d969ba8fdd93227673bb6a48047aa28b70c42"),"P7_retained_actual_queue_control");QSet<unsigned> seen;
        for(const auto& item:groups){const auto row=item.toObject();const auto ordinal=Integer(row["group_ordinal"]);
            Need(ordinal>=1 && ordinal<=25 && !seen.contains(ordinal) && row["phase"]==QJsonValue("complete"),"P7_retained_actual_queue_group");seen.insert(ordinal);}
    }else{const auto cases=value["cases"].toArray(),expected=ExpectedCases(originalPlan);QSet<QString> seen;
        Need(value["kind"]==QJsonValue("axone_retained_main_group_owner") && value["all_owned_worker_jobs_closed"]==QJsonValue(true) &&
            value["original_native_execution_verified"]==QJsonValue(false) && value["original_runtime_uncertainty_preserved"]==QJsonValue(true) &&
            value["training_repeated"]==QJsonValue(false) && value["calibration_repeated"]==QJsonValue(false) && cases.size()==10,"P7_retained_actual_tail_control");
        QSet<QString> expectedNames;for(int i=0;i<10;++i)expectedNames.insert(expected[i].toString());
        for(const auto& item:cases){const auto row=item.toObject();const auto id=row["case_id"].toString();const auto job=row["reader_owned_job"].toObject();
            Need(!seen.contains(id) && expectedNames.contains(id) && row["native_checks_passed"]==QJsonValue(true) && row["reader_complete"]==QJsonValue(true) &&
                job["execution"]==QJsonValue("completed") && job["validity"]==QJsonValue("valid") && Integer(job["returncode"])==0 &&
                job["all_processes_closed"]==QJsonValue(true) && job["descendants_terminated"]==QJsonValue(false),"P7_retained_actual_tail_reader_closed");seen.insert(id);}}
}
}

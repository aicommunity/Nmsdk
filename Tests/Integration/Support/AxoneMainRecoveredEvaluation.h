#pragma once
#include "AxoneMainEvaluationEvidence.h"

namespace NmsdkTests {
inline bool AxoneMainRecoveredParent(const QJsonObject& binding){
    const auto kind=binding["provenance_kind"];
    MainPlanNeed(kind.isUndefined() || kind==QJsonValue("direct_training_v1") ||
        kind==QJsonValue("physical_reconstruction_v1") || kind==QJsonValue("retained_training_payload_v1"),
        "main_eval_unknown_parent_provenance");
    return kind==QJsonValue("physical_reconstruction_v1");
}
inline QJsonObject AxoneMainParentCase(const QJsonObject& document,const QJsonValue& id){
    QJsonObject selected;unsigned count=0;
    for(const auto& item:document["cases"].toArray())if(item.toObject()["case_id"]==id){selected=item.toObject();++count;}
    MainPlanNeed(count==1,"main_eval_recovered_unique_case_required");return selected;
}
inline QJsonObject AxoneMainTrainingLineageParents(const QJsonObject& binding){
    auto native=binding["native_pointer"].toObject(),analysis=binding["analysis_pointer"].toObject();
    if(AxoneMainRecoveredParent(binding)){
        const auto evidence=binding["recovery_evidence"].toObject();
        MainPlanNeed(evidence["new_training"]==QJsonValue(false) && evidence["dynamic_checkpoint"]==QJsonValue(false) &&
            evidence["original_native_failure_promoted"]==QJsonValue(false),"main_eval_original_training_lineage_required");
        native=evidence["original_native_pointer"].toObject();analysis=evidence["original_readback_pointer"].toObject();
        MainPlanNeed(native["manifest_sha256"]!=binding["native_pointer"].toObject()["manifest_sha256"],
            "main_eval_reconstruction_cannot_replace_training_lineage");
    }
    MainPlanNeed(MainPlanSha256(native["manifest_sha256"].toString()) && MainPlanSha256(analysis["manifest_sha256"].toString()),
        "main_eval_original_training_lineage_required");
    return {{"native",native["manifest_sha256"]},{"analysis",analysis["manifest_sha256"]}};
}
inline void ValidateAxoneMainRecoveredParent(const QJsonObject& b,const QJsonObject& native,const QJsonObject& analysis,
    const QJsonObject& checked,const QJsonObject& originalNative,const QJsonObject& readbackPointer,
    const QJsonObject& readback,const QJsonObject& archive){
    MainPlanNeed(AxoneMainRecoveredParent(b),"main_eval_recovered_parent_required");
    const auto e=b["recovery_evidence"].toObject();const auto status=originalNative["status"].toObject();
    const QJsonValue originalRoot("3aa9e3c8ebc56b260fca210c4076527e9ba30e98"),recoveryRoot("a11f0976b1cb67f5eb0fd626b1f8313591a9de86");
    ValidateAxoneMainEvaluationPointerStatus(native["status"].toObject(),true);
    ValidateAxoneMainEvaluationPointerStatus(analysis["status"].toObject(),false);
    ValidateAxoneMainEvaluationPointerStatus(readbackPointer["status"].toObject(),false);
    MainPlanNeed(b["native_pointer"].toObject()["manifest_sha256"]==native["manifest"].toObject()["sha256"] &&
        b["analysis_pointer"].toObject()["manifest_sha256"]==analysis["manifest"].toObject()["sha256"] &&
        e["original_native_pointer"].toObject()["manifest_sha256"]==originalNative["manifest"].toObject()["sha256"] &&
        e["original_readback_pointer"].toObject()["manifest_sha256"]==readbackPointer["manifest"].toObject()["sha256"],
        "main_eval_recovered_pointer_binding_changed");
    MainPlanNeed(status["role"]==QJsonValue("native") && status["native_checks_passed"]==QJsonValue(false) &&
        status["process_closure"]==QJsonValue("bound_windows_job_closed"),"main_eval_original_failed_native_required");
    MainPlanNeed(e["original_train_root"]==originalRoot && e["compiled_recovery_root"]==recoveryRoot &&
        e["original_native_failure_promoted"]==QJsonValue(false) && e["new_training"]==QJsonValue(false) &&
        e["dynamic_checkpoint"]==QJsonValue(false) &&
        e["native_case_id"].toString()==QString("P4PhysicalRecovery/AxoneMainPhysicalRecovery.ReconstructsObservedPhysicsWithoutTraining/")+b["case_id"].toString(),
        "main_eval_recovery_cannot_claim_training");
    MainPlanNeed(native["manifest"].toObject()["sha256"]==QJsonValue("1bd7260b976034f683e7581a9344b8e3b6912b89dbbfbbeeedc7c4c974fbe40b") &&
        analysis["manifest"].toObject()["sha256"]==QJsonValue("248a64bb0dfc8ab9f18a475fae7e31a45ffb617db1af579de8cf68da83dca0d2") &&
        readbackPointer["manifest"].toObject()["sha256"]==QJsonValue("6962506df906232c728c910544940c711fb2f2326fdc70495fdd83eaeb15618d"),
        "main_eval_unaccepted_recovery_archive");
    const auto recovered=AxoneMainParentCase(checked,b["case_id"]),old=AxoneMainParentCase(readback,b["case_id"]);
    const QJsonValue originalManifest=originalNative["manifest"].toObject()["sha256"];
    MainPlanNeed(checked["kind"]==QJsonValue("axone_main_physical_recovery_analysis") && checked["analysis_complete"]==QJsonValue(true) &&
        checked["root_commit"]==recoveryRoot && checked["new_training"]==QJsonValue(false) &&
        checked["original_native_failure_promoted"]==QJsonValue(false) &&
        checked["native_manifest_sha256"]==native["manifest"].toObject()["sha256"] &&
        readback["kind"]==QJsonValue("axone_interrupted_p4_training_readback") &&
        readback["analysis_complete"]==QJsonValue(true) && readback["root_commit"]==originalRoot &&
        readback["new_training"]==QJsonValue(false) && readback["original_native_failure_accepted"]==QJsonValue(false),
        "main_eval_recovered_reader_scope_changed");
    MainPlanNeed(recovered["original_native_manifest_sha256"]==originalManifest && old["native_manifest_sha256"]==originalManifest &&
        recovered["original_train_root"]==originalRoot && recovered["original_training_state"]==b["training_state"] &&
        recovered["original_presentations"]==b["training_presentations"] && old["training_state"]==b["training_state"] &&
        old["saved_windows"]==b["training_presentations"] && old["observed_exact"]==b["training_complete"] &&
        old["source_input_fingerprint_sha256"]==b["source_input_fingerprint_sha256"],"main_eval_original_training_outcome_changed");
    const auto physics=recovered["reconstructed_archive"].toObject();
    MainPlanNeed(physics["sha256"]==archive["sha256"] && physics["matches_final_training_nodes"]==QJsonValue(true) &&
        physics["training_attested"]==QJsonValue(false) && physics["dynamic_checkpoint"]==QJsonValue(false) &&
        archive["training_attested"]==QJsonValue(false) && archive["dynamic_checkpoint"]==QJsonValue(false),
        "main_eval_recovered_physics_changed");
}
}

#pragma once
#include "AxoneAccountedParentReference.h"
#include "AxoneRetainedPostCalP7ParentPlan.h"
#include <QStringList>

namespace NmsdkTests::AxoneAccountedCatalogue {
using namespace NmsdkTests::AxoneRobustnessPlan;
inline QStringList MainIds(){
    QStringList result;
    for(int span:{25,50,100,200,480})for(int cap:{25,1000})for(const auto& norm:{QString("ns"),QString("rs")}){
        for(int budget:{128,512,2048})result<<QString("axone_span%1_c%2pf_%3_canonical_b%4").arg(span).arg(cap).arg(norm).arg(budget);
        for(int seed=0;seed<10;++seed)result<<QString("axone_span%1_c%2pf_%3_hetero_s0%4_b2048").arg(span).arg(cap).arg(norm).arg(seed);
    }
    result.sort();Need(result.size()==260,"P7_accounted_main_universe");return result;
}
inline QStringList Ids(){
    auto result=MainIds();
    for(int span:{25,50,100,200,480})for(const auto& state:{QString("uniform"),QString("hetero")})
        for(const auto& rule:{QString("managed"),QString("teacher_plastic"),QString("teacher_frozen"),QString("activity_plastic"),QString("activity_frozen")})
            result<<QString("span%1_%2_%3").arg(span).arg(state).arg(rule);
    result.sort();Need(result.size()==310,"P7_accounted_310_universe");return result;
}
inline QJsonArray Slice(const QStringList& ids,int start,int count){QJsonArray result;for(int i=0;i<count;++i)result.append(ids[start+i]);return result;}
inline bool Natural(const QJsonObject& job){return job["execution"]==QJsonValue("completed") && job["validity"]==QJsonValue("valid") &&
    Integer(job["returncode"])==0 && job["all_processes_closed"]==QJsonValue(true) && job["descendants_terminated"]==QJsonValue(false);}
inline void Counts(const QJsonObject& value,bool history){
    const auto tp=Integer(value["TP"]),fn=Integer(value["FN"]),fp=Integer(value["FP"]),tn=Integer(value["TN"]);
    Need(history?tp+fn+fp+tn==8:tp+fn==1 && fp+tn==256,"P7_accounted_counts");
}
inline void Row(const QJsonObject& row){
    const auto ids=Ids(),main=MainIds();const auto name=row["model_id"].toString();
    Need(ids.contains(name),"P7_accounted_known_parent");const auto index=main.indexOf(name);
    const auto family=index<0?QString("P5"):QString("P4");
    const auto evidence=index>=0 && index<10?QString("retained_composite"):index>=60 && index<70?QString("retained_postcal_partial"):
        index>=0?QString("direct_main"):QString("direct_local");
    const auto span=QRegularExpression("^(?:axone_span|span)(25|50|100|200|480)_").match(name);
    Need(span.hasMatch() && row["source_family"]==QJsonValue(family) && row["evidence_kind"]==QJsonValue(evidence) &&
        Integer(row["span_ms"])==span.captured(1).toUInt() && Integer(row["frequency_hz"])==20000 && Integer(row["M"])==4,
        "P7_accounted_parent_domain");
    const auto accepted=Boolean(row["classifier_accepted_before_test"]);
    Need(Boolean(row["diagnostic_evaluation"])==!accepted,"P7_accounted_diagnostic_role");
    Boolean(row["complete_numeric_observations"]);Boolean(row["original_native_execution_verified"]);Boolean(row["original_runtime_uncertainty_preserved"]);
    const auto windows=Integer(row["actual_windows"]);const auto calibration=row["calibration"].toObject();
    Need(Integer(row["actual_samples"],1000000000)==windows*30001 && calibration["confirmed"].isBool() &&
        calibration["threshold"].isDouble() && std::isfinite(calibration["threshold"].toDouble()) && calibration["threshold"].toDouble()>0,
        "P7_accounted_samples_and_threshold");
    if(evidence=="retained_postcal_partial"){
        const auto binding=row["parent_binding"].toObject();AxoneRetainedPostCalP7::Shape(binding);
        const auto e=binding["retained_postcal_parent_evidence"].toObject(),state=e["state"].toObject();
        Need(binding["model_id"]==row["model_id"] && !accepted && row["complete_numeric_observations"]==QJsonValue(false) &&
            row["original_native_execution_verified"]==QJsonValue(false) && row["original_runtime_uncertainty_preserved"]==QJsonValue(true) &&
            row["calibration"]==state["calibration"] && row["actual_windows"]==state["original_complete_numeric_windows"] &&
            row["missing_windows"]==state["original_missing_windows"] && row["rejected_windows"]==state["original_rejected_windows"] &&
            row["original_clock_gaps"]==state["original_clock_gaps"] && row["original_runtime_status"]==e["original_runtime_status"] &&
            row["independent_counts"].isNull() && row["historical_counts"].isNull(),"P7_accounted_partial_not_promoted");return;
    }
    Need(row["complete_numeric_observations"]==QJsonValue(true) && (windows==283 || windows==300 || windows==317),"P7_accounted_numeric_parent");
    Counts(row["independent_counts"].toObject(),false);Counts(row["historical_counts"].toObject(),true);
    if(evidence=="retained_composite"){
        const auto outcome=row["retained_outcome"].toObject(),refs=outcome["references"].toObject(),q=outcome["quantities"].toObject();
        Need(outcome["case_id"]==row["model_id"] && outcome["evidence_kind"]==QJsonValue("retained_composite") &&
            outcome["original_root_commit"]==QJsonValue("0af2f8e0f6a6b10e2d2a55b6dd1eed0965b0f49e") &&
            outcome["continuation_root_commit"]==QJsonValue("63e99adf89d52de7105113ad8878ad35d3f44142") &&
            outcome["original_native_execution_verified"]==QJsonValue(false) && outcome["composite_native_execution_verified"]==QJsonValue(false) &&
            outcome["new_tail_native_execution_verified"]==QJsonValue(true) && outcome["original_runtime_uncertainty_preserved"]==QJsonValue(true) &&
            row["original_native_execution_verified"]==QJsonValue(false) && row["original_runtime_uncertainty_preserved"]==QJsonValue(true) &&
            !accepted && windows==283 && calibration["state"]==QJsonValue("NoMeasuredGap") && calibration["confirmed"]==QJsonValue(false) &&
            calibration["threshold"]==QJsonValue(1.) && Integer(q["original_windows"])+Integer(q["new_windows"])==283 &&
            Integer(q["original_windows"])>17 && Integer(q["original_windows"])<283,"P7_accounted_composite_unknown_preserved");
        for(const auto& key:{"actual_windows","actual_samples","calibration","independent_counts","historical_counts","classifier_accepted_before_test"})
            Need(row[key]==outcome[key],"P7_accounted_same_composite_values");
        for(const auto& key:{"original_native_pointer","partial_analysis_pointer","tail_native_pointer","tail_analysis_pointer"})
            AxoneRetainedP7Plan::PointerReference(refs[key].toObject());return;
    }
    const auto binding=row["parent_binding"].toObject();
    Need(binding["kind"]==QJsonValue("axone_robustness_frozen_parent_binding") && Integer(binding["schema_version"])==1 &&
        binding["model_id"]==row["model_id"] && binding["source_family"]==row["source_family"] && binding["span_ms"]==row["span_ms"] &&
        binding["classifier_accepted_before_test"]==row["classifier_accepted_before_test"] &&
        row["original_native_execution_verified"]==QJsonValue(true) && row["original_runtime_uncertainty_preserved"]==QJsonValue(false),
        "P7_accounted_direct_binding");
    for(const auto& key:{"evaluation_native_pointer","evaluation_analysis_pointer"})AxoneRetainedP7Plan::PointerReference(binding[key].toObject());
}
inline QJsonObject Catalog(const QJsonObject& value,const QJsonObject& reference,const QJsonObject& originalPlan,const QString& selectedId){
    AxoneAccountedReference::Shape(reference);const auto expected=Ids(),main=MainIds();const auto rows=value["parents"].toArray();
    Need(AxoneRetainedP7Plan::ExpectedCases(originalPlan)==Slice(main,0,260),"P7_accounted_original_plan");
    Need(value["kind"]==QJsonValue("axone_accounted_frozen_parent_catalog") && Integer(value["schema_version"])==1 &&
        value["analysis_complete"]==QJsonValue(true) && value["all_parent_models_accounted"]==QJsonValue(true) &&
        Integer(value["parent_count"])==310 && Integer(value["complete_numeric_parent_count"])==300 && Integer(value["partial_numeric_parent_count"])==10 &&
        value["p6_full_numeric_completion"]==QJsonValue(false) && value["original_runtime_uncertainty_preserved"]==QJsonValue(true) &&
        value["reader_producer_root"]==reference["reader_producer_root"] && Hash(value["reader_canonical_lf_sha256"]) && rows.size()==310,
        "P7_accounted_complete_catalogue_required");
    for(const auto& key:{"models_executed_by_reader","training_repeated","original_g00_repeated","p7_matrix_admitted","p7_computations_executed","scientific_matrix_complete"})
        Need(value[key]==QJsonValue(false),"P7_accounted_no_scientific_promotion");
    QJsonObject selected;unsigned matches=0,numeric=0,original=0,tail=0;
    for(int i=0;i<rows.size();++i){const auto row=rows[i].toObject();Need(row["model_id"]==QJsonValue(expected[i]),"P7_accounted_exact310");Row(row);
        numeric+=row["complete_numeric_observations"].toBool()?1:0;
        if(row["evidence_kind"]==QJsonValue("retained_composite")){const auto q=row["retained_outcome"].toObject()["quantities"].toObject();
            original+=Integer(q["original_windows"]);tail+=Integer(q["new_windows"]);}
        if(row["model_id"]==QJsonValue(selectedId)){selected=row;++matches;}}
    Need(numeric==300 && original==2283 && tail==547 && matches==1,"P7_accounted_original_partition");return selected;
}
inline void Group(const QJsonObject& group,const QJsonObject& final){
    const auto ordinal=Integer(group["group_ordinal"]);const auto main=MainIds();
    Need(ordinal>=1 && ordinal<=25 && ordinal!=6 && Natural(group["finalizer_owned_job"].toObject()) &&
        final["kind"]==QJsonValue("axone_peer_main_group_finalizer") && final["finished"]==QJsonValue(true) && final["complete"]==QJsonValue(true) &&
        final["all_owned_native_jobs_closed"]==QJsonValue(true) && final["group_ordinal"]==group["group_ordinal"] &&
        final["execution_node"]==group["execution_node"],"P7_accounted_actual_closed_group");
    for(const auto& key:{"models_executed","training_repeated","original_g00_repeated"})Need(final[key]==QJsonValue(false),"P7_accounted_group_scope");
    const auto rows=final["cases"].toArray();Need(rows.size()==10,"P7_accounted_ten_readers");
    for(int j=0;j<10;++j){const auto row=rows[j].toObject();Need(row["case_id"]==QJsonValue(main[int(ordinal)*10+j]) &&
        Natural(row["reader_owned_job"].toObject()),"P7_accounted_original_case_reader");
        for(const auto& key:{"native_accounted","transport_audit_complete","reader_complete","native_checks_passed"})
            Need(row[key]==QJsonValue(true),"P7_accounted_actual_case_closed");}
}
inline void Terminal(const QJsonObject& queue,const QJsonObject& owner,const QJsonObject& plan){
    const auto main=MainIds();const auto groups=queue["groups"].toArray(),planned=plan["groups"].toArray();
    Need(queue["kind"]==QJsonValue("axone_peer_main_dynamic_queue") && queue["finished"]==QJsonValue(true) &&
        queue["execution_complete"]==QJsonValue(true) && queue["complete"]==QJsonValue(false) && queue["scientific_matrix_complete"]==QJsonValue(false) &&
        queue["phase"]==QJsonValue("execution_queue_exhausted_full_numeric_completion_separate") &&
        queue["authority_implementation_commit"]==QJsonValue("d0ca39fd8e95b111ef01ef1bc8917c61a395c8c1") &&
        queue["queue_source_commit"]==QJsonValue("174170e8c61427766897a4c3b658dc0b8ef3a3a1") &&
        queue["compiled_root_commit"]==QJsonValue("b80d969ba8fdd93227673bb6a48047aa28b70c42") &&
        queue["scientific_producer_root"]==QJsonValue("2d04f864c50668c291dc60a165a0fe94d2f7835a") && groups.size()==25 &&
        queue["reader_jobs"].isObject() && queue["reader_jobs"].toObject().isEmpty(),"P7_accounted_terminal319");
    for(const auto& key:{"models_executed_by_authority","training_repeated","original_g00_repeated","native_retries_allowed"})
        Need(queue[key]==QJsonValue(false),"P7_accounted_queue_scope");
    Need(queue["original_runtime_uncertainty_preserved"]==QJsonValue(true) &&
        plan["kind"]==QJsonValue("axone_peer_main_dynamic_queue_plan") && Integer(plan["condition_count"])==250 && Integer(plan["group_count"])==25 &&
        plan["compiled_root_commit"]==queue["compiled_root_commit"] && plan["scientific_producer_root"]==queue["scientific_producer_root"] &&
        planned.size()==25 && plan["original_first_group_excluded"]==QJsonValue(Slice(main,0,10)),"P7_accounted_frozen_queue_plan");
    for(int i=0;i<25;++i){const auto row=groups[i].toObject(),decl=planned[i].toObject();const auto ordinal=unsigned(i+1);
        const auto node=row["execution_node"].toString();
        Need(Integer(row["group_ordinal"])==ordinal && Integer(decl["group_ordinal"])==ordinal &&
            row["condition_ids"]==QJsonValue(Slice(main,int(ordinal)*10,10)) && row["condition_ids"]==decl["condition_ids"] &&
            (node=="AQUA3060" || node=="MINIPC" || node=="RYZEN7-5825U") &&
            row["phase"]==QJsonValue(ordinal==6?"technical_closed":"complete"),"P7_accounted_exact_closed25");
        if(ordinal<=3)Need(node==QStringList{"RYZEN7-5825U","MINIPC","AQUA3060"}[int(ordinal)-1],"P7_accounted_original_three_nodes");
        if(ordinal==6){const auto e=row["technical_closure_evidence"].toObject();
            Need(e["kind"]==QJsonValue("axone_peer_main_technical_group_closure") && Integer(e["schema_version"])==1 &&
                e["finished"]==QJsonValue(true) && e["complete"]==QJsonValue(true) && e["execution_accounted"]==QJsonValue(true) &&
                Integer(e["group_ordinal"])==6 && e["execution_node"]==QJsonValue(node) && e["compiled_root_commit"]==queue["compiled_root_commit"] &&
                e["all_owned_native_jobs_closed"]==QJsonValue(true) && e["all_finalizer_reader_jobs_closed"]==QJsonValue(true) &&
                e["native_checks_attested"]==QJsonValue(false) && e["full_numeric_reading_attested"]==QJsonValue(false) &&
                e["classification_attested"]==QJsonValue(false) && Natural(row["technical_closure_owned_job"].toObject()),"P7_accounted_g06_stays_technical");
            const auto cases=e["cases"].toArray();Need(cases.size()==10,"P7_accounted_g06_exact_ten");
            for(int j=0;j<10;++j){const auto c=cases[j].toObject();Need(c["case_id"]==QJsonValue(main[60+j]) &&
                c["native_accounted"]==QJsonValue(true) && c["native_checks_passed"]==QJsonValue(false) &&
                c["reader_complete"]==QJsonValue(false),"P7_accounted_g06_original_case");
                for(const auto& key:{"inner_job","outer_job"}){const auto job=c[key].toObject();Need(job["all_processes_closed"]==QJsonValue(true) &&
                    job["descendants_terminated"]==QJsonValue(false) && Integer(job["returncode"])==1,"P7_accounted_g06_original_job");}}}}
    const auto job=owner["owned_job"].toObject(),identity=owner["owned_process"].toObject(),times=job["process_times"].toObject();
    Need(owner["kind"]==QJsonValue("axone_closed_reader319_runtime_owner") && owner["finished"]==QJsonValue(true) && owner["complete"]==QJsonValue(false) &&
        owner["models_executed_by_owner"]==QJsonValue(false) && owner["producer_root"]==queue["authority_implementation_commit"] &&
        job["kind"]==QJsonValue("axone_windows_owned_worker_result") && job["ownership_scope"]==QJsonValue("bound_windows_worker_job") &&
        job["execution"]==QJsonValue("process_error") && job["validity"]==QJsonValue("valid") && Integer(job["returncode"])==1 &&
        job["all_processes_closed"]==QJsonValue(true) && job["descendants_terminated"]==QJsonValue(false) && Integer(identity["pid"])==10720 &&
        identity["creation_filetime"]==QJsonValue("134411169634910052") && times["creation_filetime"]==identity["creation_filetime"] &&
        times["exit_filetime"].toString().toULongLong()>times["creation_filetime"].toString().toULongLong(),"P7_accounted_negative_owner_not_promoted");
}
inline void DirectValues(const QJsonObject& row,const QJsonObject& analysis){
    const bool main=row["source_family"]==QJsonValue("P4");
    Need(analysis["kind"]==QJsonValue(main?"axone_main_evaluation_analysis":"axone_all_spans_local_m4_evaluation_analysis") &&
        analysis["case_id"]==row["model_id"] && analysis["analysis_complete"]==QJsonValue(true) &&
        analysis["native_execution_verified"]==QJsonValue(true) && analysis["classification_evaluated"]==QJsonValue(true) &&
        row["actual_windows"]==analysis[main?"actual_windows":"actual_evaluation_windows"] &&
        analysis["native_manifest_sha256"]==row["parent_binding"].toObject()["evaluation_native_pointer"].toObject()["manifest_sha256"],
        "P7_accounted_direct_actual_analysis");
    for(const auto& key:{"actual_samples","calibration","independent_counts","historical_counts","classifier_accepted_before_test","diagnostic_evaluation"})
        Need(row[key]==analysis[key],"P7_accounted_direct_values");
}
}

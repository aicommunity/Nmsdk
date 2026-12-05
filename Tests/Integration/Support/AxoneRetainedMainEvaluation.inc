#include "AxoneRetainedEvaluationPlan.h"
#include <algorithm>
namespace {
std::vector<std::string> RetainedMainEvaluationIds(){auto ids=MainAxoneIds();Need(ids.size()==260,"retained_main_source_ids");
    std::sort(ids.begin(),ids.end());ids.resize(10);return ids;}
class AxoneRetainedMainEvaluation:public AxoneMainEvaluation {};
TEST_P(AxoneRetainedMainEvaluation,ImportsFrozenPostCalModelAndMeasuresOnlyMissingWindows){
    NmsdkTests::AxoneStudyArtifacts files("AxoneRetainedMainEvaluation/"+GetParam());
    QJsonObject summary{{"kind","axone_retained_main_p6_continuation_observation"},{"schema_version",1},
        {"id",QString::fromStdString(GetParam())},{"complete",false},{"training_repeated",false},{"calibration_repeated",false},
        {"original_native_execution_verified",false},{"original_runtime_uncertainty_preserved",true},
        {"dynamic_checkpoint",false},{"classifier_accepted",false},{"classification_evaluated",false}};
    QJsonArray index;
    try{
        NmsdkTests::RequireAxoneMainEvaluationHost();
        const QDir root(QString::fromUtf8(NMSDK_AXONE_CORPUS_ROOT));const auto original=MainEvaluationSource(GetParam());
        NmsdkTests::ValidateAxoneMainEvaluationPlan(original.config,original.input,original.corpus);
        const auto condition=Json(Read(root.filePath("Bin/Configs/SpikeSamples/StructTrain/AxoneTimeLearner/P6/retained-main-continuation-v1/"+
            QString::fromStdString(GetParam())+".json")));
        Need(condition["runtime_execution_allowed"]==QJsonValue(true),"retained_main_runtime_condition_unbound");
        NmsdkTests::ValidateRetainedMainPlan(condition,original.config,original.corpus);
        Need(Json(Declared(root,condition["original_configuration_record"].toObject()))==original.config,"retained_main_original_configuration_changed");
        const QDir data(original.config["data_root"].toString());
        const auto native=StoredPointer(data,condition["original_native_pointer"].toObject());
        NmsdkTests::ValidateRetainedMainOriginalStatus(native["status"].toObject());
        const auto partialPointer=ClosedPointer(data,condition["partial_analysis_pointer"].toObject(),false);
        const auto partialRaw=StoredAnalysis(data,condition["partial_analysis_result"].toObject());const auto partial=Json(partialRaw);
        NmsdkTests::ValidateRetainedMainPartialReader(partial,condition);
        Need(partial["native_pointer_sha256"]==condition["original_native_pointer"].toObject()["sha256"],"retained_main_partial_original_pointer");
        const auto archiveRaw=ParentPayload(data,condition["post_cal_archive"].toObject());const auto archive=Json(archiveRaw);
        const auto lockRaw=ParentPayload(data,condition["pre_test_lock"].toObject());const auto lock=Json(lockRaw);
        const auto graph=condition["post_cal_graph_check"].toObject();
        Need(archive["kind"]==QJsonValue("axone_network_archive") && archive["training_attested"]==QJsonValue(false) &&
            archive["dynamic_checkpoint"]==QJsonValue(false) && archive["sha256"]==graph["sha256"] &&
            archive["graph"].toObject()["identity"].toObject()["sha256"]==graph["typed_graph_sha256"] &&
            archive["physical_identity"]==lock["identity"] && lock["threshold"]==condition["threshold"] &&
            lock["calibration_complete"]==QJsonValue(false) && lock["classifier_accepted_before_test"]==QJsonValue(false),
            "retained_main_frozen_postcal_archive_required");
        const auto replayReference=ParentPayload(data,condition["original_test0_trace"].toObject());
        files.Json("condition.json",condition,false);files.Json("original-condition.json",original.config,false);
        files.Json("corpus.json",original.corpus);files.Write("partial-analysis.json",partialRaw);
        files.Write("post-cal-archive.json",archiveRaw);files.Write("pre-test-lock.json",lockRaw);
        ColdImport(archive);const auto frozen=InspectAxoneNativeModel(b);
        Need(frozen==lock["identity"].toObject() && zone->Threshold.GetData()==1.,"retained_main_cold_import_changed_physics");
        files.Json("cold-import-identity.json",frozen);
        const auto rows=condition["windows"].toArray();
        for(const auto& item:rows){
            const auto planned=item.toObject();QJsonObject row;unsigned found=0;
            const auto find=[&](const QJsonObject& candidate){if(candidate["id"]==planned["corpus_id"]){
                Need(found==0 || (row["isi_s"]==candidate["isi_s"] && row["expected_source_ticks"]==candidate["expected_source_ticks"] &&
                    row["role"]==candidate["role"]),"retained_main_conflicting_corpus_id");if(found==0)row=candidate;++found;}};
            find(original.corpus["target"].toObject());
            for(const auto& value:original.corpus["independent_test_foils"].toArray())find(value.toObject());
            for(const auto& value:original.corpus["historical_matrix"].toArray())find(value.toObject());
            // The target may also occur in the historical matrix. Equal
            // repeated corpus rows are one declared physical input.
            Need(found>=1 && row["role"]==planned["role"],"retained_main_declared_input_missing");
            const auto name=planned["id"].toString().toStdString(),phase=planned["phase"].toString().toStdString();
            if(phase=="cold_target_replay")ColdImport(archive);
            const auto q=Request(row,GetParam()+"/retained-v1/"+phase,name);Prepare(q);
            AxoneRecognitionCapture capture;capture.Begin(b,q,Sink());Calculate([&]{return capture.Observe();});
            const auto result=capture.Finish();index.append(Record(files,name,phase,row,result));
            Need(InspectAxoneNativeModel(b)==frozen && zone->Threshold.GetData()==1.,"retained_main_model_changed");
            if(phase=="cold_target_replay")Need(QByteArray::fromStdString(csv.str())==replayReference,"retained_main_cold_target_not_original_samples");
        }
        Need(actualSourcePresentations==completeSampleWindows && completeSampleWindows==unsigned(rows.size()),"retained_main_new_window_inventory");
        summary["complete"]=true;summary["classification_evaluated"]=true;summary["index"]=index;
        summary["actual_source_presentations"]=int(actualSourcePresentations);summary["complete_sample_windows"]=int(completeSampleWindows);
        summary["original_native_manifest_sha256"]=native["manifest"].toObject()["sha256"];
        summary["partial_analysis_manifest_sha256"]=partialPointer["manifest"].toObject()["sha256"];
        summary["cold_target_replay_equals_original_test0"]=true;summary["scientific_verdict"]=QJsonValue();files.Finish(summary);
    }catch(const std::exception& error){
        summary["failure"]=QString::fromUtf8(error.what());summary["index"]=index;
        summary["actual_source_presentations"]=int(actualSourcePresentations);summary["complete_sample_windows"]=int(completeSampleWindows);
        if(currentWindowOpen){summary["interrupted_window_samples"]=int(sampled);files.Write("interrupted-window.csv",QByteArray::fromStdString(csv.str()));}
        files.Finish(summary);throw;
    }
}
INSTANTIATE_TEST_SUITE_P(P6Retained,AxoneRetainedMainEvaluation,::testing::ValuesIn(RetainedMainEvaluationIds()),
    [](const ::testing::TestParamInfo<std::string>& info){return info.param;});
}

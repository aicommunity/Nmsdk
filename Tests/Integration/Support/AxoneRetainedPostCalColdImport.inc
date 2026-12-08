// Engineering cold import of genuine g06 graphs; zero model Calculate calls.
// This does not bypass the separate global scientific P7 admission.
#include "AxoneRetainedPostCalImportPlan.h"
namespace {
const QString PostcalColdPlanPath=RobustnessBase+"retained-postcal-cold-import-v1/plan.json";
QJsonObject PostcalColdPlan(){
    const QDir root(QString::fromUtf8(NMSDK_AXONE_CORPUS_ROOT));const auto p=Json(Read(root.filePath(PostcalColdPlanPath)));
    Need(p["kind"]==QJsonValue("axone_retained_postcal_cold_import_plan") && p["schema_version"]==QJsonValue(1) &&
        p["runtime_execution_allowed"]==QJsonValue(true) && p["engineering_only"]==QJsonValue(true) &&
        p["primary_scientific_replicates"]==QJsonValue(0) && p["model_calculate_calls"]==QJsonValue(0) &&
        p["training_performed"]==QJsonValue(false) && p["calibration_performed"]==QJsonValue(false) &&
        p["full_P7_accepted"]==QJsonValue(false),"postcal_cold_engineering_scope");
    const auto rows=p["cases"].toArray();Need(rows.size()==10,"postcal_cold_all_ten_cases");
    for(int i=0;i<rows.size();++i)Need(rows[i].toObject()["model_id"]==QJsonValue(NmsdkTests::AxoneRetainedPostCalImport::Cases()[i]),
        "postcal_cold_exact_case_order");
    return p;
}
std::vector<std::string> PostcalColdIds(){
    const QDir root(QString::fromUtf8(NMSDK_AXONE_CORPUS_ROOT));if(!QFile::exists(root.filePath(PostcalColdPlanPath)))return {};
    std::vector<std::string> ids;for(const auto& row:PostcalColdPlan()["cases"].toArray())ids.push_back(row.toObject()["model_id"].toString().toStdString());
    return ids;
}
class AxoneRetainedPostCalColdImport:public AxoneRobustnessWindowBatch {
protected:
    QJsonObject state,capsule;QByteArray stateRaw,originalArchiveRaw;
    QByteArray AbsoluteRecord(const QJsonObject& ref){
        const auto path=QDir::fromNativeSeparators(ref["path"].toString());const auto raw=Read(path);
        Need(raw.size()==ref["bytes"].toInt() && Sha(raw)==ref["sha256"].toString(),"postcal_cold_actual_record");
        return raw;
    }
    QJsonObject PointerRecord(const QDir& data,const QJsonObject& ref){
        const auto path=QDir::fromNativeSeparators(ref["path"].toString()),relative=data.relativeFilePath(path);
        Need(relative.startsWith("Seals/") && !relative.contains(".."),"postcal_cold_pointer_scope");
        const auto p=Json(AbsoluteRecord(ref));
        Need(p["archive_id"]==QJsonValue("7d37d9df-beda-4bdd-9cc2-7068e364f154") &&
            p["volume_serial"]==QJsonValue("CC129017"),"postcal_cold_archive_identity");
        return QJsonObject{{"archive_relative",relative},{"bytes",ref["bytes"]},{"sha256",ref["sha256"]},
            {"manifest_sha256",p["manifest"].toObject()["sha256"]}};
    }
    QByteArray Member(const QDir& data,const QJsonObject& pointer,const QString& name){
        Need(!name.contains("..") && !name.startsWith('/') && !name.contains('\\'),"postcal_cold_member_name");
        const auto manifest=Json(Read(data.filePath(pointer["manifest_relative"].toString())));
        const auto r=manifest["files"].toObject()[name].toObject();
        return ParentFile(data,pointer,QJsonObject{{"data_relative_path",pointer["attempt_relative"].toString()+"/"+name},
            {"encoding","identity"},{"stored_bytes",r["bytes"]},{"raw_bytes",r["bytes"]},
            {"stored_sha256",r["sha256"]},{"raw_sha256",r["sha256"]}});
    }
    void SetUp()override{
        const QDir root(QString::fromUtf8(NMSDK_AXONE_CORPUS_ROOT)),data("E:/Nmsdk-AxoneTimeLearner-Data");
        QJsonObject selected;
        for(const auto& row:PostcalColdPlan()["cases"].toArray())if(row.toObject()["model_id"]==QString::fromStdString(GetParam()))selected=row.toObject();
        Need(!selected.isEmpty(),"postcal_cold_selected_case");
        stateRaw=RobustnessDeclared(root,selected["state_record"].toObject());state=Json(stateRaw);
        NmsdkTests::AxoneRetainedPostCalImport::State(state);
        Need(state["model_id"]==QString::fromStdString(GetParam()),"postcal_cold_selected_state");
        const auto nativeRecord=PointerRecord(data,state["original_native_pointer"].toObject());
        const auto native=Json(AbsoluteRecord(state["original_native_pointer"].toObject()));
        NmsdkTests::AxoneRetainedPostCalImport::OriginalStatus(native["status"].toObject(),unsigned(state["ordinal"].toInt()));
        // ParentFile verifies the pinned manifest and the exact stored/raw bytes.
        const auto numeric=ParentPointer(data,PointerRecord(data,state["existing_numeric_pointer"].toObject()),false);
        const auto partialRaw=PlainParentResult(data,numeric);
        const auto partialRecord=state["existing_numeric_result"].toObject();
        Need(partialRaw.size()==partialRecord["bytes"].toInt() && Sha(partialRaw)==partialRecord["sha256"].toString() &&
            QDir::fromNativeSeparators(partialRecord["path"].toString())==data.filePath(numeric["attempt_relative"].toString()+"/result.json"),
            "postcal_cold_same_partial_result");
        const auto jobRecord=state["original_native_job_record"].toObject();
        const auto jobRaw=Member(data,native,"native-gate/process/result.json");
        Need(jobRaw.size()==jobRecord["bytes"].toInt() && Sha(jobRaw)==jobRecord["sha256"].toString() &&
            QDir::fromNativeSeparators(jobRecord["path"].toString())==data.filePath(native["attempt_relative"].toString()+"/native-gate/process/result.json"),
            "postcal_cold_same_original_job");
        const auto folder="native-gate/native/AxoneMainEvaluation/"+state["model_id"].toString();
        const auto study=Json(Member(data,native,folder+"/study.json"));
        auto document=[&](const QString& name){QJsonObject ref;unsigned found=0;
            for(const auto& item:study["artifacts"].toArray()){const auto r=item.toObject();
                if(r["path"]==name || r["path"]==name+".zlib"){ref=r;++found;}}
            Need(found==1,"postcal_cold_unique_artifact");
            ref["data_relative_path"]=native["attempt_relative"].toString()+"/"+folder+"/"+ref["path"].toString();
            ref.remove("path");return Json(ParentFile(data,native,ref));};
        const auto artifacts=state["artifacts"].toObject();
        originalArchiveRaw=ParentFile(data,native,artifacts["evaluation-archive.json"].toObject());
        evaluationArchive=Json(originalArchiveRaw);locked=Json(ParentFile(data,native,artifacts["pre-test-lock.json"].toObject()));
        const auto corpus=Json(ParentFile(data,native,artifacts["corpus.json"].toObject())),
            calibration=Json(ParentFile(data,native,artifacts["calibration.json"].toObject()));
        const auto audit=state["audit_reference"].toObject();
        capsule={{"state",state},{"native_status",native["status"]},{"original_job",Json(jobRaw)},{"partial",Json(partialRaw)},
            {"condition",document("condition.json")},{"corpus",corpus},{"study",study},{"lock",locked},
            {"archive",evaluationArchive},{"calibration",calibration},
            {"audit_owner",Json(AbsoluteRecord(audit["owner"].toObject()))},{"audit_proof",Json(AbsoluteRecord(audit["proof"].toObject()))}};
        NmsdkTests::AxoneRetainedPostCalImport::Semantic(capsule);
        Need(native["manifest"].toObject()["sha256"]==nativeRecord["manifest_sha256"],"postcal_cold_original_manifest");
        // All metadata checks above precede creating a neural model.
        AxoneCanonicalStudy::SetUp();
    }
    QJsonObject ResetReadout(){
        auto matrix=[](const auto& m){Need(m.GetSize()<=64,"postcal_cold_reset_readout_budget");QJsonArray rows;
            for(int r=0;r<m.GetRows();++r){QJsonArray row;for(int c=0;c<m.GetCols();++c){
                Need(std::isfinite(m(r,c)),"postcal_cold_finite_reset_output");row.append(m(r,c));}rows.append(row);}return rows;};
        Need(std::isfinite(zone->Potential.GetData()),"postcal_cold_finite_reset_potential");
        return QJsonObject{{"source_output",matrix(source->Output.GetData())},{"lt_output",matrix(zone->Output.GetData())},
            {"neuron_output",matrix(b.receiver->Output.GetData())},{"lt_potential",zone->Potential.GetData()},
            {"time",env->GetTime().GetDoubleTime()},{"dataset_iteration",int(b.dataset->Iteration.GetData())}};
    }
    void Run(){
        NmsdkTests::AxoneStudyArtifacts files("AxoneRetainedPostCalColdImport/"+GetParam());
        QJsonObject report{{"kind","axone_retained_postcal_cold_import_observation"},{"schema_version",1},{"id",state["model_id"]},
            {"complete",false},{"engineering_only",true},{"primary_scientific_replicates",0},{"training_performed",false},
            {"calibration_performed",false},{"model_calculate_calls",0},{"full_P7_accepted",false},
            {"original_p6_native_execution_verified",false},{"original_p6_complete_test_attested",false},
            {"original_runtime_uncertainty_preserved",true},{"potential_units","arbitrary_model_units"}};
        try{
            files.Write("parent-state.json",stateRaw,false);files.Write("parent-evaluation-archive.json",originalArchiveRaw);
            files.Json("parent-pre-test-lock.json",locked);files.Json("original-native-status.json",capsule["native_status"].toObject());
            ColdImport(evaluationArchive);
            Need(model->IsInit() && model->IsReady() && model->GetNumComponents()==3 &&
                source->GetCompClassName()=="NPulseGeneratorTransit" && b.dataset->GetCompClassName()=="NDatasetMatrix" &&
                InspectAxoneNativeModel(b)==locked["identity"].toObject() && zone->Threshold.GetData()==locked["threshold"].toDouble() &&
                env->GetTime().GetDoubleTime()==0.,"postcal_cold_actual_restored_owner");
            const auto before=ResetReadout();const auto marker=model->OperationFailureSequence();model->Reset();
            Need(!model->HasOperationFailureSince(marker) && ResetReadout()==before &&
                InspectAxoneNativeModel(b)==locked["identity"].toObject(),"postcal_cold_reset_idempotence");
            const auto exported=NmsdkTools::ExportAxoneNetworkArchive(b,evaluationArchive["lineage"].toObject());
            Need(exported["physical_identity"]==evaluationArchive["physical_identity"] &&
                exported["graph"].toObject()["identity"]==evaluationArchive["graph"].toObject()["identity"] &&
                exported["training_attested"]==QJsonValue(false) && exported["dynamic_checkpoint"]==QJsonValue(false),
                "postcal_cold_reexport_changed_persistent_state");
            files.Json("reexported-archive.json",exported);files.Json("reset-readout.json",before);
            report["actual_cold_import_verified"]=true;report["reset_idempotent"]=true;report["persistent_identity_equal"]=true;
            report["classifier_accepted_before_test"]=false;report["complete"]=true;report["scientific_verdict"]=QJsonValue();
            files.Finish(report);
        }catch(const std::exception& e){report["failure"]=QString::fromUtf8(e.what());files.Finish(report);throw;}
    }
};
TEST_P(AxoneRetainedPostCalColdImport,RestoresExactPersistentGraphIntoResetDynamics){Run();}
INSTANTIATE_TEST_SUITE_P(P7PostcalCold,AxoneRetainedPostCalColdImport,::testing::ValuesIn(PostcalColdIds()),
    [](const ::testing::TestParamInfo<std::string>& info){return info.param;});
GTEST_ALLOW_UNINSTANTIATED_PARAMETERIZED_TEST(AxoneRetainedPostCalColdImport);
}

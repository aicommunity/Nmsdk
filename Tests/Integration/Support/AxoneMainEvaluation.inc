// Included after the existing canonical recorder and its main AX ID inventory.
// All evaluation networks originate in real, independently audited Train files.
#include "AxoneMainEvaluationPlan.h"
#include "AxoneMainRecoveredEvaluation.h"
namespace {
struct MainEvaluationExample {QJsonObject config,input,corpus;};
MainEvaluationExample MainEvaluationSource(const std::string& id,bool prototype=false){
    const QDir root(QString::fromUtf8(NMSDK_AXONE_CORPUS_ROOT));
    const auto selector=Json(Read(root.filePath(MainBase+"/P6/main-axone-evaluation-index.json")));
    MainEvaluationExample e;
    if(prototype)e.config=Json(Read(root.filePath(MainBase+"/P6/main-axone-evaluation-source-v1/"+QString::fromStdString(id)+".json")));
    else e.config=MainDeclared(root,selector["configurations"].toObject()[QString::fromStdString(id)].toObject(),MainBase+"/P6/main-axone-evaluation-");
    e.input=MainDeclared(root,e.config["source_condition_record"].toObject(),MainBase+"/P4/main-matrix-inputs-v1/");
    e.corpus=MainDeclared(root,e.config["corpus_record"].toObject(),MainBase+"/P6/main-inputs-v1/");return e;
}
MainEvaluationExample MainEvaluationDomainFixture(){
    auto e=MainEvaluationSource("axone_span25_c25pf_ns_canonical_b128",true);
    e.config["kind"]="axone_main_evaluation_configuration";e.config["runtime_execution_allowed"]=true;
    e.config["training_binding"]=QJsonObject{{"analysis_complete",true},{"case_id",e.config["id"]},
        {"training_complete",false},{"source_input_fingerprint_sha256",e.input["input_fingerprint_sha256"]}};return e;
}
TEST(P6MainPlan,RejectsUnboundSource){const auto e=MainEvaluationSource("axone_span25_c25pf_ns_canonical_b128",true);
    EXPECT_THROW(NmsdkTests::ValidateAxoneMainEvaluationPlan(e.config,e.input,e.corpus),std::runtime_error);}
TEST(P6MainPlan,AdmitsAuditedNegativeDomain){const auto e=MainEvaluationDomainFixture();
    EXPECT_NO_THROW(NmsdkTests::ValidateAxoneMainEvaluationPlan(e.config,e.input,e.corpus));}
TEST(P6MainPlan,RejectsChangedCalSize){auto e=MainEvaluationDomainFixture();auto rows=e.corpus["calibration_foils"].toArray();rows.removeLast();e.corpus["calibration_foils"]=rows;
    EXPECT_THROW(NmsdkTests::ValidateAxoneMainEvaluationPlan(e.config,e.input,e.corpus),std::runtime_error);}
TEST(P6MainPlan,RejectsTestSelection){auto e=MainEvaluationDomainFixture();e.config["test_used_for_selection"]=true;
    EXPECT_THROW(NmsdkTests::ValidateAxoneMainEvaluationPlan(e.config,e.input,e.corpus),std::runtime_error);}
TEST(P6MainPlan,RejectsChangedFingerprint){auto e=MainEvaluationDomainFixture();e.config["source_input_fingerprint_sha256"]=QString(64,'0');
    EXPECT_THROW(NmsdkTests::ValidateAxoneMainEvaluationPlan(e.config,e.input,e.corpus),std::runtime_error);}
TEST(P6MainPlan,RejectsMissingTrainingAudit){auto e=MainEvaluationDomainFixture();auto b=e.config["training_binding"].toObject();b["analysis_complete"]=false;e.config["training_binding"]=b;
    EXPECT_THROW(NmsdkTests::ValidateAxoneMainEvaluationPlan(e.config,e.input,e.corpus),std::runtime_error);}
// Shape confirmed against accepted analysis manifest d217ae21... on .15.
// This is a status-schema fixture; it creates no native artifact or model.
QJsonObject StandardAnalysisStatusFixture(){return QJsonObject{{"role","analysis"},{"analysis_complete",true},
    {"process_closure","not_captured_for_auxiliary_analysis_process"},{"scientific_verdict",QJsonValue()}};}
TEST(P6MainPlan,AdmitsStandardAnalysisStatus){const auto s=StandardAnalysisStatusFixture();
    EXPECT_NO_THROW(NmsdkTests::ValidateAxoneMainEvaluationPointerStatus(s,false));}
TEST(P6MainPlan,RejectsAnalysisStatusForNative){const auto s=StandardAnalysisStatusFixture();
    EXPECT_THROW(NmsdkTests::ValidateAxoneMainEvaluationPointerStatus(s,true),std::runtime_error);}
TEST(P6MainPlan,RejectsIncompleteAnalysisStatus){auto s=StandardAnalysisStatusFixture();s["analysis_complete"]=false;
    EXPECT_THROW(NmsdkTests::ValidateAxoneMainEvaluationPointerStatus(s,false),std::runtime_error);}

QJsonObject RecoveredEvaluationFixture(){
    const QDir root(QString::fromUtf8(NMSDK_AXONE_CORPUS_ROOT));
    const auto value=Json(Read(root.filePath(MainBase+"/P6/recovered-parent-fixture-v1.json")));
    Need(value["kind"]==QJsonValue("axone_recovered_evaluation_parent_fixture") &&
        value["models_executed"]==QJsonValue(false) && value["scientific_execution_authorized"]==QJsonValue(false),
        "main_eval_actual_metadata_fixture_required");return value;
}
void CheckRecoveredEvaluationFixture(const QJsonObject& f){
    NmsdkTests::ValidateAxoneMainRecoveredParent(f["binding"].toObject(),f["native"].toObject(),f["analysis"].toObject(),
        f["checked"].toObject(),f["original_native"].toObject(),f["readback_pointer"].toObject(),
        f["readback"].toObject(),f["archive"].toObject());
}
TEST(P6MainPlan,AdmitsRecoveredParent){EXPECT_NO_THROW(CheckRecoveredEvaluationFixture(RecoveredEvaluationFixture()));}
TEST(P6MainPlan,RejectsPromotedRecoveredTrainNative){auto f=RecoveredEvaluationFixture();
    auto n=f["original_native"].toObject(),s=n["status"].toObject();s["native_checks_passed"]=true;n["status"]=s;f["original_native"]=n;
    EXPECT_THROW(CheckRecoveredEvaluationFixture(f),std::runtime_error);}
TEST(P6MainPlan,RecoveredLineageUsesOriginalTraining){const auto f=RecoveredEvaluationFixture(),b=f["binding"].toObject();
    const auto parents=NmsdkTests::AxoneMainTrainingLineageParents(b),e=b["recovery_evidence"].toObject();
    EXPECT_EQ(parents["native"],e["original_native_pointer"].toObject()["manifest_sha256"]);
    EXPECT_EQ(parents["analysis"],e["original_readback_pointer"].toObject()["manifest_sha256"]);
    EXPECT_NE(parents["native"],b["native_pointer"].toObject()["manifest_sha256"]);}
TEST(P6MainPlan,RejectsChangedRecoveredTrainingOutcome){auto f=RecoveredEvaluationFixture(),b=f["binding"].toObject();
    b["training_complete"]=false;f["binding"]=b;EXPECT_THROW(CheckRecoveredEvaluationFixture(f),std::runtime_error);}
TEST(P6MainPlan,RejectsChangedRecoveredArchive){auto f=RecoveredEvaluationFixture(),a=f["archive"].toObject();
    a["sha256"]=QString(64,'0');f["archive"]=a;EXPECT_THROW(CheckRecoveredEvaluationFixture(f),std::runtime_error);}
TEST(P6MainPlan,RejectsUnknownParentProvenance){auto b=RecoveredEvaluationFixture()["binding"].toObject();b["provenance_kind"]="pretend_recovery";
    EXPECT_THROW(NmsdkTests::AxoneMainRecoveredParent(b),std::runtime_error);}
TEST(P6MainPlan,RejectsChangedRecoveryManifest){auto f=RecoveredEvaluationFixture(),n=f["native"].toObject(),m=n["manifest"].toObject();
    m["sha256"]=QString(64,'0');n["manifest"]=m;f["native"]=n;EXPECT_THROW(CheckRecoveredEvaluationFixture(f),std::runtime_error);}
TEST(P6MainPlan,RejectsNewTrainingRecovery){auto f=RecoveredEvaluationFixture(),b=f["binding"].toObject(),e=b["recovery_evidence"].toObject();
    e["new_training"]=true;b["recovery_evidence"]=e;f["binding"]=b;EXPECT_THROW(CheckRecoveredEvaluationFixture(f),std::runtime_error);}

std::vector<QJsonObject> RetainedEvaluationFixtures(){
    const QDir root(QString::fromUtf8(NMSDK_AXONE_CORPUS_ROOT));std::vector<QJsonObject> result;
    for(const auto seed:{"04","05"}){
        const auto f=Json(Read(root.filePath(MainBase+"/P6/retained-parent-fixtures-v1/s"+seed+".json")));
        Need(f["kind"]==QJsonValue("axone_retained_training_parent_fixture") && f["models_executed"]==QJsonValue(false) &&
            f["scientific_execution_authorized"]==QJsonValue(false),"main_eval_actual_retained_metadata_required");result.push_back(f);
    }return result;
}
void CheckRetainedEvaluationFixture(const QJsonObject& f){
    NmsdkTests::ValidateAxoneMainRetainedParent(f["binding"].toObject(),f["native"].toObject(),f["analysis"].toObject(),
        f["checked"].toObject(),f["archive"].toObject());
}
TEST(P6MainPlan,AdmitsBothRetainedParents){for(const auto& f:RetainedEvaluationFixtures())EXPECT_NO_THROW(CheckRetainedEvaluationFixture(f));}
TEST(P6MainPlan,RejectsPromotedRetainedNative){for(auto f:RetainedEvaluationFixtures()){
    auto n=f["native"].toObject(),s=n["status"].toObject();s["native_checks_passed"]=true;n["status"]=s;f["native"]=n;
    EXPECT_THROW(CheckRetainedEvaluationFixture(f),std::runtime_error);}}
TEST(P6MainPlan,RejectsRetainedCaptureClaim){for(auto f:RetainedEvaluationFixtures()){
    auto b=f["binding"].toObject();b["training_native_execution_verified"]=true;f["binding"]=b;
    EXPECT_THROW(CheckRetainedEvaluationFixture(f),std::runtime_error);}}
TEST(P6MainPlan,RejectsChangedRetainedArchive){for(auto f:RetainedEvaluationFixtures()){
    auto a=f["archive"].toObject();a["sha256"]=QString(64,'0');f["archive"]=a;
    EXPECT_THROW(CheckRetainedEvaluationFixture(f),std::runtime_error);}}
TEST(P6MainPlan,RejectsNewTrainingRetained){for(auto f:RetainedEvaluationFixtures()){
    auto b=f["binding"].toObject(),e=b["retained_evidence"].toObject();e["new_training"]=true;b["retained_evidence"]=e;f["binding"]=b;
    EXPECT_THROW(CheckRetainedEvaluationFixture(f),std::runtime_error);}}
TEST(P6MainPlan,RejectsUnknownRetainedCase){for(auto f:RetainedEvaluationFixtures()){
    auto b=f["binding"].toObject();b["case_id"]="another_case";f["binding"]=b;
    EXPECT_THROW(CheckRetainedEvaluationFixture(f),std::runtime_error);}}
TEST(P6MainPlan,RejectsChangedRetainedReadback){for(auto f:RetainedEvaluationFixtures()){
    auto c=f["checked"].toObject(),i=c["input_bundle"].toObject();i["original_inner_after_present"]=true;c["input_bundle"]=i;f["checked"]=c;
    EXPECT_THROW(CheckRetainedEvaluationFixture(f),std::runtime_error);}}
TEST(P6MainPlan,RetainedLineageUsesOriginalFailedTraining){for(const auto& f:RetainedEvaluationFixtures()){
    const auto b=f["binding"].toObject(),parents=NmsdkTests::AxoneMainTrainingLineageParents(b);
    EXPECT_EQ(parents["native"],b["native_pointer"].toObject()["manifest_sha256"]);
    EXPECT_EQ(parents["analysis"],b["analysis_pointer"].toObject()["manifest_sha256"]);
    EXPECT_FALSE(NmsdkTests::AxoneMainRecoveredParent(b));}}

class AxoneMainEvaluation:public AxoneLocalM4Evaluation {
protected:
    unsigned actualSourcePresentations=0,completeSampleWindows=0;
    bool currentWindowSawSource=false,currentWindowOpen=false;
    AxoneRecognitionCapture::Sink Sink(){
        const auto base=AxoneCanonicalStudy::Sink();
        return [this,base](const AxoneNativeSample& sample,const NativeRecognitionTrialSample& decision){
            if(sample.tick==0){currentWindowSawSource=false;currentWindowOpen=true;}
            if(sample.source>.5 && !currentWindowSawSource){currentWindowSawSource=true;++actualSourcePresentations;
                Need(actualSourcePresentations<=317,"main_eval_actual_presentation_budget_exceeded");}
            base(sample,decision);
            if(sample.tick==EndTick){++completeSampleWindows;currentWindowOpen=false;}
        };
    }
    QJsonObject StoredPointer(const QDir& data,const QJsonObject& record){
        const auto relative=record["archive_relative"].toString();
        Need(relative.startsWith("Seals/") && relative.endsWith("/pointer.archive.json") && !relative.contains("..") &&
            !relative.contains('\\') && QDir::cleanPath(relative)==relative,"main_eval_parent_pointer_path");
        const auto raw=Read(data.filePath(relative));const auto value=Json(raw);
        Need(NmsdkTests::MainPlanSha256(record["sha256"].toString()) && Sha(raw)==record["sha256"].toString() &&
            value["manifest"].toObject()["sha256"]==record["manifest_sha256"] &&
            value["archive_id"]==QJsonValue("7d37d9df-beda-4bdd-9cc2-7068e364f154") && value["volume_serial"]==QJsonValue("CC129017"),
            "main_eval_parent_pointer_changed");
        return value;
    }
    QJsonObject ClosedPointer(const QDir& data,const QJsonObject& record,bool native){
        const auto value=StoredPointer(data,record);
        NmsdkTests::ValidateAxoneMainEvaluationPointerStatus(value["status"].toObject(),native);return value;
    }
    QByteArray StoredAnalysis(const QDir& data,const QJsonObject& record){
        const auto relative=record["data_relative_path"].toString();
        Need(relative.startsWith("Experiments/") && !relative.contains("..") && !relative.contains('\\') &&
            QDir::cleanPath(relative)==relative,"main_eval_training_analysis_path");
        const auto raw=Read(data.filePath(relative));
        Need(Sha(raw)==record["sha256"].toString() && raw.size()==record["bytes"].toInt(),"main_eval_training_analysis_bytes");return raw;
    }
};
TEST_P(AxoneMainEvaluation,ImportsCalibratesAndEvaluatesDeclaredOutcome){
    NmsdkTests::AxoneStudyArtifacts files("AxoneMainEvaluation/"+GetParam());
    QJsonObject summary{{"kind","axone_main_evaluation_observation"},{"schema_version",1},{"id",QString::fromStdString(GetParam())},
        {"complete",false},{"classification_evaluated",false},{"training_attestation_transferred",false}};
    QJsonArray index;
    try{
        Need(std::getenv("COMPUTERNAME") && std::string(std::getenv("COMPUTERNAME"))=="AQUA3060","main_eval_server15_required");
        const QDir root(QString::fromUtf8(NMSDK_AXONE_CORPUS_ROOT));const auto example=MainEvaluationSource(GetParam());
        const auto condition=example.config,corpus=example.corpus,input=example.input;
        NmsdkTests::ValidateAxoneMainEvaluationPlan(condition,input,corpus);const QDir data(condition["data_root"].toString());
        const auto entry=condition["training_binding"].toObject();
        const bool recoveredParent=NmsdkTests::AxoneMainRecoveredParent(entry),retainedParent=NmsdkTests::AxoneMainRetainedParent(entry);
        const auto native=retainedParent?StoredPointer(data,entry["native_pointer"].toObject()):ClosedPointer(data,entry["native_pointer"].toObject(),true);
        const auto analysis=ClosedPointer(data,entry["analysis_pointer"].toObject(),false);
        const QJsonObject inputs{{"native_manifest_sha256",native["manifest"].toObject()["sha256"]},
            {"analysis_manifest_sha256",analysis["manifest"].toObject()["sha256"]}};
        const auto execution=condition["execution_limits"].toObject();
        Need(execution["maximum_wall_seconds"].toDouble()>0. && execution["maximum_memory_bytes"].toDouble()>0. &&
            execution["maximum_primary_bytes"].toDouble()>0.,"main_eval_resource_limits_required");
        const auto archiveRaw=ParentPayload(data,entry["archive"].toObject());
        const auto trainingRaw=ParentPayload(data,entry["training_report"].toObject());const auto training=Json(trainingRaw);
        Need(training["run_id"]==QString::fromStdString(GetParam()) && training["training_complete"]==entry["training_complete"] &&
            training["state"]==entry["training_state"] && training["actual_presentations"]==entry["training_presentations"],"main_eval_training_claim_changed");
        const auto archive=Json(archiveRaw);const auto lineageSource=archive["lineage"].toObject();
        Need(archive["kind"]==QJsonValue("axone_network_archive") && archive["training_attested"]==QJsonValue(false) &&
            archive["dynamic_checkpoint"]==QJsonValue(false) && lineageSource["training_report_sha256"]==Sha(trainingRaw) &&
            lineageSource["source_input_fingerprint_sha256"]==input["input_fingerprint_sha256"],"main_eval_wrong_frozen_training_graph");
        const auto analysisRaw=StoredAnalysis(data,entry["training_analysis"].toObject());const auto checked=Json(analysisRaw);
        if(recoveredParent){
            const auto evidence=entry["recovery_evidence"].toObject();
            const auto original=StoredPointer(data,evidence["original_native_pointer"].toObject());
            const auto readback=ClosedPointer(data,evidence["original_readback_pointer"].toObject(),false);
            const auto readbackRaw=StoredAnalysis(data,evidence["original_readback_result"].toObject());
            NmsdkTests::ValidateAxoneMainRecoveredParent(entry,native,analysis,checked,original,readback,Json(readbackRaw),archive);
        }else if(retainedParent)NmsdkTests::ValidateAxoneMainRetainedParent(entry,native,analysis,checked,archive);
        else Need(checked["kind"]==QJsonValue("axone_main_training_analysis") && checked["analysis_complete"]==QJsonValue(true) &&
            checked["native_execution_verified"]==QJsonValue(true) && checked["case_id"]==QString::fromStdString(GetParam()) &&
            checked["input_manifest_sha256"]==inputs["native_manifest_sha256"] &&
            checked["training"].toObject()["exact"]==entry["training_complete"] &&
            checked["training"].toObject()["state"]==entry["training_state"] &&
            checked["training"].toObject()["presentations"]==entry["training_presentations"] &&
            checked["archive"].toObject()["sha256"]==archive["sha256"],"main_eval_wrong_independent_training_analysis");
        const auto trainingParents=NmsdkTests::AxoneMainTrainingLineageParents(entry);
        summary["training_parent_provenance"]=retainedParent?"retained_training_payload_v1":(recoveredParent?"physical_reconstruction_v1":"direct_training_v1");
        summary["source_training_native_execution_verified"]=!retainedParent;
        summary["diagnostic_due_to_parent_capture"]=retainedParent;
        summary["original_training_native_manifest_sha256"]=trainingParents["native"];
        summary["original_training_analysis_manifest_sha256"]=trainingParents["analysis"];
        files.Write("source-training-analysis.json",analysisRaw);
        files.Json("condition.json",condition,false);files.Json("input-condition.json",input,false);files.Json("corpus.json",corpus);
        files.Json("training-inputs.json",entry);files.Write("source-archive.json",archiveRaw);files.Write("source-training.json",trainingRaw);
        ColdImport(archive);const NmsdkTests::AxoneJsonIdentitySnapshot imported(InspectAxoneNativeModel(b));
        files.Json("imported-identity.json",imported.identity);
        const auto& sourceTree=imported.treeHash;const auto& sourceReceiver=imported.receiverHash;
        Need(sourceTree==archive["physical_identity"].toObject()["tree_sha256"] &&
            sourceReceiver==archive["physical_identity"].toObject()["receiver_sha256"] && zone->Threshold.GetData()==1.,"main_eval_import_changed_graph");
        const auto target=corpus["target"].toObject();const auto patternHash=NmsdkTools::CanonicalModelDataSha256(Numbers(Isi(target))).toStdString();
        const auto lineage=NmsdkTests::AxoneEvaluationLineage(QString::fromStdString(GetParam()),Sha(trainingRaw),
            trainingParents.value("native"),trainingParents.value("analysis"));
        // Shared evaluation sequence is copied from the admitted P5/P6 recorder:
        // Cal only, immutable pre-Test lock, all Test/history rows, cold replay.
        QJsonArray calibrationRows;calibrationRows.append(target);for(const auto& value:corpus["calibration_foils"].toArray())calibrationRows.append(value);
        Need(calibrationRows.size()==17,"main_eval_calibration_inventory");bool confirmed=false;unsigned calCount=0;
        {
            AxoneThresholdCalibrationConfig c;c.runId=GetParam()+"/cal";c.trainingPatternHash=patternHash;c.maximumPresentations=51;
            c.retainFullJournal=false;
            c.minimumThreshold=1e-9;c.maximumThreshold=1.;c.window.anchor=CalibrationAnchor::LastStimulus;c.window.beginOffset=0.;
            c.window.endOffset.reset();c.window.rejectTargetOutsideWindow=true;c.onSample=Sink();
            for(const auto& row:calibrationRows)c.trials.push_back(Request(row.toObject(),GetParam()+"/cal-template",row.toObject()["id"].toString().toStdString()));
            AxoneThresholdCalibration calibration(b,c);std::vector<QString> hashes;
            while(const auto next=calibration.Next()){
                Need(calCount<51,"main_eval_calibration_limit");QJsonObject row;unsigned found=0;
                for(const auto& value:calibrationRows)if(value.toObject()["id"].toString().toStdString()==next->request.sampleId){row=value.toObject();++found;}
                Need(found==1,"main_eval_calibration_sample_mismatch");Prepare(next->request);calibration.Begin();Calculate([&]{return calibration.Observe();});
                auto result=calibration.Finish();hashes.push_back(NmsdkTools::CanonicalModelDataSha256(NativeRecognitionTrialJson(result.observation)));
                index.append(Record(files,"cal"+std::to_string(calCount++),next->purpose,row,result));
            }
            Prepare(Request(target,GetParam()+"/cal-restore","target"));auto report=calibration.Report();const auto journal=report["journal"].toArray();
            Need(journal.size()==int(hashes.size()),"main_eval_calibration_journal_count");QJsonArray references;
            for(int i=0;i<journal.size();++i){const auto e=journal[i].toObject();
                Need(e["observation_sha256"]==hashes[i] && !e.contains("observation") && e["threshold"]==index[i].toObject()["threshold"],"main_eval_sampling_threshold_or_observation_changed");
                references.append(QJsonObject{{"id","cal"+QString::number(i)},{"purpose",e["purpose"]},{"threshold",e["threshold"]},{"observation_sha256",hashes[i]}});}
            report.remove("journal");report["external_observation_index"]=references;report["full_journal_retained_in_primary_window_files"]=true;
            files.Json("calibration.json",report);confirmed=calibration.Confirmed();summary["calibration_state"]=report["state"];
            if(confirmed)Need(calibration.ExportReady(),"main_eval_calibrated_boundary_not_ready");
        }
        const auto evaluationArchive=NmsdkTools::ExportAxoneNetworkArchive(b,lineage);files.Json("evaluation-archive.json",evaluationArchive);ColdImport(evaluationArchive);
        const auto frozen=InspectAxoneNativeModel(b);const double threshold=zone->Threshold.GetData();
        Need(frozen["tree_sha256"]==sourceTree,"main_eval_calibration_changed_axon");
        const bool trainingComplete=entry["training_complete"].toBool(),accepted=trainingComplete && !retainedParent && confirmed;
        files.Json("pre-test-lock.json",QJsonObject{{"identity",frozen},{"threshold",threshold},{"training_complete",trainingComplete},
            {"training_native_execution_verified",!retainedParent},
            {"calibration_complete",confirmed},{"classifier_accepted_before_test",accepted},{"diagnostic_evaluation",!accepted},
            {"parent_native_manifest_sha256",inputs["native_manifest_sha256"]},{"parent_analysis_manifest_sha256",inputs["analysis_manifest_sha256"]}});
        QByteArray firstTarget;QJsonArray testRows;testRows.append(target);for(const auto& row:corpus["independent_test_foils"].toArray())testRows.append(row);
        Need(testRows.size()==257,"main_eval_test_inventory");
        auto evaluate=[&](const QJsonObject& row,const std::string& name,const std::string& phase){
            const auto q=Request(row,GetParam()+"/"+phase,name);Prepare(q);AxoneRecognitionCapture capture;capture.Begin(b,q,Sink());Calculate([&]{return capture.Observe();});
            const auto result=capture.Finish();index.append(Record(files,name,phase,row,result));const auto current=InspectAxoneNativeModel(b);
            Need(current["tree_sha256"]==frozen["tree_sha256"] && current["receiver_sha256"]==frozen["receiver_sha256"] &&
                zone->Threshold.GetData()==threshold,"main_eval_test_adapted_model");return QByteArray::fromStdString(csv.str());};
        for(int i=0;i<testRows.size();++i){const auto raw=evaluate(testRows[i].toObject(),"test"+std::to_string(i),"independent_Test");if(i==0)firstTarget=raw;}
        const auto historical=corpus["historical_matrix"].toArray();Need(historical.size()==8,"main_eval_historical_inventory");
        for(int i=0;i<historical.size();++i)evaluate(historical[i].toObject(),"historical"+std::to_string(i),"historical_matrix");
        ColdImport(evaluationArchive);const auto replay=evaluate(target,"target-replay","cold_target_replay");Need(firstTarget==replay,"main_eval_cold_target_not_bit_equal");
        summary["complete"]=true;summary["classification_evaluated"]=true;summary["source_training_complete"]=trainingComplete;
        summary["source_training_state"]=entry["training_state"];summary["method"]=condition["method"];summary["role"]=condition["role"];
        summary["classifier_accepted_before_test"]=accepted;summary["diagnostic_evaluation"]=!accepted;summary["calibration_complete"]=confirmed;
        summary["calibration_presentations"]=int(calCount);summary["evaluation_threshold"]=threshold;summary["index"]=index;
        summary["independent_test_windows"]=257;summary["historical_windows"]=8;summary["cold_target_replay_all_samples_equal"]=true;
        summary["parent_native_manifest_sha256"]=inputs["native_manifest_sha256"];summary["parent_analysis_manifest_sha256"]=inputs["analysis_manifest_sha256"];
        Need(actualSourcePresentations==completeSampleWindows && actualSourcePresentations==unsigned(index.size()) &&
            actualSourcePresentations<=317,"main_eval_actual_and_saved_window_counts_disagree");
        summary["actual_source_presentations"]=int(actualSourcePresentations);summary["complete_sample_windows"]=int(completeSampleWindows);
        summary["logger_system_mask"]=double(logger->GetDebugSysEventsMask());summary["logger_debug_enabled"]=logger->GetDebugMode();
        summary["scientific_verdict"]=QJsonValue();files.Finish(summary);
    }catch(const std::exception& error){summary["failure"]=QString::fromUtf8(error.what());summary["index"]=index;
        summary["actual_source_presentations"]=int(actualSourcePresentations);summary["complete_sample_windows"]=int(completeSampleWindows);
        if(currentWindowOpen){summary["interrupted_window_samples"]=int(sampled);summary["interrupted_window_saw_source"]=currentWindowSawSource;
            files.Write("interrupted-window.csv",QByteArray::fromStdString(csv.str()));}
        files.Finish(summary);throw;}
}
INSTANTIATE_TEST_SUITE_P(P6Main,AxoneMainEvaluation,::testing::ValuesIn(MainAxoneIds()),
    [](const ::testing::TestParamInfo<std::string>& info){return info.param;});
}

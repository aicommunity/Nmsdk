#include <gtest/gtest.h>
#include "../Support/ConsoleLikeInit.h"
#include "../Support/AxoneP8ScientificFiles.h"
#include "TimeLearner/AxoneArborEvaluationDecoder.h"
#include "TimeLearner/AxoneArborObservationStore.h"

namespace {
using namespace NmsdkTests::P8Scientific;
QJsonObject BoundCompressed(const char* name,const QJsonObject& reference){
    const auto stored=Read(Input(name),128*1024*1024);Require(stored.size()>=4&&
        reference["encoding"]==QJsonValue("qt-qcompress-zlib-v1")&&reference["stored_bytes"].toDouble()==stored.size()&&
        reference["stored_sha256"].toString()==Sha(stored),"p8_science_frozen_stored_bytes");
    const auto maximum=reference["raw_bytes"].toDouble();Require(maximum>0&&maximum<=128*1024*1024&&
        qFromBigEndian<quint32>(reinterpret_cast<const uchar*>(stored.constData()))==quint32(maximum),"p8_science_frozen_raw_bound");
    const auto raw=qUncompress(stored);Require(raw.size()==maximum&&Sha(raw)==reference["raw_sha256"].toString(),"p8_science_frozen_raw_bytes");
    return ParseStrictNativeJsonBytes(raw,128*1024*1024);
}
class AxoneP8ScientificEvaluation:public ::testing::Test {
protected:
    UEPtr<UEnvironment> environment;UEPtr<UNet> model;AxoneArborBindings arbor;ULongTime originalTime=0;
    void SetUp()override{const auto& core=NmsdkTests::InitEngineForPulseLibTests();environment=core.environment;Require(bool(environment),"p8_science_evaluation_engine");
        originalTime=environment->GetTime().GetTime();environment->DestroyModel();environment->SetUseIndTimeStepFlag(false);}
    void TearDown()override{arbor={};model=0;if(environment){environment->DestroyModel();environment->GetTime().SetTime(originalTime);}}
    void Import(const QJsonObject& archive,const QJsonObject& expected){
        arbor={};model=0;environment->DestroyModel();Require(environment->CreateModel("NModel"),"p8_science_import_fresh_owner");
        model=dynamic_pointer_cast<UNet>(environment->GetModel());Require(bool(model),"p8_science_import_network");model->SetGlobalTimeStep(20000);environment->GetTime().SetTime(0);
        arbor=NmsdkTools::ImportAxoneArborArchive(archive,*model);
        NmsdkTools::VerifyModelIdentity(archive["graph"].toObject()["identity"].toObject(),model.Get());
        Require(Fingerprints(arbor)==expected,"p8_science_import_does_not_match_actual_previous_export");
    }
};
TEST_F(AxoneP8ScientificEvaluation, ImportsFrozenModelAndCapturesDeclaredPhases){
    NmsdkTests::AxoneStudyArtifacts files("P8ScientificEvaluation");DenseWindow dense(files);
    QJsonObject summary{{"kind","axone_p8_post_Cal_evaluation_run"},{"schema_version",1},{"complete",false},
        {"classification_attested",false},{"scientific_P8_complete",false}};
    try{
        const auto manifest=JsonInput("P8_export_manifest"),freeze=JsonInput("P8_external_freeze");
        Require(manifest["kind"]==QJsonValue("axone_p8_actual_post_Cal_export")&&manifest["schema_version"]==QJsonValue(1)&&
            freeze["kind"]==QJsonValue("axone_p8_external_evaluation_freeze")&&freeze["schema_version"]==QJsonValue(1)&&
            manifest["case_id"]==freeze["run_id"]&&NmsdkTools::CanonicalModelDataSha256(manifest)==freeze["export_manifest_sha256"].toString(),"p8_science_actual_export_manifest");
        const auto archive=BoundCompressed("P8_frozen_archive",manifest["archive"].toObject());
        const auto cal=BoundCompressed("P8_calibration_report",manifest["calibration_report"].toObject());
        Require(archive["sha256"]==manifest["archive_sha256"]&&cal["state"]==QJsonValue("Finished")&&
            NmsdkTools::CanonicalModelDataSha256(cal)==freeze["calibration_report_sha256"].toString(),"p8_science_actual_terminal_Cal");
        const auto expected=manifest["fingerprints"].toObject();const auto recipients=freeze["recipients"].toArray(),states=cal["recipients"].toArray(),physical=expected["recipients"].toArray();
        Require(recipients.size()==states.size()&&recipients.size()==physical.size()&&!recipients.isEmpty(),"p8_science_complete_export_roster");
        for(int i=0;i<recipients.size();++i){const auto r=recipients[i].toObject(),p=physical[i].toObject(),c=states[i].toObject();
            Require(r["receiver_id"]==p["receiver_id"]&&r["receiver_id"]==c["receiver_id"]&&r["target_sample_id"]==c["target_sample_id"]&&
                r["model_sha256"]==p["model_sha256"]&&r["threshold"]==p["threshold"]&&r["threshold"]==c["current_threshold"]&&r["calibration_state"]==c["state"],"p8_science_actual_frozen_recipient");}
        QJsonObject expectedFreeze;for(const char* key:{"export_manifest_sha256","calibration_report_sha256","tree_sha256","source_model_sha256","bindings_sha256"})expectedFreeze[key]=freeze[key];
        Require(freeze["tree_sha256"]==expected["tree_sha256"]&&freeze["source_model_sha256"]==expected["source_model_sha256"]&&freeze["bindings_sha256"]==expected["bindings_sha256"],"p8_science_actual_frozen_physics");
        QFile packet(Input("P8_evaluation_phase_packet"));Require(packet.open(QIODevice::ReadOnly)&&packet.size()>0&&packet.size()<=32*1024*1024,"p8_science_evaluation_packet_bound");
        auto next=[&](){const auto raw=packet.readLine(1024*1024+1);Require(!raw.isEmpty()&&raw.size()<=1024*1024&&raw.endsWith('\n'),"p8_science_complete_packet_line");return ParseStrictNativeJsonBytes(raw,1024*1024);};
        const auto header=next();Require(header["kind"]==QJsonValue("axone_p8_scientific_evaluation_phase_packet")&&header["schema_version"]==QJsonValue(1)&&
            header["case_id"]==freeze["run_id"]&&header["source_evaluation_record"]==freeze["source_evaluation_record"],"p8_science_phase_packet_origin");
        const auto requests=unsigned(header["requests"].toInt()),unique=unsigned(header["unique_targets"].toInt());
        Require(unique>=1&&unique<=8&&requests==2+unique,"p8_science_all_evaluation_phases_required");
        files.Json("input-export-manifest.json",manifest,false);files.Json("input-freeze.json",freeze,false);files.Json("phase-packet-header.json",header,false);
        const char* output=std::getenv("TIMELEARNER_EXECUTION_OUTPUT");AxoneArborObservationStore store(QDir(QString::fromLocal8Bit(output)).filePath("P8ScientificEvaluationStore"));
        unsigned windows=0,imports=0;QJsonArray targetRows,calRows,reports;
        for(unsigned n=0;n<requests;++n){const auto row=next();const auto request=row["request"].toObject();
            Require(request["freeze"].toObject()==expectedFreeze&&request["recipients"].toArray()==recipients&&request["run_id"]==freeze["run_id"],"p8_science_request_uses_previous_physical_freeze");
            const auto phase=n==0?"IndependentTest":n==1?"HistoricalReadout":"ColdTargetReplay";
            Require(request["phase"]==QJsonValue(phase)&&request["first_ordinal"]==QJsonValue(n<2?0:int(n-2)),"p8_science_phase_order");
            const auto trials=request["trials"].toArray();if(n==0){targetRows=request["targets"].toArray();calRows=request["calibration_foils"].toArray();
                Require(targetRows.size()==int(unique)&&calRows.size()==16&&trials.size()==int(unique+256)&&request["test_foil_sample_ids"].toArray().size()==256,"p8_science_exact_Test_inventory");}
            else Require(request["targets"].toArray()==targetRows&&request["calibration_foils"].toArray()==calRows&&
                (n==1?trials.size()==8:trials.size()==1&&trials[0]==targetRows[int(n-2)]),"p8_science_historical_and_cold_inventory");
            if(n==0||n>=2){Import(archive,expected);++imports;}
            AxoneArborEvaluationSinks sinks;
            sinks.declareWindow=[&](const std::string& p,unsigned ordinal,const std::vector<AxoneArborRecognitionRecipient>& expectedRequests){
                store.DeclareWindow(p,ordinal,expectedRequests);dense.Open(arbor,p+"_"+std::to_string(ordinal));};
            sinks.onSample=[&](const AxoneArborSample& s,const std::vector<NativeRecognitionTrialSample>&){dense.Sample(s.tick,s.time,s.source);};
            sinks.storeWindow=[&](const std::string& p,unsigned ordinal,const AxoneArborRecognitionResult& result){
                const auto trace=dense.Close();const auto reference=store.StoreWindow(p,ordinal,result);files.Json(p+"_"+std::to_string(ordinal)+".json",QJsonObject{
                    {"phase",QString::fromStdString(p)},{"ordinal",int(ordinal)},{"window_reference",QString::fromStdString(reference)},{"traces",trace},{"capture_complete",result.captureComplete}});return reference;};
            const auto config=DecodeAxoneArborEvaluation(request,std::move(sinks));AxoneArborIndependentEvaluation evaluation(arbor,config);
            while(const auto p=evaluation.Next()){Packet(arbor,p->trial.isi);evaluation.Queue();Reset(arbor,false);evaluation.Begin();const auto marker=model->OperationFailureSequence();
                for(unsigned tick=0;tick<=p->trial.endTick;++tick){model->Calculate();NmsdkTools::RequireNativeOperationsUnchanged(*model,marker);Require(evaluation.Observe(),"p8_science_evaluation_observe");environment->IncreaseModelTimeByStep();}
                evaluation.Finish();++windows;}
            Require(evaluation.Done()&&evaluation.Complete(),"p8_science_complete_evaluation_phase");
            reports.append(files.Json("phase"+std::to_string(n)+".json",evaluation.Report()));
            Reset(arbor,false);
            Require(Fingerprints(arbor)==expected,"p8_science_frozen_images_changed_after_evaluation");
        }
        Require(packet.atEnd()&&windows==264+2*unique&&imports==1+unique,"p8_science_full_evaluation_packet");
        files.Json("observation-store.json",store.Report());summary["complete"]=true;summary["case_id"]=freeze["run_id"];
        summary["windows"]=int(windows);summary["fresh_imports"]=int(imports);summary["phase_reports"]=reports;summary["independent_reading_required"]=true;files.Finish(summary);
    }catch(const std::exception& e){summary["error"]=QString::fromUtf8(e.what());files.Finish(summary);throw;}
}
}

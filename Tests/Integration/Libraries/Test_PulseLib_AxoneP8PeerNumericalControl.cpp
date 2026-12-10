#include <gtest/gtest.h>
#include "../Support/ConsoleLikeInit.h"
#include "../Support/AxoneP8ScientificFiles.h"
#include "TimeLearner/AxoneArborEvaluationDecoder.h"
#include "TimeLearner/AxoneArborObservationStore.h"
#include <QtEndian>

namespace {
using namespace NmsdkTests::P8Scientific;
QJsonObject ControlCompressed(const char* name,const QJsonObject& reference){
    const auto stored=Read(Input(name),128*1024*1024);
    Require(stored.size()>=4&&reference["encoding"]==QJsonValue("qt-qcompress-zlib-v1")&&
        reference["stored_bytes"].toDouble()==stored.size()&&reference["stored_sha256"].toString()==Sha(stored),
        "p8_peer_control_original_stored_bytes");
    const auto maximum=reference["raw_bytes"].toDouble();
    Require(maximum>0&&maximum<=128*1024*1024&&
        qFromBigEndian<quint32>(reinterpret_cast<const uchar*>(stored.constData()))==quint32(maximum),
        "p8_peer_control_original_raw_bound");
    const auto raw=qUncompress(stored);
    Require(raw.size()==maximum&&Sha(raw)==reference["raw_sha256"].toString(),"p8_peer_control_original_raw_bytes");
    return ParseStrictNativeJsonBytes(raw,128*1024*1024);
}
class AxoneP8PeerNumericalControl:public ::testing::Test {
protected:
    UEPtr<UEnvironment> environment;UEPtr<UNet> model;AxoneArborBindings arbor;ULongTime originalTime=0;
    void SetUp()override{
        const auto& core=NmsdkTests::InitEngineForPulseLibTests();environment=core.environment;
        Require(bool(environment),"p8_peer_control_engine");originalTime=environment->GetTime().GetTime();
        environment->DestroyModel();environment->SetUseIndTimeStepFlag(false);
    }
    void TearDown()override{
        arbor={};model=0;
        if(environment){environment->DestroyModel();environment->GetTime().SetTime(originalTime);}
    }
    void Import(const QJsonObject& archive,const QJsonObject& expected){
        Require(environment->CreateModel("NModel"),"p8_peer_control_fresh_owner");
        model=dynamic_pointer_cast<UNet>(environment->GetModel());Require(bool(model),"p8_peer_control_network");
        model->SetGlobalTimeStep(20000);environment->GetTime().SetTime(0);
        arbor=NmsdkTools::ImportAxoneArborArchive(archive,*model);
        NmsdkTools::VerifyModelIdentity(archive["graph"].toObject()["identity"].toObject(),model.Get());
        Require(Fingerprints(arbor)==expected,"p8_peer_control_actual_export_fingerprints");
    }
};

// A platform control consumes the original full packet, but executes exactly
// its first target window. It does not declare the remaining scientific Test
// complete. No new Train, Cal, delay/threshold selection or source routing.
TEST_F(AxoneP8PeerNumericalControl, ImportsAcceptedFrozenModelAndCapturesFirstTargetWithoutTraining){
    NmsdkTests::AxoneStudyArtifacts files("P8PeerNumericalControl");DenseWindow dense(files);
    QJsonObject summary{{"kind","axone_p8_single_window_peer_numerical_control"},{"schema_version",1},{"complete",false},
        {"Train_executed",false},{"Cal_executed",false},{"threshold_selected",false},{"source_packet_rewritten",false},
        {"independent_Test_program_completed",false},{"numerical_equivalence_attested",false},{"scientific_P8_complete",false}};
    try{
        const auto manifest=JsonInput("P8_export_manifest"),freeze=JsonInput("P8_external_freeze");
        Require(manifest["kind"]==QJsonValue("axone_p8_actual_post_Cal_export")&&manifest["schema_version"]==QJsonValue(1)&&
            freeze["kind"]==QJsonValue("axone_p8_external_evaluation_freeze")&&freeze["schema_version"]==QJsonValue(1)&&
            manifest["case_id"]==freeze["run_id"]&&NmsdkTools::CanonicalModelDataSha256(manifest)==freeze["export_manifest_sha256"].toString(),
            "p8_peer_control_original_export_and_freeze");
        const auto archive=ControlCompressed("P8_frozen_archive",manifest["archive"].toObject());
        const auto cal=ControlCompressed("P8_calibration_report",manifest["calibration_report"].toObject());
        Require(archive["sha256"]==manifest["archive_sha256"]&&cal["state"]==QJsonValue("Finished")&&
            NmsdkTools::CanonicalModelDataSha256(cal)==freeze["calibration_report_sha256"].toString(),"p8_peer_control_actual_terminal_Cal");
        const auto expected=manifest["fingerprints"].toObject();const auto recipients=freeze["recipients"].toArray();
        const auto states=cal["recipients"].toArray(),physical=expected["recipients"].toArray();
        Require(recipients.size()==1&&states.size()==1&&physical.size()==1,"p8_peer_control_exact_R01_scope");
        const auto r=recipients[0].toObject(),p=physical[0].toObject(),c=states[0].toObject();
        Require(r["receiver_id"]==p["receiver_id"]&&r["receiver_id"]==c["receiver_id"]&&r["target_sample_id"]==c["target_sample_id"]&&
            r["model_sha256"]==p["model_sha256"]&&r["threshold"]==p["threshold"]&&r["threshold"]==c["current_threshold"]&&
            r["calibration_state"]==c["state"],"p8_peer_control_actual_frozen_recipient");
        QJsonObject expectedFreeze;
        for(const char* key:{"export_manifest_sha256","calibration_report_sha256","tree_sha256","source_model_sha256","bindings_sha256"})expectedFreeze[key]=freeze[key];
        Require(freeze["tree_sha256"]==expected["tree_sha256"]&&freeze["source_model_sha256"]==expected["source_model_sha256"]&&
            freeze["bindings_sha256"]==expected["bindings_sha256"],"p8_peer_control_actual_frozen_physics");
        QFile packet(Input("P8_evaluation_phase_packet"));
        Require(packet.open(QIODevice::ReadOnly)&&packet.size()>0&&packet.size()<=32*1024*1024,"p8_peer_control_original_packet_bound");
        auto next=[&](){const auto raw=packet.readLine(1024*1024+1);
            Require(!raw.isEmpty()&&raw.size()<=1024*1024&&raw.endsWith('\n'),"p8_peer_control_complete_packet_line");
            return ParseStrictNativeJsonBytes(raw,1024*1024);};
        const auto header=next();
        Require(header["kind"]==QJsonValue("axone_p8_scientific_evaluation_phase_packet")&&header["schema_version"]==QJsonValue(1)&&
            header["case_id"]==freeze["run_id"]&&header["source_evaluation_record"]==freeze["source_evaluation_record"]&&
            header["requests"]==QJsonValue(3)&&header["unique_targets"]==QJsonValue(1),"p8_peer_control_original_full_packet_header");
        const auto row=next(),request=row["request"].toObject();
        Require(request["freeze"].toObject()==expectedFreeze&&request["recipients"].toArray()==recipients&&
            request["run_id"]==freeze["run_id"]&&request["phase"]==QJsonValue("IndependentTest")&&request["first_ordinal"]==QJsonValue(0)&&
            request["targets"].toArray().size()==1&&request["calibration_foils"].toArray().size()==16&&
            request["trials"].toArray().size()==257&&request["test_foil_sample_ids"].toArray().size()==256,
            "p8_peer_control_original_unchanged_Test_request");
        files.Json("input-export-manifest.json",manifest,false);files.Json("input-freeze.json",freeze,false);
        files.Json("phase-packet-header.json",header,false);Import(archive,expected);
        const char* output=std::getenv("TIMELEARNER_EXECUTION_OUTPUT");
        AxoneArborObservationStore store(QDir(QString::fromLocal8Bit(output)).filePath("P8PeerNumericalControlStore"));
        AxoneArborEvaluationSinks sinks;
        sinks.declareWindow=[&](const std::string& phase,unsigned ordinal,const std::vector<AxoneArborRecognitionRecipient>& requests){
            store.DeclareWindow(phase,ordinal,requests);dense.Open(arbor,phase+"_"+std::to_string(ordinal));};
        sinks.onSample=[&](const AxoneArborSample& sample,const std::vector<NativeRecognitionTrialSample>&){dense.Sample(sample.tick,sample.time,sample.source);};
        sinks.storeWindow=[&](const std::string& phase,unsigned ordinal,const AxoneArborRecognitionResult& result){
            const auto trace=dense.Close();const auto reference=store.StoreWindow(phase,ordinal,result);
            files.Json(phase+"_"+std::to_string(ordinal)+".json",QJsonObject{{"phase",QString::fromStdString(phase)},
                {"ordinal",int(ordinal)},{"window_reference",QString::fromStdString(reference)},{"traces",trace},{"capture_complete",result.captureComplete}});
            return reference;};
        const auto config=DecodeAxoneArborEvaluation(request,std::move(sinks));
        Require(config.frequency==20000&&config.recipients.size()==1&&config.targets.size()==1,"p8_peer_control_20kHz_R01");
        AxoneArborIndependentEvaluation evaluation(arbor,config);const auto presentation=evaluation.Next();
        Require(bool(presentation)&&presentation->ordinal==0&&presentation->trial.isi.size()==4&&presentation->trial.endTick==30000&&
            presentation->trial.sampleId==config.targets.front().sampleId,"p8_peer_control_exact_first_M4_target");
        Packet(arbor,presentation->trial.isi);evaluation.Queue();Reset(arbor,false);evaluation.Begin();
        const auto marker=model->OperationFailureSequence();
        for(unsigned tick=0;tick<=presentation->trial.endTick;++tick){
            model->Calculate();NmsdkTools::RequireNativeOperationsUnchanged(*model,marker);
            Require(evaluation.Observe(),"p8_peer_control_actual_observe");environment->IncreaseModelTimeByStep();}
        const auto result=evaluation.Finish();
        Require(result.captureComplete&&result.observations.size()==1&&!evaluation.Done()&&!evaluation.Complete(),"p8_peer_control_one_window_not_whole_Test");
        files.Json("phase0-control-report.json",evaluation.Report());Reset(arbor,false);
        Require(Fingerprints(arbor)==expected,"p8_peer_control_frozen_images_unchanged");files.Json("observation-store.json",store.Report());
        summary["complete"]=true;summary["case_id"]=freeze["run_id"];summary["phase"]="IndependentTest";summary["ordinal"]=0;
        summary["captured_windows"]=1;summary["samples"]=30001;summary["dense_scalars"]=450015;summary["frequency_hz"]=20000;
        summary["full_packet_requests"]=3;summary["full_packet_windows"]=266;summary["full_packet_consumed"]=false;
        summary["first_target_sample_id"]=QString::fromStdString(presentation->trial.sampleId);files.Finish(summary);
    }catch(const std::exception& error){summary["error"]=QString::fromUtf8(error.what());files.Finish(summary);throw;}
}
}

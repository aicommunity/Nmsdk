#include "TimeLearnerTransportJob.h"
#include "TimeLearnerJobSupport.h"
#include "TimeLearnerRecognitionRecording.h"
#include "TimeLearnerRecognitionCapture.h"
#include "TimeLearnerRecordingProofContext.h"
#include "NNeuronTimeLearner.h"
#include "NNeuronTimeLearnerBranch.h"
#include "TimeLearner/NativeCalibratedState.h"
#include "TimeLearner/NativeRecognitionObservationValidation.h"
#include "TimeLearner/NativeThresholdCandidate.h"
#include "TimeLearner/NativePhysicalModelData.h"
#include <iostream>
#include <algorithm>
#include <limits>
#include <numeric>
#include <optional>

namespace {
using namespace RDK;
using namespace NMSDK;
using namespace NMSDK::TimeLearner;
using namespace NmsdkWorker;
void Header(const QJsonObject& d,const char* kind,int version=1)
{Require(d["kind"]==QJsonValue(kind) && Number(d["schema_version"])==double(version),"unsupported_transport_job");Require(Signed(d)==d,"job_digest_mismatch");}
struct EvaluationJob {
    std::optional<RDK::Recording::RecordingPolicy> recording;
    QJsonObject recordingEnvelope;
    NativeRecordingInputSpec recordingInput;
    QJsonObject document,source,criterion;
    std::string implementation,ownerClass,runId,coverage;
    std::vector<NativeRecognitionTrialRequest> trials;
    unsigned frequency=0;std::size_t maximumTicks=0;bool diagnostic=false,physicalData=false;NativeRecognitionSpec conversion;
    std::optional<double> diagnosticThreshold;
};
EvaluationJob ReadEvaluation(const QString& path,bool diagnostic=false,bool physicalData=false)
{
    EvaluationJob j;j.diagnostic=diagnostic;j.physicalData=physicalData;
    j.document=ReadRecordingDocument(path,j.recording,j.recordingEnvelope,&j.recordingInput);const auto& d=j.document;
    Require(!j.recordingInput.present || (!diagnostic && !physicalData),"unused_recording_proof_context");
    const bool thresholdCandidate=diagnostic && d["schema_version"]==QJsonValue(2);
    if(physicalData)Keys(d,{"kind","schema_version","owner_class","implementation_id","source_model_data","maximum_model_ticks",
        "run_id","coverage_policy","criterion","trials","sha256"});
    else if(thresholdCandidate)Keys(d,{"kind","schema_version","owner_class","implementation_id","source_stopped","conversion_spec","maximum_model_ticks",
        "run_id","coverage_policy","criterion","trials","sha256","diagnostic_threshold"});
    else if(diagnostic)Keys(d,{"kind","schema_version","owner_class","implementation_id","source_stopped","conversion_spec","maximum_model_ticks",
        "run_id","coverage_policy","criterion","trials","sha256"});
    else Keys(d,{"kind","schema_version","owner_class","implementation_id","source_recognition","maximum_model_ticks",
        "run_id","coverage_policy","criterion","trials","sha256"});
    Header(d,physicalData?"timelearner_native_physical_model_evaluation_job":diagnostic?"timelearner_native_diagnostic_evaluation_job":"timelearner_native_evaluation_job",thresholdCandidate?2:1);
    if(thresholdCandidate)j.diagnosticThreshold=Number(d["diagnostic_threshold"]);
    if(diagnostic)j.conversion=DecodeNativeRecognitionSpec(Object(d["conversion_spec"]));
    j.source=Object(d[physicalData?"source_model_data":diagnostic?"source_stopped":"source_recognition"]);j.implementation=Text(d["implementation_id"]);j.ownerClass=Text(d["owner_class"]);
    j.runId=Text(d["run_id"]);j.coverage=Text(d["coverage_policy"]);
    Require(j.coverage=="per_trial_windows" || j.coverage=="continuous_native_stream","unknown_evaluation_coverage");
    const auto kind=j.source["kind"];
    if(physicalData)Require(kind==QJsonValue("timelearner_physical_model_data") && j.source["data_only"]==QJsonValue(true) &&
        j.source["certificate"].isNull() && j.source["dynamic_checkpoint"]==QJsonValue(false),"physical_evaluation_requires_data_model");
    else if(diagnostic)Require(kind==QJsonValue("timelearner_stopped_state") && j.source["state_kind"]==QJsonValue("diagnostic") &&
        j.source["certificate"].isNull(),"diagnostic_evaluation_requires_stopped_model");
    else Require(kind==QJsonValue("timelearner_recognition_state") || kind==QJsonValue("timelearner_calibrated_recognition_state"),"evaluation_requires_frozen_model_not_candidate");
    const auto context=(diagnostic || physicalData)?QJsonObject{}:(kind==QJsonValue("timelearner_recognition_state")?j.source:Object(Object(j.source["source_candidate"])["source_recognition"]));
    const auto solo=physicalData?j.source:diagnostic?j.source:Object(context["source_solo"]),configuration=Object(solo["configuration"]),model=Object(configuration["model"]);
    const auto inputCount=Array(physicalData?j.source["parameters"]:diagnostic?solo["trained_inputs"]:context["recognition_inputs"]).size();
    Require(model["branch"].isBool(),"invalid_evaluation_topology");
    Require(j.ownerClass==(model["branch"].toBool()?"NNeuronTimeLearnerBranch":"NNeuronTimeLearner"),"evaluation_owner_mismatch");
    j.frequency=unsigned(Count(model["frequency_hz"],1,1000000000));j.maximumTicks=Count(d["maximum_model_ticks"],1,1000000000);
    j.criterion=Object(d["criterion"]);
    Keys(j.criterion,{"id","anchor","begin_offset","end_offset","reject_target_outside_window"});
    Require(j.criterion["id"]==QJsonValue("post_anchor_target_whole_window_foil_v1"),"unknown_evaluation_criterion");
    auto window=j.criterion;window.remove("id");
    const auto specification=DecodeNativeThresholdConfirmationSpec({{"protocol","historical_same_matrix"},
        {"data_partition_id","evaluation-declaration-only"},{"attempt_id",QString::fromStdString(j.runId)},
        {"clock_id","native-single-clock"},{"criterion",window}});
    ValidateCalibrationResponseWindow(specification.window);
    const auto target=Text(Object(solo["protocol"])["pattern_hash"]);std::set<std::string> ids;
    const auto requests=Array(d["trials"]);Require(!requests.isEmpty() && requests.size()<=10000,"invalid_evaluation_trial_count");
    for(const auto& value:requests)
    {
        auto q=DecodeNativeCalibrationRequest(Object(value));
        Require(q.runId==j.runId && ids.insert(q.trialId).second && (q.label=="target" || q.label=="foil") &&
            q.pattern.GetRows()==inputCount,"evaluation_trial_scope_or_shape_changed");
        QJsonArray isi;double span=0.;for(int i=0;i<q.pattern.GetRows();++i){const auto v=q.pattern(i,0);Require(v>=0.,"invalid_evaluation_pattern");span+=v;isi.append(v);}
        Require(q.patternHash==NmsdkTools::CanonicalModelDataSha256(isi).toStdString() &&
            ((q.label=="target")== (q.patternHash==target)),"evaluation_pattern_identity_mismatch");
        const double ticks=q.duration*j.frequency;
        Require(q.duration>span && std::isfinite(ticks) && std::abs(ticks-std::round(ticks))<=32*std::numeric_limits<double>::epsilon()*std::max(1.,ticks) &&
            ticks+1<=double(q.maximumSamples),"evaluation_window_or_sample_budget_invalid");
        j.trials.push_back(std::move(q));
    }
    return j;
}
template<class Owner> int Evaluate(const EvaluationJob& job,const QString& output)
{
    std::shared_ptr<RecordingProofContext> proofContext;
    if(job.recordingInput.present)proofContext=std::make_shared<RecordingProofContext>(job.recordingInput);
    return WithFreshOwner<Owner>(job.ownerClass,job.frequency,"EvaluationOwner",[&](auto,auto environment,auto model,auto owner) {
        const auto base=job.diagnostic?ConvertNativeStoppedToDiagnosticRecognition(job.source,job.conversion,owner->GetStorage(),environment,job.implementation):job.source;
        const auto frozen=job.diagnosticThreshold?CreateNativeDiagnosticThresholdCandidate(base,*job.diagnosticThreshold,
            owner->GetStorage(),environment,job.implementation):base;
        const auto imported=job.physicalData?owner->ImportNativePhysicalModelData(frozen,job.implementation):
                            job.diagnostic?owner->ImportNativeDiagnosticRecognitionState(frozen,job.implementation):
                                           owner->ImportNativeRecognitionState(frozen,job.implementation,proofContext.get());
        if(imported.status!=NativeModelBuildStatus::Adopted)throw std::invalid_argument(imported.reason);
        owner->Build();owner->Init();model->Init();model->Reset();
        const auto currentModel=[&] {return job.physicalData?owner->ExportNativePhysicalModelData(job.implementation):
            owner->ExportNativeRecognitionState(job.implementation);};
        Require(currentModel()==frozen,"evaluation_initial_model_changed");
        Require(QDir().mkdir(output),"job_output_exists_or_parent_missing");QJsonArray artifacts,design;
        auto recording=BeginJobRecording(output,job.recording,job.recordingEnvelope,artifacts,job.document);
        WriteRecordingInputProvenance(output,job.recordingInput,artifacts);
        RecordingGraphBinding recordingComponents(model,recording);
        artifacts.append(recording?recording->WriteModel("model.json",frozen):Write(output,"model.json",frozen));
        const double begin=environment->GetTime().GetDoubleTime();std::size_t ticks=0,index=0;std::string execution="completed";
        std::unique_ptr<RecognitionSampleDigest> capture;
        if(job.recording)capture=std::make_unique<RecognitionSampleDigest>();
        for(const auto& request:job.trials)
        {
            Require(currentModel()==frozen,"evaluation_frozen_model_changed");
            auto nativeRequest=request;
            if(recording)nativeRequest.recording=RecordRecognitionTrial(request,job.ownerClass=="NNeuronTimeLearnerBranch"?1:std::size_t(request.pattern.GetRows()),recording,
                [source=owner.Get()]{return ReadLTRecordingSource(source);});
            owner->QueueNativeRecognitionTrial(std::move(nativeRequest));std::optional<NativeRecognitionTrialObservation> result;
            while(!result)
            {
                if(recording)recording->Check();
                if(QFileInfo::exists(QDir(output).filePath("cancel.request")) || ticks==job.maximumTicks)
                {
                    execution=ticks==job.maximumTicks?"model_tick_budget_exhausted":"cancelled";
                    owner->CancelNativeRecognitionTrial(execution);result=owner->TakeNativeRecognitionTrialResult();break;
                }
                model->Calculate();environment->IncreaseModelTimeByStep();++ticks;
                if(recording)recording->Check();
                result=owner->TakeNativeRecognitionTrialResult();
            }
            Require(bool(result),"evaluation_result_missing");
            if(capture) {
                if(recording){recording->Boundary([&]{capture->Add(*result);});recording->Check();}
                else capture->Add(*result);
            }
            const QString filename="trial-"+QString::number(qulonglong(index))+".json";
            artifacts.append(recording?recording->WriteMember(filename,NativeRecognitionTrialJson(*result),
                result->valid?"valid":result->complete?"invalid":"censored"):Write(output,filename,NativeRecognitionTrialJson(*result)));
            auto trial=EncodeNativeCalibrationRequest(request);
            for(const auto& key:{"run_id","pattern_isi","maximum_samples","record_threshold_potential"})trial.remove(key);
            trial["presentation_index"]=double(index++);trial["observation"]=filename;design.append(trial);
            Require(currentModel()==frozen,"evaluation_frozen_model_changed");
            if(execution!="completed")break;
            ValidateNativeRecognitionObservation(request,*result);
        }
        // Expected design is never shrunk to the observed prefix on interruption.
        for(std::size_t i=index;i<job.trials.size();++i)
        {
            auto trial=EncodeNativeCalibrationRequest(job.trials[i]);
            for(const auto& key:{"run_id","pattern_isi","maximum_samples","record_threshold_potential"})trial.remove(key);
            trial["presentation_index"]=double(i);trial["observation"]="trial-"+QString::number(qulonglong(i))+".json";design.append(trial);
        }
        if(capture)artifacts.append(Write(output,"recognition-capture.json",capture->Document()));
        QJsonObject evaluation{{"kind",job.physicalData?"timelearner_physical_model_data_evaluation_spec":job.diagnostic?"timelearner_diagnostic_recognition_evaluation_spec":"timelearner_recognition_evaluation_spec"},{"schema_version",1},
            {"run_id",QString::fromStdString(job.runId)},{"model_revision",frozen["model_revision"]},
            {"coverage_policy",QString::fromStdString(job.coverage)},{"criterion",job.criterion},{"trials",design}};
        if(job.diagnostic){evaluation["diagnostic_only"]=true;evaluation["source_stopped_sha256"]=job.source["sha256"];evaluation["training_outcome"]=job.source["training_outcome"];}
        if(job.physicalData){evaluation["data_only"]=true;evaluation["source_boundary"]=job.source["source_boundary"];}
        artifacts.append(Write(output,"evaluation.json",evaluation));
        artifacts.append(recording?recording->WriteModel("model-after.json",currentModel()):Write(output,"model-after.json",currentModel()));
        if(recording)for(const auto& record:recording->Close(QString::fromStdString(execution)))artifacts.append(record);
        QJsonObject executionRecord{{"kind",job.physicalData?"timelearner_native_physical_model_evaluation_execution":job.diagnostic?"timelearner_native_diagnostic_evaluation_execution":"timelearner_native_evaluation_execution"},{"schema_version",1},
            {"execution",QString::fromStdString(execution)},{"job_sha256",job.document["sha256"]},{"run_id",QString::fromStdString(job.runId)},
            {"model_sha256",frozen["sha256"]},{"model_revision",frozen["model_revision"]},
            {"observed_trials",double(index)},{"expected_trials",double(job.trials.size())},{"frequency_hz",double(job.frequency)},
            {"model_ticks",double(ticks)},{"model_time_begin",begin},{"model_time_end",environment->GetTime().GetDoubleTime()},
            {"artifacts",artifacts},{"evaluation_verdict",QJsonValue(QJsonValue::Null)}};
        if(job.diagnostic){executionRecord["diagnostic_only"]=true;executionRecord["source_stopped_sha256"]=job.source["sha256"];executionRecord["training_outcome"]=job.source["training_outcome"];executionRecord["training_reason"]=job.source["reason"];}
        if(job.physicalData){executionRecord["data_only"]=true;executionRecord["source_boundary"]=job.source["source_boundary"];
            executionRecord["training_certificate_transferred"]=false;executionRecord["calibration_confirmed"]=false;
            executionRecord["controller_checkpoint_restored"]=false;}
        Write(output,"execution.json",Signed(executionRecord));
        return execution=="completed"?0:2;
    });
}
}
int RunTimeLearnerEvaluationJob(const QString& input,const QString& output)
{
    try{const auto job=ReadEvaluation(input);Require(!output.isEmpty(),"job_output_required");
        return job.ownerClass=="NNeuronTimeLearner"?Evaluate<NNeuronTimeLearner>(job,output):Evaluate<NNeuronTimeLearnerBranch>(job,output);}
    catch(const std::exception& error){std::cerr<<"TimeLearner evaluation job: "<<error.what()<<'\n';return 2;}
}
int RunTimeLearnerDiagnosticEvaluationJob(const QString& input,const QString& output)
{
    try{const auto job=ReadEvaluation(input,true);Require(!output.isEmpty(),"job_output_required");
        return job.ownerClass=="NNeuronTimeLearner"?Evaluate<NNeuronTimeLearner>(job,output):Evaluate<NNeuronTimeLearnerBranch>(job,output);}
    catch(const std::exception& error){std::cerr<<"TimeLearner diagnostic evaluation job: "<<error.what()<<'\n';return 2;}
}
int RunTimeLearnerPhysicalModelEvaluationJob(const QString& input,const QString& output)
{
    try{const auto job=ReadEvaluation(input,false,true);Require(!output.isEmpty(),"job_output_required");
        return job.ownerClass=="NNeuronTimeLearner"?Evaluate<NNeuronTimeLearner>(job,output):Evaluate<NNeuronTimeLearnerBranch>(job,output);}
    catch(const std::exception& error){std::cerr<<"TimeLearner physical model DATA evaluation: "<<error.what()<<'\n';return 2;}
}
int RunTimeLearnerPhysicalModelExportJob(const QString& input,const QString& output)
{
    try
    {
        NativeRecordingInputSpec recordingInput;
        const auto document=ReadNativeJobDocument(input,&recordingInput);
        if(document["kind"]==QJsonValue("timelearner_native_physical_threshold_candidate_job"))
        {
            Require(!recordingInput.present,"unused_recording_proof_context");
            Keys(document,{"kind","schema_version","implementation_id","source_model_data","threshold","sha256"});
            Header(document,"timelearner_native_physical_threshold_candidate_job");
            const auto source=Object(document["source_model_data"]);
            const auto implementation=Text(document["implementation_id"]);
            const auto threshold=Number(document["threshold"]);
            const auto frequency=DecodeConfiguredNativeTraining(Object(source["configuration"])).model.frequencyHz;
            return WithFreshModel(frequency,[&](auto storage,auto environment,auto) {
                const auto model=CreateNativePhysicalThresholdCandidate(source,threshold,storage,environment,implementation);
                const auto imported=PrepareNativeFrozenPhysicalModelData(model,storage,environment,implementation);
                Require(imported->modelRevision==Text(model["model_revision"]),"physical_threshold_roundtrip_changed_model");
                Require(QDir().mkdir(output),"job_output_exists_or_parent_missing");QJsonArray artifacts;
                artifacts.append(Write(output,"model.json",model));
                artifacts.append(Write(output,"input-projection.json",Signed({{"kind","timelearner_physical_threshold_input_projection"},
                    {"schema_version",1},{"job_sha256",document["sha256"]},{"source_model_data_sha256",source["sha256"]},
                    {"source_boundary",source["source_boundary"]},{"threshold",threshold}})));
                Write(output,"execution.json",Signed({{"kind","timelearner_native_physical_threshold_candidate_execution"},
                    {"schema_version",1},{"execution","completed"},{"job_sha256",document["sha256"]},
                    {"source_model_data_sha256",source["sha256"]},{"source_boundary",model["source_boundary"]},
                    {"model_sha256",model["sha256"]},{"model_revision",model["model_revision"]},
                    {"physical_roundtrip_verified",true},{"source_evidence_included",false},
                    {"training_certificate_transferred",false},{"calibration_confirmed",false},
                    {"controller_checkpoint_created",false},{"model_ticks",0},
                    {"scientific_verdict",QJsonValue(QJsonValue::Null)},{"artifacts",artifacts}}));
                return 0;
            });
        }
        if(document["kind"]==QJsonValue("timelearner_native_physical_model_conversion_job"))
        {
            Require(!recordingInput.present,"unused_recording_proof_context");
            Keys(document,{"kind","schema_version","implementation_id","source_model_data","conversion_spec","reference_amplitudes","sha256"});
            Header(document,"timelearner_native_physical_model_conversion_job");
            const auto source=Object(document["source_model_data"]);
            const auto implementation=Text(document["implementation_id"]);
            const auto specification=DecodeNativeRecognitionSpec(Object(document["conversion_spec"]));
            Require(document["reference_amplitudes"].isArray(),"physical_conversion_reference_array");
            std::vector<double> amplitudes;
            for(const auto& amplitude:document["reference_amplitudes"].toArray())amplitudes.push_back(Number(amplitude));
            const auto frequency=DecodeConfiguredNativeTraining(Object(source["configuration"])).model.frequencyHz;
            return WithFreshModel(frequency,[&](auto storage,auto environment,auto) {
                const auto model=ConvertNativeSoloPhysicalModelDataToRecognition(source,specification,amplitudes,storage,environment,implementation);
                const auto imported=PrepareNativeFrozenPhysicalModelData(model,storage,environment,implementation);
                Require(imported->modelRevision==Text(model["model_revision"]),"physical_conversion_roundtrip_changed_model");
                Require(QDir().mkdir(output),"job_output_exists_or_parent_missing");QJsonArray artifacts;
                artifacts.append(Write(output,"model.json",model));
                artifacts.append(Write(output,"input-projection.json",Signed({{"kind","timelearner_physical_model_conversion_input_projection"},
                    {"schema_version",1},{"job_sha256",document["sha256"]},{"source_model_data_sha256",source["sha256"]},
                    {"source_boundary",source["source_boundary"]},{"conversion_spec",document["conversion_spec"]},
                    {"reference_amplitudes",document["reference_amplitudes"]}})));
                Write(output,"execution.json",Signed({{"kind","timelearner_native_physical_model_conversion_execution"},
                    {"schema_version",1},{"execution","completed"},{"job_sha256",document["sha256"]},
                    {"source_model_data_sha256",source["sha256"]},{"source_boundary",model["source_boundary"]},
                    {"model_sha256",model["sha256"]},{"model_revision",model["model_revision"]},
                    {"physical_roundtrip_verified",true},{"source_evidence_included",false},
                    {"training_certificate_transferred",false},{"calibration_confirmed",false},
                    {"controller_checkpoint_created",false},{"model_ticks",0},
                    {"scientific_verdict",QJsonValue(QJsonValue::Null)},{"artifacts",artifacts}}));
                return 0;
            });
        }
        Keys(document,{"kind","schema_version","implementation_id","source_state","sha256"});
        Header(document,"timelearner_native_physical_model_export_job");
        const auto source=Object(document["source_state"]);const auto implementation=Text(document["implementation_id"]);
        const auto frequency=NativePhysicalModelSourceFrequency(source);
        std::shared_ptr<RecordingProofContext> proofContext;
        if(recordingInput.present)proofContext=std::make_shared<RecordingProofContext>(recordingInput);
        return WithFreshModel(frequency,[&](auto storage,auto environment,auto) {
            const auto model=ExportNativePhysicalModelData(source,storage,environment,implementation,proofContext.get());
            const auto imported=PrepareNativePhysicalModelData(model,storage,environment,implementation);
            Require(imported->modelRevision==Text(source["model_revision"]),"physical_model_export_roundtrip_changed_model");
            Require(QDir().mkdir(output),"job_output_exists_or_parent_missing");QJsonArray artifacts;
            artifacts.append(Write(output,"model.json",model));
            WriteRecordingInputProvenance(output,recordingInput,artifacts);
            // The owned runner retains the input/envelope and source file.
            // Do not duplicate their entire training history inside job.json.
            const QJsonObject projection{{"kind","timelearner_physical_model_export_input_projection"},{"schema_version",1},
                {"job_sha256",document["sha256"]},{"source_boundary",model["source_boundary"]},
                {"implementation_id",document["implementation_id"]}};
            artifacts.append(Write(output,"input-projection.json",Signed(projection)));
            Write(output,"execution.json",Signed({{"kind","timelearner_native_physical_model_export_execution"},
                {"schema_version",1},{"execution","completed"},{"job_sha256",document["sha256"]},
                {"source_boundary",model["source_boundary"]},{"model_sha256",model["sha256"]},
                {"model_revision",model["model_revision"]},{"source_solo_revision",model["source_solo_revision"]},
                {"physical_roundtrip_verified",true},{"source_evidence_included",false},
                {"training_certificate_transferred",false},{"controller_checkpoint_created",false},
                {"scientific_verdict",QJsonValue(QJsonValue::Null)},{"artifacts",artifacts}}));
            return 0;
        });
    }
    catch(const std::exception& error){std::cerr<<"TimeLearner physical model export: "<<error.what()<<'\n';return 2;}
}
int RunTimeLearnerExportJob(const QString& input,const QString& output)
{
    try
    {
        const auto d=ReadDocument(input);Keys(d,{"kind","schema_version","implementation_id","source_solo","conversion_spec","sha256"});
        Header(d,"timelearner_native_recognition_export_job");const auto solo=Object(d["source_solo"]);
        const auto implementation=Text(d["implementation_id"]);const auto conversion=DecodeNativeRecognitionSpec(Object(d["conversion_spec"]));
        const auto frequency=unsigned(Count(Object(Object(solo["configuration"])["model"])["frequency_hz"],1,1000000000));
        return WithFreshModel(frequency,[&](auto storage,auto environment,auto) {
            const auto result=ConvertNativeSoloToRecognition(solo,conversion,storage,environment,implementation);
            Require(QDir().mkdir(output),"job_output_exists_or_parent_missing");QJsonArray artifacts;
            artifacts.append(Write(output,"job.json",d));artifacts.append(Write(output,"model.json",result));
            Write(output,"execution.json",Signed({{"kind","timelearner_native_conversion_execution"},{"schema_version",1},
                {"execution","completed"},{"job_sha256",d["sha256"]},{"source_solo_sha256",solo["sha256"]},
                {"model_sha256",result["sha256"]},{"model_revision",result["model_revision"]},
                {"model_ticks",0},{"artifacts",artifacts},{"evaluation_verdict",QJsonValue(QJsonValue::Null)}}));return 0;
        });
    }
    catch(const std::exception& error){std::cerr<<"TimeLearner export job: "<<error.what()<<'\n';return 2;}
}

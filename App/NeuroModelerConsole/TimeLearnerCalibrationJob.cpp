#include "TimeLearnerCalibrationJob.h"
#include "TimeLearnerJobSupport.h"
#include "TimeLearnerRecognitionRecording.h"
#include "TimeLearnerRecognitionCapture.h"
#include "TimeLearnerRecordingProofContext.h"
#include "NNeuronTimeLearner.h"
#include "NNeuronTimeLearnerBranch.h"
#include "TimeLearner/NativeThresholdCalibrationTransaction.h"
#include "TimeLearner/NativePostTuneTransaction.h"
#include "TimeLearner/NativePostTuneConfiguration.h"
#include "../../Rdk/Deploy/Include/rdk_cpp_init.h"
#include <QCryptographicHash>
#include <QFile>
#include <QFileInfo>
#include <QDir>
#include <QJsonDocument>
#include <iostream>
#include <cmath>
#include <memory>

namespace {
using namespace RDK;
using namespace NMSDK;
using namespace NMSDK::TimeLearner;
using namespace NmsdkWorker;
struct Job {
    std::optional<RDK::Recording::RecordingPolicy> recording;
    QJsonObject recordingEnvelope;
    NativeRecordingInputSpec recordingInput;
    QJsonObject document,source;
    NativeThresholdGridSpec grid;
    NativePostTuneTransactionSpec postTune;
    bool isPostTune=false;
    std::string implementation,ownerClass;
    unsigned frequency=0;
    std::size_t maximumTicks=0;
};
Job Read(const QString& path,bool postTune=false)
{
    Job j;j.document=ReadRecordingDocument(path,j.recording,j.recordingEnvelope,&j.recordingInput);
    const auto& d=j.document;
    std::set<QString> keys{"kind","schema_version","owner_class","implementation_id","frequency_hz",
        "maximum_model_ticks","source_recognition","thresholds","maximum_candidates","specification","trials","sha256"};
    if(postTune)keys.insert("post_tune");
    Require(d.size()==int(keys.size()),"job_field_set_mismatch");for(const auto& key:keys)Require(d.contains(key),"job_missing_field");
    const auto schema=Number(d["schema_version"]);
    Require(d["kind"]==QJsonValue(postTune?"timelearner_native_post_tune_job":"timelearner_native_calibration_job") &&
        (schema==1. || (postTune && (schema==2. || schema==3.))),"unsupported_calibration_job");
    Require(Signed(d)==d,"job_digest_mismatch");
    j.ownerClass=Text(d["owner_class"]);j.implementation=Text(d["implementation_id"]);
    Require(j.ownerClass=="NNeuronTimeLearner" || j.ownerClass=="NNeuronTimeLearnerBranch","unsupported_calibration_job_owner");
    j.frequency=unsigned(Count(d["frequency_hz"],1,1000000000));
    j.maximumTicks=Count(d["maximum_model_ticks"],1,1000000000);
    j.source=Object(d["source_recognition"]);
    j.grid.maximumCandidates=Count(d["maximum_candidates"],schema>=2.?0:1,256);
    j.grid.confirmation=DecodeNativeThresholdConfirmationSpec(Object(d["specification"]));
    for(const auto& value:Array(d["thresholds"]))j.grid.thresholds.push_back(Number(value));
    for(const auto& value:Array(d["trials"]))j.grid.trials.push_back(DecodeNativeCalibrationRequest(Object(value)));
    j.isPostTune=postTune;
    if(postTune)
    {
        j.postTune=schema==3.?DecodeNativePostTuneControlsV3(Object(d["post_tune"]),j.grid):
            schema==2.?DecodeNativePostTuneControlsV2(Object(d["post_tune"]),j.grid):
            DecodeNativePostTuneControls(Object(d["post_tune"]),j.grid);
        const bool fixed=j.postTune.finalization==NativePostTuneFinalization::KeepFixedThreshold;
        Require(!fixed || (j.grid.thresholds.empty() && j.grid.maximumCandidates==0),
            "fixed_post_tune_has_unused_calibration_grid");
        Require(fixed || (!j.grid.thresholds.empty() && j.grid.maximumCandidates>0),
            "post_tune_calibration_requires_grid");
    }
    return j;
}
template<class Owner> int Execute(const Job& declaration,const QString& output)
{
    auto job=declaration;
    std::shared_ptr<RecordingProofContext> proofContext;
    if(job.recordingInput.present || (job.recording && !job.recording->legacy))
        proofContext=std::make_shared<RecordingProofContext>(job.recordingInput);
    job.grid.proofResolver=proofContext;job.postTune.calibration.proofResolver=proofContext;
    return WithFreshOwner<Owner>(job.ownerClass,job.frequency,"CalibrationOwner",[&](auto storage,auto environment,auto model,auto owner) {
    const auto imported=owner->ImportNativeRecognitionState(job.source,job.implementation,proofContext.get());
    if(imported.status!=NativeModelBuildStatus::Adopted)throw std::invalid_argument("job_import_failed:"+imported.reason);
    Require(owner->GetTimeStep()==job.frequency,"job_import_frequency_mismatch");
    owner->Build();owner->Init();model->Init();model->Reset();
    Require(owner->ExportNativeRecognitionState(job.implementation)==job.source,"job_source_effective_readback_changed");
    QJsonArray artifacts;std::shared_ptr<NativeJobRecording> recording;
    std::shared_ptr<SessionRecognitionProofs> proofStore;
    std::unique_ptr<RecordingGraphBinding> recordingComponents;
    if(job.recording) {
        Require(QDir().mkdir(output),"job_output_exists_or_parent_missing");
        recording=BeginJobRecording(output,job.recording,job.recordingEnvelope,artifacts,job.document);
        recordingComponents=std::make_unique<RecordingGraphBinding>(model,recording);
        if(recording) {
            proofStore=std::make_shared<SessionRecognitionProofs>(recording);proofContext->AttachOutput(proofStore);
            const auto factory=[proofStore,branch=job.ownerClass=="NNeuronTimeLearnerBranch",source=owner.Get()](const NativeRecognitionTrialRequest& request) {
                return proofStore->MakeRecording(request,branch?1:std::size_t(request.pattern.GetRows()),
                    [source]{return ReadLTRecordingSource(source);});
            };
            job.grid.recordingFactory=factory;job.postTune.calibration.recordingFactory=factory;
            job.grid.proofStore=proofStore;job.postTune.calibration.proofStore=proofStore;
        }
    }
    std::shared_ptr<RecognitionSampleDigest> capture;
    if(job.recording) {
        capture=std::make_shared<RecognitionSampleDigest>();
        const auto observe=[capture,recording](const NativeRecognitionTrialObservation& observation) {
            if(recording) {
                recording->Boundary([&]{capture->Add(observation);});recording->Check();
            } else capture->Add(observation);
        };
        job.grid.observationCapture=observe;job.postTune.calibration.observationCapture=observe;
    }
    std::unique_ptr<NativeThresholdCalibrationTransaction<Owner>> calibration;
    if(job.isPostTune)owner->BeginNativePostTunePhase(job.postTune,job.implementation);
    else calibration=std::make_unique<NativeThresholdCalibrationTransaction<Owner>>(*owner,job.grid,job.implementation);
    const auto done=[&]{return job.isPostTune?owner->NativePostTunePhaseDone():calibration->Done();};
    const auto cancel=[&](const std::string& reason) {
        if(job.isPostTune)owner->CancelNativePostTunePhase(reason);else calibration->Cancel(reason);
    };
    // Validate the effective model and entire declared design before reserving output.
    if(!job.recording){Require(QDir().mkdir(output),"job_output_exists_or_parent_missing");artifacts.append(Write(output,"job.json",job.document));}
    WriteRecordingInputProvenance(output,job.recordingInput,artifacts);
    const double begin=environment->GetTime().GetDoubleTime();std::size_t ticks=0;
    std::string execution="completed";
    if(calibration)calibration->Advance();
    while(!done())
    {
        if(QFileInfo::exists(QDir(output).filePath("cancel.request")))
        {execution="cancelled";cancel("worker_cancel_requested");break;}
        if(ticks==job.maximumTicks)
        {execution="model_tick_budget_exhausted";cancel("worker_model_tick_budget_exhausted");break;}
        // This is the native outer scheduler, once per tick. The controller
        // neither calculates children nor moves the physical clock itself.
        model->Calculate();environment->IncreaseModelTimeByStep();++ticks;if(recording)recording->Check();
        if(calibration)calibration->Advance();
    }
    const auto report=job.isPostTune?owner->NativePostTunePhaseReport():calibration->Report();
    const auto after=owner->ExportNativeRecognitionState(job.implementation);
    Require(report["status"]!=QJsonValue("calibrated") || after==report["calibrated_package"].toObject(),
        "job_calibrated_effective_readback_changed");
    Require(report["status"]!=QJsonValue("weights_selected") || after==report["selected_package"].toObject(),
        "job_selected_effective_readback_changed");
    artifacts.append(recording?recording->WriteModel("transaction.json",report):Write(output,"transaction.json",report));
    artifacts.append(recording?recording->WriteModel("model.json",after):Write(output,"model.json",after));
    if(job.isPostTune)artifacts.append(Write(output,"phase-execution.json",owner->NativePostTunePhaseExecution()));
    if(capture)artifacts.append(Write(output,"recognition-capture.json",capture->Document()));
    if(proofStore)artifacts.append(proofStore->FinishIndex());
    if(recording)for(const auto& record:recording->Close(QString::fromStdString(execution)))artifacts.append(record);
    QJsonObject result{{"kind",job.isPostTune?"timelearner_native_post_tune_execution":"timelearner_native_calibration_execution"},{"schema_version",job.isPostTune?2:1},
        {"execution",QString::fromStdString(execution)},{"job_sha256",job.document["sha256"]},
        {"attempt_id",QString::fromStdString(job.grid.confirmation.attemptId)},
        {"source_recognition_sha256",job.source["sha256"]},{"model_sha256",after["sha256"]},
        {"model_revision",after["model_revision"]},{"transaction_sha256",report["sha256"]},
        {job.isPostTune?"post_tune_status":"calibration_status",report["status"]},{"frequency_hz",double(job.frequency)},
        {"model_ticks",double(ticks)},{"model_time_begin",begin},{"model_time_end",environment->GetTime().GetDoubleTime()},
        {"artifacts",artifacts},{"runtime_provenance_external",true},{"evaluation_verdict",QJsonValue(QJsonValue::Null)}};
    Write(output,"execution.json",Signed(result));
    const auto status=report["status"].toString();
    return execution=="completed" && (status=="calibrated" || status=="weights_selected" || status=="budget_exhausted" ||
        status==(job.isPostTune?"search_unresolved":"nonseparable"))?0:2;

    });
}
}
int RunTimeLearnerPostTuneJob(const QString& input,const QString& output)
{
    try
    {
        Require(!input.isEmpty() && !output.isEmpty(),"job_input_and_output_required");const auto job=Read(input,true);
        return job.ownerClass=="NNeuronTimeLearner"?Execute<NNeuronTimeLearner>(job,output):Execute<NNeuronTimeLearnerBranch>(job,output);
    }
    catch(const std::exception& error){std::cerr<<"TimeLearner PostTune job: "<<error.what()<<'\n';return 2;}
}
int RunTimeLearnerCalibrationJob(const QString& input,const QString& output)
{
    try
    {
        Require(!input.isEmpty() && !output.isEmpty(),"job_input_and_output_required");const auto job=Read(input);
        return job.ownerClass=="NNeuronTimeLearner"?Execute<NNeuronTimeLearner>(job,output):Execute<NNeuronTimeLearnerBranch>(job,output);
    }
    catch(const std::exception& error){std::cerr<<"TimeLearner calibration job: "<<error.what()<<'\n';return 2;}
}

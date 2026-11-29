#include <gtest/gtest.h>
#include "TimeLearner/AxoneNativeModelBuilder.h"
#include "TimeLearner/AxoneNetworkArchive.h"
#include "TimeLearner/AxoneThresholdCalibration.h"
#include "TimeLearner/ProbeEvidenceJson.h"
#include "NPulseLTZone.h"
#include "../../../Rdk/Core/Engine/UClassImageRegistry.h"
#include "../../../Rdk/Core/Engine/UExceptionLogger.h"
#include "../Support/ConsoleLikeInit.h"
#include "../Support/AxoneStudyArtifacts.h"
#include <QJsonArray>
#include <QJsonDocument>
#include <QFile>
#include <QDir>
#include <cmath>
#include <iomanip>
#include <locale>
#include <sstream>
#include <stdexcept>

namespace {
using namespace RDK;using namespace NMSDK;using namespace NMSDK::TimeLearner;
constexpr unsigned Frequency=20000,EndTick=30000;
void Need(bool v,const char* reason){if(!v)throw std::runtime_error(reason);}
QString Sha(const QByteArray& raw){return QString::fromLatin1(QCryptographicHash::hash(raw,QCryptographicHash::Sha256).toHex());}
QByteArray Read(const QString& path){QFile file(path);Need(file.open(QIODevice::ReadOnly),"canonical_input_missing");return file.readAll();}
QJsonObject Json(const QByteArray& raw){QJsonParseError error;auto doc=QJsonDocument::fromJson(raw,&error);
    Need(error.error==QJsonParseError::NoError && doc.isObject(),"canonical_input_invalid_json");return doc.object();}
std::vector<double> Isi(const QJsonObject& row){std::vector<double> out;for(const auto& v:row["isi_s"].toArray())out.push_back(v.toDouble());
    Need(out.size()==4,"canonical_four_spike_source_required");return out;}
QJsonArray Numbers(const std::vector<double>& values){QJsonArray a;for(double x:values)a.append(x);return a;}
QJsonArray Events(const std::vector<AxonePulseEvent>& events){QJsonArray a;for(const auto& e:events)a.append(QJsonObject{
    {"onset_tick",int(e.onsetTick)},{"end_tick",int(e.endTick)},{"peak",e.peak},{"right_censored",e.rightCensored}});return a;}
void CheckSource(const QJsonObject& row,const std::vector<AxonePulseEvent>& events){
    const auto expected=row["expected_source_ticks"].toArray();Need(expected.size()==4 && events.size()==4,"canonical_source_event_count");
    for(int i=0;i<4;++i)Need(int(events[i].onsetTick)==expected[i].toInt() && !events[i].rightCensored,"canonical_actual_source_front_changed");
}
class AxoneCanonicalStudy:public ::testing::Test {
protected:
    UEPtr<UStorage> storage;UEPtr<UEnvironment> env;UEPtr<UNet> model;UEPtr<UExceptionLogger> logger;
    AxoneNativeProbeBindings b;UEPtr<NPulseGeneratorTransit> source;UEPtr<NPulseLTZoneCommon> zone;
    UEPtr<NNeuronAxoneTimeLearner> trainer;unsigned oldMask=0;ULongTime oldTime=0;
    std::ostringstream csv;unsigned sampled=0;double begin=0.,windowThreshold=0.;
    void SetUp()override{
        const auto& core=NmsdkTests::InitEngineForPulseLibTests();storage=core.storage;env=core.environment;
        ASSERT_TRUE(storage);ASSERT_TRUE(env);oldTime=env->GetTime().GetTime();env->DestroyModel();env->SetUseIndTimeStepFlag(false);
        ASSERT_TRUE(env->CreateModel("NModel"));model=dynamic_pointer_cast<UNet>(env->GetModel());ASSERT_TRUE(model);
        model->SetGlobalTimeStep(Frequency);env->GetTime().SetTime(0);
        logger=UEPtr<UExceptionLogger>(env->GetLogger().Get());ASSERT_TRUE(logger);oldMask=logger->GetDebugSysEventsMask();
        logger->SetDebugSysEventsMask(oldMask & ~unsigned(RDK_SYS_DEBUG_PROPERTIES));
    }
    void TearDown()override{
        if(trainer)trainer->CancelSession("canonical_teardown");if(logger)logger->SetDebugSysEventsMask(oldMask);
        if(model)model->BreakLinks();if(env){env->DestroyModel();env->GetTime().SetTime(oldTime);}
    }
    void Refresh(){source=b.dataset->GetComponentL<NPulseGeneratorTransit>("Generator1",true);
        zone=b.receiver->GetComponentL<NPulseLTZoneCommon>("LTZone",true);Need(source && zone,"canonical_native_nodes_missing");}
    void StartCsv(){Need(zone && std::isfinite(zone->Threshold.GetData()),"canonical_missing_window_threshold");
        windowThreshold=zone->Threshold.GetData();sampled=0;begin=env->GetTime().GetDoubleTime();csv.str("");csv.clear();csv.imbue(std::locale::classic());
        csv<<std::setprecision(17)<<"tick,time,source,path1,path2,path3,path4,soma1,soma2,soma3,soma4,lt_input,lt_decision,lt_output,neuron_output\n";}
    void Sample(const AxoneNativeSample& raw,double decision,double output){
        Need(raw.tick==sampled++ && std::abs(raw.time-begin-double(raw.tick)/Frequency)<1e-10 && raw.terminals.size()==4 && raw.somas.size()==4,
            "canonical_sample_dimensions_or_clock");
        Need(std::isfinite(decision) && std::isfinite(output),"canonical_nonfinite_comparator");
        csv<<raw.tick<<','<<raw.time<<','<<raw.source;for(double x:raw.terminals)csv<<','<<x;for(double x:raw.somas)csv<<','<<x;
        csv<<','<<raw.decisionPotential<<','<<decision<<','<<output<<','<<raw.neuronOutput<<'\n';
    }
    AxoneRecognitionCapture::Sink Sink(){return [this](const AxoneNativeSample& a,const NativeRecognitionTrialSample& s){Sample(a,s.thresholdPotential,s.ltOutput);};}
    NativeRecognitionTrialRequest Request(const QJsonObject& row,const std::string& run,const std::string& id){
        const auto isi=Isi(row);NativeRecognitionTrialRequest q;q.runId=run;q.trialId=id;q.sampleId=row["id"].toString().toStdString();
        q.label=row["role"]==QJsonValue("target")?"target":"foil";q.pattern.Assign(4,1,0.);for(int i=0;i<4;++i)q.pattern(i,0)=isi[i];
        q.patternHash=NmsdkTools::CanonicalModelDataSha256(Numbers(isi)).toStdString();q.duration=double(EndTick)/Frequency;
        q.maximumSamples=EndTick+1;q.recordThresholdPotential=true;q.resetPolicy=RecognitionResetPolicy::PerTrial;return q;
    }
    void Prepare(const NativeRecognitionTrialRequest& q){
        const auto marker=model->OperationFailureSequence();b.dataset->MaxSpikesPerFeature=4;b.dataset->MatrixData=q.pattern;b.dataset->Iteration=0;b.dataset->Build();
        Need(b.dataset->GetComponentL<NPulseGeneratorTransit>("Generator1",true)==source,"canonical_source_replaced");
        model->Init();model->Reset();Need(model->IsReady() && model->IsInit() && !model->HasOperationFailureSince(marker),"canonical_reset_failed");StartCsv();
    }
    void Calculate(const std::function<bool()>& observe={}){
        const auto marker=model->OperationFailureSequence();for(unsigned tick=0;tick<=EndTick;++tick){model->Calculate();
            Need(!model->HasOperationFailureSince(marker),"canonical_native_operation_failure");
            if(observe)Need(observe(),"canonical_incomplete_observation");env->IncreaseModelTimeByStep();}
    }
    void ColdImport(const QJsonObject& archive){
        if(model)model->BreakLinks();b={};source=0;zone=0;model=0;env->DestroyModel();Need(env->CreateModel("NModel"),"canonical_fresh_owner");
        model=dynamic_pointer_cast<UNet>(env->GetModel());Need(bool(model),"canonical_owner_type");model->SetGlobalTimeStep(Frequency);env->GetTime().SetTime(0);
        b=NmsdkTools::ImportAxoneNetworkArchive(archive,*model);Refresh();
        Need(NmsdkTools::IdentifyModel(model.Get())==archive["graph"].toObject()["identity"].toObject(),"canonical_cold_import_changed_graph");
    }
    QJsonObject RecordTransport(NmsdkTests::AxoneStudyArtifacts& files,const std::string& id,const std::string& phase,
        const QJsonObject& row,const QJsonObject& nativeObservation,const QJsonObject& nativePhysical){
        const auto raw=QByteArray::fromStdString(csv.str());const auto trace=files.Write(id+".csv",raw);
        const auto observation=files.Json(id+"-observation.json",nativeObservation);
        const auto physical=files.Json(id+"-physical.json",nativePhysical);
        Need(sampled==EndTick+1 && nativeObservation["complete"].toBool() && nativeObservation["valid"].toBool(),
            "canonical_observation_incomplete");
        return {{"id",QString::fromStdString(id)},{"phase",QString::fromStdString(phase)},{"corpus_id",row["id"]},{"role",row["role"]},
            {"threshold",windowThreshold},{"trace",trace},{"observation",observation},{"physical",physical}};
    }
    QJsonObject Record(NmsdkTests::AxoneStudyArtifacts& files,const std::string& id,const std::string& phase,
        const QJsonObject& row,const AxoneRecognitionCaptureResult& result){
        QJsonArray terminals;for(const auto& events:result.physical.terminalEvents)terminals.append(Events(events));
        const QJsonObject nativePhysical{{"identity",result.physical.identity},
            {"tree_model_identity",result.physical.treeModelIdentity},{"receiver_model_identity",result.physical.receiverModelIdentity},
            {"tree_model_identity_after",result.physical.treeModelIdentityAfter},{"receiver_model_identity_after",result.physical.receiverModelIdentityAfter},
            {"source_events",Events(result.physical.sourceEvents)},{"terminal_events",terminals},{"neuron_events",Events(result.physical.neuronEvents)}};
        const auto record=RecordTransport(files,id,phase,row,NativeRecognitionTrialJson(result.observation),nativePhysical);
        Need(result.physical.captureComplete,"canonical_observation_incomplete");CheckSource(row,result.physical.sourceEvents);return record;
    }
};
TEST_F(AxoneCanonicalStudy,ReplaysClosedBoundaryPayloadsWithTheSamplingThresholdWithoutCalculatingModel){
    Need(std::getenv("COMPUTERNAME") && std::string(std::getenv("COMPUTERNAME"))=="AQUA3060","canonical_metadata_server15_required");
    const QDir root(QString::fromUtf8(NMSDK_AXONE_CORPUS_ROOT));
    const auto config=Json(Read(root.filePath("Bin/Configs/SpikeSamples/StructTrain/AxoneTimeLearner/P6/canonical-metadata-replay-v1.json")));
    const QDir data(config["data_root"].toString());const auto pointer=Json(Read(data.filePath(config["native_pointer_relative"].toString())));
    ASSERT_EQ(pointer["manifest"].toObject()["sha256"],config["native_manifest_sha256"]);
    ASSERT_TRUE(pointer["status"].toObject()["native_checks_passed"].toBool());
    const QDir folder(data.filePath(config["study_relative"].toString()));const auto studyRaw=Read(folder.filePath("study.json"));const auto study=Json(studyRaw);
    ASSERT_TRUE(study["complete"].toBool());QJsonObject index;for(const auto& value:study["index"].toArray())
        if(value.toObject()["id"]==QJsonValue("cal16"))index=value.toObject();ASSERT_FALSE(index.isEmpty());
    const auto payload=[&](const QJsonObject& record){
        const auto stored=Read(folder.filePath(record["path"].toString()));Need(stored.size()==record["stored_bytes"].toInt() &&
            Sha(stored)==record["stored_sha256"].toString() && record["encoding"]==QJsonValue("qt-qcompress-zlib-v1") &&
            record["raw_bytes"].toDouble()>0. && record["raw_bytes"].toDouble()<=512*1024*1024,"canonical_metadata_stored_payload_changed");
        const auto raw=qUncompress(stored);Need(raw.size()==record["raw_bytes"].toInt() && Sha(raw)==record["raw_sha256"].toString(),
            "canonical_metadata_raw_payload_changed");return raw;};
    const auto traceRaw=payload(index["trace"].toObject()),observationRaw=payload(index["observation"].toObject()),physicalRaw=payload(index["physical"].toObject());
    const auto observation=Json(observationRaw),physical=Json(physicalRaw);ASSERT_EQ(observation["schema_version"].toInt(),2);
    ASSERT_EQ(observation["samples"].toArray().size(),int(EndTick+1));ASSERT_TRUE(observation["complete"].toBool());ASSERT_TRUE(observation["valid"].toBool());
    ASSERT_EQ(index["phase"],QJsonValue("Characterization"));ASSERT_TRUE(observation["spike_times"].toArray().isEmpty());
    const auto receiver=physical["receiver_model_identity"].toObject();ASSERT_EQ(receiver,physical["receiver_model_identity_after"].toObject());
    ASSERT_EQ(receiver["sha256"].toString(),NmsdkTools::CanonicalModelDataSha256(receiver["model"]));
    QJsonObject zoneNode;for(const auto& value:receiver["model"].toObject()["nodes"].toArray())
        if(value.toObject()["path"]==QJsonValue("$.LTZone"))zoneNode=value.toObject();
    ASSERT_EQ(zoneNode["parameters"].toObject()["Threshold"].toObject()["data"].toObject()["value"],QJsonValue("3ff0000000000000"));
    zone=dynamic_pointer_cast<NPulseLTZoneCommon>(storage->TakeObject("NPLTZone"));ASSERT_TRUE(zone);
    zone->Threshold=1.;StartCsv();csv.str(traceRaw.toStdString());sampled=unsigned(traceRaw.count('\n')-1);ASSERT_EQ(sampled,EndTick+1);
    zone->Threshold=index["threshold"].toDouble();ASSERT_NE(zone->Threshold.GetData(),windowThreshold);
    NmsdkTests::AxoneStudyArtifacts files("AxoneCanonicalMetadataReplay/cal16");
    const auto replay=RecordTransport(files,"cal16","Characterization",QJsonObject{{"id",index["corpus_id"]},{"role",index["role"]}},observation,physical);
    EXPECT_DOUBLE_EQ(replay["threshold"].toDouble(),1.);EXPECT_NE(replay["threshold"],index["threshold"]);
    EXPECT_EQ(replay["trace"].toObject()["raw_sha256"],index["trace"].toObject()["raw_sha256"]);
    EXPECT_EQ(replay["observation"].toObject()["raw_sha256"],index["observation"].toObject()["raw_sha256"]);
    EXPECT_EQ(replay["physical"].toObject()["raw_sha256"],index["physical"].toObject()["raw_sha256"]);
    files.Finish(QJsonObject{{"kind","axone_canonical_metadata_replay"},{"schema_version",1},{"complete",true},
        {"native_model_executed",false},{"input_native_manifest_sha256",config["native_manifest_sha256"]},{"input_study_sha256",Sha(studyRaw)},
        {"original_index",index},{"replayed_index",replay},{"live_threshold_after_close",zone->Threshold.GetData()},
        {"sampling_threshold",windowThreshold},{"all_three_primary_payloads_preserved",true}});
}
TEST_F(AxoneCanonicalStudy, TrainArchiveCalibrateAndEvaluateSpan25C25pfNs128){
    const std::string id="span25_c25pf_ns_b128";NmsdkTests::AxoneStudyArtifacts files("AxoneCanonicalStudy/"+id);
    QJsonObject summary{{"kind","axone_canonical_study_observation"},{"schema_version",1},{"id",QString::fromStdString(id)},
        {"complete",false},{"classification_evaluated",false},{"training_attestation_transferred",false}};
    try{
        const QDir root(QString::fromUtf8(NMSDK_AXONE_CORPUS_ROOT));
        const auto configRaw=Read(root.filePath("Bin/Configs/SpikeSamples/StructTrain/AxoneTimeLearner/P6/canonical-pilot-v1/span25_c25pf_ns_b128.json"));
        const auto config=Json(configRaw);Need(config["kind"]==QJsonValue("axone_canonical_study_condition") && config["schema_version"].toInt()==1 &&
            config["id"]==QString::fromStdString(id) && config["frequency_hz"].toInt()==Frequency && config["end_tick"].toInt()==EndTick &&
            config["maximum_training_presentations"].toInt()==128 && config["normalization"]==QJsonValue("synapse_count"),"canonical_frozen_condition_changed");
        files.Write("condition.json",configRaw,false);const auto corpusRaw=Read(root.filePath(config["corpus_workspace_path"].toString()));
        Need(Sha(corpusRaw)==config["corpus_sha256"].toString(),"canonical_corpus_changed");const auto corpus=Json(corpusRaw),target=corpus["target"].toObject();
        const auto reference=config["receiver_reference"].toObject();const auto receiverRaw=Read(QDir(config["data_root"].toString()).filePath(reference["archive_relative"].toString()));
        Need(Sha(receiverRaw)==reference["archive_sha256"].toString(),"canonical_receiver_reference_changed");
        NmsdkTools::PrepareModelArchive(Json(receiverRaw),storage,env,"axone-common-receiver-kernel-v1");
        auto node=dynamic_pointer_cast<NPulseLTZone>(storage->TakeObject("NPLTZone"));Need(bool(node),"canonical_node_factory");
        node->SetEnvironment(env);node->SetGlobalTimeStep(Frequency);node->Threshold=.02;node->ThresholdOff=0.;node->UseSpikeStabilizer=true;
        node->UseLTZIntegtation=true;node->TimeConstant=.00144;node->PulseAmplitude=1.;node->Init();node->Reset();Need(node->IsReady() && node->IsInit(),"canonical_node_init");
        UEPtr<UContainer> image=node;const std::string nodeClass="AxoneCanonicalM4_IntegratedNode";RegisterClassImage(storage,nodeClass,image);storage->ReturnObject(node);
        AxoneNativeModelSpec spec;spec.receiver.frequencyHz=Frequency;spec.receiver.neuronClass=reference["neuron_class"].toString().toStdString();
        spec.receiver.initialIsi=Isi(target);spec.receiver.inputs.assign(4,NativeInitialInput{1,1,86e6});spec.receiver.allocatedCableLengths={1,1,1,1};
        spec.receiver.editPolicy.maximumCableLength=1;spec.nodeLtZoneClass=nodeClass;spec.maximumPresentations=128;
        auto built=ConstructAxoneLearnerModel(*model,spec);Need(built.status==NativeModelBuildStatus::Constructed,"canonical_native_construction_failed");
        b=built.bindings;trainer=built.trainer;built.trainer=0;built.bindings={};Refresh();files.Json("initial-identity.json",InspectAxoneNativeModel(b));
        AxoneManagedTrainingConfig training;training.sourceIsi=Isi(target);training.endTick=EndTick;training.maximumPresentations=128;
        training.maximumDelayTicks=12000;training.normalization=Normalization::SynapseCount;training.maximumSynapses=128;
        training.minimumResistance=8.6e6;training.maximumResistance=860e6;
        training.tolerances.amplitudeAbsolute=0.;training.tolerances.amplitudeRelative=.01;
        training.tolerances.sync=reference["synchronization_tolerance_s"].toDouble();Need(training.tolerances.sync>=.0001,"canonical_missing_measured_tolerance");
        auto& protocol=training.protocol;protocol.schemaVersion=3;protocol.revision="canonical_axone_M4_v1";protocol.sampleId=id;protocol.originStimulusId="pulse0";
        protocol.patternHash=NmsdkTools::CanonicalModelDataSha256(Numbers(training.sourceIsi)).toStdString();protocol.routing=ProbeRouting::AxoneFullBurst;
        for(unsigned i=0;i<4;++i){const auto event="pulse"+std::to_string(i);protocol.inputs.push_back({b.paths[i].id,event});protocol.stimulusIds.push_back(event);}
        protocol.maximumSampleGap=1./Frequency;protocol.stimulusProfile=StimulusProfile{source->GetCompClassName(),1.,.001,double(Frequency),0.,false,false};
        protocol.waveAssignment=WaveAssignmentPolicy::OrderedWholeBurst;protocol.peakSelection=PeakSelectionPolicy::AssignedBurstWave;
        training.onSample=[this](const AxoneNativeSample& raw){const auto& out=zone->Output.GetData();Need(out.GetSize()==1,"canonical_lt_scalar");Sample(raw,zone->Potential.GetData(),out(0,0));};
        trainer->BeginManagedTraining(id,training);unsigned n=0;QJsonArray index;
        while(const auto next=trainer->NextManagedPresentation()){
            Need(n<128,"canonical_training_budget_exceeded");env->GetTime().SetTime(0);model->Reset();StartCsv();trainer->BeginManagedPresentation();Calculate();
            const auto result=trainer->FinishManagedPresentation();const auto name="train"+std::to_string(n++);
            const auto trace=files.Write(name+".csv",QByteArray::fromStdString(csv.str()));NativeProbeResult transport;
            transport.status=result.captureComplete && result.packetPreserved?NativeProbeStatus::Completed:NativeProbeStatus::Rejected;
            transport.prepared=result.evidence.prepared;transport.observation=result.evidence.observation;transport.currentBaseRevision=result.evidence.prepared.baseModelRevision;
            transport.requestedSpecification=result.requestedSpecification;transport.reasons=result.reasons;
            transport.requiresFreshVerification=!result.captureComplete || !result.packetPreserved || !result.evidence.observation.valid;
            const auto evidence=files.Json(name+".json",QJsonObject{{"purpose",QString::fromStdString(next->purpose)},
                {"evidence",EncodeNativeProbeEvidence(transport)},{"identity",result.identity},{"integration_admission",result.integrationAdmission},
                {"tree_model_identity",result.treeModelIdentity},{"receiver_model_identity",result.receiverModelIdentity},
                {"capture_complete",result.captureComplete},{"packet_preserved",result.packetPreserved}});
            index.append(QJsonObject{{"id",QString::fromStdString(name)},{"phase","Train"},{"trace",trace},{"evidence",evidence}});
            Need(sampled==EndTick+1 && result.captureComplete,"canonical_incomplete_training_capture");CheckSource(target,result.sourceEvents);
        }
        const auto report=trainer->ManagedTrainingReport();const bool trained=trainer->IsTrained();const auto trainingBytes=QJsonDocument(report).toJson();
        files.Write("training.json",trainingBytes);summary["training_complete"]=trained;summary["training_state"]=report["state"];
        summary["training_presentations"]=int(n);Need(n>0 && report["actual_presentations"].toInt()==int(n),"canonical_training_count_mismatch");
        const auto before=InspectAxoneNativeModel(b);trainer->CancelSession("canonical_freeze");model->DelComponent("Trainer",true);trainer=0;
        env->GetTime().SetTime(0);model->Init();model->Reset();auto permitted=before;permitted["root_order"]=QJsonArray{"DatasetMatrix","Axon","Neuron"};
        Need(InspectAxoneNativeModel(b)==permitted,"canonical_detach_changed_physics");
        const QJsonObject lineage{{"run_id",QString::fromStdString(id)},{"training_report_sha256",Sha(trainingBytes)}};
        const auto learned=NmsdkTools::ExportAxoneNetworkArchive(b,lineage);files.Json("learned-archive.json",learned);ColdImport(learned);
        QJsonArray calibrationRows;calibrationRows.append(target);for(const auto& r:corpus["calibration_foils"].toArray())calibrationRows.append(r);
        Need(calibrationRows.size()==17,"canonical_calibration_inventory");
        {
            AxoneThresholdCalibrationConfig c;c.runId=id+"/cal";c.trainingPatternHash=protocol.patternHash;c.maximumPresentations=51;
            c.minimumThreshold=1e-9;c.maximumThreshold=1.;c.window.anchor=CalibrationAnchor::LastStimulus;c.window.beginOffset=0.;
            c.window.endOffset.reset();c.window.rejectTargetOutsideWindow=true;c.onSample=Sink();
            for(const auto& row:calibrationRows)c.trials.push_back(Request(row.toObject(),id+"/cal-template",row.toObject()["id"].toString().toStdString()));
            AxoneThresholdCalibration calibration(b,c);unsigned count=0;std::vector<QString> observationHashes;
            while(const auto next=calibration.Next()){
                Need(count<51,"canonical_calibration_budget_exceeded");auto row=calibrationRows[0].toObject();bool found=false;
                for(const auto& r:calibrationRows)if(r.toObject()["id"].toString().toStdString()==next->request.sampleId){row=r.toObject();found=true;break;}
                Need(found,"canonical_unexpected_calibration_sample");Prepare(next->request);calibration.Begin();Calculate([&]{return calibration.Observe();});
                auto result=calibration.Finish();observationHashes.push_back(NmsdkTools::CanonicalModelDataSha256(NativeRecognitionTrialJson(result.observation)));
                index.append(Record(files,"cal"+std::to_string(count++),next->purpose,row,result));
            }
            Prepare(Request(target,id+"/cal-restore","target"));auto calibrationReport=calibration.Report();const auto journal=calibrationReport["journal"].toArray();
            Need(journal.size()==int(observationHashes.size()),"canonical_calibration_journal_inventory");QJsonArray references;
            for(int i=0;i<journal.size();++i){const auto entry=journal[i].toObject();Need(NmsdkTools::CanonicalModelDataSha256(entry["observation"])==observationHashes[i],"canonical_calibration_archive_mismatch");
                references.append(QJsonObject{{"id","cal"+QString::number(i)},{"purpose",entry["purpose"]},{"threshold",entry["threshold"]},{"observation_sha256",observationHashes[i]}});}
            calibrationReport.remove("journal");calibrationReport["external_observation_index"]=references;
            calibrationReport["full_journal_retained_in_primary_window_files"]=true;files.Json("calibration.json",calibrationReport);
            summary["calibration_complete"]=calibration.Confirmed();summary["calibration_state"]=calibrationReport["state"];
            summary["calibration_presentations"]=int(count);if(calibration.Confirmed())Need(calibration.ExportReady(),"canonical_calibrated_boundary_not_ready");
        }
        const auto calibrated=NmsdkTools::ExportAxoneNetworkArchive(b,lineage);files.Json("evaluation-archive.json",calibrated);ColdImport(calibrated);
        const auto frozen=InspectAxoneNativeModel(b);const double threshold=zone->Threshold.GetData();summary["evaluation_threshold"]=threshold;
        QByteArray firstTarget;QJsonArray testRows;testRows.append(target);for(const auto& row:corpus["independent_test_foils"].toArray())testRows.append(row);
        Need(testRows.size()==257,"canonical_independent_test_inventory");
        auto evaluate=[&](const QJsonObject& row,const std::string& name,const std::string& phase){
            auto q=Request(row,id+"/"+phase,name);Prepare(q);AxoneRecognitionCapture capture;capture.Begin(b,q,Sink());Calculate([&]{return capture.Observe();});
            const auto result=capture.Finish();index.append(Record(files,name,phase,row,result));const auto current=InspectAxoneNativeModel(b);
            Need(current["tree_sha256"]==frozen["tree_sha256"] && current["receiver_sha256"]==frozen["receiver_sha256"] && zone->Threshold.GetData()==threshold,
                "canonical_test_modified_frozen_model");return QByteArray::fromStdString(csv.str());};
        for(int i=0;i<testRows.size();++i){auto raw=evaluate(testRows[i].toObject(),"test"+std::to_string(i),"independent_Test");if(i==0)firstTarget=raw;}
        const auto historical=corpus["historical_matrix"].toArray();Need(historical.size()==8,"canonical_historical_inventory");
        for(int i=0;i<historical.size();++i)evaluate(historical[i].toObject(),"historical"+std::to_string(i),"historical_matrix");
        ColdImport(calibrated);const auto replay=evaluate(target,"target-replay","cold_target_replay");
        Need(firstTarget==replay,"canonical_cold_replay_not_bitwise_equal");summary["cold_target_replay_all_samples_equal"]=true;
        summary["complete"]=true;summary["index"]=index;summary["independent_test_windows"]=257;summary["historical_windows"]=8;
        summary["logger_system_mask"]=double(logger->GetDebugSysEventsMask());summary["logger_debug_enabled"]=logger->GetDebugMode();
        summary["scientific_verdict"]=QJsonValue();files.Finish(summary);
    }catch(const std::exception& error){summary["failure"]=QString::fromUtf8(error.what());files.Finish(summary);throw;}
}
}

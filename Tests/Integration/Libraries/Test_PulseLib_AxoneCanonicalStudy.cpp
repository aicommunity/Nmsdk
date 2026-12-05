#include <gtest/gtest.h>
#include "TimeLearner/AxoneNativeModelBuilder.h"
#include "TimeLearner/AxoneNetworkArchive.h"
#include "TimeLearner/AxoneThresholdCalibration.h"
#include "TimeLearner/AxoneLocalTraining.h"
#include "TimeLearner/ProbeEvidenceJson.h"
#include "NPulseLTZone.h"
#include "../../../Rdk/Core/Engine/UClassImageRegistry.h"
#include "../../../Rdk/Core/Engine/UExceptionLogger.h"
#include "../Support/ConsoleLikeInit.h"
#include "../Support/AxoneStudyArtifacts.h"
#include "../Support/AxoneMainTrainingPlan.h"
#include "../Support/AxoneLocalEvaluationPlan.h"
#include "../Support/AxoneJsonIdentitySnapshot.h"
#include "../Support/AxoneEvaluationLineage.h"
#include "../Support/AxoneTrainingLineage.h"
#include "NPulseMembrane.h"
#include "NPulseChannel.h"
#include <QJsonArray>
#include <QJsonDocument>
#include <QFile>
#include <QDir>
#include <QtEndian>
#include <cmath>
#include <cstring>
#include <iomanip>
#include <locale>
#include <limits>
#include <map>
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

// P5 reuses the accepted complete-window recorder. These conditions measure
// training only; the prospective Cal/Test corpus is never opened here.
class AxoneLocalM4Study:public AxoneCanonicalStudy,public ::testing::WithParamInterface<std::string> {
protected:
    AxoneLocalFeedbackBindings feedback;
    QJsonObject coldInitialization;
    std::ostringstream feedbackCsv;
    bool AllSpans()const{return GetParam().rfind("span",0)==0;}
    QString ConditionPath()const{return "Bin/Configs/SpikeSamples/StructTrain/AxoneTimeLearner/P5/"+
        QString(AllSpans()?"all-spans-local-m4-runtime-v1/":"local-m4-v1/")+QString::fromStdString(GetParam())+".json";}
    QJsonObject ReadCondition(const QDir& root,QByteArray& raw){
        raw=Read(root.filePath(ConditionPath()));auto c=Json(raw);
        Need(c["schema_version"].toInt()==1 && c["id"].toString()==QString::fromStdString(GetParam()) &&
            c["frequency_hz"].toInt()==int(Frequency) && c["end_tick"].toInt()==int(EndTick) &&
            c["maximum_delay_ticks"].toInt()==12000,"p5_frozen_condition_changed");
        if(!AllSpans()){Need(c["kind"]==QJsonValue("axone_local_m4_condition"),"p5_pilot_condition_kind");return c;}
        Need(c["kind"]==QJsonValue("axone_all_spans_local_m4_condition") &&
            c["runtime_execution_allowed"]==QJsonValue(true),"p5_all_spans_source_is_not_executable");
        const auto record=c["source_configuration_record"].toObject();
        const auto path="Bin/Configs/SpikeSamples/StructTrain/AxoneTimeLearner/P5/all-spans-local-m4-source-v1/"+
            QString::fromStdString(GetParam())+".json";
        Need(record["workspace_path"].toString()==path,"p5_all_spans_source_path_changed");const auto declaredRaw=Read(root.filePath(path));
        Need(record["bytes"].toDouble()==declaredRaw.size() && record["sha256"].toString()==Sha(declaredRaw),"p5_all_spans_source_bytes_changed");
        const auto declared=Json(declaredRaw);auto projected=c;
        for(const auto& key:{"source_configuration_record","cold_initialization_reference","expected_teacher_front_ticks","runtime_contract_id"})projected.remove(key);
        projected["kind"]=declared["kind"];projected["runtime_execution_allowed"]=false;
        Need(projected==declared && declared["runtime_execution_allowed"]==QJsonValue(false),"p5_all_spans_runtime_changed_physical_inputs");
        const auto reference=c["cold_initialization_reference"].toObject();const auto relative=reference["analysis_pointer_archive_relative"].toString();
        Need(relative.startsWith("Seals/cold-feedback-full-") && relative.endsWith("-analysis-01/pointer.archive.json") &&
            !relative.contains("..") && !relative.contains('\\'),"p5_all_spans_cold_reference_path");
        const auto pointerRaw=Read(QDir(c["data_root"].toString()).filePath(relative));const auto pointer=Json(pointerRaw);
        Need(Sha(pointerRaw)==reference["analysis_pointer_sha256"].toString() && pointer["archive_id"]==c["archive_id"] &&
            pointer["volume_serial"]==QJsonValue("CC129017") &&
            pointer["status"].toObject()["role"]==QJsonValue("analysis") &&
            pointer["status"].toObject()["analysis_complete"]==QJsonValue(true),"p5_all_spans_cold_reference_not_accepted");
        return c;
    }
    template<class T> UEPtr<T> Attach(const std::string& klass,const std::string& name){
        auto value=dynamic_pointer_cast<T>(storage->TakeObject(klass));Need(bool(value),"p5_factory_missing");
        value->Name=name;value->SetEnvironment(env);value->UnInit();value->SetGlobalTimeStep(Frequency);UEPtr<UContainer> root=value.Get();
        Need(model->AddComponent(root)!=ForbiddenId,"p5_attach_failed");return value;
    }
    QJsonArray Ticks(){QJsonArray out;for(const auto& path:b.paths){
        const auto leaf=b.tree->GetPortComponent(path.port);Need(bool(leaf),"p5_missing_leaf");
        const auto delay=leaf->GetComponentL<NAxoneDelay>("Delay1",true);Need(bool(delay),"p5_missing_delay");
        out.append(int(std::floor(delay->DelayTime.GetData()*Frequency)));}return out;}
    QJsonArray History(UEPtr<NPulseGeneratorTransit> generator){
        QJsonArray out;const auto& history=generator->OutputPulseTimes.GetData();Need(history.GetRows()==1,"p5_history_shape");
        for(int i=0;i<history.GetCols();++i)out.append(history(0,i));return out;
    }
    void AddFeedback(const QJsonObject& c){
        Need(model->IsReady() && model->IsInit(),"p5_feedback_requires_initialized_feedforward_graph");
        const auto datasetIdentity=b.dataset->ObserveIdentity(),sourceIdentity=source->ObserveIdentity();
        const auto treeIdentity=b.tree->ObserveIdentity(),receiverIdentity=b.receiver->ObserveIdentity();
        auto expected=InspectAxoneNativeModel(b);
        const bool teacher=c["method"]==QJsonValue("physical_teacher");
        if(teacher){auto data=Attach<NDatasetMatrix>("NDatasetMatrix","Teacher");feedback.teacherDataset=data;
            data->NumFeatures=1;data->NumSamples=1;data->MaxSpikesPerFeature=1;data->PulseGeneratorClassName="NPulseGeneratorTransit";
            MDMatrix<double> matrix;matrix.Assign(1,1,c["teacher_first_isi_s"].toDouble());MDMatrix<int> classes;classes.Assign(1,1,1);
            data->MatrixData=matrix;data->MatrixClasses=classes;data->Iteration=0;data->TimeGeneration=2.;data->Build();
            data->StateGeneration=2;data->Delay=2.;data->LoopSamples=false;data->AdvanceSampleAfterBurst=false;
            auto generator=data->GetComponentL<NPulseGeneratorTransit>("Generator1",true);Need(bool(generator),"p5_teacher_generator_missing");
            generator->Amplitude=1.;generator->PulseLength=.001;generator->FrequencyDeviation=0.;generator->UseTransitSignal=false;generator->UsePatternOutput=false;
        }
        for(unsigned i=0;i<4;++i){const auto name="Feedback"+std::to_string(i+1);auto route=Attach<NAxoneDelay>("NAxoneDelay",name);
            route->DelayTime=c["feedback_delay_s"].toDouble();route->Build();feedback.routes.push_back(route);
            Need(model->CreateLink(teacher?"Teacher.Generator1":"Neuron","Output",name,"Input"),"p5_feedback_link_failed");}
        Need(model->SetComponentPosition("Trainer",model->GetNumComponents()-1),"p5_trainer_last_required");
        // ConstructAxoneLearnerModel has already initialized the root. Init()
        // of that root returns immediately and cannot initialize late children.
        const auto marker=model->OperationFailureSequence();QJsonArray newRoots;
        if(teacher){newRoots.append(QString::fromStdString(feedback.teacherDataset->GetName()));feedback.teacherDataset->Init();
            Need(feedback.teacherDataset->IsReady() && feedback.teacherDataset->IsInit(),"p5_teacher_initialization_failed");}
        for(const auto& route:feedback.routes){newRoots.append(QString::fromStdString(route->GetName()));route->Init();
            Need(route->IsReady() && route->IsInit() && route->GetTimeStep()==Frequency,"p5_feedback_initialization_failed");}
        Need(!model->HasOperationFailureSince(marker) && datasetIdentity.IsCurrent() && sourceIdentity.IsCurrent() &&
            treeIdentity.IsCurrent() && receiverIdentity.IsCurrent(),"p5_late_feedback_reinitialized_feedforward_nodes");
        const auto actual=InspectAxoneNativeModel(b);expected["root_order"]=actual["root_order"];
        Need(actual==expected,"p5_late_feedback_changed_feedforward_physics");
        coldInitialization={{"root_was_already_initialized",true},{"new_feedback_roots",newRoots},
            {"new_roots_initialized_explicitly",true},{"feedforward_identities_preserved",true},{"feedforward_physics_preserved",true}};
    }
    QJsonObject ConstructCold(const QJsonObject& c){
        const auto reference=c["receiver_reference"].toObject();
        const auto archiveRaw=Read(QDir(c["data_root"].toString()).filePath(reference["archive_relative"].toString()));
        Need(Sha(archiveRaw)==reference["archive_sha256"].toString(),"p5_receiver_reference_changed");
        NmsdkTools::PrepareModelArchive(Json(archiveRaw),storage,env,"axone-common-receiver-kernel-v1");
        const std::string nodeClass="AxoneCanonicalM4_IntegratedNode";
        if(!storage->CheckClass(nodeClass)){auto node=dynamic_pointer_cast<NPulseLTZone>(storage->TakeObject("NPLTZone"));Need(bool(node),"p5_node_factory");
            node->SetEnvironment(env);node->SetGlobalTimeStep(Frequency);node->Threshold=.02;node->ThresholdOff=0.;node->UseSpikeStabilizer=true;
            node->UseLTZIntegtation=true;node->TimeConstant=.00144;node->PulseAmplitude=1.;node->Init();node->Reset();
            UEPtr<UContainer> image=node.Get();RegisterClassImage(storage,nodeClass,image);storage->ReturnObject(node);}
        std::vector<double> isi;for(const auto& value:c["source_isi_s"].toArray())isi.push_back(value.toDouble());Need(isi.size()==4,"p5_four_source_events_required");
        const unsigned maximum=unsigned(c["maximum_presentations"].toInt());const bool managed=c["method"]==QJsonValue("managed");
        AxoneNativeModelSpec spec;spec.receiver.frequencyHz=Frequency;spec.receiver.neuronClass=reference["neuron_class"].toString().toStdString();
        spec.receiver.initialIsi=isi;spec.receiver.inputs.assign(4,NativeInitialInput{1,1,86e6});spec.receiver.allocatedCableLengths={1,1,1,1};
        spec.receiver.editPolicy.maximumCableLength=1;spec.nodeLtZoneClass=nodeClass;spec.maximumPresentations=maximum;
        auto built=ConstructAxoneLearnerModel(*model,spec);Need(built.status==NativeModelBuildStatus::Constructed,"p5_cold_construction_failed");
        b=built.bindings;trainer=built.trainer;built.trainer=0;built.bindings={};Refresh();
        const auto initial=c["initial_delay_ticks"].toArray();Need(initial.size()==4,"p5_initial_delay_shape");
        for(unsigned i=0;i<4;++i){auto delay=b.tree->GetPortComponent(b.paths[i].port)->GetComponentL<NAxoneDelay>("Delay1",true);
            Need(bool(delay),"p5_initial_delay_missing");delay->DelayTime=double(initial[int(i)].toInt())/Frequency;delay->Build();}
        trainer->ControllerVersion=managed?2:3;trainer->MaximumPresentations=int(maximum);if(!managed)AddFeedback(c);
        const auto marker=model->OperationFailureSequence();model->Init();model->Reset();
        Need(!model->HasOperationFailureSince(marker) && model->IsReady() && model->IsInit() && Ticks()==initial,"p5_initial_readback_failed");
        return NmsdkTools::IdentifyModel(model.Get());
    }
    void StartLocalCsv(){feedbackCsv.str("");feedbackCsv.clear();feedbackCsv.imbue(std::locale::classic());
        feedbackCsv<<std::setprecision(17)<<"tick,time,feedback_origin,feedback1,feedback2,feedback3,feedback4\n";}
    void LocalSample(const AxoneLocalSample& sample){
        const auto& out=zone->Output.GetData();Need(out.GetSize()==1 && sample.feedback.size()==4,"p5_local_sample_shape");
        Sample(sample.physical,zone->Potential.GetData(),out(0,0));
        feedbackCsv<<sample.physical.tick<<','<<sample.physical.time<<','<<sample.feedbackOrigin;
        for(double x:sample.feedback){Need(std::isfinite(x),"p5_nonfinite_feedback");feedbackCsv<<','<<x;}feedbackCsv<<'\n';
    }
    VerificationProtocol Protocol(const QJsonObject& c){
        VerificationProtocol p;p.schemaVersion=3;p.routing=ProbeRouting::AxoneFullBurst;
        p.revision=AllSpans()?"p5_all_spans_local_m4_v1":"p5_local_m4_v1";
        p.sampleId=GetParam();p.originStimulusId="pulse0";
        std::vector<double> isi;for(const auto& value:c["source_isi_s"].toArray())isi.push_back(value.toDouble());
        p.patternHash=NmsdkTools::CanonicalModelDataSha256(Numbers(isi)).toStdString();p.maximumSampleGap=1./Frequency;
        p.stimulusProfile=StimulusProfile{source->GetCompClassName(),1.,.001,double(Frequency),0.,false,false};
        for(unsigned i=0;i<4;++i){const auto stimulus="pulse"+std::to_string(i);p.inputs.push_back({b.paths[i].id,stimulus});p.stimulusIds.push_back(stimulus);}
        p.waveAssignment=WaveAssignmentPolicy::OrderedWholeBurst;p.peakSelection=PeakSelectionPolicy::AssignedBurstWave;return p;
    }
};
TEST_P(AxoneLocalM4Study, ConstructsCompleteColdGraphWithoutCalculation){
    NmsdkTests::AxoneStudyArtifacts files(std::string(AllSpans()?"AxoneAllSpansLocalM4Initialization/":"AxoneLocalM4Initialization/")+GetParam());
    QJsonObject summary{{"kind","axone_local_m4_initialization_observation"},{"schema_version",1},
        {"id",QString::fromStdString(GetParam())},{"complete",false},{"model_calculate_calls",0},{"training_performed",false}};
    try{
        const QDir root(QString::fromUtf8(NMSDK_AXONE_CORPUS_ROOT));
        QByteArray raw;const auto c=ReadCondition(root,raw);if(AllSpans())summary["span_ms"]=c["span_ms"];
        const auto time=env->GetTime().GetTime();const auto seconds=env->GetTime().GetDoubleTime();
        const auto identity=ConstructCold(c);
        summary["time_before_s"]=seconds;summary["time_after_s"]=env->GetTime().GetDoubleTime();
        summary["physical_samples_observed"]=double(sampled);
        files.Write("condition.json",raw,false);files.Json("initial-model.json",identity);files.Json("cold-initialization.json",coldInitialization);
        Need(identity["valid"]==QJsonValue(true) && identity["diagnostics"].toArray().isEmpty(),"p5_cold_graph_invalid");
        Need(env->GetTime().GetTime()==time && sampled==0,"p5_cold_construction_calculated_or_advanced_time");
        if(c["method"]!=QJsonValue("managed"))Need(coldInitialization["new_feedback_roots"].toArray().size()==
            (c["method"]==QJsonValue("physical_teacher")?5:4) &&
            coldInitialization["feedforward_identities_preserved"]==QJsonValue(true),"p5_cold_feedback_coverage");
        files.Json("initial-feedforward.json",InspectAxoneNativeModel(b));summary["complete"]=true;files.Finish(summary);
    }catch(const std::exception& error){summary["failure"]=QString::fromUtf8(error.what());files.Finish(summary);throw;}
}
TEST_P(AxoneLocalM4Study, MeasuresEveryLocalEventAndExportsTheFinalFrozenGraph){
    NmsdkTests::AxoneStudyArtifacts files(std::string(AllSpans()?"AxoneAllSpansLocalM4/":"AxoneLocalM4/")+GetParam());
    QJsonObject summary{{"kind","axone_local_m4_training_observation"},{"schema_version",1},{"id",QString::fromStdString(GetParam())},
        {"complete",false},{"classification_evaluated",false},{"training_attestation_transferred",false}};
    try{
        const QDir root(QString::fromUtf8(NMSDK_AXONE_CORPUS_ROOT));
        QByteArray conditionRaw;const auto c=ReadCondition(root,conditionRaw);if(AllSpans())summary["span_ms"]=c["span_ms"];
        files.Write("condition.json",conditionRaw,false);
        std::vector<double> isi;for(const auto& value:c["source_isi_s"].toArray())isi.push_back(value.toDouble());Need(isi.size()==4,"p5_four_source_events_required");
        const unsigned maximum=unsigned(c["maximum_presentations"].toInt());const bool managed=c["method"]==QJsonValue("managed");
        const auto initialIdentity=ConstructCold(c);files.Json("initial-model.json",initialIdentity);
        Need(initialIdentity["valid"].toBool(),"p5_invalid_initial_graph");
        files.Json("cold-initialization.json",coldInitialization);files.Json("initial-feedforward.json",InspectAxoneNativeModel(b));
        const auto protocol=Protocol(c);const VerificationTolerances tolerance{0.,.01,.0001};
        if(managed){AxoneManagedTrainingConfig config;config.protocol=protocol;config.sourceIsi=isi;config.endTick=EndTick;
            config.maximumPresentations=maximum;config.maximumDelayTicks=12000;config.normalization=Normalization::SynapseCount;
            config.maximumSynapses=1;config.minimumResistance=86e6;config.maximumResistance=86e6;config.tolerances=tolerance;
            config.onSample=[this](const AxoneNativeSample& sample){const auto& out=zone->Output.GetData();Need(out.GetSize()==1,"p5_lt_scalar");
                Sample(sample,zone->Potential.GetData(),out(0,0));};trainer->BeginManagedTraining(GetParam(),config);
        }else{AxoneLocalTrainingConfig config;config.protocol=protocol;config.sourceIsi=isi;config.endTick=EndTick;config.maximumPresentations=maximum;
            config.maximumDelayTicks=12000;config.learningPresentations=unsigned(c["learning_presentations"].toInt());config.plasticityEnabled=c["plasticity_enabled"].toBool();
            config.feedbackMode=c["method"]==QJsonValue("physical_teacher")?AxoneLocalFeedbackMode::PhysicalTeacher:AxoneLocalFeedbackMode::ReceiverActivity;
            config.teacherFirstIsi=c["teacher_first_isi_s"].toDouble();config.tolerances=tolerance;const auto rule=c["rule"].toObject();
            config.rules.assign(4,AxoneLocalTimingParameters{rule["trace_time_constant_s"].toDouble(),rule["learning_rate_s"].toDouble(),
                rule["desired_lead_s"].toDouble(),rule["declared_feedback_latency_s"].toDouble()});
            config.onSample=[this](const AxoneLocalSample& sample){LocalSample(sample);};trainer->BeginLocalTraining(GetParam(),feedback,config);
        }
        unsigned n=0;QJsonArray index;while(true){
            std::string purpose;std::size_t input=0;
            if(managed){const auto next=trainer->NextManagedPresentation();if(!next)break;purpose=next->purpose;input=next->inputIndex;}
            else{const auto next=trainer->NextLocalPresentation();if(!next)break;purpose=next->purpose;input=next->inputIndex;}
            Need(n<maximum,"p5_presentation_limit_exceeded");env->GetTime().SetTime(0);model->Reset();StartCsv();StartLocalCsv();const auto before=Ticks();
            if(managed)trainer->BeginManagedPresentation();else trainer->BeginLocalPresentation();Calculate();
            const auto result=managed?trainer->FinishManagedPresentation():trainer->FinishLocalPresentation();const auto name="train"+std::to_string(n++);
            NativeProbeResult transport;transport.status=result.captureComplete && result.packetPreserved?NativeProbeStatus::Completed:NativeProbeStatus::Rejected;
            transport.prepared=result.evidence.prepared;transport.observation=result.evidence.observation;transport.currentBaseRevision=result.evidence.prepared.baseModelRevision;
            transport.requestedSpecification=result.requestedSpecification;transport.reasons=result.reasons;
            transport.requiresFreshVerification=!result.captureComplete || !result.packetPreserved || !result.evidence.observation.valid;
            const auto trace=files.Write(name+".csv",QByteArray::fromStdString(csv.str()));
            QJsonObject metadata{{"purpose",QString::fromStdString(purpose)},{"input_index",int(input)},{"evidence",EncodeNativeProbeEvidence(transport)},
                {"identity",result.identity},{"integration_admission",result.integrationAdmission},{"tree_model_identity",result.treeModelIdentity},
                {"receiver_model_identity",result.receiverModelIdentity},{"capture_complete",result.captureComplete},{"packet_preserved",result.packetPreserved},
                {"delay_before_ticks",before},{"delay_after_ticks",Ticks()},{"source_history",History(source)},
                {"source_history_scope","native_cache_at_window_end"}};
            if(feedback.teacherDataset){metadata["teacher_history"]=History(feedback.teacherDataset->GetComponentL<NPulseGeneratorTransit>("Generator1",true));
                metadata["teacher_history_scope"]="native_cache_at_window_end";}
            const auto evidence=files.Json(name+".json",metadata);QJsonObject row{{"id",QString::fromStdString(name)},{"phase","Train"},{"trace",trace},{"evidence",evidence}};
            if(!managed)row["feedback_trace"]=files.Write(name+"-feedback.csv",QByteArray::fromStdString(feedbackCsv.str()));index.append(row);
            Need(sampled==EndTick+1 && result.captureComplete,"p5_incomplete_raw_training_window");
            CheckSource(QJsonObject{{"expected_source_ticks",c["expected_source_ticks"]}},result.sourceEvents);
        }
        const auto report=managed?trainer->ManagedTrainingReport():trainer->LocalTrainingReport();const bool trained=trainer->IsTrained();
        const auto reportRaw=QJsonDocument(report).toJson();files.Write("training.json",reportRaw);Need(n>0 && report["actual_presentations"].toInt()==int(n),"p5_actual_count_mismatch");
        summary["training_complete"]=trained;summary["training_state"]=report["state"];summary["training_presentations"]=int(n);
        summary["final_delay_ticks"]=Ticks();summary["index"]=index;
        // The accepted frozen Train archive retains Ns=1 and Rs=86 MOhm
        // on every receiving bank. Its delays form a positive control here;
        // the local trainer still needs its own fresh certificate.
        if(c["role"]==QJsonValue("prealigned_frozen_control"))Need(trained && n==9,"p5_prealigned_control_not_fresh_exact");
        const auto before=InspectAxoneNativeModel(b);trainer->CancelSession("p5_freeze");model->DelComponent("Trainer",true);trainer=0;
        for(unsigned i=0;i<feedback.routes.size();++i){const auto name="Feedback"+std::to_string(i+1);
            Need(model->BreakLink(feedback.teacherDataset?"Teacher.Generator1":"Neuron","Output",name,"Input"),"p5_feedback_unlink_failed");
            feedback.routes[i]->Input.DetachFrom();model->DelComponent(name,true);}feedback.routes.clear();
        if(feedback.teacherDataset){model->DelComponent("Teacher",true);feedback.teacherDataset=0;}
        model->Init();model->Reset();auto permitted=before;permitted["root_order"]=QJsonArray{"DatasetMatrix","Axon","Neuron"};
        Need(InspectAxoneNativeModel(b)==permitted,"p5_freeze_modified_feedforward_model");
        files.Json("final-feedforward.json",InspectAxoneNativeModel(b));
        const auto frozen=NmsdkTools::ExportAxoneNetworkArchive(b,QJsonObject{{"run_id",QString::fromStdString(GetParam())},{"training_report_sha256",Sha(reportRaw)}});
        files.Json("evaluation-source-archive.json",frozen);
        summary["complete"]=true;summary["prospective_corpus_workspace_path"]=c["evaluation_corpus_workspace_path"];
        summary["prospective_corpus_sha256"]=c["evaluation_corpus_sha256"];summary["scientific_verdict"]=QJsonValue();files.Finish(summary);
    }catch(const std::exception& error){summary["failure"]=QString::fromUtf8(error.what());files.Finish(summary);throw;}
}
INSTANTIATE_TEST_SUITE_P(P5LocalM4,AxoneLocalM4Study,::testing::Values(
    "uniform_managed","uniform_teacher_plastic","uniform_teacher_frozen","uniform_activity_plastic","uniform_activity_frozen",
    "hetero_managed","hetero_teacher_plastic","hetero_teacher_frozen","hetero_activity_plastic","hetero_activity_frozen","aligned_teacher_frozen"),
    [](const ::testing::TestParamInfo<std::string>& info){return info.param;});

static std::vector<std::string> AllSpanLocalM4CaseIds(){
    std::vector<std::string> ids;
    for(unsigned span:{25u,50u,100u,200u,480u})for(const auto method:{"uniform_managed","uniform_teacher_plastic","uniform_teacher_frozen",
        "uniform_activity_plastic","uniform_activity_frozen","hetero_managed","hetero_teacher_plastic","hetero_teacher_frozen",
        "hetero_activity_plastic","hetero_activity_frozen"})ids.push_back("span"+std::to_string(span)+"_"+method);
    return ids;
}
INSTANTIATE_TEST_SUITE_P(P5AllSpansLocalM4,AxoneLocalM4Study,::testing::ValuesIn(AllSpanLocalM4CaseIds()),
    [](const ::testing::TestParamInfo<std::string>& info){return info.param;});

class AxoneLocalM4Evaluation:public AxoneCanonicalStudy,public ::testing::WithParamInterface<std::string> {
protected:
    bool AllSpans()const{return GetParam().rfind("span",0)==0;}
    QByteArray Declared(const QDir& root,const QJsonObject& record){
        const auto path=record["workspace_path"].toString();
        Need(path.startsWith("Bin/Configs/SpikeSamples/StructTrain/AxoneTimeLearner/") && QDir::cleanPath(path)==path &&
            !path.contains("..") && !path.contains('\\'),"all_span_eval_declared_path");
        const auto raw=Read(root.filePath(path));Need(raw.size()==record["canonical_lf_bytes"].toInt() &&
            Sha(raw)==record["canonical_lf_sha256"].toString(),"all_span_eval_declared_bytes_changed");return raw;
    }
    QByteArray ParentPayload(const QDir& data,const QJsonObject& record){
        const auto relative=record["data_relative_path"].toString();
        Need(!relative.isEmpty() && !QDir::isAbsolutePath(relative) && QDir::cleanPath(relative)==relative &&
            !relative.startsWith("../") && relative!="..","m4_eval_parent_path_invalid");
        const auto stored=Read(data.filePath(relative));
        Need(stored.size()==record["stored_bytes"].toInt() && Sha(stored)==record["stored_sha256"].toString() &&
            record["encoding"]==QJsonValue("qt-qcompress-zlib-v1") && record["raw_bytes"].toDouble()>0. &&
            record["raw_bytes"].toDouble()<=512*1024*1024,"m4_eval_parent_stored_payload_changed");
        Need(stored.size()>4 && qFromBigEndian<quint32>(reinterpret_cast<const uchar*>(stored.constData()))==quint32(record["raw_bytes"].toInt()),
            "m4_eval_parent_compression_header_changed");
        const auto raw=qUncompress(stored);
        Need(raw.size()==record["raw_bytes"].toInt() && Sha(raw)==record["raw_sha256"].toString(),"m4_eval_parent_raw_payload_changed");return raw;
    }
};
TEST_P(AxoneLocalM4Evaluation, ImportsCalibratesAndEvaluatesEveryDeclaredOutcome){
    NmsdkTests::AxoneStudyArtifacts files(std::string(AllSpans()?"AxoneAllSpansLocalM4Evaluation/":"AxoneLocalM4Evaluation/")+GetParam());
    QJsonObject summary{{"kind","axone_local_m4_evaluation_observation"},{"schema_version",1},{"id",QString::fromStdString(GetParam())},
        {"complete",false},{"classification_evaluated",false},{"training_attestation_transferred",false}};
    try{
        const QDir root(QString::fromUtf8(NMSDK_AXONE_CORPUS_ROOT));const auto base="Bin/Configs/SpikeSamples/StructTrain/AxoneTimeLearner/";
        const auto conditionRaw=Read(root.filePath(QString::fromLatin1(base)+
            (AllSpans()?"P6/all-spans-local-m4-evaluation-v5/":"P6/local-m4-evaluation-v1/")+QString::fromStdString(GetParam())+".json"));
        const auto condition=Json(conditionRaw);
        if(AllSpans()){
            NmsdkTests::AxoneLocalEvaluationPlan::Runtime(condition);
            const auto training=Json(Declared(root,condition["training_source_configuration_record"].toObject()));
            const auto corpus=Json(Declared(root,condition["corpus_record"].toObject()));
            NmsdkTests::AxoneLocalEvaluationPlan::Design(condition,training,corpus);
            Need(Declared(root,condition["training_condition_record"].toObject()).size()>0,"all_span_eval_training_condition_missing");
        }
        Need(condition["kind"]==QJsonValue(AllSpans()?"axone_all_spans_local_m4_evaluation_condition":"axone_local_m4_evaluation_condition") &&
            condition["schema_version"].toInt()==1 && condition["id"]==QString::fromStdString(GetParam()) &&
            condition["frequency_hz"].toInt()==int(Frequency) && condition["end_tick"].toInt()==int(EndTick),"m4_eval_frozen_condition_changed");
        files.Write("condition.json",conditionRaw,false);
        const auto inputRaw=Read(root.filePath(condition["training_inputs_workspace_path"].toString()));const auto inputs=Json(inputRaw);
        if(AllSpans())Need(inputRaw==Declared(root,condition["training_inputs_record"].toObject()),"all_span_eval_training_inputs_changed");
        const auto trainingProtocol=AllSpans()?"P5-all-spans-local-m4-training-span"+QString::number(condition["span_ms"].toInt())+"-v1":QString("P5-local-m4-training-v1");
        Need(inputs["kind"]==QJsonValue(AllSpans()?"axone_all_spans_local_m4_evaluation_inputs":"axone_local_m4_evaluation_inputs") && inputs["schema_version"].toInt()==1 &&
            inputs["training_protocol_id"]==QJsonValue(trainingProtocol) && inputs["parent_analysis_complete"]==QJsonValue(true) &&
            inputs["cases"].toArray().size()==(AllSpans()?10:11),"m4_eval_bound_training_inputs_required");
        const QDir data(condition["data_root"].toString());
        const auto nativePointer=Json(Read(data.filePath(inputs["native_pointer_relative"].toString())));
        const auto analysisPointer=Json(Read(data.filePath(inputs["analysis_pointer_relative"].toString())));
        Need(nativePointer["manifest"].toObject()["sha256"]==inputs["native_manifest_sha256"] &&
            nativePointer["status"].toObject()["native_checks_passed"].toBool() &&
            analysisPointer["manifest"].toObject()["sha256"]==inputs["analysis_manifest_sha256"] &&
            analysisPointer["status"].toObject()["analysis_complete"].toBool(),"m4_eval_parent_pointer_changed");
        if(AllSpans()){
            const auto ns=nativePointer["status"].toObject(),as=analysisPointer["status"].toObject(),e=ns["process_evidence"].toObject();
            Need(Sha(Read(data.filePath(inputs["native_pointer_relative"].toString())))==inputs["native_pointer_sha256"].toString() &&
                Sha(Read(data.filePath(inputs["analysis_pointer_relative"].toString())))==inputs["analysis_pointer_sha256"].toString() &&
                ns["role"]==QJsonValue("native") && ns["complete"]==QJsonValue(true) && ns["validity"]==QJsonValue("valid") &&
                ns["process_closure"]==QJsonValue("bound_windows_job_closed") && e["runtime_provenance"]==QJsonValue("loaded_files_captured") &&
                e["cooperative_capture"]==QJsonValue("completed") && as["role"]==QJsonValue("analysis") &&
                inputs["span_ms"]==condition["span_ms"],"all_span_eval_complete_parent_scope_required");
        }
        QJsonObject entry;unsigned matches=0;for(const auto& value:inputs["cases"].toArray())
            if(value.toObject()["id"]==QString::fromStdString(GetParam())){entry=value.toObject();++matches;}
        Need(matches==1 && entry["condition_sha256"]==condition["training_condition_sha256"] &&
            entry["method"]==condition["method"] && entry["role"]==condition["role"],"m4_eval_parent_condition_mismatch");
        files.Write("training-inputs.json",inputRaw);const auto archiveRaw=ParentPayload(data,entry["archive"].toObject());
        const auto trainingRaw=ParentPayload(data,entry["training_report"].toObject());const auto training=Json(trainingRaw);
        Need(training["training_complete"]==entry["training_complete"] && training["state"]==entry["training_state"] &&
            training["actual_presentations"]==entry["training_presentations"],"m4_eval_parent_training_claim_changed");
        files.Write("source-archive.json",archiveRaw);files.Write("source-training.json",trainingRaw);
        const auto corpusRaw=Read(root.filePath(condition["corpus_workspace_path"].toString()));
        Need(Sha(corpusRaw)==condition["corpus_sha256"].toString() && condition["corpus_sha256"]==inputs["corpus_sha256"],"m4_eval_prospective_corpus_changed");
        files.Write("corpus.json",corpusRaw);const auto corpus=Json(corpusRaw),target=corpus["target"].toObject();
        const auto archive=Json(archiveRaw);Need(archive["kind"]==QJsonValue("axone_network_archive") &&
            archive["training_attested"]==QJsonValue(false) && archive["dynamic_checkpoint"]==QJsonValue(false),"m4_eval_nonportable_training_scope");
        ColdImport(archive);const NmsdkTests::AxoneJsonIdentitySnapshot imported(InspectAxoneNativeModel(b));
        files.Json("imported-identity.json",imported.identity);
        const auto& sourceTree=imported.treeHash;const auto& sourceReceiver=imported.receiverHash;
        Need(sourceTree==archive["physical_identity"].toObject()["tree_sha256"] &&
            sourceReceiver==archive["physical_identity"].toObject()["receiver_sha256"] && zone->Threshold.GetData()==1.,"m4_eval_import_modified_training_graph");
        const auto patternHash=NmsdkTools::CanonicalModelDataSha256(Numbers(Isi(target))).toStdString();
        const auto lineage=NmsdkTests::AxoneEvaluationLineage(QString::fromStdString(GetParam()),Sha(trainingRaw),
            inputs.value("native_manifest_sha256"),inputs.value("analysis_manifest_sha256"));
        QJsonArray index,calibrationRows;calibrationRows.append(target);for(const auto& value:corpus["calibration_foils"].toArray())calibrationRows.append(value);
        Need(calibrationRows.size()==17,"m4_eval_calibration_inventory");bool confirmed=false;unsigned calCount=0;
        {
            AxoneThresholdCalibrationConfig c;c.runId=GetParam()+"/cal";c.trainingPatternHash=patternHash;c.maximumPresentations=51;
            c.retainFullJournal=false;
            c.minimumThreshold=1e-9;c.maximumThreshold=1.;c.window.anchor=CalibrationAnchor::LastStimulus;c.window.beginOffset=0.;
            c.window.endOffset.reset();c.window.rejectTargetOutsideWindow=true;c.onSample=Sink();
            for(const auto& row:calibrationRows)c.trials.push_back(Request(row.toObject(),GetParam()+"/cal-template",row.toObject()["id"].toString().toStdString()));
            AxoneThresholdCalibration calibration(b,c);std::vector<QString> hashes;
            while(const auto next=calibration.Next()){
                Need(calCount<51,"m4_eval_calibration_limit");QJsonObject row;unsigned found=0;
                for(const auto& value:calibrationRows)if(value.toObject()["id"].toString().toStdString()==next->request.sampleId){row=value.toObject();++found;}
                Need(found==1,"m4_eval_calibration_sample_mismatch");Prepare(next->request);calibration.Begin();Calculate([&]{return calibration.Observe();});
                auto result=calibration.Finish();hashes.push_back(NmsdkTools::CanonicalModelDataSha256(NativeRecognitionTrialJson(result.observation)));
                index.append(Record(files,"cal"+std::to_string(calCount++),next->purpose,row,result));
            }
            Prepare(Request(target,GetParam()+"/cal-restore","target"));auto report=calibration.Report();const auto journal=report["journal"].toArray();
            Need(journal.size()==int(hashes.size()),"m4_eval_calibration_journal_count");QJsonArray references;
            for(int i=0;i<journal.size();++i){const auto e=journal[i].toObject();
                Need(e["observation_sha256"]==hashes[i] && !e.contains("observation") && e["threshold"]==index[i].toObject()["threshold"],"m4_eval_sampling_threshold_or_observation_changed");
                references.append(QJsonObject{{"id","cal"+QString::number(i)},{"purpose",e["purpose"]},{"threshold",e["threshold"]},{"observation_sha256",hashes[i]}});}
            report.remove("journal");report["external_observation_index"]=references;report["full_journal_retained_in_primary_window_files"]=true;
            files.Json("calibration.json",report);confirmed=calibration.Confirmed();summary["calibration_state"]=report["state"];
            if(confirmed)Need(calibration.ExportReady(),"m4_eval_calibrated_boundary_not_ready");
        }
        const auto evaluationArchive=NmsdkTools::ExportAxoneNetworkArchive(b,lineage);files.Json("evaluation-archive.json",evaluationArchive);ColdImport(evaluationArchive);
        const auto frozen=InspectAxoneNativeModel(b);const double threshold=zone->Threshold.GetData();
        Need(frozen["tree_sha256"]==sourceTree,"m4_eval_calibration_changed_axon");
        const bool trainingComplete=entry["training_complete"].toBool(),accepted=trainingComplete && confirmed;
        files.Json("pre-test-lock.json",QJsonObject{{"identity",frozen},{"threshold",threshold},{"training_complete",trainingComplete},
            {"calibration_complete",confirmed},{"classifier_accepted_before_test",accepted},{"diagnostic_evaluation",!accepted},
            {"parent_native_manifest_sha256",inputs["native_manifest_sha256"]},{"parent_analysis_manifest_sha256",inputs["analysis_manifest_sha256"]}});
        QByteArray firstTarget;QJsonArray testRows;testRows.append(target);for(const auto& row:corpus["independent_test_foils"].toArray())testRows.append(row);
        Need(testRows.size()==257,"m4_eval_test_inventory");
        auto evaluate=[&](const QJsonObject& row,const std::string& name,const std::string& phase){
            const auto q=Request(row,GetParam()+"/"+phase,name);Prepare(q);AxoneRecognitionCapture capture;capture.Begin(b,q,Sink());Calculate([&]{return capture.Observe();});
            const auto result=capture.Finish();index.append(Record(files,name,phase,row,result));const auto current=InspectAxoneNativeModel(b);
            Need(current["tree_sha256"]==frozen["tree_sha256"] && current["receiver_sha256"]==frozen["receiver_sha256"] &&
                zone->Threshold.GetData()==threshold,"m4_eval_test_adapted_model");return QByteArray::fromStdString(csv.str());};
        for(int i=0;i<testRows.size();++i){const auto raw=evaluate(testRows[i].toObject(),"test"+std::to_string(i),"independent_Test");if(i==0)firstTarget=raw;}
        const auto historical=corpus["historical_matrix"].toArray();Need(historical.size()==8,"m4_eval_historical_inventory");
        for(int i=0;i<historical.size();++i)evaluate(historical[i].toObject(),"historical"+std::to_string(i),"historical_matrix");
        ColdImport(evaluationArchive);const auto replay=evaluate(target,"target-replay","cold_target_replay");Need(firstTarget==replay,"m4_eval_cold_target_not_bit_equal");
        if(AllSpans()){summary["kind"]="axone_all_spans_local_m4_evaluation_observation";summary["span_ms"]=condition["span_ms"];
            summary["actual_source_presentations"]=index.size();summary["complete_sample_windows"]=index.size();}
        summary["complete"]=true;summary["classification_evaluated"]=true;summary["source_training_complete"]=trainingComplete;
        summary["source_training_state"]=entry["training_state"];summary["method"]=condition["method"];summary["role"]=condition["role"];
        summary["classifier_accepted_before_test"]=accepted;summary["diagnostic_evaluation"]=!accepted;summary["calibration_complete"]=confirmed;
        summary["calibration_presentations"]=int(calCount);summary["evaluation_threshold"]=threshold;summary["index"]=index;
        summary["independent_test_windows"]=257;summary["historical_windows"]=8;summary["cold_target_replay_all_samples_equal"]=true;
        summary["parent_native_manifest_sha256"]=inputs["native_manifest_sha256"];summary["parent_analysis_manifest_sha256"]=inputs["analysis_manifest_sha256"];
        summary["scientific_verdict"]=QJsonValue();files.Finish(summary);
    }catch(const std::exception& error){summary["failure"]=QString::fromUtf8(error.what());files.Finish(summary);throw;}
}
INSTANTIATE_TEST_SUITE_P(P6LocalM4,AxoneLocalM4Evaluation,::testing::Values(
    "uniform_managed","uniform_teacher_plastic","uniform_teacher_frozen","uniform_activity_plastic","uniform_activity_frozen",
    "hetero_managed","hetero_teacher_plastic","hetero_teacher_frozen","hetero_activity_plastic","hetero_activity_frozen","aligned_teacher_frozen"),
    [](const ::testing::TestParamInfo<std::string>& info){return info.param;});
INSTANTIATE_TEST_SUITE_P(P6AllSpansLocalM4,AxoneLocalM4Evaluation,::testing::ValuesIn(AllSpanLocalM4CaseIds()),
    [](const ::testing::TestParamInfo<std::string>& info){return info.param;});

// These declaration checks allocate no network and never call Calculate.
// Positive runtime provenance must come from actual P5 archives, not fixtures.
QJsonObject LocalEvaluationDeclared(const QDir& root,const QJsonObject& record){
    const auto path=record["workspace_path"].toString();
    Need(path.startsWith("Bin/Configs/SpikeSamples/StructTrain/AxoneTimeLearner/") && QDir::cleanPath(path)==path &&
        !path.contains("..") && !path.contains('\\'),"all_span_eval_declaration_path");
    auto raw=Read(root.filePath(path));raw.replace("\r\n","\n");
    Need(raw.size()==record["canonical_lf_bytes"].toInt() && Sha(raw)==record["canonical_lf_sha256"].toString(),
        "all_span_eval_declaration_bytes_changed");return Json(raw);
}
struct LocalEvaluationExample {QJsonObject condition,training,corpus;};
QJsonArray LocalEvaluationSourceRecords(){
    const QDir root(QString::fromUtf8(NMSDK_AXONE_CORPUS_ROOT));
    const auto manifest=Json(Read(root.filePath("Bin/Configs/SpikeSamples/StructTrain/AxoneTimeLearner/P6/all-spans-local-m4-evaluation-source-v5/manifest.json")));
    Need(manifest["kind"]==QJsonValue("axone_all_spans_local_m4_evaluation_source_manifest") &&
        manifest["runtime_execution_allowed"]==QJsonValue(false),"all_span_eval_source_manifest_required");return manifest["condition_records"].toArray();
}
LocalEvaluationExample LocalEvaluationExampleAt(int index){
    const QDir root(QString::fromUtf8(NMSDK_AXONE_CORPUS_ROOT));const auto rows=LocalEvaluationSourceRecords();
    Need(index>=0 && index<rows.size(),"all_span_eval_source_case_index");const auto c=LocalEvaluationDeclared(root,rows[index].toObject());
    return {c,LocalEvaluationDeclared(root,c["training_source_configuration_record"].toObject()),
        LocalEvaluationDeclared(root,c["corpus_record"].toObject())};
}
TEST(AxoneAllSpanEvaluationPlan, DeclaresExactlyFiftyCasesAndMatchingFiveCorpora){
    const auto rows=LocalEvaluationSourceRecords();ASSERT_EQ(rows.size(),50);std::map<int,unsigned> counts;
    for(int i=0;i<rows.size();++i){const auto e=LocalEvaluationExampleAt(i);
        EXPECT_NO_THROW(NmsdkTests::AxoneLocalEvaluationPlan::Source(e.condition,e.training,e.corpus));++counts[e.condition["span_ms"].toInt()];}
    ASSERT_EQ(counts.size(),5u);for(int span:{25,50,100,200,480})EXPECT_EQ(counts[span],10u);
}
TEST(AxoneAllSpanEvaluationPlan, SourceDeclarationsCannotBeExecuted){
    const auto e=LocalEvaluationExampleAt(0);EXPECT_THROW(NmsdkTests::AxoneLocalEvaluationPlan::Runtime(e.condition),std::runtime_error);
}
TEST(AxoneAllSpanEvaluationPlan, TrueFlagDoesNotTurnASourceDeclarationIntoARuntimeCondition){
    auto e=LocalEvaluationExampleAt(0);e.condition["runtime_execution_allowed"]=true;
    EXPECT_THROW(NmsdkTests::AxoneLocalEvaluationPlan::Runtime(e.condition),std::runtime_error);
}
TEST(AxoneAllSpanEvaluationPlan, RejectsChangedSpanAndCopiedInputVector){
    const auto e=LocalEvaluationExampleAt(0);auto changed=e.condition;changed["span_ms"]=50;
    EXPECT_THROW(NmsdkTests::AxoneLocalEvaluationPlan::Source(changed,e.training,e.corpus),std::runtime_error);
    changed=e.condition;auto isi=changed["source_isi_s"].toArray();
    isi[0]=std::nextafter(isi[0].toDouble(),std::numeric_limits<double>::infinity());changed["source_isi_s"]=isi;
    EXPECT_THROW(NmsdkTests::AxoneLocalEvaluationPlan::Source(changed,e.training,e.corpus),std::runtime_error);
}
TEST(AxoneAllSpanEvaluationPlan, RejectsUnboundRuntimeProjectionBeforeNetworkConstruction){
    auto e=LocalEvaluationExampleAt(0);e.condition["kind"]="axone_all_spans_local_m4_evaluation_condition";e.condition["runtime_execution_allowed"]=true;
    EXPECT_THROW(NmsdkTests::AxoneLocalEvaluationPlan::Runtime(e.condition),std::runtime_error);
}

// Main training is deliberately separate from Cal/Test. Each selected case
// exports its actual final graph even when the training result is negative.
const QString MainBase="Bin/Configs/SpikeSamples/StructTrain/AxoneTimeLearner";
QJsonObject MainDeclared(const QDir& root,const QJsonObject& record,const QString& prefix){
    const auto name=record["workspace_path"].toString();
    Need(name.startsWith(prefix) && !QDir::isAbsolutePath(name) && !name.contains("..") && !name.contains('\\'),"main_declared_path");
    auto raw=Read(root.filePath(name));raw.replace("\r\n","\n");
    Need(raw.size()<=1024*1024 && raw.size()==record["canonical_lf_bytes"].toInt() &&
        Sha(raw)==record["canonical_lf_sha256"].toString(),"main_declared_bytes_changed");return Json(raw);
}
struct MainPlanExample {QJsonObject config,input,corpus;};
MainPlanExample MainExample(const std::string& id){
    const QDir root(QString::fromUtf8(NMSDK_AXONE_CORPUS_ROOT));MainPlanExample e;
    e.input=Json(Read(root.filePath(MainBase+"/P4/main-matrix-inputs-v1/"+QString::fromStdString(id)+".json")));
    e.config=Json(Read(root.filePath(MainBase+"/P4/main-axone-training-source-v1/"+QString::fromStdString(id)+".json")));
    e.corpus=MainDeclared(root,e.input["corpus_record"].toObject(),MainBase+"/P6/main-inputs-v1/");
    // Decoder-only examples cannot authorize a model: no archive or index is
    // opened here. Runtime admission separately verifies all pinned pointers.
    e.config["kind"]="axone_main_training_configuration";e.config["runtime_execution_allowed"]=true;return e;
}
TEST(P4MainPlan,AdmitsCanonicalNs){const std::string id="axone_span25_c25pf_ns_canonical_b128";auto e=MainExample(id);
    const auto p=NmsdkTests::DecodeAxoneMainTrainingPlan(id,e.config,e.input,e.corpus);
    EXPECT_EQ(p.maximumPresentations,128u);EXPECT_EQ(p.maximumSynapses,128);EXPECT_EQ(p.delayTicks,(std::vector<unsigned>{40,40,40,40}));}
TEST(P4MainPlan,AdmitsCanonicalRs){const std::string id="axone_span25_c25pf_rs_canonical_b128";auto e=MainExample(id);
    const auto p=NmsdkTests::DecodeAxoneMainTrainingPlan(id,e.config,e.input,e.corpus);
    EXPECT_EQ(p.normalization,Normalization::TipResistance);EXPECT_EQ(p.maximumSynapses,1);EXPECT_DOUBLE_EQ(p.minimumResistance,8.6e6);}
TEST(P4MainPlan,AdmitsBothLargeDelayInitialStates){for(const auto seed:{"00","06"}){
    const std::string id="axone_span480_c1000pf_ns_hetero_s"+std::string(seed)+"_b2048";auto e=MainExample(id);
    const auto p=NmsdkTests::DecodeAxoneMainTrainingPlan(id,e.config,e.input,e.corpus);EXPECT_EQ(p.delayTicks.front(),12575u);}}
TEST(P4MainPlan,RejectsUnboundSourceConfiguration){const std::string id="axone_span25_c25pf_ns_canonical_b128";auto e=MainExample(id);
    e.config["runtime_execution_allowed"]=false;EXPECT_THROW(NmsdkTests::DecodeAxoneMainTrainingPlan(id,e.config,e.input,e.corpus),std::runtime_error);}
TEST(P4MainPlan,RejectsChangedBudget){const std::string id="axone_span25_c25pf_ns_canonical_b128";auto e=MainExample(id);
    auto limits=e.config["limits"].toObject();limits["maximum_presentations"]=129;e.config["limits"]=limits;
    EXPECT_THROW(NmsdkTests::DecodeAxoneMainTrainingPlan(id,e.config,e.input,e.corpus),std::runtime_error);}
TEST(P4MainPlan,RejectsOld12000TickRange){const std::string id="axone_span480_c1000pf_ns_hetero_s00_b2048";auto e=MainExample(id);
    auto limits=e.config["limits"].toObject();limits["maximum_delay_ticks"]=12000;e.config["limits"]=limits;
    EXPECT_THROW(NmsdkTests::DecodeAxoneMainTrainingPlan(id,e.config,e.input,e.corpus),std::runtime_error);}
TEST(P4MainPlan,RejectsChangedRsDomain){const std::string id="axone_span25_c25pf_rs_canonical_b128";auto e=MainExample(id);
    auto limits=e.config["limits"].toObject();limits["maximum_synapses"]=2;e.config["limits"]=limits;
    EXPECT_THROW(NmsdkTests::DecodeAxoneMainTrainingPlan(id,e.config,e.input,e.corpus),std::runtime_error);}
TEST(P4MainPlan,RejectsLostDelayTick){const std::string id="axone_span25_c25pf_ns_canonical_b128";auto e=MainExample(id);
    auto a=e.input["axon_recipe"].toObject();a["delay1_seconds"]=QJsonArray{39./Frequency,.002,.002,.002};e.input["axon_recipe"]=a;
    EXPECT_THROW(NmsdkTests::DecodeAxoneMainTrainingPlan(id,e.config,e.input,e.corpus),std::runtime_error);}
TEST(P4MainPlan,RejectsEditedAnchor){const std::string id="axone_span25_c25pf_ns_canonical_b128";auto e=MainExample(id);
    auto a=e.input["axon_recipe"].toObject();a["delay1_ticks"]=QJsonArray{40,40,40,41};
    a["delay1_seconds"]=QJsonArray{.002,.002,.002,41./Frequency};e.input["axon_recipe"]=a;
    EXPECT_THROW(NmsdkTests::DecodeAxoneMainTrainingPlan(id,e.config,e.input,e.corpus),std::runtime_error);}

std::vector<std::string> MainAxoneIds(){
    std::vector<std::string> ids;
    for(const auto span:{25,50,100,200,480})for(const std::string cap:{"c1000pf","c25pf"})for(const std::string norm:{"ns","rs"}){
        const auto stem="axone_span"+std::to_string(span)+"_"+cap+"_"+norm+"_";
        for(const auto budget:{128,512,2048})ids.push_back(stem+"canonical_b"+std::to_string(budget));
        for(unsigned seed=0;seed<10;++seed)ids.push_back(stem+"hetero_s0"+std::to_string(seed)+"_b2048");
    }return ids;
}
class AxoneMainStudy:public AxoneCanonicalStudy,public ::testing::WithParamInterface<std::string>{
protected:
    unsigned sourcePresentations=0;bool windowSawSource=false,windowOpen=false;
    void MainSample(const AxoneNativeSample& raw){
        if(raw.source>.5 && !windowSawSource){windowSawSource=true;++sourcePresentations;}
        const auto& output=zone->Output.GetData();Need(output.GetSize()==1,"main_lt_scalar");Sample(raw,zone->Potential.GetData(),output(0,0));
    }
    void CheckReceiverCapacity(double expected){
        for(const auto& path:b.paths)for(const auto& name:{path.membranePath,path.somaPath}){
            auto membrane=b.receiver->GetComponentL<NPulseMembrane>(name,true);Need(bool(membrane),"main_receiver_membrane_missing");
            auto positive=dynamic_cast<NPulseChannel*>(membrane->GetPosChannel(0));
            auto negative=dynamic_cast<NPulseChannel*>(membrane->GetNegChannel(0));
            Need(positive && negative && positive->Capacity.GetData()==expected && negative->Capacity.GetData()==expected,
                "main_receiver_capacity_readback");}
    }
};
TEST_P(AxoneMainStudy,TrainAndExportDeclaredCondition){
    const auto id=GetParam();NmsdkTests::AxoneStudyArtifacts files("AxoneMainTraining/"+id);QJsonArray index;
    QJsonObject summary{{"kind","axone_main_training_observation"},{"schema_version",1},{"id",QString::fromStdString(id)},
        {"complete",false},{"model_constructed",false},{"training_complete",false},{"classification_evaluated",false},
        {"calibration_or_test_used_for_training",false},{"source_presentations",0},{"finished_windows",0}};
    try{
        Need(std::getenv("COMPUTERNAME") && std::string(std::getenv("COMPUTERNAME"))=="AQUA3060","main_server15_required");
        const QDir root(QString::fromUtf8(NMSDK_AXONE_CORPUS_ROOT));const auto bindingRaw=Read(root.filePath(MainBase+"/P4/main-axone-training-index.json"));
        const auto binding=Json(bindingRaw);Need(binding["kind"]==QJsonValue("axone_main_training_index") &&
            binding["schema_version"].toInt()==1 && binding["runtime_execution_allowed"]==QJsonValue(true),"main_training_index_not_bound");
        const auto configurations=binding["configurations"].toObject();Need(configurations.size()==260 && configurations.contains(QString::fromStdString(id)),"main_training_index_scope");
        const auto config=MainDeclared(root,configurations[QString::fromStdString(id)].toObject(),MainBase+"/P4/main-axone-training-");
        const auto input=MainDeclared(root,config["source_condition_record"].toObject(),MainBase+"/P4/main-matrix-inputs-v1/");
        const auto corpus=MainDeclared(root,input["corpus_record"].toObject(),MainBase+"/P6/main-inputs-v1/");
        const auto plan=NmsdkTests::DecodeAxoneMainTrainingPlan(id,config,input,corpus);const QDir data(config["data_root"].toString());
        // Check the production export policy before constructing or training a model.
        NmsdkTests::AxoneTrainingLineage(QString::fromStdString(id),QString(64,QLatin1Char('0')),
            input["input_fingerprint_sha256"]);
        const auto marker=Json(Read(data.filePath("archive.root.json")));
        Need(marker["archive_id"]==config["archive_id"] && marker["computer"]==QJsonValue("AQUA3060") &&
            marker["volume_serial"]==QJsonValue("CC129017") && marker["file_system"]==QJsonValue("NTFS"),"main_archive_marker_changed");
        const auto admission=binding["declaration_native_gate_pointer"].toObject();const auto admissionPath=admission["archive_relative"].toString();
        Need(admissionPath.startsWith("Seals/main-axone-admission-full-") && admissionPath.endsWith("/pointer.archive.json") &&
            !admissionPath.contains("..") && !admissionPath.contains('\\') && NmsdkTests::MainPlanSha256(admission["sha256"].toString()),
            "main_declaration_native_admission_unbound");
        const auto admissionRaw=Read(data.filePath(admissionPath));const auto admissionPointer=Json(admissionRaw);
        Need(Sha(admissionRaw)==admission["sha256"].toString() && admissionPointer["archive_id"]==config["archive_id"] &&
            admissionPointer["volume_serial"]==marker["volume_serial"] &&
            admissionPointer["status"].toObject()["native_checks_passed"]==QJsonValue(true),"main_declaration_native_admission_changed");
        const auto execution=config["execution_limits"].toObject();
        Need(execution["maximum_wall_seconds"].toDouble()>0. && execution["maximum_memory_bytes"].toDouble()>0. &&
            execution["maximum_primary_bytes"].toDouble()>0.,"main_execution_resource_limits_unbound");
        const auto prerequisites=config["prerequisite_analysis_pointers"].toObject();Need(prerequisites.size()==3,"main_training_prerequisite_scope");
        for(const auto name:{"foundation-full-6d672d96-01-integration-analysis-01",
            "passive-transfer-full-9db86b41-01-analysis-01","common-conditions-full-89d084b1-01-kernel-analysis-01"}){
            const auto record=prerequisites[name].toObject();const auto relative="Seals/"+QString(name)+"/pointer.archive.json";
            Need(record["archive_relative"]==relative && NmsdkTests::MainPlanSha256(record["sha256"].toString()),"main_training_prerequisite_unbound");
            const auto raw=Read(data.filePath(relative));const auto pointer=Json(raw);
            Need(Sha(raw)==record["sha256"].toString() && pointer["archive_id"]==config["archive_id"] &&
                pointer["volume_serial"]==marker["volume_serial"] && pointer["status"].toObject()["analysis_complete"]==QJsonValue(true),
                "main_training_prerequisite_changed");}
        files.Json("configuration.json",config,false);files.Json("input-condition.json",input,false);files.Write("binding-index.json",bindingRaw);
        const auto reference=plan.receiverReference;const auto capacityId=plan.capacity==1e-9?"c1000pf":"c25pf";
        const auto archivePath="NativeChecks/common-conditions-full-89d084b1-01/native-gate/native/AxoneReceiverKernel/independent_"+
            QString(capacityId)+"/receiver-archive.json";
        Need(reference["archive_relative"]==archivePath,"main_receiver_archive_path");const auto receiverRaw=Read(data.filePath(archivePath));
        Need(Sha(receiverRaw)==reference["archive_sha256"].toString(),"main_receiver_archive_changed");
        NmsdkTools::PrepareModelArchive(Json(receiverRaw),storage,env,"axone-common-receiver-kernel-v1");
        auto node=dynamic_pointer_cast<NPulseLTZone>(storage->TakeObject("NPLTZone"));Need(bool(node),"main_node_factory");
        node->SetEnvironment(env);node->SetGlobalTimeStep(Frequency);node->Threshold=.02;node->ThresholdOff=0.;node->UseSpikeStabilizer=true;
        node->UseLTZIntegtation=true;node->TimeConstant=.00144;node->PulseAmplitude=1.;node->Init();node->Reset();
        Need(node->IsReady() && node->IsInit(),"main_node_initialization");UEPtr<UContainer> image=node.Get();
        const std::string nodeClass="AxoneMainM4_IntegratedNode";RegisterClassImage(storage,nodeClass,image);storage->ReturnObject(node);
        AxoneNativeModelSpec spec;spec.receiver.schemaVersion=2;spec.receiver.initialThreshold=1.;spec.receiver.frequencyHz=Frequency;
        spec.receiver.neuronClass=reference["neuron_class"].toString().toStdString();spec.receiver.normalization=plan.normalization;
        spec.receiver.editPolicy.normalization=plan.normalization;
        spec.receiver.initialIsi=plan.sourceIsi;spec.receiver.inputs.assign(4,NativeInitialInput{1,1,86e6});spec.receiver.allocatedCableLengths={1,1,1,1};
        spec.receiver.editPolicy.maximumCableLength=1;spec.nodeLtZoneClass=nodeClass;spec.maximumPresentations=plan.maximumPresentations;
        spec.maximumInternodeDelay=double(plan.maximumDelayTicks)/Frequency;
        while(std::floor(spec.maximumInternodeDelay*Frequency)<plan.maximumDelayTicks)
            spec.maximumInternodeDelay=std::nextafter(spec.maximumInternodeDelay,std::numeric_limits<double>::infinity());
        auto built=ConstructAxoneLearnerModel(*model,spec);Need(built.status==NativeModelBuildStatus::Constructed,"main_native_construction_failed");
        b=built.bindings;trainer=built.trainer;built.trainer=0;built.bindings={};Refresh();
        for(unsigned i=0;i<4;++i){auto delay=b.tree->GetPortComponent(b.paths[i].port)->GetComponentL<NAxoneDelay>("Delay1",true);
            Need(bool(delay),"main_initial_delay_missing");delay->DelayTime=plan.delaySeconds[i];delay->Build();
            Need(delay->IsReady() && std::floor(delay->DelayTime.GetData()*Frequency)==plan.delayTicks[i],"main_initial_delay_readback");}
        model->Init();model->Reset();CheckReceiverCapacity(plan.capacity);Need(zone->Threshold.GetData()==1.,"main_initial_threshold_readback");
        summary["model_constructed"]=true;files.Json("initial-model.json",NmsdkTools::IdentifyModel(model.Get()));files.Json("initial-feedforward.json",InspectAxoneNativeModel(b));
        AxoneManagedTrainingConfig training;training.sourceIsi=plan.sourceIsi;training.endTick=plan.endTick;
        training.maximumPresentations=plan.maximumPresentations;training.maximumDelayTicks=plan.maximumDelayTicks;training.normalization=plan.normalization;
        training.maximumSynapses=plan.maximumSynapses;training.minimumResistance=plan.minimumResistance;training.maximumResistance=plan.maximumResistance;
        training.tolerances={1e-5,0.,plan.syncTolerance};auto& protocol=training.protocol;
        protocol.schemaVersion=3;protocol.revision="main_axone_M4_train_v1";protocol.sampleId=id;protocol.originStimulusId="pulse0";
        protocol.patternHash=NmsdkTools::CanonicalModelDataSha256(Numbers(training.sourceIsi)).toStdString();protocol.routing=ProbeRouting::AxoneFullBurst;
        for(unsigned i=0;i<4;++i){const auto event="pulse"+std::to_string(i);protocol.inputs.push_back({b.paths[i].id,event});protocol.stimulusIds.push_back(event);}
        protocol.maximumSampleGap=1./Frequency;protocol.stimulusProfile=StimulusProfile{source->GetCompClassName(),1.,.001,double(Frequency),0.,false,false};
        protocol.waveAssignment=WaveAssignmentPolicy::OrderedWholeBurst;protocol.peakSelection=PeakSelectionPolicy::AssignedBurstWave;
        training.onSample=[this](const AxoneNativeSample& raw){MainSample(raw);};trainer->BeginManagedTraining(id,training);
        unsigned finished=0;
        while(const auto next=trainer->NextManagedPresentation()){
            Need(sourcePresentations<plan.maximumPresentations,"main_actual_training_budget_exceeded");env->GetTime().SetTime(0);model->Reset();
            windowSawSource=false;StartCsv();windowOpen=true;trainer->BeginManagedPresentation();Calculate();
            const auto result=trainer->FinishManagedPresentation();const auto name="train"+std::to_string(finished++);
            const auto trace=files.Write(name+".csv",QByteArray::fromStdString(csv.str()));NativeProbeResult transport;
            transport.status=result.captureComplete && result.packetPreserved?NativeProbeStatus::Completed:NativeProbeStatus::Rejected;
            transport.prepared=result.evidence.prepared;transport.observation=result.evidence.observation;transport.currentBaseRevision=result.evidence.prepared.baseModelRevision;
            transport.requestedSpecification=result.requestedSpecification;transport.reasons=result.reasons;
            transport.requiresFreshVerification=!result.captureComplete || !result.packetPreserved || !result.evidence.observation.valid;
            QJsonArray terminals;for(const auto& events:result.terminalEvents)terminals.append(Events(events));
            const auto evidence=files.Json(name+".json",QJsonObject{{"purpose",QString::fromStdString(next->purpose)},
                {"evidence",EncodeNativeProbeEvidence(transport)},{"identity",result.identity},{"integration_admission",result.integrationAdmission},
                {"tree_model_identity",result.treeModelIdentity},{"receiver_model_identity",result.receiverModelIdentity},
                {"capture_complete",result.captureComplete},{"packet_preserved",result.packetPreserved},
                {"source_events",Events(result.sourceEvents)},{"terminal_events",terminals}});
            index.append(QJsonObject{{"id",QString::fromStdString(name)},{"phase","Train"},{"trace",trace},{"evidence",evidence}});windowOpen=false;
            Need(sampled==EndTick+1 && result.captureComplete,"main_incomplete_training_capture");CheckSource(plan.target,result.sourceEvents);
        }
        const auto report=trainer->ManagedTrainingReport();const bool trained=trainer->IsTrained();const auto trainingRaw=QJsonDocument(report).toJson();
        files.Write("training.json",trainingRaw);summary["training_complete"]=trained;summary["training_state"]=report["state"];
        summary["training_reason"]=report["reason"];summary["source_presentations"]=int(sourcePresentations);summary["finished_windows"]=int(finished);
        Need(sourcePresentations==finished && sourcePresentations<=plan.maximumPresentations &&
            report["actual_presentations"].toInt()==int(sourcePresentations) && report["requested_presentations"].toInt()==int(finished),"main_training_counter_mismatch");
        const auto before=InspectAxoneNativeModel(b);trainer->CancelSession("main_training_freeze");model->DelComponent("Trainer",true);trainer=0;
        env->GetTime().SetTime(0);model->Init();model->Reset();auto permitted=before;permitted["root_order"]=QJsonArray{"DatasetMatrix","Axon","Neuron"};
        Need(InspectAxoneNativeModel(b)==permitted,"main_detach_changed_physics");CheckReceiverCapacity(plan.capacity);
        files.Json("final-model.json",NmsdkTools::IdentifyModel(model.Get()));
        files.Json("final-feedforward.json",InspectAxoneNativeModel(b));
        const auto lineage=NmsdkTests::AxoneTrainingLineage(QString::fromStdString(id),Sha(trainingRaw),
            input["input_fingerprint_sha256"]);
        const auto learned=NmsdkTools::ExportAxoneNetworkArchive(b,lineage);files.Json("learned-archive.json",learned);ColdImport(learned);CheckReceiverCapacity(plan.capacity);
        summary["cold_graph_readback_equal"]=true;summary["training_attestation_transferred"]=false;summary["source_input_fingerprint_sha256"]=input["input_fingerprint_sha256"];
        summary["logger_system_mask"]=double(logger->GetDebugSysEventsMask());summary["logger_debug_enabled"]=logger->GetDebugMode();
        summary["index"]=index;summary["complete"]=true;summary["scientific_verdict"]=QJsonValue();files.Finish(summary);
    }catch(const std::exception& error){
        summary["failure"]=QString::fromUtf8(error.what());summary["source_presentations"]=int(sourcePresentations);summary["finished_windows"]=index.size();summary["index"]=index;
        if(windowOpen){summary["interrupted_window_samples"]=int(sampled);summary["interrupted_window_saw_source"]=windowSawSource;
            files.Write("interrupted-window.csv",QByteArray::fromStdString(csv.str()));}
        if(trainer){try{files.Json("interrupted-training.json",trainer->ManagedTrainingReport());}catch(const std::exception& e){summary["report_failure"]=QString::fromUtf8(e.what());}}
        files.Finish(summary);throw;
    }
}
INSTANTIATE_TEST_SUITE_P(P4Main,AxoneMainStudy,::testing::ValuesIn(MainAxoneIds()),
    [](const ::testing::TestParamInfo<std::string>& info){return info.param;});
}

#include "../Support/AxoneMainEvaluation.inc"
#include "../Support/AxoneRetainedMainEvaluation.inc"
#include "../Support/AxoneRetainedEvaluationChecks.inc"
#include "../Support/AxoneMainHostAdmissionChecks.inc"
#include "../Support/AxoneMainPhysicalRecovery.inc"
#include "../Support/AxoneTrainedArborTransfer.inc"

#include <gtest/gtest.h>

#if defined(NMSDK_RECORDED_MODEL_INPUT_TESTS)
#include "../Support/ConsoleLikeInit.h"
#include "NPulseGeneratorTransit.h"
#include "TimeLearner/CandidateWindowPortableTrainingProof.h"
#include "TimeLearner/NativeLearnedState.h"
#include "TimeLearner/NativeModelBuilder.h"
#include "TimeLearner/StrictNativeJson.h"
#include <QCryptographicHash>
#include <QDir>
#include <QFile>
#include <QFileInfo>
#include <QJsonArray>
#include <QJsonDocument>
#include <chrono>
#include <cstdlib>
#include <ctime>
#include <stdexcept>
#include <string>
#include <utility>
#include <vector>
#if defined(__linux__)
#include <sys/resource.h>
#include <unistd.h>
#endif

namespace {
using namespace RDK;
using namespace NMSDK;
using namespace NMSDK::TimeLearner;
constexpr qint64 PackedBytes=28503436,RawBytes=780192621,BindingBytes=2341;
constexpr std::size_t StrictMaximum=1024ULL*1024*1024;
constexpr const char* PackedSha="4e833b1ac673c30f826851390b40958162e14ec0532e60ffd07567d95db05def";
constexpr const char* RawSha="b96519ac700f9ecaf224400c47f1d410dffe48a17c5d1221c659bf055389cf77";
constexpr const char* PackageSha="4418dded512c4afd2461bd77f93a813b5b0911cd15c83f118b871ecb6ae5920f";
constexpr const char* BindingSha="d0886996452ee6290f2cde60185d101afa141a8a10f0862124b86a02a09f026c";
constexpr const char* ActualRevision="b1257b5e423d6654dec2af0a22ad953fc8f37f2c6db8c96a26c461c7eaca2a7e";
constexpr const char* HistoricalRevision="c49b6bea814780ef26e6dad9d00522448e24ab159d80599e678fe7c6281a056a";
constexpr const char* AuditSha="601a244961b6aca9d0b5acbfed70ed54b9daa18e8c8a615e928f439e9372ce2b";

void Require(bool value,const char* reason){if(!value)throw std::runtime_error(reason);}
QString Text(const char* value){return QString::fromLatin1(value);}
QString Sha(const QByteArray& bytes)
{return QString::fromLatin1(QCryptographicHash::hash(bytes,QCryptographicHash::Sha256).toHex());}
QJsonObject Object(const QJsonValue& value)
{Require(value.isObject(),"recorded_export_expected_object");return value.toObject();}
double Wall(){return std::chrono::duration<double>(std::chrono::steady_clock::now().time_since_epoch()).count();}

QByteArray SmallFile(const QString& path,qint64 maximum)
{
    QFile file(path);Require(file.open(QIODevice::ReadOnly) && file.size()<=maximum,"recorded_export_metadata_read");
    const auto bytes=file.read(maximum+1);Require(bytes.size()<=maximum && file.atEnd(),"recorded_export_metadata_bound");return bytes;
}

QJsonObject ProcessMemory()
{
    QJsonObject result{{"process_cpu_seconds",double(std::clock())/CLOCKS_PER_SEC}};
#if defined(__linux__)
    const auto status=SmallFile("/proc/self/status",1024*1024);
    for(const auto& line:status.split('\n'))for(const auto* key:{"VmRSS:","VmHWM:"})if(line.startsWith(key))
        result[Text(key)]=QString::fromLatin1(line.mid(int(std::char_traits<char>::length(key))).trimmed());
    struct rusage usage{};Require(getrusage(RUSAGE_SELF,&usage)==0,"recorded_export_getrusage");
    result["ru_maxrss_kib"]=double(usage.ru_maxrss);
    // Read only our own cgroup. A previous phase's high water is never reset or
    // relabelled as an exact peak of the next phase.
    for(const auto& line:SmallFile("/proc/self/cgroup",64*1024).split('\n'))if(line.startsWith("0::")) {
        const auto relative=QString::fromUtf8(line.mid(3));
        Require(relative.startsWith('/') && !relative.contains(".."),"recorded_export_cgroup_path");
        result["cgroup"]=relative;
        for(const auto* name:{"memory.current","memory.peak","memory.max"}) {
            const auto path="/sys/fs/cgroup"+relative+"/"+Text(name);
            if(QFileInfo::exists(path))result[Text(name)]=QString::fromLatin1(SmallFile(path,256).trimmed());
        }
    }
#else
    result["resident_memory_observation_available"]=false;
#endif
    return result;
}

// Small durable enter/leave records survive a bad_alloc or a killed process.
// Their process/cgroup peaks include all earlier setup in this fresh process.
class PhaseLog {
    QFile journal;
    double start=Wall();
public:
    QJsonObject scope{{"kind","recorded_export_cost_public_api"},{"schema_version",1},
        {"raw_bytes",double(RawBytes)},{"raw_sha256",Text(RawSha)},{"package_sha256",Text(PackageSha)},
        {"actual_revision",Text(ActualRevision)},{"actual_epoch",21},
        {"historical_revision",Text(HistoricalRevision)},{"historical_epoch",20},
        {"new_training",false},{"model_ticks_executed",0},{"controller_checkpoint_restored",false},
        {"parsed_source_retained",false},{"terminalImportedHistory_extra_held",false},
        {"terminalImportedHistory_held_during_model_phase",false},
        {"exact_original_cold_export_peak",false},{"training_outcome","budget_exhausted"},
        {"service_certificate",QJsonValue(QJsonValue::Null)},{"scientific_verdict",QJsonValue(QJsonValue::Null)}};
    explicit PhaseLog(const char* phase) {
        const auto* output=std::getenv("TIMELEARNER_EXECUTION_OUTPUT");
        Require(output && *output,"recorded_export_requires_owned_native_output");
        const QDir directory(QString::fromLocal8Bit(output));
        Require(directory.exists(),"recorded_export_output_missing");
        journal.setFileName(directory.filePath("elder-export-cost-"+Text(phase)+".jsonl"));
        Require(journal.open(QIODevice::WriteOnly|QIODevice::NewOnly),"recorded_export_output_not_fresh");
        scope["selected_phase"]=Text(phase);
        Mark("process","enter");
    }
    void Mark(const char* phase,const char* edge,const QJsonObject& details={}) {
        auto record=scope;record["phase"]=Text(phase);record["edge"]=Text(edge);
        record["elapsed_seconds"]=Wall()-start;record["memory"]=ProcessMemory();record["details"]=details;
        const auto bytes=QJsonDocument(record).toJson(QJsonDocument::Compact)+'\n';
        Require(journal.write(bytes)==bytes.size() && journal.flush(),"recorded_export_metrics_write");
#if defined(__linux__)
        Require(::fsync(journal.handle())==0,"recorded_export_metrics_fsync");
#endif
    }
};

QByteArray BoundInput(const QDir& inputs,const char* name,qint64 expected,const char* sha,qint64 maximum)
{
    const auto path=inputs.filePath(Text(name));const QFileInfo info(path);
    Require(info.isFile() && !info.isSymLink() && info.size()==expected && expected<=maximum,
        "recorded_export_input_size_or_alias");
    QFile file(path);Require(file.open(QIODevice::ReadOnly),"recorded_export_input_open");
    auto raw=file.read(maximum+1);
    Require(file.atEnd() && raw.size()==expected && Sha(raw)==Text(sha),"recorded_export_input_sha_or_changed_size");
    return raw;
}

void CheckPackage(const QJsonObject& source)
{
    Require(source.value("kind")==QJsonValue("timelearner_stopped_state") && source.value("schema_version")==QJsonValue(8) &&
        source.value("dynamic_checkpoint")==QJsonValue(false) && source.value("state_kind")==QJsonValue("diagnostic") &&
        source.value("training_outcome")==QJsonValue("budget_exhausted") && source.value("certificate").isNull(),
        "recorded_export_source_not_stopped_schema8");
    Require(source.value("model_revision")==QJsonValue(Text(ActualRevision)) && source.value("model_epoch")==QJsonValue(21),
        "recorded_export_actual_identity");
    const auto history=Object(source.value("historical_state"));
    Require(history.value("schema_version")==QJsonValue(7) && history.value("model_revision")==QJsonValue(Text(HistoricalRevision)) &&
        history.value("model_epoch")==QJsonValue(20) && history.value("certificate").isNull() &&
        history.value("training_outcome")==QJsonValue("budget_exhausted"),"recorded_export_history_identity");
    const auto declaration=DecodeNativeModelSpec(Object(Object(source.value("configuration")).value("model")));
    Require(!declaration.branch && declaration.frequencyHz==2000 && declaration.initialIsi==std::vector<double>({.01,.08,.16,.24}),
        "recorded_export_source_configuration");
    auto body=source;body.remove("sha256");
    Require(source.value("sha256")==QJsonValue(Text(PackageSha)) && NmsdkTools::CanonicalModelDataSha256(body)==Text(PackageSha),
        "recorded_export_package_semantic_sha");
}

QJsonObject ReadSource(PhaseLog& log)
{
    const auto* output=std::getenv("TIMELEARNER_EXECUTION_OUTPUT");
    const QDir inputs(QDir(QString::fromLocal8Bit(output)).filePath("../native-inputs"));
    const auto bindingRaw=BoundInput(inputs,"elder-source-binding.json",BindingBytes,BindingSha,8192);
    const auto binding=ParseStrictNativeJsonBytes(bindingRaw,8192);
    Require(binding.value("kind")==QJsonValue("timelearner_whole_recorded_model_input") && binding.value("schema_version")==QJsonValue(1) &&
        binding.value("status")==QJsonValue("whole_recorded_qz_verified") && binding.value("source_unchanged")==QJsonValue(true) &&
        binding.value("whole_stream_decompression_verified")==QJsonValue(true) &&
        Object(binding.value("source")).value("sha256")==QJsonValue(Text(RawSha)) &&
        Object(binding.value("source")).value("size")==QJsonValue(double(RawBytes)) &&
        Object(binding.value("full_primary_audit")).value("sha256")==QJsonValue(Text(AuditSha)),
        "recorded_export_audited_input_binding");
    log.Mark("read-compressed","enter");const auto readStart=Wall();
    auto packed=BoundInput(inputs,"elder-recorded-model.qz",PackedBytes,PackedSha,64*1024*1024);
    log.Mark("read-compressed","leave",{{"wall_seconds",Wall()-readStart}});
    const auto* bytes=reinterpret_cast<const unsigned char*>(packed.constData());
    const auto declared=(quint32(bytes[0])<<24)|(quint32(bytes[1])<<16)|(quint32(bytes[2])<<8)|quint32(bytes[3]);
    Require(declared==RawBytes && declared<=StrictMaximum,"recorded_export_qcompress_size_header");
    log.Mark("qUncompress","enter");const auto unpackStart=Wall();auto raw=qUncompress(packed);
    Require(raw.size()==RawBytes && Sha(raw)==Text(RawSha),"recorded_export_whole_raw_sha_or_size");
    log.Mark("qUncompress","leave",{{"wall_seconds",Wall()-unpackStart}});packed=QByteArray{};
    log.Mark("strict-parse","enter");const auto parseStart=Wall();auto source=ParseStrictNativeJsonBytes(raw,StrictMaximum);
    log.scope["parsed_source_retained"]=true;
    log.Mark("strict-parse","leave",{{"wall_seconds",Wall()-parseStart}});raw=QByteArray{};
    log.Mark("validate-full-package","enter");CheckPackage(source);
    log.scope["hash_bound_input_verified"]=true;log.Mark("validate-full-package","leave");return source;
}

struct ModelContext {
    UEPtr<UStorage> storage;
    UEPtr<UEnvironment> environment;
    std::unique_ptr<PreparedNativeLearnedState> prepared;
    double clock=0.;
    ~ModelContext(){prepared.reset();if(environment)environment->DestroyModel();}
    void Prepare(const QJsonObject& source,PhaseLog& log) {
        log.Mark("console-environment","enter");
        const auto& core=NmsdkTests::InitEngineForPulseLibTests();storage=core.storage;environment=core.environment;
        environment->DestroyModel();environment->SetUseIndTimeStepFlag(false);environment->GetTime().SetTime(0);
        Require(environment->CreateModel("NModel"),"recorded_export_environment_model");
        environment->GetModel()->SetGlobalTimeStep(2000);clock=environment->GetTime().GetDoubleTime();
        log.Mark("console-environment","leave");log.Mark("PrepareNativeLearnedState","enter");const auto start=Wall();
        prepared=PrepareNativeLearnedState(source,storage,environment,source.value("implementation_id").toString().toStdString());
        log.scope["terminalImportedHistory_extra_held"]=true;
        log.scope["terminalImportedHistory_held_during_model_phase"]=true;
        log.Mark("PrepareNativeLearnedState","leave",{{"wall_seconds",Wall()-start}});
    }
    NmsdkTools::ModelBoundarySources Ports() const {
        auto generator=prepared->dataset->GetComponentL<NPulseGeneratorTransit>("Generator1",true);
        Require(bool(generator),"recorded_export_imported_generator");return {{&generator->Output,"burst"}};
    }
    void Check() const {
        Require(bool(prepared) && prepared->service.State()==NativeTrainingState::Finished && !prepared->service.Search() &&
            !prepared->service.Certificate() && prepared->service.Outcome()==TrainingStatus::BudgetExhausted &&
            prepared->service.HasDetachedCompositeBoundary() && prepared->service.RequiresTerminalSelectionArchive() &&
            prepared->service.ModelEpoch()==21 && prepared->service.TranscriptModelEpoch()==20 &&
            prepared->modelRevision==ActualRevision,"recorded_export_import_not_diagnostic_closed_actual");
        Require(NmsdkTools::IdentifyModel(prepared->neuron.Get(),Ports()).value("sha256")==QJsonValue(Text(ActualRevision)),
            "recorded_export_actual_native_identity");
        const auto& declaration=prepared->sourceDeclaration?*prepared->sourceDeclaration:prepared->configuration.model;
        std::vector<int> attachments;for(const auto& p:prepared->parameters)attachments.push_back(p.length);
        const auto inspected=InspectNativePreparedChildren(declaration,prepared->neuron,prepared->dataset,attachments);
        Require(inspected.status==NativeModelBuildStatus::Adopted && inspected.effective==prepared->parameters &&
            inspected.modelRevision==ActualRevision && prepared->parameters.size()==4 &&
            environment->GetTime().GetDoubleTime()==clock,"recorded_export_effective_parameters_or_clock");
        std::size_t native=0,frames=0;for(const auto& r:prepared->service.CompositeMeasurements()) {
            native+=r.issuedNativeProbes;frames+=r.sampledFrames;
        }
        Require(prepared->service.CompositeMeasurements().size()==50 && native==299 && frames==1074557,
            "recorded_export_full_history_counters");
    }
};

enum class CostPhase { Parse,PrepareImport,History,ActualGraph,Serialize };
void Profile(CostPhase phase,const char* name)
{
    static bool used=false;
    Require(!used && ::testing::UnitTest::GetInstance()->test_to_run_count()==1,"recorded_export_requires_one_filter_per_fresh_process");
    used=true;PhaseLog log(name);
    try {
        auto source=ReadSource(log);
        if(phase==CostPhase::Serialize) {
            log.Mark("QJsonDocument-toJson-full","enter");const auto start=Wall();
            // Identical full indented serialization to the Console staged writer.
            // No field extraction, history pruning, or unbudgeted 780MB file copy.
            const auto bytes=QJsonDocument(source).toJson();
            log.Mark("QJsonDocument-toJson-full","leave",{{"wall_seconds",Wall()-start},{"serialized_bytes",double(bytes.size())},
                {"serialized_sha256",Sha(bytes)}});
            CheckPackage(source);
        }else if(phase!=CostPhase::Parse) {
            ModelContext model;model.Prepare(source,log);log.Mark("import-readback","enter");model.Check();
            const auto datasetBefore=NmsdkTools::IdentifyModel(model.prepared->dataset.Get());
            const auto parametersBefore=model.prepared->parameters;log.Mark("import-readback","leave");
            if(phase==CostPhase::History) {
                log.Mark("EncodeAndValidateNativeCandidateWindowServiceArchive","enter");const auto start=Wall();
                auto encoded=EncodeAndValidateNativeCandidateWindowServiceArchive(model.prepared->service);
                log.Mark("EncodeAndValidateNativeCandidateWindowServiceArchive","leave",{{"wall_seconds",Wall()-start}});
                Require(encoded.first.document==Object(Object(source.value("historical_state")).value("measurement_archive")) &&
                    encoded.second.Document()==encoded.first.document,"recorded_export_encoded_full_history_changed");
                log.Mark("CandidateWindowPortableTrainingProof-Replay-history20","enter");const auto replayStart=Wall();
                const auto proof=CandidateWindowPortableTrainingProof::Replay(std::move(encoded.second),
                    model.prepared->service.Plan().search.tolerances,HistoricalRevision,20);
                log.Mark("CandidateWindowPortableTrainingProof-Replay-history20","leave",{{"wall_seconds",Wall()-replayStart},
                    {"mathematical_certificate_present",bool(proof.Certificate())},{"training_certificate_promoted",false}});
                Require(proof.ModelRevision()==HistoricalRevision && proof.ModelEpoch()==20 && proof.Archive().Records().size()==50 &&
                    proof.Archive().ReferenceGroups()==model.prepared->service.CompositeReferenceGroupIds() &&
                    proof.Archive().FinalGroups()==model.prepared->service.CompositeFinalGroupIds() &&
                    bool(proof.References())==bool(model.prepared->service.References()),"recorded_export_replayed_history_binding");
                if(proof.References())Require(proof.References()->Inputs()==model.prepared->service.References()->Inputs(),
                    "recorded_export_reference_inputs_changed");
                // Keep encoded.first and proof (including moved native traces)
                // together until after the measured public factory ownership scope.
                log.Mark("history-representations-held","leave");
            }else if(phase==CostPhase::ActualGraph) {
                const auto expected=Object(source.value("neuron"));std::vector<std::string> images;
                for(const auto& value:expected.value("class_definitions").toArray()) {
                    const auto image=Object(value);Require(image.value("name").isString(),"recorded_export_image_name");
                    images.push_back(image.value("name").toString().toStdString());
                }
                log.Mark("ExportModelArchive-actual21","enter");const auto start=Wall();
                const auto archive=NmsdkTools::ExportModelArchive(model.prepared->neuron.Get(),Object(expected.value("metadata")),model.Ports(),images);
                log.Mark("ExportModelArchive-actual21","leave",{{"wall_seconds",Wall()-start},{"archive_sha256",archive.value("sha256")}});
                Require(NmsdkTools::SamePortableModelArchive(expected,archive) &&
                    NmsdkTools::ModelImageDefinitionsFingerprint(expected.value("class_definitions").toArray())==
                    NmsdkTools::ModelImageDefinitionsFingerprint(archive.value("class_definitions").toArray()) &&
                    Object(Object(archive.value("graph")).value("identity")).value("sha256")==QJsonValue(Text(ActualRevision)),
                    "recorded_export_actual_graph_or_image_closure_changed");
            }
            log.Mark("post-operation-readback","enter");model.Check();
            Require(model.prepared->parameters==parametersBefore && NmsdkTools::IdentifyModel(model.prepared->dataset.Get())==datasetBefore,
                "recorded_export_mutated_dataset_or_parameters");log.Mark("post-operation-readback","leave");
        }
        log.scope["terminalImportedHistory_extra_held"]=false;
        log.Mark("process","completed");
    }catch(const std::exception& error) {
        // The model/source locals have unwound before this failure marker.
        log.scope["parsed_source_retained"]=false;log.scope["terminalImportedHistory_extra_held"]=false;
        try{log.Mark("process","failed",{{"reason",QString::fromUtf8(error.what())}});}catch(...){}
        throw;
    }
}
}

TEST(NativeRecordedRecoveryArchive,ElderExportCostParse){Profile(CostPhase::Parse,"Parse");}
TEST(NativeRecordedRecoveryArchive,ElderExportCostPrepareImport){Profile(CostPhase::PrepareImport,"PrepareImport");}
TEST(NativeRecordedRecoveryArchive,ElderExportCostHistory){Profile(CostPhase::History,"History");}
TEST(NativeRecordedRecoveryArchive,ElderExportCostActualGraph){Profile(CostPhase::ActualGraph,"ActualGraph");}
TEST(NativeRecordedRecoveryArchive,ElderExportCostSerialize){Profile(CostPhase::Serialize,"Serialize");}
#endif

#pragma once
#include "RecordingRawContextStorage.h"
#include "TimeLearnerRecognitionRecording.h"
#include "../../Rdk/Core/Utilities/Recording/ArtifactContainer.h"
#include "../../Rdk/Core/Utilities/Recording/DiskRecordMap.h"

namespace NmsdkWorker {
// Read-only input capability. The caller supplies one explicit closed source,
// its expected whole SHA/size, the signed index member and a scratch budget.
// No output session, directory guessing or model calculation is involved.
class RecordedRecognitionProofInput final:public NMSDK::TimeLearner::NativeRecognitionProofResolver {
    QString path;
    std::shared_ptr<RDK::Recording::ArtifactContainer> source;
    RDK::Recording::DiskRecordMap objects,readouts;
    static void Keys(const QJsonObject& value,std::initializer_list<const char*> names) {
        Require(value.size()==int(names.size()),"recorded_proof_index_fields");
        for(const auto name:names)Require(value.contains(name),"recorded_proof_index_fields");
    }
    static QJsonObject Parse(const QByteArray& raw) {
        return NMSDK::TimeLearner::ParseStrictNativeJsonObject(raw.toStdString(),RDK::Recording::MaximumChunkBytes);
    }
    static QString ContentId(const QJsonObject& reference) {
        return NMSDK::TimeLearner::NativeRecognitionReferenceContentId(reference);
    }
    static void Digest(const QString& text) {
        ContentId({{"kind","nmsdk_recorded_recognition_samples"},{"schema_version",2},{"content_id",text}});
    }
    static RDK::Recording::TracePosition Position(const QJsonObject& reference) {
        return {detail::ContextCount(reference["offset"]),detail::ContextCount(reference["sequence"]),
            detail::ContextCount(reference["preceding_raw_bytes"])};
    }
    static QString Prefix(const QJsonObject& reference) {
        return QString::number(qulonglong(detail::ContextCount(reference["stream"])))+"/"+
            QString::number(qulonglong(detail::ContextCount(reference["trial"])))+"/";
    }
    QJsonObject Object(const QString& id) {return Parse(objects.Get(id));}
    void CheckAuxiliary(const QJsonObject& reference,const QJsonObject& identity,
        const QJsonObject& status,std::uint64_t count) {
        Keys(reference,{"stream","trial","offset","sequence","preceding_raw_bytes"});
        const auto stream=detail::ContextCount(reference["stream"]),trial=detail::ContextCount(reference["trial"]);
        std::ifstream input(std::filesystem::u8path(path.toUtf8().constData()),std::ios::binary);
        Require(input.is_open(),"recorded_proof_auxiliary_open");
        RDK::Recording::ChunkTraceReader reader(input,Position(reference));RDK::Recording::Frame frame;
        Require(reader.Next(frame),"recorded_proof_auxiliary_trial_missing");source->VerifyFrame(frame);
        Require(frame.type==RDK::Recording::RecordType::Trial && frame.stream==stream && frame.schema==stream &&
            frame.trial==trial && RDK::Recording::RecordingJson::Decode(frame.payload)==identity,
            "recorded_proof_auxiliary_identity_changed");const auto revision=frame.revision;
        for(;;) {
            Require(reader.Next(frame),"recorded_proof_auxiliary_not_closed");source->VerifyFrame(frame);
            if(frame.stream!=stream || frame.trial!=trial)continue;
            Require(frame.schema==stream && frame.revision==revision,"recorded_proof_auxiliary_revision_changed");
            if(frame.type==RDK::Recording::RecordType::Sample)continue;
            Require(frame.type==RDK::Recording::RecordType::Observation,"recorded_proof_auxiliary_unexpected_record");
            auto actual=RDK::Recording::RecordingJson::Decode(frame.payload);
            Require(actual["sample_count"]==QJsonValue(double(count)),"recorded_proof_auxiliary_count_changed");
            actual.remove("sample_count");Require(actual==status,"recorded_proof_auxiliary_status_changed");return;
        }
    }
    void CheckSegments(const QJsonObject& entry) {
        const auto local=entry["samples"].toObject();const auto count=detail::ContextCount(entry["lt_segments"]);
        for(std::uint64_t i=0;i<count;++i) {
            const auto segment=Parse(readouts.Get(Prefix(local)+QString::number(qulonglong(i))));
            Keys(segment,{"kind","schema_version","identity","values","availability","sample_count","status"});
            Require(segment["kind"]==QJsonValue("nmsdk_recorded_lt_readout_segment") && segment["schema_version"]==QJsonValue(1) &&
                segment["identity"].isObject() && segment["values"].isObject() && segment["availability"].isObject() &&
                segment["status"].isObject(),"recorded_proof_auxiliary_schema");
            auto identity=segment["identity"].toObject();const auto values=segment["values"].toObject(),flags=segment["availability"].toObject();
            Require(identity["physical_stream"]==local["stream"] && identity["physical_trial"]==local["trial"] &&
                identity["role"]==QJsonValue("lt_readout") && identity["availability_stream"]==flags["stream"] &&
                values["stream"]!=flags["stream"],"recorded_proof_auxiliary_physical_binding");
            const auto rows=detail::ContextCount(segment["sample_count"]);
            CheckAuxiliary(values,identity,segment["status"].toObject(),rows);
            identity["role"]="lt_readout_availability";identity["values_stream"]=values["stream"];
            CheckAuxiliary(flags,identity,segment["status"].toObject(),rows);
        }
    }
public:
    bool Contains(const QString& id) {return objects.Contains(id);}
    RecordedRecognitionProofInput(const QString& container,std::uint64_t bytes,const QString& sha,
        const QJsonObject& index,const QString& scratch,std::uint64_t maximumIndexBytes)
        :path(container),objects(scratch),readouts(scratch) {
        Digest(sha);const QFileInfo info(path);
        Require(info.isAbsolute() && info.isFile() && !info.isSymLink() && info.size()>=0 &&
            std::uint64_t(info.size())==bytes,"recorded_proof_source_size_or_path");
        Keys(index,{"path","bytes","sha256"});Require(index["path"]==QJsonValue("recording-objects/index.jsonl") &&
            index["sha256"].isString(),"recorded_proof_index_reference");Digest(index["sha256"].toString());
        const auto indexBytes=detail::ContextCount(index["bytes"]);
        Require(indexBytes>0 && indexBytes<=maximumIndexBytes,"recorded_proof_index_disk_budget");
        source=std::make_shared<RDK::Recording::ArtifactContainer>(path,scratch,sha);
        QTemporaryFile spool(QDir(scratch).filePath(".nmrec-proof-input-XXXXXX"));Require(spool.open(),"recorded_proof_index_spool_open");
        {detail::ContextFileBuffer buffer(spool);std::ostream output(&buffer);
            source->CopyMember(index["path"].toString(),indexBytes,index["sha256"].toString(),output,maximumIndexBytes);
            output.flush();Require(bool(output) && spool.size()==qint64(indexBytes),"recorded_proof_index_spool_write");}
        Require(spool.seek(0),"recorded_proof_index_spool_seek");bool header=false;
        while(!spool.atEnd()) {
            auto line=spool.readLine(RDK::Recording::MaximumChunkBytes+2);
            Require(!line.isEmpty() && line.endsWith('\n') && line.size()<=int(RDK::Recording::MaximumChunkBytes)+1,
                "recorded_proof_index_line_budget_or_truncation");line.chop(1);const auto value=Parse(line);
            if(!header) {
                Keys(value,{"kind","schema_version"});Require(value["kind"]==QJsonValue("nmsdk_session_recognition_objects") &&
                    value["schema_version"]==QJsonValue(1),"recorded_proof_index_header");header=true;continue;
            }
            if(value.contains("content_id")) {
                Keys(value,{"content_id","samples","raw_context","lt_segments"});Require(value["content_id"].isString() &&
                    value["samples"].isObject() && value["raw_context"].isObject(),"recorded_proof_index_object");
                const auto id=value["content_id"].toString();Digest(id);detail::ContextCount(value["lt_segments"]);
                Require(!objects.Contains(id),"recorded_proof_index_duplicate_object");objects.Put(id,line);
            } else {
                Keys(value,{"lt_segment_key","segment"});Require(value["lt_segment_key"].isString() && value["segment"].isObject(),
                    "recorded_proof_index_segment");const auto key=value["lt_segment_key"].toString();
                Require(!readouts.Contains(key),"recorded_proof_index_duplicate_segment");
                readouts.Put(key,QJsonDocument(value["segment"].toObject()).toJson(QJsonDocument::Compact));
            }
        }
        Require(header,"recorded_proof_index_empty");
    }
    std::shared_ptr<NMSDK::TimeLearner::NativeRecognitionRecording> Bind(const QJsonObject& reference,
        const NMSDK::TimeLearner::NativeRecognitionTrialRequest& request,const QJsonObject& observation) override {
        const auto entry=Object(ContentId(reference));const auto local=entry["samples"].toObject();
        Keys(local,{"kind","schema_version","container","stream","trial","channels","offset","sequence","preceding_raw_bytes"});
        Require(local["kind"]==QJsonValue("nmsdk_recorded_recognition_samples") && local["schema_version"]==QJsonValue(1) &&
            local["container"]==QJsonValue("recording.nmrec") && observation["samples_ref"]==QJsonValue(reference),
            "recorded_proof_local_reference");CheckSegments(entry);
        const auto stream=detail::ContextCount(local["stream"]),trial=detail::ContextCount(local["trial"]),channels=detail::ContextCount(local["channels"]);
        Require(stream>0 && trial>0 && channels>0,"recorded_proof_local_shape");
        auto packet=observation;packet["samples_ref"]=local;const auto position=Position(local);
        auto result=std::make_shared<NMSDK::TimeLearner::NativeRecognitionRecording>();result->reference=reference;
        result->openSamples=[path=path,source=source,position,stream,trial,channels,threshold=request.recordThresholdPotential,packet] {
            return std::make_unique<RecordedRecognitionReader>(path,position,stream,trial,channels,threshold,packet,
                [source](const RDK::Recording::Frame& frame){source->VerifyFrame(frame);});
        };return result;
    }
    void RestoreRawContext(NMSDK::TimeLearner::NativeRecognitionTrialObservation& observation) override {
        Require(bool(observation.request.recording),"recorded_proof_binding_missing");
        const auto id=ContentId(observation.request.recording->reference);const auto entry=Object(id);
        RestoreRecognitionRawContextSnapshot(path,entry["raw_context"].toObject(),id,observation,
            [source=source](const RDK::Recording::Frame& frame){source->VerifyFrame(frame);});
    }
};
}

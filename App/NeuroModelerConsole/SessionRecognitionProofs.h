#pragma once
#include "TimeLearnerRecognitionRecording.h"
#include "RecordingRawContextStorage.h"
#include "../../Rdk/Core/Utilities/Recording/DiskRecordMap.h"

namespace NmsdkWorker {
// Explicit context for proofs produced by this job. Foreign inputs require a
// separately verified capsule resolver; this class never searches other roots.
// Neither the owner nor the recording session holds this context, avoiding an
// owner/context cycle. FinishIndex must precede closing the owner.
class SessionRecognitionProofs final:
    public NMSDK::TimeLearner::NativeRecognitionProofStore,
    public NMSDK::TimeLearner::NativeRecognitionProofResolver,
    public std::enable_shared_from_this<SessionRecognitionProofs> {
    std::shared_ptr<NativeJobRecording> owner;
    RDK::Recording::DiskRecordMap objects,readouts;
    bool finished=false;
    static QString Scratch(const std::shared_ptr<NativeJobRecording>& owner) {
        Require(bool(owner),"recognition_proof_session_missing");return QFileInfo(owner->Path()).absolutePath();
    }
    static QString Key(const QJsonObject& reference) {
        return NMSDK::TimeLearner::NativeRecognitionReferenceContentId(reference);
    }
    QJsonObject Object(const QString& id) {
        // A missing reference is an input error; a corrupt owned index is a
        // mandatory recording failure and must invalidate its session.
        Require(objects.Contains(id),"recognition_proof_object_missing");QJsonObject result;
        owner->Boundary([&]{result=NMSDK::TimeLearner::ParseStrictNativeJsonObject(
            objects.Get(id).toStdString(),RDK::Recording::MaximumChunkBytes);});owner->Check();return result;
    }
    void Register(const NMSDK::TimeLearner::NativeRecognitionTrialObservation& observation,std::uint64_t segments) {
        using namespace NMSDK::TimeLearner;
        Require(!finished && observation.request.recording &&
            observation.request.recording->sinkIdentity.lock().get()==owner.get(),"recognition_proof_foreign_output_session");
        const auto id=NativeRecognitionContentId(observation);
        const auto local=observation.request.recording->reference;
        Require(local["schema_version"]==QJsonValue(1),"recognition_proof_local_reference_required");
        if(objects.Contains(id)) {
            const auto prior=Object(id);
            Require(prior["samples"]==QJsonValue(local) && prior["lt_segments"]==QJsonValue(double(segments)),
                "recognition_proof_content_has_different_carrier");
            return;
        }
        const auto raw=WriteRecognitionRawContextSnapshot(owner,observation,id);
        objects.Put(id,QJsonDocument(QJsonObject{{"content_id",id},{"samples",local},{"raw_context",raw},
            {"lt_segments",double(segments)}}).toJson(QJsonDocument::Compact));
    }
public:
    bool Contains(const QString& id) {owner->Check();return objects.Contains(id);}
    explicit SessionRecognitionProofs(std::shared_ptr<NativeJobRecording> owner)
        :owner(std::move(owner)),objects(Scratch(this->owner)),readouts(Scratch(this->owner)) {}

    std::shared_ptr<NMSDK::TimeLearner::NativeRecognitionRecording> MakeRecording(
        const NMSDK::TimeLearner::NativeRecognitionTrialRequest& request,std::size_t channels,LTRecordingSource source={}) {
        Require(!finished,"recognition_proof_index_closed");
        auto self=shared_from_this();auto count=std::make_shared<std::uint64_t>(0);
        auto hooks=RecordRecognitionTrial(request,channels,owner,std::move(source),[self,count](const QJsonObject& segment) {
            Require(!self->finished && *count<9007199254740991ULL,"recognition_proof_readout_count");
            const auto identity=segment["identity"].toObject();
            const auto key=QString::number(qulonglong(detail::ContextCount(identity["physical_stream"])))+"/"+
                QString::number(qulonglong(detail::ContextCount(identity["physical_trial"])))+"/"+QString::number(qulonglong(*count));
            self->readouts.Put(key,QJsonDocument(segment).toJson(QJsonDocument::Compact));++*count;
        });
        const auto close=hooks->onObservation;
        hooks->onObservation=[self,count,close](const NMSDK::TimeLearner::NativeRecognitionTrialObservation& observation) {
            // Latch IO failures here; only the outer job may throw Check().
            // A recording failure must not rewrite the physical observation.
            self->owner->Boundary([&]{close(observation);});
            self->owner->Boundary([&]{self->Register(observation,*count);});
        };
        return hooks;
    }
    QJsonObject Store(const NMSDK::TimeLearner::NativeRecognitionTrialObservation& observation) override {
        Require(observation.request.recording && observation.request.recording->sinkIdentity.lock().get()==owner.get(),
            "recognition_proof_foreign_output_session");
        owner->Check();const auto id=NMSDK::TimeLearner::NativeRecognitionContentId(observation);
        Require(objects.Contains(id),"recognition_proof_observation_not_registered");
        return {{"kind","nmsdk_recorded_recognition_samples"},{"schema_version",2},{"content_id",id}};
    }
    std::shared_ptr<NMSDK::TimeLearner::NativeRecognitionRecording> Bind(const QJsonObject& reference,
        const NMSDK::TimeLearner::NativeRecognitionTrialRequest& request,const QJsonObject& observation) override {
        const auto entry=Object(Key(reference));const auto local=entry["samples"].toObject();
        Require(observation["samples_ref"]==QJsonValue(reference),"recognition_proof_metadata_reference_changed");
        auto packet=observation;packet["samples_ref"]=local;
        auto result=std::make_shared<NMSDK::TimeLearner::NativeRecognitionRecording>();result->reference=reference;
        const RDK::Recording::TracePosition position{detail::ContextCount(local["offset"]),
            detail::ContextCount(local["sequence"]),detail::ContextCount(local["preceding_raw_bytes"])};
        const auto stream=detail::ContextCount(local["stream"]),trial=detail::ContextCount(local["trial"]),channels=detail::ContextCount(local["channels"]);
        result->openSamples=[owner=owner,position,stream,trial,channels,threshold=request.recordThresholdPotential,packet] {
            return OpenRecordedRecognition(owner,position,stream,trial,channels,threshold,packet);
        };
        return result;
    }
    void RestoreRawContext(NMSDK::TimeLearner::NativeRecognitionTrialObservation& observation) override {
        Require(bool(observation.request.recording),"recognition_proof_binding_missing");
        const auto id=Key(observation.request.recording->reference);const auto entry=Object(id);
        owner->Boundary([&]{RestoreRecognitionRawContextSnapshot(owner->Path(),entry["raw_context"].toObject(),id,observation);});
        owner->Check();
    }
    QJsonObject FinishIndex() {
        Require(!finished,"recognition_proof_index_already_closed");owner->Check();QJsonObject result;
        owner->Boundary([&] {
            QTemporaryFile spool(QDir(QFileInfo(owner->Path()).absolutePath()).filePath(".nmrec-proof-index-XXXXXX"));
            Require(spool.open(),"recognition_proof_index_spool_open");QCryptographicHash sha(QCryptographicHash::Sha256);
            const auto write=[&](const QByteArray& bytes){Require(spool.write(bytes)==bytes.size(),"recognition_proof_index_write");sha.addData(bytes);};
            write("{\"kind\":\"nmsdk_session_recognition_objects\",\"schema_version\":1}\n");
            objects.ForEach([&](const QString&,const QByteArray& value){write(value+'\n');});
            readouts.ForEach([&](const QString& key,const QByteArray& value) {
                write(QJsonDocument(QJsonObject{{"lt_segment_key",key},{"segment",QJsonDocument::fromJson(value).object()}}).toJson(QJsonDocument::Compact)+'\n');
            });
            Require(spool.flush(),"recognition_proof_index_flush");const auto bytes=spool.size();const auto name=spool.fileName();spool.close();
            std::ifstream input(std::filesystem::u8path(name.toUtf8().constData()),std::ios::binary);
            Require(input.is_open(),"recognition_proof_index_spool_read");
            result=owner->WriteMemberStream("recording-objects/index.jsonl",input,std::uint64_t(bytes),QString::fromLatin1(sha.result().toHex()),"recognition_objects");
        });owner->Check();finished=true;return result;
    }
};
}

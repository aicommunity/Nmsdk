#pragma once
#include "TimeLearnerJobSource.h"
#include "RecordedRecognitionProofInput.h"
#include "SessionRecognitionProofs.h"
#include <QTemporaryDir>

namespace NmsdkWorker {
inline void WriteRecordingInputProvenance(const QString& directory,const NativeRecordingInputSpec& specification,QJsonArray& artifacts) {
    if(!specification.present)return;
    artifacts.append(Write(directory,"recording-input.json",Signed({{"kind","timelearner_recording_input_context"},{"schema_version",1},
        {"source_job_sha256",specification.envelopeSha256},{"original_input_path",specification.inputPath},
        {"recording_sources",specification.sources}})));
}
// One explicit resolver for a job's declared input sources and its optional
// output store. Routing lives on disk, never in a growing in-memory ID map.
// A binding keeps this context/scratch alive without acquiring output callbacks.
class RecordingProofContext final:
    public NMSDK::TimeLearner::NativeRecognitionProofResolver,
    public std::enable_shared_from_this<RecordingProofContext> {
    std::shared_ptr<QTemporaryDir> scratch;
    RDK::Recording::DiskRecordMap routes;
    std::vector<std::shared_ptr<RecordedRecognitionProofInput>> sources;
    std::shared_ptr<SessionRecognitionProofs> output;
    class BoundReader final:public NMSDK::TimeLearner::NativeRecognitionSampleReader {
        std::shared_ptr<RecordingProofContext> context;
        std::unique_ptr<NMSDK::TimeLearner::NativeRecognitionSampleReader> source;
    public:
        BoundReader(std::shared_ptr<RecordingProofContext> context,
            std::unique_ptr<NMSDK::TimeLearner::NativeRecognitionSampleReader> source)
            :context(std::move(context)),source(std::move(source)){Require(bool(this->source),"recording_proof_reader_missing");}
        bool Next(NMSDK::TimeLearner::NativeRecognitionTrialSample& sample) override {return source->Next(sample);}
    };
    static QString Scratch(const std::shared_ptr<QTemporaryDir>& directory) {
        Require(directory && directory->isValid(),"recording_input_scratch_open");return directory->path();
    }
    static QString SourcePath(const QString& root,const QString& relative) {
        const auto canonicalRoot=QDir(root).canonicalPath();
        Require(!canonicalRoot.isEmpty(),"recording_input_root_missing");QString actual=root;
        for(const auto& part:relative.split('/')) {
            Require(!part.isEmpty() && part!="." && part!="..","recording_input_path_escape");
            actual=QDir(actual).filePath(part);Require(!QFileInfo(actual).isSymLink(),"recording_input_source_symlink");
        }
        const auto canonical=QFileInfo(actual).canonicalFilePath();
        Require(!canonical.isEmpty() && QFileInfo(canonical).isFile(),"recording_input_source_missing");
        const auto within=QDir(canonicalRoot).relativeFilePath(canonical);
        Require(!QDir::isAbsolutePath(within) && within!=".." && !within.startsWith("../"),"recording_input_path_escape");
        return canonical;
    }
    NMSDK::TimeLearner::NativeRecognitionProofResolver& Select(const QString& id) {
        const bool own=output && output->Contains(id),foreign=routes.Contains(id);
        Require(!(own && foreign),"recording_proof_source_ambiguous");
        if(own)return *output;
        Require(foreign,"recording_proof_source_missing");
        bool ok=false;const auto ordinal=routes.Get(id).toUInt(&ok);
        Require(ok && ordinal<sources.size(),"recording_proof_route_corrupt");return *sources[ordinal];
    }
public:
    explicit RecordingProofContext(const NativeRecordingInputSpec& specification)
        :scratch(std::make_shared<QTemporaryDir>()),routes(Scratch(scratch)) {
        if(!specification.present)return;
        Require(!specification.sources.empty() && specification.sources.size()<=64,"recording_input_source_count");
        for(const auto& value:specification.sources) {
            const auto declaration=value.toObject();const auto container=declaration["container"].toObject();
            const auto path=SourcePath(specification.root,container["path"].toString());
            auto source=std::make_shared<RecordedRecognitionProofInput>(path,detail::ContextCount(container["bytes"]),
                container["sha256"].toString(),declaration["index"].toObject(),Scratch(scratch),
                detail::ContextCount(declaration["maximum_index_bytes"]));
            const auto ordinal=sources.size();sources.push_back(source);
            for(const auto& item:declaration["content_ids"].toArray()) {
                const auto id=item.toString();
                Require(!routes.Contains(id),"recording_input_duplicate_route");
                Require(source->Contains(id),"recording_input_declared_proof_missing");
                routes.Put(id,QByteArray::number(qulonglong(ordinal)));
            }
        }
    }
    void AttachOutput(std::shared_ptr<SessionRecognitionProofs> store) {
        Require(store && !output,"recording_proof_output_duplicate_or_missing");output=std::move(store);
    }
    std::shared_ptr<NMSDK::TimeLearner::NativeRecognitionRecording> Bind(const QJsonObject& reference,
        const NMSDK::TimeLearner::NativeRecognitionTrialRequest& request,const QJsonObject& observation) override {
        const auto id=NMSDK::TimeLearner::NativeRecognitionReferenceContentId(reference);
        auto result=Select(id).Bind(reference,request,observation);Require(result && result->openSamples,"recording_proof_binding_missing");
        const auto open=result->openSamples;
        result->openSamples=[self=shared_from_this(),open]{return std::make_unique<BoundReader>(self,open());};return result;
    }
    void RestoreRawContext(NMSDK::TimeLearner::NativeRecognitionTrialObservation& observation) override {
        Require(bool(observation.request.recording),"recording_proof_binding_missing");
        const auto id=NMSDK::TimeLearner::NativeRecognitionReferenceContentId(observation.request.recording->reference);
        Select(id).RestoreRawContext(observation);
    }
};
}

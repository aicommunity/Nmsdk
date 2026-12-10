#pragma once
#include "TimeLearnerRecording.h"
#include "TimeLearner/NativeRecognitionRawContext.h"
#include "TimeLearner/NativeRecognitionProofResolver.h"
#include "../../Rdk/Core/Utilities/Recording/SnapshotObjectInput.h"
#include <array>
#include <fstream>
#include <filesystem>
#include <limits>
#include <cmath>

namespace NmsdkWorker {
namespace detail {
class ContextFileBuffer:public std::streambuf {
    QFile& file;std::array<char,65536> bytes{};
    bool Flush(){const auto n=pptr()-pbase();if(n && file.write(pbase(),n)!=n)return false;setp(bytes.data(),bytes.data()+bytes.size());return true;}
protected:
    int_type overflow(int_type value) override {
        if(!Flush())return traits_type::eof();
        if(!traits_type::eq_int_type(value,traits_type::eof())){*pptr()=traits_type::to_char_type(value);pbump(1);}
        return traits_type::not_eof(value);
    }
    int sync() override{return Flush() && file.flush()?0:-1;}
public:
    explicit ContextFileBuffer(QFile& file):file(file){setp(bytes.data(),bytes.data()+bytes.size());}
};
inline std::uint64_t ContextCount(const QJsonValue& value) {
    const auto number=value.toDouble(-1.);
    Require(value.isDouble() && std::isfinite(number) && number>=0. && number<=9007199254740991. &&
        std::floor(number)==number,"recognition_raw_context_reference_count");return std::uint64_t(number);
}
inline QJsonObject ContextIdentity(const NMSDK::TimeLearner::NativeRecognitionTrialObservation& o,const QString& id) {
    NMSDK::TimeLearner::NativeRecognitionReferenceContentId({
        {"kind","nmsdk_recorded_recognition_samples"},{"schema_version",2},{"content_id",id}});
    QJsonObject identity{{"kind","recognition_raw_context"},{"content_id",id}};
    if(!o.modelBefore.empty())identity["model_revision_sha256"]=QString::fromStdString(o.modelBefore);
    return identity;
}
}
inline std::uint64_t RecognitionRawContextBytes(const NMSDK::TimeLearner::NativeRecognitionTrialObservation& o) {
    Require(o.request.pattern.GetRows()>=0 && o.request.pattern.GetCols()>=0,"recognition_raw_context_pattern_shape");
    std::uint64_t bytes=80;
    const auto add=[&](std::uint64_t count){Require(count<=(9007199254740991ULL-bytes)/8,
        "recognition_raw_context_size");bytes+=count*8;};
    add(std::uint64_t(o.request.pattern.GetRows())*std::uint64_t(o.request.pattern.GetCols()));
    add(o.stimulusTimes.size());add(o.spikeTimes.size());return bytes;
}
// Dedicated snapshot-only stream; this is numeric observation context, never a
// model snapshot or a physical trial. The caller has already computed contentId
// from its closed observation and will bind it again during proof validation.
inline QJsonObject WriteRecognitionRawContextSnapshot(const std::shared_ptr<NativeJobRecording>& owner,
    const NMSDK::TimeLearner::NativeRecognitionTrialObservation& o,const QString& contentId) {
    owner->Check();QJsonObject result;
    owner->Boundary([&] {
        const auto bytes=RecognitionRawContextBytes(o);
        const auto identity=detail::ContextIdentity(o,contentId);
        QTemporaryFile spool(QDir(QFileInfo(owner->Path()).absolutePath()).filePath(".nmrec-raw-context-XXXXXX"));
        Require(spool.open(),"recognition_raw_context_spool_open");
        {detail::ContextFileBuffer buffer(spool);std::ostream output(&buffer);
            NMSDK::TimeLearner::WriteNativeRecognitionRawContext(o,output);output.flush();
            Require(bool(output) && spool.size()==qint64(bytes),"recognition_raw_context_spool_write");}
        const auto name=spool.fileName();spool.close();
        std::ifstream input(std::filesystem::u8path(name.toUtf8().constData()),std::ios::binary);
        Require(input.is_open(),"recognition_raw_context_spool_read");
        RDK::Recording::TraceSchema schema;schema.type=RDK::Recording::ValueType::Int32;
        schema.channels.append(QJsonObject{{"name","recognition_raw_context"},{"units","bytes"},
            {"source","native_recognition.metadata_raw_context/schema1"}});
        const auto stream=owner->RegisterSharedStream(schema);auto& session=owner->Session();
        if(o.modelBefore.empty())session.BeginTrial(stream,identity);
        else session.BeginTrialWithRevision(stream,identity,QString::fromStdString(o.modelBefore));
        owner->Check();const auto position=session.TrialPosition(stream);const auto trial=session.TrialId(stream);
        session.AppendSnapshotStream(stream,input,bytes);
        session.EndObservation(stream,{{"complete",true},{"valid",true},{"reason","raw_context_stored"}});
        owner->Check();owner->Flush();
        result={{"kind","nmsdk_recorded_raw_context"},{"schema_version",1},{"stream",double(stream)},
            {"trial",double(trial)},{"offset",double(position.offset)},{"sequence",double(position.sequence)},
            {"preceding_raw_bytes",double(position.rawBytes)},{"bytes",double(bytes)},{"identity",identity}};
    });owner->Check();return result;
}
// Source provenance/whole-container verification belongs to the input resolver.
// An owned live prefix must instead be guarded by that session's error boundary.
// Caller subsequently checks unchanged semantic metadata and raw content ID.
inline void RestoreRecognitionRawContextSnapshot(const QString& path,const QJsonObject& reference,
    const QString& contentId,NMSDK::TimeLearner::NativeRecognitionTrialObservation& o,
    std::function<void(const RDK::Recording::Frame&)> verifyFrame={}) {
    const auto names=reference.keys();
    Require(std::set<QString>(names.begin(),names.end())==std::set<QString>{"kind","schema_version","stream","trial",
        "offset","sequence","preceding_raw_bytes","bytes","identity"} &&
        reference["kind"]==QJsonValue("nmsdk_recorded_raw_context") && reference["schema_version"]==QJsonValue(1),
        "recognition_raw_context_reference_schema");
    const auto bytes=detail::ContextCount(reference["bytes"]);
    Require(bytes==RecognitionRawContextBytes(o) && reference["identity"]==QJsonValue(detail::ContextIdentity(o,contentId)),
        "recognition_raw_context_reference_identity_or_shape");
    std::ifstream source(std::filesystem::u8path(path.toUtf8().constData()),std::ios::binary);
    Require(source.is_open(),"recognition_raw_context_source_open");
    RDK::Recording::TracePosition position{detail::ContextCount(reference["offset"]),detail::ContextCount(reference["sequence"]),
        detail::ContextCount(reference["preceding_raw_bytes"])};
    RDK::Recording::SnapshotObjectInput buffer(source,position,detail::ContextCount(reference["stream"]),
        detail::ContextCount(reference["trial"]),reference["identity"].toObject(),bytes,std::move(verifyFrame));
    std::istream raw(&buffer);raw.exceptions(std::ios::badbit);
    NMSDK::TimeLearner::RestoreNativeRecognitionRawContext(o,raw);buffer.CheckComplete();
}
}

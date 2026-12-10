#pragma once
#include "TimeLearner/ConfiguredNativeTraining.h"
#include "TimeLearner/ModelIdentity.h"
#include <QCryptographicHash>
#include <QDir>
#include <QFile>
#include <QFileInfo>
#include <QJsonObject>
#include <QJsonArray>
#include <QRegularExpression>
#include <cmath>
#include <cstdint>
#include <set>
#include <stdexcept>
#include "../../Rdk/Core/Utilities/Recording/ModelObjectStore.h"

namespace NmsdkWorker {
// A transport indirection, not a smaller learned-state schema. The complete
// source object is restored before the ordinary signed job decoder sees it.
inline constexpr qint64 NativeJobMaximumBytes=256ll*1024*1024;
inline constexpr qint64 NativeJobSourceMaximumBytes=1024ll*1024*1024;
inline void JobSourceRequire(bool value,const char* reason)
{if(!value)throw std::invalid_argument(reason);}
inline void JobSourceKeys(const QJsonObject& object,const std::set<QString>& keys)
{
    JobSourceRequire(object.size()==int(keys.size()),"job_source_field_set");
    for(const auto& key:keys)JobSourceRequire(object.contains(key),"job_source_field_set");
}
struct NativeRecordingInputSpec {
    bool present=false;
    QString root,inputPath,envelopeSha256;
    QJsonArray sources;
};
inline QJsonObject DecodeRecordingSourceJob(const QJsonObject& document,const QString& path,NativeRecordingInputSpec& context)
{
    JobSourceKeys(document,{"kind","schema_version","job","recording_sources","sha256"});
    JobSourceRequire(!context.present && document["kind"]==QJsonValue("timelearner_recorded_source_job") &&
        document["schema_version"]==QJsonValue(1) && document["job"].isObject() && document["recording_sources"].isArray(),
        "recording_source_job_schema");
    auto body=document;body.remove("sha256");
    JobSourceRequire(document["sha256"]==QJsonValue(NmsdkTools::CanonicalModelDataSha256(body)),"recording_source_job_digest");
    const auto sources=document["recording_sources"].toArray();
    JobSourceRequire(!sources.empty() && sources.size()<=64,"recording_source_count");
    const QRegularExpression digest("^[0-9a-f]{64}$");
    const auto count=[](const QJsonValue& value) {
        const auto n=value.toDouble(-1.);
        JobSourceRequire(value.isDouble() && std::isfinite(n) && n>=1. && n<=9007199254740991. && std::floor(n)==n,
            "recording_source_integer");return std::uint64_t(n);
    };
    for(const auto& value:sources) {
        JobSourceRequire(value.isObject(),"recording_source_object");const auto source=value.toObject();
        JobSourceKeys(source,{"container","index","maximum_index_bytes","content_ids"});
        JobSourceRequire(source["container"].isObject() && source["index"].isObject() && source["content_ids"].isArray() &&
            !source["content_ids"].toArray().empty(),"recording_source_object");
        const auto container=source["container"].toObject();const auto index=source["index"].toObject();
        JobSourceKeys(container,{"path","bytes","sha256"});JobSourceKeys(index,{"path","bytes","sha256"});
        const auto relative=container["path"].toString();const auto parts=relative.split('/');
        JobSourceRequire(container["path"].isString() && !relative.isEmpty() && !QDir::isAbsolutePath(relative) &&
            !relative.contains('\\') && !relative.contains(':') && !parts.contains("..") && !parts.contains(".") &&
            !parts.contains("") && QDir::cleanPath(relative)==relative && relative.toUtf8().size()<=4096,
            "recording_source_path_escape");
        for(const auto c:relative)JobSourceRequire(c.unicode()>=32,"recording_source_path_escape");
        count(container["bytes"]);const auto indexBytes=count(index["bytes"]);
        JobSourceRequire(index["path"]==QJsonValue("recording-objects/index.jsonl") &&
            indexBytes<=count(source["maximum_index_bytes"]) && count(source["maximum_index_bytes"])<=std::uint64_t(NativeJobSourceMaximumBytes),
            "recording_source_index_budget");
        for(const auto& ref:{container,index})JobSourceRequire(ref["sha256"].isString() &&
            digest.match(ref["sha256"].toString()).hasMatch(),"recording_source_digest");
        for(const auto& id:source["content_ids"].toArray())JobSourceRequire(id.isString() && digest.match(id.toString()).hasMatch(),
            "recording_source_content_id");
        // Duplicate routing IDs are rejected by the disk-backed resolver. The
        // document decoder must not grow an additional in-memory ID set.
    }
    const QFileInfo input(path);const auto root=input.absolutePath();
    JobSourceRequire(!input.isSymLink() && !QFileInfo(root).isSymLink(),"recording_source_job_symlink");
    context.root=root;context.inputPath=input.absoluteFilePath();context.sources=sources;
    context.envelopeSha256=document["sha256"].toString();context.present=true;
    return document["job"].toObject();
}
inline QJsonObject ReadNativeJobDocument(const QString& path,NativeRecordingInputSpec* context=nullptr)
{
    JobSourceRequire(!context || !context->present,"recording_source_context_reused");
    QFile file(path);JobSourceRequire(file.open(QIODevice::ReadOnly),"job_input_unreadable");
    JobSourceRequire(file.size()>0 && file.size()<=NativeJobMaximumBytes,"job_input_size_out_of_range");
    auto document=NMSDK::TimeLearner::ParseStrictNativeJsonBytes(file.readAll(),NativeJobMaximumBytes);
    const auto expand=[&](const QJsonObject& value,const QString& sourcePath) {
        if(value["kind"]!=QJsonValue("nmsdk_model_transport"))return value;
        return RDK::Recording::ModelObjectStore(QFileInfo(sourcePath).absolutePath()).Decode(value,[](const QByteArray& bytes) {
            return NMSDK::TimeLearner::ParseStrictNativeJsonBytes(bytes,NativeJobMaximumBytes);
        },QFileInfo(path).absolutePath());
    };
    document=expand(document,path);
    if(document["kind"]==QJsonValue("timelearner_recorded_source_job")) {
        JobSourceRequire(context!=nullptr,"recording_source_context_capability_required");
        document=expand(DecodeRecordingSourceJob(document,path,*context),path);
        JobSourceRequire(document["kind"]!=QJsonValue("timelearner_recorded_source_job"),"recording_source_context_nested");
    }
    if(document["kind"]!=QJsonValue("timelearner_checked_file_source_job"))return document;
    JobSourceKeys(document,{"kind","schema_version","job","source","sha256"});
    JobSourceRequire(document["schema_version"]==QJsonValue(1) && document["job"].isObject() &&
        document["source"].isObject(),"job_source_transport_schema");
    const auto signature=document["sha256"];auto signedBody=document;signedBody.remove("sha256");
    JobSourceRequire(signature==QJsonValue(NmsdkTools::CanonicalModelDataSha256(signedBody)),"job_source_transport_digest");
    auto job=document["job"].toObject();const auto source=document["source"].toObject();
    JobSourceKeys(source,{"field","path","bytes","sha256","package_sha256"});
    const auto kind=job["kind"].toString();QString field;
    if(kind=="timelearner_native_diagnostic_evaluation_job")field="source_stopped";
    else if(kind=="timelearner_native_recognition_export_job")field="source_solo";
    else if(kind=="timelearner_native_evaluation_job")field="source_recognition";
    else if(kind=="timelearner_native_physical_model_export_job")field="source_state";
    else if(kind=="timelearner_native_physical_model_evaluation_job" ||
        kind=="timelearner_native_physical_model_conversion_job" ||
        kind=="timelearner_native_physical_threshold_candidate_job")field="source_model_data";
    else throw std::invalid_argument("job_source_unsupported_operation");
    JobSourceRequire(source["field"]==QJsonValue(field) && !job.contains(field),"job_source_projection_changed");
    const auto relative=source["path"].toString();const auto parts=relative.split('/');
    JobSourceRequire(source["path"].isString() && !relative.isEmpty() && !QDir::isAbsolutePath(relative) &&
        !relative.contains('\\') && !relative.contains(':') && !parts.contains("..") && !parts.contains(".") &&
        !parts.contains("") && QDir::cleanPath(relative)==relative,"job_source_path_escape");
    JobSourceRequire(source["bytes"].isDouble(),"job_source_declared_size");
    const auto declared=source["bytes"].toDouble();
    JobSourceRequire(std::isfinite(declared) && declared>=1 && declared<=double(NativeJobSourceMaximumBytes) &&
        std::floor(declared)==declared,"job_source_declared_size");
    const QRegularExpression shaPattern("^[0-9a-f]{64}$");
    JobSourceRequire(source["sha256"].isString() && source["package_sha256"].isString() &&
        shaPattern.match(source["sha256"].toString()).hasMatch() &&
        shaPattern.match(source["package_sha256"].toString()).hasMatch(),"job_source_digest_schema");
    const auto parent=QFileInfo(path).absolutePath();
    JobSourceRequire(!QFileInfo(path).isSymLink() && !QFileInfo(parent).isSymLink(),"job_source_symlink");
    QString actual=parent;
    for(const auto& part:parts){actual=QDir(actual).filePath(part);JobSourceRequire(!QFileInfo(actual).isSymLink(),"job_source_symlink");}
    QFile input(actual);JobSourceRequire(input.open(QIODevice::ReadOnly),"job_source_unreadable");
    JobSourceRequire(input.size()==qint64(declared),"job_source_size_changed");
    const auto raw=input.readAll();
    JobSourceRequire(raw.size()==qint64(declared) && input.atEnd(),"job_source_size_changed");
    const auto digest=QString::fromLatin1(QCryptographicHash::hash(raw,QCryptographicHash::Sha256).toHex());
    JobSourceRequire(source["sha256"]==QJsonValue(digest),"job_source_bytes_changed");
    const auto package=expand(NMSDK::TimeLearner::ParseStrictNativeJsonBytes(raw,std::size_t(declared)),actual);
    JobSourceRequire(package["sha256"]==source["package_sha256"],"job_source_package_changed");
    job[field]=package;
    const auto jobSignature=job["sha256"];auto jobBody=job;jobBody.remove("sha256");
    JobSourceRequire(jobSignature==QJsonValue(NmsdkTools::CanonicalModelDataSha256(jobBody)),"job_source_resolved_job_digest");
    return job;
}
}

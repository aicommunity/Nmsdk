#pragma once
#include "TimeLearner/ConfiguredNativeTraining.h"
#include "TimeLearner/ModelIdentity.h"
#include "TimeLearnerJobSource.h"
#include "../../../Rdk/Deploy/Include/rdk_cpp_init.h"
#include <QCryptographicHash>
#include <QDir>
#include <QFile>
#include <QFileInfo>
#include <QJsonArray>
#include <QJsonDocument>
#include <cmath>
#include <functional>
#include <set>
#include "../../../Rdk/Core/Utilities/Recording/RecordingSession.h"

namespace NmsdkWorker {
inline void Require(bool value,const char* why){if(!value)throw std::invalid_argument(why);}
inline QJsonObject Object(const QJsonValue& value)
{Require(value.isObject(),"job_object_required");return value.toObject();}
inline QJsonArray Array(const QJsonValue& value)
{Require(value.isArray(),"job_array_required");return value.toArray();}
inline std::string Text(const QJsonValue& value)
{Require(value.isString() && !value.toString().trimmed().isEmpty(),"job_text_required");return value.toString().toStdString();}
inline double Number(const QJsonValue& value)
{Require(value.isDouble() && std::isfinite(value.toDouble()),"job_finite_number_required");return value.toDouble();}
inline std::size_t Count(const QJsonValue& value,std::size_t minimum,std::size_t maximum)
{
    const double n=Number(value);
    Require(n>=double(minimum) && n<=double(maximum) && std::floor(n)==n,"job_count_out_of_range");return std::size_t(n);
}
inline QJsonObject Signed(QJsonObject value)
{value.remove("sha256");value["sha256"]=NmsdkTools::CanonicalModelDataSha256(value);return value;}
inline QJsonObject WriteBytes(const QString& directory,const QString& name,const QByteArray& bytes)
{
    QFile file(QDir(directory).filePath(name));
    Require(file.open(QIODevice::WriteOnly|QIODevice::NewOnly),"job_artifact_exists_or_unwritable");
    Require(file.write(bytes)==bytes.size() && file.flush(),"job_artifact_write_failed");file.close();
    return {{"path",name},{"bytes",double(bytes.size())},
        {"sha256",QString::fromLatin1(QCryptographicHash::hash(bytes,QCryptographicHash::Sha256).toHex())}};
}
inline QJsonObject Write(const QString& directory,const QString& name,const QJsonObject& value)
{return WriteBytes(directory,name,QJsonDocument(value).toJson());}
inline QJsonObject WriteStaged(const QString& directory,const QString& name,const QJsonObject& value)
{
    // Keep an interrupted write distinguishable from a complete artifact.
    // Both creation and rename reject existing names; rename stays on the
    // same filesystem. The final job marker is published separately.
    const auto pending=name+".pending";
    auto record=WriteBytes(directory,pending,QJsonDocument(value).toJson());
    QFile file(QDir(directory).filePath(pending));
    Require(file.rename(QDir(directory).filePath(name)),"job_staged_artifact_publish_failed");
    record["path"]=name;return record;
}
inline QJsonObject ReadDocument(const QString& path)
{return ReadNativeJobDocument(path);}
inline void Keys(const QJsonObject& object,const std::set<QString>& keys)
{Require(object.size()==int(keys.size()),"job_field_set_mismatch");for(const auto& key:keys)Require(object.contains(key),"job_missing_field");}
inline QJsonObject ReadRecordingDocument(const QString& path,
    std::optional<RDK::Recording::RecordingPolicy>& policy,QJsonObject& envelope)
{
    const auto document=ReadDocument(path);
    if(document["kind"]!=QJsonValue("timelearner_recorded_job"))return document;
    Keys(document,{"kind","schema_version","job","recording","sha256"});
    Require(document["schema_version"]==QJsonValue(1) && Signed(document)==document,"invalid_recording_envelope");
    const auto job=Object(document["job"]);
    Require(Signed(job)==job && job["kind"].toString().startsWith("timelearner_native_"),"invalid_recording_inner_job");
    policy=RDK::Recording::RecordingPolicy::Decode(Object(document["recording"]));
    Require(policy->diagnosticComponents.empty(),"addressed_component_recording_not_yet_supported");
    envelope=document;return job;
}
struct ModelScope {
    RDK::UEPtr<RDK::UEnvironment> environment;
    ~ModelScope(){if(auto net=RDK::dynamic_pointer_cast<RDK::UNet>(environment->GetModel()))net->BreakLinks();environment->DestroyModel();}
};
template<class Work> int WithFreshModel(unsigned frequency,Work work)
{
    auto storage=RDK::GetStorage();auto environment=RDK::GetEnvironment();
    Require(bool(storage) && bool(environment),"job_requires_initialized_native_core");
    Require(!environment->GetModel() || environment->GetModel()->GetNumComponents()==0,"job_refuses_existing_model");
    environment->DestroyModel();
    // A fresh job owns a fresh model-time origin. DestroyModel does not reset
    // Environment's clock; earlier jobs/tests must not shift its stimulus times.
    // Use the native lifecycle while there is no physical model to reset.
    environment->Reset();
    Require(environment->GetTime().GetDoubleTime()==0.,"job_clock_reset_failed");
    environment->SetUseIndTimeStepFlag(false);
    Require(environment->CreateModel("NModel"),"job_model_creation_failed");ModelScope scope{environment};
    auto model=environment->GetModel();model->SetGlobalTimeStep(frequency);
    return work(storage,environment,model);
}
template<class Owner,class Work> int WithFreshOwner(const std::string& ownerClass,unsigned frequency,
    const std::string& ownerName,Work work,
    std::function<void(RDK::UEPtr<RDK::UStorage>,RDK::UEPtr<RDK::UEnvironment>)> prepare={})
{
    return WithFreshModel(frequency,[&](auto storage,auto environment,auto model) {
    // Register immutable image dependencies before creating experiment instances.
    if(prepare)prepare(storage,environment);
    auto owner=RDK::dynamic_pointer_cast<Owner>(storage->TakeObject(ownerClass));
    Require(bool(owner),"job_owner_creation_failed");owner->Name=ownerName;
    RDK::UEPtr<RDK::UContainer> component=owner;
    Require(model->AddComponent(component)!=RDK::ForbiddenId,"job_owner_attachment_failed");
    owner->SetGlobalTimeStep(frequency);
    return work(storage,environment,model,owner);
    });
}
}

#pragma once
#include "TimeLearnerJobSupport.h"
#include "TimeLearnerRecording.h"
#include "TimeLearner/NativeCompositeTrainingEvidence.h"
#include "TimeLearner/CandidateWindowRecoveryLedger.h"
#include "TimeLearner/ConfiguredNativeTraining.h"
#include "TimeLearner/ModelIdentity.h"
#include "TimeLearner/ProbeEvidenceJson.h"
#include <utility>

namespace NmsdkWorker {
// Portable groups are written from the exact production package. The embedded
// primary remains mandatory; external files are an independently hash-bound
// mirror, not regenerated traces or a substitute for missing native closure.
class NativeCompositePublication {
public:
    const QJsonValue& Descriptor() const { return descriptor_; }
    std::size_t RecoveryDeliveries(const QJsonObject& package,const QJsonValue& descriptor) const {
        // Owning JSON values cannot be substituted by a rehashed package or
        // descriptor after the publication has validated their complete DATA.
        Require(package==package_ && descriptor==descriptor_,"recovery_execution_publication_changed");
        return recoveryDeliveries_;
    }
private:
    NativeCompositePublication(QJsonObject package,QJsonValue descriptor,std::size_t count)
        :package_(std::move(package)),descriptor_(std::move(descriptor)),recoveryDeliveries_(count){}
    friend NativeCompositePublication PublishCheckedNativeCompositeArchive(const QString&,const QJsonObject&,QJsonArray&,const std::shared_ptr<NativeJobRecording>&);
    QJsonObject package_;
    QJsonValue descriptor_;
    std::size_t recoveryDeliveries_=0;
};
inline NativeCompositePublication PublishCheckedNativeCompositeArchive(const QString& output,const QJsonObject& package,QJsonArray& artifacts,
    const std::shared_ptr<NativeJobRecording>& recording={}) {
    const auto schema=package.value("schema_version");
    if(schema==QJsonValue(8)) {
        // The actual restored model and its measured source are distinct.
        // Publish the unchanged historical archive, but bind the receipt to
        // the whole outer package, including its actual terminal model.
        auto body=package;body.remove("sha256");
        Require(package.value("sha256")==QJsonValue(NmsdkTools::CanonicalModelDataSha256(body)),
            "terminal_publication_package_digest");
        const auto history=Object(package.value("historical_state"));
        auto historicalBody=history;historicalBody.remove("sha256");
        Require(history.value("sha256")==QJsonValue(NmsdkTools::CanonicalModelDataSha256(historicalBody)),
            "terminal_publication_historical_digest");
        const auto historicalSchema=history.value("schema_version");
        Require(historicalSchema.isDouble() && historicalSchema.toDouble()>=1. && historicalSchema.toDouble()<=7. &&
            std::floor(historicalSchema.toDouble())==historicalSchema.toDouble(),"terminal_publication_recursive_history");
        for(const auto* key:{"kind","state_kind","implementation_id","controller_version","calculate_mode",
            "structure_build_mode","configuration","protocol","session_attempt","training_outcome","certificate"})
            Require(package.value(key)==history.value(key),"terminal_publication_historical_metadata");
        const auto published=PublishCheckedNativeCompositeArchive(output,history,artifacts,recording);
        const auto descriptor=published.Descriptor();
        const auto deliveries=published.RecoveryDeliveries(history,descriptor);
        return NativeCompositePublication(package,descriptor,deliveries);
    }
    if(schema!=QJsonValue(5) && schema!=QJsonValue(6) && schema!=QJsonValue(7)) {
        Require(schema==QJsonValue(1) || schema==QJsonValue(2) || schema==QJsonValue(3) || schema==QJsonValue(4),
            "unsupported_composite_publication_package_schema");return NativeCompositePublication(package,QJsonValue(QJsonValue::Null),0);
    }
    const auto archive=Object(package["measurement_archive"]);const auto decoded=NMSDK::TimeLearner::DecodeNativeCompositeTrainingArchive(archive);
    Require(archive.value("schema_version")==QJsonValue(schema==QJsonValue(5)?1:2) &&
        decoded.Protocol().schemaVersion==(schema==QJsonValue(5)?4u:5u) &&
        NMSDK::TimeLearner::EncodeVerificationProtocol(decoded.Protocol())==Object(package["protocol"]),"composite_publication_version_binding");
    auto body=package;body.remove("sha256");Require(package.value("sha256")==QJsonValue(NmsdkTools::CanonicalModelDataSha256(body)),
        "composite_publication_package_digest");
    std::size_t recoveryDeliveries=0;
    if(schema==QJsonValue(7)) {
        const auto ledger=Object(package["recovery_ledger"]);
        recoveryDeliveries=NMSDK::TimeLearner::DecodeCandidateWindowRecoveryLedger(ledger,decoded).size();
        Require(Object(Object(package["neuron"])["metadata"]).value("recovery_ledger_sha256")==ledger.value("sha256"),
            "recovery_publication_physical_archive_binding");
    }
    const auto blobs=Object(archive["primary_blobs"]);const auto records=Array(archive["records"]);
    if(!recording)Require(QDir().mkpath(QDir(output).filePath("composite-measurements")),"training_composite_directory_failed");
    for(int i=0;i<records.size();++i) {
        const auto record=Object(records[i]);
        const auto name=QString("composite-measurements/group-%1.json").arg(i+1,6,10,QLatin1Char('0'));
        artifacts.append(recording?recording->WriteMember(name,record):Write(output,name,record));
        for(const auto& value:Array(record["raw_trials"])) {
            const auto ref=Object(Object(value)["primary_ref"]);const auto path=QString::fromStdString(Text(ref["relative_path"]));
            const auto slash=path.lastIndexOf('/');Require(slash>0,"training_composite_primary_directory_failed");
            if(!recording)Require(QDir().mkpath(QDir(output).filePath(path.left(slash))),"training_composite_primary_directory_failed");
            const auto blob=Object(blobs[QString::fromStdString(Text(ref["sha256"]))]);
            const auto bytes=QByteArray::fromBase64(QString::fromStdString(Text(blob["base64"])).toLatin1());
            const auto actual=recording?recording->WriteMember(path,bytes):WriteBytes(output,path,bytes);
            Require(actual["bytes"]==ref["bytes"] && actual["sha256"]==ref["sha256"],"training_composite_primary_writeback_changed");
            artifacts.append(actual);
        }
    }
    const auto index=recording?recording->WriteMember("composite-measurements/index.json",archive):Write(output,"composite-measurements/index.json",archive);
    artifacts.append(index);return NativeCompositePublication(package,index,recoveryDeliveries);
}
inline QJsonValue PublishNativeCompositeArchive(const QString& output,const QJsonObject& package,QJsonArray& artifacts) {
    return PublishCheckedNativeCompositeArchive(output,package,artifacts).Descriptor();
}
inline QJsonObject WrapNativeCompositeExecution(bool composite,QJsonObject base,const QJsonObject& package,const QJsonValue& archive,
    const QJsonValue& actualModel,std::size_t rawTrials,std::size_t sampledFrames,bool preflight=false) {
    if(!composite)return Signed(base);
    // Preserve an owning value before insertion can shift a QJsonValueRef.
    const QJsonValue baseSchema=base.value("schema_version");
    base["base_schema_version"]=baseSchema;base["schema_version"]=3;
    base["measurement_method"]=NMSDK::TimeLearner::DeclaredWindowBasinResult::MethodId();base["measurement_archive"]=archive;
    base["model_semantic_hash"]=actualModel;base["source_origin"]=QJsonValue(QJsonValue::Null);
    QJsonValue attempt(QJsonValue::Null),history(QJsonValue::Null);
    if(!package.isEmpty()) {
        const auto source=Object(package["measurement_archive"]);base["source_origin"]=source["source_origin"];
        const auto counters=Object(source["counters"]);attempt=counters["attempt"];history=counters["archive"];
    } else if(preflight) {
        attempt=QJsonObject{{"logical_groups",0},{"native_probes",0},{"sampled_frames",0}};
        history=QJsonObject{{"groups",0},{"native_probes",0},{"sampled_frames",0},{"primary_bytes",0}};
    }
    base["composite_counters"]=QJsonObject{{"attempt",attempt},{"archive",history},
        {"execution",QJsonObject{{"native_trials",double(rawTrials)},{"sampled_frames",double(sampledFrames)}}}};
    return Signed(base);
}

// Explicit new wrapper. Old execution3 remains above with its original wire.
inline QJsonObject WrapNativeCandidateWindowFamilyExecution(QJsonObject base,const QJsonObject& package,const QJsonValue& archive,
    const QJsonValue& actualModel,std::size_t rawTrials,std::size_t sampledFrames,bool preflight,bool recovery,const NativeCompositePublication* publication=nullptr) {
    Require(rawTrials<=9007199254740991ULL && sampledFrames<=9007199254740991ULL,"candidate_window_execution_inexact_counter");
    Require(!preflight || package.isEmpty(),"candidate_window_preflight_has_package");
    const QJsonValue baseSchema=base.value("schema_version");
    Require(baseSchema==QJsonValue(1) || baseSchema==QJsonValue(2),"candidate_window_execution_base_version");
    base["base_schema_version"]=baseSchema;base["schema_version"]=recovery?5:4;
    base["measurement_method"]=NMSDK::TimeLearner::DeclaredWindowBasinResult::MethodId();base["measurement_archive"]=archive;
    base["model_semantic_hash"]=actualModel;base["source_origin"]=QJsonValue(QJsonValue::Null);
    QJsonValue attempt(QJsonValue::Null),history(QJsonValue::Null);
    if(!package.isEmpty()) {
        Require(package.value("schema_version")==QJsonValue(recovery?7:6) && actualModel==package.value("model_revision"),"candidate_window_execution_package_binding");
        Require(archive.isObject(),"candidate_window_execution_missing_archive_descriptor");
        const auto descriptor=Object(archive);Keys(descriptor,{"path","bytes","sha256"});
        const double indexBytes=Number(descriptor.value("bytes"));
        Require(descriptor.value("path")==QJsonValue("composite-measurements/index.json") && indexBytes>=1. && indexBytes<=9007199254740991. && std::floor(indexBytes)==indexBytes &&
            !Text(descriptor.value("sha256")).empty(),"candidate_window_execution_archive_descriptor");
        const auto source=Object(package["measurement_archive"]);
        Require(source.value("schema_version")==QJsonValue(2) && Object(source["protocol"]).value("schema_version")==QJsonValue(5),
            "candidate_window_execution_archive_binding");
        base["source_origin"]=source["source_origin"];const auto counters=Object(source["counters"]);attempt=counters["attempt"];history=counters["archive"];
    } else if(preflight) {
        Require(rawTrials==0 && sampledFrames==0 && archive.isNull(),"candidate_window_preflight_has_execution");
        attempt=QJsonObject{{"logical_groups",0},{"native_probes",0},{"sampled_frames",0}};
        history=QJsonObject{{"groups",0},{"native_probes",0},{"sampled_frames",0},{"primary_bytes",0}};
    } else Require(archive.isNull(),"candidate_window_execution_archive_without_package");
    base["composite_counters"]=QJsonObject{{"attempt",attempt},{"archive",history},
        {"execution",QJsonObject{{"native_trials",double(rawTrials)},{"sampled_frames",double(sampledFrames)}}}};
    if(recovery) {
        base["recovery_ledger_sha256"]=QJsonValue(QJsonValue::Null);
        base["recovery_delivery_count"]=QJsonValue(QJsonValue::Null);
        if(!package.isEmpty()) {
            const auto ledger=Object(package["recovery_ledger"]);
            const auto count=[&]() -> std::size_t {
                if(publication)return publication->RecoveryDeliveries(package,archive);
                // Independent callers retain the full DATA replay path.
                const auto decoded=NMSDK::TimeLearner::DecodeNativeCompositeTrainingArchive(Object(package["measurement_archive"]));
                return NMSDK::TimeLearner::DecodeCandidateWindowRecoveryLedger(ledger,decoded).size();
            }();
            Require(Object(Object(package["neuron"])["metadata"]).value("recovery_ledger_sha256")==ledger.value("sha256"),
                "recovery_execution_physical_archive_binding");
            base["recovery_ledger_sha256"]=ledger.value("sha256");base["recovery_delivery_count"]=double(count);
        }
    }
    return Signed(base);
}
inline QJsonObject WrapNativeCandidateWindowExecution(QJsonObject base,const QJsonObject& package,const QJsonValue& archive,
    const QJsonValue& actualModel,std::size_t rawTrials,std::size_t sampledFrames,bool preflight=false) {
    return WrapNativeCandidateWindowFamilyExecution(std::move(base),package,archive,actualModel,rawTrials,sampledFrames,preflight,false);
}
inline QJsonObject WrapNativeRecoveryCandidateWindowExecution(QJsonObject base,const QJsonObject& package,const QJsonValue& archive,
    const QJsonValue& actualModel,std::size_t rawTrials,std::size_t sampledFrames,bool preflight=false,const NativeCompositePublication* publication=nullptr) {
    return WrapNativeCandidateWindowFamilyExecution(std::move(base),package,archive,actualModel,rawTrials,sampledFrames,preflight,true,publication);
}
// Execution6 records actual final model and historical measurement accounting
// separately. Never manufacture an execution3/4/5 bound to a restored model.
inline QJsonObject WrapNativeTerminalExecution(const NMSDK::TimeLearner::ConfiguredNativeTraining& configuration,
    QJsonObject base,const QJsonObject& package,const QJsonValue& archive,const QJsonValue& actualModel,
    std::size_t rawTrials,std::size_t sampledFrames,bool preflight,const NativeCompositePublication* publication) {
    const auto configured=NMSDK::TimeLearner::EncodeConfiguredNativeTraining(configuration);
    Require(configured.value("schema_version")==QJsonValue(9),"terminal_execution_requires_configuration9");
    const QJsonValue baseSchema=base.value("schema_version");
    Require(baseSchema==QJsonValue(1),"terminal_execution_live_finalization_not_yet_supported");
    Require(rawTrials<=9007199254740991ULL && sampledFrames<=9007199254740991ULL,
        "terminal_execution_inexact_counter");
    Require(actualModel==base.value("model_revision"),"terminal_execution_actual_model_binding");
    base["base_schema_version"]=baseSchema;base["schema_version"]=6;
    base["model_semantic_hash"]=actualModel;base["terminal_selection"]=configured.value("terminal_selection");
    base["terminal_boundary"]=QJsonValue(QJsonValue::Null);base["source_measurements"]=QJsonValue(QJsonValue::Null);
    base["native_execution_counts"]=QJsonObject{{"native_trials",double(rawTrials)},{"sampled_frames",double(sampledFrames)}};
    if(package.isEmpty()) {
        Require(archive.isNull(),"terminal_execution_archive_without_package");
        Require(!preflight || (rawTrials==0 && sampledFrames==0),"terminal_preflight_has_execution");
        return Signed(base);
    }
    Require(!preflight && package.value("schema_version")==QJsonValue(8) &&
        package.value("model_revision")==actualModel && package.value("terminal_policy")==configured.value("terminal_selection"),
        "terminal_execution_package_or_policy_binding");
    Require(publication!=nullptr,"terminal_execution_requires_checked_publication");
    const auto deliveries=publication->RecoveryDeliveries(package,archive);
    const auto history=Object(package.value("historical_state"));const auto sourceSchema=history.value("schema_version");
    const auto event=package.value("terminal_event");
    base["terminal_boundary"]=QJsonObject{{"package_sha256",package.value("sha256")},
        {"actual_model_revision",package.value("model_revision")},{"actual_model_epoch",package.value("model_epoch")},
        {"historical_package_sha256",history.value("sha256")},{"historical_model_revision",history.value("model_revision")},
        {"historical_model_epoch",history.value("model_epoch")},
        {"terminal_event_sha256",event.isNull()?QJsonValue(QJsonValue::Null):Object(event).value("sha256")},
        {"terminal_journal_sha256",NmsdkTools::CanonicalModelDataSha256(QJsonObject{{"entries",Array(package.value("terminal_journal"))}})}};
    QJsonObject measurements{{"protocol_schema_version",Object(history.value("protocol")).value("schema_version")},
        {"measurement_method",QJsonValue(QJsonValue::Null)},{"measurement_archive",archive},
        {"source_origin",QJsonValue(QJsonValue::Null)},{"attempt_counters",QJsonValue(QJsonValue::Null)},
        {"archive_counters",QJsonValue(QJsonValue::Null)},{"recovery_ledger_sha256",QJsonValue(QJsonValue::Null)},
        {"recovery_delivery_count",QJsonValue(QJsonValue::Null)}};
    if(sourceSchema==QJsonValue(5) || sourceSchema==QJsonValue(6) || sourceSchema==QJsonValue(7)) {
        Require(archive.isObject(),"terminal_execution_source_archive_missing");
        const auto source=Object(history.value("measurement_archive"));const auto counters=Object(source.value("counters"));
        measurements["measurement_method"]=NMSDK::TimeLearner::DeclaredWindowBasinResult::MethodId();
        measurements["source_origin"]=source.value("source_origin");measurements["attempt_counters"]=counters.value("attempt");
        measurements["archive_counters"]=counters.value("archive");
        if(sourceSchema==QJsonValue(7)) {
            measurements["recovery_ledger_sha256"]=Object(history.value("recovery_ledger")).value("sha256");
            measurements["recovery_delivery_count"]=double(deliveries);
        } else Require(deliveries==0,"terminal_execution_unexpected_recovery_deliveries");
    } else Require(archive.isNull() && deliveries==0,"terminal_plain_execution_has_composite_archive");
    base["source_measurements"]=measurements;return Signed(base);
}
inline QJsonObject WrapConfiguredNativeExecution(const NMSDK::TimeLearner::ConfiguredNativeTraining& configuration,QJsonObject base,
    const QJsonObject& package,const QJsonValue& archive,const QJsonValue& actualModel,std::size_t rawTrials,std::size_t sampledFrames,bool preflight=false,const NativeCompositePublication* publication=nullptr) {
    const auto schema=NMSDK::TimeLearner::EncodeConfiguredNativeTraining(configuration).value("schema_version");
    if(schema==QJsonValue(9))return WrapNativeTerminalExecution(configuration,std::move(base),package,archive,actualModel,rawTrials,sampledFrames,preflight,publication);
    if(schema==QJsonValue(8))return WrapNativeRecoveryCandidateWindowExecution(std::move(base),package,archive,actualModel,rawTrials,sampledFrames,preflight,publication);
    if(schema==QJsonValue(7))return WrapNativeCandidateWindowExecution(std::move(base),package,archive,actualModel,rawTrials,sampledFrames,preflight);
    if(schema==QJsonValue(6))return WrapNativeCompositeExecution(true,std::move(base),package,archive,actualModel,rawTrials,sampledFrames,preflight);
    Require(schema==QJsonValue(1) || schema==QJsonValue(2) || schema==QJsonValue(3) || schema==QJsonValue(4) || schema==QJsonValue(5),
        "unknown_native_execution_configuration_version");
    return WrapNativeCompositeExecution(false,std::move(base),package,archive,actualModel,rawTrials,sampledFrames,preflight);
}

}

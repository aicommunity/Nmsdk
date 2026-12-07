#pragma once
#include "TimeLearnerJobSupport.h"
#include "../../../Rdk/Core/Utilities/Recording/FileRecording.h"

namespace NmsdkWorker {
class NativeJobRecording {
    QString directory;
    RDK::Recording::FileRecording file;
    bool closed=false;
public:
    NativeJobRecording(const QString& directory,const QJsonObject& envelope,
                       RDK::Recording::RecordingPolicy policy)
        :directory(directory),file(QDir(directory).filePath("recording.nmrec"),
                                   QJsonObject{{"job_sha256",envelope["job"].toObject()["sha256"]},
                                               {"envelope_sha256",envelope["sha256"]}},std::move(policy)) {}
    RDK::Recording::RecordingSession& Session(){return file.Session();}
    void Check() {
        Require(!Session().Status().invalid,Session().Status().reason.c_str());
    }
    QJsonArray Close(const QString& execution) {
        Require(!closed,"recording_already_closed");Check();file.Close({{"execution",execution}});closed=true;
        QJsonArray records;
        for(const auto& name:{QString("recording.nmrec"),QString("recording.nmrec.index")}) {
            QFile source(QDir(directory).filePath(name));Require(source.open(QIODevice::ReadOnly),"recording_readback_failed");
            const auto bytes=source.size();QCryptographicHash hash(QCryptographicHash::Sha256);
            Require(hash.addData(&source),"recording_readback_failed");
            records.append(QJsonObject{{"path",name},{"bytes",double(bytes)},{"sha256",QString::fromLatin1(hash.result().toHex())}});
        }
        const auto& s=Session().Status();
        records.append(Write(directory,"recording-status.json",QJsonObject{{"kind","nmsdk_recording_status"},{"schema_version",1},
            {"closed",s.closed},{"invalid",s.invalid},{"samples",double(s.samples)},{"observations",double(s.observations)},
            {"scientific_verdict",QJsonValue(QJsonValue::Null)}}));
        return records;
    }
};
inline std::shared_ptr<NativeJobRecording> BeginJobRecording(const QString& directory,
    const std::optional<RDK::Recording::RecordingPolicy>& policy,const QJsonObject& envelope,QJsonArray& artifacts)
{
    if(!policy)return {};
    artifacts.append(Write(directory,"recording-envelope.json",envelope));
    return std::make_shared<NativeJobRecording>(directory,envelope,*policy);
}
}

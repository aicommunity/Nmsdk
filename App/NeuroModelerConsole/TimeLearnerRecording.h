#pragma once
#include "TimeLearnerJobSupport.h"
#include "TimeLearnerComponentDiagnostics.h"
#include "../../Rdk/Core/Utilities/Recording/FileRecording.h"
#include <algorithm>
#include <set>
#include <QTemporaryFile>

namespace NmsdkWorker {
class RecordingArrayInput: public std::streambuf {
public:
    explicit RecordingArrayInput(const QByteArray& bytes) {
        auto* begin=const_cast<char*>(bytes.constData());setg(begin,begin,begin+bytes.size());
    }
};
class NativeJobRecording {
    QString directory;
    RDK::Recording::RecordingPolicy effectivePolicy;
    RDK::Recording::FileRecording file;
    std::unique_ptr<RDK::Recording::AddressedDiagnostics> diagnostics;
    bool closed=false;
    bool failureReported=false;
    QJsonValue jobSha,envelopeSha;
    std::map<QByteArray,std::pair<QByteArray,std::uint64_t>> schemas;
    std::vector<RDK::Recording::IRecordingSessionClient*> clients;
    std::unique_ptr<RDK::Recording::DiskPathSet> objectNames;
    std::unique_ptr<QTemporaryFile> objectPositions,objectRecords;
    std::uint64_t objectCount=0,controllerStream=0;
    QJsonObject WriteModelObject(const QString& name,const QByteArray& bytes) {
        if(!objectNames) {
            objectNames=std::make_unique<RDK::Recording::DiskPathSet>(directory);
            objectPositions=std::make_unique<QTemporaryFile>(QDir(directory).filePath(".nmrec-model-positions-XXXXXX"));
            objectRecords=std::make_unique<QTemporaryFile>(QDir(directory).filePath(".nmrec-model-records-XXXXXX"));
            Require(objectPositions->open() && objectRecords->open(),"model_object_index_open");
        }
        const auto sha=QCryptographicHash::hash(bytes,QCryptographicHash::Sha256);
        const auto ordinal=objectNames->Intern(name);QByteArray entry;
        const auto put=[&](std::uint64_t n){for(int i=0;i<8;++i)entry.append(char((n>>(8*i))&255));};
        if(ordinal>objectCount) {
            Require(ordinal==objectCount+1,"model_object_index_order");
            RecordingArrayInput buffer(bytes);std::istream input(&buffer);
            const auto position=Session().AppendArtifact(name,input,std::uint64_t(bytes.size()),QString::fromLatin1(sha.toHex()),"model_object");Check();
            put(position.offset);put(position.sequence);put(position.rawBytes);put(Session().Status().artifacts);put(std::uint64_t(bytes.size()));entry+=sha;
            Require(objectPositions->write(entry)==72,"model_object_index_write");
            const auto record=QJsonDocument(QJsonObject{{"path",name},{"bytes",double(bytes.size())},{"sha256",QString::fromLatin1(sha.toHex())}}).toJson(QJsonDocument::Compact)+'\n';
            Require(objectRecords->write(record)==record.size(),"model_object_index_write");++objectCount;
        } else {
            Require(objectPositions->seek(qint64(ordinal-1)*72),"model_object_index_seek");entry=objectPositions->read(72);
            Require(entry.size()==72 && entry.mid(40)==sha,"model_object_stored_representation_changed");
            Require(objectPositions->seek(qint64(objectCount)*72),"model_object_index_seek");
        }
        const auto get=[&](int at){std::uint64_t n=0;for(int i=0;i<8;++i)n|=std::uint64_t(static_cast<unsigned char>(entry[at+i]))<<(i*8);return n;};
        Require(get(32)==std::uint64_t(bytes.size()),"model_object_stored_representation_changed");
        return {{"kind","nmsdk_artifact_ref"},{"schema_version",1},{"storage","nmrec-member"},{"container","recording.nmrec"},
            {"path",name},{"bytes",double(bytes.size())},{"sha256",QString::fromLatin1(sha.toHex())},{"source_status","model_object"},
            {"offset",double(get(0))},{"sequence",double(get(8))},{"preceding_raw_bytes",double(get(16))},{"member",double(get(24))}};
    }
public:
    NativeJobRecording(const QString& directory,const QJsonObject& envelope,
                       RDK::Recording::RecordingPolicy policy)
        :directory(directory),effectivePolicy(std::move(policy)),file(QDir(directory).filePath("recording.nmrec"),
                                   QJsonObject{{"job_sha256",envelope["job"].toObject()["sha256"]},
                                               {"envelope_sha256",envelope["sha256"]}},effectivePolicy),
         jobSha(envelope["job"].toObject()["sha256"]),envelopeSha(envelope["sha256"]) {}
    // Called only at recording/native-service boundaries. IO failure is held
    // separately until the outer job checks it after its current native tick.
    template<class Work> void Boundary(Work&& work) noexcept {
        if(Session().Status().invalid)return;
        try {work();}
        catch(const std::exception& error){Session().Invalidate(error.what());}
        catch(...){Session().Invalidate("recording_unknown_exception");}
    }
    RDK::Recording::RecordingSession& Session(){return file.Session();}
    void AttachDiagnosticGraph(const RDK::UEPtr<RDK::UContainer>& root) {
        if(effectivePolicy.diagnosticComponents.empty())return;
        Require(!diagnostics,"diagnostic_graph_already_attached");
        diagnostics=std::make_unique<RDK::Recording::AddressedDiagnostics>(Session(),effectivePolicy,
            [root,paths=effectivePolicy.diagnosticComponents,budget=std::min<std::size_t>(128*1024,effectivePolicy.bufferBytes/8)]{
                return ResolveDiagnosticSources(root,paths,budget);});
    }
    void DetachDiagnosticGraph() noexcept {if(diagnostics)Boundary([&]{diagnostics->Finish();});diagnostics.reset();}
    void DiagnosticBegin(const QJsonObject& identity,const QString& revision) {if(diagnostics)diagnostics->Begin(identity,revision);}
    void DiagnosticSample(double timestamp) {if(diagnostics)diagnostics->Sample(timestamp);}
    void DiagnosticEnd(bool complete,bool valid,const QString& reason) {if(diagnostics)diagnostics->End(complete,valid,reason);}
    void AttachClient(RDK::Recording::IRecordingSessionClient& client,const std::shared_ptr<NativeJobRecording>& owner) {
        Require(owner.get()==this,"recording_client_owner_mismatch");
        Boundary([&] {
            Require(!closed && clients.size()<4096 && std::find(clients.begin(),clients.end(),&client)==clients.end(),
                    "recording_client_duplicate_or_budget");
            client.SetRecordingSession(std::shared_ptr<RDK::Recording::RecordingSession>(owner,&Session()));
            clients.push_back(&client);
        });Check();
    }
    void DetachClient(RDK::Recording::IRecordingSessionClient& client) noexcept {
        const auto found=std::find(clients.begin(),clients.end(),&client);
        if(found!=clients.end())clients.erase(found);
        client.DetachRecordingSession();
    }
    QJsonObject WriteMemberStream(const QString& name,std::istream& source,std::uint64_t bytes,
        const QString& sha,const QString& sourceStatus="stored") {
        Boundary([&] {
            Require(!closed,"recording_already_closed");Session().AppendArtifact(name,source,bytes,sha,sourceStatus);
        });Check();
        return {{"path",name},{"bytes",double(bytes)},{"sha256",sha}};
    }
    QJsonObject WriteMember(const QString& name,const QByteArray& bytes,const QString& sourceStatus="stored") {
        const auto sha=QString::fromLatin1(QCryptographicHash::hash(bytes,QCryptographicHash::Sha256).toHex());
        RecordingArrayInput buffer(bytes);std::istream source(&buffer);
        return WriteMemberStream(name,source,std::uint64_t(bytes.size()),sha,sourceStatus);
    }
    QJsonObject WriteMember(const QString& name,const QJsonObject& value,const QString& sourceStatus="stored") {
        return WriteMember(name,QJsonDocument(value).toJson(),sourceStatus);
    }
    QJsonObject WriteModel(const QString& name,const QJsonObject& model,bool staged=false) {
        QJsonObject record;
        Boundary([&] {
            Require(!closed,"recording_already_closed");
            const auto transport=RDK::Recording::ModelObjectStore(directory,[&](const QString& name,const QByteArray& bytes){
                return WriteModelObject(name,bytes);
            }).Encode(model);
            record=staged?WriteStaged(directory,name,transport):Write(directory,name,transport);
        });Check();return record;
    }
    void ControllerEvent(double timestamp,const QJsonObject& state) {
        Boundary([&] {
            if(!controllerStream) {
                RDK::Recording::TraceSchema schema;schema.type=RDK::Recording::ValueType::Int32;
                schema.channels.append(QJsonObject{{"name","controller_state"},{"units","enum"},
                    {"source","native_training_service.tick_boundary"}});
                controllerStream=Session().RegisterStream(schema);
                Session().BeginTrial(controllerStream,{{"kind","controller_run"},{"job_sha256",jobSha}});
            }
            Session().AppendEventAt(controllerStream,timestamp,state);
        });Check();
    }
    void Flush(){Check();Boundary([&]{file.Flush();});Check();}
    QString Path() const {return QDir(directory).filePath("recording.nmrec");}
    std::uint64_t RegisterSharedStream(const RDK::Recording::TraceSchema& schema) {
        const auto bytes=QJsonDocument(schema.Encode()).toJson(QJsonDocument::Compact);
        const auto hash=QCryptographicHash::hash(bytes,QCryptographicHash::Sha256);
        const auto found=schemas.find(hash);
        if(found!=schemas.end()){Require(found->second.first==bytes,"recording_schema_hash_collision");return found->second.second;}
        const auto stream=Session().RegisterStream(schema);Check();schemas.emplace(hash,std::make_pair(bytes,stream));return stream;
    }
    void Check() {
        if(!Session().Status().invalid)return;
        const auto reason=Session().Status().reason;
        if(!failureReported) {
            failureReported=true;
            try {Write(directory,"recording-failure.json",Signed({{"kind","nmsdk_recording_failure"},{"schema_version",1},
                {"recording_invalid",true},{"reason",QString::fromStdString(reason)},
                {"job_sha256",jobSha},{"envelope_sha256",envelopeSha},
                {"physical_result",QJsonValue(QJsonValue::Null)},{"scientific_verdict",QJsonValue(QJsonValue::Null)}}));}
            catch(...){} // A full/failed destination may also reject the diagnostic.
        }
        throw std::runtime_error("recording_invalid:"+reason);
    }
    QJsonArray Close(const QString& execution) {
        Require(!closed,"recording_already_closed");Check();
        if(diagnostics)diagnostics->Finish();Check();
        if(controllerStream)Boundary([&]{Session().EndObservation(controllerStream,{
            {"complete",execution=="completed"},{"valid",true},{"reason",execution}});});Check();
        for(auto* client:clients)Boundary([&]{client->FinishRecording();});Check();
        Boundary([&]{file.Close({{"execution",execution}});closed=true;});Check();
        QJsonArray records;
        Boundary([&] {
        if(objectRecords) {
            Require(objectRecords->flush() && objectRecords->seek(0),"model_object_index_flush");
            for(std::uint64_t i=0;i<objectCount;++i) {
                const auto row=objectRecords->readLine(4096);
                Require(row.endsWith('\n'),"model_object_index_read");
                const auto value=QJsonDocument::fromJson(row);Require(value.isObject(),"model_object_index_read");records.append(value.object());
            }
            Require(objectRecords->atEnd(),"model_object_index_extra");
            objectRecords.reset();objectPositions.reset();objectNames.reset();
        }
        for(const auto& name:QDir(QDir(directory).filePath("model-objects")).entryList(QDir::Files,QDir::Name)) {
            QFile object(QDir(directory).filePath("model-objects/"+name));
            Require(object.open(QIODevice::ReadOnly),"model_object_readback_failed");QCryptographicHash hash(QCryptographicHash::Sha256);
            Require(hash.addData(&object),"model_object_readback_failed");
            records.append(QJsonObject{{"path","model-objects/"+name},{"bytes",double(object.size())},
                {"sha256",QString::fromLatin1(hash.result().toHex())}});
        }
        for(const auto& name:{QString("recording.nmrec"),QString("recording.nmrec.index")}) {
            QFile source(QDir(directory).filePath(name));Require(source.open(QIODevice::ReadOnly),"recording_readback_failed");
            const auto bytes=source.size();QCryptographicHash hash(QCryptographicHash::Sha256);
            Require(hash.addData(&source),"recording_readback_failed");
            records.append(QJsonObject{{"path",name},{"bytes",double(bytes)},{"sha256",QString::fromLatin1(hash.result().toHex())}});
        }
        const auto& s=Session().Status();
        if(diagnostics)records.append(Write(directory,"recording-diagnostics.json",diagnostics->Status()));
        QJsonObject status{{"kind","nmsdk_recording_status"},{"schema_version",1},
            {"closed",s.closed},{"invalid",s.invalid},{"samples",double(s.samples)},{"observations",double(s.observations)},
            {"scientific_verdict",QJsonValue(QJsonValue::Null)}};
        if(s.artifacts)status["artifacts"]=double(s.artifacts);
        records.append(Write(directory,"recording-status.json",status));
        });Check();
        return records;
    }
};

// The binding retains the actual clients while callbacks may use them. Its
// destructor always breaks session aliases, including an aborted native job.
class RecordingGraphBinding {
    std::shared_ptr<NativeJobRecording> owner;
    std::vector<RDK::UEPtr<RDK::UContainer>> clients;
    std::vector<RDK::Recording::IRecordingSessionClient*> attached;
public:
    RecordingGraphBinding(const RDK::UEPtr<RDK::UContainer>& root,std::shared_ptr<NativeJobRecording> recording)
        :owner(std::move(recording)) {
        if(!owner)return;
        owner->Boundary([&] {
            std::set<RDK::UContainer*> seen;
            const auto collect=[&](auto&& self,const RDK::UEPtr<RDK::UContainer>& node)->void {
                Require(bool(node),"recording_client_graph_null_node");
                if(!seen.insert(node.Get()).second)return;
                Require(seen.size()<=65536,"recording_client_graph_budget");
                if(auto* client=dynamic_cast<RDK::Recording::IRecordingSessionClient*>(node.Get()))if(client->RecordingRequested()) {
                    Require(clients.size()<4096,"recording_client_budget");client->ValidateRawRecording();clients.push_back(node);
                }
                std::vector<std::string> names;node->GetComponentsList(names);
                for(const auto& name:names)self(self,node->GetComponent(name,true));
            };
            collect(collect,root);
        });owner->Check();
        // A constructor failure must detach all earlier clients too.
        try {
            attached.reserve(clients.size());
            for(const auto& node:clients) {
                auto* client=dynamic_cast<RDK::Recording::IRecordingSessionClient*>(node.Get());
                attached.push_back(client);owner->AttachClient(*client,owner);
            }
            owner->AttachDiagnosticGraph(root);
        }catch(...) {for(auto* client:attached)owner->DetachClient(*client);owner->DetachDiagnosticGraph();throw;}
    }
    ~RecordingGraphBinding(){if(owner){owner->DetachDiagnosticGraph();for(auto* client:attached)owner->DetachClient(*client);}}
    RecordingGraphBinding(const RecordingGraphBinding&)=delete;
    RecordingGraphBinding& operator=(const RecordingGraphBinding&)=delete;
};
inline std::shared_ptr<NativeJobRecording> BeginJobRecording(const QString& directory,
    const std::optional<RDK::Recording::RecordingPolicy>& policy,const QJsonObject& envelope,QJsonArray& artifacts,
    const QJsonObject& job)
{
    if(!policy || policy->legacy) {
        artifacts.append(Write(directory,"job.json",job));
        if(policy)artifacts.append(Write(directory,"recording-envelope.json",envelope));
        return {};
    }
    auto recording=std::make_shared<NativeJobRecording>(directory,envelope,*policy);
    // These documents retain their complete signed semantic content. Their model
    // fields use the same exact-byte object store as the physical snapshots.
    artifacts.append(recording->WriteModel("job.json",job));
    artifacts.append(recording->WriteModel("recording-envelope.json",envelope));
    return recording;
}
}

#pragma once
#include "TimeLearnerJobSupport.h"
#include "TimeLearnerRecording.h"
#include "TimeLearnerLTRecording.h"
#include "TimeLearner/ProbeEvidenceJson.h"
#include <iomanip>
#include <locale>
#include <sstream>
#include <cstring>
#include <QTemporaryFile>

namespace NmsdkWorker {
// Side-channel validation for explicitly recorded attempts, before either
// numeric writer. Bounded by the declared physical channel count, no file IO.
class ProbeSampleDigest {
    std::size_t channels;
    QCryptographicHash digest{QCryptographicHash::Sha256};
    QByteArray row;
public:
    explicit ProbeSampleDigest(std::size_t channels):channels(channels) {
        Require(channels<=10000,"probe_capture_channel_budget");row.reserve(int(8*(channels+3)));
    }
    void Add(std::uint64_t trial,const NMSDK::TimeLearner::NativeProbeSample& sample) {
        Require(sample.potentials.size()==channels,"probe_capture_channel_shape");row.resize(0);
        const auto put=[&](std::uint64_t value){for(int i=0;i<8;++i)row.append(char((value>>(8*i))&255));};
        const auto number=[&](double value){std::uint64_t bits;std::memcpy(&bits,&value,8);put(bits);};
        put(trial);number(sample.time);number(sample.stimulus);
        for(double value:sample.potentials)number(value);digest.addData(row);
    }
    QByteArray Result() const {return digest.result();}
};
// Streams every native sample; only one row is formatted in memory at a time.
// No trace is treated as complete merely because its file was closed.
class EvidenceWriter {
    QString directory;
    std::size_t channels,count=0,sampledFrames=0;
    QFile csv;
    bool pending=false;
    std::shared_ptr<NativeJobRecording> recording;
    LTRecordingSink ltReadout;
    std::uint64_t stream=0;
    std::vector<std::pair<QString,QString>> files;
    std::unique_ptr<QTemporaryFile> observations;
    std::unique_ptr<ProbeSampleDigest> rawDigest;
    void RawSample(const NMSDK::TimeLearner::NativeProbeSample& sample) {
        if(rawDigest)rawDigest->Add(count,sample);
    }
    void CaptureRecord(const QString& prefix,QJsonArray& records) {
        if(rawDigest)records.append(Write(directory,prefix+"capture.json",Signed({
            {"kind","nmsdk_probe_capture_digest"},{"schema_version",1},
            {"encoding","trial-u64-time-stimulus-soma-binary64-le-v1"},
            {"soma_channels",double(channels)},{"samples",double(sampledFrames)},{"trials",double(count)},
            {"captured_before_text_export",true},{"sha256_samples",QString::fromLatin1(rawDigest->Result().toHex())}})));
    }
    void Spool(const QByteArray& bytes) {
        QByteArray size;for(int i=0;i<8;++i)size.append(char((std::uint64_t(bytes.size())>>(i*8))&255));
        Require(observations->write(size)==8 && observations->write(bytes)==bytes.size(),"recording_observation_spool_write");
    }
    QByteArray Unspool() {
        const auto header=observations->read(8);Require(header.size()==8,"recording_observation_spool_header");
        std::uint64_t size=0;for(int i=0;i<8;++i)size|=std::uint64_t(static_cast<unsigned char>(header[i]))<<(8*i);
        Require(size<=RDK::Recording::MaximumChunkBytes,"recording_observation_spool_bound");
        const auto bytes=observations->read(qint64(size));Require(std::uint64_t(bytes.size())==size,"recording_observation_spool_truncated");
        return bytes;
    }
    void Open()
    {
        Require(!pending,"training_trace_already_open");pending=true;++count;
        if(recording)return;
        const QString stem="raw-trial-"+QString::number(qulonglong(count));csv.setFileName(QDir(directory).filePath(stem+".csv"));
        Require(csv.open(QIODevice::WriteOnly|QIODevice::NewOnly),"training_trace_open_failed");
        QByteArray header="time,stimulus";for(std::size_t i=0;i<channels;++i)header+=",soma"+QByteArray::number(qulonglong(i));header+='\n';
        Require(csv.write(header)==header.size(),"training_trace_write_failed");
    }
public:
    EvidenceWriter(QString directory,std::size_t channels,std::shared_ptr<NativeJobRecording> recording={},LTRecordingSource readout={},bool captureRawDigest=false)
        :directory(std::move(directory)),channels(channels),recording(std::move(recording)),ltReadout(this->recording,std::move(readout)) {
        if(captureRawDigest) {
            rawDigest=std::make_unique<ProbeSampleDigest>(channels);
        }
        if(this->recording) {
            observations=std::make_unique<QTemporaryFile>(QDir(this->directory).filePath(".nmrec-observations-XXXXXX"));
            observations->setAutoRemove(false);Require(observations->open(),"recording_observation_spool_open");
            RDK::Recording::TraceSchema schema;
            schema.channels.append(QJsonObject{{"name","stimulus"},{"units","model_units_SI_unverified"},{"source","native_generator.Output"}});
            for(std::size_t i=0;i<channels;++i)schema.channels.append(QJsonObject{{"name","soma"+QString::number(qulonglong(i))},
                {"units","model_units_SI_unverified"},{"source","native_soma.SumPotential"}});
            stream=this->recording->RegisterSharedStream(schema);this->recording->Check();
        }
    }
    void Prepared(const NMSDK::TimeLearner::PreparedVerificationProbe& prepared,const NMSDK::TimeLearner::ProbeSpec& spec) {
        Open();if(recording){
            ltReadout.Begin({{"physical_trial_id",QString::fromStdString(spec.trialId)},
                {"model_revision_sha256",QString::fromStdString(spec.modelRevision)}});
            recording->Session().BeginTrialWithRevision(stream,{{"trial_id",QString::fromStdString(spec.trialId)},
                {"spec",NMSDK::TimeLearner::EncodeNativeProbeSpecification(spec)},
                {"preparation",NMSDK::TimeLearner::EncodeNativeProbePreparation(prepared)}},QString::fromStdString(spec.modelRevision));
            recording->Check();
            recording->DiagnosticBegin({{"physical_trial_id",QString::fromStdString(spec.trialId)}},QString::fromStdString(spec.modelRevision));
        }
    }
    void Sample(const NMSDK::TimeLearner::NativeProbeSample& sample)
    {
        Require(pending && sample.potentials.size()==channels,"training_trace_shape_or_order_changed");
        RawSample(sample);
        if(recording) {
            recording->Session().AppendDoubleSource(stream,sample.time,channels+1,
                [&](std::size_t i){return i?sample.potentials[i-1]:sample.stimulus;});
            ltReadout.Sample(sample.time);
            recording->DiagnosticSample(sample.time);
            for(const auto& event:sample.newStimuli)recording->Session().AppendEventAt(stream,event.time,
                {{"kind","input"},{"id",QString::fromStdString(event.id)},{"time",event.time}});
            recording->Check();++sampledFrames;return;
        }
        std::ostringstream row;row.imbue(std::locale::classic());row<<std::setprecision(17)<<sample.time<<','<<sample.stimulus;
        for(double value:sample.potentials)row<<','<<value;row<<'\n';const auto bytes=QByteArray::fromStdString(row.str());
        Require(csv.write(bytes)==bytes.size(),"training_trace_write_failed");++sampledFrames;
    }
    std::size_t NativeTrials() const {return count;}
    const std::shared_ptr<NativeJobRecording>& Recording() const {return recording;}
    std::size_t SampledFrames() const {return sampledFrames;}
    void Observation(const NMSDK::TimeLearner::NativeProbeResult& result)
    {
        if(recording) {
            const auto packet=NMSDK::TimeLearner::EncodeNativeProbeEvidence(result);
            const auto observation=packet["observation"].toObject();
            recording->DiagnosticEnd(observation["complete"].toBool(),observation["valid"].toBool(),packet["native_status"].toString());
            ltReadout.End(observation["complete"].toBool(),observation["valid"].toBool(),packet["native_status"].toString());
            if(!pending){Open();recording->Session().BeginTrial(stream,{{"unarmed",true},
                {"trial_id",packet["requested_specification"].toObject()["trial_id"]}});}
            recording->Session().EndObservation(stream,{{"complete",observation["complete"].toBool()},
                {"valid",observation["valid"].toBool()},{"reason",packet["native_status"]},{"packet",packet}});
            recording->Check();
            const QJsonObject reference{{"kind","nmsdk_trace_reference"},{"schema_version",1},
                {"container","recording.nmrec"},{"stream",double(stream)},
                {"packet_trial_id",packet["observation"].isObject()?observation["specification"].toObject()["trial_id"]:
                    packet["requested_specification"].toObject()["trial_id"]}};
            Spool(packet["native_status"].toString().toUtf8());
            Spool(QJsonDocument(packet).toJson());Spool(QJsonDocument(reference).toJson());pending=false;return;
        }
        if(!pending)Open(); // An unarmed cancellation still has a declared empty CSV.
        Require(csv.flush(),"training_trace_flush_failed");csv.close();
        const QString stem="raw-trial-"+QString::number(qulonglong(count));
        Write(directory,stem+".json",NMSDK::TimeLearner::EncodeNativeProbeEvidence(result));
        files.emplace_back(stem+".json",stem+".csv");pending=false;
    }
    QJsonArray Finalize(bool stopped)
    {return FinalizeWithPrefix(stopped?"train_stopped_trial_":"train_state_trial_");}
    QJsonArray FinalizeWithPrefix(const QString& prefix)
    {
        Require(!pending,"training_observation_not_closed");QJsonArray records;std::size_t index=0;
        if(recording) {
            Require(observations->flush() && observations->seek(0),"recording_observation_spool_flush");
            for(std::size_t i=0;i<count;++i) {
                const auto status=Unspool();const auto sourceStatus=QString::fromUtf8(status);
                Require(!status.isEmpty() && status.size()<=4096 && sourceStatus.toUtf8()==status,"recording_observation_spool_status");
                const QString stem=prefix+QString::number(qulonglong(i+1));
                const auto packet=Unspool();records.append(recording->WriteMember(stem+".json",packet,sourceStatus));
                const auto reference=Unspool();records.append(recording->WriteMember(stem+".nmtrace",reference,sourceStatus));
            }
            Require(observations->atEnd(),"recording_observation_spool_trailing_bytes");observations->close();
            Require(observations->remove(),"recording_observation_spool_remove");observations.reset();CaptureRecord(prefix,records);return records;
        }
        for(const auto& pair:files)
        {
            const QString stem=prefix+QString::number(qulonglong(++index));
            for(const auto& entry:{std::make_pair(pair.first,stem+".json"),std::make_pair(pair.second,stem+(recording?".nmtrace":".csv"))})
            {
                QFile source(QDir(directory).filePath(entry.first));Require(source.rename(QDir(directory).filePath(entry.second)),"training_trace_finalize_failed");
                Require(source.open(QIODevice::ReadOnly),"training_trace_readback_failed");const auto size=source.size();
                QCryptographicHash hash(QCryptographicHash::Sha256);Require(hash.addData(&source),"training_trace_readback_failed");source.close();
                records.append(QJsonObject{{"path",entry.second},{"bytes",double(size)},
                    {"sha256",QString::fromLatin1(hash.result().toHex())}});
            }
        }
        CaptureRecord(prefix,records);return records;
    }
};
}

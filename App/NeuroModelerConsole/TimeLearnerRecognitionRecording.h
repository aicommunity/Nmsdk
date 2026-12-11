#pragma once
#include "TimeLearnerLTRecording.h"
#include "TimeLearnerRecording.h"
#include "RecordingEventHistories.h"
#include "TimeLearner/NativeRecognitionTrial.h"
#include "TimeLearner/StrictNativeJson.h"
#include <filesystem>
#include <fstream>
#include <cstring>

namespace NmsdkWorker {
class RecordedRecognitionReader: public NMSDK::TimeLearner::NativeRecognitionSampleReader {
    std::ifstream input;
    RDK::Recording::ChunkTraceReader reader;
    std::uint64_t stream,trial,revision=0,rows=0,timeBits=0;
    std::size_t channels;
    bool threshold,closed=false;
    QJsonObject expected;
    std::function<void(const RDK::Recording::Frame&)> verifyFrame;
    QByteArray batch,values;
    int cursor=0;
    EventHistoryDecoder histories;
    static std::uint64_t Get(const QByteArray& bytes,int& at,int count) {
        Require(at>=0 && at+count<=bytes.size(),"truncated_recorded_recognition_value");std::uint64_t result=0;
        for(int i=0;i<count;++i)result|=std::uint64_t(static_cast<unsigned char>(bytes[at++]))<<(8*i);
        return result;
    }
    static double Double(std::uint64_t bits){double value;std::memcpy(&value,&bits,8);return value;}
    static QJsonObject Json(const QByteArray& bytes) {
        return NMSDK::TimeLearner::ParseStrictNativeJsonObject(bytes.toStdString(),RDK::Recording::MaximumChunkBytes);
    }
    static std::vector<double> History(const QJsonValue& array) {
        Require(array.isArray(),"recorded_recognition_history_required");std::vector<double> result;
        for(const auto& item:array.toArray()){Require(item.isDouble(),"recorded_recognition_history_number");result.push_back(item.toDouble());}
        return result;
    }
    static std::vector<double> History(const QJsonObject& event,const char* name) {
        const auto key=QString::fromLatin1(name)+"_binary64_le";
        if(!event.contains(key))return History(event[name]);
        Require(event[key].isString(),"recorded_history_bits_required");
        const auto text=event[key].toString().toLatin1(),bytes=QByteArray::fromHex(text);
        Require(bytes.size()%8==0 && bytes.toHex()==text,"recorded_history_bits_invalid");
        std::vector<double> result;int at=0;while(at<bytes.size())result.push_back(Double(Get(bytes,at,8)));
        Require(result==History(event[name]),"recorded_history_bits_disagree");return result;
    }
public:
    RecordedRecognitionReader(const QString& path,RDK::Recording::TracePosition position,std::uint64_t stream,
        std::uint64_t trial,std::size_t channels,bool threshold,QJsonObject expected,
        std::function<void(const RDK::Recording::Frame&)> verifyFrame={})
        :input(std::filesystem::u8path(path.toUtf8().constData()),std::ios::binary),reader(input,position),
         stream(stream),trial(trial),channels(channels),threshold(threshold),expected(std::move(expected)),verifyFrame(std::move(verifyFrame)) {
        RDK::Recording::Frame first;
        Require(reader.Next(first),"recorded_recognition_trial_missing");if(this->verifyFrame)this->verifyFrame(first);
        Require(first.type==RDK::Recording::RecordType::Trial &&
                first.stream==stream && first.schema==stream && first.trial==trial &&
                Json(first.payload)["trial_id"]==this->expected["trial_id"],"recorded_recognition_trial_identity");
        revision=first.revision;const auto identity=Json(first.payload);
        Require(!identity.contains("model_revision_sha256") || identity["model_revision_sha256"]==this->expected["model_before"],
                "recorded_recognition_model_revision_changed");
    }
    bool Next(NMSDK::TimeLearner::NativeRecognitionTrialSample& sample) override {
        if(closed)return false;
        for(;;) {
            if(cursor<batch.size()) {
                histories.CheckClosed();
                const auto length=Get(batch,cursor,4);Require(length>=36 && length<=std::uint64_t(batch.size()-cursor),"recorded_recognition_part_length");
                const auto end=cursor+int(length);const auto row=Get(batch,cursor,8),bits=Get(batch,cursor,8);
                const auto offset=Get(batch,cursor,8),total=Get(batch,cursor,8),count=Get(batch,cursor,4);
                Require(row==rows && offset==std::uint64_t(values.size()/8) && total==channels+2+(threshold?1:0) &&
                        count>0 && offset+count<=total && length==36+count*8 &&
                        (offset==0 || bits==timeBits),"recorded_recognition_part_order_or_shape");
                timeBits=bits;values.append(batch.constData()+cursor,int(count*8));cursor=end;
                if(offset+count==total) {
                    int at=0;sample={};sample.time=Double(timeBits);sample.stimulus=Double(Get(values,at,8));
                    for(std::size_t i=0;i<channels;++i)sample.somaPotentials.push_back(Double(Get(values,at,8)));
                    sample.ltOutput=Double(Get(values,at,8));if(threshold)sample.thresholdPotential=Double(Get(values,at,8));
                    sample.stimulusHistory=histories.Stimuli();sample.spikeHistory=histories.Spikes();values.clear();++rows;return true;
                }
                continue;
            }
            RDK::Recording::Frame frame;Require(reader.Next(frame),"recorded_recognition_observation_not_closed");
            if(verifyFrame)verifyFrame(frame);
            if(frame.stream!=stream || frame.trial!=trial)continue;
            Require(frame.schema==stream && frame.revision==revision,"recorded_recognition_schema_or_revision_changed");
            if(frame.type==RDK::Recording::RecordType::Sample){batch=std::move(frame.payload);cursor=0;Require(!batch.isEmpty(),"empty_recorded_recognition_batch");}
            else if(frame.type==RDK::Recording::RecordType::Event) {
                const auto event=Json(frame.payload);if(histories.Apply(event))continue;
                Require(event["kind"]==QJsonValue("raw_event_histories"),"unknown_recorded_recognition_event");
                histories.Legacy(History(event,"stimulus_history"),History(event,"spike_history"));
            } else if(frame.type==RDK::Recording::RecordType::Observation) {
                histories.CheckClosed();
                const auto packet=Json(frame.payload);
                Require(values.isEmpty() && packet["sample_count"]==QJsonValue(double(rows)) &&
                        packet["packet"]==QJsonValue(expected),"recorded_recognition_closure_changed");
                closed=true;return false;
            } else throw std::invalid_argument("unexpected_recorded_recognition_frame");
        }
    }
};

// Readback is part of mandatory recording. A corrupt/missing trace must poison
// its session before a scientific validator can interpret an incomplete trial.
class CheckedRecognitionReader final: public NMSDK::TimeLearner::NativeRecognitionSampleReader {
    std::shared_ptr<NativeJobRecording> owner;
    std::unique_ptr<NMSDK::TimeLearner::NativeRecognitionSampleReader> source;
public:
    CheckedRecognitionReader(std::shared_ptr<NativeJobRecording> owner,
        std::unique_ptr<NMSDK::TimeLearner::NativeRecognitionSampleReader> source)
        :owner(std::move(owner)),source(std::move(source)) {}
    bool Next(NMSDK::TimeLearner::NativeRecognitionTrialSample& sample) override {
        owner->Check();bool result=false;
        owner->Boundary([&]{Require(bool(source),"missing_recorded_recognition_sample_reader");result=source->Next(sample);});
        owner->Check();return result;
    }
};

inline std::unique_ptr<NMSDK::TimeLearner::NativeRecognitionSampleReader> OpenRecordedRecognition(
    const std::shared_ptr<NativeJobRecording>& owner,RDK::Recording::TracePosition position,
    std::uint64_t stream,std::uint64_t trial,std::size_t channels,bool threshold,const QJsonObject& packet) {
    owner->Check();std::unique_ptr<NMSDK::TimeLearner::NativeRecognitionSampleReader> reader;
    owner->Boundary([&] {
        Require(!packet.isEmpty(),"recorded_recognition_observation_not_closed");
        reader=std::make_unique<RecordedRecognitionReader>(owner->Path(),position,stream,trial,channels,threshold,packet);
    });owner->Check();
    return std::make_unique<CheckedRecognitionReader>(owner,std::move(reader));
}

inline std::shared_ptr<NMSDK::TimeLearner::NativeRecognitionRecording> RecordRecognitionTrial(
    const NMSDK::TimeLearner::NativeRecognitionTrialRequest& request,std::size_t channels,
    const std::shared_ptr<NativeJobRecording>& recording,LTRecordingSource source={},LTRecordingSegmentObserver readouts={})
{
    using namespace NMSDK::TimeLearner;
    struct State {
        std::shared_ptr<NativeJobRecording> recording;
        std::uint64_t stream=0,trial=0;
        RDK::Recording::TracePosition position;
        EventHistoryEncoder histories;
        QJsonObject packet;
        LTRecordingSink readout;
    };
    auto state=std::make_shared<State>();state->recording=recording;
    state->readout=LTRecordingSink(recording,std::move(source),std::move(readouts));
    RDK::Recording::TraceSchema schema;
    const auto channel=[&](const QString& name,const QString& source) {
        schema.channels.append(QJsonObject{{"name",name},{"units","model_units_SI_unverified"},{"source",source}});
    };
    channel("stimulus","native_generator.Output");
    for(std::size_t i=0;i<channels;++i)channel("soma"+QString::number(qulonglong(i)),"native_soma.SumPotential");
    channel("lt_output","LTZone.Output");if(request.recordThresholdPotential)channel("lt_potential","LTZone.Potential");
    auto& session=recording->Session();state->stream=recording->RegisterSharedStream(schema);recording->Check();
    auto hooks=std::make_shared<NativeRecognitionRecording>();
    hooks->sinkIdentity=recording;
    const auto begin=[state,weak=std::weak_ptr<NativeRecognitionRecording>(hooks),channels,trial=QString::fromStdString(request.trialId),
        run=QString::fromStdString(request.runId)](const std::string& revision) {
        if(state->trial)return;
        auto& session=state->recording->Session();QJsonObject identity{{"trial_id",trial}};
        QJsonObject readoutIdentity{{"physical_trial_id",trial}};
        if(revision.empty())session.BeginTrial(state->stream,identity);
        else {
            session.BeginTrialWithRevision(state->stream,identity,QString::fromStdString(revision));
            readoutIdentity["model_revision_sha256"]=QString::fromStdString(revision);
        }
        readoutIdentity["physical_run_id"]=run;readoutIdentity["physical_stream"]=double(state->stream);
        readoutIdentity["physical_trial"]=double(session.TrialId(state->stream));
        state->recording->Check();state->readout.Begin(readoutIdentity);
        state->recording->DiagnosticBegin(readoutIdentity,QString::fromStdString(revision));
        state->trial=session.TrialId(state->stream);state->position=session.TrialPosition(state->stream);
        const auto target=weak.lock();Require(bool(target),"recorded_recognition_adapter_expired");
        target->reference={{"kind","nmsdk_recorded_recognition_samples"},{"schema_version",1},{"container","recording.nmrec"},
            {"stream",double(state->stream)},{"trial",double(state->trial)},{"channels",double(channels)},
            {"offset",double(state->position.offset)},{"sequence",double(state->position.sequence)},
            {"preceding_raw_bytes",double(state->position.rawBytes)}};
    };
    hooks->onPrepared=[state,begin](const std::string& revision) {
        state->recording->Boundary([&]{begin(revision);});
    };
    const bool threshold=request.recordThresholdPotential;
    const auto sampleValues=[state,channels,threshold](const NativeRecognitionTrialSample& sample) {
        state->recording->Session().AppendDoubleSource(state->stream,sample.time,channels+2+(threshold?1:0),[&](std::size_t i) {
            if(i==0)return sample.stimulus;if(i<=channels)return sample.somaPotentials[i-1];
            return i==channels+1?sample.ltOutput:sample.thresholdPotential;
        });state->readout.Sample(sample.time);state->recording->DiagnosticSample(sample.time);state->recording->Check();
    };
    hooks->onSample=[state,channels,sampleValues](const NativeRecognitionTrialSample& sample) {
        state->recording->Boundary([&] {
        Require(state->trial!=0,"recorded_recognition_sample_before_preparation");
        Require(sample.somaPotentials.size()==channels,"recorded_recognition_channel_shape_changed");
        state->histories.Append(state->recording->Session(),state->stream,sample.time,
                                sample.stimulusHistory,sample.spikeHistory);
        sampleValues(sample);
        });
    };
    hooks->onSampleHistoryView=[state,channels,sampleValues](const NativeRecognitionTrialSample& sample,
        const NativeRecognitionEventHistoryView& input,const NativeRecognitionEventHistoryView& output) {
        state->recording->Boundary([&] {
        Require(state->trial!=0,"recorded_recognition_sample_before_preparation");
        Require(sample.somaPotentials.size()==channels && bool(input.value) && bool(output.value),
                "recorded_recognition_channel_shape_changed");
        state->histories.AppendSources(state->recording->Session(),state->stream,sample.time,
                                      input.count,input.value,output.count,output.value);
        sampleValues(sample);
        });
    };
    hooks->onObservation=[state,begin](const NativeRecognitionTrialObservation& observation) {
        state->recording->Boundary([&] {
        begin(observation.modelBefore);
        state->packet=NativeRecognitionTrialJson(observation);
        state->recording->DiagnosticEnd(observation.complete,observation.valid,QString::fromStdString(observation.reason));
        state->readout.End(observation.complete,observation.valid,QString::fromStdString(observation.reason));
        state->recording->Session().EndObservation(state->stream,{{"complete",observation.complete},{"valid",observation.valid},
            {"reason",QString::fromStdString(observation.reason)},{"packet",state->packet}});
        state->recording->Check();state->recording->Flush();
        });
    };
    hooks->openSamples=[state,channels,threshold]() -> std::unique_ptr<NativeRecognitionSampleReader> {
        return OpenRecordedRecognition(state->recording,state->position,state->stream,state->trial,channels,threshold,state->packet);
    };
    return hooks;
}
}

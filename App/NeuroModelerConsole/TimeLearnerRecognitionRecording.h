#pragma once
#include "TimeLearnerRecording.h"
#include "TimeLearner/NativeRecognitionTrial.h"
#include "TimeLearner/StrictNativeJson.h"
#include <filesystem>
#include <fstream>
#include <cstring>

namespace NmsdkWorker {
class RecordedRecognitionReader: public NMSDK::TimeLearner::NativeRecognitionSampleReader {
    std::ifstream input;
    RDK::Recording::ChunkTraceReader reader;
    std::uint64_t stream,trial,rows=0,timeBits=0;
    std::size_t channels;
    bool threshold,closed=false;
    QJsonObject expected;
    QByteArray batch,values;
    int cursor=0;
    std::vector<double> stimuli,spikes;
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
        std::uint64_t trial,std::size_t channels,bool threshold,QJsonObject expected)
        :input(std::filesystem::u8path(path.toUtf8().constData()),std::ios::binary),reader(input,position),
         stream(stream),trial(trial),channels(channels),threshold(threshold),expected(std::move(expected)) {
        RDK::Recording::Frame first;
        Require(reader.Next(first) && first.type==RDK::Recording::RecordType::Trial &&
                first.stream==stream && first.trial==trial &&
                Json(first.payload)["trial_id"]==this->expected["trial_id"],"recorded_recognition_trial_identity");
    }
    bool Next(NMSDK::TimeLearner::NativeRecognitionTrialSample& sample) override {
        if(closed)return false;
        for(;;) {
            if(cursor<batch.size()) {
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
                    sample.stimulusHistory=stimuli;sample.spikeHistory=spikes;values.clear();++rows;return true;
                }
                continue;
            }
            RDK::Recording::Frame frame;Require(reader.Next(frame),"recorded_recognition_observation_not_closed");
            if(frame.stream!=stream || frame.trial!=trial)continue;
            Require(frame.schema==stream,"recorded_recognition_schema_changed");
            if(frame.type==RDK::Recording::RecordType::Sample){batch=std::move(frame.payload);cursor=0;Require(!batch.isEmpty(),"empty_recorded_recognition_batch");}
            else if(frame.type==RDK::Recording::RecordType::Event) {
                const auto event=Json(frame.payload);Require(event["kind"]==QJsonValue("raw_event_histories"),"unknown_recorded_recognition_event");
                stimuli=History(event,"stimulus_history");spikes=History(event,"spike_history");
            } else if(frame.type==RDK::Recording::RecordType::Observation) {
                const auto packet=Json(frame.payload);
                Require(values.isEmpty() && packet["sample_count"]==QJsonValue(double(rows)) &&
                        packet["packet"]==QJsonValue(expected),"recorded_recognition_closure_changed");
                closed=true;return false;
            } else throw std::invalid_argument("unexpected_recorded_recognition_frame");
        }
    }
};

inline std::shared_ptr<NMSDK::TimeLearner::NativeRecognitionRecording> RecordRecognitionTrial(
    const NMSDK::TimeLearner::NativeRecognitionTrialRequest& request,std::size_t channels,
    const std::shared_ptr<NativeJobRecording>& recording)
{
    using namespace NMSDK::TimeLearner;
    struct State {
        std::shared_ptr<NativeJobRecording> recording;
        std::uint64_t stream=0,trial=0;
        RDK::Recording::TracePosition position;
        std::vector<double> stimuli,spikes;
        bool haveHistory=false;
        QJsonObject packet;
    };
    auto state=std::make_shared<State>();state->recording=recording;
    RDK::Recording::TraceSchema schema;
    const auto channel=[&](const QString& name,const QString& source) {
        schema.channels.append(QJsonObject{{"name",name},{"units","model_units_SI_unverified"},{"source",source}});
    };
    channel("stimulus","native_generator.Output");
    for(std::size_t i=0;i<channels;++i)channel("soma"+QString::number(qulonglong(i)),"native_soma.SumPotential");
    channel("lt_output","LTZone.Output");if(request.recordThresholdPotential)channel("lt_potential","LTZone.Potential");
    auto& session=recording->Session();state->stream=recording->RegisterSharedStream(schema);recording->Check();
    session.BeginTrial(state->stream,{{"trial_id",QString::fromStdString(request.trialId)}});recording->Check();
    state->trial=session.TrialId(state->stream);state->position=session.TrialPosition(state->stream);
    auto hooks=std::make_shared<NativeRecognitionRecording>();
    hooks->reference={{"kind","nmsdk_recorded_recognition_samples"},{"schema_version",1},{"container","recording.nmrec"},
        {"stream",double(state->stream)},{"trial",double(state->trial)},{"channels",double(channels)},
        {"offset",double(state->position.offset)},{"sequence",double(state->position.sequence)},
        {"preceding_raw_bytes",double(state->position.rawBytes)}};
    const bool threshold=request.recordThresholdPotential;
    hooks->onSample=[state,channels,threshold](const NativeRecognitionTrialSample& sample) {
        Require(sample.somaPotentials.size()==channels,"recorded_recognition_channel_shape_changed");
        const auto sameBits=[](const std::vector<double>& first,const std::vector<double>& second) {
            return first.size()==second.size() && (first.empty() || std::memcmp(first.data(),second.data(),first.size()*sizeof(double))==0);
        };
        if(!state->haveHistory || !sameBits(state->stimuli,sample.stimulusHistory) || !sameBits(state->spikes,sample.spikeHistory)) {
            const auto numbers=[](const auto& values){QJsonArray array;for(double value:values)array.append(value);return array;};
            const auto bits=[](const auto& values){QByteArray bytes;for(double value:values){
                std::uint64_t raw;std::memcpy(&raw,&value,8);for(int i=0;i<8;++i)bytes.append(char((raw>>(8*i))&255));
            }return QString::fromLatin1(bytes.toHex());};
            state->recording->Session().AppendEventAt(state->stream,sample.time,{{"kind","raw_event_histories"},{"time",sample.time},
                {"stimulus_history",numbers(sample.stimulusHistory)},{"spike_history",numbers(sample.spikeHistory)},
                {"stimulus_history_binary64_le",bits(sample.stimulusHistory)},{"spike_history_binary64_le",bits(sample.spikeHistory)}});
            state->stimuli=sample.stimulusHistory;state->spikes=sample.spikeHistory;state->haveHistory=true;
        }
        state->recording->Session().AppendDoubleSource(state->stream,sample.time,channels+2+(threshold?1:0),[&](std::size_t i) {
            if(i==0)return sample.stimulus;if(i<=channels)return sample.somaPotentials[i-1];
            return i==channels+1?sample.ltOutput:sample.thresholdPotential;
        });state->recording->Check();
    };
    hooks->onObservation=[state](const NativeRecognitionTrialObservation& observation) {
        state->packet=NativeRecognitionTrialJson(observation);
        state->recording->Session().EndObservation(state->stream,{{"complete",observation.complete},{"valid",observation.valid},
            {"reason",QString::fromStdString(observation.reason)},{"packet",state->packet}});
        state->recording->Check();state->recording->Flush();
    };
    hooks->openSamples=[state,channels,threshold]() -> std::unique_ptr<NativeRecognitionSampleReader> {
        Require(!state->packet.isEmpty(),"recorded_recognition_observation_not_closed");
        return std::make_unique<RecordedRecognitionReader>(state->recording->Path(),state->position,state->stream,state->trial,
                                                          channels,threshold,state->packet);
    };
    return hooks;
}
}

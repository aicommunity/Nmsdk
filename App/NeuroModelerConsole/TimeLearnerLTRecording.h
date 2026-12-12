#pragma once
#include "TimeLearnerRecording.h"
#include "../../Libraries/Nmsdk-PulseLib/Core/NPulseNeuron.h"
#include "../../Libraries/Nmsdk-PulseLib/Core/NPulseLTZoneCommon.h"
#include <array>
#include <limits>
#include <optional>

namespace NmsdkWorker {
struct LTRecordingReadout {
    std::array<std::optional<double>,3> values;
    QString path,componentClass;
    bool potentialExternal=false;
};
using LTRecordingSource=std::function<LTRecordingReadout()>;
using LTRecordingSegmentObserver=std::function<void(const QJsonObject&)>;

// Lookup only. No Build, Reset, Calculate, LTMembrane creation or replacement.
inline LTRecordingReadout ReadLTRecordingSource(RDK::UContainer* owner) {
    LTRecordingReadout result;if(!owner)return result;
    const auto neuron=RDK::dynamic_pointer_cast<NMSDK::NPulseNeuron>(owner->GetComponent("Neuron",true));
    if(!neuron)return result;
    const auto zone=RDK::dynamic_pointer_cast<NMSDK::NLTZone>(neuron->GetComponent("LTZone",true));
    if(!zone)return result;
    result.path="$."+QString::fromStdString(zone->GetLongName(neuron.Get()));
    result.componentClass=QString::fromStdString(zone->GetCompClassName());
    result.potentialExternal=zone->Potential.IsConnected() || zone->Potential.UsesExternalDataSource();
    result.values[0]=zone->Potential.GetData();result.values[2]=zone->Threshold.GetData();
    if(zone->Output.GetRows()==1 && zone->Output.GetCols()==1)result.values[1]=zone->Output(0,0);
    return result;
}

// Auxiliary mandatory readouts have their own schemas, so legacy probe and
// recognition scientific columns remain exact. Availability is typed int32;
// a missing ordinate is never a fabricated zero. Rows share the actual clock.
class LTRecordingSink {
    std::shared_ptr<NativeJobRecording> recording;
    LTRecordingSource source;
    std::uint64_t values=0,availability=0;
    bool active=false;
    bool potentialExternal=false;
    QJsonObject identity;
    QString path,componentClass;
    LTRecordingSegmentObserver observer;
    QJsonObject segment;
    std::uint64_t segmentSamples=0;
public:
    LTRecordingSink(std::shared_ptr<NativeJobRecording> recording={},LTRecordingSource source={},LTRecordingSegmentObserver observer={})
        :recording(std::move(recording)),source(std::move(source)),observer(std::move(observer)){}
    void Begin(const QJsonObject& trial) {
        Require(!active,"lt_recording_previous_observation_open");identity=trial;
    }
    void Sample(double time) {
        if(!recording)return;
        const auto readout=source?source():LTRecordingReadout{};
        auto& session=recording->Session();
        const auto actualPath=readout.path.isEmpty()?QString("unavailable:LTZone"):readout.path;
        if(active && (actualPath!=path || readout.componentClass!=componentClass ||
                      readout.potentialExternal!=potentialExternal))End(false,false,"lt_source_changed");
        if(!active) {
            path=actualPath;componentClass=readout.componentClass;potentialExternal=readout.potentialExternal;
            RDK::Recording::TraceSchema schema;
            const char* names[]={"lt_potential","lt_output","lt_threshold"};
            const char* properties[]={"Potential","Output","Threshold"};
            for(int i=0;i<3;++i)schema.channels.append(QJsonObject{{"name",names[i]},
                {"units","model_units_SI_unverified"},{"source",path+"."+properties[i]}});
            values=recording->RegisterSharedStream(schema);
            RDK::Recording::TraceSchema flags;flags.type=RDK::Recording::ValueType::Int32;
            flags.channels.append(QJsonObject{{"name","lt_available"},{"units","bitmask_potential1_output2_threshold4"},{"source",path}});
            availability=recording->RegisterSharedStream(flags);
            auto description=identity;description["role"]="lt_readout";description["source_scope"]="relative_to_native_neuron";
            description["sample_phase"]="native_after_children";
            description["source_class"]=componentClass.isEmpty()?QJsonValue(QJsonValue::Null):QJsonValue(componentClass);
            description["source_available"]=!readout.path.isEmpty();description["availability_stream"]=double(availability);
            description["potential_external"]=readout.potentialExternal;
            const auto begin=[&](std::uint64_t stream,const QJsonObject& metadata) {
                if(metadata["model_revision_sha256"].isString())session.BeginTrialWithRevision(stream,metadata,metadata["model_revision_sha256"].toString());
                else session.BeginTrial(stream,metadata);
            };
            begin(values,description);
            const auto valuesIdentity=description;
            description["role"]="lt_readout_availability";description["values_stream"]=double(values);
            begin(availability,description);active=true;segmentSamples=0;
            if(observer) {
                const auto reference=[&](std::uint64_t stream) {
                    const auto position=session.TrialPosition(stream);
                    return QJsonObject{{"stream",double(stream)},{"trial",double(session.TrialId(stream))},
                        {"offset",double(position.offset)},{"sequence",double(position.sequence)},
                        {"preceding_raw_bytes",double(position.rawBytes)}};
                };
                segment={{"kind","nmsdk_recorded_lt_readout_segment"},{"schema_version",1},{"identity",valuesIdentity},
                    {"values",reference(values)},{"availability",reference(availability)}};
            }
        }
        std::int32_t mask=0;std::array<double,3> raw;
        for(int i=0;i<3;++i) {
            raw[i]=std::numeric_limits<double>::quiet_NaN();
            if(readout.values[i]){raw[i]=*readout.values[i];mask|=std::int32_t(1)<<i;}
        }
        session.AppendDoubleSource(values,time,3,[&](std::size_t i){return raw[i];});
        session.AppendIntSource(availability,time,1,[&](std::size_t){return mask;});recording->Check();
        Require(segmentSamples<9007199254740991ULL,"lt_recording_sample_count");++segmentSamples;
    }
    void End(bool complete,bool valid,const QString& reason) {
        if(!active)return;
        const QJsonObject status{{"complete",complete},{"valid",valid},{"reason",reason}};
        recording->Session().EndObservation(values,status);recording->Session().EndObservation(availability,status);
        recording->Check();active=false;
        if(observer) {
            segment["sample_count"]=double(segmentSamples);segment["status"]=status;
            observer(segment);segment={};
        }
    }
};
}

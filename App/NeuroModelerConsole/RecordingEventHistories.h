#pragma once
#include "../../Rdk/Core/Utilities/Recording/RecordingSession.h"
#include <QCryptographicHash>
#include <cstring>
#include <cmath>

namespace NmsdkWorker {
class EventHistoryEncoder {
    struct Previous {std::size_t count=0;QByteArray hash;bool initialized=false;};
    Previous stimuli,spikes;
    template<class Values> static QByteArray Bits(const Values& values,std::size_t offset,std::size_t count) {
        QByteArray bytes;bytes.reserve(int(count*8));
        for(std::size_t i=offset;i<offset+count;++i) {
            const double value=values[i];std::uint64_t raw;std::memcpy(&raw,&value,8);
            for(int j=0;j<8;++j)bytes.append(char((raw>>(8*j))&255));
        }
        return bytes;
    }
    template<class Values> static QByteArray Hash(const Values& values,std::size_t count) {
        QCryptographicHash hash(QCryptographicHash::Sha256);
        for(std::size_t offset=0;offset<count;) {
            const auto n=std::min<std::size_t>(4096,count-offset);
#if Q_BYTE_ORDER == Q_LITTLE_ENDIAN
            if constexpr(requires {values.data();})hash.addData(reinterpret_cast<const char*>(values.data()+offset),int(n*8));
            else hash.addData(Bits(values,offset,n));
#else
            hash.addData(Bits(values,offset,n));
#endif
            offset+=n;
        }
        return hash.result();
    }
    template<class Values> static void Write(RDK::Recording::RecordingSession& session,std::uint64_t stream,double time,
        const char* name,const Values& values,Previous& previous) {
        if(values.size()>9007199254740991ULL)throw RDK::Recording::TraceError("recorded_history_size");
        const bool append=previous.initialized && previous.count<=values.size() &&
                          (previous.count==0 || Hash(values,previous.count)==previous.hash);
        if(append && previous.count==values.size())return;
        std::size_t offset=append?previous.count:0;
        if(!append || offset<values.size()) {
            const auto size=std::size_t((session.ChunkBytes()-1024)/16);bool first=true;
            while(first || offset<values.size()) {
                const auto n=std::min(size,values.size()-offset);
                session.AppendEventAt(stream,time,{{"kind","event_history_segment"},{"history",name},
                    {"reset",!append && first},{"offset",double(offset)},{"total",double(values.size())},
                    {"binary64_le",QString::fromLatin1(Bits(values,offset,n).toHex())}});
                first=false;offset+=n;
            }
        }
        previous={values.size(),Hash(values,values.size()),true};
    }
public:
    void AppendSources(RDK::Recording::RecordingSession& session,std::uint64_t stream,double time,
        std::size_t inputs,const std::function<double(std::size_t)>& input,
        std::size_t outputs,const std::function<double(std::size_t)>& output) {
        struct View {
            std::size_t count;const std::function<double(std::size_t)>& get;
            std::size_t size() const{return count;}
            double operator[](std::size_t i) const{return get(i);}
        };
        Write(session,stream,time,"stimulus_history",View{inputs,input},stimuli);
        Write(session,stream,time,"spike_history",View{outputs,output},spikes);
    }
    void Append(RDK::Recording::RecordingSession& session,std::uint64_t stream,double time,
                const std::vector<double>& input,const std::vector<double>& output) {
        Write(session,stream,time,"stimulus_history",input,stimuli);
        Write(session,stream,time,"spike_history",output,spikes);
    }
};

class EventHistoryDecoder {
    std::vector<double> stimuli,spikes;
    QString pending;
    std::uint64_t pendingTotal=0;
    static void Check(bool value,const char* reason){if(!value)throw RDK::Recording::TraceError(reason);}
    static std::uint64_t Count(const QJsonValue& value) {
        const auto n=value.toDouble(-1.);
        Check(value.isDouble() && std::isfinite(n) && n>=0 && n<=9007199254740991. &&
              std::floor(n)==n,"recorded_history_segment_metadata");return std::uint64_t(n);
    }
public:
    void CheckClosed() const {Check(pending.isEmpty(),"recorded_history_segment_incomplete");}
    const std::vector<double>& Stimuli() const{return stimuli;}
    const std::vector<double>& Spikes() const{return spikes;}
    void Legacy(std::vector<double> input,std::vector<double> output) {
        CheckClosed();stimuli=std::move(input);spikes=std::move(output);
    }
    bool Apply(const QJsonObject& event) {
        if(event["kind"]!=QJsonValue("event_history_segment"))return false;
        const auto name=event["history"].toString();
        Check(name=="stimulus_history" || name=="spike_history","recorded_history_segment_metadata");
        const auto offset=Count(event["offset"]),total=Count(event["total"]);
        Check(offset<=total && event["reset"].isBool(),"recorded_history_segment_metadata");
        auto& values=name=="stimulus_history"?stimuli:spikes;
        if(event["reset"].toBool()) {
            Check(offset==0 && pending.isEmpty(),"recorded_history_segment_reset");values.clear();
        }
        Check(offset==values.size() && (pending.isEmpty() || (pending==name && pendingTotal==total)),
              "recorded_history_segment_order");
        Check(event["binary64_le"].isString(),"recorded_history_segment_bits");
        const auto text=event["binary64_le"].toString().toLatin1(),raw=QByteArray::fromHex(text);
        const auto count=std::uint64_t(raw.size()/8);
        Check(raw.toHex()==text && raw.size()%8==0 && count<=total-offset && (count>0 || total==0),
              "recorded_history_segment_bits");
        for(int at=0;at<raw.size();at+=8) {
            std::uint64_t bits=0;for(int j=0;j<8;++j)bits|=std::uint64_t(static_cast<unsigned char>(raw[at+j]))<<(j*8);
            double value;std::memcpy(&value,&bits,8);values.push_back(value);
        }
        if(offset+count==total){pending.clear();pendingTotal=0;}
        else {pending=name;pendingTotal=total;}
        return true;
    }
};
}

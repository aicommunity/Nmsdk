#pragma once
#include "AxoneP8ScientificModel.h"
#include "AxoneStudyArtifacts.h"
#include "TimeLearner/AxoneLocalTraining.h"
#include "TimeLearner/AxoneArborReadout.h"
#include "TimeLearner/ProbeEvidenceJson.h"
#include <QFile>
#include <iomanip>
#include <locale>
#include <sstream>

namespace NmsdkTests::P8Scientific {
inline QString Sha(const QByteArray& bytes){return QString::fromLatin1(QCryptographicHash::hash(bytes,QCryptographicHash::Sha256).toHex());}
inline QByteArray Read(const QString& path,qint64 maximum=1024*1024){
    QFile file(path);Require(file.open(QIODevice::ReadOnly)&&file.size()>0&&file.size()<=maximum,"p8_science_bounded_input");return file.readAll();
}
inline QString Input(const char* name){
    const char* output=std::getenv("TIMELEARNER_EXECUTION_OUTPUT");Require(output&&*output,"p8_science_owned_output");
    const QDir root(QString::fromLocal8Bit(output));Require(root.isAbsolute()&&root.exists(),"p8_science_absolute_output");
    return root.filePath("../native-inputs/"+QString::fromLatin1(name));
}
inline QJsonObject JsonInput(const char* name,qint64 maximum=1024*1024){return ParseStrictNativeJsonBytes(Read(Input(name),maximum),std::size_t(maximum));}
inline QJsonArray Events(const std::vector<AxonePulseEvent>& events){
    QJsonArray out;for(const auto& e:events)out.append(QJsonObject{{"onset_tick",int(e.onsetTick)},{"end_tick",int(e.endTick)},
        {"peak",e.peak},{"right_censored",e.rightCensored}});return out;
}
class DenseWindow {
    AxoneStudyArtifacts& files;
    AxoneArborBindings bindings;
    std::unique_ptr<AxoneFramedArtifact> stream,feedback;
    unsigned rows=0;
public:
    DenseWindow(AxoneStudyArtifacts& output):files(output){}
    void Open(const AxoneArborBindings& b,const std::string& id,bool local=false){
        Require(!stream,"p8_science_one_open_dense_window");bindings=b;rows=0;stream=files.BeginFramed(id+".csv",256ull*1024*1024);
        std::ostringstream header;header<<"tick,time,source";
        for(const auto& r:b.receivers){for(unsigned i=0;i<4;++i)header<<','<<r.id<<"_terminal"<<i;
            for(unsigned i=0;i<4;++i)header<<','<<r.id<<"_soma"<<i;
            header<<','<<r.id<<"_lt_input,"<<r.id<<"_output,"<<r.id<<"_lt_output,"<<r.id<<"_lt_potential";}
        header<<'\n';stream->Append(QByteArray::fromStdString(header.str()));
        if(local){feedback=files.BeginFramed(id+"-feedback.csv",32ull*1024*1024);feedback->Append("tick,time,feedback_origin,feedback0,feedback1,feedback2,feedback3\n");}
    }
    void Sample(unsigned tick,double time,double source){
        Require(stream&&tick==rows++&&std::isfinite(time)&&std::isfinite(source),"p8_science_dense_tick_order");
        std::ostringstream row;row.imbue(std::locale::classic());row<<std::setprecision(17)<<tick<<','<<time<<','<<source;
        for(const auto& r:bindings.receivers){
            for(const auto& path:r.paths)row<<','<<Scalar(bindings.tree->GetPortComponent(path.port)->Output.GetData());
            for(const auto& path:r.paths)row<<','<<Scalar(r.receiver->GetComponentL<NPulseMembrane>(path.somaPath,true)->SumPotential.GetData());
            const auto zone=r.receiver->GetComponentL<NPulseLTZoneCommon>("LTZone",true);Require(bool(zone),"p8_science_dense_zone");
            const double potential=zone->GetNeuralPotential(),threshold=zone->Potential.GetData();Require(std::isfinite(potential)&&std::isfinite(threshold),"p8_science_dense_potential");
            row<<','<<potential<<','<<Scalar(r.receiver->Output.GetData())<<','<<Scalar(zone->Output.GetData())<<','<<threshold;
        }
        row<<'\n';stream->Append(QByteArray::fromStdString(row.str()));
    }
    void Local(const AxoneLocalSample& s){
        Require(feedback&&s.feedback.size()==4&&std::isfinite(s.feedbackOrigin),"p8_science_feedback_shape");
        Sample(s.physical.tick,s.physical.time,s.physical.source);
        std::ostringstream row;row.imbue(std::locale::classic());row<<std::setprecision(17)<<s.physical.tick<<','<<s.physical.time<<','<<s.feedbackOrigin;
        for(double n:s.feedback){Require(std::isfinite(n),"p8_science_feedback_finite");row<<','<<n;}row<<'\n';feedback->Append(QByteArray::fromStdString(row.str()));
    }
    QJsonObject Close(){
        Require(stream&&rows>0,"p8_science_dense_samples_required");QJsonObject result{{"samples",int(rows)},{"dense",files.FinishFramed(*stream)}};stream.reset();
        if(feedback){result["feedback"]=files.FinishFramed(*feedback);feedback.reset();}bindings={};return result;
    }
};
inline QJsonObject JointJson(const AxoneArborReadoutResult& result){
    QJsonArray receivers,reasons;for(const auto& r:result.receivers){QJsonArray terminals;for(const auto& events:r.terminalEvents)terminals.append(Events(events));
        receivers.append(QJsonObject{{"receiver_id",QString::fromStdString(r.id)},{"model_before",r.modelBefore},{"model_after",r.modelAfter},
            {"terminal_events",terminals},{"neuron_events",Events(r.neuronEvents)}});}
    for(const auto& reason:result.reasons)reasons.append(QString::fromStdString(reason));
    return {{"capture_complete",result.captureComplete},{"samples",int(result.samples)},{"bindings",result.bindings},
        {"stimulus",result.stimulus},{"tree_before",result.treeBefore},{"tree_after",result.treeAfter},
        {"source_events",Events(result.sourceEvents)},{"receivers",receivers},{"reasons",reasons}};
}
inline QJsonObject TrainJson(const AxoneNativeProbeResult& result){
    NativeProbeResult transport;transport.status=result.captureComplete&&result.packetPreserved?NativeProbeStatus::Completed:NativeProbeStatus::Rejected;
    transport.prepared=result.evidence.prepared;transport.observation=result.evidence.observation;transport.currentBaseRevision=result.evidence.prepared.baseModelRevision;
    transport.requestedSpecification=result.requestedSpecification;transport.reasons=result.reasons;
    transport.requiresFreshVerification=!result.captureComplete||!result.packetPreserved||!result.evidence.observation.valid;
    QJsonArray terminals,reasons;for(const auto& row:result.terminalEvents)terminals.append(Events(row));for(const auto& why:result.reasons)reasons.append(QString::fromStdString(why));
    return {{"capture_complete",result.captureComplete},{"packet_preserved",result.packetPreserved},
        {"evidence",EncodeNativeProbeEvidence(transport)},{"identity",result.identity},{"integration_admission",result.integrationAdmission},
        {"tree_model_identity",result.treeModelIdentity},{"receiver_model_identity",result.receiverModelIdentity},
        {"source_events",Events(result.sourceEvents)},{"terminal_events",terminals},{"reasons",reasons}};
}
}

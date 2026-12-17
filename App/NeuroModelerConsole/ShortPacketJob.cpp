#include "ShortPacketJob.h"
#include "TimeLearnerTransportJob.h"
#include <QTemporaryFile>
#include <QUuid>
#include "TimeLearnerJobSupport.h"
#include "ShortPacketCommand.h"
#include "TimeLearner/PacketGraphs.h"
#include "TimeLearner/AxoneNativeModelBuilder.h"
#include "TimeLearner/AxoneArborArchive.h"
#include "TimeLearner/AxoneNodeStorageProfile.h"
#include "TimeLearner/NativeOperationChecks.h"
#include "TimeLearner/StorageProfiles.h"
#include "TimeLearner/StrictNativeJson.h"
#include "TimeLearner/ModelIdentity.h"
#include "NPulseChannel.h"
#include "NPulseSynapseCommon.h"
#include "NPulseLTZone.h"
#include <QJsonArray>
#include "TimeLearner/NativePhysicalModelData.h"
#include "TimeLearner/NativeThresholdCandidate.h"
#include <limits>
#include "TimeLearner/NativeRecognitionState.h"
#include "TimeLearner/NativeRecognitionTrial.h"
#include "TimeLearner/NativeRecognitionObservationValidation.h"
#include "TimeLearner/CapacitanceRegion.h"
#include <iomanip>
#include <sstream>
#include <iostream>

namespace {
using namespace RDK;
using namespace NMSDK;
using namespace NMSDK::TimeLearner;
using namespace NmsdkWorker;
inline std::vector<double> Doubles(const QJsonArray& rows){
    std::vector<double> result;for(const auto& row:rows){Require(row.isDouble()&&std::isfinite(row.toDouble()),"packet_finite_vector");result.push_back(row.toDouble());}return result;
}
inline double Scalar(const MDMatrix<double>& value){Require(value.GetSize()==1&&std::isfinite(value(0,0)),"packet_scalar");return value(0,0);}
inline void Reset(const AxoneArborBindings& b,bool rewind){
    if(rewind)b.network->GetEnvironment()->GetTime().SetTime(0);
    const auto marker=b.network->OperationFailureSequence();b.network->Reset();NmsdkTools::RequireNativeOperationsUnchanged(*b.network,marker);
}
inline void Packet(const AxoneArborBindings& b,const std::vector<double>& isi){
    Require(isi.size()==4,"packet_complete_M4_packet");const auto marker=b.network->OperationFailureSequence();
    MDMatrix<double> matrix;matrix.Assign(4,1,0.);for(unsigned i=0;i<4;++i)matrix(int(i),0)=isi[i];
    b.dataset->MatrixData=matrix;Require(b.dataset->Build(),"packet_source_build");b.network->Init();b.network->Reset();
    NmsdkTools::RequireNativeOperationsUnchanged(*b.network,marker);
}

ShortPacket::Packet ReadTicks(const QJsonArray& values) {
    Require(values.size()==4,"packet_size");
    ShortPacket::Packet t;
    for(int i=0;i<4;++i)t[i]=int(Count(values[i],20,520));
    Require(ShortPacket::valid(t),"packet_grid");
    return t;
}

// The same untrained 25 pF structures are used on every machine. The
// embedded files are qCompress streams of the two immutable JSON inputs.
using PacketGraphs::InitialBranch;
using PacketGraphs::Profile;
void Stem(const QJsonObject& job,const QString& output,UEPtr<UEnvironment> environment,UEPtr<UNet> model) {
    const bool restoring=job["operation"]=="stem-evaluate";
    const auto document=restoring ? Object(job["model"]) : QJsonObject{};
    auto request=restoring ? Object(document["request"]) :
        ShortPacketCommand::train("stem",ReadTicks(Array(job["ticks"])))["request"].toObject();
    if(job["operation"]=="stem-freeze")request["threshold"]=Number(job["threshold"]);
    const auto raw=restoring?QByteArray::fromBase64(document["archive_base64"].toString().toLatin1()):Profile("stem");
    auto sha=[](const QByteArray& data){return QString::fromLatin1(QCryptographicHash::hash(data,QCryptographicHash::Sha256).toHex());};
    Require(sha(raw)=="7f130453f402fe782ab06ab3a32e45366ec3dbcf92faf3911ef8e555355fb161","initial_arbor");
    const auto row=Object(request["input"]);
    const auto ticks=Array(row["expected_source_ticks"]);
    auto validate=[](const QJsonObject& value) {
        const auto times=ReadTicks(Array(value["expected_source_ticks"]));
        const auto isi=Doubles(Array(value["isi_s"]));
        Require(value.size()==2 && isi.size()==4,"packet_fields");
        for(int i=0;i<4;++i)
            Require(isi[i]==(times[i]-(i?times[i-1]:0))/20000.,"packet_isi");
    };
    validate(row);
    const auto delays=Array(request["delays"]);
    const double gain=Number(request["gain"]),turnOn=Number(request["turn_on"]),threshold=Number(request["threshold"]);
    Require(request.size()==8 && request["source"]=="stem" && request["preflight"].toBool() &&
            request["center"].toArray()==ticks && delays.size()==4 && delays[3].toInt()==40 &&
            threshold>0 && threshold<1 && gain>=1.6 && gain<=2.4 && turnOn>=.016 && turnOn<=.024,"stem_settings");
    for(int i=0;i<3;++i)Require(int(Count(delays[i],41,12000))>delays[i+1].toInt(),"stem_delay_order");
    const auto marker=model->OperationFailureSequence();
    PacketGraphs::WithStem(model,raw,request,threshold,[&](AxoneArborBindings& arbor,
        UEPtr<NAxoneSegment> stem,const std::vector<PacketGraphs::Line>& lines,const std::function<void()>& check){
    auto& receiver=arbor.receivers.front();
    auto zone=receiver.receiver->GetComponentL<NPulseLTZoneCommon>("LTZone",true);
    auto source=arbor.dataset->GetComponentL<NPulseGeneratorTransit>("Generator1",true);
    QJsonObject study{{"complete",true},{"windows",int(restoring)},{"archive",sha(raw)}};
    {
        const auto identity=NmsdkTools::IdentifyModel(model.Get());
        Require(identity["valid"].toBool(),"stem_model_identity");
        const QJsonObject bundle{
            {"kind","timelearner_stem_development"},{"schema_version",1},
            {"dynamic_checkpoint",false},{"training_attested",false},{"calibration_confirmed",false},
            {"classifier_attested",false},{"archive_base64",QString::fromLatin1(raw.toBase64())},
            {"route",QJsonArray{"Stem.Segment1","Delay1","Delay2","ExcSynapse1"}},
            {"request",request},{"identity",identity}};
        if(restoring){
            // Compare all parameters, child order, caches and links,
            // including the 12 connections made after native import.
            Require(document==bundle,"stem_model_mismatch");
            NmsdkTools::VerifyModelIdentity(document["identity"].toObject(),model.Get());
        }
        check();
        study["model"]=WriteBytes(output,"model.json",QJsonDocument(bundle).toJson(QJsonDocument::Compact));
    }
    if(restoring) {
        const auto stimulus=Object(job["stimulus"]);
        validate(stimulus);
        Packet(arbor,Doubles(stimulus["isi_s"].toArray()));
        Reset(arbor,true);
        check();
        QByteArray trace;
        trace.append("tick,time,source,stem,first0,d10,d20,soma0,first1,d11,d21,soma1,"
                      "first2,d12,d22,soma2,first3,d13,d23,soma3,mean,potential,lt_output,output\n");
        for(unsigned tick=0;tick<=30000;++tick){
            model->Calculate();
            NmsdkTools::RequireNativeOperationsUnchanged(*model,marker);
            std::ostringstream s;
            s.imbue(std::locale::classic());
            s<<std::setprecision(17)<<tick<<','<<environment->GetTime().GetDoubleTime()
             <<','<<Scalar(source->Output.GetData())<<','<<Scalar(stem->Output.GetData());
            for(const auto& line:lines)
                s<<','<<Scalar(line.first->Output.GetData())<<','<<Scalar(line.delay1->Output.GetData())
                 <<','<<Scalar(line.delay2->Output.GetData())<<','<<Scalar(line.soma->SumPotential.GetData());
            s<<','<<zone->GetNeuralPotential()<<','<<zone->Potential.GetData()<<','<<Scalar(zone->Output.GetData())
             <<','<<Scalar(receiver.receiver->Output.GetData())<<'\n';
            trace.append(QByteArray::fromStdString(s.str()));
            environment->IncreaseModelTimeByStep();
        }
        check();
        study["trace"]=WriteBytes(output,"trace.csv",trace);
    }
    Write(output,"complete.json",study);
    });
}

// Fixed 25 pF recipe. The target is the only adjustable training input.
void Branch(const QJsonObject& document,const QString& output,UEPtr<UStorage> storage,
            UEPtr<UEnvironment> environment,UEPtr<UNet> model) {
    auto save=[&](const QString& name,const QJsonObject& value) {
        WriteBytes(output,name,QJsonDocument(value).toJson(QJsonDocument::Compact));
        return value;
    };
    Require(Signed(document)==document,"branch_recipe_digest");
    auto configuration=Object(document["configuration"]);
    {
        auto recipe=document;
        recipe.remove("sha256");
        auto cfg=configuration;
        Require(!(cfg.take("run_id").toString().trimmed().isEmpty()),"branch_cfg");
        cfg.remove("windows");
        auto model=cfg["model"].toObject();
        model.remove("initial_isi");
        cfg["model"]=model;
        recipe["configuration"]=cfg;
        Require(NmsdkTools::CanonicalModelDataSha256(recipe)== QStringLiteral("e796144c2c9099def3066741f9086701857aeb78b95ef09d2a145e265cb126b7"),"branch_NmsdkTools");
        // End the controller before its first search group, as for a cold snapshot.
        auto measurement=configuration["composite_measurement"].toObject();
        measurement["maximum_total_primary_bytes"]=1;
        configuration["composite_measurement"]=measurement;
    }
    auto config=DecodeConfiguredNativeTraining(configuration);

    Require(config.model.branch && config.model.frequencyHz==20000 && config.model.inputs.size()==4,"branch_profile");
    const auto initial=Array(configuration["model"].toObject()["initial_isi"]);
    const auto windows=Array(configuration["windows"]);
    Require(initial.size()==4 && windows.size()==4,"branch_inputs");
    ShortPacket::Packet ticks;
    int previous=0;
    for(int i=0;i<4;++i) {
        const double seconds=Number(initial[i]);
        Require(seconds>0 && seconds<=.026,"interval_range");
        const int tick=previous+int(std::round(seconds*20000));
        const QJsonObject interval{{"begin",tick/20000.-.001},{"end",tick/20000.+.06}};
        Require(seconds==(tick-previous)/20000. && windows[i]==interval,"branch_grid");
        ticks[i]=previous=tick;
    }
    std::vector<ShortPacket::Projection> history;
    auto record=[&]() {
        QJsonArray rows;
        for(const auto& row:history) {
            const auto& x=row.position;
            const auto& step=row.step;
            rows.append(QJsonObject{{"site",row.site},{"peak",row.peakTick},
                {"limiting_panel",row.limitingPanel},{"limiting_tick",row.limitingTick},
                {"projection_tick",row.projectedTick},{"isolated_offset",row.isolatedOffset},
                {"amplitude_error",row.amplitudeError},{"gap",row.gap},
                {"position",QJsonArray{x[0],x[1],x[2]}},{"proposal",QJsonArray{step[0],step[1],step[2]}}});
        }
        save("iterations.json",{{"iterations",rows}});
    };
    QJsonObject fit;
    try {fit=ShortPacketCommand::train("branch",ticks,&history);}
    catch(...) {record();throw;}
    record();
    save("fit.json",fit);
    const auto proposal=fit["request"].toObject();
    PacketGraphs::BuildBranch(document,config,proposal,storage,environment,model,save);
}

// Reuse the production physical-model loader and recorder. The temporary
// envelope is removed on return and never substitutes for the saved model.
int RunBranchModel(const QJsonObject& job,const QString& output,bool freeze) {
    const auto model=Object(job["model"]);
    QJsonObject envelope{{"schema_version",1},{"implementation_id",model["implementation_id"]},
                         {"source_model_data",model}};
    if(freeze) {
        Require(job.size()==3,"branch_freeze_fields");
        envelope["kind"]="timelearner_native_physical_threshold_candidate_job";
        envelope["threshold"]=Number(job["threshold"]);
    } else {
        Require(job.size()==3,"branch_eval_fields");
        const auto pattern=Array(Object(job["stimulus"])["isi_s"]);
        const auto spec=Object(Object(model["configuration"])["model"]);
        Require(spec["branch"].toBool() && spec["frequency_hz"].toInt()==20000 &&
                spec["neuron_class"]=="AxoneReceiverKernel_branch_c25pf_Neuron","branch_physical_profile");
        const auto run=QString("short-packet/")+QUuid::createUuid().toString(QUuid::WithoutBraces);
        const QJsonObject trial{{"run_id",run},{"trial_id",run+"/packet"},{"sample_id","packet"},
            {"label",pattern==Array(spec["initial_isi"])?"target":"foil"},
            {"pattern_hash",NmsdkTools::CanonicalModelDataSha256(pattern)},{"pattern_isi",pattern},
            {"duration",1.5},{"maximum_samples",30001},{"reset_policy","reset_per_trial"},
            {"record_threshold_potential",true}};
        envelope["kind"]="timelearner_native_physical_model_evaluation_job";
        envelope["owner_class"]="NNeuronTimeLearnerBranch";
        envelope["run_id"]=run;
        envelope["maximum_model_ticks"]=50004;
        envelope["coverage_policy"]="per_trial_windows";
        envelope["criterion"]=QJsonObject{{"id","post_anchor_target_whole_window_foil_v1"},
            {"anchor","last_stimulus"},{"begin_offset",0.},{"end_offset",QJsonValue::Null},
            {"reject_target_outside_window",true}};
        envelope["trials"]=QJsonArray{trial};
    }
    QTemporaryFile temp(QDir::tempPath()+"/packet-XXXXXX.json");
    const auto bytes=QJsonDocument(Signed(envelope)).toJson(QJsonDocument::Compact);
    Require(temp.open() && temp.write(bytes)==bytes.size() && temp.flush(),"branch_job_write");
    temp.close();
    return freeze?RunTimeLearnerPhysicalModelExportJob(temp.fileName(),output):
                  RunTimeLearnerPhysicalModelEvaluationJob(temp.fileName(),output);
}

} // namespace

int RunShortPacketJob(const QString& input,const QString& output) {
    try {
        QFile file(input);
        Require(file.open(QIODevice::ReadOnly) && file.size()>0 && file.size()<=64*1024*1024,"packet_job_file");
        auto job=ParseStrictNativeJsonBytes(file.readAll(),64*1024*1024);
        const auto op=job["operation"].toString();
        if(op=="branch-evaluate" || op=="stem-evaluate") {
            Require(job.size()==3,"packet_eval_fields");
            const auto ticks=Array(job.take("ticks"));
            QJsonArray isi;
            int previous=0;
            for(int tick:ReadTicks(ticks)) {
                isi.append((tick-previous)/20000.);
                previous=tick;
            }
            job["stimulus"]=QJsonObject{{"expected_source_ticks",ticks},{"isi_s",isi}};
        }
        if(op=="branch-evaluate" || op=="branch-freeze")
            return RunBranchModel(job,output,op=="branch-freeze");
        Require(((op=="stem" || op=="branch") && job.size()==2) ||
                ((op=="stem-freeze" || op=="stem-evaluate") && job.size()==3),"packet_job_operation");
        return WithFreshModel(20000,[&](auto storage,auto environment,auto model) {
            Require(QDir().mkdir(output),"packet_output_exists");
            auto net=dynamic_pointer_cast<UNet>(model);
            Require(bool(net),"packet_network");
            if(op=="branch")Branch(InitialBranch(Array(job["ticks"])),output,storage,environment,net);
            else Stem(job,output,environment,net);
            return 0;
        });
    } catch(const std::exception& e) {
        std::cerr<<"packet job: "<<e.what()<<std::endl;
        return 2;
    }
}

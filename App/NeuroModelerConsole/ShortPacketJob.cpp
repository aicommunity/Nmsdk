#include "ShortPacketJob.h"
#include "TimeLearnerTransportJob.h"
#include <QTemporaryFile>
#include <QUuid>
#include "TimeLearnerJobSupport.h"
#include "ShortPacketCommand.h"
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
QByteArray Profile(const QString& name) {
    QFile f(":/short-packet/"+name+"-25pf.qz");
    Require(f.open(QIODevice::ReadOnly),"packet_profile_open");
    auto data=qUncompress(f.readAll());
    Require(!data.isEmpty(),"packet_profile_invalid");
    return data;
}

QJsonObject InitialBranch(const QJsonArray& numbers) {
    auto recipe=ParseStrictNativeJsonBytes(Profile("branch"),1024*1024);
    auto cfg=Object(recipe["configuration"]);
    auto model=Object(cfg["model"]);
    QJsonArray isi,windows;
    int previous=0;
    for(int tick:ReadTicks(numbers)) {
        isi.append((tick-previous)/20000.);
        windows.append(QJsonObject{{"begin",tick/20000.-.001},{"end",tick/20000.+.06}});
        previous=tick;
    }
    model["initial_isi"]=isi;
    cfg["model"]=model;
    cfg["windows"]=windows;
    cfg["run_id"]="short-packet/branch";
    recipe["configuration"]=cfg;
    return Signed(recipe);
}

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
    AxoneArborBindings arbor;
    const auto archive=ParseStrictNativeJsonBytes(raw,32*1024*1024);
    const auto marker=model->OperationFailureSequence();
    arbor=NmsdkTools::ImportAxoneArborArchive(archive,*model);
    NmsdkTools::VerifyModelIdentity(archive["graph"].toObject()["identity"].toObject(),model.Get());
    Require(arbor.receivers.size()==1 && arbor.receivers.front().paths.size()==4,
            "short_development_receiver");
    auto& receiver=arbor.receivers.front();
    auto zone=receiver.receiver->GetComponentL<NPulseLTZoneCommon>("LTZone",true);
    auto stem=arbor.tree->GetComponentL<NAxoneSegment>("Stem.Segment1",true);
    auto source=arbor.dataset->GetComponentL<NPulseGeneratorTransit>("Generator1",true);
    Require(bool(zone) && bool(source) && bool(stem) && bool(stem->LTZone) && bool(stem->Soma) &&
            zone->Threshold.GetData()==1. && stem->Soma->FeedbackGain.GetData()==2. &&
            stem->LTZone->Threshold.GetData()==.02,"short_development_rest");
    stem->Soma->FeedbackGain=gain;
    stem->LTZone->Threshold=turnOn;
    zone->Threshold=threshold;
    struct Line {
        UEPtr<NAxoneSegment> first;
        UEPtr<NAxoneDelay> delay1,delay2;
        UEPtr<NPulseSynapseCommon> contact;
        UEPtr<NPulseMembrane> soma;
    };
    std::vector<Line> lines;
    auto requireInput=[](auto target,auto sender){
        std::vector<UCItem> registered;
        target->GetCItem("Input",registered);
        Require(registered.size()==1 && registered.front().Item==sender.Get() &&
                registered.front().Name=="Output" && target->GetNumActiveInputs("Input")==1 &&
                target->Input.GetDataSources().size()==1,"short_development_single_source");
    };
    auto connect=[&](auto target,auto old,auto sender){
        requireInput(target,old);
        const auto dest=target->GetLongName(model.Get());
        Require(model->BreakLink(old->GetLongName(model.Get()),"Output",dest,"Input") &&
                !target->Input.IsConnected() && target->Input.GetDataSources().empty(),
                "short_development_disconnect");
        Require(model->CreateLink(sender->GetLongName(model.Get()),"Output",dest,"Input"),
                "short_development_connect");
        requireInput(target,sender);
    };
    for(const auto& path:receiver.paths){
        auto leaf=dynamic_pointer_cast<NAxoneChainAndDelay>(arbor.tree->GetPortComponent(path.port));
        Require(bool(leaf) && leaf->NumNodes.GetData()==3,"short_development_leaf");
        Line line{leaf->GetComponentL<NAxoneSegment>("Segment1",true),
                  leaf->GetComponentL<NAxoneDelay>("Delay1",true),
                  leaf->GetComponentL<NAxoneDelay>("Delay2",true),
                  receiver.receiver->GetComponentL<NPulseSynapseCommon>(path.membranePath+".ExcSynapse1",true),
                  receiver.receiver->GetComponentL<NPulseMembrane>(path.somaPath,true)};
        auto second=leaf->GetComponentL<NAxoneSegment>("Segment2",true);
        Require(line.first && second && line.delay1 && line.delay2 && line.contact && line.soma,
                "short_development_components");
        const auto count=delays[int(lines.size())].toInt();
        line.delay1->DelayTime=std::nextafter(count/20000.,std::numeric_limits<double>::infinity());
        Require(line.delay1->Build(),"short_development_delay_build");
        connect(line.delay1,line.first,stem);
        connect(line.delay2,second,line.delay1);
        connect(line.contact,leaf,line.delay2);
        lines.push_back(line);
    }

    Reset(arbor,true);
    auto check=[&](){
        Require(zone->Threshold.GetData()==threshold && stem->Soma->FeedbackGain.GetData()==gain &&
                stem->LTZone->Threshold.GetData()==turnOn,"short_development_settings");
        int index=0;
        for(const auto& line:lines){
            requireInput(line.delay1,stem);
            requireInput(line.delay2,line.delay1);
            requireInput(line.contact,line.delay2);
            Require(line.delay1->GetTimeStep()==20000 && line.delay2->GetTimeStep()==20000 &&
                    std::floor(line.delay1->DelayTime.GetData()*20000.)==delays[index++].toInt() &&
                    std::floor(line.delay2->DelayTime.GetData()*20000.)==40.,
                    "short_development_delays");
        }
        NmsdkTools::RequireNativeOperationsUnchanged(*model,marker);
    };
    check();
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
    const auto implementation=document["implementation_id"].toString().toStdString();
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
    config.runId="development/branch-region";
    const bool shared=proposal.contains("shared_resistance"),single=proposal.contains("middle_contacts");
    const int distal=proposal["length"].toInt(),middleSite=proposal["site"].toInt();
    const int firstSite=shared?distal:proposal["tip"].toInt();
    const double tipResistance=shared?proposal["shared_resistance"].toDouble():86e6;
    const double resistance=proposal["resistance"].toDouble(),middle=proposal["middle_scale"].toDouble();
    const double threshold=proposal["threshold"].toDouble(),scale=proposal["distal_scale"].toDouble(),limit=.04;
    config.model.inputs[2].attachment=middleSite;
    if(shared) {
        for(int i=0;i<2;++i) {
            auto& bounds=config.search.bounds.at(i);
            config.model.inputs.at(i).resistance=tipResistance;
            bounds.minimumResistance=bounds.maximumResistance=tipResistance;
        }
    }
    config.model.inputs[0].attachment=firstSite;
    config.model.inputs[1].attachment=distal;
    config.model.allocatedCableLengths={firstSite};
    auto& bounds=config.search.bounds.at(2);
    if(!single)config.model.inputs[2].synapses=2;
    config.model.inputs[2].resistance=resistance;
    bounds.minimumResistance=bounds.maximumResistance=resistance;
    const std::vector<InputParameters> expected={{firstSite,1,tipResistance},{distal,1,shared ? tipResistance : 86e6},{middleSite,single ? 1 : 2,resistance},{1,1,86e6}};
    const auto region=SelectCapacitanceRegion(ProbeRouting::BranchSoloBurst,expected,1);
    Require(region.first==middleSite+1 && region.last==distal,"branch_region");
    std::map<std::string,double> scales;
    for(int k=2;k<=distal;++k)scales.emplace("Dendrite1_"+std::to_string(k),k<region.first?middle:scale);
    struct Graph {
        UEPtr<UStorage> storage;
        UEPtr<UEnvironment> environment;
        UEPtr<NPulseNeuron> sourceNeuron;
        UEPtr<NDatasetMatrix> sourceDataset;
    QJsonObject CurrentIdentity() const
    {
        auto generator=sourceDataset->GetComponentL<NPulseGeneratorTransit>("Generator1",true);
        return NmsdkTools::IdentifyModel(UEPtr<UContainer>(sourceNeuron.Get()),{{&generator->Output,"burst"}});
    }
};
    Graph f{storage,environment};
    for(const auto& item:document["profile_archives"].toArray()) {
        auto profile=item.toObject();
        NmsdkTools::PrepareModelArchive(profile,f.storage,f.environment,
            profile["metadata"].toObject()["implementation_id"].toString());
    }
    auto owner=dynamic_pointer_cast<NNeuronTimeLearnerBranch>(f.storage->TakeObject("NNeuronTimeLearnerBranch"));
    Require(bool(owner),"branch_owner");owner->Name="TrainingOwner";
    UEPtr<UContainer> part=owner;
    Require(model->AddComponent(part)!=ForbiddenId,"branch_model");owner->SetGlobalTimeStep(20000);
    owner->ControllerVersion=2;owner->CalculateMode=0;owner->StructureBuildMode=1;
    owner->SyncCapacitanceTrim=0;owner->EnablePostTrainTuning=false;owner->AutoCalibrateFixedLTZThreshold=false;
    owner->ControllerConfiguration=QJsonDocument(EncodeConfiguredNativeTraining(config)).toJson(QJsonDocument::Compact).toStdString();
    owner->IsNeedToTrain=false;owner->Build();owner->Init();model->Init();model->Reset();
    Require(bool(owner->ConfiguredModelInitialized.GetData()),"branch_owner");
    f.sourceNeuron=owner->GetComponentL<NPulseNeuron>("Neuron",true);
    f.sourceDataset=owner->GetComponentL<NDatasetMatrix>("DatasetMatrix",true);
    Require(bool(f.sourceNeuron),"branch_f");Require(bool(f.sourceDataset),"branch_f");
    const auto before=save("initial.json",f.CurrentIdentity());
    Require(bool(before["valid"].toBool()),"branch_before");
    Require(owner->ReadNativeParameters()==expected,"branch_owner");
    owner->BeginNativeTraining(MakeConfiguredNativeTrainingPlan(config));owner->IsNeedToTrain=false;
    const auto& controller=owner->NativeTrainingController();
    Require(controller.State()==NativeTrainingState::Finished,"branch_controller");
    Require(bool(controller.ObservedPackets().empty()),"branch_controller");
    const auto baseline=owner->CaptureBoundNativeCapacitanceBaseline();
    Require(baseline["schema_version"]==QJsonValue(2),"branch_baseline");
    Require(f.CurrentIdentity()==before,"branch_f");
    save("ready.json",{{"revision",before["sha256"]},{"scale",scale},{"threshold",threshold},{"middle",middle},{"limit",limit},
                       {"controller_observations",0},{"baseline",baseline["sha256"]}});
    auto probe=[&](const QJsonObject& identity,bool middlePath,QJsonArray& samples) {
        const int active=middlePath ? 2 : 0;
        NativeProbeRequest req;
        req.routing=ProbeRouting::BranchSoloBurst;req.activeInput=active;req.inputId=middlePath ? "input2" : "input0";
        req.protocolRevision=middlePath ? "branch-middle-correction-v1" : "branch-distal-capacitance-boundary-v1";
        req.baseModelRevision=identity["sha256"].toString().toStdString();
        req.expectedInputIsi=config.model.initialIsi;
        auto generator=f.sourceDataset->GetComponentL<NPulseGeneratorTransit>("Generator1",true);
        Require(bool(generator),"branch_generator");
        NmsdkTools::ModelRevisionObserver observer;
        auto revision=[&](bool full) {
            return observer.Read(f.sourceNeuron,{{&generator->Output,"burst"}},full).toStdString();
        };
        req.readModelRevision=[&]{return revision(false);};
        req.readFullModelRevision=[&]{return revision(true);};
        QJsonArray isi;
        for(double interval:req.expectedInputIsi)isi.append(interval);
        auto& spec=req.specification;
        spec.runId=middlePath ? "middle-correction" : "distal-region-boundary";spec.trialId=spec.runId+"/first";spec.sampleId=config.sampleId;
        spec.patternHash=NmsdkTools::CanonicalModelDataSha256(isi).toStdString();
        spec.end=.1;spec.maximumSampleGap=.00005;spec.maximumSamples=2001;
        spec.stimulusProfile=config.stimulusProfile;
        spec.expectedStimulusIds={"pulse0","pulse1","pulse2","pulse3"};
        if(middlePath)spec.windows={{"input2",0,0.,.061,"pulse2"}};
        else spec.windows={{"input0",0,0.,.061,"pulse0"}};
        req.onSample=[&](const NativeProbeSample& x) {
            if(x.potentials.size()!=1)throw std::runtime_error("region_unexpected_soma_count");
            samples.append(QJsonArray{x.time,x.stimulus,x.potentials.front()});
        };
        save(middlePath ? "middle-issued.json" : "issued.json",{{"base",identity["sha256"]},{"active_input",active},{"max_samples",2001}});
        owner->QueueNativeProbe(std::move(req));
        std::optional<NativeProbeResult> consumed;
        for(int tick=0;tick<2001 && !consumed;++tick) {
            model->Calculate();f.environment->IncreaseModelTimeByStep();
            consumed=owner->TakeNativeProbeResult();
        }
        QJsonArray reasons;
        if(consumed)for(const auto& reason:consumed->reasons)reasons.append(QString::fromStdString(reason));
        save(middlePath ? "middle.json" : "boundary.json",{{"samples",samples},{"reasons",reasons},{"consumed",bool(consumed)}});
        Require(bool(consumed),"branch_consumed");
        Require(consumed->status==NativeProbeStatus::Completed,"branch_consumed");
        Require(bool(consumed->observation && consumed->observation->complete),"branch_consumed");
        Require(samples.size()==2001,"branch_samples");
        Require(f.CurrentIdentity()==identity,"branch_f");
    };
    QJsonArray samples;
    probe(before,false,samples);
    const auto edit=owner->ApplyNativeCapacitanceScale(baseline,scales,limit);
    Require(edit.status==NativeEditStatus::Applied,"branch_edit");
    const auto after=save("changed.json",f.CurrentIdentity());
    Require(after["sha256"]!=before["sha256"],"branch_after");
    std::string id;
    const auto correction=ParseNativeCapacitanceState(
        QJsonDocument(owner->OwnedNativeCapacitanceState()).toJson(QJsonDocument::Compact).toStdString(),id);
    Require(id==after["sha256"].toString().toStdString(),"branch_id");
    Require(owner->ReadNativeParameters()==expected,"branch_owner");
    const auto solo=save("solo.json",CaptureNativePhysicalModelDataAtBoundary(*owner,
        config,controller,expected,2,0,1,implementation,&correction));
    Require(bool(solo["data_only"].toBool() && solo["certificate"].isNull()),"branch_solo");
    const auto restored=PrepareNativePhysicalModelData(solo,f.storage,f.environment,implementation);
    Require(restored->capacitanceState==owner->OwnedNativeCapacitanceState(),"branch_restored");
    Require(restored->modelRevision==id,"branch_restored");Require(restored->parameters==expected,"branch_restored");
    const auto recognition=save("recognition.json",ConvertNativeSoloPhysicalModelDataToRecognition(
        solo,{}, {},f.storage,f.environment,implementation));
    {
        // The proposed development threshold must never enter calibration DATA.
        const auto frozen=PrepareNativeFrozenPhysicalModelData(recognition,f.storage,f.environment,implementation);
        Require(frozen->parameters==expected,"branch_frozen");
        Require(frozen->modelRevision==recognition["model_revision"].toString().toStdString(),"branch_frozen");
        Require(!(recognition.contains("threshold")),"branch_recognition");
        const auto metadata=recognition["neuron"].toObject()["metadata"].toObject();
        Require(metadata["calibration"].toObject()["threshold"]==QJsonValue(1.),"branch_metadata");
        Require(!(frozen->calibrationConfirmed),"branch_frozen");
        Require(f.CurrentIdentity()==after,"branch_f");
        {
            Require(samples.size()==2001,"branch_samples");
            Require(bool(controller.ObservedPackets().empty()),"branch_controller");
            const auto candidate=save("candidate.json",CreateNativePhysicalThresholdCandidate(
                recognition,threshold,f.storage,f.environment,implementation));
            const auto checked=PrepareNativeFrozenPhysicalModelData(candidate,f.storage,f.environment,implementation);
            Require(checked->parameters==expected,"branch_checked");
            Require(checked->modelRevision==candidate["model_revision"].toString().toStdString(),"branch_checked");
            Require(candidate["threshold"].toDouble()==threshold,"branch_candidate");
            Require(!(checked->calibrationConfirmed),"branch_checked");
            Require(f.CurrentIdentity()==after,"branch_f");
        }
        save("complete.json",{{"samples",samples.size()},{"presentations_before_edit",1},
            {"presentations_after_edit",0},{"threshold",1.},{"certificate",false},
            {"calibration_confirmed",false},{"solo_revision",solo["model_revision"]},
            {"recognition_revision",recognition["model_revision"]}});
    }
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

// Measurements on actual P5 descendants, not synthetic multi-receiver fixtures.
#include "AxoneArborGrowthPlan.h"
#include "TimeLearner/AxoneArborAttachment.h"
#include "NAxoneSegment.h"
namespace {
QJsonObject GrowthPrototype(const std::string& id){
    return Json(Read(QDir(QString::fromUtf8(NMSDK_AXONE_CORPUS_ROOT)).filePath(
        TransferBase+"P8/trained-arbor-growth-source-v1/"+QString::fromStdString(id)+".json")));
}
TEST(AxoneArborGrowthPlan,AllFiftyHostsRetainAllTenOutcomeKinds){
    unsigned count=0;for(const auto& id:AllSpanLocalM4CaseIds()){
        const auto c=GrowthPrototype(id);NmsdkTests::AxoneArborGrowthPlan::Source(c);
        NmsdkTests::AxoneArborGrowthPlan::Design(c,TransferPrototype(id));++count;
    }EXPECT_EQ(count,50u);
}
TEST(AxoneArborGrowthPlan,SourceCannotExecute){
    EXPECT_THROW(NmsdkTests::AxoneArborGrowthPlan::Runtime(GrowthPrototype("span25_uniform_managed")),std::runtime_error);
}
TEST(AxoneArborGrowthPlan,RuntimeFlagCannotSupplyActualParents){
    auto c=GrowthPrototype("span25_uniform_managed");c["kind"]="axone_trained_arbor_growth_condition";c["runtime_execution_allowed"]=true;
    EXPECT_THROW(NmsdkTests::AxoneArborGrowthPlan::Runtime(c),std::runtime_error);
}
TEST(AxoneArborGrowthPlan,DifferentDurationCannotBecomeADonor){
    auto c=GrowthPrototype("span25_uniform_managed");auto donors=c["donor_ids"].toArray();donors[0]="span50_uniform_managed";c["donor_ids"]=donors;
    EXPECT_THROW(NmsdkTests::AxoneArborGrowthPlan::Design(c,TransferPrototype("span25_uniform_managed")),std::runtime_error);
}
TEST(AxoneArborGrowthPlan,CannotSkipTheIntermediateRetentionWindows){
    auto c=GrowthPrototype("span25_uniform_managed");c["windows_per_condition"]=5;
    EXPECT_THROW(NmsdkTests::AxoneArborGrowthPlan::Design(c,TransferPrototype("span25_uniform_managed")),std::runtime_error);
}
TEST(AxoneArborGrowthPlan,CannotReplaceAnInputByOneUlp){
    auto c=GrowthPrototype("span25_uniform_managed");auto isi=c["source_isi_s"].toArray();
    isi[0]=std::nextafter(isi[0].toDouble(),std::numeric_limits<double>::infinity());c["source_isi_s"]=isi;
    EXPECT_THROW(NmsdkTests::AxoneArborGrowthPlan::Design(c,TransferPrototype("span25_uniform_managed")),std::runtime_error);
}

class AxoneTrainedArborGrowth:public AxoneTrainedArborTransfer {
protected:
    unsigned growthWindows=0,growthReceiverWindows=0;
    QJsonArray growthIndex;
    AxoneArborReadoutRequest GrowthRequest(const AxoneArborBindings& arbor,const QJsonObject& c,const std::string& name){
        AxoneArborReadoutRequest q;q.runId=GetParam();q.trialId=name;q.sourceIsi=Isi(QJsonObject{{"isi_s",c["source_isi_s"]}});
        q.endTick=EndTick;q.maximumSamples=EndTick+1;
        for(const auto& tick:c["expected_source_ticks"].toArray())q.expectedSourceTicks.push_back(unsigned(tick.toInt()));
        auto generator=arbor.dataset->GetComponentL<NPulseGeneratorTransit>("Generator1",true);Need(bool(generator),"growth_ordinary_source_missing");
        q.expectedTreeSha256=NmsdkTools::IdentifyModel(arbor.tree.Get(),{{&generator->Output,"source"}})["sha256"].toString().toStdString();
        const auto description=NmsdkTools::InspectAxoneArborBindings(arbor)["receivers"].toArray();
        Need(description.size()==int(arbor.receivers.size()),"growth_complete_receiver_inventory");
        for(std::size_t i=0;i<arbor.receivers.size();++i){const auto& receiver=arbor.receivers[i];
            const auto paths=description[int(i)].toObject()["paths"].toArray();NmsdkTools::ModelBoundarySources ports;
            Need(paths.size()==4 && receiver.paths.size()==4,"growth_actual_M_changed");
            for(int p=0;p<4;++p){const auto& path=receiver.paths[std::size_t(p)];
                const UIProperty* sourcePort=paths[p].toObject()["source_endpoint"]==QJsonValue("tree_output")?
                    static_cast<const UIProperty*>(&arbor.tree->Output):static_cast<const UIProperty*>(&arbor.tree->GetPortComponent(path.port)->Output);
                ports[sourcePort]=QString::fromStdString(path.id);}
            q.expectedReceiverSha256.push_back(NmsdkTools::IdentifyModel(receiver.receiver.Get(),ports)["sha256"].toString().toStdString());
        }return q;
    }
    std::vector<QByteArray> GrowthWindow(const AxoneArborBindings& arbor,const QJsonObject& c,const std::string& name,
        const std::string& purpose,NmsdkTests::AxoneStudyArtifacts& files,AxoneArborSandbox* sandbox=nullptr){
        if(sandbox)sandbox->BeginWindow(EndTick+1);else{env->GetTime().SetTime(0);model->Reset();}
        auto q=GrowthRequest(arbor,c,name);std::vector<std::ostringstream> streams(arbor.receivers.size());unsigned observed=0;
        for(auto& stream:streams){stream.imbue(std::locale::classic());stream<<std::setprecision(17)
            <<"tick,time,source,path1,path2,path3,path4,soma1,soma2,soma3,soma4,decision,output\n";}
        q.onSample=[&](const AxoneArborSample& sample){
            Need(sample.tick==observed++ && sample.receivers.size()==streams.size(),"growth_sample_inventory");
            for(std::size_t i=0;i<streams.size();++i){const auto& r=sample.receivers[i];auto& stream=streams[i];
                Need(r.id==arbor.receivers[i].id && r.terminals.size()==4 && r.somas.size()==4 &&
                    std::isfinite(sample.time) && std::isfinite(sample.source) && std::isfinite(r.decisionPotential) && std::isfinite(r.neuronOutput),
                    "growth_nonfinite_or_reordered_receiver");
                stream<<sample.tick<<','<<sample.time<<','<<sample.source;
                for(double v:r.terminals){Need(std::isfinite(v),"growth_nonfinite_terminal");stream<<','<<v;}
                for(double v:r.somas){Need(std::isfinite(v),"growth_nonfinite_soma");stream<<','<<v;}
                stream<<','<<r.decisionPotential<<','<<r.neuronOutput<<'\n';}
        };
        AxoneArborReadout readout;readout.Begin(arbor,q);const auto marker=arbor.network->OperationFailureSequence();
        for(unsigned tick=0;tick<=EndTick;++tick){if(sandbox)sandbox->Calculate();else model->Calculate();
            Need(!arbor.network->HasOperationFailureSince(marker) && readout.Observe(),"growth_calculation_or_capture_failed");
            if(sandbox)sandbox->AdvanceTime();else env->IncreaseModelTimeByStep();}
        const auto result=readout.Finish();Need(result.captureComplete && result.samples==EndTick+1 && observed==EndTick+1 &&
            result.receivers.size()==arbor.receivers.size(),"growth_incomplete_window");
        CheckSource(QJsonObject{{"expected_source_ticks",c["expected_source_ticks"]}},result.sourceEvents);
        QJsonArray traces,receivers;std::vector<QByteArray> raw;
        for(std::size_t i=0;i<streams.size();++i){raw.push_back(QByteArray::fromStdString(streams[i].str()));
            const auto trace=files.Write(name+"-"+arbor.receivers[i].id+".csv",raw.back());traces.append(QJsonObject{
                {"id",QString::fromStdString(arbor.receivers[i].id)},{"trace",trace}});
            const auto& r=result.receivers[i];QJsonArray terminals;for(const auto& events:r.terminalEvents)terminals.append(Events(events));
            receivers.append(QJsonObject{{"id",QString::fromStdString(r.id)},{"model_before",r.modelBefore},{"model_after",r.modelAfter},
                {"terminal_events",terminals},{"neuron_events",Events(r.neuronEvents)}});}
        const auto events=files.Json(name+"-events.json",QJsonObject{{"source_events",Events(result.sourceEvents)},
            {"tree_before",result.treeBefore},{"tree_after",result.treeAfter},{"receivers",receivers}});
        QJsonObject row{{"id",QString::fromStdString(name)},{"purpose",QString::fromStdString(purpose)},
            {"receiver_count",int(arbor.receivers.size())},{"samples",int(result.samples)},{"events",events},{"traces",traces}};
        if(sandbox){const auto window=sandbox->FinishWindow();Need(window["complete"].toBool(),"growth_private_window_incomplete");
            row["sandbox"]=files.Json(name+"-sandbox.json",window);}
        growthIndex.append(row);++growthWindows;growthReceiverWindows+=unsigned(arbor.receivers.size());return raw;
    }
    void GrowthCheckpoint(const AxoneArborBindings& arbor,const QJsonObject& c,const std::vector<QByteArray>& baseline,
        NmsdkTests::AxoneStudyArtifacts& files){
        const auto name="checkpoint"+std::to_string(arbor.receivers.size());env->GetTime().SetTime(0);model->Reset();
        const auto archive=NmsdkTools::ExportAxoneArborArchive(arbor);files.Json(name+"-archive.json",archive);
        AxoneArborSandbox sandbox;sandbox.Load(archive,arbor);
        const auto replay=GrowthWindow(sandbox.Bindings(),c,name,"cold_private_checkpoint",files,&sandbox);
        Need(sandbox.WorkingUnchanged() && sandbox.Clear(),"growth_private_replay_changed_working_root");
        Need(replay==baseline,"growth_cold_replay_changed_receiver_trace");
    }
};
TEST_P(AxoneTrainedArborGrowth,RetainsEveryOldTraceAcrossActualPreparedAttachmentsAndRollback){
    NmsdkTests::AxoneStudyArtifacts files("AxoneTrainedArborGrowth/"+GetParam());
    QJsonObject summary{{"kind","axone_trained_arbor_growth_observation"},{"schema_version",1},{"id",QString::fromStdString(GetParam())},
        {"complete",false},{"new_training",false},{"classification_evaluated",false},{"old_training_attestation_reused",false}};
    try{
        Need(std::getenv("COMPUTERNAME") && std::string(std::getenv("COMPUTERNAME"))=="AQUA3060","growth_server15_required");
        const QDir root(QString::fromUtf8(NMSDK_AXONE_CORPUS_ROOT));
        const auto c=Json(Read(root.filePath(TransferBase+"P8/trained-arbor-growth-v1/"+QString::fromStdString(GetParam())+".json")));
        NmsdkTests::AxoneArborGrowthPlan::Runtime(c);NmsdkTests::AxoneArborGrowthPlan::Design(c,TransferPrototype(GetParam()));
        Need(c["id"]==QString::fromStdString(GetParam()),"growth_wrong_condition");files.Json("condition.json",c);
        const QDir data(c["data_root"].toString());const auto training=c["training_bindings"].toObject(),transfers=c["transfer_bindings"].toObject();
        std::map<QString,QJsonObject> networks,prepared;QJsonArray parents;
        for(auto it=training.begin();it!=training.end();++it){const auto id=it.key();const auto p=it.value().toObject(),t=transfers[id].toObject();
            ClosedPointer(data,p["native_pointer"].toObject(),true);ClosedPointer(data,p["analysis_pointer"].toObject(),false);
            ClosedPointer(data,t["native_pointer"].toObject(),true);ClosedPointer(data,t["analysis_pointer"].toObject(),false);
            const auto networkRaw=ParentPayload(data,p["archive"].toObject()),reportRaw=ParentPayload(data,p["training_report"].toObject());
            const auto network=Json(networkRaw),report=Json(reportRaw);const auto arborRaw=ParentPayload(data,t["arbor_archive"].toObject());
            const auto arbor=Json(arborRaw);
            Need(report["run_id"]==id && report["training_complete"]==p["training_complete"] && report["state"]==p["training_state"] &&
                report["actual_presentations"]==p["training_presentations"] && network["lineage"].toObject()["training_report_sha256"]==Sha(reportRaw) &&
                arbor["graph"]==network["graph"] && arbor["class_definitions"]==network["class_definitions"] &&
                arbor["image_definitions_sha256"]==network["image_definitions_sha256"],"growth_actual_parent_lineage_changed");
            files.Write(id.toStdString()+"-training.json",reportRaw);files.Write(id.toStdString()+"-network.json",networkRaw);
            files.Write(id.toStdString()+"-prepared-arbor.json",arborRaw);networks.emplace(id,network);prepared.emplace(id,arbor);
            parents.append(QJsonObject{{"id",id},{"training_complete",p["training_complete"]},{"training_state",p["training_state"]}});
        }
        ColdImport(networks.at(QString::fromStdString(GetParam())));auto current=NmsdkTools::BindSingleReceiverAxoneArbor(b,"r1");
        QJsonArray actualIsi;for(int i=0;i<b.dataset->MatrixData.GetRows();++i)actualIsi.append(b.dataset->MatrixData(i,0));
        Need(NmsdkTests::AxoneLocalEvaluationPlan::SameNumbers(actualIsi,c["source_isi_s"]),"growth_host_source_changed");
        const auto topology=NAxoneTreeChain::ParseTopology(current.tree->Topology.GetData());std::string parentSection;
        for(const auto& section:topology.sections)if(section.parent.empty()){Need(parentSection.empty(),"growth_multiple_host_roots");parentSection=section.id;}
        Need(!parentSection.empty() && current.tree->GetComponentL<NAxoneSegment>(parentSection+".Segment1",true),"growth_missing_original_segment");
        auto baseline=GrowthWindow(current,c,"initial","initial_host",files);GrowthCheckpoint(current,c,baseline,files);
        const auto donors=c["donor_ids"].toArray();
        for(unsigned number=2;number<=16;++number){const auto name="attach"+std::to_string(number);
            AxoneArborAttachmentConfig q;q.runId=GetParam();q.prefix="P"+std::to_string(number);q.parentSection=parentSection;q.attachSegment=1;
            q.receiverName="GrowthNeuron"+std::to_string(number);q.receiverId="r"+std::to_string(number);q.preparedArchive=prepared.at(donors[int(number-2)].toString());
            env->GetTime().SetTime(0);model->Reset();const auto before=NmsdkTools::IdentifyModel(model.Get());
            q.onArchive=[&](const std::string& stage,const QJsonObject& archive){files.Json(name+"-fault-"+stage+"-archive.json",archive);};
            q.onSectionInstalled=[](std::size_t i){if(i==0)throw std::runtime_error("growth_declared_first_section_failure");};
            const auto rollback=AxoneArborAttachment::Apply(current,q);files.Json(name+"-rollback.json",rollback.report);
            Need(!rollback.attached && rollback.physicalRollbackVerified && !rollback.recoveryRequired &&
                NmsdkTools::IdentifyModel(model.Get())==before,"growth_physical_rollback_not_proved");
            files.Json(name+"-rollback-after-archive.json",NmsdkTools::ExportAxoneArborArchive(current));
            Need(GrowthWindow(current,c,name+"-rollback","physical_rollback_replay",files)==baseline,"growth_rollback_changed_old_trace");
            env->GetTime().SetTime(0);model->Reset();q.onSectionInstalled={};
            q.onArchive=[&](const std::string& stage,const QJsonObject& archive){files.Json(name+"-"+stage+"-archive.json",archive);};
            const auto installed=AxoneArborAttachment::Apply(current,q);files.Json(name+"-attachment.json",installed.report);
            Need(installed.attached && !installed.recoveryRequired && installed.bindings.receivers.size()==number,"growth_attachment_failed");
            current=installed.bindings;auto next=GrowthWindow(current,c,name,"after_attachment",files);
            Need(next.size()==baseline.size()+1,"growth_new_receiver_missing");
            for(std::size_t i=0;i<baseline.size();++i)Need(next[i]==baseline[i],"growth_existing_receiver_trace_changed");baseline=std::move(next);
            if(number==2 || number==4 || number==8 || number==16)GrowthCheckpoint(current,c,baseline,files);
        }
        Need(growthWindows==36 && growthReceiverWindows==287,"growth_actual_window_inventory");
        summary["parents"]=parents;summary["donor_order"]=donors;summary["windows"]=int(growthWindows);
        summary["receiver_windows"]=int(growthReceiverWindows);summary["samples_per_window"]=int(EndTick+1);
        summary["all_old_traces_preserved"]=true;summary["physical_rollback_replays"]=15;summary["cold_private_replays"]=5;
        summary["index"]=growthIndex;summary["complete"]=true;files.Finish(summary);
    }catch(const std::exception& error){summary["reason"]=error.what();summary["index"]=growthIndex;
        summary["windows"]=int(growthWindows);summary["receiver_windows"]=int(growthReceiverWindows);files.Finish(summary);FAIL()<<error.what();}
}
INSTANTIATE_TEST_SUITE_P(P8TrainedGrowth,AxoneTrainedArborGrowth,::testing::ValuesIn(AllSpanLocalM4CaseIds()),
    [](const ::testing::TestParamInfo<std::string>& info){return info.param;});
}

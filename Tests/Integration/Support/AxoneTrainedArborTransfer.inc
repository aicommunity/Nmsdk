// Reuse the established artifact codec, cold importer and parent-pointer reader.
// Every runtime case must be bound to a real P5 outcome before this can run.
#include "AxoneArborTransferPlan.h"
#include "TimeLearner/AxoneArborArchive.h"
#include "TimeLearner/AxoneArborReadout.h"
#include "TimeLearner/AxoneArborSandbox.h"
namespace {
const QString TransferBase="Bin/Configs/SpikeSamples/StructTrain/AxoneTimeLearner/";
QJsonObject TransferPrototype(const std::string& id){
    return Json(Read(QDir(QString::fromUtf8(NMSDK_AXONE_CORPUS_ROOT)).filePath(
        TransferBase+"P8/trained-arbor-transfer-source-v1/"+QString::fromStdString(id)+".json")));
}
TEST(AxoneArborTransferPlan, DeclaresAllFiftyOutcomesWithExactHistoricalInputs){
    const QDir root(QString::fromUtf8(NMSDK_AXONE_CORPUS_ROOT));
    ASSERT_EQ(AllSpanLocalM4CaseIds().size(),50u);
    for(const auto& id:AllSpanLocalM4CaseIds()){
        const auto c=TransferPrototype(id);const auto training=Json(Read(root.filePath(TransferBase+"P5/all-spans-local-m4-source-v1/"+QString::fromStdString(id)+".json")));
        const auto corpus=Json(Read(root.filePath(TransferBase+"P6/main-inputs-v1/span"+QString::number(c["span_ms"].toInt())+"_f20000.json")));
        NmsdkTests::AxoneArborTransferPlan::Source(c);NmsdkTests::AxoneArborTransferPlan::Design(c,training,corpus);
    }
}
TEST(AxoneArborTransferPlan, SourceDeclarationCannotExecute){
    EXPECT_THROW(NmsdkTests::AxoneArborTransferPlan::Runtime(TransferPrototype("span25_uniform_managed")),std::runtime_error);
}
TEST(AxoneArborTransferPlan, ATrueFlagCannotSupplyMissingTrainingParents){
    auto c=TransferPrototype("span25_uniform_managed");c["runtime_execution_allowed"]=true;c["kind"]="axone_trained_arbor_transfer_condition";
    EXPECT_THROW(NmsdkTests::AxoneArborTransferPlan::Runtime(c),std::runtime_error);
}
TEST(AxoneArborTransferPlan, RejectsAnInputVectorCopiedFromAnotherDuration){
    const QDir root(QString::fromUtf8(NMSDK_AXONE_CORPUS_ROOT));auto c=TransferPrototype("span25_uniform_managed");
    const auto training=Json(Read(root.filePath(TransferBase+"P5/all-spans-local-m4-source-v1/span25_uniform_managed.json")));
    const auto corpus=Json(Read(root.filePath(TransferBase+"P6/main-inputs-v1/span25_f20000.json")));
    c["source_isi_s"]=TransferPrototype("span50_uniform_managed")["source_isi_s"];
    EXPECT_THROW(NmsdkTests::AxoneArborTransferPlan::Design(c,training,corpus),std::runtime_error);
}
TEST(AxoneArborTransferPlan, CannotSilentlyDropNegativeTrainingOutcomes){
    const QDir root(QString::fromUtf8(NMSDK_AXONE_CORPUS_ROOT));auto c=TransferPrototype("span25_uniform_managed");
    const auto training=Json(Read(root.filePath(TransferBase+"P5/all-spans-local-m4-source-v1/span25_uniform_managed.json")));
    const auto corpus=Json(Read(root.filePath(TransferBase+"P6/main-inputs-v1/span25_f20000.json")));
    c["include_failed_training"]=false;
    EXPECT_THROW(NmsdkTests::AxoneArborTransferPlan::Design(c,training,corpus),std::runtime_error);
}

class AxoneTrainedArborTransfer:public AxoneMainEvaluation {
protected:
    std::ostringstream transferCsv;
    void StartTransferCsv(){transferCsv.str("");transferCsv.clear();transferCsv.imbue(std::locale::classic());
        transferCsv<<std::setprecision(17)<<"tick,time,source,path1,path2,path3,path4,soma1,soma2,soma3,soma4,decision,output\n";}
    void Row(unsigned tick,double time,double source,const std::vector<double>& terminals,const std::vector<double>& somas,double decision,double output){
        Need(terminals.size()==4 && somas.size()==4 && std::isfinite(time) && std::isfinite(source) &&
            std::isfinite(decision) && std::isfinite(output),"arbor_transfer_sample_dimensions");
        transferCsv<<tick<<','<<time<<','<<source;for(double v:terminals){Need(std::isfinite(v),"arbor_transfer_terminal_nonfinite");transferCsv<<','<<v;}
        for(double v:somas){Need(std::isfinite(v),"arbor_transfer_soma_nonfinite");transferCsv<<','<<v;}
        transferCsv<<','<<decision<<','<<output<<'\n';
    }
    AxoneArborReadoutRequest TransferRequest(const AxoneArborBindings& arbor,const QJsonObject& condition,const std::string& trial){
        AxoneArborReadoutRequest q;q.runId=GetParam();q.trialId=trial;q.sourceIsi=Isi(QJsonObject{{"isi_s",condition["source_isi_s"]}});
        for(const auto& tick:condition["expected_source_ticks"].toArray())q.expectedSourceTicks.push_back(unsigned(tick.toInt()));
        q.endTick=EndTick;q.maximumSamples=EndTick+1;auto generator=arbor.dataset->GetComponentL<NPulseGeneratorTransit>("Generator1",true);
        Need(bool(generator) && arbor.receivers.size()==1,"arbor_transfer_closed_single_receiver");
        q.expectedTreeSha256=NmsdkTools::IdentifyModel(arbor.tree.Get(),{{&generator->Output,"source"}})["sha256"].toString().toStdString();
        const auto paths=NmsdkTools::InspectAxoneArborBindings(arbor)["receivers"].toArray()[0].toObject()["paths"].toArray();
        NmsdkTools::ModelBoundarySources ports;for(std::size_t p=0;p<arbor.receivers[0].paths.size();++p){const auto& path=arbor.receivers[0].paths[p];
            const UIProperty* property=paths[int(p)].toObject()["source_endpoint"]==QJsonValue("tree_output")?
                static_cast<const UIProperty*>(&arbor.tree->Output):static_cast<const UIProperty*>(&arbor.tree->GetPortComponent(path.port)->Output);
            ports[property]=QString::fromStdString(path.id);}
        q.expectedReceiverSha256.push_back(NmsdkTools::IdentifyModel(arbor.receivers[0].receiver.Get(),ports)["sha256"].toString().toStdString());return q;
    }
    std::string SingleTrace(const AxoneArborReadoutRequest& joint,NmsdkTests::AxoneStudyArtifacts& files){
        env->GetTime().SetTime(0);model->Reset();StartTransferCsv();AxoneNativeReadoutRequest q;
        q.runId=GetParam();q.trialId="single";q.sourceIsi=joint.sourceIsi;q.endTick=EndTick;q.maximumSamples=EndTick+1;
        q.expectedTreeSha256=joint.expectedTreeSha256;q.expectedReceiverSha256=joint.expectedReceiverSha256[0];
        q.onSample=[this](const AxoneNativeSample& sample){Row(sample.tick,sample.time,sample.source,sample.terminals,sample.somas,sample.decisionPotential,sample.neuronOutput);};
        AxoneNativeReadout readout;readout.Begin(b,q);Calculate([&]{return readout.Observe();});const auto result=readout.Finish();
        Need(result.captureComplete && result.samples==EndTick+1,"arbor_transfer_single_capture_incomplete");
        files.Json("single-events.json",QJsonObject{{"source_events",Events(result.sourceEvents)},{"neuron_events",Events(result.neuronEvents)},
            {"tree_before",result.treeModelIdentity},{"tree_after",result.treeModelIdentityAfter},
            {"receiver_before",result.receiverModelIdentity},{"receiver_after",result.receiverModelIdentityAfter}});
        const auto raw=transferCsv.str();files.Write("single.csv",QByteArray::fromStdString(raw));return raw;
    }
    std::string JointTrace(const AxoneArborBindings& arbor,AxoneArborReadoutRequest q,NmsdkTests::AxoneStudyArtifacts& files,
        const std::string& name,AxoneArborSandbox* sandbox=nullptr){
        if(sandbox)sandbox->BeginWindow(EndTick+1);else{env->GetTime().SetTime(0);model->Reset();}
        StartTransferCsv();q.onSample=[this](const AxoneArborSample& sample){Need(sample.receivers.size()==1,"arbor_transfer_recipient_count");
            const auto& r=sample.receivers[0];Row(sample.tick,sample.time,sample.source,r.terminals,r.somas,r.decisionPotential,r.neuronOutput);};
        AxoneArborReadout readout;readout.Begin(arbor,q);
        for(unsigned tick=0;tick<=EndTick;++tick){if(sandbox)sandbox->Calculate();else model->Calculate();
            Need(readout.Observe(),"arbor_transfer_joint_observation_failed");if(sandbox)sandbox->AdvanceTime();else env->IncreaseModelTimeByStep();}
        const auto result=readout.Finish();Need(result.captureComplete && result.samples==EndTick+1 && result.receivers.size()==1,
            "arbor_transfer_joint_capture_incomplete");
        if(sandbox){const auto window=sandbox->FinishWindow();files.Json(name+"-sandbox.json",window);Need(window["complete"].toBool(),"arbor_transfer_private_window_incomplete");}
        files.Json(name+"-events.json",QJsonObject{{"source_events",Events(result.sourceEvents)},
            {"neuron_events",Events(result.receivers[0].neuronEvents)},{"tree_before",result.treeBefore},{"tree_after",result.treeAfter},
            {"receiver_before",result.receivers[0].modelBefore},{"receiver_after",result.receivers[0].modelAfter}});
        Need(result.sourceEvents.size()==q.expectedSourceTicks.size(),"arbor_transfer_source_event_count");
        for(std::size_t i=0;i<result.sourceEvents.size();++i)Need(result.sourceEvents[i].onsetTick==q.expectedSourceTicks[i] &&
            !result.sourceEvents[i].rightCensored,"arbor_transfer_actual_source_ticks_changed");
        const auto raw=transferCsv.str();files.Write(name+".csv",QByteArray::fromStdString(raw));return raw;
    }
};
TEST_P(AxoneTrainedArborTransfer, PreservesTheRealM4ArchiveInSingleJointAndColdPrivateReadouts){
    NmsdkTests::AxoneStudyArtifacts files("AxoneTrainedArborTransfer/"+GetParam());
    QJsonObject summary{{"kind","axone_trained_arbor_transfer_observation"},{"schema_version",1},{"id",QString::fromStdString(GetParam())},
        {"complete",false},{"new_training",false},{"classification_evaluated",false},{"training_attestation_transferred",false}};
    try{
        Need(std::getenv("COMPUTERNAME") && std::string(std::getenv("COMPUTERNAME"))=="AQUA3060","arbor_transfer_server15_required");
        const QDir root(QString::fromUtf8(NMSDK_AXONE_CORPUS_ROOT));
        const auto condition=Json(Read(root.filePath(TransferBase+"P8/trained-arbor-transfer-v1/"+QString::fromStdString(GetParam())+".json")));
        NmsdkTests::AxoneArborTransferPlan::Runtime(condition);
        const auto trainingSource=Json(Declared(root,condition["training_source_record"].toObject()));
        const auto corpus=Json(Declared(root,condition["corpus_record"].toObject()));
        NmsdkTests::AxoneArborTransferPlan::Design(condition,trainingSource,corpus);
        Need(condition["id"]==QString::fromStdString(GetParam()),"arbor_transfer_wrong_condition");
        const QDir data(condition["data_root"].toString());const auto parent=condition["training_binding"].toObject();
        const auto native=ClosedPointer(data,parent["native_pointer"].toObject(),true);
        const auto analysis=ClosedPointer(data,parent["analysis_pointer"].toObject(),false);
        const auto archiveRaw=ParentPayload(data,parent["archive"].toObject()),reportRaw=ParentPayload(data,parent["training_report"].toObject());
        const auto archive=Json(archiveRaw),report=Json(reportRaw);
        Need(report["run_id"]==QString::fromStdString(GetParam()) && report["training_complete"]==parent["training_complete"] &&
            report["state"]==parent["training_state"] && report["actual_presentations"]==parent["training_presentations"] &&
            archive["lineage"].toObject()["training_report_sha256"]==Sha(reportRaw),"arbor_transfer_training_lineage_changed");
        files.Json("condition.json",condition);files.Write("parent-training.json",reportRaw);files.Write("parent-network.json",archiveRaw);
        ColdImport(archive);Need(b.paths.size()==4,"arbor_transfer_actual_M_changed");
        QJsonArray actualIsi;for(int i=0;i<b.dataset->MatrixData.GetRows();++i)actualIsi.append(b.dataset->MatrixData(i,0));
        Need(NmsdkTests::AxoneLocalEvaluationPlan::SameNumbers(actualIsi,condition["source_isi_s"]),"arbor_transfer_imported_source_changed");
        const auto before=NmsdkTools::IdentifyModel(model.Get());const auto life=model->ObserveLifecycle();const auto time=env->GetTime().GetTime();
        const auto arbor=NmsdkTools::BindSingleReceiverAxoneArbor(b,"r1");
        Need(life.IsCurrent() && time==env->GetTime().GetTime() && NmsdkTools::IdentifyModel(model.Get())==before,"arbor_transfer_binding_changed_model");
        const auto converted=NmsdkTools::ExportAxoneArborArchive(arbor,archive["lineage"].toObject());
        Need(converted["graph"]==archive["graph"] && converted["class_definitions"]==archive["class_definitions"] &&
            converted["image_definitions_sha256"]==archive["image_definitions_sha256"],"arbor_transfer_archive_graph_changed");
        files.Json("arbor-archive.json",converted);const auto request=TransferRequest(arbor,condition,"joint");
        const auto single=SingleTrace(request,files),joint=JointTrace(arbor,request,files,"joint");
        env->GetTime().SetTime(0);model->Reset();AxoneArborSandbox sandbox;sandbox.Load(converted,arbor);
        const auto privateRequest=TransferRequest(sandbox.Bindings(),condition,"cold_private");
        const auto replay=JointTrace(sandbox.Bindings(),privateRequest,files,"cold-private",&sandbox);
        Need(sandbox.WorkingUnchanged() && sandbox.Clear(),"arbor_transfer_private_import_changed_working_root");
        summary["native_manifest_sha256"]=native["manifest"].toObject()["sha256"];summary["analysis_manifest_sha256"]=analysis["manifest"].toObject()["sha256"];
        summary["training_complete"]=parent["training_complete"];summary["training_state"]=parent["training_state"];
        summary["span_ms"]=condition["span_ms"];summary["windows"]=3;summary["samples_per_window"]=int(EndTick+1);
        summary["single_joint_bytewise_equal"]=single==joint;summary["single_cold_private_bytewise_equal"]=single==replay;
        summary["complete"]=true;files.Finish(summary);EXPECT_EQ(single,joint);EXPECT_EQ(single,replay);
    }catch(const std::exception& error){summary["reason"]=error.what();files.Finish(summary);FAIL()<<error.what();}
}
INSTANTIATE_TEST_SUITE_P(P8TrainedM4,AxoneTrainedArborTransfer,::testing::ValuesIn(AllSpanLocalM4CaseIds()),
    [](const ::testing::TestParamInfo<std::string>& info){return info.param;});
}

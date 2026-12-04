// Reconstruct only the ten fully observed, closed P4 export failures. This
// adapter never starts a training/calibration session or calls Calculate.
QByteArray RecoveryPayload(const QJsonObject& record){
    const auto path=record["path"].toString();
    Need(path.startsWith("E:/Nmsdk-AxoneTimeLearner-Data/") && !path.contains("..") && !path.contains('\\'),"recovery_external_path");
    const auto stored=Read(path);Need(stored.size()==record["bytes"].toInt() && Sha(stored)==record["sha256"].toString(),"recovery_input_bytes");
    if(record["encoding"]==QJsonValue("qt-qcompress-zlib-v1")){
        const auto raw=qUncompress(stored);Need(!raw.isEmpty() && raw.size()==record["raw_bytes"].toInt() &&
            Sha(raw)==record["raw_sha256"].toString(),"recovery_uncompressed_bytes");return raw;
    }
    Need(!record.contains("encoding") || record["encoding"]==QJsonValue("identity"),"recovery_payload_encoding");return stored;
}
double RecoveryDelay(const QJsonObject& identity,const QString& path){
    QJsonObject found;unsigned count=0;
    for(const auto& v:identity["model"].toObject()["nodes"].toArray())if(v.toObject()["path"]==path){found=v.toObject();++count;}
    Need(count==1,"recovery_unique_delay_node");const auto value=found["parameters"].toObject()["DelayTime"].toObject();
    const auto data=value["data"].toObject();const auto hex=data["value"].toString();bool ok=false;
    Need(value["binding"]==QJsonValue(false) && data["type"]==QJsonValue("binary64") && hex.size()==16,"recovery_delay_type");
    const auto bits=hex.toULongLong(&ok,16);Need(ok,"recovery_delay_bits");
    static_assert(sizeof(bits)==sizeof(double));double result=0.;std::memcpy(&result,&bits,sizeof(result));
    Need(std::isfinite(result) && result>=0. && std::floor(result*Frequency)<=12575,"recovery_delay_domain");return result;
}
std::vector<std::string> PhysicalRecoveryIds(){return {
    "axone_span25_c1000pf_ns_canonical_b128","axone_span25_c1000pf_ns_canonical_b2048",
    "axone_span25_c1000pf_ns_canonical_b512","axone_span25_c1000pf_rs_canonical_b128",
    "axone_span25_c25pf_ns_canonical_b128","axone_span25_c25pf_ns_canonical_b2048",
    "axone_span25_c25pf_ns_canonical_b512","axone_span25_c25pf_rs_canonical_b128",
    "axone_span25_c25pf_rs_canonical_b2048","axone_span25_c25pf_rs_canonical_b512"};}
class AxoneMainPhysicalRecovery:public AxoneMainStudy{};
TEST_P(AxoneMainPhysicalRecovery,ReconstructsObservedPhysicsWithoutTraining){
    const auto id=GetParam();NmsdkTests::AxoneStudyArtifacts files("AxoneMainPhysicalRecovery/"+id);
    QJsonObject summary{{"kind","axone_main_physical_recovery_observation"},{"schema_version",1},
        {"id",QString::fromStdString(id)},{"complete",false},{"training_executed",false},
        {"calibration_executed",false},{"classification_evaluated",false},{"dynamic_checkpoint",false}};
    try{
        const QDir root(QString::fromUtf8(NMSDK_AXONE_CORPUS_ROOT));
        const auto recovery=Json(Read(root.filePath(MainBase+"/P4/physical-recovery-v1/"+QString::fromStdString(id)+".json")));
        Need(recovery["kind"]==QJsonValue("axone_main_physical_recovery_condition") && recovery["id"]==QString::fromStdString(id) &&
            recovery["runtime_execution_allowed"]==QJsonValue(true) && recovery["new_training_allowed"]==QJsonValue(false),"recovery_configuration_scope");
        const auto config=MainDeclared(root,recovery["original_configuration"].toObject(),MainBase+"/P4/main-axone-training-");
        const auto input=MainDeclared(root,config["source_condition_record"].toObject(),MainBase+"/P4/main-matrix-inputs-v1/");
        const auto corpus=MainDeclared(root,input["corpus_record"].toObject(),MainBase+"/P6/main-inputs-v1/");
        const auto plan=NmsdkTests::DecodeAxoneMainTrainingPlan(id,config,input,corpus);
        const auto observed=Json(RecoveryPayload(recovery["observed_identities"].toObject()));
        const auto initial=Json(RecoveryPayload(recovery["original_initial_model"].toObject()));
        const auto trainingRaw=RecoveryPayload(recovery["original_training_report"].toObject());const auto report=Json(trainingRaw);
        Need(Sha(trainingRaw)==recovery["training_report_sha256"].toString() && report["run_id"]==QString::fromStdString(id) &&
            report["state"]==recovery["original_training_state"] && report["actual_presentations"]==recovery["original_presentations"],"recovery_original_report");
        const auto reference=RecoveryPayload(recovery["receiver_archive"].toObject());
        Need(Sha(reference)==plan.receiverReference["archive_sha256"].toString(),"recovery_receiver_reference");
        NmsdkTools::PrepareModelArchive(Json(reference),storage,env,"axone-common-receiver-kernel-v1");
        auto node=dynamic_pointer_cast<NPulseLTZone>(storage->TakeObject("NPLTZone"));Need(bool(node),"recovery_node_factory");
        node->SetEnvironment(env);node->SetGlobalTimeStep(Frequency);node->Threshold=.02;node->ThresholdOff=0.;
        node->UseSpikeStabilizer=true;node->UseLTZIntegtation=true;node->TimeConstant=.00144;node->PulseAmplitude=1.;node->Init();node->Reset();
        Need(node->IsReady() && node->IsInit(),"recovery_node_ready");UEPtr<UContainer> image=node.Get();
        const std::string nodeClass="AxoneMainM4_IntegratedNode";RegisterClassImage(storage,nodeClass,image);storage->ReturnObject(node);
        AxoneNativeModelSpec spec;spec.receiver.schemaVersion=2;spec.receiver.initialThreshold=1.;spec.receiver.frequencyHz=Frequency;
        spec.receiver.neuronClass=plan.receiverReference["neuron_class"].toString().toStdString();spec.receiver.normalization=plan.normalization;
        spec.receiver.editPolicy.normalization=plan.normalization;spec.receiver.initialIsi=plan.sourceIsi;
        spec.receiver.inputs.assign(4,NativeInitialInput{1,1,86e6});spec.receiver.allocatedCableLengths={1,1,1,1};
        spec.receiver.editPolicy.maximumCableLength=1;spec.nodeLtZoneClass=nodeClass;spec.maximumPresentations=plan.maximumPresentations;
        spec.maximumInternodeDelay=double(plan.maximumDelayTicks)/Frequency;
        while(std::floor(spec.maximumInternodeDelay*Frequency)<plan.maximumDelayTicks)
            spec.maximumInternodeDelay=std::nextafter(spec.maximumInternodeDelay,std::numeric_limits<double>::infinity());
        auto built=ConstructAxoneLearnerModel(*model,spec);Need(built.status==NativeModelBuildStatus::Constructed,"recovery_cold_construction");
        b=built.bindings;trainer=built.trainer;built.trainer=0;built.bindings={};Refresh();
        Need(NmsdkTools::IdentifyModel(model.Get())==initial,"recovery_initial_full_model_differs");
        files.Json("initial-model.json",initial);
        // No session has been started. Remove the unused cold controller, then
        // restore exact binary64 delays from the audited final identity.
        trainer->CancelSession("physical_reconstruction_no_training");model->DelComponent("Trainer",true);trainer=0;
        for(unsigned i=0;i<4;++i){auto delay=b.tree->GetPortComponent(b.paths[i].port)->GetComponentL<NAxoneDelay>("Delay1",true);
            Need(bool(delay),"recovery_private_delay_missing");delay->DelayTime=RecoveryDelay(observed["final_tree"].toObject(),"$.Leaf"+QString::number(i+1)+".Delay1");delay->Build();}
        model->Init();model->Reset();CheckReceiverCapacity(plan.capacity);
        auto expected=observed["final_identity"].toObject();Need(expected["root_order"]==QJsonValue(QJsonArray{"DatasetMatrix","Axon","Neuron","Trainer"}),"recovery_original_root_order");
        expected["root_order"]=QJsonArray{"DatasetMatrix","Axon","Neuron"};
        Need(InspectAxoneNativeModel(b)==expected,"recovery_final_physical_identity_differs");
        NmsdkTools::ModelBoundarySources treePorts{{&source->Output,"source"}},receiverPorts;
        for(const auto& path:b.paths)receiverPorts.emplace(&b.tree->GetPortComponent(path.port)->Output,QString::fromStdString(path.id));
        Need(NmsdkTools::IdentifyModel(b.tree.Get(),treePorts)==observed["final_tree"].toObject() &&
            NmsdkTools::IdentifyModel(b.receiver.Get(),receiverPorts)==observed["final_receiver"].toObject(),"recovery_full_typed_identity_differs");
        auto lineage=NmsdkTests::AxoneTrainingLineage(QString::fromStdString(id),Sha(trainingRaw),input["input_fingerprint_sha256"]);
        lineage["source_archive_manifest_sha256"]=recovery["readback_archive_manifest_sha256"];
        const auto archive=NmsdkTools::ExportAxoneNetworkArchive(b,lineage);files.Json("reconstructed-archive.json",archive);
        files.Json("original-training.json",report);files.Json("recovery-configuration.json",recovery);
        ColdImport(archive);Need(InspectAxoneNativeModel(b)==expected,"recovery_cold_readback_changed_physics");
        Need(env->GetTime().GetTime()==0 && !model->GetComponentL<NNeuronAxoneTimeLearner>("Trainer",true),"recovery_no_live_trainer_or_clock_advance");
        summary["complete"]=true;summary["initial_full_model_equal"]=true;summary["observed_final_physics_equal"]=true;
        summary["cold_graph_readback_equal"]=true;summary["source_dataset_origin"]="fresh_declared_initial_target";
        summary["original_training_state"]=report["state"];summary["original_presentations"]=report["actual_presentations"];
        summary["training_attestation_transferred"]=false;summary["archive_sha256"]=archive["sha256"];files.Finish(summary);
    }catch(const std::exception& e){summary["failure"]=QString::fromUtf8(e.what());files.Finish(summary);throw;}
}
INSTANTIATE_TEST_SUITE_P(P4PhysicalRecovery,AxoneMainPhysicalRecovery,::testing::ValuesIn(PhysicalRecoveryIds()),
    [](const ::testing::TestParamInfo<std::string>& info){return info.param;});

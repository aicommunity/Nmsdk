// Full M=4 physical coverage. No independent Train/Cal/Test certificate.
namespace {
const QString SharedM4Base="Bin/Configs/SpikeSamples/StructTrain/AxoneTimeLearner/P8/shared-m4-physical-v1/";
std::vector<std::string> SharedM4Ids(){
    std::vector<std::string> ids;
    for(unsigned span:{25,50,100,200,480})for(const auto* mode:{"ns","rs"})for(unsigned n:{2,4,8,16})for(const auto* search:{"relative","uniform"})
        ids.push_back("span"+std::to_string(span)+"_"+mode+"_r"+std::to_string(n)+"_"+search);
    return ids;
}
QJsonArray SharedM4Numbers(const std::vector<double>& values){QJsonArray out;for(double v:values)out.append(v);return out;}
}
class AxoneArborSharedM4Check:public AxoneArborSharedTrainingCheck,public ::testing::WithParamInterface<std::string> {
protected:
    QJsonObject condition;AxoneArborBindings arbor;Normalization normalization=Normalization::SynapseCount;
    std::unique_ptr<QFile> stream;unsigned windows=0,rows=0;std::string openWindow;
    std::vector<AxoneBankParameters> declaredBanks;
    QJsonObject ReadObject(const QString& path){
        QFile file(path);Need(file.open(QIODevice::ReadOnly) && file.size()>0 && file.size()<=1024*1024,"shared_m4_configuration_size");
        QJsonParseError error;const auto document=QJsonDocument::fromJson(file.readAll(),&error);
        Need(error.error==QJsonParseError::NoError && document.isObject(),"shared_m4_configuration_JSON");return document.object();
    }
    QString Directory(){
        const auto output=std::getenv("TIMELEARNER_EXECUTION_OUTPUT");Need(output && *output,"shared_m4_raw_artifacts_required");
        const auto path=QDir(QString::fromLocal8Bit(output)).filePath("AxoneNativeProbe/"+QString::fromLatin1(::testing::UnitTest::GetInstance()->current_test_info()->name()));
        Need(QDir().mkpath(path),"shared_m4_output_directory");return path;
    }
    void SetUp()override{
        const auto& core=NmsdkTests::InitEngineForPulseLibTests();storage=core.storage;environment=core.environment;
        Need(storage && environment,"shared_m4_engine");originalTime=environment->GetTime().GetTime();environment->DestroyModel();
        environment->SetUseIndTimeStepFlag(false);Need(environment->CreateModel("NModel"),"shared_m4_empty_model");
        model=dynamic_pointer_cast<UNet>(environment->GetModel());Need(bool(model),"shared_m4_network");model->SetGlobalTimeStep(20000);environment->GetTime().SetTime(0);
        condition=ReadObject(QDir(QString::fromUtf8(NMSDK_AXONE_CORPUS_ROOT)).filePath(SharedM4Base+QString::fromStdString(GetParam())+".json"));
        Need(condition["kind"]==QJsonValue("axone_shared_m4_engineering_condition") && condition["id"]==QString::fromStdString(GetParam()) &&
            condition["M"]==QJsonValue(4) && condition["frequency_hz"]==QJsonValue(20000) && condition["end_tick"]==QJsonValue(30000) &&
            condition["classification_attested"]==QJsonValue(false) && condition["full_P8_accepted"]==QJsonValue(false),"shared_m4_condition_scope");
        Need(condition["search_mode"]==QJsonValue("relative") || condition["search_mode"]==QJsonValue("uniform"),"shared_m4_search_mode");
        const auto reference=condition["source_corpus_record"].toObject();const auto relative=reference["workspace_path"].toString();
        Need(relative.startsWith("Bin/Configs/SpikeSamples/StructTrain/AxoneTimeLearner/P6/main-inputs-v1/") &&
            !relative.contains("..") && !relative.contains('\\') && !relative.contains(':'),"shared_m4_corpus_scope");
        QFile sourceFile(QDir(QString::fromUtf8(NMSDK_AXONE_CORPUS_ROOT)).filePath(relative));
        Need(sourceFile.open(QIODevice::ReadOnly) && sourceFile.size()>0 && sourceFile.size()<=1024*1024,"shared_m4_corpus_size");
        const auto raw=sourceFile.readAll().replace("\r\n","\n");
        Need(raw.size()==reference["canonical_lf_bytes"].toInt() && QCryptographicHash::hash(raw,QCryptographicHash::Sha256).toHex()==
            reference["canonical_lf_sha256"].toString().toLatin1(),"shared_m4_corpus_bytes");
        const auto corpus=QJsonDocument::fromJson(raw).object();const auto historical=corpus["historical_matrix"].toArray(),declared=condition["trials"].toArray();
        Need(corpus["M"]==QJsonValue(4) && corpus["frequency_hz"]==QJsonValue(20000) && corpus["nominal_span_ms"]==condition["span_ms"] &&
            historical.size()==8 && declared.size()==8 && condition["receiver_target_policy"]==QJsonValue("cycle_historical_matrix"),"shared_m4_original_corpus");
        for(int i=0;i<8;++i){const auto a=historical[i].toObject(),b=declared[i].toObject();
            Need(a["id"]==b["id"] && a["isi_s"]==b["isi_s"] && a["expected_source_ticks"]==b["source_ticks"] &&
                b["split"]==QJsonValue("calibration"),"shared_m4_original_packet_changed");}
        const auto mode=condition["normalization"].toString();Need(mode=="synapse_count" || mode=="tip_resistance","shared_m4_normalization");
        normalization=mode=="synapse_count"?Normalization::SynapseCount:Normalization::TipResistance;
        StorageProfileSpec profile;profile.name="AxoneSharedM4Receiver_"+GetParam();profile.frequencyHz=20000;
        profile.neuronBaseClass="NSPNeuronGen";profile.initialThreshold=1.;profile.body.feedbackGain=2.;
        const auto images=RegisterStorageProfile(storage,environment,profile);
        AxoneNodeStorageProfileSpec node;node.name="AxoneSharedM4Node_"+GetParam();const auto nodes=RegisterAxoneNodeStorageProfile(storage,environment,node);
        AxoneNativeModelSpec spec;spec.receiver.frequencyHz=20000;spec.receiver.neuronClass=images.neuronClass;
        spec.receiver.normalization=normalization;spec.receiver.editPolicy.normalization=normalization;spec.receiver.editPolicy.maximumCableLength=1;
        spec.receiver.allocatedCableLengths={1,1,1,1};spec.nodeLtZoneClass=nodes.ltZoneClass;
        const auto trials=condition["trials"].toArray();Need(trials.size()==8,"shared_m4_eight_historical_trials");
        for(const auto& v:trials[0].toObject()["isi_s"].toArray())spec.receiver.initialIsi.push_back(v.toDouble());
        for(const auto& entry:condition["receiving_banks"].toArray()){
            const auto bank=entry.toObject();const int ns=bank["synapses"].toInt();const double rs=bank["resistance_ohm"].toDouble();
            spec.receiver.inputs.push_back({1,ns,rs});declaredBanks.push_back({ns,rs});}
        Need(spec.receiver.inputs.size()==4,"shared_m4_four_receiving_banks");
        auto built=ConstructAxoneLearnerModel(*model,spec);Need(built.status==NativeModelBuildStatus::Constructed,built.reason.c_str());
        bindings=built.bindings;dataset=bindings.dataset.Get();receiver=bindings.receiver.Get();tree=bindings.tree.Get();
        source=dataset->GetComponentL<NPulseGeneratorTransit>("Generator1",true);Need(bool(source),"shared_m4_ordinary_source");
        built.trainer->CancelSession("shared_m4_cold_passive_setup");model->DelComponent("Trainer",true);built.trainer=0;
        Reset();arbor=NmsdkTools::BindSingleReceiverAxoneArbor(bindings,"r1");
        NmsdkTools::ModelBoundarySources ports;for(const auto& path:bindings.paths)ports[&tree->GetPortComponent(path.port)->Output]=QString::fromStdString(path.id);
        const unsigned n=unsigned(condition["recipients"].toInt());Need(n==2 || n==4 || n==8 || n==16,"shared_m4_recipient_count");
        for(unsigned i=2;i<=n;++i){auto clone=dynamic_pointer_cast<NPulseNeuron>(NmsdkTools::ClonePhysicalGraphForEdit(receiver.Get(),ports));
            Need(bool(clone),"shared_m4_actual_receiver_clone");clone->Name="Receiver"+std::to_string(i);UEPtr<UContainer> object=clone;
            Need(model->AddComponent(object)!=ForbiddenId,"shared_m4_receiver_attachment");arbor.receivers.push_back({"r"+std::to_string(i),clone,bindings.paths});}
        const auto marker=model->OperationFailureSequence();model->Init();Reset();NmsdkTools::RequireNativeOperationsUnchanged(*model,marker);
        Need(NmsdkTools::InspectAxoneArborBindings(arbor)["receivers"].toArray().size()==int(n),"shared_m4_actual_roster");
        Banks();Save("shared-m4-condition.json",QJsonDocument(condition).toJson());
    }
    QJsonArray Banks(){
        QJsonArray out;
        for(const auto& item:arbor.receivers){AxoneReceiverEditContext c;c.network=model.Get();c.receiver=item.receiver.Get();c.normalization=normalization;
            for(const auto& path:item.paths)c.banks.push_back({path.membranePath,path.id,&tree->GetPortComponent(path.port)->Output});
            const auto actual=ReadAxoneReceivingBanks(c);Need(actual==declaredBanks,"shared_m4_actual_Ns_Rs_changed");QJsonArray values;
            for(const auto& bank:actual)values.append(QJsonObject{{"synapses",bank.synapses},{"resistance_ohm",bank.resistance}});
            out.append(QJsonObject{{"receiver_id",QString::fromStdString(item.id)},{"banks",values}});
        }return out;
    }
    void NativeRow(const std::string& phase,const std::string& trial,const AxoneArborSample& sample,const std::vector<NativeRecognitionTrialSample>& frames){
        const auto id="attempt"+std::to_string(searchAttempts.size()+1)+"_"+phase+"_"+trial;
        if(!stream){stream=std::make_unique<QFile>(QDir(Directory()).filePath(QString::fromStdString(id)+".tsv"));
            Need(stream->open(QIODevice::WriteOnly|QIODevice::NewOnly),"shared_m4_raw_open");openWindow=id;rows=0;
            std::ostringstream header;header<<"tick\ttime\tsource";
            for(const auto& item:arbor.receivers){for(unsigned p=1;p<=4;++p)header<<'\t'<<item.id<<"_terminal"<<p;
                for(unsigned p=1;p<=4;++p)header<<'\t'<<item.id<<"_soma"<<p;
                header<<'\t'<<item.id<<"_decision\t"<<item.id<<"_output\t"<<item.id<<"_lt_output\t"<<item.id<<"_threshold_potential\t"<<item.id<<"_source_history_json\t"<<item.id<<"_spike_history_json";}
            header<<'\n';const auto text=QByteArray::fromStdString(header.str());Need(stream->write(text)==text.size(),"shared_m4_raw_header");}
        Need(id==openWindow && sample.tick==rows++ && frames.size()==arbor.receivers.size(),"shared_m4_raw_window_order");
        std::ostringstream line;line.imbue(std::locale::classic());line<<std::setprecision(17)<<sample.tick<<'\t'<<sample.time<<'\t'<<sample.source;
        for(std::size_t i=0;i<frames.size();++i){const auto& physical=sample.receivers[i];const auto& frame=frames[i];
            for(double v:physical.terminals)line<<'\t'<<v;for(double v:physical.somas)line<<'\t'<<v;
            line<<'\t'<<physical.decisionPotential<<'\t'<<physical.neuronOutput<<'\t'<<frame.ltOutput<<'\t'<<frame.thresholdPotential;
            line<<'\t'<<QJsonDocument(SharedM4Numbers(frame.stimulusHistory)).toJson(QJsonDocument::Compact).constData();
            line<<'\t'<<QJsonDocument(SharedM4Numbers(frame.spikeHistory)).toJson(QJsonDocument::Compact).constData();}
        line<<'\n';const auto raw=QByteArray::fromStdString(line.str());Need(stream->write(raw)==raw.size(),"shared_m4_raw_write");
    }
    AxoneArborSharedTrainingConfig Configuration(){
        AxoneArborSharedTrainingConfig q;q.runId=GetParam();q.paths={{"Leaf1.Delay1",1,12000},{"Leaf2.Delay1",1,12000}};q.stepTicks={1};
        q.mode=condition["search_mode"]==QJsonValue("relative")?AxoneSharedSearchMode::RelativePairs:AxoneSharedSearchMode::UniformShiftControl;
        q.maximumCandidates=2;q.maximumCommits=1;q.maximumTotalSamples=960032;
        auto& c=q.calibration;c.maximumSamples=30001;c.maximumTotalSamples=480016;c.maximumWindowScalars=16000000;
        const auto trials=condition["trials"].toArray();
        for(const auto& entry:trials){const auto t=entry.toObject();AxoneSharedDelayTrial trial;trial.id=t["id"].toString().toStdString();trial.endTick=30000;
            for(const auto& isi:t["isi_s"].toArray())trial.isi.push_back(isi.toDouble());for(const auto& tick:t["source_ticks"].toArray())trial.sourceTicks.push_back(unsigned(tick.toInt()));
            Need(trial.isi.size()==4 && trial.sourceTicks.size()==4,"shared_m4_whole_packet");c.trials.push_back(trial);}
        for(std::size_t i=0;i<arbor.receivers.size();++i){CalibrationResponseWindow window;window.anchor=CalibrationAnchor::LastStimulus;window.beginOffset=0.;window.endOffset=.1;
            window.rejectTargetOutsideWindow=true;const auto& isi=c.trials[i%8].isi;
            c.criteria.push_back({arbor.receivers[i].id,NmsdkTools::CanonicalModelDataSha256(SharedM4Numbers(isi)).toStdString(),window});}
        c.onSample=[this](const std::string& p,const std::string& t,const AxoneArborSample& s,const std::vector<NativeRecognitionTrialSample>& f){NativeRow(p,t,s,f);};
        c.onWindow=[this](const std::string& phase,const std::string& trial,const AxoneArborReadoutResult& physical,const std::vector<NativeRecognitionTrialObservation>& native){
            Need(stream && rows==30001 && stream->flush(),"shared_m4_whole_raw_window");stream->close();stream.reset();++windows;
            const auto id="attempt"+std::to_string(searchAttempts.size()+1)+"_"+phase+"_"+trial;ReportJoint(physical,id);QJsonArray observations;
            for(std::size_t i=0;i<native.size();++i){const auto& o=native[i];observations.append(QJsonObject{{"receiver_id",QString::fromStdString(arbor.receivers[i].id)},
                {"sample_id",QString::fromStdString(o.request.sampleId)},{"label",QString::fromStdString(o.request.label)},{"pattern_sha256",QString::fromStdString(o.request.patternHash)},
                {"complete",o.complete},{"valid",o.valid},{"samples",int(o.samples.size())},{"model_before",QString::fromStdString(o.modelBefore)},
                {"model_after",QString::fromStdString(o.modelAfter)},{"stimulus_times_s",SharedM4Numbers(o.stimulusTimes)},{"spike_times_s",SharedM4Numbers(o.spikeTimes)},
                {"threshold_potential_path",QString::fromStdString(o.thresholdPotentialPath)},{"threshold_potential_class",QString::fromStdString(o.thresholdPotentialClass)}});}
            Save(id+"-native-observations.json",QJsonDocument(QJsonObject{{"kind","axone_shared_m4_native_window"},{"raw_samples",QString::fromStdString(id)+".tsv"},{"observations",observations}}).toJson());};
        q.onAttempt=[this](unsigned ordinal,const QJsonObject& full){Need(ordinal==searchAttempts.size()+1,"shared_m4_attempt_order");searchAttempts.push_back(full);
            Save("shared-m4-attempt"+std::to_string(ordinal)+".json",QJsonDocument(full).toJson());};return q;
    }
    void FreshLiveMatrix(const AxoneArborSharedTrainingConfig& config){
        const auto frozen=JointRequest(arbor,"fresh_matrix");
        const auto setSource=[&](const std::vector<double>& isi){const auto marker=model->OperationFailureSequence();MDMatrix<double> matrix;matrix.Assign(4,1,0.);
            for(unsigned p=0;p<4;++p)matrix(int(p),0)=isi[p];dataset->MaxSpikesPerFeature=4;dataset->MatrixData=matrix;
            Need(dataset->Build(),"shared_m4_live_source_build");model->Init();Reset();NmsdkTools::RequireNativeOperationsUnchanged(*model,marker);};
        for(const auto& trial:config.calibration.trials){setSource(trial.isi);
            auto request=frozen;request.trialId="fresh_"+trial.id;request.sourceIsi=trial.isi;request.expectedSourceTicks=trial.sourceTicks;request.endTick=30000;
            request.maximumSamples=30001;request.maximumScalarSamples=16000000;
            const auto result=RunJoint(arbor,request,"fresh_"+trial.id);Need(result.captureComplete && result.samples==30001,"shared_m4_fresh_live_matrix_incomplete");}
        setSource(config.calibration.trials.front().isi);const auto restored=JointRequest(arbor,"restored_source");
        Need(restored.expectedTreeSha256==frozen.expectedTreeSha256 && restored.expectedReceiverSha256==frozen.expectedReceiverSha256,"shared_m4_frozen_live_physics_changed");
    }
};
TEST_P(AxoneArborSharedM4Check, CapturesEveryM4TrialWithActualNsOrRsAndFreshLiveReadout){
    const auto banks=Banks();Save("shared-m4-banks-before.json",QJsonDocument(banks).toJson());const auto config=Configuration();
    AxoneArborSharedTraining training(model.Get(),arbor,config);training.Start();while(training.Step()){}
    Need(training.Finished() && !training.Failed() && !training.RecoveryRequired(),"shared_m4_search_failure");
    Need(!searchAttempts.empty() && searchAttempts.size()<=2 && windows==16*searchAttempts.size(),"shared_m4_complete_attempt_matrices");
    Need(Banks()==banks,"shared_m4_normalization_changed_during_delay_search");FreshLiveMatrix(config);Need(Banks()==banks,"shared_m4_bank_changed_during_final_readout");
    Save("shared-m4-final-archive.json",QJsonDocument(NmsdkTools::ExportAxoneArborArchive(arbor,QJsonObject{{"run_id",QString::fromStdString(GetParam())},{"training_attested",false}})).toJson());
    Save("shared-m4-summary.json",QJsonDocument(QJsonObject{{"kind","axone_shared_m4_engineering_observation"},{"complete",true},{"condition",condition},
        {"search",training.Report()},{"calibration_windows",int(windows)},{"fresh_live_windows",8},{"receiving_banks",banks},
        {"independent_training_replicates",false},{"independent_Cal_Test_performed",false},{"classification_attested",false},{"full_P8_accepted",false}}).toJson());
}
INSTANTIATE_TEST_SUITE_P(SharedM4,AxoneArborSharedM4Check,::testing::ValuesIn(SharedM4Ids()),
    [](const ::testing::TestParamInfo<std::string>& p){return p.param;});

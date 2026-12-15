// Durable per-receiver data, never an in-memory history substitute.
TEST(AxoneArborCalibrationDeclaration, ExposesIndependentWholePacketsBeforeCapture){
    const auto c=JointCalibrationDesign(2,true);AxoneArborCalibrationPresentation p;
    p.purpose="Characterization";p.ordinal=0;p.trial=c.trials.front();p.thresholds={1.,1.};
    const auto expected=DeclareAxoneArborCalibrationRequests(c,p,2000);ASSERT_EQ(expected.size(),2u);
    EXPECT_EQ(expected[0].trial.runId,c.runId+"/Characterization/r1");
    EXPECT_EQ(expected[1].trial.runId,c.runId+"/Characterization/r2");
    EXPECT_EQ(expected[0].trial.label,"target");EXPECT_EQ(expected[1].trial.label,"foil");
    for(const auto& recipient:expected){EXPECT_EQ(recipient.trial.trialId,"window0");
        EXPECT_DOUBLE_EQ(recipient.trial.duration,.3);EXPECT_EQ(recipient.trial.maximumSamples,601u);
        EXPECT_EQ(recipient.trial.pattern.GetRows(),2);EXPECT_DOUBLE_EQ(recipient.trial.pattern(0,0),.01);
        EXPECT_DOUBLE_EQ(recipient.trial.pattern(1,0),.08);EXPECT_TRUE(recipient.trial.recordThresholdPotential);
        EXPECT_EQ(recipient.trial.somaLayout,RecognitionSomaLayout::FullPhysicalReceiver);}
}
TEST(AxoneArborCalibrationDeclaration, RejectsForeignPacketAndWrongPhaseBeforeAnyObservation){
    const auto c=JointCalibrationDesign();AxoneArborCalibrationPresentation p;
    p.purpose="Characterization";p.trial=c.trials.front();p.thresholds={1.,1.};
    p.trial.isi[1]=.07;EXPECT_THROW(DeclareAxoneArborCalibrationRequests(c,p,2000),std::invalid_argument);
    p.trial=c.trials.front();p.purpose="Candidate";
    EXPECT_THROW(DeclareAxoneArborCalibrationRequests(c,p,2000),std::invalid_argument);
    p.purpose="Characterization";EXPECT_THROW(DeclareAxoneArborCalibrationRequests(c,p,0),std::invalid_argument);
}
TEST(AxoneArborCalibrationDeclaration, UsesDeclaredDurationAtEveryCompletePass){
    const auto c=JointCalibrationDesign();const std::vector<std::string> phases{"Characterization","Candidate","Confirmation"};
    for(unsigned pass=0;pass<3;++pass){AxoneArborCalibrationPresentation p;p.purpose=phases[pass];
        p.ordinal=pass*unsigned(c.trials.size());p.trial=c.trials.front();p.thresholds={.004,.005};
        const auto expected=DeclareAxoneArborCalibrationRequests(c,p,2000);
        EXPECT_DOUBLE_EQ(expected[0].trial.duration,.3);EXPECT_EQ(expected[0].trial.trialId,"window"+std::to_string(p.ordinal));}
}
class AxoneArborObservationStoreCheck:public AxoneArborThresholdCalibrationCheck {
protected:
    QString Folder(){
        const auto output=std::getenv("TIMELEARNER_EXECUTION_OUTPUT");Need(output&&*output,"arbor_store_fixture_requires_external_output");
        Save("store-fixture.json",QJsonDocument(QJsonObject{{"kind","axone_arbor_store_engineering_fixture"},
            {"source_M",2},{"frequency_hz",2000},{"full_P8_accepted",false}}).toJson());
        return QDir(QString::fromLocal8Bit(output)).filePath("AxoneNativeProbe/"+
            QString::fromLatin1(::testing::UnitTest::GetInstance()->current_test_info()->name()));
    }
    QByteArray Bytes(const QString& path){QFile file(path);Need(file.open(QIODevice::ReadOnly),"arbor_store_fixture_read");return file.readAll();}
    QString CloneWindow(const QString& folder,const QString& sourceRoot,const std::string& reference,const QString& suffix){
        const auto target=QDir(folder).filePath(suffix);Need(QDir().mkdir(target),"arbor_store_fixture_clone_root");
        const auto from=QDir(sourceRoot).filePath(QString::fromStdString(reference));const auto to=QDir(target).filePath(QString::fromStdString(reference));
        Need(QDir().mkdir(to),"arbor_store_fixture_clone_window");
        const auto manifest=ParseStrictNativeJsonBytes(Bytes(QDir(from).filePath("manifest.json")),2*1024*1024);
        const auto declaration=manifest["declaration"].toObject()["file"].toString();
        for(const auto& name:QStringList{"store.json",declaration})Need(QFile::copy(QDir(sourceRoot).filePath(name),QDir(target).filePath(name)),"arbor_store_fixture_clone_header");
        for(const auto& name:QDir(from).entryList(QDir::Files|QDir::Hidden|QDir::NoDotAndDotDot))
            Need(QFile::copy(QDir(from).filePath(name),QDir(to).filePath(name)),"arbor_store_fixture_clone_member");
        return target;
    }
};
TEST_F(AxoneArborObservationStoreCheck, ReopensRealJointCalDataAndRejectsCorruptColdCopies){
    const auto folder=Folder();const auto root=QDir(folder).filePath("primary-store");
    AxoneArborObservationStore store(root);const auto b=Arbor(2);auto c=JointCalibrationDesign(2,false);
    std::map<std::string,std::vector<AxoneArborRecognitionRecipient>> declarations;std::string firstReference;
    c.storeWindow=[&](const std::string& phase,unsigned ordinal,const AxoneArborRecognitionResult& result){
        const auto reference=store.StoreWindow(phase,ordinal,result);const auto& expected=declarations.at(phase+"/"+std::to_string(ordinal));
        for(unsigned i=0;i<result.observations.size();++i){const auto loaded=store.LoadObservation(reference,b.receivers[i].id);
            EXPECT_EQ(NativeRecognitionTrialJson(loaded),NativeRecognitionTrialJson(result.observations[i]));
            const auto cold=AxoneArborObservationStore::ReadObservation(root,reference,b.receivers[i].id,expected[i].trial);
            const auto encoded=NativeRecognitionTrialJson(cold);
            EXPECT_EQ(encoded,NativeRecognitionTrialJson(result.observations[i]));
            if(!ordinal && !i){
                EXPECT_EQ(encoded["schema_version"].toInt(),3);
                EXPECT_EQ(encoded["soma_layout"].toString(),"full_physical_receiver");
                EXPECT_TRUE(encoded["samples"].isArray());
                const auto& request=expected[i].trial;
                auto mixed=encoded;mixed["samples_ref"]=QJsonObject{{"path","other"}};
                EXPECT_THROW(DecodeNativeRecognitionObservation(mixed,request),std::invalid_argument);
                auto incomplete=encoded;incomplete.remove("soma_layout");
                EXPECT_THROW(DecodeNativeRecognitionObservation(incomplete,request),std::invalid_argument);
                auto wrong=request;wrong.somaLayout=RecognitionSomaLayout::LearnerTopology;
                EXPECT_THROW(DecodeNativeRecognitionObservation(encoded,wrong),std::invalid_argument);
                EXPECT_THROW(ValidateNativeRecognitionObservation(wrong,cold),std::invalid_argument);
            }}
        EXPECT_TRUE(AxoneArborObservationStore::AuditWindow(root,reference)["complete"].toBool());
        if(firstReference.empty())firstReference=reference;return reference;};
    c.loadObservation=[&](const std::string& key,const std::string& receiver){return store.LoadObservation(key,receiver);};
    AxoneArborThresholdCalibration calibration(b,c);unsigned windows=0;
    while(const auto p=calibration.Next()){
        const auto expected=DeclareAxoneArborCalibrationRequests(c,*p,2000);
        store.DeclareWindow(p->purpose,p->ordinal,expected);declarations.emplace(p->purpose+"/"+std::to_string(p->ordinal),expected);
        Window(calibration,*p);ASSERT_LE(++windows,6u);
    }
    ASSERT_TRUE(calibration.Done());ASSERT_FALSE(firstReference.empty());EXPECT_EQ(store.Report()["stored_windows"].toInt(),int(windows));
    const auto expected=declarations.at("Characterization/0")[0].trial;const auto time=environment->GetTime().GetTime();
    const auto identity=NmsdkTools::IdentifyModel(model.Get());
    const auto relocated=CloneWindow(folder,root,firstReference,"relocated-cold-copy");
    EXPECT_NO_THROW(AxoneArborObservationStore::ReadObservation(relocated,firstReference,"r1",expected));
    auto wrong=expected;wrong.duration*=.5;
    EXPECT_THROW(AxoneArborObservationStore::ReadObservation(root,firstReference,"r1",wrong),std::invalid_argument);
    EXPECT_THROW(AxoneArborObservationStore::ReadObservation(root,firstReference,"foreign",expected),std::invalid_argument);
    EXPECT_THROW(store.DeclareWindow("Characterization",0,declarations.at("Characterization/0")),std::invalid_argument);
    EXPECT_THROW(store.StoreWindow("Characterization",0,AxoneArborRecognitionResult{}),std::invalid_argument);
    EXPECT_THROW(AxoneArborObservationStore{root},std::invalid_argument);
    const auto corrupt=CloneWindow(folder,root,firstReference,"corrupt-cold-copy");
    const auto name=QDir(corrupt).filePath(QString::fromStdString(firstReference)+"/0.receiver.json.z");
    QFile file(name);ASSERT_TRUE(file.open(QIODevice::ReadWrite));auto raw=file.readAll();ASSERT_GT(raw.size(),4);
    raw[raw.size()-1]=char(raw[raw.size()-1]^1);ASSERT_TRUE(file.seek(0));ASSERT_EQ(file.write(raw),raw.size());ASSERT_TRUE(file.flush());file.close();
    EXPECT_THROW(AxoneArborObservationStore::ReadObservation(corrupt,firstReference,"r1",expected),std::invalid_argument);
    const auto missing=CloneWindow(folder,root,firstReference,"missing-cold-copy");
    const auto absent=QDir(missing).filePath(QString::fromStdString(firstReference)+"/0.receiver.json.z");
    ASSERT_TRUE(QFile::rename(absent,absent+".deliberately-absent"));
    EXPECT_THROW(AxoneArborObservationStore::ReadObservation(missing,firstReference,"r1",expected),std::invalid_argument);
    const auto changedManifest=CloneWindow(folder,root,firstReference,"changed-manifest-copy");
    QFile manifest(QDir(changedManifest).filePath(QString::fromStdString(firstReference)+"/manifest.json"));
    ASSERT_TRUE(manifest.open(QIODevice::Append));ASSERT_EQ(manifest.write("\n"),1);manifest.close();
    EXPECT_THROW(AxoneArborObservationStore::ReadObservation(changedManifest,firstReference,"r1",expected),std::invalid_argument);
    const auto changedHeader=CloneWindow(folder,root,firstReference,"changed-header-copy");
    QFile header(QDir(changedHeader).filePath("store.json"));ASSERT_TRUE(header.open(QIODevice::Append));
    ASSERT_EQ(header.write("\n"),1);header.close();
    EXPECT_THROW(AxoneArborObservationStore::ReadObservation(changedHeader,firstReference,"r1",expected),std::invalid_argument);
    const auto foreignMember=CloneWindow(folder,root,firstReference,"foreign-member-copy");
    QFile extra(QDir(foreignMember).filePath(QString::fromStdString(firstReference)+"/undeclared.tmp"));
    ASSERT_TRUE(extra.open(QIODevice::WriteOnly|QIODevice::NewOnly));ASSERT_EQ(extra.write("x"),1);extra.close();
    EXPECT_THROW(AxoneArborObservationStore::AuditWindow(foreignMember,firstReference),std::invalid_argument);
    AxoneArborObservationStoreLimits tiny;tiny.maximumFiles=1;
    AxoneArborObservationStore budget(QDir(folder).filePath("budget-refusal-store"),tiny);
    EXPECT_THROW(budget.DeclareWindow("Characterization",0,declarations.at("Characterization/0")),std::invalid_argument);
    EXPECT_TRUE(budget.Report()["faulted"].toBool());EXPECT_EQ(budget.Report()["written_files"].toInt(),1);
    AxoneArborObservationStore inconsistent(QDir(folder).filePath("inconsistent-common-packet-store"));
    auto foreignPacket=declarations.at("Characterization/0");foreignPacket[1].trial.sampleId+="_foreign";
    EXPECT_THROW(inconsistent.DeclareWindow("Characterization",0,foreignPacket),std::invalid_argument);
    EXPECT_FALSE(inconsistent.Report()["faulted"].toBool());
    EXPECT_EQ(inconsistent.Report()["written_files"].toInt(),1);
    EXPECT_TRUE(AxoneArborObservationStore::AuditWindow(root,firstReference)["complete"].toBool());
    EXPECT_EQ(environment->GetTime().GetTime(),time);EXPECT_EQ(NmsdkTools::IdentifyModel(model.Get()),identity);
    Save("durable-store-summary.json",QJsonDocument(store.Report()).toJson());
    Save("joint-calibration-summary.json",QJsonDocument(calibration.Report()).toJson());
}
TEST_F(AxoneArborObservationStoreCheck, RetainsPartialCaptureWithoutAdmittingItAsCalibration){
    const auto folder=Folder();const auto root=QDir(folder).filePath("partial-store");AxoneArborObservationStore store(root);
    const auto b=Arbor(1);auto c=JointCalibrationDesign(1,false);std::string reference;
    c.storeWindow=[&](const std::string& phase,unsigned ordinal,const AxoneArborRecognitionResult& result){
        EXPECT_FALSE(result.captureComplete);reference=store.StoreWindow(phase,ordinal,result);return reference;};
    c.loadObservation=[&](const std::string& key,const std::string& receiver){return store.LoadObservation(key,receiver);};
    AxoneArborThresholdCalibration calibration(b,c);const auto p=calibration.Next();ASSERT_TRUE(p);
    const auto expected=DeclareAxoneArborCalibrationRequests(c,*p,2000);store.DeclareWindow(p->purpose,p->ordinal,expected);
    Prepare(*p);calibration.Queue();model->Reset();calibration.Begin();
    for(unsigned tick=0;tick<6;++tick){model->Calculate();ASSERT_TRUE(calibration.Observe());environment->IncreaseModelTimeByStep();}
    EXPECT_THROW(calibration.Finish(),std::invalid_argument);ASSERT_FALSE(reference.empty());
    const auto audit=AxoneArborObservationStore::AuditWindow(root,reference);EXPECT_TRUE(audit["complete"].toBool());EXPECT_FALSE(audit["calibration_loadable"].toBool());
    EXPECT_THROW(store.LoadObservation(reference,"r1"),std::invalid_argument);
    EXPECT_EQ(store.Report()["stored_windows"].toInt(),1);EXPECT_TRUE(calibration.Done());
    Save("partial-store-summary.json",QJsonDocument(store.Report()).toJson());
}

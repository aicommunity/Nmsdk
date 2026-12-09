// New post-Cal evaluation controls. Tiny M2/2kHz engineering, not scientific M4.
namespace {
AxoneArborEvaluationConfig IndependentEvaluationDesign(unsigned n=2){
    AxoneArborEvaluationConfig c;c.runId="independent_evaluation_engineering";c.frequency=2000;
    c.exportManifestSha256=std::string(64,'a');c.calibrationReportSha256=std::string(64,'b');
    c.expectedTreeSha256=c.expectedSourceModelSha256=c.expectedBindingsSha256=std::string(64,'c');
    c.targets={{"target0",{.01,.08},{20,180},600}};
    if(n>1)c.targets.push_back({"target1",{.01,.09},{20,200},600});
    c.trials=c.targets;c.trials.push_back({"test_foil",{.01,.11},{20,240},600});c.testFoilSampleIds={"test_foil"};
    c.calibrationFoils={{"cal_foil",{.01,.1},{20,220},600}};
    for(unsigned i=0;i<n;++i)c.recipients.push_back({"r"+std::to_string(i+1),i%2?"target1":"target0",std::string(64,'d'),1.,"NoMeasuredGap"});
    c.onSample=[](const AxoneArborSample&,const std::vector<NativeRecognitionTrialSample>&){};
    c.declareWindow=[](const std::string&,unsigned,const std::vector<AxoneArborRecognitionRecipient>&){};
    c.storeWindow=[](const std::string&,unsigned i,const AxoneArborRecognitionResult&){return std::to_string(i);};return c;
}
}
TEST(AxoneArborEvaluationDesign, KeepsOwnTargetAndCommonFoilsForEveryRoster){
    for(unsigned n:{1,2,4,8,16}){const auto c=IndependentEvaluationDesign(n);const auto out=ProjectAxoneArborEvaluation(c);
        ASSERT_EQ(out.size(),n);for(unsigned i=0;i<n;++i){ASSERT_EQ(out[i].size(),2u);
            EXPECT_EQ(c.trials[out[i][0]].sampleId,c.recipients[i].targetSampleId);EXPECT_EQ(c.trials[out[i][1]].sampleId,"test_foil");}}
}
TEST(AxoneArborEvaluationDesign, ExcludesAnotherRecipientsPositiveFromPrimaryTest){auto c=IndependentEvaluationDesign();
    EXPECT_EQ(ProjectAxoneArborEvaluation(c)[0],(std::vector<unsigned>{0,2}));
    auto requests=DeclareAxoneArborEvaluationRequests(c,{c.phase,0,c.trials[0]});EXPECT_EQ(requests[0].trial.label,"target");EXPECT_EQ(requests[1].trial.label,"foil");}
TEST(AxoneArborEvaluationDesign, HistoricalReadoutKeepsGlobalOrderAndItsSeparateRole){auto c=IndependentEvaluationDesign();
    c.phase=AxoneArborEvaluationPhase::HistoricalReadout;c.testFoilSampleIds.clear();
    for(const auto& row:ProjectAxoneArborEvaluation(c))EXPECT_EQ(row,(std::vector<unsigned>{0,1,2}));}
TEST(AxoneArborEvaluationDesign, ColdReplayProjectsOnlyTheReplayedTarget){auto c=IndependentEvaluationDesign();
    c.phase=AxoneArborEvaluationPhase::ColdTargetReplay;c.testFoilSampleIds.clear();c.trials={c.targets[1]};
    const auto out=ProjectAxoneArborEvaluation(c);EXPECT_TRUE(out[0].empty());EXPECT_EQ(out[1],(std::vector<unsigned>{0}));}
TEST(AxoneArborEvaluationDesign, RejectsMissingExternalExportFingerprint){auto c=IndependentEvaluationDesign();c.exportManifestSha256.clear();
    EXPECT_THROW(ProjectAxoneArborEvaluation(c),std::invalid_argument);}
TEST(AxoneArborEvaluationDesign, RejectsUnknownPhase){auto c=IndependentEvaluationDesign();c.phase=static_cast<AxoneArborEvaluationPhase>(99);
    EXPECT_THROW(ProjectAxoneArborEvaluation(c),std::invalid_argument);}
TEST(AxoneArborEvaluationDesign, RejectsRenamedCalibrationFoilByItsActualPacket){auto c=IndependentEvaluationDesign();
    c.trials.back().isi=c.calibrationFoils[0].isi;c.trials.back().sourceTicks=c.calibrationFoils[0].sourceTicks;
    EXPECT_THROW(ProjectAxoneArborEvaluation(c),std::invalid_argument);}
TEST(AxoneArborEvaluationDesign, RejectsDuplicatePhysicalTicks){auto c=IndependentEvaluationDesign();c.trials.back().sourceTicks=c.trials[0].sourceTicks;
    EXPECT_THROW(ProjectAxoneArborEvaluation(c),std::invalid_argument);}
TEST(AxoneArborEvaluationDesign, RejectsIncompletePacket){auto c=IndependentEvaluationDesign();c.trials.back().sourceTicks.pop_back();
    EXPECT_THROW(ProjectAxoneArborEvaluation(c),std::invalid_argument);}
TEST(AxoneArborEvaluationDesign, RejectsAnUnusedAssignedTarget){auto c=IndependentEvaluationDesign();c.recipients.pop_back();
    EXPECT_THROW(ProjectAxoneArborEvaluation(c),std::invalid_argument);}
TEST(AxoneArborEvaluationDesign, RejectsChangedGlobalTestOrder){auto c=IndependentEvaluationDesign();std::swap(c.trials[0],c.trials[1]);
    EXPECT_THROW(ProjectAxoneArborEvaluation(c),std::invalid_argument);}
TEST(AxoneArborEvaluationDesign, RejectsMissingDurableStore){auto c=IndependentEvaluationDesign();c.storeWindow={};
    EXPECT_THROW(ProjectAxoneArborEvaluation(c),std::invalid_argument);}
TEST(AxoneArborEvaluationDesign, RejectsMissingIndependentRequestDeclaration){auto c=IndependentEvaluationDesign();c.declareWindow={};
    EXPECT_THROW(ProjectAxoneArborEvaluation(c),std::invalid_argument);}
TEST(AxoneArborEvaluationDesign, RejectsMissingDenseTerminalSink){auto c=IndependentEvaluationDesign();c.onSample={};
    EXPECT_THROW(ProjectAxoneArborEvaluation(c),std::invalid_argument);}
TEST(AxoneArborEvaluationDesign, RejectsSeveralColdWindowsUnderOneImport){auto c=IndependentEvaluationDesign();
    c.phase=AxoneArborEvaluationPhase::ColdTargetReplay;c.testFoilSampleIds.clear();c.trials=c.targets;
    EXPECT_THROW(ProjectAxoneArborEvaluation(c),std::invalid_argument);}
TEST(AxoneArborEvaluationDesign, RejectsPresentationNotFromTheIndependentDesign){auto c=IndependentEvaluationDesign();
    AxoneArborEvaluationPresentation p{c.phase,0,c.trials[0]};p.trial.isi[1]+=.0005;
    EXPECT_THROW(DeclareAxoneArborEvaluationRequests(c,p),std::invalid_argument);}
TEST(AxoneArborEvaluationDesign, RejectsNonfiniteFrozenThreshold){auto c=IndependentEvaluationDesign();c.recipients[0].expectedThreshold=std::numeric_limits<double>::quiet_NaN();
    EXPECT_THROW(ProjectAxoneArborEvaluation(c),std::invalid_argument);}
TEST(AxoneArborEvaluationDesign, RejectsAnUnfinishedCalibrationAsTerminalEvidence){auto c=IndependentEvaluationDesign();c.recipients[0].calibrationState="Characterization";
    EXPECT_THROW(ProjectAxoneArborEvaluation(c),std::invalid_argument);}

class AxoneArborIndependentEvaluationCheck:public AxoneArborReadoutCheck {
protected:
    QTemporaryDir temporary;
    std::unique_ptr<AxoneArborObservationStore> evaluationStore;
    std::ostringstream dense;
    unsigned stored=0,partial=0,declared=0,calculations=0;
    AxoneArborEvaluationConfig Evaluation(const AxoneArborBindings& b){
        auto c=IndependentEvaluationDesign(unsigned(b.receivers.size()));
        const auto expected=JointRequest(b,"frozen_evaluation_design");c.expectedTreeSha256=expected.expectedTreeSha256;
        c.expectedBindingsSha256=NmsdkTools::CanonicalModelDataSha256(NmsdkTools::InspectAxoneArborBindings(b)).toStdString();
        auto generator=b.dataset->GetComponentL<NPulseGeneratorTransit>("Generator1",true);
        auto sourceModel=NmsdkTools::IdentifyModel(generator.Get())["model"].toObject();auto nodes=sourceModel["nodes"].toArray();
        auto node=nodes[0].toObject();auto p=node["parameters"].toObject();p.remove("Frequency");p.remove("Delay");
        node["parameters"]=p;nodes[0]=node;sourceModel["nodes"]=nodes;
        c.expectedSourceModelSha256=NmsdkTools::CanonicalModelDataSha256(sourceModel).toStdString();
        for(unsigned i=0;i<b.receivers.size();++i){c.recipients[i].expectedModelSha256=expected.expectedReceiverSha256[i];
            c.recipients[i].expectedThreshold=b.receivers[i].receiver->GetComponentL<NPulseLTZoneCommon>("LTZone",true)->Threshold.GetData();}
        QString parent=temporary.path();Need(!parent.isEmpty(),"arbor_eval_fixture_temporary_root");
        if(const auto out=std::getenv("TIMELEARNER_EXECUTION_OUTPUT")){
            Save("evaluation-design.json",QJsonDocument(QJsonObject{{"engineering_only",true},{"Cal_executed",false}}).toJson());
            parent=QDir(QString::fromLocal8Bit(out)).filePath("AxoneNativeProbe/"+QString::fromLatin1(::testing::UnitTest::GetInstance()->current_test_info()->name()));}
        evaluationStore=std::make_unique<AxoneArborObservationStore>(parent+"/evaluation-store");
        c.declareWindow=[this,b](const std::string& phase,unsigned ordinal,const std::vector<AxoneArborRecognitionRecipient>& requests){
            evaluationStore->DeclareWindow(phase,ordinal,requests);++declared;dense.str("");dense.clear();dense.imbue(std::locale::classic());dense<<std::setprecision(17);JointHeader(b,dense);};
        c.onSample=[this](const AxoneArborSample& sample,const std::vector<NativeRecognitionTrialSample>&){JointRow(sample,dense);};
        c.storeWindow=[this](const std::string& phase,unsigned ordinal,const AxoneArborRecognitionResult& result){
            const auto reference=evaluationStore->StoreWindow(phase,ordinal,result);++stored;if(!result.captureComplete)++partial;
            Save("evaluation-window"+std::to_string(ordinal)+".csv",QByteArray::fromStdString(dense.str()));return reference;};
        return c;
    }
    void PrepareEvaluation(const AxoneArborBindings& b,const AxoneArborEvaluationPresentation& p){
        const auto marker=b.network->OperationFailureSequence();MDMatrix<double> matrix;matrix.Assign(int(p.trial.isi.size()),1,0.);
        for(unsigned i=0;i<p.trial.isi.size();++i)matrix(int(i),0)=p.trial.isi[i];b.dataset->MatrixData=matrix;
        Need(b.dataset->Build(),"arbor_eval_fixture_source_build");b.network->Init();b.network->Reset();
        NmsdkTools::RequireNativeOperationsUnchanged(*b.network,marker);
    }
    void EvaluationWindow(const AxoneArborBindings& b,AxoneArborIndependentEvaluation& evaluation,const AxoneArborEvaluationPresentation& p){
        PrepareEvaluation(b,p);evaluation.Queue();b.network->Reset();evaluation.Begin();
        for(unsigned tick=0;tick<=p.trial.endTick;++tick){b.network->Calculate();++calculations;Need(evaluation.Observe(),"arbor_eval_fixture_observe");environment->IncreaseModelTimeByStep();}
        const auto result=evaluation.Finish();Need(result.captureComplete,"arbor_eval_fixture_complete");EXPECT_EQ(result.observations.size(),b.receivers.size());
    }
    void EvaluationScale(unsigned n){const auto b=Arbor(n);auto c=Evaluation(b);const auto expected=c.recipients;
        AxoneArborIndependentEvaluation evaluation(b,c);unsigned windows=0;
        while(const auto p=evaluation.Next()){EvaluationWindow(b,evaluation,*p);++windows;}
        ASSERT_TRUE(evaluation.Done());ASSERT_TRUE(evaluation.Complete());EXPECT_EQ(windows,c.trials.size());
        EXPECT_EQ(calculations,windows*601);EXPECT_EQ(declared,windows);EXPECT_EQ(stored,windows);EXPECT_EQ(partial,0u);
        for(unsigned i=0;i<n;++i)EXPECT_EQ(b.receivers[i].receiver->GetComponentL<NPulseLTZoneCommon>("LTZone",true)->Threshold.GetData(),expected[i].expectedThreshold);
        const auto report=evaluation.Report();EXPECT_FALSE(report["full_P8_accepted"].toBool());EXPECT_FALSE(report["classification_attested"].toBool());
        Save("evaluation-summary.json",QJsonDocument(report).toJson());}
};
TEST_F(AxoneArborIndependentEvaluationCheck, TwoRecipientsCaptureFullPacketsWithoutThresholdEdits){EvaluationScale(2);}
TEST_F(AxoneArborIndependentEvaluationCheck, SixteenRecipientsShareOneCalculationPerTick){EvaluationScale(16);}
TEST_F(AxoneArborIndependentEvaluationCheck, RejectsForeignFrozenReceiverBeforeCalculation){const auto b=Arbor(2);auto c=Evaluation(b);
    c.recipients[0].expectedModelSha256[0]=c.recipients[0].expectedModelSha256[0]=='a'?'b':'a';
    EXPECT_THROW(AxoneArborIndependentEvaluation(b,c),std::invalid_argument);EXPECT_EQ(calculations,0u);}
TEST_F(AxoneArborIndependentEvaluationCheck, RejectsThresholdMutationBetweenWindows){const auto b=Arbor(2);auto c=Evaluation(b);AxoneArborIndependentEvaluation evaluation(b,c);
    const auto p=evaluation.Next();ASSERT_TRUE(p);EvaluationWindow(b,evaluation,*p);
    b.receivers[0].receiver->GetComponentL<NPulseLTZoneCommon>("LTZone",true)->Threshold=c.recipients[0].expectedThreshold*.5;
    EXPECT_THROW(evaluation.Next(),std::invalid_argument);EXPECT_TRUE(evaluation.Done());EXPECT_FALSE(evaluation.Complete());}
TEST_F(AxoneArborIndependentEvaluationCheck, RequiresWholeRootResetAfterQueue){const auto b=Arbor(2);auto c=Evaluation(b);AxoneArborIndependentEvaluation evaluation(b,c);
    const auto p=evaluation.Next();ASSERT_TRUE(p);PrepareEvaluation(b,*p);evaluation.Queue();
    EXPECT_THROW(evaluation.Begin(),std::invalid_argument);EXPECT_TRUE(evaluation.Done());EXPECT_EQ(calculations,0u);}
TEST_F(AxoneArborIndependentEvaluationCheck, PersistsPartialWindowWithoutAdvancingThePhase){const auto b=Arbor(2);auto c=Evaluation(b);AxoneArborIndependentEvaluation evaluation(b,c);
    const auto p=evaluation.Next();ASSERT_TRUE(p);PrepareEvaluation(b,*p);evaluation.Queue();b.network->Reset();evaluation.Begin();
    for(unsigned tick=0;tick<6;++tick){b.network->Calculate();ASSERT_TRUE(evaluation.Observe());environment->IncreaseModelTimeByStep();}
    EXPECT_THROW(evaluation.Finish(),std::invalid_argument);EXPECT_EQ(stored,1u);EXPECT_EQ(partial,1u);EXPECT_TRUE(evaluation.Done());EXPECT_FALSE(evaluation.Complete());
    EXPECT_EQ(evaluation.Report()["completed_global_observations"].toInt(),0);Save("partial-evaluation-summary.json",QJsonDocument(evaluation.Report()).toJson());}
TEST_F(AxoneArborIndependentEvaluationCheck, RejectsSwappedSourcePacketBeforeCapture){const auto b=Arbor(2);auto c=Evaluation(b);AxoneArborIndependentEvaluation evaluation(b,c);
    const auto p=evaluation.Next();ASSERT_TRUE(p);auto other=*p;other.trial=c.trials.back();PrepareEvaluation(b,other);evaluation.Queue();b.network->Reset();
    EXPECT_THROW(evaluation.Begin(),std::invalid_argument);EXPECT_TRUE(evaluation.Done());EXPECT_EQ(calculations,0u);}
TEST_F(AxoneArborIndependentEvaluationCheck, RejectsChangedGeneratorAmplitude){const auto b=Arbor(2);auto c=Evaluation(b);AxoneArborIndependentEvaluation evaluation(b,c);
    source->Amplitude=2.;EXPECT_THROW(evaluation.Next(),std::invalid_argument);EXPECT_TRUE(evaluation.Done());EXPECT_EQ(calculations,0u);}
TEST_F(AxoneArborIndependentEvaluationCheck, ColdImportUsesNewBindingsAndTheSameFrozenImages){auto b=Arbor(2);auto c=Evaluation(b);
    c.phase=AxoneArborEvaluationPhase::ColdTargetReplay;c.trials={c.targets[0]};c.testFoilSampleIds.clear();
    const auto archive=NmsdkTools::ExportAxoneArborArchive(b);c.exportManifestSha256=archive["sha256"].toString().toStdString();
    Save("evaluation-frozen-archive.json",QJsonDocument(archive).toJson());AxoneArborIndependentEvaluation old(b,c);ColdArbor(b);
    EXPECT_THROW(old.Next(),std::invalid_argument);b=NmsdkTools::ImportAxoneArborArchive(archive,*model);
    dataset=b.dataset;tree=b.tree;source=b.dataset->GetComponentL<NPulseGeneratorTransit>("Generator1",true);receiver=b.receivers[0].receiver;
    AxoneArborIndependentEvaluation replay(b,c);const auto p=replay.Next();ASSERT_TRUE(p);EvaluationWindow(b,replay,*p);
    EXPECT_TRUE(replay.Complete());Save("cold-evaluation-summary.json",QJsonDocument(replay.Report()).toJson());}

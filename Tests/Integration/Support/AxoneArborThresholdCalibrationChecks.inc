// New joint-Cal controls. These are engineering fixtures, never full M4 P8.
namespace {
AxoneArborThresholdCalibrationConfig JointCalibrationDesign(unsigned n=2,bool cyclic=true){
    AxoneArborThresholdCalibrationConfig c;c.runId="joint_calibration_engineering";
    c.trials={{"target0",{.01,.08},{20,180},600}};
    if(cyclic && n>1)c.trials.push_back({"target1",{.01,.09},{20,200},600});
    c.trials.push_back({"cal_foil",{.01,.1},{20,220},600});c.foilSampleIds={"cal_foil"};
    for(unsigned i=0;i<n;++i){AxoneArborCalibrationRecipient r;r.receiverId="r"+std::to_string(i+1);
        r.targetSampleId=cyclic && i%2?"target1":"target0";r.response.anchor=CalibrationAnchor::LastStimulus;
        r.response.beginOffset=0.;r.response.endOffset.reset();r.response.rejectTargetOutsideWindow=true;c.recipients.push_back(r);}
    c.maximumGlobalPresentations=unsigned(3*c.trials.size());
    c.storeWindow=[](const std::string&,unsigned n,const AxoneArborRecognitionResult&){return std::to_string(n);};
    c.loadObservation=[](const std::string&,const std::string&){return NativeRecognitionTrialObservation{};};return c;
}
}
TEST(AxoneArborCalibrationProjection, ExcludesOtherRecipientsTargetsForEveryRoster){
    for(unsigned n:{1,2,4,8,16})for(bool cyclic:{false,true}){const auto c=JointCalibrationDesign(n,cyclic);
        const auto out=ProjectAxoneArborCalibration(c);ASSERT_EQ(out.size(),n);
        for(unsigned i=0;i<n;++i){ASSERT_EQ(out[i].size(),2u);EXPECT_EQ(c.trials[out[i][0]].sampleId,c.recipients[i].targetSampleId);
            EXPECT_EQ(c.trials[out[i][1]].sampleId,"cal_foil");}}
}
TEST(AxoneArborCalibrationProjection, RejectsUndeclaredTestRow){auto c=JointCalibrationDesign();
    c.trials.push_back({"test_leak",{.01,.11},{20,240},600});EXPECT_THROW(ProjectAxoneArborCalibration(c),std::invalid_argument);}
TEST(AxoneArborCalibrationProjection, RejectsTargetAsItsOwnFoil){auto c=JointCalibrationDesign();c.foilSampleIds[0]="target0";
    EXPECT_THROW(ProjectAxoneArborCalibration(c),std::invalid_argument);}
TEST(AxoneArborCalibrationProjection, RejectsDuplicatePhysicalTicks){auto c=JointCalibrationDesign();c.trials[1].sourceTicks=c.trials[0].sourceTicks;
    EXPECT_THROW(ProjectAxoneArborCalibration(c),std::invalid_argument);}
TEST(AxoneArborCalibrationProjection, RejectsRepeatedPacketUnderAnotherId){auto c=JointCalibrationDesign();c.trials[1].isi=c.trials[0].isi;
    EXPECT_THROW(ProjectAxoneArborCalibration(c),std::invalid_argument);}
TEST(AxoneArborCalibrationProjection, RejectsIncompletePacket){auto c=JointCalibrationDesign();c.trials[0].sourceTicks.pop_back();
    EXPECT_THROW(ProjectAxoneArborCalibration(c),std::invalid_argument);}
TEST(AxoneArborCalibrationProjection, RejectsReorderedCommonFoils){auto c=JointCalibrationDesign();
    c.trials.push_back({"cal_foil2",{.01,.11},{20,240},600});c.foilSampleIds.push_back("cal_foil2");
    std::swap(c.trials[2],c.trials[3]);EXPECT_THROW(ProjectAxoneArborCalibration(c),std::invalid_argument);}
TEST(AxoneArborCalibrationProjection, RejectsDuplicateRecipient){auto c=JointCalibrationDesign();c.recipients[1].receiverId=c.recipients[0].receiverId;
    EXPECT_THROW(ProjectAxoneArborCalibration(c),std::invalid_argument);}
TEST(AxoneArborCalibrationProjection, RejectsMissingDurableSink){auto c=JointCalibrationDesign();c.storeWindow={};
    EXPECT_THROW(ProjectAxoneArborCalibration(c),std::invalid_argument);}
TEST(AxoneArborCalibrationProjection, RejectsMissingOriginalObservationReader){auto c=JointCalibrationDesign();c.loadObservation={};
    EXPECT_THROW(ProjectAxoneArborCalibration(c),std::invalid_argument);}
TEST(AxoneArborCalibrationProjection, RejectsIncompleteCharacterizationBudget){auto c=JointCalibrationDesign();c.maximumGlobalPresentations=1;
    EXPECT_THROW(ProjectAxoneArborCalibration(c),std::invalid_argument);}
TEST(AxoneArborCalibrationProjection, RejectsNonfiniteThresholdBounds){auto c=JointCalibrationDesign();c.recipients[0].maximumThreshold=std::numeric_limits<double>::infinity();
    EXPECT_THROW(ProjectAxoneArborCalibration(c),std::invalid_argument);}

class AxoneArborThresholdCalibrationCheck:public AxoneArborReadoutCheck {
protected:
    // Deliberately tiny M2 engineering observations; full scientific writers
    // must use immutable external files, not this in-memory fixture store.
    std::map<std::string,std::map<std::string,NativeRecognitionTrialObservation>> saved;
    AxoneArborThresholdCalibrationConfig Calibration(const AxoneArborBindings& b){
        auto c=JointCalibrationDesign(unsigned(b.receivers.size()),false);
        c.storeWindow=[this,b](const std::string& phase,unsigned ordinal,const AxoneArborRecognitionResult& result){
            const auto key=phase+"_"+std::to_string(ordinal);QJsonArray observations;
            for(unsigned i=0;i<result.observations.size();++i){saved[key].emplace(b.receivers[i].id,result.observations[i]);
                observations.append(NativeRecognitionTrialJson(result.observations[i]));}
            Save("joint-cal-"+key+".json",QJsonDocument(observations).toJson());return key;};
        c.loadObservation=[this](const std::string& key,const std::string& receiver){return saved.at(key).at(receiver);};return c;
    }
    void Prepare(const AxoneArborCalibrationPresentation& p){
        const auto marker=model->OperationFailureSequence();MDMatrix<double> matrix;matrix.Assign(int(p.trial.isi.size()),1,0.);
        for(unsigned i=0;i<p.trial.isi.size();++i)matrix(int(i),0)=p.trial.isi[i];dataset->MatrixData=matrix;
        Need(dataset->Build(),"joint_cal_fixture_source_build");model->Init();model->Reset();
        NmsdkTools::RequireNativeOperationsUnchanged(*model,marker);
    }
    void Window(AxoneArborThresholdCalibration& calibration,const AxoneArborCalibrationPresentation& p){
        Prepare(p);calibration.Queue();model->Reset();calibration.Begin();
        for(unsigned tick=0;tick<=p.trial.endTick;++tick){model->Calculate();Need(calibration.Observe(),"joint_cal_fixture_observation");environment->IncreaseModelTimeByStep();}
        const auto result=calibration.Finish();Need(result.captureComplete,"joint_cal_fixture_complete_window");
        EXPECT_EQ(result.observations.size(),p.thresholds.size());
    }
    void Scale(unsigned n){
        const auto b=Arbor(n);const auto before=NmsdkTools::IdentifyModel(tree.Get(),{{&source->Output,"source"}});
        AxoneArborThresholdCalibration calibration(b,Calibration(b));unsigned windows=0;
        while(const auto p=calibration.Next()){Window(calibration,*p);ASSERT_LE(++windows,6u);}
        ASSERT_TRUE(calibration.Done());const auto report=calibration.Report();EXPECT_EQ(report["recipients"].toArray().size(),int(n));
        EXPECT_EQ(report["completed_global_observations"].toInt(),int(windows));EXPECT_EQ(report["actual_global_presentations"].toInt(),int(windows));
        EXPECT_EQ(NmsdkTools::IdentifyModel(tree.Get(),{{&source->Output,"source"}}),before);
        EXPECT_FALSE(report["independent_test_performed"].toBool());EXPECT_FALSE(report["full_P8_accepted"].toBool());
        Save("joint-calibration-summary.json",QJsonDocument(report).toJson());
    }
};
TEST_F(AxoneArborThresholdCalibrationCheck, OneRecipientUsesTheSamePrimaryCalProjection){Scale(1);}
TEST_F(AxoneArborThresholdCalibrationCheck, TwoRecipientsShareOneActualWindow){Scale(2);}
TEST_F(AxoneArborThresholdCalibrationCheck, FourRecipientsPreserveEveryPrimaryProjection){Scale(4);}
TEST_F(AxoneArborThresholdCalibrationCheck, EightRecipientsKeepSeparateThresholdDecisions){Scale(8);}
TEST_F(AxoneArborThresholdCalibrationCheck, SixteenRecipientsRetainOnePrimaryMatrixAtATime){Scale(16);}
TEST_F(AxoneArborThresholdCalibrationCheck, MissingWholeRootResetFailsBeforeCalculation){
    const auto b=Arbor(2);AxoneArborThresholdCalibration calibration(b,Calibration(b));const auto p=calibration.Next();ASSERT_TRUE(p);
    Prepare(*p);calibration.Queue();const auto time=environment->GetTime().GetTime();
    EXPECT_THROW(calibration.Begin(),std::invalid_argument);EXPECT_EQ(environment->GetTime().GetTime(),time);EXPECT_TRUE(calibration.Done());
}
TEST_F(AxoneArborThresholdCalibrationCheck, StoredObservationMutationCannotSelectAThreshold){
    const auto b=Arbor(2);auto c=Calibration(b);const auto load=c.loadObservation;
    c.loadObservation=[load](const std::string& key,const std::string& id){auto o=load(key,id);o.request.label="changed";return o;};
    AxoneArborThresholdCalibration calibration(b,c);const auto first=calibration.Next();ASSERT_TRUE(first);Window(calibration,*first);
    const auto second=calibration.Next();ASSERT_TRUE(second);EXPECT_THROW(Window(calibration,*second),std::invalid_argument);
    EXPECT_TRUE(calibration.Done());EXPECT_EQ(calibration.Report()["state"],QJsonValue("InvalidObservation"));
}
TEST_F(AxoneArborThresholdCalibrationCheck, OmittingAPhysicalRecipientFailsBeforeMutation){
    const auto b=Arbor(2);auto c=Calibration(b);c.recipients.pop_back();const auto before=NmsdkTools::IdentifyModel(model.Get());
    EXPECT_THROW(AxoneArborThresholdCalibration(b,c),std::invalid_argument);EXPECT_EQ(NmsdkTools::IdentifyModel(model.Get()),before);
}

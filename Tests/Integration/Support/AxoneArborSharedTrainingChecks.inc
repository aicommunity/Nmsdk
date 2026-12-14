// Real C++/native fixtures. They are declarations until a captured server run.
class AxoneArborSharedTrainingCheck:public AxoneSharedDelayTransactionCheck {
protected:
    std::vector<QJsonObject> searchAttempts;
    AxoneArborSharedTrainingConfig Search(const AxoneArborBindings& b){
        AxoneArborSharedTrainingConfig q;q.runId="shared_search_engineering";
        q.paths={{"First.Delay1",1,100},{"Last.Delay1",1,100}};q.stepTicks={1};
        q.maximumCandidates=2;q.maximumCommits=1;q.maximumTotalSamples=4808;
        q.calibration=TransactionConfig(b);q.calibration.edits.clear();q.calibration.runId.clear();
        q.calibration.onSample=[this,b](const std::string& phase,const std::string& trial,const AxoneArborSample& sample,const std::vector<NativeRecognitionTrialSample>& frames){
            EXPECT_EQ(frames.size(),b.receivers.size());const auto key="search"+std::to_string(searchAttempts.size()+1)+"_"+phase+"_"+trial;
            auto& stream=transactionTraces[key];if(!stream){stream=std::make_unique<std::ostringstream>();stream->imbue(std::locale::classic());
                *stream<<std::setprecision(17);JointHeader(b,*stream);}JointRow(sample,*stream);
        };
        q.calibration.onWindow=[this,b](const std::string& phase,const std::string& trial,const AxoneArborReadoutResult& physical,const std::vector<NativeRecognitionTrialObservation>& native){
            const auto key="search"+std::to_string(searchAttempts.size()+1)+"_"+phase+"_"+trial;const auto found=transactionTraces.find(key);
            if(found!=transactionTraces.end())Save(key+".csv",QByteArray::fromStdString(found->second->str()));ReportJoint(physical,key);
            for(std::size_t i=0;i<native.size();++i)Save(key+"_"+b.receivers[i].id+"_native.json",QJsonDocument(NativeRecognitionTrialJson(native[i])).toJson());
        };
        q.onAttempt=[this](unsigned ordinal,const QJsonObject& full){EXPECT_EQ(ordinal,searchAttempts.size()+1);
            searchAttempts.push_back(full);Save("search-attempt"+std::to_string(ordinal)+".json",QJsonDocument(full).toJson());};return q;
    }
    void Diagnostic(const AxoneArborBindings& b){
        for(const auto& item:b.receivers)item.receiver->GetComponentL<NPulseLTZoneCommon>("LTZone",true)->Threshold=1000.;InitDependencies();Reset();
    }
    void Reject(const AxoneArborBindings& b,AxoneArborSharedTrainingConfig q){
        const auto before=NmsdkTools::IdentifyModel(model.Get());AxoneArborSharedTraining training(model.Get(),b,q);
        EXPECT_THROW(training.Start(),std::invalid_argument);EXPECT_TRUE(training.Failed());EXPECT_TRUE(training.Finished());
        EXPECT_TRUE(searchAttempts.empty());EXPECT_EQ(NmsdkTools::IdentifyModel(model.Get()),before);EXPECT_EQ(environment->GetTime().GetTime(),0u);
        Save("shared-search-rejection.json",QJsonDocument(training.Report()).toJson());
    }
    void Bounded(unsigned count,AxoneSharedSearchMode mode=AxoneSharedSearchMode::RelativePairs){
        const auto b=Arbor(count);Diagnostic(b);const auto before=NmsdkTools::IdentifyModel(model.Get());auto q=Search(b);q.mode=mode;
        AxoneArborSharedTraining training(model.Get(),b,q);training.Start();while(training.Step()){}
        EXPECT_TRUE(training.Finished());EXPECT_FALSE(training.Failed());EXPECT_FALSE(training.RecoveryRequired());
        const auto report=training.Report();EXPECT_EQ(report["state"].toString(),"CandidateBudgetExhausted");EXPECT_EQ(searchAttempts.size(),2u);
        EXPECT_EQ(report["reserved_samples"].toDouble(),4808.);EXPECT_EQ(report["observed_sample_callbacks"].toDouble(),4808.);
        EXPECT_EQ(report["commits"].toInt(),0);EXPECT_EQ(NmsdkTools::IdentifyModel(model.Get()),before);EXPECT_EQ(environment->GetTime().GetTime(),0u);
        for(const auto& attempt:searchAttempts){EXPECT_TRUE(attempt["candidate_quality_evaluated"].toBool());EXPECT_FALSE(attempt["any_trial_improved"].toBool());
            EXPECT_FALSE(attempt["physical_commit_performed"].toBool());EXPECT_EQ(attempt["baseline"].toArray().size(),int(2*count));}
        EXPECT_FALSE(report["training_attested"].toBool());EXPECT_FALSE(report["classification_attested"].toBool());
        EXPECT_TRUE(report["fresh_live_joint_readout_required"].toBool());EXPECT_TRUE(report["independent_Cal_Test_required"].toBool());
        Save("shared-search.json",QJsonDocument(report).toJson());
    }
    void Improves(AxoneSharedSearchMode mode){
        const auto b=Arbor(2);for(const auto& item:b.receivers)item.receiver->GetComponentL<NPulseLTZoneCommon>("LTZone",true)->Threshold=1e-6;
        InitDependencies();Reset();auto baseline=TransactionConfig(b);for(auto& criterion:baseline.criteria){criterion.response.anchor=CalibrationAnchor::Onset;criterion.response.rejectTargetOutsideWindow=false;}
        AxoneSharedDelayTransaction probe(model.Get());ASSERT_TRUE(probe.Evaluate(b,baseline));
        const auto events=probe.Report()["baseline"].toArray()[0].toObject()["spike_times_s"].toArray();ASSERT_FALSE(events.isEmpty());
        const double first=events[0].toDouble();ASSERT_TRUE(probe.Cancel("fixture_design_frozen_before_search"));
        auto q=Search(b);q.mode=mode;
        // Engineering positive control, not a Cal/Test result. The response
        // window is declared BEFORE Start and remains fixed during the search.
        for(auto& criterion:q.calibration.criteria){criterion.response.anchor=CalibrationAnchor::Onset;criterion.response.rejectTargetOutsideWindow=false;
            criterion.response.beginOffset=first-.01+.00025;criterion.response.endOffset=first-.01+.00075;}
        const auto before=NmsdkTools::IdentifyModel(model.Get());const auto life=model->ObserveLifecycle();
        AxoneArborSharedTraining training(model.Get(),b,q);training.Start();ASSERT_TRUE(training.Step());
        ASSERT_EQ(searchAttempts.size(),1u);const auto attempt=searchAttempts.front();
        EXPECT_TRUE(attempt["physical_commit_performed"].toBool())<<QJsonDocument(attempt).toJson().constData();
        EXPECT_TRUE(attempt["any_trial_improved"].toBool());EXPECT_TRUE(attempt["no_previously_correct_trial_lost"].toBool());
        EXPECT_NE(NmsdkTools::IdentifyModel(model.Get()),before);EXPECT_TRUE(life.IsCurrent());EXPECT_EQ(environment->GetTime().GetTime(),0u);
        EXPECT_FALSE(training.Step());EXPECT_EQ(training.Report()["state"].toString(),"CommitBudgetExhausted");
        Save("shared-search-positive.json",QJsonDocument(training.Report()).toJson());
    }
};
TEST_F(AxoneArborSharedTrainingCheck, TwoRecipientsKeepTheirWholeNativeMatrices){Bounded(2);}
TEST_F(AxoneArborSharedTrainingCheck, FourRecipientsKeepTheirWholeNativeMatrices){Bounded(4);}
TEST_F(AxoneArborSharedTrainingCheck, EightRecipientsKeepTheirWholeNativeMatrices){Bounded(8);}
TEST_F(AxoneArborSharedTrainingCheck, SixteenRecipientsKeepTheirWholeNativeMatrices){Bounded(16);}
TEST_F(AxoneArborSharedTrainingCheck, UniformParameterShiftIsDeclaredAsASeparateControl){Bounded(2,AxoneSharedSearchMode::UniformShiftControl);}
TEST_F(AxoneArborSharedTrainingCheck, RelativeSearchCanCommitOnlyANativeStrictImprovement){Improves(AxoneSharedSearchMode::RelativePairs);}
TEST_F(AxoneArborSharedTrainingCheck, UniformControlCanCommitWithoutBecomingARecognitionCertificate){Improves(AxoneSharedSearchMode::UniformShiftControl);}
TEST_F(AxoneArborSharedTrainingCheck, TestCannotChooseAnySearchMove){const auto b=Arbor(2);Reset();auto q=Search(b);q.calibration.trials[1].split="test";Reject(b,q);}
TEST_F(AxoneArborSharedTrainingCheck, EveryActualReceiverMustHaveAFrozenCriterion){const auto b=Arbor(2);Reset();auto q=Search(b);q.calibration.criteria.pop_back();Reject(b,q);}
TEST_F(AxoneArborSharedTrainingCheck, MissingExternalJournalFailsBeforeCalculation){const auto b=Arbor(2);Reset();auto q=Search(b);q.onAttempt={};Reject(b,q);}
TEST_F(AxoneArborSharedTrainingCheck, AWholeCalibrationPairMustFitBeforeTheFirstAttempt){const auto b=Arbor(2);Reset();auto q=Search(b);q.maximumTotalSamples=2403;Reject(b,q);}
TEST_F(AxoneArborSharedTrainingCheck, DuplicateAndOffGridPathsFailBeforeCalculation){
    const auto b=Arbor(2);Reset();auto q=Search(b);q.paths[1]=q.paths[0];Reject(b,q);
    q=Search(b);tree->GetComponentL<NAxoneDelay>("First.Delay1",true)->DelayTime=.00225;InitDependencies();Reset();Reject(b,q);
}
TEST_F(AxoneArborSharedTrainingCheck, APathWithOnlyOneActualReceiverIsNotShared){const auto b=Arbor(1);Reset();Reject(b,Search(b));}
TEST_F(AxoneArborSharedTrainingCheck, OmittedActualReceiversCannotBeHiddenByTheCallerRoster){auto b=Arbor(4);Reset();b.receivers.pop_back();b.receivers.pop_back();Reject(b,Search(b));}
TEST_F(AxoneArborSharedTrainingCheck, TheWholeSearchBudgetIsNotResetAfterRejection){
    const auto b=Arbor(2);Diagnostic(b);auto q=Search(b);q.maximumTotalSamples=2404;
    AxoneArborSharedTraining training(model.Get(),b,q);training.Start();ASSERT_TRUE(training.Step());EXPECT_FALSE(training.Step());
    EXPECT_EQ(training.Report()["state"].toString(),"SampleBudgetExhausted");EXPECT_EQ(searchAttempts.size(),1u);EXPECT_EQ(training.Report()["reserved_samples"].toDouble(),2404.);
}
TEST_F(AxoneArborSharedTrainingCheck, BusySharedAuthorityStopsWithoutAnyNativeWindow){
    const auto b=Arbor(2);Reset();auto q=Search(b);AxoneDelayAuthority other(model.Get());ASSERT_TRUE(other.TryAcquire({tree->GetComponentL<NAxoneDelay>("First.Delay1",true)}));
    AxoneArborSharedTraining training(model.Get(),b,q);training.Start();EXPECT_TRUE(training.Step());EXPECT_TRUE(training.Failed());
    ASSERT_EQ(searchAttempts.size(),1u);EXPECT_TRUE(searchAttempts[0]["windows"].toArray().isEmpty());EXPECT_EQ(training.Report()["observed_sample_callbacks"].toDouble(),0.);
}
TEST_F(AxoneArborSharedTrainingCheck, ForeignThresholdEditRevokesTheSearchBeforeAnotherWindow){
    const auto b=Arbor(2);Reset();AxoneArborSharedTraining training(model.Get(),b,Search(b));training.Start();
    b.receivers.back().receiver->GetComponentL<NPulseLTZoneCommon>("LTZone",true)->Threshold=2.;
    EXPECT_THROW(training.Step(),std::invalid_argument);EXPECT_TRUE(training.RecoveryRequired());EXPECT_TRUE(searchAttempts.empty());
}
TEST_F(AxoneArborSharedTrainingCheck, AForeignResetCannotBeHiddenByIdenticalPhysicalParameters){
    const auto b=Arbor(2);Reset();AxoneArborSharedTraining training(model.Get(),b,Search(b));training.Start();model->Reset();
    EXPECT_THROW(training.Step(),std::invalid_argument);EXPECT_TRUE(training.RecoveryRequired());EXPECT_TRUE(searchAttempts.empty());
}
TEST_F(AxoneArborSharedTrainingCheck, FailedRawSinkRetainsTheFailedTransactionAndWholeReservation){
    const auto b=Arbor(2);Reset();auto q=Search(b);const auto before=NmsdkTools::IdentifyModel(model.Get());
    q.calibration.onSample=[](const std::string&,const std::string&,const AxoneArborSample&,const std::vector<NativeRecognitionTrialSample>&){throw std::runtime_error("shared_search_raw_sink_fault");};
    AxoneArborSharedTraining training(model.Get(),b,q);training.Start();EXPECT_TRUE(training.Step());EXPECT_TRUE(training.Failed());
    EXPECT_EQ(searchAttempts.size(),1u);EXPECT_EQ(training.Report()["reserved_samples"].toDouble(),2404.);EXPECT_EQ(NmsdkTools::IdentifyModel(model.Get()),before);
}
TEST_F(AxoneArborSharedTrainingCheck, ParameterUniformityDoesNotMasqueradeAsRelativeTickTransfer){
    const auto b=Arbor(2);Diagnostic(b);auto q=Search(b);AxoneArborSharedTraining training(model.Get(),b,q);training.Start();ASSERT_TRUE(training.Step());
    const auto edits=searchAttempts[0]["design"].toObject()["edits"].toArray();ASSERT_EQ(edits.size(),2);
    EXPECT_EQ(std::floor(edits[0].toObject()["delay_s"].toDouble()*2000),5.);EXPECT_EQ(std::floor(edits[1].toObject()["delay_s"].toDouble()*2000),3.);
    training.Stop("fixture_complete");EXPECT_FALSE(training.Step());EXPECT_EQ(training.Report()["reserved_samples"].toDouble(),2404.);
}
TEST_F(AxoneArborSharedTrainingCheck, AJournalCannotRecursivelyStartAnotherPhysicalAttempt){
    const auto b=Arbor(2);Diagnostic(b);auto q=Search(b);const auto journal=q.onAttempt;
    AxoneArborSharedTraining* active=nullptr;
    q.onAttempt=[&](unsigned ordinal,const QJsonObject& full){journal(ordinal,full);
        EXPECT_THROW(active->Step(),std::invalid_argument);
        EXPECT_THROW(active->Stop("reentrant"),std::invalid_argument);};
    AxoneArborSharedTraining training(model.Get(),b,q);active=&training;training.Start();ASSERT_TRUE(training.Step());
    EXPECT_EQ(searchAttempts.size(),1u);EXPECT_EQ(training.Report()["reserved_samples"].toDouble(),2404.);EXPECT_FALSE(training.Failed());
    training.Stop("fixture_complete");
}

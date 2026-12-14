static_assert(!std::is_default_constructible_v<AxonePrivatePeerWitness>);
static_assert(!std::is_copy_constructible_v<AxonePrivatePeerWitness>);
static_assert(!std::is_constructible_v<AxonePrivatePeerWitness,QJsonObject>);
class AxonePrivatePeerContinuationCheck:public AxoneArborFeedbackCohortCheck {
protected:
    AxoneArborBindings bound;
    std::unique_ptr<AxoneArborTrainingCohort> cohort;
    std::vector<UEPtr<NNeuronAxoneTimeLearner>> nodes;
    std::vector<bool> managed;
    std::ostringstream rawWindow;unsigned windowSerial=0,samples=0;
    bool feedbackObserved=false;
    void Trace(const AxoneNativeSample& sample){
        feedbackObserved|=sample.neuronOutput>.5;
        EXPECT_EQ(sample.tick,samples++);rawWindow<<sample.tick<<','<<sample.time<<','<<sample.source;
        for(double value:sample.terminals)rawWindow<<','<<value;
        for(double value:sample.somas)rawWindow<<','<<value;
        rawWindow<<','<<sample.decisionPotential<<','<<sample.neuronOutput;
    }
    void Local(unsigned epochs=2,AxoneLocalFeedbackMode mode=AxoneLocalFeedbackMode::PhysicalTeacher){
        bound=PrivateArbor(2);auto plan=FeedbackPlan(bound,mode);
        for(unsigned i=0;i<2;++i){plan.controllers[i].maximumPresentations=4+epochs;
            plan.training[i].maximumPresentations=4+epochs;plan.training[i].learningPresentations=epochs;plan.training[i].plasticityEnabled=true;
            plan.training[i].onSample=[this](const AxoneLocalSample& sample){Trace(sample.physical);rawWindow<<','<<sample.feedbackOrigin;
                for(double value:sample.feedback)rawWindow<<','<<value;rawWindow<<'\n';};}
        cohort=std::make_unique<AxoneArborTrainingCohort>("private_local",bound,plan.controllers,plan.feedback);Need(cohort->Attach(),"private_local_attach");
        for(const auto& item:cohort->Controllers())nodes.push_back(item.controller);managed={false,false};
        for(unsigned i=0;i<2;++i)nodes[i]->BeginLocalTraining("local_"+std::to_string(i),cohort->Feedback(bound.receivers[i].id),plan.training[i]);
    }
    void Managed(Normalization normalization=Normalization::SynapseCount,bool mixed=false,bool physicalBankControl=false){
        bound=PrivateArbor(2);
        if(physicalBankControl){NmsdkTests::ApplyAxoneBankFeedbackControl(bound.receivers[0].receiver);
            Save("normalization-control.json",QJsonDocument(NmsdkTests::AxoneBankFeedbackControlDescription()).toJson());}
        auto items=Items(bound);auto local=FeedbackPlan(bound);
        std::vector<AxoneArborTrainingControllerSpec> specs;std::vector<AxoneArborTrainingFeedbackSpec> feedback;
        for(unsigned i=0;i<2;++i){auto spec=items[i].controller;spec.controllerName="Private_"+spec.receiverId;
            spec.maximumPresentations=64;items[i].training.maximumPresentations=64;items[i].training.normalization=normalization;
            items[i].training.tolerances.amplitudeAbsolute=0.;items[i].training.tolerances.amplitudeRelative=0.;
            if(physicalBankControl&&i==0)NmsdkTests::ConfigureAxoneBankFeedbackTolerance(items[i].training);
            items[i].training.onSample=[this](const AxoneNativeSample& sample){Trace(sample);rawWindow<<'\n';};
            if(mixed&&i==1){spec.controllerVersion=3;spec.maximumPresentations=7;feedback.push_back(local.feedback[i]);
                local.training[i].maximumPresentations=7;local.training[i].learningPresentations=3;local.training[i].plasticityEnabled=true;
                local.training[i].onSample=[this](const AxoneLocalSample& sample){Trace(sample.physical);rawWindow<<','<<sample.feedbackOrigin;
                    for(double value:sample.feedback)rawWindow<<','<<value;rawWindow<<'\n';};}
            specs.push_back(spec);}
        cohort=std::make_unique<AxoneArborTrainingCohort>("private_managed",bound,specs,feedback);Need(cohort->Attach(),"private_managed_attach");
        for(const auto& item:cohort->Controllers())nodes.push_back(item.controller);managed={true,!mixed};
        for(unsigned i=0;i<2;++i)if(managed[i])nodes[i]->BeginManagedTraining("managed_"+std::to_string(i),items[i].training);
            else nodes[i]->BeginLocalTraining("local_"+std::to_string(i),cohort->Feedback(bound.receivers[i].id),local.training[i]);
    }
    QJsonObject Report(unsigned i){return managed[i]?nodes[i]->ManagedTrainingReport():nodes[i]->LocalTrainingReport();}
    void BeginWindow(unsigned i){
        samples=0;rawWindow.str("");rawWindow.clear();rawWindow.imbue(std::locale::classic());rawWindow<<std::setprecision(17);
        if(managed[i])Need(bool(nodes[i]->NextManagedPresentation()),"private_managed_next");
        else Need(bool(nodes[i]->NextLocalPresentation()),"private_local_next");
        Reset();if(managed[i])nodes[i]->BeginManagedPresentation();else nodes[i]->BeginLocalPresentation();
    }
    void EndWindow(unsigned i){
        for(unsigned tick=0;tick<=600;++tick){model->Calculate();environment->IncreaseModelTimeByStep();}
        const auto result=managed[i]?nodes[i]->FinishManagedPresentation():nodes[i]->FinishLocalPresentation();
        const auto name="private-peer-window"+std::to_string(windowSerial++);AxoneNativeProbeCheck::Record(result,name);
        Save(name+".csv",QByteArray::fromStdString(rawWindow.str()));Need(result.captureComplete&&result.packetPreserved&&samples==601,"private_peer_complete_physical_window");
    }
    void Window(unsigned i){BeginWindow(i);EndWindow(i);}
    void References(){for(unsigned i=0;i<2;++i)for(unsigned j=0;j<2;++j)Window(i);}
    std::shared_ptr<const AxonePrivatePeerWitness> Step(unsigned i){
        const auto peer=1-i;const auto before=Report(peer);cohort->BeginPrivateStep(bound.receivers[i].id);
        unsigned windows=0;do{Window(i);Need(++windows<=64,"private_step_bound");}while(!cohort->PrivateStepReady(bound.receivers[i].id));
        const auto proof=cohort->FinishPrivateStep();Need(bool(proof),"private_peer_witness_missing");
        const auto after=Report(peer);
        for(const auto* key:{"requested_presentations","actual_presentations","completed_observations","maximum_presentations","model_epoch","state","journal","edit_journal"})
            EXPECT_EQ(before[key],after[key])<<key;
        EXPECT_EQ(after["peer_transitions"].toArray().size(),before["peer_transitions"].toArray().size()+1);
        EXPECT_EQ(proof->Report()["peer_transitions_applied"].toInt(),1);EXPECT_FALSE(proof->Report()["native_execution_attested"].toBool());
        return proof;
    }
    void SaveCohort(bool controllers=false){Save("private-peer-cohort.json",QJsonDocument(cohort->Report()).toJson());
        if(controllers){Save("private-actor-training.json",QJsonDocument(Report(0)).toJson());
            Save("private-peer-training.json",QJsonDocument(Report(1)).toJson());}}
    void BankStep(Normalization normalization,bool physicalBankControl=true){
        Managed(normalization,true,physicalBankControl);References();bool bank=false;
        for(unsigned i=0;i<12&&!bank;++i){const auto report=Report(0);if(report["state"]==QJsonValue("Exact")||report["state"]==QJsonValue("BudgetExhausted")||report["state"]==QJsonValue("OutsideTolerance"))break;
            bank=Step(0)->Report()["receiving_bank_changed"].toBool();}
        if(physicalBankControl){EXPECT_TRUE(bank);EXPECT_TRUE(feedbackObserved);}
        else{EXPECT_FALSE(bank);EXPECT_EQ(Report(0)["state"],QJsonValue("Exact"));}
        EXPECT_EQ(Report(1)["actual_presentations"].toInt(),2);
        // The original paused local peer resumes with its old references.
        EXPECT_NO_THROW(Step(1));SaveCohort(true);
    }
    void TearDown()override{
        if(cohort){try{cohort->Cancel("private_fixture_closed");}catch(...){}cohort.reset();}
        AxoneArborFeedbackCohortCheck::TearDown();
    }
};
TEST_F(AxonePrivatePeerContinuationCheck, RequiresBothOriginalReferenceCapturesBeforeAnyPrivateStep){
    Local();EXPECT_THROW(cohort->BeginPrivateStep(bound.receivers[0].id),std::invalid_argument);Window(0);Window(0);
    EXPECT_THROW(cohort->BeginPrivateStep(bound.receivers[0].id),std::invalid_argument);EXPECT_TRUE(nodes[0]->PrivateMutationReceipts().empty());
    Window(1);Window(1);EXPECT_NO_THROW(Step(0));SaveCohort();
}
TEST_F(AxonePrivatePeerContinuationCheck, AlternatingTeacherStepsKeepHistoriesBudgetsAndFractionalDelays){
    Local(3);References();bool changed=false,fractional=false;
    for(unsigned round=0;round<3;++round)for(unsigned i=0;i<2;++i){changed=Step(i)->Report()["tree_changed"].toBool()||changed;
        for(const auto& row:Report(1-i)["peer_transitions"].toArray())for(const auto& v:row.toObject()["latent_ticks"].toArray())fractional|=std::floor(v.toDouble())!=v.toDouble();}
    EXPECT_TRUE(changed);EXPECT_TRUE(fractional);EXPECT_TRUE(cohort->Report()["interleaved_training_performed"].toBool());
    EXPECT_EQ(Report(0)["actual_presentations"].toInt(),7);EXPECT_EQ(Report(1)["actual_presentations"].toInt(),7);SaveCohort();
}
TEST_F(AxonePrivatePeerContinuationCheck, ActualReceiverFeedbackNeedsNoTeacherToResumeAPausedPeer){
    Local(2,AxoneLocalFeedbackMode::ReceiverActivity);References();
    EXPECT_NO_THROW(Step(0));
    EXPECT_NO_THROW(Step(1));SaveCohort();
}
TEST_F(AxonePrivatePeerContinuationCheck, ManagedNsRoundsRetainTheOriginalReferencesAndSearchBudget){Managed();References();Step(0);Step(1);SaveCohort();}
TEST_F(AxonePrivatePeerContinuationCheck, ManagedRsRoundsRetainTheOriginalReferencesAndSearchBudget){Managed(Normalization::TipResistance);References();Step(0);Step(1);SaveCohort();}
TEST_F(AxonePrivatePeerContinuationCheck, ActualNsBankReplacementRefreshesOnlyItsRetainedFeedbackReceiver){BankStep(Normalization::SynapseCount);}
TEST_F(AxonePrivatePeerContinuationCheck, ActualRsBankReplacementRefreshesOnlyItsRetainedFeedbackReceiver){BankStep(Normalization::TipResistance);}
TEST_F(AxonePrivatePeerContinuationCheck, PassiveNsExactResumesThePeerWithoutInventingABankWrite){BankStep(Normalization::SynapseCount,false);}
TEST_F(AxonePrivatePeerContinuationCheck, PassiveRsExactResumesThePeerWithoutInventingABankWrite){BankStep(Normalization::TipResistance,false);}
TEST_F(AxonePrivatePeerContinuationCheck, AForeignSourceChangeCannotIssueAPeerWitness){
    Local();References();cohort->BeginPrivateStep(bound.receivers[0].id);Window(0);source->Amplitude=2.;const auto time=environment->GetTime().GetTime();
    EXPECT_THROW(cohort->FinishPrivateStep(),std::invalid_argument);EXPECT_TRUE(cohort->RecoveryRequired());
    EXPECT_EQ(environment->GetTime().GetTime(),time);EXPECT_EQ(source->Amplitude.GetData(),2.);EXPECT_TRUE(Report(1)["peer_transitions"].toArray().empty());SaveCohort();
}
TEST_F(AxonePrivatePeerContinuationCheck, AForeignPrivateTerminalEditCannotBeRebasedAsTheActorsWrite){
    Local();References();cohort->BeginPrivateStep(bound.receivers[0].id);Window(0);
    auto other=bound.tree->GetPortComponent(bound.receivers[1].paths.front().port)->GetComponentL<NAxoneDelay>("Delay1",true);ASSERT_TRUE(other);
    other->DelayTime=other->DelayTime.GetData()+.0005;other->Build();EXPECT_THROW(cohort->FinishPrivateStep(),std::invalid_argument);
    EXPECT_TRUE(cohort->RecoveryRequired());EXPECT_TRUE(Report(1)["peer_transitions"].toArray().empty());SaveCohort();
}
TEST_F(AxonePrivatePeerContinuationCheck, AnOpenWindowRefusesSealingWithoutStoppingThePresentation){
    Local();References();cohort->BeginPrivateStep(bound.receivers[0].id);BeginWindow(0);const auto time=environment->GetTime().GetTime();
    EXPECT_THROW(cohort->FinishPrivateStep(),std::invalid_argument);EXPECT_FALSE(cohort->RecoveryRequired());EXPECT_TRUE(nodes[0]->IsPresentationOpen());
    EXPECT_EQ(environment->GetTime().GetTime(),time);EndWindow(0);const auto proof=cohort->FinishPrivateStep();
    EXPECT_THROW(cohort->FinishPrivateStep(),std::invalid_argument);auto copy=proof->Report();copy["peer_transitions_applied"]=99;
    EXPECT_EQ(proof->Report()["peer_transitions_applied"].toInt(),1);SaveCohort();
}
TEST_F(AxonePrivatePeerContinuationCheck, AFinalVerificationPassRemainsUnsplitAtTheSafeBoundary){
    Local(1);References();cohort->BeginPrivateStep(bound.receivers[0].id);Window(0);
    EXPECT_FALSE(cohort->PrivateStepReady(bound.receivers[0].id));EXPECT_THROW(cohort->FinishPrivateStep(),std::invalid_argument);
    EXPECT_FALSE(cohort->RecoveryRequired());EXPECT_THROW(cohort->BeginPrivateStep(bound.receivers[1].id),std::invalid_argument);
    Window(0);Window(0);const auto proof=cohort->FinishPrivateStep();EXPECT_EQ(proof->Report()["actual_actor_presentations"].toInt(),3);SaveCohort();
}
TEST_F(AxonePrivatePeerContinuationCheck, CancellationKeepsTheActualPrivatePhysicsAndClosesOwnedSessions){
    Local();References();cohort->BeginPrivateStep(bound.receivers[0].id);Window(0);const auto time=environment->GetTime().GetTime();
    const auto physical=NmsdkTools::IdentifyModel(tree.Get(),{{&source->Output,"source"}});EXPECT_TRUE(cohort->Cancel("private_step_interrupted"));
    EXPECT_EQ(NmsdkTools::IdentifyModel(tree.Get(),{{&source->Output,"source"}}),physical);EXPECT_EQ(environment->GetTime().GetTime(),time);
    EXPECT_TRUE(cohort->Report()["verified_private_steps"].toArray().empty());SaveCohort();
}

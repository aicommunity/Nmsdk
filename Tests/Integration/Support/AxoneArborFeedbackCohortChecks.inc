// Real owner, helpers, admission and first local windows. Full interleaving
// requires its separate private-change witness and measurement barriers.
class AxoneArborFeedbackCohortCheck:public AxoneArborLocalSequenceCheck {
protected:
    struct Plan {
        std::vector<AxoneArborTrainingControllerSpec> controllers;
        std::vector<AxoneArborTrainingFeedbackSpec> feedback;
        std::vector<AxoneLocalTrainingConfig> training;
    };
    Plan FeedbackPlan(const AxoneArborBindings& b,AxoneLocalFeedbackMode mode=AxoneLocalFeedbackMode::PhysicalTeacher){
        Plan result;for(const auto& item:LocalItems(b,mode,false)){
            auto controller=item.controller;controller.controllerName="FeedbackController_"+controller.receiverId;result.controllers.push_back(controller);
            AxoneArborTrainingFeedbackSpec feedback;feedback.receiverId=controller.receiverId;feedback.auxiliaryPrefix="Feedback_"+controller.receiverId;
            feedback.mode=mode;feedback.endTick=item.training.endTick;feedback.teacherFirstIsi=item.training.teacherFirstIsi;
            feedback.delaySeconds=item.feedbackDelaySeconds;result.feedback.push_back(feedback);result.training.push_back(item.training);}
        return result;
    }
    void FeedbackRecord(const AxoneArborTrainingCohort& group){Save("feedback-cohort.json",QJsonDocument(group.Report()).toJson());}
    void FeedbackScale(unsigned count,AxoneLocalFeedbackMode mode=AxoneLocalFeedbackMode::PhysicalTeacher){
        const auto b=PrivateArbor(count);const auto expected=DirectJoint(b,"feedback_before");Reset();const auto plan=FeedbackPlan(b,mode);
        const auto before=NmsdkTools::IdentifyModel(model.Get());const auto life=source->ObserveLifecycle();const auto time=environment->GetTime().GetTime();
        AxoneArborTrainingCohort group("feedback_roster",b,plan.controllers,plan.feedback);ASSERT_TRUE(group.Attach())<<QJsonDocument(group.Report()).toJson().constData();
        EXPECT_TRUE(life.IsCurrent());EXPECT_EQ(environment->GetTime().GetTime(),time);ASSERT_EQ(group.Controllers().size(),count);
        std::vector<NameT> order;model->GetComponentsList(order);const auto position=[&](const std::string& name){return std::find(order.begin(),order.end(),name)-order.begin();};
        for(unsigned i=0;i<count;++i){const auto feedback=group.Feedback(b.receivers[i].id);ASSERT_TRUE(feedback.cohort);ASSERT_EQ(feedback.routes.size(),2);
            EXPECT_EQ(bool(feedback.teacherDataset),mode==AxoneLocalFeedbackMode::PhysicalTeacher);EXPECT_EQ(feedback.retainedReceivers.size(),count-1);
            EXPECT_NO_THROW(feedback.cohort->CheckController(group.Controllers()[i].controller.Get()));
            for(const auto& route:feedback.routes)for(const auto& controller:group.Controllers())EXPECT_LT(position(route->GetName()),position(controller.controller->GetName()));}
        EXPECT_EQ(DirectJoint(b,"feedback_with_all_helpers"),expected);Reset();
        ASSERT_TRUE(group.Detach())<<QJsonDocument(group.Report()).toJson().constData();FeedbackRecord(group);
        EXPECT_EQ(group.Report()["helpers_remaining"].toInt(),0);EXPECT_FALSE(group.Report()["feedback_admission_current"].toBool());
        EXPECT_EQ(NmsdkTools::IdentifyModel(model.Get()),before);EXPECT_EQ(DirectJoint(b,"feedback_after"),expected);
    }
    void FirstWindow(AxoneLocalFeedbackMode mode,bool partial=false,bool tryDetach=false){
        const auto b=PrivateArbor(2);auto plan=FeedbackPlan(b,mode);unsigned samples=0;double originMaximum=0.;
        AxoneArborTrainingCohort group("local_first",b,plan.controllers,plan.feedback);ASSERT_TRUE(group.Attach())<<QJsonDocument(group.Report()).toJson().constData();
        const auto feedback=group.Feedback(b.receivers[0].id);const auto first=group.Controllers()[0].controller,second=group.Controllers()[1].controller;
        std::ostringstream csv;csv.imbue(std::locale::classic());csv<<std::setprecision(17);
        plan.training[0].onSample=[&](const AxoneLocalSample& sample){EXPECT_EQ(sample.physical.tick,samples++);
            const double actual=feedback.teacherDataset?feedback.teacherDataset->GetComponentL<NPulseGeneratorTransit>("Generator1",true)->Output.GetData()(0,0):b.receivers[0].receiver->Output.GetData()(0,0);
            EXPECT_EQ(sample.feedbackOrigin,actual);originMaximum=std::max(originMaximum,std::abs(actual));csv<<sample.physical.tick<<','<<sample.feedbackOrigin;
            for(double value:sample.feedback)csv<<','<<value;csv<<'\n';};
        ASSERT_NO_THROW(first->BeginLocalTraining("first",feedback,plan.training[0]));
        ASSERT_NO_THROW(second->BeginLocalTraining("second",group.Feedback(b.receivers[1].id),plan.training[1]));
        ASSERT_TRUE(first->NextLocalPresentation());Reset();ASSERT_NO_THROW(first->BeginLocalPresentation());
        if(tryDetach){EXPECT_FALSE(group.Detach());EXPECT_TRUE(first->IsPresentationOpen());EXPECT_FALSE(group.RecoveryRequired());}
        for(unsigned tick=0;tick<=(partial?20u:600u);++tick){model->Calculate();environment->IncreaseModelTimeByStep();}
        if(!partial){const auto result=first->FinishLocalPresentation();EXPECT_TRUE(result.captureComplete);EXPECT_TRUE(result.packetPreserved);
            EXPECT_EQ(samples,601u);if(mode==AxoneLocalFeedbackMode::PhysicalTeacher)EXPECT_GT(originMaximum,.5);}
        Save("feedback-first-window.csv",QByteArray::fromStdString(csv.str()));const auto time=environment->GetTime().GetTime();
        EXPECT_EQ(second->LocalTrainingReport()["actual_presentations"].toInt(),0);EXPECT_TRUE(group.Cancel("fixture_window_closed"));FeedbackRecord(group);
        EXPECT_EQ(environment->GetTime().GetTime(),time);EXPECT_EQ(group.Report()["helpers_remaining"].toInt(),0);
        const auto rows=group.Report()["sessions"].toArray();ASSERT_EQ(rows.size(),4);const auto after=rows[1].toObject()["training"].toObject();
        EXPECT_EQ(after["actual_presentations"].toInt(),1);EXPECT_EQ(after["complete_physical_windows"].toInt(),partial?0:1);
        EXPECT_TRUE(after["physical_feedback_cohort_admission_used"].toBool());
    }
};
TEST_F(AxoneArborFeedbackCohortCheck, OwnsOneTeacherRosterWithoutChangingOriginalWaveforms){FeedbackScale(1);}
TEST_F(AxoneArborFeedbackCohortCheck, OwnsTwoTeacherRostersBeforeAllControllers){FeedbackScale(2);}
TEST_F(AxoneArborFeedbackCohortCheck, OwnsFourTeacherRostersAndRetainsEveryReceiver){FeedbackScale(4);}
TEST_F(AxoneArborFeedbackCohortCheck, OwnsEightTeacherRostersOnTheOriginalTree){FeedbackScale(8);}
TEST_F(AxoneArborFeedbackCohortCheck, OwnsSixteenTeacherRostersWithOneWholePacketSource){FeedbackScale(16);}
TEST_F(AxoneArborFeedbackCohortCheck, TwoReceiverFeedbackRostersUseTheirOwnPhysicalOutputs){FeedbackScale(2,AxoneLocalFeedbackMode::ReceiverActivity);}
TEST_F(AxoneArborFeedbackCohortCheck, SixteenReceiverFeedbackRostersPreserveTheFullArbor){FeedbackScale(16,AxoneLocalFeedbackMode::ReceiverActivity);}
TEST_F(AxoneArborFeedbackCohortCheck, BothTeacherSessionsStartAndTheFirstWindowReadsDeliveredFeedback){FirstWindow(AxoneLocalFeedbackMode::PhysicalTeacher);}
TEST_F(AxoneArborFeedbackCohortCheck, BothReceiverSessionsStartAndReadActualSelectedReceiverActivity){FirstWindow(AxoneLocalFeedbackMode::ReceiverActivity);}
TEST_F(AxoneArborFeedbackCohortCheck, DuplicateHelperPrefixesFailBeforeAnyInsertion){
    const auto b=PrivateArbor(2);auto p=FeedbackPlan(b);p.feedback[1].auxiliaryPrefix=p.feedback[0].auxiliaryPrefix;
    const auto before=NmsdkTools::IdentifyModel(model.Get());AxoneArborTrainingCohort group("duplicate",b,p.controllers,p.feedback);EXPECT_FALSE(group.Attach());
    EXPECT_FALSE(group.RecoveryRequired());EXPECT_EQ(NmsdkTools::IdentifyModel(model.Get()),before);FeedbackRecord(group);
}
TEST_F(AxoneArborFeedbackCohortCheck, InvalidFeedbackTargetCountAndDelayFailBeforeInsertion){
    const auto b=PrivateArbor(2);const auto before=NmsdkTools::IdentifyModel(model.Get());
    for(unsigned variant=0;variant<4;++variant){auto p=FeedbackPlan(b);if(variant==0)p.feedback[0].receiverId="missing";
        else if(variant==1)p.controllers[0].controllerVersion=2;else if(variant==2)p.feedback[0].delaySeconds.pop_back();else p.feedback[0].delaySeconds[0]=-.001;
        AxoneArborTrainingCohort group("invalid",b,p.controllers,p.feedback);EXPECT_FALSE(group.Attach());EXPECT_FALSE(group.RecoveryRequired());
        EXPECT_EQ(NmsdkTools::IdentifyModel(model.Get()),before);}
}
TEST_F(AxoneArborFeedbackCohortCheck, AnAdmissionCannotAuthorizeAnotherController){
    const auto b=PrivateArbor(2);const auto p=FeedbackPlan(b);AxoneArborTrainingCohort group("wrong_controller",b,p.controllers,p.feedback);ASSERT_TRUE(group.Attach());
    auto feedback=group.Feedback(b.receivers[1].id);feedback.cohort=group.Feedback(b.receivers[0].id).cohort;
    EXPECT_THROW(group.Controllers()[1].controller->BeginLocalTraining("wrong",feedback,p.training[1]),std::invalid_argument);EXPECT_TRUE(group.Cancel("fixture_closed"));
}
TEST_F(AxoneArborFeedbackCohortCheck, LegacyBindingsDoNotGainAParticipantWhitelistBypass){
    const auto b=PrivateArbor(2);const auto p=FeedbackPlan(b);AxoneArborTrainingCohort group("legacy",b,p.controllers,p.feedback);ASSERT_TRUE(group.Attach());
    auto feedback=group.Feedback(b.receivers[1].id);feedback.cohort.reset();
    EXPECT_THROW(group.Controllers()[1].controller->BeginLocalTraining("legacy",feedback,p.training[1]),std::invalid_argument);EXPECT_TRUE(group.Cancel("fixture_closed"));
}
TEST_F(AxoneArborFeedbackCohortCheck, DetachedAdmissionsExpireBeforeDereferencingRemovedControllers){
    const auto b=PrivateArbor(2);const auto p=FeedbackPlan(b);AxoneArborTrainingCohort group("expired",b,p.controllers,p.feedback);ASSERT_TRUE(group.Attach());
    const auto feedback=group.Feedback(b.receivers[0].id);const auto controller=group.Controllers()[0].controller.Get();ASSERT_TRUE(group.Detach());
    EXPECT_THROW(feedback.cohort->CheckController(controller),std::invalid_argument);
}
TEST_F(AxoneArborFeedbackCohortCheck, ReboundFeedbackRoutesInvalidateTheRealRoster){
    const auto b=PrivateArbor(2);const auto p=FeedbackPlan(b,AxoneLocalFeedbackMode::ReceiverActivity);AxoneArborTrainingCohort group("rebound",b,p.controllers,p.feedback);ASSERT_TRUE(group.Attach());
    const auto f=group.Feedback(b.receivers[0].id);const auto name=f.routes[0]->GetName();ASSERT_TRUE(model->BreakLink(b.receivers[0].receiver->GetName(),"Output",name,"Input"));
    ASSERT_TRUE(model->CreateLink(b.receivers[1].receiver->GetName(),"Output",name,"Input"));EXPECT_THROW(group.Feedback(b.receivers[0].id),std::invalid_argument);
    EXPECT_FALSE(group.Cancel("rebound"));EXPECT_TRUE(group.RecoveryRequired());
}
TEST_F(AxoneArborFeedbackCohortCheck, ChangedTeacherProfilesCannotBeNormalizedAway){
    const auto b=PrivateArbor(2);const auto p=FeedbackPlan(b);AxoneArborTrainingCohort group("teacher_change",b,p.controllers,p.feedback);ASSERT_TRUE(group.Attach());
    const auto f=group.Feedback(b.receivers[0].id);f.teacherDataset->GetComponentL<NPulseGeneratorTransit>("Generator1",true)->Amplitude=2.;
    EXPECT_THROW(group.Feedback(b.receivers[0].id),std::invalid_argument);EXPECT_FALSE(group.Cancel("teacher_changed"));
}
TEST_F(AxoneArborFeedbackCohortCheck, RemovedHelpersAreRejectedBeforeFollowingTheirOldPointers){
    const auto b=PrivateArbor(2);const auto p=FeedbackPlan(b);AxoneArborTrainingCohort group("removed",b,p.controllers,p.feedback);ASSERT_TRUE(group.Attach());
    const auto f=group.Feedback(b.receivers[0].id);const auto controller=group.Controllers()[0].controller.Get();model->DelComponent(f.routes[0]->GetName(),true);
    EXPECT_THROW(f.cohort->CheckController(controller),std::invalid_argument);
    EXPECT_FALSE(group.Cancel("helper_removed"));EXPECT_TRUE(group.RecoveryRequired());
}
TEST_F(AxoneArborFeedbackCohortCheck, ForeignRootMembershipIsRetainedAndRequiresRecovery){
    const auto b=PrivateArbor(2);const auto p=FeedbackPlan(b);AxoneArborTrainingCohort group("foreign",b,p.controllers,p.feedback);ASSERT_TRUE(group.Attach());
    auto raw=RDK::dynamic_pointer_cast<RDK::UContainer>(model->GetStorage()->TakeObject("NNeuronAxoneTimeLearner"));ASSERT_TRUE(raw);
    raw->Name="ForeignFeedbackController";raw->SetEnvironment(model->GetEnvironment());ASSERT_NE(model->AddComponent(raw),RDK::ForbiddenId);
    EXPECT_FALSE(group.Cancel("foreign_member"));EXPECT_TRUE(group.RecoveryRequired());EXPECT_EQ(model->GetComponentL<RDK::UContainer>(raw->GetName(),true),raw);
}
TEST_F(AxoneArborFeedbackCohortCheck, NestedSchedulerChangesAreRejectedWithUnchangedObjectIdentities){
    const auto b=PrivateArbor(2);const auto p=FeedbackPlan(b);AxoneArborTrainingCohort group("nested_order",b,p.controllers,p.feedback);ASSERT_TRUE(group.Attach());
    const auto f=group.Feedback(b.receivers[0].id);const auto controller=group.Controllers()[0].controller.Get();const auto node=tree->GetComponentByIndex(0);const auto identity=node->ObserveIdentity();
    ASSERT_GT(tree->GetNumComponents(),1);ASSERT_TRUE(tree->SetComponentPosition(node->GetName(),tree->GetNumComponents()-1));EXPECT_TRUE(identity.IsCurrent());
    EXPECT_THROW(f.cohort->CheckController(controller),std::invalid_argument);EXPECT_FALSE(group.Cancel("nested_order_changed"));
}
TEST_F(AxoneArborFeedbackCohortCheck, ExplicitInterruptionPreservesTheActualPartialLocalWindow){FirstWindow(AxoneLocalFeedbackMode::PhysicalTeacher,true);}
TEST_F(AxoneArborFeedbackCohortCheck, WholeDetachmentRefusesAnOpenLocalWindow){FirstWindow(AxoneLocalFeedbackMode::PhysicalTeacher,false,true);}
TEST_F(AxoneArborFeedbackCohortCheck, AdmissionDoesNotAuthorizeAForeignPrivateDelayRevision){
    const auto b=PrivateArbor(2);const auto p=FeedbackPlan(b);AxoneArborTrainingCohort group("private_edit",b,p.controllers,p.feedback);ASSERT_TRUE(group.Attach());
    const auto first=group.Controllers()[0].controller,second=group.Controllers()[1].controller;
    first->BeginLocalTraining("first",group.Feedback(b.receivers[0].id),p.training[0]);second->BeginLocalTraining("second",group.Feedback(b.receivers[1].id),p.training[1]);
    ASSERT_TRUE(first->NextLocalPresentation());auto chain=RDK::dynamic_pointer_cast<NAxoneChainAndDelay>(tree->GetPortComponent(b.receivers[1].paths[0].port));ASSERT_TRUE(chain);
    auto delay=chain->GetComponentL<NAxoneDelay>("Delay1",true);ASSERT_TRUE(delay);delay->DelayTime=delay->DelayTime.GetData()+.0005;delay->Build();delay->Init();delay->Reset();
    Reset();EXPECT_THROW(first->BeginLocalPresentation(),std::invalid_argument);EXPECT_EQ(first->LocalTrainingReport()["actual_presentations"].toInt(),0);
    EXPECT_TRUE(group.Cancel("foreign_revision_rejected"));
}
TEST_F(AxoneArborFeedbackCohortCheck, TheActualRouteOrderCannotBeSubstitutedInBindings){
    const auto b=PrivateArbor(2);const auto p=FeedbackPlan(b);AxoneArborTrainingCohort group("wrong_routes",b,p.controllers,p.feedback);ASSERT_TRUE(group.Attach());
    auto feedback=group.Feedback(b.receivers[0].id);auto firstRoute=feedback.routes[0];feedback.routes[0]=feedback.routes[1];feedback.routes[1]=firstRoute;
    EXPECT_THROW(group.Controllers()[0].controller->BeginLocalTraining("wrong_routes",feedback,p.training[0]),std::invalid_argument);EXPECT_TRUE(group.Cancel("fixture_closed"));
}

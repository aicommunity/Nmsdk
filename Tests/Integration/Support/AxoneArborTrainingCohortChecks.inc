// Actual component tests; attachment alone is not interleaved learning.
class AxoneArborTrainingCohortCheck:public AxoneArborManagedSequenceCheck {
protected:
    std::vector<AxoneArborTrainingControllerSpec> CohortSpecs(const AxoneArborBindings& b){
        std::vector<AxoneArborTrainingControllerSpec> result;
        for(const auto& item:Items(b)){auto spec=item.controller;spec.controllerName="Cohort_"+spec.receiverId;result.push_back(spec);}
        return result;
    }
    void CohortRecord(const AxoneArborTrainingCohort& group,const std::string& artifact="cohort.json"){
        Save(artifact,QJsonDocument(group.Report()).toJson());
    }
    void CohortScale(unsigned count){
        const auto b=PrivateArbor(count);const auto expected=DirectJoint(b,"cohort_before");Reset();
        const auto before=NmsdkTools::IdentifyModel(model.Get());const auto life=source->ObserveLifecycle();
        const auto time=environment->GetTime().GetTime();AxoneArborTrainingCohort group("roster",b,CohortSpecs(b));
        ASSERT_TRUE(group.Attach())<<QJsonDocument(group.Report()).toJson().constData();ASSERT_EQ(group.Controllers().size(),count);
        for(const auto& item:group.Controllers()){
            EXPECT_EQ(item.controller->GetOwner(),model);EXPECT_FALSE(item.controller->IsTrained());
            EXPECT_NO_THROW(item.controller->BeginSession("independent_private_terminal_authority"));
        }
        EXPECT_TRUE(life.IsCurrent());EXPECT_EQ(environment->GetTime().GetTime(),time);
        ASSERT_TRUE(group.Detach())<<QJsonDocument(group.Report()).toJson().constData();CohortRecord(group);
        EXPECT_FALSE(group.RecoveryRequired());EXPECT_EQ(group.Report()["controllers_remaining"].toInt(),0);
        EXPECT_FALSE(group.Report()["interleaved_training_performed"].toBool());
        EXPECT_FALSE(group.Report()["classifier_accepted"].toBool());
        EXPECT_EQ(NmsdkTools::IdentifyModel(model.Get()),before);EXPECT_TRUE(life.IsCurrent());
        EXPECT_EQ(environment->GetTime().GetTime(),time);EXPECT_EQ(DirectJoint(b,"cohort_after"),expected);
    }
    void CohortReject(const AxoneArborBindings& b,const std::vector<AxoneArborTrainingControllerSpec>& specs,
            const std::string& artifact="cohort.json"){
        const auto before=NmsdkTools::IdentifyModel(model.Get());const auto time=environment->GetTime().GetTime();
        AxoneArborTrainingCohort group("reject",b,specs);EXPECT_FALSE(group.Attach());CohortRecord(group,artifact);
        EXPECT_FALSE(group.RecoveryRequired());EXPECT_EQ(group.Report()["controllers_remaining"].toInt(),0);
        EXPECT_EQ(NmsdkTools::IdentifyModel(model.Get()),before);EXPECT_EQ(environment->GetTime().GetTime(),time);
    }
};
TEST_F(AxoneArborTrainingCohortCheck, OwnsOneControllerWithoutReplacingTheArbor){CohortScale(1);}
TEST_F(AxoneArborTrainingCohortCheck, OwnsTwoIndependentTerminalAuthorities){CohortScale(2);}
TEST_F(AxoneArborTrainingCohortCheck, OwnsFourControllersAndPreservesTheFullPacket){CohortScale(4);}
TEST_F(AxoneArborTrainingCohortCheck, OwnsEightControllersAndRetainsEveryReceiver){CohortScale(8);}
TEST_F(AxoneArborTrainingCohortCheck, OwnsSixteenControllersAtTheOriginalSourceAndClock){CohortScale(16);}
TEST_F(AxoneArborTrainingCohortCheck, RejectsDuplicateReceiversAndControllerNamesBeforeInsertion){
    const auto b=PrivateArbor(2);auto specs=CohortSpecs(b);specs[1].receiverId=specs[0].receiverId;
    CohortReject(b,specs,"duplicate-receiver.json");
    specs=CohortSpecs(b);specs[1].controllerName=specs[0].controllerName;CohortReject(b,specs,"duplicate-controller.json");
    specs=CohortSpecs(b);specs[1].receiverId="missing";CohortReject(b,specs,"missing-receiver.json");
}
TEST_F(AxoneArborTrainingCohortCheck, RejectsSharedTerminalsWithoutAcquiringAnyAuthority){
    const auto b=Arbor(2);CohortReject(b,CohortSpecs(b));
}
TEST_F(AxoneArborTrainingCohortCheck, RejectsAnOmittedActualReceiverBeforeAddingControllers){
    auto b=PrivateArbor(2);b.receivers.pop_back();CohortReject(b,CohortSpecs(b));
}
TEST_F(AxoneArborTrainingCohortCheck, RollsBackEarlierInsertionsWhenALaterControllerFails){
    const auto b=PrivateArbor(2);auto specs=CohortSpecs(b);specs[1].maximumInternodeDelay=.0001;
    const auto before=NmsdkTools::IdentifyModel(model.Get());AxoneArborTrainingCohort group("rollback",b,specs);
    EXPECT_FALSE(group.Attach());CohortRecord(group);EXPECT_TRUE(group.Report()["attachment_rollback_verified"].toBool());
    EXPECT_FALSE(group.RecoveryRequired());EXPECT_EQ(group.Report()["controllers_remaining"].toInt(),0);
    EXPECT_EQ(NmsdkTools::IdentifyModel(model.Get()),before);
    const auto next=AttachAxoneArborTrainingController(b,Spec(b));ASSERT_TRUE(next.attached);
    EXPECT_NO_THROW(next.controller->BeginSession("authority_after_failed_cohort"));Remove(next);
}
TEST_F(AxoneArborTrainingCohortCheck, RefusesWholeDetachmentWhileOneWindowIsOpen){
    const auto b=PrivateArbor(2);const auto items=Items(b);AxoneArborTrainingCohort group("open",b,CohortSpecs(b));ASSERT_TRUE(group.Attach());
    auto first=group.Controllers()[0].controller,second=group.Controllers()[1].controller;
    first->BeginManagedTraining("first",items[0].training);second->BeginManagedTraining("second",items[1].training);
    ASSERT_TRUE(first->NextManagedPresentation());ASSERT_TRUE(second->NextManagedPresentation());Reset();first->BeginManagedPresentation();
    const auto time=environment->GetTime().GetTime();EXPECT_FALSE(group.Detach());EXPECT_TRUE(group.Attached());
    EXPECT_FALSE(group.RecoveryRequired());EXPECT_TRUE(first->IsPresentationOpen());EXPECT_FALSE(second->IsPresentationOpen());
    EXPECT_EQ(second->ManagedTrainingReport()["requested_presentations"].toInt(),1);
    EXPECT_EQ(group.Controllers().size(),2);EXPECT_EQ(environment->GetTime().GetTime(),time);
    for(unsigned tick=0;tick<=600;++tick){model->Calculate();environment->IncreaseModelTimeByStep();}
    EXPECT_TRUE(first->FinishManagedPresentation().captureComplete);EXPECT_TRUE(group.Cancel("fixture_closed"));CohortRecord(group);
}
TEST_F(AxoneArborTrainingCohortCheck, ExplicitCancellationPreservesPartialSessionReportsAndClock){
    const auto b=PrivateArbor(2);const auto items=Items(b);AxoneArborTrainingCohort group("partial",b,CohortSpecs(b));ASSERT_TRUE(group.Attach());
    auto first=group.Controllers()[0].controller;first->BeginManagedTraining("partial_first",items[0].training);
    ASSERT_TRUE(first->NextManagedPresentation());Reset();first->BeginManagedPresentation();
    for(unsigned tick=0;tick<=20;++tick){model->Calculate();environment->IncreaseModelTimeByStep();}
    EXPECT_EQ(observed,21);Save("cohort_partial_samples.csv",QByteArray::fromStdString(sequenceCsv.str()));
    const auto time=environment->GetTime().GetTime();const auto treeBefore=NmsdkTools::IdentifyModel(tree.Get(),{{&source->Output,"source"}});
    EXPECT_TRUE(group.Cancel("explicit_partial_interruption"));CohortRecord(group);EXPECT_FALSE(group.RecoveryRequired());
    EXPECT_EQ(environment->GetTime().GetTime(),time);EXPECT_EQ(NmsdkTools::IdentifyModel(tree.Get(),{{&source->Output,"source"}}),treeBefore);
    const auto rows=group.Report()["sessions"].toArray();ASSERT_EQ(rows.size(),4);
    EXPECT_TRUE(rows[0].toObject()["presentation_open"].toBool());EXPECT_FALSE(rows[1].toObject()["presentation_open"].toBool());
    EXPECT_EQ(rows[1].toObject()["training"].toObject()["state"].toString(),QString("ExternalStop"));
    EXPECT_EQ(rows[1].toObject()["training"].toObject()["completed_observations"].toInt(),0);
    EXPECT_EQ(group.Report()["controllers_remaining"].toInt(),0);
}
TEST_F(AxoneArborTrainingCohortCheck, ForeignRootMembershipDoesNotAuthorizeItsDeletion){
    const auto b=PrivateArbor(2);AxoneArborTrainingCohort group("foreign",b,CohortSpecs(b));ASSERT_TRUE(group.Attach());
    auto raw=RDK::dynamic_pointer_cast<RDK::UContainer>(model->GetStorage()->TakeObject("NNeuronAxoneTimeLearner"));ASSERT_TRUE(raw);
    raw->Name="ForeignController";raw->SetEnvironment(model->GetEnvironment());ASSERT_NE(model->AddComponent(raw),RDK::ForbiddenId);
    const auto time=environment->GetTime().GetTime();EXPECT_FALSE(group.Cancel("foreign_membership"));CohortRecord(group);
    EXPECT_TRUE(group.RecoveryRequired());EXPECT_EQ(model->GetComponentL<RDK::UContainer>("ForeignController",true),raw);
    EXPECT_EQ(environment->GetTime().GetTime(),time);
}
TEST_F(AxoneArborTrainingCohortCheck, RemovedControllerCannotBeFollowedThroughAStalePointer){
    const auto b=PrivateArbor(2);auto specs=CohortSpecs(b);AxoneArborTrainingCohort group("removed",b,specs);ASSERT_TRUE(group.Attach());
    model->DelComponent(specs[0].controllerName,true);const auto retained=model->GetComponentL<NNeuronAxoneTimeLearner>(specs[1].controllerName,true);
    ASSERT_TRUE(retained);EXPECT_FALSE(group.Cancel("controller_removed"));EXPECT_TRUE(group.RecoveryRequired());CohortRecord(group);
    EXPECT_EQ(model->GetComponentL<NNeuronAxoneTimeLearner>(specs[1].controllerName,true),retained);
}
TEST_F(AxoneArborTrainingCohortCheck, ExistingSingleAttachmentDoesNotGainAPassiveRosterBypass){
    const auto b=PrivateArbor(2);AxoneArborTrainingCohort group("single_api",b,CohortSpecs(b));ASSERT_TRUE(group.Attach());
    const auto before=NmsdkTools::IdentifyModel(model.Get());auto spec=Spec(b);spec.controllerName="UnlistedExtra";
    const auto extra=AttachAxoneArborTrainingController(b,spec);EXPECT_FALSE(extra.attached);EXPECT_FALSE(extra.recoveryRequired);
    EXPECT_EQ(NmsdkTools::IdentifyModel(model.Get()),before);EXPECT_TRUE(group.Detach());CohortRecord(group);
}
TEST_F(AxoneArborTrainingCohortCheck, LocalControllersRemainUntrainedUntilExplicitFeedbackAndSessions){
    const auto b=PrivateArbor(2);auto specs=CohortSpecs(b);for(auto& spec:specs)spec.controllerVersion=3;
    AxoneArborTrainingCohort group("local_roster",b,specs);ASSERT_TRUE(group.Attach());
    for(const auto& item:group.Controllers()){EXPECT_EQ(item.controller->ControllerVersion.GetData(),3);EXPECT_FALSE(item.controller->IsTrained());
        EXPECT_NO_THROW(item.controller->BeginSession("local_private_lease"));}
    EXPECT_TRUE(group.Detach());CohortRecord(group);
}

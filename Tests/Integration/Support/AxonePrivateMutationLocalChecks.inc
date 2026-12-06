class AxonePrivateMutationLocalCheck:public AxoneArborFeedbackCohortCheck {
protected:
    void ReceiptWindow(bool plasticity){
        const auto b=PrivateArbor(1);auto p=FeedbackPlan(b);p.training[0].plasticityEnabled=plasticity;
        // Keep real physics/feedback; the observer callback only records data.
        p.training[0].onSample={};AxoneArborTrainingCohort group("local_receipts",b,p.controllers,p.feedback);ASSERT_TRUE(group.Attach());
        const auto node=group.Controllers()[0].controller;node->BeginLocalTraining("local_receipts",group.Feedback(b.receivers[0].id),p.training[0]);
        while(const auto request=node->NextLocalPresentation()){
            Reset();node->BeginLocalPresentation();for(unsigned tick=0;tick<=request->request.endTick;++tick){model->Calculate();environment->IncreaseModelTimeByStep();}
            const auto result=node->FinishLocalPresentation();ASSERT_TRUE(result.captureComplete);ASSERT_TRUE(result.packetPreserved);
        }
        const auto before=node->LocalTrainingReport();const auto time=environment->GetTime().GetTime();const auto receipts=node->PrivateMutationReceipts();
        if(plasticity)ASSERT_FALSE(receipts.empty());else EXPECT_TRUE(receipts.empty());
        for(const auto& receipt:receipts){const auto r=receipt->Report();EXPECT_TRUE(r["committed"].toBool());
            EXPECT_EQ(r["transaction"],QJsonValue("terminal_delays"));EXPECT_EQ(r["before_receiver"],r["after_receiver"]);
            EXPECT_FALSE(r["peer_adoption_authorized"].toBool());EXPECT_EQ(r["controller_version"].toInt(),3);}
        EXPECT_EQ(node->LocalTrainingReport(),before);EXPECT_EQ(environment->GetTime().GetTime(),time);
        EXPECT_FALSE(node->PrivateMutationRecoveryRequired());EXPECT_TRUE(group.Cancel("keep_local_receipts"));
        const auto sessions=group.Report()["sessions"].toArray();ASSERT_FALSE(sessions.empty());
        EXPECT_EQ(sessions[0].toObject()["private_mutation_receipts"].toArray().size(),int(receipts.size()));
        Save("local-private-mutations.json",QJsonDocument(group.Report()).toJson());
    }
};
TEST_F(AxonePrivateMutationLocalCheck, ActualTeacherDrivenDelayUpdatesIssueReceiptsWithoutResettingHistory){ReceiptWindow(true);}
TEST_F(AxonePrivateMutationLocalCheck, FrozenPlasticityDoesNotIssueAnEditReceipt){ReceiptWindow(false);}

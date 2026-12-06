// Real M=2 engineering transactions. Reports cannot reconstitute a capability.
static_assert(!std::is_default_constructible_v<AxonePrivateMutationReceipt>);
static_assert(!std::is_copy_constructible_v<AxonePrivateMutationReceipt>);
static_assert(!std::is_constructible_v<AxonePrivateMutationReceipt,QJsonObject>);
using PrivateReceiptList=decltype(std::declval<const NNeuronAxoneTimeLearner&>().PrivateMutationReceipts());
static_assert(std::is_same_v<PrivateReceiptList::value_type,std::shared_ptr<const AxonePrivateMutationReceipt>>);
class AxonePrivateMutationManagedCheck:public AxoneManagedTrainingCheck {
protected:
    bool feedbackObserved=false;
    void PhysicalBankControl(Normalization normalization){
        NmsdkTests::ApplyAxoneBankFeedbackControl(receiver);
        auto c=Configuration(64,normalization);NmsdkTests::ConfigureAxoneBankFeedbackTolerance(c);
        const auto original=c.onSample;c.onSample=[this,original](const AxoneNativeSample& sample){
            original(sample);feedbackObserved|=sample.neuronOutput>.5;};
        Save("normalization-control.json",QJsonDocument(NmsdkTests::AxoneBankFeedbackControlDescription()).toJson());
        Start(c);Run();CheckJournal(true);EXPECT_TRUE(feedbackObserved);
    }
    void PassiveNoBankControl(Normalization normalization){
        auto c=Configuration(64,normalization);c.tolerances.amplitudeAbsolute=0.;c.tolerances.amplitudeRelative=0.;
        Start(c);const auto report=Run();CheckJournal();EXPECT_EQ(report["state"],QJsonValue("Exact"));
        for(const auto& receipt:trainer->PrivateMutationReceipts())EXPECT_EQ(receipt->Report()["transaction"],QJsonValue("terminal_delays"));
        for(const auto& value:report["journal"].toArray()){const auto row=value.toObject();
            if(row["kind"]==QJsonValue("candidate_measurement"))EXPECT_DOUBLE_EQ(row["amplitude_residual"].toDouble(),0.);}
    }
    void CheckJournal(bool requireBanks=false){
        const auto time=environment->GetTime().GetTime();const auto physical=InspectAxoneNativeModel(
            AxoneNativeProbeBindings{model,dataset,tree,receiver,{{"axon_first","first","Dendrite1_1","Soma1"},{"axon_last","last","Dendrite2_1","Soma2"}}});
        const auto report=trainer->ManagedTrainingReport();const auto receipts=trainer->PrivateMutationReceipts();
        ASSERT_FALSE(receipts.empty());bool banks=false,delays=false;QJsonArray journal;QString treeAfter,receiverAfter;
        const auto session=receipts.front()->Report()["session_serial"].toString();EXPECT_FALSE(session.isEmpty());
        for(std::size_t i=0;i<receipts.size();++i){ASSERT_TRUE(receipts[i]);const auto row=receipts[i]->Report();journal.append(row);
            EXPECT_TRUE(row["committed"].toBool());EXPECT_EQ(row["sequence"].toString().toULongLong(),i+1);
            EXPECT_EQ(row["session_serial"].toString(),session);EXPECT_EQ(row["frequency"].toInt(),2000);
            EXPECT_EQ(row["controller_version"].toInt(),2);EXPECT_FALSE(row["peer_adoption_authorized"].toBool());EXPECT_FALSE(row["native_execution_attested"].toBool());
            for(const auto* key:{"before_tree","after_tree","before_receiver","after_receiver"})EXPECT_EQ(row[key].toString().size(),64);
            if(i){EXPECT_EQ(row["before_tree"].toString(),treeAfter);EXPECT_EQ(row["before_receiver"].toString(),receiverAfter);}
            if(row["transaction"]==QJsonValue("terminal_delays")){delays=true;EXPECT_EQ(row["before_receiver"],row["after_receiver"]);}
            else{EXPECT_EQ(row["transaction"],QJsonValue("receiving_banks"));banks=true;EXPECT_EQ(row["before_tree"],row["after_tree"]);}
            treeAfter=row["after_tree"].toString();receiverAfter=row["after_receiver"].toString();
        }
        EXPECT_TRUE(delays);if(requireBanks){EXPECT_TRUE(banks);bool measuredBankProposal=false;
            for(const auto& value:report["journal"].toArray()){const auto row=value.toObject();
                if(row["kind"]==QJsonValue("candidate_measurement")&&row["within_timing"].toBool()&&
                    !row["within_amplitude"].toBool()&&row["parameter_changed"].toBool()&&
                    (row.contains("synapses")||row.contains("resistance"))){
                    measuredBankProposal=true;EXPECT_NE(row["amplitude_residual"].toDouble(),0.);}}
            EXPECT_TRUE(measuredBankProposal);}
        EXPECT_FALSE(trainer->IsPrivateMutationOpen());EXPECT_FALSE(trainer->PrivateMutationRecoveryRequired());
        EXPECT_EQ(environment->GetTime().GetTime(),time);EXPECT_EQ(trainer->ManagedTrainingReport(),report);
        EXPECT_EQ(InspectAxoneNativeModel(AxoneNativeProbeBindings{model,dataset,tree,receiver,
            {{"axon_first","first","Dendrite1_1","Soma1"},{"axon_last","last","Dendrite2_1","Soma2"}}}),physical);
        Save("private-mutations.json",QJsonDocument(journal).toJson());
    }
};
TEST_F(AxonePrivateMutationManagedCheck, RealNsDelayEditsHaveContiguousImmutableReceipts){Start(Configuration());Run();CheckJournal();}
TEST_F(AxonePrivateMutationManagedCheck, RealRsDelayEditsPreserveTheReceivingReference){Start(Configuration(32,Normalization::TipResistance));Run();CheckJournal();}
TEST_F(AxonePrivateMutationManagedCheck, ActualNsNormalizationWritesHaveADistinctDomain){
    PhysicalBankControl(Normalization::SynapseCount);
}
TEST_F(AxonePrivateMutationManagedCheck, ActualRsNormalizationWritesHaveADistinctDomain){
    PhysicalBankControl(Normalization::TipResistance);
}
TEST_F(AxonePrivateMutationManagedCheck, PassiveNsExactDoesNotInventAReceivingBankMutation){PassiveNoBankControl(Normalization::SynapseCount);}
TEST_F(AxonePrivateMutationManagedCheck, PassiveRsExactDoesNotInventAReceivingBankMutation){PassiveNoBankControl(Normalization::TipResistance);}
TEST_F(AxonePrivateMutationManagedCheck, AForeignParameterEditDoesNotCreateATrustedReceipt){
    Start(Configuration());auto delay=tree->GetComponentL<NAxoneDelay>("First.Delay1",true);ASSERT_TRUE(delay);
    delay->DelayTime=.003;delay->Build();EXPECT_THROW(trainer->NextManagedPresentation(),std::invalid_argument);
    EXPECT_TRUE(trainer->PrivateMutationReceipts().empty());EXPECT_EQ(trainer->ActualPresentations.GetData(),0);
}
TEST_F(AxonePrivateMutationManagedCheck, ExplicitCancellationRetainsAlreadyCommittedHistory){
    Start(Configuration());while(trainer->PrivateMutationReceipts().empty()&&trainer->NextManagedPresentation())Trial();
    const auto receipts=trainer->PrivateMutationReceipts();ASSERT_FALSE(receipts.empty());const auto before=receipts.front()->Report();
    const auto time=environment->GetTime().GetTime();trainer->CancelSession("keep_actual_private_history");
    ASSERT_EQ(trainer->PrivateMutationReceipts().size(),receipts.size());EXPECT_EQ(receipts.front()->Report(),before);
    EXPECT_EQ(environment->GetTime().GetTime(),time);EXPECT_FALSE(trainer->IsPrivateMutationOpen());
}
TEST_F(AxonePrivateMutationManagedCheck, ANewExplicitSessionDoesNotReuseTheOldSessionSerial){
    Start(Configuration());Run();const auto old=trainer->PrivateMutationReceipts();ASSERT_FALSE(old.empty());
    const auto oldReport=old.front()->Report();trainer->CancelSession("explicit_new_session_fixture");
    auto delay=tree->GetComponentL<NAxoneDelay>("First.Delay1",true);ASSERT_TRUE(delay);delay->DelayTime=.002;delay->Build();
    environment->GetTime().SetTime(0);model->Reset();Start(Configuration());
    EXPECT_TRUE(trainer->PrivateMutationReceipts().empty());
    while(trainer->PrivateMutationReceipts().empty()&&trainer->NextManagedPresentation())Trial();
    const auto fresh=trainer->PrivateMutationReceipts();ASSERT_FALSE(fresh.empty());
    EXPECT_NE(fresh.front()->Report()["session_serial"],oldReport["session_serial"]);EXPECT_EQ(old.front()->Report(),oldReport);
    // Historical descriptor only: cancellation/new Begin is never peer resume.
    EXPECT_FALSE(oldReport["peer_adoption_authorized"].toBool());
}
TEST_F(AxonePrivateMutationManagedCheck, EditingAReportCopyCannotAuthorizeOrChangeTheLiveReceipt){
    Start(Configuration());Run();const auto receipts=trainer->PrivateMutationReceipts();ASSERT_FALSE(receipts.empty());
    const auto original=receipts.front()->Report();auto copy=original;copy["after_tree"]=QString(64,'f');copy["peer_adoption_authorized"]=true;
    EXPECT_EQ(receipts.front()->Report(),original);EXPECT_NE(copy,original);EXPECT_FALSE(trainer->PrivateMutationRecoveryRequired());
}

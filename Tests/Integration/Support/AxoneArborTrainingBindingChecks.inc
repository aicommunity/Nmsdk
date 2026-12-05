// Included after the actual prepared-attachment fixture, inside its namespace.
class AxoneArborTrainingBindingCheck:public AxoneArborAttachmentCheck {
protected:
    unsigned bindingReportSerial=0;
    AxoneArborBindings PrivateArbor(unsigned count){
        const auto donor=Prepared();auto b=Arbor(1);
        for(unsigned i=2;i<=count;++i){
            Reset();auto q=AttachmentConfig(donor);q.prefix="Train"+std::to_string(i);
            q.receiverName="TrainingReceiver"+std::to_string(i);q.receiverId="r"+std::to_string(i);
            q.onArchive=[this,i](const std::string& stage,const QJsonObject& archive){
                Save("binding-attach"+std::to_string(i)+"-"+stage+"-archive.json",QJsonDocument(archive).toJson());
            };
            const auto next=AxoneArborAttachment::Apply(b,q);
            Save("binding-attach"+std::to_string(i)+"-report.json",QJsonDocument(next.report).toJson());
            if(!next.attached || next.recoveryRequired)
                throw std::runtime_error("training_binding_fixture_attachment:"+
                    QJsonDocument(next.report).toJson(QJsonDocument::Compact).toStdString());
            b=next.bindings;
        }
        Reset();return b;
    }
    AxoneArborTrainingControllerSpec Spec(const AxoneArborBindings& b){
        AxoneArborTrainingControllerSpec q;q.receiverId=b.receivers.back().id;return q;
    }
    void Record(const AxoneArborTrainingControllerResult& result){
        const auto ordinal=bindingReportSerial++;
        Save(ordinal?"training-binding-"+std::to_string(ordinal)+".json":"training-binding.json",QJsonDocument(result.report).toJson());
    }
    void Remove(const AxoneArborTrainingControllerResult& result){
        Need(result.attached && result.controller && result.controller->GetOwner()==model,"training_binding_fixture_controller");
        result.controller->CancelSession("fixture_detach");model->DelComponent(result.controller->GetName(),true);
    }
    void Scale(unsigned count){
        const auto b=PrivateArbor(count);const auto expected=DirectJoint(b,"before_binding");Reset();
        const auto before=NmsdkTools::IdentifyModel(model.Get());const auto life=source->ObserveLifecycle();
        const auto time=environment->GetTime().GetTime();const auto result=AttachAxoneArborTrainingController(b,Spec(b));Record(result);
        ASSERT_TRUE(result.attached)<<QJsonDocument(result.report).toJson().constData();ASSERT_FALSE(result.recoveryRequired);
        EXPECT_TRUE(life.IsCurrent());EXPECT_EQ(environment->GetTime().GetTime(),time);
        EXPECT_EQ(result.probeBindings.receiver,b.receivers.back().receiver);EXPECT_EQ(result.probeBindings.tree,tree);
        EXPECT_EQ(result.controller->ReceiverPath.GetData(),b.receivers.back().receiver->GetName());
        EXPECT_NO_THROW(result.controller->BeginSession("actual_private_terminal_lease"));EXPECT_FALSE(result.controller->IsTrained());
        Remove(result);EXPECT_EQ(NmsdkTools::IdentifyModel(model.Get()),before);
        ASSERT_NO_THROW(NmsdkTools::InspectAxoneArborBindings(b));EXPECT_EQ(DirectJoint(b,"after_binding_detach"),expected);
    }
    void RejectUnchanged(const AxoneArborBindings& b,const AxoneArborTrainingControllerSpec& q){
        const auto before=NmsdkTools::IdentifyModel(model.Get());const auto time=environment->GetTime().GetTime();
        const auto result=AttachAxoneArborTrainingController(b,q);Record(result);EXPECT_FALSE(result.attached);
        EXPECT_FALSE(result.recoveryRequired);EXPECT_FALSE(result.controller);EXPECT_EQ(NmsdkTools::IdentifyModel(model.Get()),before);
        EXPECT_EQ(environment->GetTime().GetTime(),time);
    }
};
TEST_F(AxoneArborTrainingBindingCheck, PreservesOneReceiverAndItsCompleteWaveform){Scale(1);}
TEST_F(AxoneArborTrainingBindingCheck, BindsTheSecondReceiverOnItsActualPrivateTerminals){Scale(2);}
TEST_F(AxoneArborTrainingBindingCheck, BindsTheFourthReceiverWithoutReinitializingOldRoots){Scale(4);}
TEST_F(AxoneArborTrainingBindingCheck, BindsTheEighthReceiverWithoutChangingOldWaveforms){Scale(8);}
TEST_F(AxoneArborTrainingBindingCheck, BindsTheSixteenthReceiverAtTheExistingSourceAndClock){Scale(16);}
TEST_F(AxoneArborTrainingBindingCheck, RejectsTerminalsActuallySharedWithAnotherReceiver){
    const auto b=Arbor(2);RejectUnchanged(b,Spec(b));
}
TEST_F(AxoneArborTrainingBindingCheck, RejectsAnOmittedActualReceiverBeforeAddingAController){
    auto b=PrivateArbor(2);b.receivers.pop_back();RejectUnchanged(b,Spec(b));
}
TEST_F(AxoneArborTrainingBindingCheck, DoesNotResetAnAlreadyRunningPacketToCreateABoundary){
    const auto b=Arbor(1);for(unsigned tick=0;tick<=20;++tick){model->Calculate();environment->IncreaseModelTimeByStep();}
    RejectUnchanged(b,Spec(b));
}
TEST_F(AxoneArborTrainingBindingCheck, RejectsANameCollisionWithoutReplacingTheOldNeuron){
    const auto b=Arbor(1);auto q=Spec(b);q.controllerName=receiver->GetName();RejectUnchanged(b,q);
}
TEST_F(AxoneArborTrainingBindingCheck, RejectsAnUnknownRecipientWithoutCreatingPhysics){
    const auto b=Arbor(1);auto q=Spec(b);q.receiverId="missing";RejectUnchanged(b,q);
}
TEST_F(AxoneArborTrainingBindingCheck, RejectsDiagnosticVersionAndOutOfRangePhysicalLimits){
    const auto b=Arbor(1);auto q=Spec(b);q.controllerVersion=1;RejectUnchanged(b,q);
    q=Spec(b);q.maximumInternodeDelay=.0001;RejectUnchanged(b,q);
    q=Spec(b);q.maximumPresentations=2;RejectUnchanged(b,q);
}
TEST_F(AxoneArborTrainingBindingCheck, DoesNotRewireThePrimaryTreeOutputIntoASectionAlias){
    const auto b=Arbor(1);const auto destination="Neuron.Dendrite2_1.ExcSynapse1";
    ASSERT_TRUE(model->BreakLink("Axon.Last","Output",destination,"Input"));
    ASSERT_TRUE(model->CreateLink("Axon","Output",destination,"Input"));InitDependencies();RejectUnchanged(b,Spec(b));
}
TEST_F(AxoneArborTrainingBindingCheck, LocalControllerUsesTheSameExistingAuthorityWithoutTrainingOnAttach){
    const auto b=PrivateArbor(2);auto q=Spec(b);q.controllerVersion=3;
    const auto result=AttachAxoneArborTrainingController(b,q);Record(result);ASSERT_TRUE(result.attached);
    EXPECT_EQ(result.controller->ControllerVersion.GetData(),3);EXPECT_FALSE(result.controller->IsTrained());
    EXPECT_NO_THROW(result.controller->BeginSession("local_controller_lease"));Remove(result);
    EXPECT_NO_THROW(NmsdkTools::InspectAxoneArborBindings(b));
}
TEST_F(AxoneArborTrainingBindingCheck, DetachReleasesTheOriginalDelayAuthorityForTheNextController){
    const auto b=PrivateArbor(2);auto q=Spec(b);const auto first=AttachAxoneArborTrainingController(b,q);
    ASSERT_TRUE(first.attached);first.controller->BeginSession("first_lease");Remove(first);
    q.controllerName="NextArborTrainer";const auto second=AttachAxoneArborTrainingController(b,q);Record(second);
    ASSERT_TRUE(second.attached);EXPECT_NO_THROW(second.controller->BeginSession("second_lease"));Remove(second);
    EXPECT_NO_THROW(NmsdkTools::InspectAxoneArborBindings(b));
}

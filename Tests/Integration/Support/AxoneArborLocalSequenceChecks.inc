class AxoneArborLocalSequenceCheck:public AxoneArborManagedSequenceCheck {
protected:
    std::ostringstream localSequenceCsv;unsigned localSamples=0;
    std::vector<AxoneArborLocalSequenceItem> LocalItems(const AxoneArborBindings& b,
        AxoneLocalFeedbackMode mode=AxoneLocalFeedbackMode::PhysicalTeacher,bool plasticity=true){
        auto managed=Items(b);std::vector<AxoneArborLocalSequenceItem> result;
        for(std::size_t i=0;i<managed.size();++i){
            AxoneArborLocalSequenceItem item;item.controller=managed[i].controller;
            item.controller.controllerVersion=3;item.controller.maximumPresentations=5;
            auto& c=item.training;c.sourceIsi=managed[i].training.sourceIsi;c.protocol=managed[i].training.protocol;
            c.endTick=600;c.maximumPresentations=5;c.learningPresentations=1;c.maximumDelayTicks=1200;
            c.tolerances=managed[i].training.tolerances;c.feedbackMode=mode;c.plasticityEnabled=plasticity;
            c.rules.assign(c.sourceIsi.size(),AxoneLocalTimingParameters{.02,.005,.001,.002});
            item.feedbackDelaySeconds.assign(c.sourceIsi.size(),.002);
            c.onSample=[this,&b](const AxoneLocalSample& sample){
                Need(sample.physical.tick==localSamples++,"arbor_local_sequence_sample_order");
                localSequenceCsv<<sample.physical.tick<<','<<sample.physical.time<<','<<sample.physical.source<<','<<sample.feedbackOrigin;
                for(double value:sample.physical.terminals)localSequenceCsv<<','<<value;
                for(double value:sample.physical.somas)localSequenceCsv<<','<<value;
                for(double value:sample.feedback)localSequenceCsv<<','<<value;
                for(const auto& receiver:b.receivers)localSequenceCsv<<','<<receiver.receiver->Output.GetData()(0,0);
                localSequenceCsv<<'\n';
            };
            result.push_back(item);
        }
        return result;
    }
    void Window(AxoneArborLocalSequence& sequence,const AxoneArborLocalSequencePresentation& request){
        localSamples=0;localSequenceCsv.str("");localSequenceCsv.clear();localSequenceCsv.imbue(std::locale::classic());
        localSequenceCsv<<std::setprecision(17);Reset();sequence.Begin();
        for(unsigned tick=0;tick<=request.presentation.request.endTick;++tick){model->Calculate();environment->IncreaseModelTimeByStep();}
        const auto result=sequence.Finish();ASSERT_TRUE(result.captureComplete);ASSERT_TRUE(result.packetPreserved);
        EXPECT_EQ(localSamples,601u);const auto name="local_sequence_probe"+std::to_string(artifactSerial++);
        AxoneNativeProbeCheck::Record(result,name);Save(name+".csv",QByteArray::fromStdString(localSequenceCsv.str()));
    }
    void Run(unsigned count,AxoneLocalFeedbackMode mode=AxoneLocalFeedbackMode::PhysicalTeacher,bool plasticity=true){
        const auto b=PrivateArbor(count);const auto root=model.Get();const auto originalTree=tree.Get();
        AxoneArborLocalSequence sequence("local_sequence_fixture",b,LocalItems(b,mode,plasticity));unsigned windows=0;
        for(unsigned i=0;i<count;++i){
            Reset();sequence.StartNextReceiver();
            while(const auto request=sequence.Next()){
                const auto again=sequence.Next();ASSERT_TRUE(again);EXPECT_EQ(again->presentation.request.trialId,request->presentation.request.trialId);
                EXPECT_EQ(request->receiverOrdinal,i);Window(sequence,*request);++windows;
            }
            sequence.CompleteReceiver();EXPECT_FALSE(sequence.RecoveryRequired());
            EXPECT_EQ(model.Get(),root);EXPECT_EQ(tree.Get(),originalTree);EXPECT_EQ(model->GetNumComponents(),int(count+2));
            EXPECT_FALSE(model->GetComponent("ArborTrainer",true));EXPECT_FALSE(model->GetComponent("ArborLocal_Teacher",true));
            Reset();EXPECT_NO_THROW(NmsdkTools::InspectAxoneArborBindings(b));
        }
        const auto report=sequence.Report();Save("local-sequence.json",QJsonDocument(report).toJson());
        ASSERT_TRUE(sequence.Complete());EXPECT_EQ(windows,5*count);ASSERT_EQ(report["receivers"].toArray().size(),int(count));
        EXPECT_EQ(report["temporary_helpers_remaining"].toInt(),0);EXPECT_FALSE(report["classification_evaluated"].toBool());
        for(const auto& value:report["receivers"].toArray()){
            const auto row=value.toObject();const auto training=row["training_at_closed_session"].toObject();
            EXPECT_EQ(training["actual_presentations"].toInt(),5);EXPECT_EQ(training["complete_physical_windows"].toInt(),5);
            EXPECT_EQ(training["retained_receiver_count"].toInt(),int(count-1));
            EXPECT_NE(training["state"].toString(),QString("InvalidObservation"));
            EXPECT_TRUE(row["cleanup"].toObject()["retained_physics_verified"].toBool());EXPECT_FALSE(row["classifier_accepted"].toBool());
        }
        const auto joint=RunJoint(b,JointRequest(b,"fresh_after_local_sequence"),"fresh_after_local_sequence");
        ASSERT_TRUE(joint.captureComplete);EXPECT_EQ(joint.receivers.size(),count);
    }
};
TEST_F(AxoneArborLocalSequenceCheck, CompletesOneTeacherSessionAndRemovesItsHelpers){Run(1);}
TEST_F(AxoneArborLocalSequenceCheck, CompletesTwoTeacherSessionsOnTheOriginalTree){Run(2);}
TEST_F(AxoneArborLocalSequenceCheck, CompletesFourTeacherSessionsAndFreshJointReadout){Run(4);}
TEST_F(AxoneArborLocalSequenceCheck, CompletesEightTeacherSessionsWithoutLosingOldRecipients){Run(8);}
TEST_F(AxoneArborLocalSequenceCheck, CompletesSixteenTeacherSessionsWithExactPerReceiverCosts){Run(16);}
TEST_F(AxoneArborLocalSequenceCheck, SelectedReceiverActivityDrivesTwoSequentialSessions){Run(2,AxoneLocalFeedbackMode::ReceiverActivity);}
TEST_F(AxoneArborLocalSequenceCheck, SelectedReceiverActivityDrivesSixteenSequentialSessions){Run(16,AxoneLocalFeedbackMode::ReceiverActivity);}
TEST_F(AxoneArborLocalSequenceCheck, FrozenPlasticityStillRequiresAllFreshMeasurements){Run(2,AxoneLocalFeedbackMode::PhysicalTeacher,false);}
TEST_F(AxoneArborLocalSequenceCheck, ExplicitStopRecordsAnOpenWindowAndKeepsTheOriginalClock){
    const auto b=PrivateArbor(2);AxoneArborLocalSequence sequence("stop_open",b,LocalItems(b));sequence.StartNextReceiver();
    ASSERT_TRUE(sequence.Next());Reset();sequence.Begin();model->Calculate();environment->IncreaseModelTimeByStep();
    const auto time=environment->GetTime().GetTime();sequence.Stop("fixture_interrupted");
    EXPECT_EQ(environment->GetTime().GetTime(),time);EXPECT_EQ(model->GetNumComponents(),4);EXPECT_FALSE(sequence.Complete());
    const auto report=sequence.Report();Save("local-sequence-stop.json",QJsonDocument(report).toJson());
    EXPECT_TRUE(report["interrupted_session"].toObject()["presentation_open"].toBool());EXPECT_EQ(report["temporary_helpers_remaining"].toInt(),0);
    Reset();EXPECT_NO_THROW(NmsdkTools::InspectAxoneArborBindings(b));
}
TEST_F(AxoneArborLocalSequenceCheck, MissingCallerResetDoesNotInventAPresentation){
    const auto b=PrivateArbor(1);AxoneArborLocalSequence sequence("missing_reset",b,LocalItems(b));sequence.StartNextReceiver();ASSERT_TRUE(sequence.Next());
    EXPECT_THROW(sequence.Begin(),std::invalid_argument);EXPECT_EQ(sequence.Report()["active_training"].toObject()["actual_presentations"].toInt(),0);
    sequence.Stop("fixture_complete");EXPECT_EQ(model->GetNumComponents(),3);
}
TEST_F(AxoneArborLocalSequenceCheck, InvalidPlansAreRejectedBeforeAnyAttachment){
    const auto b=PrivateArbor(2);const auto before=NmsdkTools::IdentifyModel(model.Get());
    auto items=LocalItems(b);items[1].controller.receiverId=items[0].controller.receiverId;
    EXPECT_THROW(AxoneArborLocalSequence("duplicate",b,items),std::invalid_argument);
    items=LocalItems(b);items[0].controller.controllerVersion=2;
    EXPECT_THROW(AxoneArborLocalSequence("wrong_version",b,items),std::invalid_argument);
    items=LocalItems(b);items[0].feedbackDelaySeconds[0]=-.001;
    EXPECT_THROW(AxoneArborLocalSequence("negative_delay",b,items),std::invalid_argument);
    EXPECT_EQ(NmsdkTools::IdentifyModel(model.Get()),before);
}
TEST_F(AxoneArborLocalSequenceCheck, OwnHelperNameCollisionDoesNotReplaceAnyOriginalObject){
    const auto b=PrivateArbor(1);auto items=LocalItems(b);items[0].controller.controllerName="ArborLocal_Teacher";
    const auto before=NmsdkTools::IdentifyModel(model.Get());AxoneArborLocalSequence sequence("collision",b,items);
    EXPECT_THROW(sequence.StartNextReceiver(),std::invalid_argument);EXPECT_EQ(NmsdkTools::IdentifyModel(model.Get()),before);
}
TEST_F(AxoneArborLocalSequenceCheck, AnUnselectedReceiverMutationStopsTheSequence){
    const auto b=PrivateArbor(2);AxoneArborLocalSequence sequence("changed_other",b,LocalItems(b));sequence.StartNextReceiver();
    auto zone=b.receivers[1].receiver->GetComponentL<NPulseLTZoneCommon>("LTZone",true);ASSERT_TRUE(zone);zone->Threshold=2.;
    EXPECT_THROW(sequence.Next(),std::invalid_argument);EXPECT_TRUE(sequence.RecoveryRequired());sequence.Stop("fixture_complete");
    EXPECT_FALSE(sequence.Complete());EXPECT_EQ(model->GetNumComponents(),4);
}
TEST_F(AxoneArborLocalSequenceCheck, AReplacedControllerIsNeverDeletedAsIfItWereTheOwnedController){
    const auto b=PrivateArbor(1);AxoneArborLocalSequence sequence("replaced_controller",b,LocalItems(b));sequence.StartNextReceiver();
    auto old=model->GetComponentL<NNeuronAxoneTimeLearner>("ArborTrainer",true);ASSERT_TRUE(old);old->CancelSession("fixture_replace");
    model->DelComponent("ArborTrainer",true);UEPtr<UContainer> other=dynamic_pointer_cast<UContainer>(storage->TakeObject("NNeuronAxoneTimeLearner"));
    ASSERT_TRUE(other);other->Name="ArborTrainer";other->SetEnvironment(environment);other->UnInit();other->SetGlobalTimeStep(2000);
    ASSERT_NE(model->AddComponent(other),ForbiddenId);other->Init();other->Reset();
    EXPECT_THROW(sequence.Next(),std::invalid_argument);
    EXPECT_THROW(sequence.Stop("foreign_controller"),std::invalid_argument);
    EXPECT_EQ(model->GetComponent("ArborTrainer",true).Get(),other.Get());EXPECT_TRUE(sequence.RecoveryRequired());
}
TEST_F(AxoneArborLocalSequenceCheck, AnUnchangedCallerPacketCannotMasqueradeAsAnotherDeclaredPattern){
    const auto b=PrivateArbor(1);auto items=LocalItems(b);items[0].training.sourceIsi[1]=.09;
    AxoneArborLocalSequence sequence("wrong_packet",b,items);EXPECT_THROW(sequence.StartNextReceiver(),std::invalid_argument);
    sequence.Stop("fixture_complete");EXPECT_EQ(model->GetNumComponents(),3);EXPECT_FALSE(sequence.Complete());
}
TEST_F(AxoneArborLocalSequenceCheck, OwnFeedbackInputPropertiesUseColonSeparatedIdentityPaths){
    const auto b=PrivateArbor(1);AxoneArborLocalSequence sequence("property_paths",b,LocalItems(b));
    sequence.StartNextReceiver();const auto identity=NmsdkTools::IdentifyModel(model.Get());ASSERT_TRUE(identity["valid"].toBool());
    unsigned feedbackInputs=0;
    for(const auto& value:identity["model"].toObject()["bindings"].toArray()){
        const auto row=value.toObject();const auto target=row["target"].toString();
        if(target=="$.ArborLocal_Feedback0:Input"||target=="$.ArborLocal_Feedback1:Input"){
            ++feedbackInputs;EXPECT_EQ(row["source"].toString(),QString("$.ArborLocal_Teacher.Generator1:Output"));
        }
    }
    EXPECT_EQ(feedbackInputs,2u);sequence.Stop("fixture_complete");EXPECT_EQ(model->GetNumComponents(),3);
    EXPECT_EQ(sequence.Report()["temporary_helpers_remaining"].toInt(),0);
}
TEST_F(AxoneArborLocalSequenceCheck, ATemporaryOutputCannotDisappearWhileDrivingAnOriginalSynapse){
    const auto b=PrivateArbor(1);AxoneArborLocalSequence sequence("foreign_output",b,LocalItems(b));sequence.StartNextReceiver();
    const auto& selected=b.receivers.front();const auto& path=selected.paths.front();
    const auto resolved=tree->ResolvePortPath(path.port);const auto dot=resolved.rfind('.');ASSERT_NE(dot,std::string::npos);
    const auto from=tree->GetName()+"."+resolved.substr(0,dot);const auto property=resolved.substr(dot+1);
    const auto destination=selected.receiver->GetName()+"."+path.membranePath+".ExcSynapse1";
    auto synapse=model->GetComponentL<NPulseSynapseCommon>(destination,true);ASSERT_TRUE(synapse);
    ASSERT_TRUE(model->BreakLink(from,property,destination,"Input"));synapse->Input.DetachFrom();
    ASSERT_TRUE(model->CreateLink("ArborLocal_Feedback0","Output",destination,"Input"));
    EXPECT_THROW(sequence.Stop("foreign_feedback_destination"),std::invalid_argument);EXPECT_TRUE(sequence.RecoveryRequired());
    EXPECT_TRUE(model->GetComponent("ArborLocal_Feedback0",true));EXPECT_TRUE(model->GetComponent("ArborLocal_Teacher",true));
    // Explicit caller repair of this test's deliberate mutation. No automatic
    // rollback is claimed by the coordinator, and no physical time advances.
    ASSERT_TRUE(model->BreakLink("ArborLocal_Feedback0","Output",destination,"Input"));synapse->Input.DetachFrom();
    ASSERT_TRUE(model->CreateLink(from,property,destination,"Input"));sequence.Stop("caller_repaired_fixture");
    EXPECT_EQ(model->GetNumComponents(),3);EXPECT_EQ(sequence.Report()["temporary_helpers_remaining"].toInt(),0);
}

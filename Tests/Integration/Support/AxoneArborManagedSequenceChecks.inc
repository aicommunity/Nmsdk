// Included after the actual prepared-attachment and training-binding fixtures.
class AxoneArborManagedSequenceCheck:public AxoneArborTrainingBindingCheck {
protected:
    std::ostringstream sequenceCsv;unsigned observed=0;
    std::vector<AxoneArborManagedSequenceItem> Items(const AxoneArborBindings& b){
        std::vector<AxoneArborManagedSequenceItem> items;
        for(const auto& receiver:b.receivers){
            AxoneArborManagedSequenceItem item;item.controller.receiverId=receiver.id;
            item.controller.maximumPresentations=4;auto& c=item.training;
            c.endTick=600;c.sourceIsi={.01,.08};c.maximumPresentations=4;c.maximumDelayTicks=1200;
            c.tolerances={.001,0.,.001};auto& p=c.protocol;
            p.schemaVersion=3;p.routing=ProbeRouting::AxoneFullBurst;p.revision="arbor_sequential_managed_fixture_v1";
            p.sampleId="two_events";p.patternHash=NmsdkTools::CanonicalModelDataSha256(QJsonArray{.01,.08}).toStdString();
            p.originStimulusId="pulse0";p.stimulusIds={"pulse0","pulse1"};p.maximumSampleGap=.0005;
            for(unsigned i=0;i<receiver.paths.size();++i)p.inputs.push_back({"axon_"+receiver.paths[i].port,"pulse"+std::to_string(i)});
            p.stimulusProfile=StimulusProfile{source->GetCompClassName(),1.,.001,2000.,0.,false,false};
            p.waveAssignment=WaveAssignmentPolicy::OrderedWholeBurst;p.peakSelection=PeakSelectionPolicy::AssignedBurstWave;
            c.onSample=[this,&b](const AxoneNativeSample& sample){
                ++observed;sequenceCsv<<sample.tick<<','<<sample.time<<','<<sample.source;
                for(double value:sample.terminals)sequenceCsv<<','<<value;
                for(double value:sample.somas)sequenceCsv<<','<<value;
                sequenceCsv<<','<<sample.decisionPotential<<','<<sample.neuronOutput;
                for(const auto& item:b.receivers)sequenceCsv<<','<<item.receiver->Output.GetData()(0,0);sequenceCsv<<'\n';
            };
            items.push_back(item);
        }
        return items;
    }
    void RunPresentation(AxoneArborManagedSequence& sequence,const AxoneArborManagedSequencePresentation& request){
        sequenceCsv.str("");sequenceCsv.clear();sequenceCsv.imbue(std::locale::classic());sequenceCsv<<std::setprecision(17);
        Reset();sequence.Begin();for(unsigned tick=0;tick<=request.presentation.request.endTick;++tick){
            model->Calculate();environment->IncreaseModelTimeByStep();}
        const auto result=sequence.Finish();
        Need(result.captureComplete && result.packetPreserved && result.evidence.observation.valid,"arbor_sequence_invalid_physical_measurement");
        const auto name="sequence_probe"+std::to_string(artifactSerial++);
        AxoneNativeProbeCheck::Record(result,name);Save(name+".csv",QByteArray::fromStdString(sequenceCsv.str()));
    }
    void CompleteScale(unsigned count){
        const auto b=PrivateArbor(count);const auto root=model.Get();const auto actualTree=tree.Get();
        AxoneArborManagedSequence sequence("sequential_fixture",b,Items(b));unsigned windows=0;
        for(unsigned i=0;i<count;++i){
            Reset();sequence.StartNextReceiver();
            while(const auto request=sequence.Next()){
                const auto again=sequence.Next();Need(bool(again),"arbor_sequence_pending_request_lost");
                EXPECT_EQ(again->presentation.request.trialId,request->presentation.request.trialId);
                EXPECT_EQ(request->receiverOrdinal,i);RunPresentation(sequence,*request);++windows;
            }
            sequence.CompleteReceiver();EXPECT_FALSE(sequence.RecoveryRequired());
            EXPECT_FALSE(model->GetComponent("ArborTrainer",true));EXPECT_EQ(model.Get(),root);EXPECT_EQ(tree.Get(),actualTree);
        }
        ASSERT_TRUE(sequence.Complete());const auto report=sequence.Report();Save("sequence.json",QJsonDocument(report).toJson());
        ASSERT_EQ(report["receivers"].toArray().size(),int(count));EXPECT_EQ(windows,4*count);EXPECT_EQ(observed,windows*601);
        for(const auto& value:report["receivers"].toArray()){
            const auto row=value.toObject();const auto training=row["training_at_closed_session"].toObject();
            EXPECT_EQ(training["actual_presentations"].toInt(),4);EXPECT_EQ(training["completed_observations"].toInt(),4);
            EXPECT_EQ(row["presentations"].toArray().size(),4);EXPECT_FALSE(row["classifier_accepted"].toBool());
            EXPECT_TRUE(row["fresh_joint_evaluation_required"].toBool());
            EXPECT_TRUE(row["detachment"].toObject()["retained_physics_verified"].toBool());
        }
        Reset();ASSERT_NO_THROW(NmsdkTools::InspectAxoneArborBindings(b));
        const auto joint=RunJoint(b,JointRequest(b,"fresh_after_sequential_training"),"fresh_after_sequence");
        ASSERT_TRUE(joint.captureComplete);EXPECT_EQ(joint.receivers.size(),count);
    }
};
TEST_F(AxoneArborManagedSequenceCheck, CompletesOneManagedSessionAndKeepsItsActualTree){CompleteScale(1);}
TEST_F(AxoneArborManagedSequenceCheck, CompletesTwoManagedSessionsWithoutReplacingOldRecipients){CompleteScale(2);}
TEST_F(AxoneArborManagedSequenceCheck, CompletesFourManagedSessionsAndFreshJointReadout){CompleteScale(4);}
TEST_F(AxoneArborManagedSequenceCheck, CompletesEightManagedSessionsWithExactPerReceiverCosts){CompleteScale(8);}
TEST_F(AxoneArborManagedSequenceCheck, CompletesSixteenManagedSessionsWithOneLiveController){CompleteScale(16);}
TEST_F(AxoneArborManagedSequenceCheck, DetachmentRejectsAnOpenWindowWithoutClosingIt){
    const auto b=PrivateArbor(1);auto items=Items(b);AxoneArborManagedSequence sequence("open_window",b,items);
    sequence.StartNextReceiver();const auto request=sequence.Next();ASSERT_TRUE(request);Reset();sequence.Begin();
    auto trainer=model->GetComponentL<NNeuronAxoneTimeLearner>("ArborTrainer",true);ASSERT_TRUE(trainer);
    ASSERT_TRUE(trainer->IsPresentationOpen());const auto time=environment->GetTime().GetTime();
    const auto detached=DetachAxoneArborTrainingController(b,*trainer);
    EXPECT_FALSE(detached.detached);EXPECT_FALSE(detached.recoveryRequired);EXPECT_TRUE(trainer->IsPresentationOpen());
    EXPECT_EQ(environment->GetTime().GetTime(),time);
    for(unsigned tick=0;tick<=600;++tick){model->Calculate();environment->IncreaseModelTimeByStep();}
    const auto result=sequence.Finish();EXPECT_TRUE(result.captureComplete);sequence.Stop("fixture_complete");
    EXPECT_FALSE(model->GetComponent("ArborTrainer",true));
}
TEST_F(AxoneArborManagedSequenceCheck, MissingResetDoesNotInventAnObservation){
    const auto b=PrivateArbor(1);AxoneArborManagedSequence sequence("missing_reset",b,Items(b));
    sequence.StartNextReceiver();ASSERT_TRUE(sequence.Next());EXPECT_THROW(sequence.Begin(),std::invalid_argument);
    const auto report=sequence.Report()["active_training"].toObject();EXPECT_EQ(report["actual_presentations"].toInt(),0);
    sequence.Stop("fixture_complete");EXPECT_FALSE(sequence.Complete());
}
TEST_F(AxoneArborManagedSequenceCheck, RejectsDuplicateUnknownAndLocalSessionPlansBeforeMutation){
    const auto b=PrivateArbor(2);const auto before=NmsdkTools::IdentifyModel(model.Get());
    auto items=Items(b);items[1].controller.receiverId=items[0].controller.receiverId;
    EXPECT_THROW(AxoneArborManagedSequence("duplicate",b,items),std::invalid_argument);
    items=Items(b);items[0].controller.receiverId="unknown";
    EXPECT_THROW(AxoneArborManagedSequence("unknown",b,items),std::invalid_argument);
    items=Items(b);items[0].controller.controllerVersion=3;
    EXPECT_THROW(AxoneArborManagedSequence("wrong_mode",b,items),std::invalid_argument);
    EXPECT_EQ(NmsdkTools::IdentifyModel(model.Get()),before);
}
TEST_F(AxoneArborManagedSequenceCheck, UnselectedRecipientChangeStopsBeforeAnotherMeasurement){
    const auto b=PrivateArbor(2);AxoneArborManagedSequence sequence("changed_other",b,Items(b));sequence.StartNextReceiver();
    auto zone=b.receivers[1].receiver->GetComponentL<NPulseLTZoneCommon>("LTZone",true);ASSERT_TRUE(zone);zone->Threshold=2.;
    EXPECT_THROW(sequence.Next(),std::invalid_argument);EXPECT_TRUE(sequence.RecoveryRequired());
    EXPECT_EQ(sequence.Report()["reason"].toString(),QString("arbor_sequence_unselected_receiver_changed"));
    sequence.Stop("fixture_complete");EXPECT_FALSE(sequence.Complete());
}
TEST_F(AxoneArborManagedSequenceCheck, ASharedStemChangeCannotBorrowTheOldTerminalRevision){
    const auto b=PrivateArbor(2);AxoneArborManagedSequence sequence("changed_stem",b,Items(b));sequence.StartNextReceiver();
    auto zone=tree->GetComponentL<NPulseLTZoneCommon>("Stem.Segment1.LTZone",true);ASSERT_TRUE(zone);zone->Threshold=.04;
    EXPECT_THROW(sequence.Next(),std::invalid_argument);EXPECT_TRUE(sequence.RecoveryRequired());sequence.Stop("fixture_complete");
}

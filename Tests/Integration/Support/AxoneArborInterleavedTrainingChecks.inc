class AxoneArborInterleavedTrainingCheck:public AxoneArborFeedbackCohortCheck {
protected:
    AxoneArborBindings bound;
    std::ostringstream interleavedCsv,jointCsv;
    unsigned sampleCount=0,jointSamples=0;
    bool feedbackObserved=false;
    void Trace(const AxoneNativeSample& sample){
        feedbackObserved|=sample.neuronOutput>.5;
        EXPECT_EQ(sample.tick,sampleCount++);interleavedCsv<<sample.tick<<','<<sample.time<<','<<sample.source;
        for(double value:sample.terminals)interleavedCsv<<','<<value;
        for(double value:sample.somas)interleavedCsv<<','<<value;
        interleavedCsv<<','<<sample.decisionPotential<<','<<sample.neuronOutput;
        for(const auto& receiver:bound.receivers)interleavedCsv<<','<<receiver.receiver->Output.GetData()(0,0);
    }
    std::vector<AxoneArborInterleavedItem> Plan(unsigned count,bool local,bool different=false,bool mixed=false,
        AxoneLocalFeedbackMode feedbackMode=AxoneLocalFeedbackMode::PhysicalTeacher,
        Normalization normalization=Normalization::SynapseCount,unsigned managedBudget=6){
        bound=PrivateArbor(count);const auto managed=Items(bound);const auto feedback=FeedbackPlan(bound,feedbackMode);
        std::vector<AxoneArborInterleavedItem> result;
        for(unsigned i=0;i<count;++i){AxoneArborInterleavedItem item;
            item.controller=managed[i].controller;item.controller.controllerName="Interleaved_"+bound.receivers[i].id;
            item.expectedSourceTicks={20,different&&i%2?160u:180u};
            if(local||(mixed&&i%2)){
                auto c=feedback.training[i];c.learningPresentations=2;c.maximumPresentations=6;c.plasticityEnabled=true;
                item.controller.controllerVersion=3;item.controller.maximumPresentations=6;
                item.feedbackDelaySeconds=feedback.feedback[i].delaySeconds;item.auxiliaryPrefix="InterleavedFeedback_"+bound.receivers[i].id;
                if(different&&i%2){c.sourceIsi={.01,.07};c.protocol.patternHash=NmsdkTools::CanonicalModelDataSha256(QJsonArray{.01,.07}).toStdString();}
                c.onSample=[this](const AxoneLocalSample& sample){Trace(sample.physical);interleavedCsv<<','<<sample.feedbackOrigin;
                    for(double value:sample.feedback)interleavedCsv<<','<<value;interleavedCsv<<'\n';};item.training=c;
            }else{
                auto c=managed[i].training;c.maximumPresentations=managedBudget;c.normalization=normalization;
                c.tolerances.amplitudeAbsolute=0.;c.tolerances.amplitudeRelative=0.;
                item.controller.maximumPresentations=managedBudget;
                if(different&&i%2){c.sourceIsi={.01,.07};c.protocol.patternHash=NmsdkTools::CanonicalModelDataSha256(QJsonArray{.01,.07}).toStdString();}
                c.onSample=[this](const AxoneNativeSample& sample){Trace(sample);interleavedCsv<<'\n';};item.training=c;
            }
            result.push_back(item);
        }
        return result;
    }
    void Open(AxoneArborInterleavedTraining& training){
        sampleCount=0;interleavedCsv.str("");interleavedCsv.clear();interleavedCsv.imbue(std::locale::classic());interleavedCsv<<std::setprecision(17);
        Reset();training.Begin();
    }
    void Window(AxoneArborInterleavedTraining& training,const AxoneArborInterleavedPresentation& request){
        Open(training);for(unsigned tick=0;tick<=request.request.endTick;++tick){model->Calculate();environment->IncreaseModelTimeByStep();}
        const auto result=training.Finish();Need(result.captureComplete&&result.packetPreserved&&sampleCount==601,"interleaved_complete_packet_required");
        Need(!interleavedCsv.fail(),"interleaved_csv_serialization_failed");const auto id="interleaved_window"+std::to_string(artifactSerial++);
        AxoneNativeProbeCheck::Record(result,id);Save(id+".csv",QByteArray::fromStdString(interleavedCsv.str()));
    }
    void DrainTraining(AxoneArborInterleavedTraining& training){
        unsigned windows=0;while(const auto request=training.Next()){
            const auto again=training.Next();Need(bool(again)&&again->request.trialId==request->request.trialId&&
                again->receiverOrdinal==request->receiverOrdinal,"interleaved_idempotent_request_required");
            Window(training,*request);Need(++windows<=32768,"interleaved_declared_total_budget");}
    }
    void Joint(AxoneArborInterleavedTraining& training){
        EXPECT_FALSE(training.Complete());Reset();training.CompleteTraining();ASSERT_TRUE(training.TrainingComplete());
        ASSERT_NO_THROW(NmsdkTools::InspectAxoneArborBindings(bound));unsigned packets=0;
        while(const auto request=training.NextJoint()){
            jointSamples=0;jointCsv.str("");jointCsv.clear();jointCsv.imbue(std::locale::classic());jointCsv<<std::setprecision(17);
            Reset();training.BeginJoint();for(unsigned tick=0;tick<=request->endTick;++tick){model->Calculate();Need(training.ObserveJoint(),"interleaved_joint_observation_failed");environment->IncreaseModelTimeByStep();}
            const auto result=training.FinishJoint();ASSERT_TRUE(result.captureComplete);EXPECT_EQ(jointSamples,601u);
            EXPECT_EQ(result.receivers.size(),bound.receivers.size());ASSERT_EQ(result.sourceEvents.size(),2u);
            EXPECT_EQ(result.sourceEvents[0].onsetTick,request->expectedSourceTicks[0]);EXPECT_EQ(result.sourceEvents[1].onsetTick,request->expectedSourceTicks[1]);
            for(const auto& receiver:result.receivers){EXPECT_EQ(receiver.modelBefore,receiver.modelAfter);EXPECT_EQ(receiver.terminalEvents.size(),2u);}
            Need(!jointCsv.fail(),"interleaved_joint_csv_serialization_failed");const auto id="interleaved_joint"+std::to_string(packets++);
            ReportJoint(result,id);Save(id+".csv",QByteArray::fromStdString(jointCsv.str()));
        }
        EXPECT_EQ(packets,unsigned(training.Report()["receiver_training_count"].toInt()));EXPECT_TRUE(training.Complete());EXPECT_FALSE(training.RecoveryRequired());
    }
    std::function<void(const AxoneArborSample&)> JointSink(){return [this](const AxoneArborSample& sample){EXPECT_EQ(sample.tick,jointSamples++);JointRow(sample,jointCsv);};}
    void CheckDifferentPacketStartup(bool local,bool mixed=false){
        auto items=Plan(2,local,true,mixed);const auto time=environment->GetTime().GetTime();
        AxoneArborInterleavedTraining training("different_packet_startup",bound,items,JointSink());
        ASSERT_NO_THROW(training.Start());const auto report=training.Report();
        EXPECT_EQ(environment->GetTime().GetTime(),time);EXPECT_EQ(report["initialized_sessions"].toInt(),2);
        EXPECT_TRUE(report["presentations"].toArray().isEmpty());EXPECT_FALSE(training.RecoveryRequired());
        const auto selections=report["source_packet_selections"].toArray();ASSERT_EQ(selections.size(),2);
        for(int i=0;i<2;++i){const auto row=selections[i].toObject();
            EXPECT_EQ(row["receiver_id"].toString(),QString::fromStdString(items[i].controller.receiverId));
            EXPECT_EQ(row["selection_boundary"].toString(),QString("SessionInitialization"));
            EXPECT_EQ(row["source_isi_s"].toArray(),(i?QJsonArray{.01,.07}:QJsonArray{.01,.08}));
            EXPECT_TRUE(row["only_declared_matrix_data_changed"].toBool());EXPECT_EQ(row["physical_steps"].toInt(),0);
            auto node=model->GetComponentL<NNeuronAxoneTimeLearner>(items[i].controller.controllerName,true);ASSERT_TRUE(node);
            EXPECT_EQ(node->RequestedPresentations.GetData(),0);EXPECT_EQ(node->ActualPresentations.GetData(),0);
            EXPECT_EQ(node->CompletedObservations.GetData(),0);EXPECT_FALSE(node->IsPresentationOpen());}
        // The last initialized target differs from the first scheduled one.
        // Next must select the first full packet without restarting sessions.
        EXPECT_EQ(dataset->MatrixData(1,0),.07);const auto request=training.Next();ASSERT_TRUE(request);
        EXPECT_EQ(request->receiverOrdinal,0u);EXPECT_EQ(dataset->MatrixData(1,0),.08);
        EXPECT_EQ(environment->GetTime().GetTime(),time);EXPECT_EQ(request->purpose,"CapturingReferences");
        training.Stop("startup_boundary_verified");Save("different-packet-startup.json",QJsonDocument(training.Report()).toJson());
    }
    void CompleteScale(unsigned count,bool local,bool different=false,bool mixed=false,
        AxoneLocalFeedbackMode feedback=AxoneLocalFeedbackMode::PhysicalTeacher,
        Normalization normalization=Normalization::SynapseCount,unsigned budget=6,bool requireBank=false,bool forbidBank=false){
        auto items=Plan(count,local,different,mixed,feedback,normalization,budget);
        if(requireBank){NmsdkTests::ApplyAxoneBankFeedbackControl(bound.receivers[0].receiver);
            auto& managed=std::get<AxoneManagedTrainingConfig>(items[0].training);
            NmsdkTests::ConfigureAxoneBankFeedbackTolerance(managed);
            Save("normalization-control.json",QJsonDocument(NmsdkTests::AxoneBankFeedbackControlDescription()).toJson());}
        AxoneArborInterleavedTraining training("interleaved_fixture",bound,items,JointSink());training.Start();DrainTraining(training);
        auto report=training.Report();ASSERT_TRUE(report["original_reference_barrier_complete"].toBool());
        const auto windows=report["presentations"].toArray();unsigned references=0;bool plasticity=false,bank=false;
        for(const auto& value:windows){const auto row=value.toObject();
            if(row["before_reference_barrier"].toBool()){++references;EXPECT_EQ(row["purpose"].toString(),QString("CapturingReferences"));}
            else EXPECT_EQ(references,2*count);}
        EXPECT_EQ(references,2*count);
        const auto steps=report["private_steps"].toArray();std::set<QString> actors;
        for(const auto& value:steps){const auto step=value.toObject();actors.insert(step["receiver_id"].toString());
            EXPECT_EQ(step["peer_transitions_applied"].toInt(),int(count-1));EXPECT_FALSE(step["references_recaptured"].toBool());
            plasticity|=step["tree_changed"].toBool();bank|=step["receiving_bank_changed"].toBool();}
        EXPECT_EQ(actors.size(),count);if(local)EXPECT_TRUE(plasticity);if(requireBank)EXPECT_TRUE(bank);
        if(requireBank)EXPECT_TRUE(feedbackObserved);if(forbidBank)EXPECT_FALSE(bank);
        if(different){bool actualMatrixChange=false;for(const auto& value:report["source_packet_selections"].toArray())actualMatrixChange|=value.toObject()["matrix_changed"].toBool();EXPECT_TRUE(actualMatrixChange);}
        Joint(training);report=training.Report();Save("interleaved-training.json",QJsonDocument(report).toJson());
        EXPECT_FALSE(report["sessions_restarted"].toBool());EXPECT_FALSE(report["classifier_accepted"].toBool());
        EXPECT_TRUE(report["independent_Cal_Test_required"].toBool());EXPECT_FALSE(report["full_P8_accepted"].toBool());
    }
};
TEST_F(AxoneArborInterleavedTrainingCheck, NativeDatasetRebuildRestoresReadinessWithoutResettingPhysicalPeers){
    Plan(2,false,true);const auto time=environment->GetTime().GetTime();
    const auto datasetIdentity=dataset->ObserveIdentity(),treeIdentity=bound.tree->ObserveIdentity();
    const auto source=dataset->GetComponentL<NPulseGeneratorTransit>("Generator1",true);ASSERT_TRUE(source);
    const auto sourceIdentity=source->ObserveIdentity();const auto sourceLife=source->ObserveLifecycle();
    const auto datasetLife=dataset->ObserveLifecycle(),treeLife=bound.tree->ObserveLifecycle(),rootLife=model->ObserveLifecycle();
    const auto receiverLife=bound.receivers[0].receiver->ObserveLifecycle();
    ASSERT_TRUE(NmsdkTools::IdentifyModel(model)["valid"].toBool());
    MDMatrix<double> packet;packet.Assign(2,1,0.);packet(0,0)=.01;packet(1,0)=.07;dataset->MatrixData=packet;
    ASSERT_FALSE(dataset->IsReady());const auto invalid=NmsdkTools::IdentifyModel(model);
    ASSERT_FALSE(invalid["valid"].toBool());bool found=false;
    for(const auto& item:invalid["diagnostics"].toArray())
        found|=item.toString()==QString::fromStdString("$."+dataset->GetName()+": model_not_ready_or_initialized");
    EXPECT_TRUE(found);
    const auto marker=model->OperationFailureSequence();dataset->Build();
    NmsdkTools::RequireNativeOperationsUnchanged(*model,marker);
    EXPECT_TRUE(dataset->IsReady());EXPECT_TRUE(dataset->IsInit());EXPECT_TRUE(NmsdkTools::IdentifyModel(model)["valid"].toBool());
    EXPECT_EQ(dataset->MatrixData(0,0),.01);EXPECT_EQ(dataset->MatrixData(1,0),.07);
    EXPECT_TRUE(datasetIdentity.IsCurrent());EXPECT_TRUE(sourceIdentity.IsCurrent());EXPECT_TRUE(treeIdentity.IsCurrent());
    EXPECT_FALSE(datasetLife.IsCurrent());EXPECT_FALSE(sourceLife.IsCurrent());
    EXPECT_TRUE(rootLife.IsCurrent());EXPECT_TRUE(treeLife.IsCurrent());EXPECT_TRUE(receiverLife.IsCurrent());
    EXPECT_EQ(environment->GetTime().GetTime(),time);
}
TEST_F(AxoneArborInterleavedTrainingCheck, OwnedPacketSelectionRebuildsSourceAndPreservesPeersBeforeAnyPresentation){
    auto plan=Plan(2,false,true);const auto time=environment->GetTime().GetTime();
    const auto rootLife=model->ObserveLifecycle(),treeLife=bound.tree->ObserveLifecycle();
    const auto firstLife=bound.receivers[0].receiver->ObserveLifecycle(),secondLife=bound.receivers[1].receiver->ObserveLifecycle();
    AxoneArborInterleavedTraining training("owned_packet_readiness",bound,plan);ASSERT_NO_THROW(training.Start());
    auto report=training.Report();ASSERT_EQ(report["initialized_sessions"].toInt(),2);
    ASSERT_EQ(report["source_packet_selections"].toArray().size(),2);
    EXPECT_FALSE(report["source_packet_selections"].toArray()[0].toObject()["source_rebuilt"].toBool());
    EXPECT_TRUE(report["source_packet_selections"].toArray()[1].toObject()["source_rebuilt"].toBool());
    EXPECT_TRUE(dataset->IsReady());EXPECT_EQ(dataset->MatrixData(1,0),.07);
    ASSERT_TRUE(training.Next());EXPECT_TRUE(dataset->IsReady());EXPECT_EQ(dataset->MatrixData(1,0),.08);
    EXPECT_TRUE(rootLife.IsCurrent());EXPECT_TRUE(treeLife.IsCurrent());EXPECT_TRUE(firstLife.IsCurrent());EXPECT_TRUE(secondLife.IsCurrent());
    EXPECT_EQ(environment->GetTime().GetTime(),time);
    for(const auto& item:plan){auto node=model->GetComponentL<NNeuronAxoneTimeLearner>(item.controller.controllerName,true);ASSERT_TRUE(node);
        EXPECT_EQ(node->ActualPresentations.GetData(),0);EXPECT_EQ(node->CompletedObservations.GetData(),0);}
    training.Stop("owned_readiness_checked");
}
TEST_F(AxoneArborInterleavedTrainingCheck, ForeignUnreadyPacketIsRejectedWithoutNativeRebuild){
    auto plan=Plan(2,false,true);AxoneArborInterleavedTraining training("foreign_unready_packet",bound,plan);
    const auto time=environment->GetTime().GetTime();const auto life=dataset->ObserveLifecycle();
    MDMatrix<double> foreign;foreign.Assign(2,1,.02);dataset->MatrixData=foreign;
    EXPECT_THROW(training.Start(),std::invalid_argument);EXPECT_FALSE(dataset->IsReady());EXPECT_TRUE(life.IsCurrent());
    const auto report=training.Report();EXPECT_EQ(report["initialized_sessions"].toInt(),0);
    EXPECT_FALSE(report["invalid_whole_model_diagnostics"].toArray().isEmpty());
    EXPECT_EQ(environment->GetTime().GetTime(),time);
    for(const auto& item:plan)EXPECT_FALSE(model->GetComponentL<NNeuronAxoneTimeLearner>(item.controller.controllerName,true));
    training.Stop("foreign_readiness_rejected");
}
TEST_F(AxoneArborInterleavedTrainingCheck, ForeignReceiverUninitializationIsNeverRepairedByPacketSelection){
    auto plan=Plan(2,false,true);AxoneArborInterleavedTraining training("foreign_receiver_readiness",bound,plan);
    const auto time=environment->GetTime().GetTime();const auto sourceLife=dataset->ObserveLifecycle();
    bound.receivers[0].receiver->UnInit();EXPECT_THROW(training.Start(),std::invalid_argument);
    EXPECT_FALSE(bound.receivers[0].receiver->IsInit());EXPECT_TRUE(sourceLife.IsCurrent());
    EXPECT_EQ(training.Report()["initialized_sessions"].toInt(),0);EXPECT_EQ(environment->GetTime().GetTime(),time);
    training.Stop("foreign_receiver_rejected");
}
TEST_F(AxoneArborInterleavedTrainingCheck, DifferentManagedPacketsAreSelectedBeforeSessionInitialization){CheckDifferentPacketStartup(false);}
TEST_F(AxoneArborInterleavedTrainingCheck, DifferentLocalPacketsAreSelectedBeforeSessionInitialization){CheckDifferentPacketStartup(true);}
TEST_F(AxoneArborInterleavedTrainingCheck, DifferentMixedPacketsAreSelectedBeforeSessionInitialization){CheckDifferentPacketStartup(false,true);}
TEST_F(AxoneArborInterleavedTrainingCheck, AForeignPacketBeforeStartIsRejectedBeforeControllerAttachment){
    auto plan=Plan(2,false,true);AxoneArborInterleavedTraining training("foreign_start_packet",bound,plan);
    MDMatrix<double> foreign;foreign.Assign(2,1,.02);dataset->MatrixData=foreign;
    EXPECT_THROW(training.Start(),std::invalid_argument);EXPECT_TRUE(training.RecoveryRequired());
    EXPECT_EQ(dataset->MatrixData(0,0),.02);EXPECT_EQ(training.Report()["initialized_sessions"].toInt(),0);
    for(const auto& item:plan)EXPECT_FALSE(model->GetComponentL<NNeuronAxoneTimeLearner>(item.controller.controllerName,true));
    training.Stop("fixture_closed");
}
TEST_F(AxoneArborInterleavedTrainingCheck, OneManagedRecipientReachesTheFreshPassiveBarrier){CompleteScale(1,false);}
TEST_F(AxoneArborInterleavedTrainingCheck, TwoManagedRecipientsUseTheirDifferentCompletePackets){CompleteScale(2,false,true);}
TEST_F(AxoneArborInterleavedTrainingCheck, FourManagedRecipientsKeepEveryOriginalReferenceFamily){CompleteScale(4,false,true);}
TEST_F(AxoneArborInterleavedTrainingCheck, EightManagedRecipientsRetainOnePhysicalArbor){CompleteScale(8,false,true);}
TEST_F(AxoneArborInterleavedTrainingCheck, SixteenManagedRecipientsKeepTheirOriginalBudgets){CompleteScale(16,false,true);}
TEST_F(AxoneArborInterleavedTrainingCheck, OneLocalRecipientUsesRealTeacherFeedback){CompleteScale(1,true);}
TEST_F(AxoneArborInterleavedTrainingCheck, TwoLocalRecipientsAlternateDifferentWholePackets){CompleteScale(2,true,true);}
TEST_F(AxoneArborInterleavedTrainingCheck, FourLocalRecipientsKeepTheirFractionalState){CompleteScale(4,true,true);}
TEST_F(AxoneArborInterleavedTrainingCheck, EightLocalRecipientsReachJointPassiveReadout){CompleteScale(8,true,true);}
TEST_F(AxoneArborInterleavedTrainingCheck, SixteenLocalRecipientsRetainAllPhysicalReceivers){CompleteScale(16,true,true);}
TEST_F(AxoneArborInterleavedTrainingCheck, ReceiverDrivenFeedbackNeedsNoTeacherRoster){CompleteScale(2,true,true,false,AxoneLocalFeedbackMode::ReceiverActivity);}
TEST_F(AxoneArborInterleavedTrainingCheck, ManagedAndLocalAlgorithmsShareOneClosedStepSchedule){CompleteScale(2,false,true,true);}
TEST_F(AxoneArborInterleavedTrainingCheck, ActualNsBankWritesAreValidatedBeforeTheLocalPeerResumes){CompleteScale(2,false,false,true,AxoneLocalFeedbackMode::PhysicalTeacher,Normalization::SynapseCount,64,true);}
TEST_F(AxoneArborInterleavedTrainingCheck, ActualRsBankWritesAreValidatedBeforeTheLocalPeerResumes){CompleteScale(2,false,false,true,AxoneLocalFeedbackMode::PhysicalTeacher,Normalization::TipResistance,64,true);}
TEST_F(AxoneArborInterleavedTrainingCheck, PassiveNsInterleavingDoesNotInventAReceivingBankWrite){CompleteScale(2,false,false,true,AxoneLocalFeedbackMode::PhysicalTeacher,Normalization::SynapseCount,64,false,true);}
TEST_F(AxoneArborInterleavedTrainingCheck, PassiveRsInterleavingDoesNotInventAReceivingBankWrite){CompleteScale(2,false,false,true,AxoneLocalFeedbackMode::PhysicalTeacher,Normalization::TipResistance,64,false,true);}
TEST_F(AxoneArborInterleavedTrainingCheck, APreparedOrOpenTrainingWindowCannotCrossTheFinalBarrier){
    auto plan=Plan(2,true,true);AxoneArborInterleavedTraining training("early_barrier",bound,plan);training.Start();
    ASSERT_TRUE(training.Next());EXPECT_THROW(training.CompleteTraining(),std::invalid_argument);Open(training);
    EXPECT_THROW(training.Next(),std::invalid_argument);
    EXPECT_THROW(training.Begin(),std::invalid_argument);
    const auto time=environment->GetTime().GetTime();EXPECT_THROW(training.CompleteTraining(),std::invalid_argument);EXPECT_EQ(environment->GetTime().GetTime(),time);
    training.Stop("fixture_closed");EXPECT_FALSE(training.Complete());
}
TEST_F(AxoneArborInterleavedTrainingCheck, PartialInterruptionKeepsTheActualPhysicsAndClosesOwnHelpers){
    auto plan=Plan(2,true,true);AxoneArborInterleavedTraining training("partial",bound,plan);training.Start();ASSERT_TRUE(training.Next());Open(training);
    for(unsigned tick=0;tick<21;++tick){model->Calculate();environment->IncreaseModelTimeByStep();}
    const auto treeBefore=NmsdkTools::IdentifyModel(tree.Get(),{{&source->Output,"source"}});const auto time=environment->GetTime().GetTime();
    training.Stop("intentional_partial_window");EXPECT_EQ(environment->GetTime().GetTime(),time);EXPECT_EQ(NmsdkTools::IdentifyModel(tree.Get(),{{&source->Output,"source"}}),treeBefore);
    EXPECT_FALSE(training.Complete());EXPECT_FALSE(training.RecoveryRequired());EXPECT_EQ(sampleCount,21u);Save("interrupted-interleaving.json",QJsonDocument(training.Report()).toJson());
}
TEST_F(AxoneArborInterleavedTrainingCheck, DuplicateAndUnknownReceiverPlansFailBeforeMutation){
    auto plan=Plan(2,false);const auto before=NmsdkTools::IdentifyModel(model.Get());
    auto duplicate=plan;duplicate[1].controller.receiverId=duplicate[0].controller.receiverId;
    EXPECT_THROW(AxoneArborInterleavedTraining("duplicate",bound,duplicate),std::invalid_argument);
    plan[0].controller.receiverId="unknown";EXPECT_THROW(AxoneArborInterleavedTraining("unknown",bound,plan),std::invalid_argument);
    EXPECT_EQ(NmsdkTools::IdentifyModel(model.Get()),before);
}
TEST_F(AxoneArborInterleavedTrainingCheck, AForeignMatrixWriteCannotBeAdmittedAsAnOwnedPacketSelection){
    auto plan=Plan(2,true,true);AxoneArborInterleavedTraining training("foreign_packet",bound,plan);training.Start();
    MDMatrix<double> foreign;foreign.Assign(2,1,.02);dataset->MatrixData=foreign;
    EXPECT_THROW(training.Next(),std::invalid_argument);EXPECT_TRUE(training.RecoveryRequired());EXPECT_EQ(dataset->MatrixData(0,0),.02);training.Stop("fixture_closed");
}
TEST_F(AxoneArborInterleavedTrainingCheck, AForeignUnselectedReceiverEditIsRejectedBetweenWindows){
    auto plan=Plan(2,false);AxoneArborInterleavedTraining training("foreign_receiver",bound,plan);training.Start();
    auto zone=bound.receivers[1].receiver->GetComponentL<NPulseLTZoneCommon>("LTZone",true);ASSERT_TRUE(zone);zone->Threshold=2.;
    EXPECT_THROW(training.Next(),std::invalid_argument);EXPECT_TRUE(training.RecoveryRequired());EXPECT_EQ(zone->Threshold.GetData(),2.);training.Stop("fixture_closed");
}
TEST_F(AxoneArborInterleavedTrainingCheck, TheJointBarrierRejectsAReceiverChangeAfterTrainingHelpersAreRemoved){
    auto plan=Plan(1,false);AxoneArborInterleavedTraining training("changed_joint",bound,plan);training.Start();DrainTraining(training);Reset();training.CompleteTraining();
    auto zone=bound.receivers[0].receiver->GetComponentL<NPulseLTZoneCommon>("LTZone",true);ASSERT_TRUE(zone);zone->Threshold=2.;
    EXPECT_THROW(training.NextJoint(),std::invalid_argument);EXPECT_TRUE(training.RecoveryRequired());EXPECT_FALSE(training.Complete());
}

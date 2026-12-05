// Actual local sessions on an existing shared arbor, not a stand-in network.
class AxoneArborLocalRetentionCheck:public AxoneArborManagedSequenceCheck {
protected:
    AxoneArborBindings arbor;
    AxoneArborTrainingControllerResult attached;
    AxoneLocalFeedbackBindings feedback;
    AxoneLocalTrainingConfig configuration;
    std::vector<std::string> auxiliaries;
    std::string feedbackOriginPath;
    unsigned localSamples=0;
    std::ostringstream localCsv;
    template<class T> UEPtr<T> AttachAuxiliary(const std::string& image,const std::string& name){
        auto node=dynamic_pointer_cast<T>(storage->TakeObject(image));Need(bool(node),"arbor_local_auxiliary_factory");
        node->Name=name;node->SetEnvironment(environment);node->UnInit();node->SetGlobalTimeStep(2000);
        UEPtr<UContainer> base=node;Need(model->AddComponent(base)!=ForbiddenId,"arbor_local_auxiliary_attach");
        auxiliaries.push_back(name);return node;
    }
    void PrepareLocal(unsigned count,AxoneLocalFeedbackMode mode=AxoneLocalFeedbackMode::PhysicalTeacher,bool plasticity=true){
        arbor=PrivateArbor(count);auto q=Spec(arbor);q.receiverId=arbor.receivers.front().id;
        q.controllerVersion=3;q.maximumPresentations=5;
        auto added=AttachAxoneArborTrainingController(arbor,q);attached=added;
        Need(attached.attached && !attached.recoveryRequired,"arbor_local_training_controller_attach");
        const auto managed=Items(arbor).front().training;
        configuration.protocol=managed.protocol;configuration.sourceIsi=managed.sourceIsi;configuration.endTick=600;
        configuration.maximumPresentations=5;configuration.learningPresentations=1;configuration.maximumDelayTicks=1200;
        configuration.tolerances=managed.tolerances;configuration.feedbackMode=mode;configuration.plasticityEnabled=plasticity;
        configuration.rules.assign(2,AxoneLocalTimingParameters{.02,.005,.001,.002});
        feedbackOriginPath=arbor.receivers.front().receiver->GetName();
        if(mode==AxoneLocalFeedbackMode::PhysicalTeacher){
            feedback.teacherDataset=AttachAuxiliary<NDatasetMatrix>("NDatasetMatrix","ArborTeacher");
            auto data=feedback.teacherDataset;data->NumSamples=1;data->NumFeatures=1;data->MaxSpikesPerFeature=1;
            data->PulseGeneratorClassName="NPulseGeneratorTransit";MDMatrix<double> pattern;pattern.Assign(1,1,.03);
            MDMatrix<int> classes;classes.Assign(1,1,1);data->MatrixData=pattern;data->MatrixClasses=classes;
            data->Iteration=0;data->TimeGeneration=1.;data->Build();data->StateGeneration=2;data->Delay=2.;
            data->LoopSamples=false;data->AdvanceSampleAfterBurst=false;
            auto generator=data->GetComponentL<NPulseGeneratorTransit>("Generator1",true);Need(bool(generator),"arbor_local_teacher_generator");
            generator->Amplitude=1.;generator->PulseLength=.001;generator->FrequencyDeviation=0.;
            generator->UseTransitSignal=false;generator->UsePatternOutput=false;data->Init();data->Reset();
            feedbackOriginPath="ArborTeacher.Generator1";
        }
        for(unsigned i=0;i<2;++i){
            auto route=AttachAuxiliary<NAxoneDelay>("NAxoneDelay","ArborFeedback"+std::to_string(i));
            route->DelayTime=.002;route->Build();
            Need(model->CreateLink(feedbackOriginPath,"Output",route->GetName(),"Input"),"arbor_local_real_feedback_link");
            route->Init();route->Reset();feedback.routes.push_back(route);
        }
        Need(model->SetComponentPosition(attached.controller->GetName(),model->GetNumComponents()-1),"arbor_local_controller_last");
        for(std::size_t i=1;i<arbor.receivers.size();++i){
            AxoneNativeProbeBindings other;other.network=model;other.dataset=dataset;other.tree=tree;
            other.receiver=arbor.receivers[i].receiver.Get();other.paths=arbor.receivers[i].paths;
            feedback.retainedReceivers.push_back(other);
        }
        configuration.onSample=[this](const AxoneLocalSample& sample){
            Need(sample.physical.tick==localSamples++,"arbor_local_sample_order");
            localCsv<<sample.physical.tick<<','<<sample.physical.time<<','<<sample.physical.source<<','<<sample.feedbackOrigin;
            for(double value:sample.physical.terminals)localCsv<<','<<value;
            for(double value:sample.feedback)localCsv<<','<<value;
            for(const auto& item:arbor.receivers)localCsv<<','<<item.receiver->Output.GetData()(0,0);localCsv<<'\n';
        };
        Reset();
    }
    void RemoveLocal(){
        if(attached.controller){
            attached.controller->CancelSession("arbor_local_fixture_detach");
            const auto result=DetachAxoneArborTrainingController(arbor,*attached.controller);
            Need(result.detached && result.retainedPhysicsVerified && !result.recoveryRequired,"arbor_local_detach_retains_physics");
            attached.controller=0;
        }
        for(const auto& route:feedback.routes){
            Need(model->BreakLink(feedbackOriginPath,"Output",route->GetName(),"Input"),"arbor_local_remove_feedback_link");
            route->Input.DetachFrom();
        }
        for(auto it=auxiliaries.rbegin();it!=auxiliaries.rend();++it)model->DelComponent(*it,true);
        auxiliaries.clear();feedback.routes.clear();feedback.teacherDataset=0;
    }
    void RunLocal(unsigned count,AxoneLocalFeedbackMode mode=AxoneLocalFeedbackMode::PhysicalTeacher,bool plasticity=true){
        PrepareLocal(count,mode,plasticity);std::vector<QString> retained;
        for(const auto& other:feedback.retainedReceivers)retained.push_back(InspectAxoneNativeModel(other)["receiver_sha256"].toString());
        auto trainer=attached.controller;trainer->BeginLocalTraining("existing_arbor_local",feedback,configuration);unsigned windows=0;
        while(const auto request=trainer->NextLocalPresentation()){
            const auto again=trainer->NextLocalPresentation();Need(bool(again),"arbor_local_pending_request_lost");
            EXPECT_EQ(request->request.trialId,again->request.trialId);localSamples=0;localCsv.str("");localCsv.clear();
            localCsv.imbue(std::locale::classic());localCsv<<std::setprecision(17);Reset();trainer->BeginLocalPresentation();
            for(unsigned tick=0;tick<=request->request.endTick;++tick){model->Calculate();environment->IncreaseModelTimeByStep();}
            const auto result=trainer->FinishLocalPresentation();ASSERT_TRUE(result.captureComplete);ASSERT_TRUE(result.packetPreserved);
            EXPECT_EQ(localSamples,601u);const auto name="arbor_local_probe"+std::to_string(windows++);
            AxoneNativeProbeCheck::Record(result,name);Save(name+".csv",QByteArray::fromStdString(localCsv.str()));
        }
        const auto report=trainer->LocalTrainingReport();Save("arbor-local-training.json",QJsonDocument(report).toJson());
        EXPECT_EQ(windows,5u);EXPECT_EQ(report["complete_physical_windows"].toInt(),5);
        EXPECT_EQ(report["actual_presentations"].toInt(),5);EXPECT_EQ(report["learning_presentations"].toInt(),1);
        EXPECT_EQ(report["retained_receiver_count"].toInt(),int(count-1));
        EXPECT_TRUE(report["retained_receivers_checked_every_sample"].toBool());
        EXPECT_NE(report["state"].toString(),QString("InvalidObservation"));
        for(std::size_t i=0;i<retained.size();++i)
            EXPECT_EQ(InspectAxoneNativeModel(feedback.retainedReceivers[i])["receiver_sha256"].toString(),retained[i]);
        RemoveLocal();Reset();EXPECT_NO_THROW(NmsdkTools::InspectAxoneArborBindings(arbor));
        const auto joint=RunJoint(arbor,JointRequest(arbor,"fresh_after_local"),"fresh_after_local");
        ASSERT_TRUE(joint.captureComplete);EXPECT_EQ(joint.receivers.size(),count);
    }
};
TEST_F(AxoneArborLocalRetentionCheck, OneTeacherDrivenSessionUsesActualFeedback){RunLocal(1);}
TEST_F(AxoneArborLocalRetentionCheck, TwoRecipientsKeepTheUnselectedParameters){RunLocal(2);}
TEST_F(AxoneArborLocalRetentionCheck, FourRecipientsRunOnePhysicalNetwork){RunLocal(4);}
TEST_F(AxoneArborLocalRetentionCheck, EightRecipientsKeepTheirOriginalInputs){RunLocal(8);}
TEST_F(AxoneArborLocalRetentionCheck, SixteenRecipientsKeepTheirOriginalIdentities){RunLocal(16);}
TEST_F(AxoneArborLocalRetentionCheck, ReceiverFeedbackUsesTheSelectedOutputWithTwoRecipients){RunLocal(2,AxoneLocalFeedbackMode::ReceiverActivity);}
TEST_F(AxoneArborLocalRetentionCheck, ReceiverFeedbackSupportsSixteenRecipients){RunLocal(16,AxoneLocalFeedbackMode::ReceiverActivity);}
TEST_F(AxoneArborLocalRetentionCheck, FrozenPlasticityStillMeasuresFiveCompleteWindows){RunLocal(2,AxoneLocalFeedbackMode::PhysicalTeacher,false);}
TEST_F(AxoneArborLocalRetentionCheck, OmittedActualRecipientIsRejectedBeforeLocalLearning){
    PrepareLocal(2);feedback.retainedReceivers.clear();
    EXPECT_THROW(attached.controller->BeginLocalTraining("omitted",feedback,configuration),std::invalid_argument);RemoveLocal();
}
TEST_F(AxoneArborLocalRetentionCheck, DuplicateRetainedRecipientsAreRejected){
    PrepareLocal(2);feedback.retainedReceivers.push_back(feedback.retainedReceivers.front());
    EXPECT_THROW(attached.controller->BeginLocalTraining("duplicate",feedback,configuration),std::invalid_argument);RemoveLocal();
}
TEST_F(AxoneArborLocalRetentionCheck, TheSelectedReceiverCannotBeDeclaredAsRetained){
    PrepareLocal(2);feedback.retainedReceivers.push_back(attached.probeBindings);
    EXPECT_THROW(attached.controller->BeginLocalTraining("selected",feedback,configuration),std::invalid_argument);RemoveLocal();
}
TEST_F(AxoneArborLocalRetentionCheck, ChangedOtherThresholdStopsBeforeAnotherPresentation){
    PrepareLocal(2);attached.controller->BeginLocalTraining("changed_other",feedback,configuration);
    auto zone=arbor.receivers[1].receiver->GetComponentL<NPulseLTZoneCommon>("LTZone",true);ASSERT_TRUE(zone);zone->Threshold=2.;
    EXPECT_THROW(attached.controller->NextLocalPresentation(),std::invalid_argument);
    EXPECT_EQ(attached.controller->LocalTrainingReport()["actual_presentations"].toInt(),0);RemoveLocal();
}
TEST_F(AxoneArborLocalRetentionCheck, OtherReceiverMutationDuringAWindowRejectsTheMeasuredRun){
    PrepareLocal(2);attached.controller->BeginLocalTraining("changed_other_live",feedback,configuration);
    ASSERT_TRUE(attached.controller->NextLocalPresentation());Reset();attached.controller->BeginLocalPresentation();
    auto zone=arbor.receivers[1].receiver->GetComponentL<NPulseLTZoneCommon>("LTZone",true);ASSERT_TRUE(zone);zone->Threshold=2.;
    model->Calculate();environment->IncreaseModelTimeByStep();attached.controller->FinishLocalPresentation();
    EXPECT_EQ(attached.controller->LocalTrainingReport()["state"].toString(),QString("InvalidObservation"));RemoveLocal();
}

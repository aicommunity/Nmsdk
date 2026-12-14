namespace {
AxoneArborRecognitionRequest ArborRecognitionPlan(const AxoneArborBindings& b,AxoneArborReadoutRequest physical){
    AxoneArborRecognitionRequest result;result.physical=std::move(physical);auto& q=result.physical;q.maximumSamples=q.endTick+1;
    QJsonArray isi;for(double value:q.sourceIsi)isi.append(value);
    for(std::size_t i=0;i<b.receivers.size();++i){NativeRecognitionTrialRequest trial;
        trial.runId=q.runId+"/"+b.receivers[i].id;trial.trialId=q.trialId;trial.sampleId="one_common_source_packet";
        trial.label=i%2?"foil":"target";trial.patternHash=NmsdkTools::CanonicalModelDataSha256(isi).toStdString();
        trial.pattern.Assign(int(q.sourceIsi.size()),1,0.);for(std::size_t k=0;k<q.sourceIsi.size();++k)trial.pattern(int(k),0)=q.sourceIsi[k];
        trial.duration=double(q.endTick)/b.network->GetTimeStep();trial.maximumSamples=q.maximumSamples;
        trial.recordThresholdPotential=true;trial.somaLayout=RecognitionSomaLayout::FullPhysicalReceiver;
        result.recipients.push_back({b.receivers[i].id,std::move(trial)});
    }return result;
}
}
class AxoneArborRecognitionCaptureCheck:public AxoneArborReadoutCheck {
protected:
    AxoneArborRecognitionRequest Plan(const AxoneArborBindings& b,const std::string& id="native_window"){
        return ArborRecognitionPlan(b,JointRequest(b,id));
    }
    AxoneArborRecognitionResult Drain(AxoneArborRecognitionCapture& capture,unsigned endTick=600){
        for(unsigned tick=0;tick<=endTick;++tick){model->Calculate();const auto valid=capture.Observe();environment->IncreaseModelTimeByStep();if(!valid)break;}
        return capture.Finish();
    }
    void Scale(unsigned n){
        const auto b=Arbor(n);const auto plan=Plan(b);const auto identity=NmsdkTools::IdentifyModel(model.Get());
        const auto before=environment->GetTime().GetTime();AxoneArborRecognitionCapture capture;unsigned samples=0;
        capture.Queue(b,plan,[&](const AxoneArborSample& physical,const std::vector<NativeRecognitionTrialSample>& frames){
            EXPECT_EQ(physical.tick,samples++);EXPECT_EQ(frames.size(),n);
            for(std::size_t i=0;i<frames.size();++i){EXPECT_EQ(frames[i].stimulus,physical.source);EXPECT_EQ(frames[i].somaPotentials,physical.receivers[i].somas);}});
        EXPECT_EQ(environment->GetTime().GetTime(),before);EXPECT_EQ(NmsdkTools::IdentifyModel(model.Get()),identity);
        model->Reset();capture.Begin();EXPECT_EQ(environment->GetTime().GetTime(),before);
        const auto result=Drain(capture);ASSERT_TRUE(result.captureComplete);ASSERT_EQ(result.observations.size(),n);EXPECT_EQ(samples,601u);
        EXPECT_EQ(NmsdkTools::IdentifyModel(model.Get()),identity);QJsonArray observations;
        for(std::size_t i=0;i<n;++i){const auto& o=result.observations[i];EXPECT_NO_THROW(ValidateNativeRecognitionObservation(plan.recipients[i].trial,o));
            EXPECT_EQ(o.request.label,i%2?"foil":"target");ASSERT_EQ(o.stimulusTimes.size(),2u);EXPECT_EQ(o.samples.size(),601u);
            EXPECT_EQ(o.stimulusTimes,result.observations.front().stimulusTimes);EXPECT_EQ(o.modelBefore,o.modelAfter);
            observations.append(NativeRecognitionTrialJson(o));}
        Save("joint-native-observations.json",QJsonDocument(observations).toJson());
    }
};
TEST_F(AxoneArborRecognitionCaptureCheck, CapturesOneReceiverWithoutChangingPhysics){Scale(1);}
TEST_F(AxoneArborRecognitionCaptureCheck, CapturesTwoReceiversInOneWindowWithDifferentLabels){Scale(2);}
TEST_F(AxoneArborRecognitionCaptureCheck, CapturesFourReceiversFromOneOrdinaryPacket){Scale(4);}
TEST_F(AxoneArborRecognitionCaptureCheck, CapturesEightReceiversFromOneOrdinaryPacket){Scale(8);}
TEST_F(AxoneArborRecognitionCaptureCheck, CapturesSixteenReceiversFromOneOrdinaryPacket){Scale(16);}
TEST_F(AxoneArborRecognitionCaptureCheck, RecordsActualActiveReceiverHistoriesAndThresholdPotential){
    const auto b=Arbor(2);NmsdkTests::ApplyAxoneBankFeedbackControl(b.receivers[0].receiver);
    const auto plan=Plan(b);AxoneArborRecognitionCapture capture;bool ltActivity=false;
    capture.Queue(b,plan,[&](const AxoneArborSample&,const std::vector<NativeRecognitionTrialSample>& frames){ltActivity|=frames[0].ltOutput>.5;});
    model->Reset();capture.Begin();const auto result=Drain(capture);ASSERT_TRUE(result.captureComplete);
    EXPECT_TRUE(ltActivity);EXPECT_FALSE(result.observations[0].spikeTimes.empty());EXPECT_TRUE(result.observations[1].spikeTimes.empty());
    EXPECT_NO_THROW(ValidateNativeRecognitionObservation(plan.recipients[0].trial,result.observations[0]));
}
TEST_F(AxoneArborRecognitionCaptureCheck, RequiresAnExplicitWholeRootResetAfterQueue){
    const auto b=Arbor(2);AxoneArborRecognitionCapture capture;capture.Queue(b,Plan(b));
    const auto time=environment->GetTime().GetTime();EXPECT_THROW(capture.Begin(),std::invalid_argument);EXPECT_TRUE(capture.Queued());
    EXPECT_EQ(environment->GetTime().GetTime(),time);model->Reset();EXPECT_NO_THROW(capture.Begin());EXPECT_FALSE(capture.Finish("no_calculation").captureComplete);
}
TEST_F(AxoneArborRecognitionCaptureCheck, SourceAndTreeResetDoNotStandInForAWholeRootReset){
    const auto b=Arbor(2);AxoneArborRecognitionCapture capture;capture.Queue(b,Plan(b));dataset->Reset();tree->Reset();
    EXPECT_THROW(capture.Begin(),std::invalid_argument);EXPECT_FALSE(capture.Running());
}
TEST_F(AxoneArborRecognitionCaptureCheck, RejectsOmittedReorderedAndUnknownReceiversWithoutMutation){
    const auto b=Arbor(2);const auto identity=NmsdkTools::IdentifyModel(model.Get());AxoneArborRecognitionCapture capture;
    auto plan=Plan(b);plan.recipients.pop_back();EXPECT_THROW(capture.Queue(b,plan),std::invalid_argument);
    plan=Plan(b);std::swap(plan.recipients[0],plan.recipients[1]);EXPECT_THROW(capture.Queue(b,plan),std::invalid_argument);
    plan=Plan(b);plan.recipients[0].receiverId="foreign";EXPECT_THROW(capture.Queue(b,plan),std::invalid_argument);
    EXPECT_EQ(NmsdkTools::IdentifyModel(model.Get()),identity);EXPECT_FALSE(capture.Queued());
}
TEST_F(AxoneArborRecognitionCaptureCheck, RejectsDifferentPacketsForReceiversOfOneSource){
    const auto b=Arbor(2);auto plan=Plan(b);plan.recipients[1].trial.pattern(1,0)=.07;AxoneArborRecognitionCapture capture;
    EXPECT_THROW(capture.Queue(b,plan),std::invalid_argument);EXPECT_FALSE(capture.Queued());
}
TEST_F(AxoneArborRecognitionCaptureCheck, RejectsAReceiverSpecificSourceSampleOrRunIdentity){
    const auto b=Arbor(2);auto plan=Plan(b);plan.recipients[1].trial.sampleId="other_packet";AxoneArborRecognitionCapture capture;
    EXPECT_THROW(capture.Queue(b,plan),std::invalid_argument);plan=Plan(b);plan.recipients[1].trial.runId="other_run";
    EXPECT_THROW(capture.Queue(b,plan),std::invalid_argument);
}
TEST_F(AxoneArborRecognitionCaptureCheck, RequiresActualThresholdPotentialAndFullPhysicalSomas){
    const auto b=Arbor(2);auto plan=Plan(b);plan.recipients[1].trial.recordThresholdPotential=false;AxoneArborRecognitionCapture capture;
    EXPECT_THROW(capture.Queue(b,plan),std::invalid_argument);plan=Plan(b);plan.recipients[1].trial.somaLayout=RecognitionSomaLayout::LearnerTopology;
    EXPECT_THROW(capture.Queue(b,plan),std::invalid_argument);
}
TEST_F(AxoneArborRecognitionCaptureCheck, DoesNotCallAPreservedDynamicsWindowAnIndependentTrial){
    const auto b=Arbor(2);auto plan=Plan(b);plan.recipients[1].trial.resetPolicy=RecognitionResetPolicy::PreserveNeuronDynamics;
    AxoneArborRecognitionCapture capture;EXPECT_THROW(capture.Queue(b,plan),std::invalid_argument);
}
TEST_F(AxoneArborRecognitionCaptureCheck, RejectsInsufficientBaseScalarBudgetBeforeArming){
    const auto b=Arbor(2);auto plan=Plan(b);plan.maximumNativeScalars=1;AxoneArborRecognitionCapture capture;
    const auto time=environment->GetTime().GetTime();EXPECT_THROW(capture.Queue(b,plan),std::invalid_argument);EXPECT_EQ(environment->GetTime().GetTime(),time);
}
TEST_F(AxoneArborRecognitionCaptureCheck, NativeHistoryGrowthConsumesItsDeclaredScalarBudget){
    const auto b=Arbor(2);auto plan=Plan(b);plan.maximumNativeScalars=2*601*6;AxoneArborRecognitionCapture capture;
    capture.Queue(b,plan);model->Reset();capture.Begin();const auto result=Drain(capture);EXPECT_FALSE(result.captureComplete);
    EXPECT_LE(result.nativeScalars,plan.maximumNativeScalars);EXPECT_LT(result.physical.samples,601u);
}
TEST_F(AxoneArborRecognitionCaptureCheck, NativeEventBudgetCountsActualGeneratorAndReceiverHistories){
    const auto b=Arbor(2);auto plan=Plan(b);plan.maximumNativeEvents=1;AxoneArborRecognitionCapture capture;
    capture.Queue(b,plan);model->Reset();capture.Begin();const auto result=Drain(capture);EXPECT_FALSE(result.captureComplete);EXPECT_EQ(result.nativeEvents,1u);
}
TEST_F(AxoneArborRecognitionCaptureCheck, WrongActualSourceTicksCannotProduceValidObservations){
    const auto b=Arbor(2);auto plan=Plan(b);plan.physical.expectedSourceTicks[1]=181;AxoneArborRecognitionCapture capture;
    capture.Queue(b,plan);model->Reset();capture.Begin();const auto result=Drain(capture);EXPECT_FALSE(result.captureComplete);
    for(const auto& o:result.observations)EXPECT_FALSE(o.valid);
}
TEST_F(AxoneArborRecognitionCaptureCheck, AForeignReceiverChangeInvalidatesTheJointWindow){
    const auto b=Arbor(2);AxoneArborRecognitionCapture capture;capture.Queue(b,Plan(b));model->Reset();capture.Begin();
    auto zone=b.receivers[1].receiver->GetComponentL<NPulseLTZoneCommon>("LTZone",true);zone->Threshold=2.;
    model->Calculate();EXPECT_FALSE(capture.Observe());environment->IncreaseModelTimeByStep();EXPECT_FALSE(capture.Finish().captureComplete);
}
TEST_F(AxoneArborRecognitionCaptureCheck, AFailedRawSinkPreservesANegativePartialObservation){
    const auto b=Arbor(2);AxoneArborRecognitionCapture capture;capture.Queue(b,Plan(b),[](const AxoneArborSample&,
        const std::vector<NativeRecognitionTrialSample>&){throw std::runtime_error("declared_raw_sink_failure");});
    model->Reset();capture.Begin();const auto result=Drain(capture);EXPECT_FALSE(result.captureComplete);ASSERT_EQ(result.observations.size(),2u);
    for(const auto& o:result.observations){EXPECT_FALSE(o.valid);EXPECT_EQ(o.samples.size(),1u);}
}
TEST_F(AxoneArborRecognitionCaptureCheck, ClosingAPartialWindowDoesNotInventMissingSamples){
    const auto b=Arbor(2);AxoneArborRecognitionCapture capture;capture.Queue(b,Plan(b));model->Reset();capture.Begin();
    for(unsigned tick=0;tick<10;++tick){model->Calculate();ASSERT_TRUE(capture.Observe());environment->IncreaseModelTimeByStep();}
    const auto time=environment->GetTime().GetTime();const auto result=capture.Finish("external_interrupt");EXPECT_FALSE(result.captureComplete);
    EXPECT_EQ(environment->GetTime().GetTime(),time);for(const auto& o:result.observations)EXPECT_EQ(o.samples.size(),10u);
}
TEST_F(AxoneArborRecognitionCaptureCheck, AChangedSourceProfileBetweenQueueAndResetIsRejected){
    const auto b=Arbor(2);AxoneArborRecognitionCapture capture;capture.Queue(b,Plan(b));source->PulseLength=.002;model->Reset();
    EXPECT_THROW(capture.Begin(),std::invalid_argument);EXPECT_FALSE(capture.Running());
}
TEST_F(AxoneArborRecognitionCaptureCheck, FreshWindowsPreserveAnAdvancingAbsoluteClock){
    const auto b=Arbor(2);AxoneArborRecognitionCapture capture;capture.Queue(b,Plan(b,"first"));model->Reset();capture.Begin();
    const auto first=Drain(capture);ASSERT_TRUE(first.captureComplete);const auto time=environment->GetTime().GetTime();
    capture.Queue(b,Plan(b,"second"));model->Reset();capture.Begin();EXPECT_EQ(environment->GetTime().GetTime(),time);
    const auto second=Drain(capture);ASSERT_TRUE(second.captureComplete);EXPECT_GT(second.observations[0].begin,first.observations[0].end);
    EXPECT_EQ(second.observations[0].modelBefore,first.observations[0].modelBefore);
}
TEST_F(AxoneArborRecognitionCaptureCheck, ACompletedWindowIdentityCannotBeReused){
    const auto b=Arbor(2);const auto plan=Plan(b);AxoneArborRecognitionCapture capture;capture.Queue(b,plan);model->Reset();capture.Begin();
    ASSERT_TRUE(Drain(capture).captureComplete);EXPECT_THROW(capture.Queue(b,plan),std::invalid_argument);
}
TEST_F(AxoneArborRecognitionCaptureCheck, AReinitializedNativeZoneCannotReuseTheQueuedObservation){
    const auto b=Arbor(2);AxoneArborRecognitionCapture capture;capture.Queue(b,Plan(b));
    auto zone=b.receivers[1].receiver->GetComponentL<NPulseLTZoneCommon>("LTZone",true);
    zone->UnInit();zone->Init();model->Reset();EXPECT_THROW(capture.Begin(),std::invalid_argument);EXPECT_FALSE(capture.Running());
}
class AxoneArborRecognitionM4Check:public AxoneArborSharedM4Check {};
TEST_P(AxoneArborRecognitionM4Check, CapturesTheOriginalM4PacketForAllActualReceivers){
    auto physical=JointRequest(arbor,"historical_m4_native_capture");physical.sourceIsi.clear();physical.expectedSourceTicks.clear();physical.endTick=30000;
    const auto trial=condition["trials"].toArray()[0].toObject();for(const auto& value:trial["isi_s"].toArray())physical.sourceIsi.push_back(value.toDouble());
    for(const auto& value:trial["source_ticks"].toArray())physical.expectedSourceTicks.push_back(unsigned(value.toInt()));
    const auto plan=ArborRecognitionPlan(arbor,std::move(physical));AxoneArborRecognitionCapture capture;
    capture.Queue(arbor,plan);model->Reset();capture.Begin();
    for(unsigned tick=0;tick<=30000;++tick){model->Calculate();Need(capture.Observe(),"arbor_recognition_M4_observation");environment->IncreaseModelTimeByStep();}
    const auto result=capture.Finish();ASSERT_TRUE(result.captureComplete);ASSERT_EQ(result.observations.size(),2u);
    QJsonArray observations;for(std::size_t i=0;i<result.observations.size();++i){const auto& o=result.observations[i];
        EXPECT_NO_THROW(ValidateNativeRecognitionObservation(plan.recipients[i].trial,o));EXPECT_EQ(o.samples.size(),30001u);
        EXPECT_EQ(o.stimulusTimes.size(),4u);EXPECT_EQ(o.samples[0].somaPotentials.size(),4u);observations.append(NativeRecognitionTrialJson(o));}
    Save("joint-M4-native-observations.json",QJsonDocument(observations).toJson());
}
namespace {
std::vector<std::string> ArborRecognitionM4Ids(){std::vector<std::string> ids;
    for(unsigned span:{25,50,100,200,480})for(const auto* mode:{"ns","rs"})ids.push_back("span"+std::to_string(span)+"_"+mode+"_r2_relative");return ids;}
}
INSTANTIATE_TEST_SUITE_P(OriginalM4,AxoneArborRecognitionM4Check,::testing::ValuesIn(ArborRecognitionM4Ids()),
    [](const ::testing::TestParamInfo<std::string>& p){return p.param;});

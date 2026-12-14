// First-reference engineering observations; negative wave assignment is retained.
// Every condition changes only the receiver profile's FeedbackGain before Init.
template<int Numerator,int Denominator>
class AxoneFeedbackGainFixture:public AxoneManagedTrainingCheck {
protected:
    double ReceiverFeedbackGain()const override{return double(Numerator)/double(Denominator);}
    void CaptureFirstReference(){
        const double gain=ReceiverFeedbackGain();
        QJsonArray readback;
        for(const auto* path:{"Dendrite1_1","Dendrite2_1","Soma1","Soma2"}){
            auto membrane=receiver->GetComponentL<NPulseMembrane>(path,true);ASSERT_TRUE(membrane)<<path;
            ASSERT_DOUBLE_EQ(membrane->FeedbackGain.GetData(),gain)<<path;
            readback.append(QJsonObject{{"path",path},{"feedback_gain",membrane->FeedbackGain.GetData()}});
        }
        NmsdkTests::ApplyAxoneBankFeedbackControl(receiver);
        auto zone=receiver->GetComponentL<NPulseLTZoneCommon>("LTZone",true);ASSERT_TRUE(zone);
        ASSERT_DOUBLE_EQ(zone->Threshold.GetData(),.0035);
        auto first=tree->GetComponentL<NAxoneDelay>("First.Delay1",true);
        auto last=tree->GetComponentL<NAxoneDelay>("Last.Delay1",true);ASSERT_TRUE(first);ASSERT_TRUE(last);
        const double initialFirst=first->DelayTime.GetData(),initialLast=last->DelayTime.GetData();
        auto c=Configuration(4);NmsdkTests::ConfigureAxoneBankFeedbackTolerance(c);Start(c);
        const auto request=trainer->NextManagedPresentation();ASSERT_TRUE(request);
        ASSERT_EQ(request->purpose,"CapturingReferences");ASSERT_EQ(request->inputIndex,0u);
        const auto result=Trial(); // Full JSON identities/evidence and all601 CSV samples.
        EXPECT_TRUE(result.captureComplete);EXPECT_TRUE(result.packetPreserved);
        EXPECT_EQ(trainer->RequestedPresentations.GetData(),1);EXPECT_EQ(trainer->ActualPresentations.GetData(),1);
        EXPECT_TRUE(trainer->PrivateMutationReceipts().empty());EXPECT_FALSE(trainer->IsTrained());
        EXPECT_DOUBLE_EQ(first->DelayTime.GetData(),initialFirst);EXPECT_DOUBLE_EQ(last->DelayTime.GetData(),initialLast);
        for(const auto* path:{"Dendrite1_1","Dendrite2_1","Soma1","Soma2"})
            EXPECT_DOUBLE_EQ(receiver->GetComponentL<NPulseMembrane>(path,true)->FeedbackGain.GetData(),gain);
        Save("feasibility.json",QJsonDocument(QJsonObject{
            {"kind","axone_feedback_first_reference_feasibility"},{"schema_version",1},
            {"feedback_gain",gain},{"actual_membrane_readbacks",readback},
            {"potential_units","arbitrary_model_units"},{"receiver_threshold",zone->Threshold.GetData()},
            {"frequency_hz",2000},{"end_tick",600},{"source_M",2},
            {"source_isi_s",QJsonArray{.01,.08}},{"only_first_reference_requested",true},
            {"capture_complete",result.captureComplete},{"packet_preserved",result.packetPreserved},
            {"wave_assignment_valid",result.evidence.observation.valid},
            {"ordered_whole_burst_criterion_changed",false},{"full_training_executed",false},
            {"classification_evaluated",false},{"full_P8_accepted",false},
            {"actual_bank_write_required_in_this_probe",false},{"managed_report",trainer->ManagedTrainingReport()}
        }).toJson());
        trainer->CancelSession("declared_first_reference_only");
    }
};
using AxoneFeedbackGain0000Check=AxoneFeedbackGainFixture<0,1>;
using AxoneFeedbackGain0005Check=AxoneFeedbackGainFixture<1,200>;
using AxoneFeedbackGain0020Check=AxoneFeedbackGainFixture<1,50>;
using AxoneFeedbackGain0050Check=AxoneFeedbackGainFixture<1,20>;
using AxoneFeedbackGain0100Check=AxoneFeedbackGainFixture<1,10>;
using AxoneFeedbackGain0200Check=AxoneFeedbackGainFixture<1,5>;
using AxoneFeedbackGain0500Check=AxoneFeedbackGainFixture<1,2>;
TEST_F(AxoneFeedbackGain0000Check, Gain0FirstReference){CaptureFirstReference();}
TEST_F(AxoneFeedbackGain0005Check, Gain0p005FirstReference){CaptureFirstReference();}
TEST_F(AxoneFeedbackGain0020Check, Gain0p02FirstReference){CaptureFirstReference();}
TEST_F(AxoneFeedbackGain0050Check, Gain0p05FirstReference){CaptureFirstReference();}
TEST_F(AxoneFeedbackGain0100Check, Gain0p1FirstReference){CaptureFirstReference();}
TEST_F(AxoneFeedbackGain0200Check, Gain0p2FirstReference){CaptureFirstReference();}
TEST_F(AxoneFeedbackGain0500Check, Gain0p5FirstReference){CaptureFirstReference();}

#include <gtest/gtest.h>
#include "TimeLearner/FinalVerification.h"
#include "TimeLearner/ProbeEvidenceJson.h"
#include "TimeLearner/BoundedTraining.h"
#include <algorithm>
#include <cmath>

namespace {
using namespace NMSDK::TimeLearner;
VerificationProtocol Protocol(){
    VerificationProtocol p;p.schemaVersion=3;p.routing=ProbeRouting::AxoneFullBurst;
    p.revision="axone_measured_fixture_v1";p.sampleId="target";p.patternHash="two_source_events";p.originStimulusId="pulse0";
    p.inputs={{"path0","pulse0"},{"path1","pulse1"}};p.stimulusIds={"pulse0","pulse1"};p.maximumSampleGap=.00005;
    p.stimulusProfile=StimulusProfile{"NPulseGeneratorTransit",1.,.001,20000.,0.,false,false};
    p.waveAssignment=WaveAssignmentPolicy::OrderedWholeBurst;p.peakSelection=PeakSelectionPolicy::AssignedBurstWave;return p;
}
ProbeObservation Measure(const VerificationProtocol& p,const PreparedVerificationProbe& context,
                         const std::string& run,const std::string& trial,bool synchronized=false,bool missing=false){
    ProbeSpec s;s.schemaVersion=3;s.runId=run;s.trialId=trial;s.sampleId=p.sampleId;s.patternHash=p.patternHash;
    s.modelRevision=context.effectiveModelRevision;s.begin=0.;s.end=.02;s.maximumSampleGap=p.maximumSampleGap;s.maximumSamples=401;
    s.baseline={0.,0.};s.expectedStimulusIds=p.stimulusIds;s.stimulusProfile=p.stimulusProfile;
    s.waveAssignment=p.waveAssignment;s.peakSelection=p.peakSelection;
    s.windows={{"path0",0,0.,.02,"pulse0"},{"path1",1,0.,.02,"pulse1"}};
    ProbeRecorder recorder(s);
    for(int tick=0;tick<=400;++tick){
        const double time=tick*.00005;
        if(tick==20)recorder.RecordStimulus("pulse0",time);if(tick==80)recorder.RecordStimulus("pulse1",time);
        std::vector<double> values(2,0.);
        for(int channel=0;channel<2;++channel)for(int event=0;event<2;++event){
            if(missing && channel==0 && event==0)continue;
            const int center=(event?140:60)+(synchronized && channel==0?80:0);
            values[channel]+=(.010+.002*channel+.001*event)*std::max(0.,1.-std::abs(tick-center)/2.);
        }
        recorder.Observe(time,values,context.effectiveModelRevision);
    }
    return recorder.Close(.02,context.effectiveModelRevision,"window_closed");
}
CapturedReferences References(const VerificationProtocol& p){
    std::vector<ReferenceEvidence> values;
    for(std::size_t i=0;i<2;++i){PreparedVerificationProbe context{p.routing,p.inputs[i].id,p.revision,"initial","initial",0};
        values.push_back({context,Measure(p,context,"capture","reference"+std::to_string(i))});}
    return CapturedReferences::Capture(p,values);
}
TEST(AxoneMeasuredVerification, UsesSharedAssignedPeaksReferencesAndFreshVerification){
    const auto p=Protocol();const auto refs=References(p);
    EXPECT_DOUBLE_EQ(refs.Inputs()[0].rawPotential,.010);EXPECT_DOUBLE_EQ(refs.Inputs()[1].rawPotential,.013);
    VerificationConfig config;config.runId="fresh_verification";config.currentModelRevision="edited";config.modelEpoch=1;
    config.maximumProbes=2;config.tolerances={1e-5,0.,.0001};FinalVerificationSession verification(refs,config);
    while(const auto request=verification.NextRequest()){
        const auto& r=*request;PreparedVerificationProbe context{r.routing,r.inputId,r.protocolRevision,r.baseModelRevision,r.baseModelRevision,r.epoch};
        verification.Arm(context);verification.Consume(Measure(p,context,r.runId,r.trialId,true),r.baseModelRevision);
    }
    ASSERT_TRUE(verification.Certificate());EXPECT_TRUE(verification.Certificate()->Exact());
    EXPECT_EQ(verification.Certificate()->Protocol().routing,ProbeRouting::AxoneFullBurst);
}
TEST(AxoneMeasuredVerification, ProtocolCodecPreservesFamilyAndRejectsDendriticRelabelling){
    const auto p=Protocol();const auto encoded=EncodeVerificationProtocol(p);
    EXPECT_EQ(encoded["routing"].toString(),QString("axone_full_burst"));EXPECT_EQ(DecodeVerificationProtocol(encoded),p);
    PreparedVerificationProbe context{p.routing,"path0",p.revision,"initial","initial",0};
    const auto observation=Measure(p,context,"capture","family_probe");ASSERT_TRUE(observation.valid);
    auto classic=p;classic.routing=ProbeRouting::ClassicBurst;
    EXPECT_THROW(ValidateProbeMeasurement(classic,0,context,observation),std::invalid_argument);
    auto solo=p;solo.routing=ProbeRouting::BranchSoloBurst;
    EXPECT_THROW(ValidateProbeMeasurement(solo,0,context,observation),std::invalid_argument);
}
TEST(AxoneMeasuredVerification, MissingAssignedWaveCannotBecomeGlobalMaximumReference){
    const auto p=Protocol();PreparedVerificationProbe context{p.routing,"path0",p.revision,"initial","initial",0};
    const auto complete=Measure(p,context,"capture","complete");ASSERT_TRUE(complete.valid);
    ASSERT_EQ(complete.peaks.size(),2u);EXPECT_DOUBLE_EQ(*complete.peaks[0].rawPotential,.010);
    EXPECT_NE(*complete.peaks[0].rawPotential,complete.burstAssignments[0].waves.back().rawPotential);
    const auto missing=Measure(p,context,"capture","missing",false,true);EXPECT_FALSE(missing.valid);
    EXPECT_THROW(ValidateProbeMeasurement(p,0,context,missing),std::invalid_argument);
    PreparedVerificationProbe other{p.routing,"path1",p.revision,"initial","initial",0};
    const auto second=Measure(p,other,"capture","other_reference");
    EXPECT_THROW(CapturedReferences::Capture(p,{{context,missing},{other,second}}),std::invalid_argument);
    auto wrong=complete;wrong.peaks[0].rawPotential=wrong.burstAssignments[0].waves.back().rawPotential;
    EXPECT_THROW(ValidateProbeMeasurement(p,0,context,wrong),std::invalid_argument);
}
TEST(AxoneMeasuredVerification, RequiresExplicitOrderedFullBurstSchema){
    auto p=Protocol();p.schemaVersion=2;p.waveAssignment=WaveAssignmentPolicy::WindowOnly;
    EXPECT_THROW(ValidateVerificationProtocol(p),std::invalid_argument);
    p=Protocol();p.peakSelection=PeakSelectionPolicy::IsolatedWindow;
    EXPECT_THROW(ValidateVerificationProtocol(p),std::invalid_argument);
}
TEST(AxoneMeasuredVerification, LegacyOwnerBoundAdaptersRejectAxonalRoutingBeforeTakingControl){
    NativeProbeExecutor executor;NativeProbeRequest request;request.routing=ProbeRouting::AxoneFullBurst;
    request.specification.runId="run";request.specification.trialId="trial";
    EXPECT_THROW(executor.Queue(request),std::invalid_argument);
    EXPECT_EQ(executor.Status(),NativeProbeStatus::Idle);EXPECT_FALSE(executor.OwnsControl());
    EXPECT_EQ(executor.ControlGeneration(),0u);EXPECT_FALSE(executor.Result());
    request.routing=ProbeRouting::ClassicBurst;EXPECT_NO_THROW(executor.Queue(request));
    EXPECT_EQ(executor.Status(),NativeProbeStatus::Queued);EXPECT_EQ(executor.ControlGeneration(),1u);
    executor.Cancel("fixture_closed");
    BoundedTrainingConfig config;
    EXPECT_THROW(ValidateNativeInputTraversalConfiguration(config,ProbeRouting::AxoneFullBurst),std::invalid_argument);
    EXPECT_NO_THROW(ValidateNativeInputTraversalConfiguration(config,ProbeRouting::ClassicBurst));
    EXPECT_NO_THROW(ValidateNativeInputTraversalConfiguration(config,ProbeRouting::BranchSoloBurst));
}
}

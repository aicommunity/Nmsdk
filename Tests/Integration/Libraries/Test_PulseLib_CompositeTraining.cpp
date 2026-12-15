#include <gtest/gtest.h>
#include "NNeuronTimeLearner.h"
#include "NNeuronTimeLearnerBranch.h"
#include "NPulseSynapse.h"
#include "NPulseChannel.h"
#include "TimeLearner/NativeCompositeTrainingAttempt.h"
#include "TimeLearner/NativeLearnerLifecycle.h"
#include "TimeLearner/CompositeTrainingDeclarations.h"
#include "TimeLearner/ConfiguredNativeTraining.h"
#include "TimeLearner/MatchedOmissionEvidenceJson.h"
#include "TimeLearner/NativeCompositeTrainingEvidence.h"
#include "TimeLearner/ModelArchive.h"
#include "TimeLearner/CompositePortableTrainingProof.h"
#include "TimeLearner/CandidateWindowPortableTrainingProof.h"
#include "TimeLearner/CandidateWindowTrainingDeclarations.h"
#include "TimeLearner/NativeCandidateWindowBindings.h"
#include "TimeLearner/CandidateWindowProposalReplay.h"
#include "TimeLearner/CandidateWindowMeasurementEvidence.h"
#include "TimeLearner/CandidateWindowPortableReferences.h"
#include "TimeLearner/NativeLearnedState.h"
#include "TimeLearner/NativeCompositeLearnedState.h"
#include "TimeLearner/NativeTrainingBindings.h"
#include "TimeLearner/NativeMeasuredTrainingBoundary.h"
#include "TimeLearner/CandidateWindowRecoveryLedger.h"
#include "TimeLearner/NativeRecognitionState.h"
#include "TimeLearner/NativeRecognitionObservationValidation.h"
#include "../../../App/NeuroModelerConsole/TimeLearnerCompositeArtifacts.h"
#include "../../../App/NeuroModelerConsole/TimeLearnerProbeEvidenceWriter.h"
#include <QTemporaryDir>
#include "TimeLearner/StorageProfiles.h"
#include "TimeLearner/ProbeEvidenceJson.h"
#include "../Support/ConsoleLikeInit.h"
#include "../Support/PhysicalArchiveComparison.h"
#include "../Support/TerminalPhysicalDataTransfer.h"
#include <QJsonArray>
#include <QJsonDocument>
#include <QDir>
#include <QCryptographicHash>
#include <QFile>
#include <QFileInfo>
#include <QFileInfo>
#include <QSaveFile>
#include <cstdlib>
#include <algorithm>
#include <chrono>
#include <cmath>
#include <functional>
#include <limits>
#include <map>
#include <optional>
#include <set>
#include <stdexcept>
#include <type_traits>
#include <thread>
#include <tuple>
#if defined(__linux__)
#include <sys/resource.h>
#endif

namespace {
using namespace RDK;using namespace NMSDK;using namespace NMSDK::TimeLearner;
static_assert(!std::is_default_constructible_v<PreparedCompositeMeasurement>);
static_assert(!std::is_default_constructible_v<ValidatedCompositeMeasurement>);
static_assert(!std::is_aggregate_v<PreparedCompositeMeasurement>);
static_assert(!std::is_aggregate_v<ValidatedCompositeMeasurement>);
static_assert(!std::is_default_constructible_v<RejectedCompositeMeasurement>);
static_assert(!std::is_aggregate_v<RejectedCompositeMeasurement>);
static_assert(!std::is_constructible_v<RejectedCompositeMeasurement,PreparedCompositeMeasurement,
    std::shared_ptr<const CandidateWindowReferenceSet>,DeclaredWindowBasinValidity,std::string,std::function<void()>>);
static_assert(!std::is_default_constructible_v<DecodedNativeCompositeArchive>);
static_assert(!std::is_aggregate_v<DecodedNativeCompositeArchive>);
static_assert(!std::is_default_constructible_v<CompositePortableTrainingProof>);
static_assert(!std::is_aggregate_v<CompositePortableTrainingProof>);
static_assert(!std::is_default_constructible_v<CandidateWindowPortableTrainingProof>);
static_assert(!std::is_aggregate_v<CandidateWindowPortableTrainingProof>);
void Require(bool value,const char* reason){if(!value)throw std::runtime_error(reason);}
double Wall(){return std::chrono::duration<double>(std::chrono::steady_clock::now().time_since_epoch()).count();}
class CompositeTrainingFlag : public UNet {
public:
    UProperty<bool,CompositeTrainingFlag,ptOutput | ptPubState> Value;
    CompositeTrainingFlag():Value("Value",this){}
    CompositeTrainingFlag* New(void) override{return new CompositeTrainingFlag;}
};
template<class Owner> class NativeCompositeFixture {
public:
    static constexpr bool branch=std::is_same_v<Owner,NNeuronTimeLearnerBranch>;
    UEPtr<UStorage> storage;UEPtr<UEnvironment> environment;UEPtr<UNet> model;UEPtr<Owner> owner;
    NativeModelSpec modelSpec;
    UEPtr<CompositeTrainingFlag> flag;
    VerificationProtocol protocol;NativeProbeRequest prototype;
    std::unique_ptr<NativeCompositeTrainingAttempt> attempt;
    std::vector<ValidatedCompositeMeasurement> referenceMeasurements;
    std::map<std::string,ValidatedProbeMeasurement> observedScalars;
    std::vector<double> groupBegins;
    unsigned frequency;std::size_t rawSamples=0,preparations=0,serviceAttemptAtConstruction=0;
    NativeCompositeFixture(unsigned hz=2000,bool merged=false,std::size_t groupBudget=64,bool bindC0=false,bool n0=false,bool connectedNeed=false,std::size_t dimension=2,double wallBudget=0.,bool distinctAttachments=false,double probeDuration=0.,int maximumCableLength=8,int initialFirstInputSynapses=1,const NativeModelSpec* mainSpec=nullptr,double mainCapacity=0.):frequency(hz) {
        const auto& core=NmsdkTests::InitEngineForPulseLibTests();storage=core.storage;environment=core.environment;
        environment->DestroyModel();environment->SetUseIndTimeStepFlag(false);environment->GetTime().SetTime(0);
        Require(environment->CreateModel("NModel"),"composite_fixture_model");model=dynamic_pointer_cast<UNet>(environment->GetModel());
        Require(bool(model),"composite_fixture_root");model->SetGlobalTimeStep(hz);
        const auto* test=::testing::UnitTest::GetInstance()->current_test_info();
        StorageProfileSpec profile;profile.name=std::string(test->test_suite_name())+"_"+test->name();
        profile.frequencyHz=hz;profile.neuronBaseClass="NSPNeuronGen";profile.initialThreshold=1.;
        if(mainSpec){
            for(auto& ch:profile.name)if(!((ch>='a' && ch<='z') || (ch>='A' && ch<='Z') || (ch>='0' && ch<='9') || ch=='_'))ch='_';
            Require(mainCapacity==1e-9 || mainCapacity==25e-12,"main_dendritic_capacity");
            profile.body.feedbackGain=2.;profile.body.excChannel.capacity=mainCapacity;profile.body.inhChannel.capacity=mainCapacity;
        }
        const auto registered=RegisterStorageProfile(core.storage,environment,profile);
        owner=dynamic_pointer_cast<Owner>(core.storage->TakeObject(branch?"NNeuronTimeLearnerBranch":"NNeuronTimeLearner"));
        Require(bool(owner),"composite_fixture_owner");owner->Name="Learner";owner->SetGlobalTimeStep(hz);
        owner->ControllerVersion=1;owner->CalculateMode=1;owner->StructureBuildMode=1;
        owner->EnablePostTrainTuning=false;owner->AutoCalibrateFixedLTZThreshold=false;owner->IsNeedToTrain=false;
        UEPtr<UContainer> component=owner;Require(model->AddComponent(component)!=ForbiddenId,"composite_fixture_attach");
        NativeModelSpec s;s.branch=branch;s.frequencyHz=hz;s.neuronClass=registered.neuronClass;
        s.normalization=n0?Normalization::SynapseCount:Normalization::TipResistance;
        s.editPolicy.normalization=s.normalization;s.editPolicy.maximumCableLength=maximumCableLength;
        for(std::size_t i=0;i<dimension;++i){s.inputs.push_back({distinctAttachments?int(dimension-i):(i+1==dimension?1:2),i?1:initialFirstInputSynapses,{}});s.initialIsi.push_back(i?((merged && i==1)?.001:.08):.01);}
        if(mainSpec){s=*mainSpec;s.neuronClass=registered.neuronClass;
            Require(s.branch==branch && s.frequencyHz==hz && s.inputs.size()==dimension,"main_dendritic_fixture_spec");}
        modelSpec=s;
        const auto built=owner->ConstructNativeModel(s);Require(built.status==NativeModelBuildStatus::Constructed,built.reason.c_str());
        model->Init();model->Reset();
        // Storage may reuse a learner instance. The service's monotonic session
        // identity survives Reset/InvalidateTarget; count this case's starts
        // relative to that identity, without resetting production authority.
        serviceAttemptAtConstruction=owner->NativeTrainingController().SessionAttempt();
        owner->IsNeedToTrain=true;
        if(connectedNeed) {
            flag=UEPtr<CompositeTrainingFlag>(new CompositeTrainingFlag);flag->SetStorage(storage);flag->SetEnvironment(environment);flag->Default();
            flag->Name="TrainingFlag";flag->Activity=true;flag->SetGlobalTimeStep(hz);UEPtr<UContainer> node=flag;
            Require(model->AddComponent(node)!=ForbiddenId,"composite_fixture_flag_attach");flag->Init();flag->Value=true;
            Require(owner->IsNeedToTrain.SetPointer(0,&flag->Value),"composite_fixture_flag_connection");
            Require(owner->IsNeedToTrain.GetData(),"composite_fixture_connected_request");
        }
        if(bindC0)owner->BindNativeTrainingCapacitance(.2);
        const auto generator=owner->template GetComponentL<NPulseGeneratorTransit>("DatasetMatrix.Generator1",true);
        Require(bool(generator),"composite_fixture_source");QJsonArray pattern;for(double gap:s.initialIsi)pattern.append(gap);
        protocol.schemaVersion=4;protocol.routing=branch?ProbeRouting::BranchSoloBurst:ProbeRouting::ClassicBurst;
        protocol.revision="native-declared-basin-train-fixture-v1";protocol.sampleId="sample0";
        protocol.patternHash=NmsdkTools::CanonicalModelDataSha256(pattern).toStdString();protocol.originStimulusId="pulse0";
        for(std::size_t i=0;i<dimension;++i){const auto pulse="pulse"+std::to_string(i);protocol.inputs.push_back({"input"+std::to_string(i),pulse});protocol.stimulusIds.push_back(pulse);}
        protocol.maximumSampleGap=1./hz;protocol.stimulusProfile=StimulusProfile{generator->GetCompClassName(),
            generator->Amplitude.GetData(),generator->PulseLength.GetData(),double(generator->GetTimeStep()),
            generator->FrequencyDeviation.GetData(),generator->UseTransitSignal.GetData(),generator->UsePatternOutput.GetData()};
        double onset=0.;CompositeMeasurementContract contract;for(double isi:s.initialIsi){onset+=isi;contract.inputWindows.push_back({onset-.001,onset+.06});}
        if(dimension==2)contract.inputWindows.front()={.009,.07}; // Preserve the frozen two-input fixture bit-for-bit.
        const double duration=probeDuration>0.?probeDuration:onset+.08;
        if(distinctAttachments)for(auto& w:contract.inputWindows)w.endOffset=std::min(w.beginOffset+.121,duration);
        auto& context=contract.contextPolicy;context.timeComparisonTolerance=1e-10;context.baselineAbsolute=1e-12;
        context.repeatabilityAbsolute=1e-10;context.influenceAbsolute=1e-6;
        context.maximumSamples=std::size_t((duration+.1)*hz);context.maximumTotalSamples=context.maximumSamples*(dimension+2);context.maximumNativeProbes=dimension+2;
        contract.geometryPolicy.maximumInputs=dimension;contract.geometryPolicy.maximumSamples=context.maximumSamples;
        contract.geometryPolicy.maximumTotalSamples=context.maximumTotalSamples;contract.geometryPolicy.repeatabilityAbsolute=1e-10;
        protocol.compositeMeasurement=contract;
        auto& p=prototype.specification;p.schemaVersion=3;p.sampleId=protocol.sampleId;p.patternHash=protocol.patternHash;
        p.end=duration;p.maximumSampleGap=protocol.maximumSampleGap;p.minimumAmplitude=protocol.minimumAmplitude;
        p.maximumSamples=context.maximumSamples;p.stimulusProfile=protocol.stimulusProfile;p.expectedStimulusIds=protocol.stimulusIds;
        prototype.expectedInputIsi=s.initialIsi;
        prototype.onPrepared=[this](const auto&,const auto&){++preparations;};
        prototype.onSample=[this](const auto&){++rawSamples;};
        // Explicit real-clock budgets; high-frequency native/replay work is
        // intentionally not measured with a zero or synthetic wall clock.
        CompositeAttemptLimits limits{groupBudget,(dimension+2)*groupBudget,context.maximumTotalSamples*groupBudget,120.,wallBudget>0.?wallBudget:(hz==20000?7200.:1800.)};
        attempt=std::make_unique<NativeCompositeTrainingAttempt>(*owner,protocol,limits,Time(),Wall());
    }
    ~NativeCompositeFixture(){attempt.reset();if(model)model->BreakLinks();environment->DestroyModel();}
    double Time() const{return environment->GetTime().GetDoubleTime();}
    std::string Revision() const {
        const auto n=owner->template GetComponentL<NPulseNeuron>("Neuron",true);
        const auto g=owner->template GetComponentL<NPulseGeneratorTransit>("DatasetMatrix.Generator1",true);
        const auto id=NmsdkTools::IdentifyModel(n.Get(),{{&g->Output,"burst"}});Require(id["valid"].toBool(),"composite_fixture_identity");
        return id["sha256"].toString().toStdString();
    }
    VerificationRequest Request(std::size_t input,const std::string& run,const std::string& trial,std::size_t epoch=0) const {
        return {run,trial,protocol.inputs.at(input).id,protocol.sampleId,protocol.patternHash,protocol.revision,Revision(),protocol.routing,epoch,input};
    }
    void Run(const VerificationRequest& request,CompositeMeasurementPurpose purpose,
        std::function<void(const PreparedCompositeMeasurement&)> prepared={},std::function<void()> tick={},double groupLimit=2.,double groupWall=0.) {
        attempt->StartMeasurement(request,purpose,prototype,groupLimit,groupWall>0.?groupWall:(frequency==20000?1200.:300.),Time(),Wall(),std::move(prepared));
        const auto logger=environment->GetLogger();
        const auto previousMask=logger?logger->GetDebugSysEventsMask():0u;
        {
            // ConsoleLikeInit enables every debug event. Formatting every
            // component property on every tick dominates long-cable probes
            // even when the debug sink discards the messages. Retain errors,
            // all other diagnostic bits and the actual observation callbacks.
            struct RestoreMask {
                decltype(logger) instance;unsigned int mask;
                ~RestoreMask(){if(instance)instance->SetDebugSysEventsMask(mask);}
            } restore{logger,previousMask};
            if(logger)logger->SetDebugSysEventsMask(previousMask & ~unsigned(RDK_SYS_DEBUG_PROPERTIES));
            std::size_t ticks=0;while(attempt->Running() && ticks++<std::size_t(groupLimit*frequency)) {
                attempt->BeforeTick(Time(),Wall());if(!attempt->Running())break;
                model->Calculate();attempt->AfterTick(Time(),Wall());environment->IncreaseModelTimeByStep();if(tick)tick();
            }
        }
        if(logger)EXPECT_EQ(logger->GetDebugSysEventsMask(),previousMask);
        Require(!attempt->Running(),"composite_fixture_tick_budget");
        if(attempt->Measurement()) {
            const auto& full=attempt->Group()->witness.fullBefore.observation;
            const auto& peak=*attempt->Selection()->geometry->measuredMaximum;
            const auto origin=std::find_if(full.events.begin(),full.events.end(),[&](const auto& e){return e.id==protocol.originStimulusId;});
            Require(origin!=full.events.end(),"composite_fixture_actual_origin_missing");
            const auto channel=branch?0u:request.inputIndex;
            EXPECT_DOUBLE_EQ(peak.rawPotential,full.channels.at(channel).samples.at(peak.firstSample).rawPotential);
            observedScalars.emplace(request.trialId,ValidatedProbeMeasurement{peak.rawPotential,peak.time-origin->time,peak.plateauEnd-origin->time});
            groupBegins.push_back(full.begin);
        }
    }
    CapturedReferences Capture() {
        referenceMeasurements.clear();
        for(std::size_t i=0;i<2;++i) {
            Run(Request(i,"capture","capture/"+std::to_string(i)),CompositeMeasurementPurpose::Reference);
            Require(bool(attempt->Measurement()),attempt->RejectionReason().c_str());referenceMeasurements.push_back(*attempt->Measurement());
        }
        return CapturedReferences::CaptureComposite(protocol,referenceMeasurements);
    }
};
template<class Owner> void SearchAndFinal(unsigned hz,bool boundC0=false,bool n0=false) {
    NativeCompositeFixture<Owner> f(hz,false,64,boundC0,n0);const auto refs=f.Capture();
    EXPECT_EQ(f.owner->OwnedNativeCapacitanceState().isEmpty(),!boundC0); // Off requires no artificial C0.
    BoundedTrainingConfig cfg;cfg.runId="search";cfg.initialModelRevision=f.Revision();cfg.maximumProbes=32;
    cfg.maximumEdits=8;cfg.maximumCandidatesPerInput=2;cfg.normalization=n0?Normalization::SynapseCount:Normalization::TipResistance;
    cfg.n0CandidateRepeats=n0?2:1;cfg.tolerances.sync=.2;
    const auto parameters=f.owner->ReadNativeParameters();for(const auto& p:parameters)
        cfg.bounds.push_back({p.length,p.length,p.synapses,p.synapses,p.resistance,p.resistance});
    BoundedTrainingSession search(refs,cfg,parameters,false,f.owner->ReadNativeTrainingCapacitance());std::size_t logical=0;
    while(const auto action=search.NextAction()) {
        ASSERT_EQ(action->kind,TrainingActionKind::Probe);ASSERT_LT(++logical,32u);
        const auto request=f.Request(action->inputIndex,action->runId,action->trialId,action->modelEpoch);
        std::size_t armed=0;f.Run(request,action->finalVerification?CompositeMeasurementPurpose::Final:CompositeMeasurementPurpose::Search,
            [&](const auto& prepared){++armed;search.ArmComposite(action->serial,prepared);});
        ASSERT_EQ(armed,1u);ASSERT_TRUE(f.attempt->Measurement())<<f.attempt->RejectionReason();
        search.ConsumeComposite(*f.attempt->Measurement(),f.Revision());
    }
    ASSERT_EQ(search.Status(),TrainingStatus::Exact)<<search.Reason();ASSERT_TRUE(search.Certificate());
    const auto& certificate=*search.Certificate();EXPECT_TRUE(certificate.Exact());EXPECT_EQ(certificate.SchemaVersion(),2u);
    ASSERT_EQ(certificate.CompositeProofIds().size(),2u);EXPECT_NE(certificate.CompositeProofIds()[0],certificate.CompositeProofIds()[1]);
    EXPECT_TRUE(certificate.Matches(f.Revision(),refs,cfg.tolerances,ModelStateKind::LearnedSolo,search.ModelEpoch()));
    EXPECT_FALSE(certificate.Matches(f.Revision(),refs,cfg.tolerances,ModelStateKind::Recognition,search.ModelEpoch()));
    EXPECT_EQ(search.IssuedProbes(),logical);EXPECT_EQ(f.preparations,(logical+2)*4);
    EXPECT_EQ(f.attempt->IssuedNativeProbes(),(logical+2)*4);EXPECT_EQ(f.attempt->RetainedSamples(),f.rawSamples);
    if(n0){ASSERT_EQ(search.CandidateRepeats().size(),1u);EXPECT_EQ(search.CandidateRepeats()[0].trialIds.size(),2u);EXPECT_TRUE(search.CandidateRepeats()[0].complete);}
    const auto encodedCertificate=EncodeTrainingCertificate(certificate);EXPECT_EQ(encodedCertificate["schema_version"].toInt(),2);
    EXPECT_EQ(encodedCertificate["method_id"],QJsonValue(DeclaredWindowBasinResult::MethodId()));
    auto unsignedCertificate=encodedCertificate;unsignedCertificate.remove("semantic_certificate_id");
    EXPECT_EQ(encodedCertificate["semantic_certificate_id"],QJsonValue(NmsdkTools::CanonicalModelDataSha256(unsignedCertificate)));
    ASSERT_GT(f.groupBegins.at(1)-f.groupBegins.at(0),cfg.tolerances.sync);
    const auto& anchor=f.observedScalars.at(certificate.Residuals().back().trialId);
    for(std::size_t i=0;i<2;++i) {
        const auto& residual=certificate.Residuals()[i];const auto& actual=f.observedScalars.at(residual.trialId);
        EXPECT_DOUBLE_EQ(residual.targetRawPotential,refs.Inputs()[i].rawPotential);
        EXPECT_DOUBLE_EQ(refs.Inputs()[i].rawPotential,f.observedScalars.at(refs.Inputs()[i].trialId).rawPotential);
        EXPECT_DOUBLE_EQ(residual.measuredRawPotential,actual.rawPotential);
        EXPECT_DOUBLE_EQ(residual.timingResidualLow,i+1==2?0.:actual.arrival-anchor.plateauEnd);
        EXPECT_DOUBLE_EQ(residual.timingResidualHigh,i+1==2?0.:actual.plateauEnd-anchor.arrival);
    }
}
template<class Owner> void WrongPurpose() {
    NativeCompositeFixture<Owner> f;const auto refs=f.Capture();VerificationConfig cfg{"final",f.Revision(),4,0,0};
    FinalVerificationSession final(refs,cfg);const auto request=final.NextRequest();ASSERT_TRUE(request);
    f.Run(*request,CompositeMeasurementPurpose::Reference,[&](const auto& p){final.ArmComposite(p);});
    EXPECT_EQ(final.Status(),VerificationStatus::InvalidObservation);EXPECT_FALSE(final.Certificate());EXPECT_EQ(final.AcceptedInputs(),0u);
}
template<class Owner> void StoppedGroup() {
    NativeCompositeFixture<Owner> f;bool stopped=false;
    f.Run(f.Request(0,"stop","stop/0"),CompositeMeasurementPurpose::Reference,{},[&](){
        if(!stopped && f.attempt->IssuedNativeProbes()>=2){stopped=true;f.attempt->Cancel("external_stop_test");}
    });
    EXPECT_TRUE(stopped);EXPECT_FALSE(f.attempt->Measurement());EXPECT_FALSE(f.attempt->RejectionReason().empty());
    EXPECT_GT(f.rawSamples,0u);EXPECT_EQ(f.attempt->RetainedSamples(),f.rawSamples);
}
template<class Owner> void ChangedPhysicalGraph(bool cachedRevision=false) {
    NativeCompositeFixture<Owner> f;const auto refs=f.Capture();VerificationConfig cfg{"final",f.Revision(),4,0,0};
    FinalVerificationSession final(refs,cfg);const auto request=final.NextRequest();ASSERT_TRUE(request);
    f.Run(*request,CompositeMeasurementPurpose::Final,[&](const auto& p){final.ArmComposite(p);});
    ASSERT_TRUE(f.attempt->Measurement());const auto proof=*f.attempt->Measurement();
    auto requested=f.owner->ReadNativeParameters();requested[0].resistance*=1.01;
    const auto changed=f.owner->ApplyNativeParameters(requested);ASSERT_EQ(changed.status,NativeEditStatus::Applied)<<changed.reason;
    ASSERT_NE(f.Revision(),request->baseModelRevision);final.ConsumeComposite(proof,cachedRevision?request->baseModelRevision:f.Revision());
    EXPECT_EQ(final.AcceptedInputs(),0u);EXPECT_FALSE(final.Certificate());EXPECT_EQ(final.ModelEpoch(),cachedRevision?0u:1u);
    if(cachedRevision)EXPECT_EQ(final.Status(),VerificationStatus::InvalidObservation);
}
template<class Owner> void ExpiredLiveProof() {
    NativeCompositeFixture<Owner> f;const auto refs=f.Capture();FinalVerificationSession final(refs,{"final",f.Revision(),4,0,0});
    const auto request=final.NextRequest();ASSERT_TRUE(request);
    f.Run(*request,CompositeMeasurementPurpose::Final,[&](const auto& p){final.ArmComposite(p);});
    ASSERT_TRUE(f.attempt->Measurement());const auto proof=*f.attempt->Measurement();f.attempt->Cancel("end_attempt");
    final.ConsumeComposite(proof,f.Revision());EXPECT_EQ(final.Status(),VerificationStatus::InvalidObservation);
    EXPECT_EQ(final.AcceptedInputs(),0u);EXPECT_FALSE(final.Certificate());
}
template<class Owner> void MergedVertex() {
    NativeCompositeFixture<Owner> f(2000,true);f.Run(f.Request(0,"merged","merged/0"),CompositeMeasurementPurpose::Reference);
    EXPECT_FALSE(f.attempt->Measurement());EXPECT_FALSE(f.attempt->RejectionReason().empty());
    ASSERT_TRUE(f.attempt->Group());EXPECT_EQ(f.attempt->Group()->reason,"omission_group_closed");
}
template<class Owner> void RawAdmission() {
    NativeCompositeFixture<Owner> f;const auto refs=f.Capture();FinalVerificationSession final(refs,{"final",f.Revision(),4,0,0});
    ASSERT_TRUE(final.NextRequest());PreparedVerificationProbe raw;
    EXPECT_THROW(final.Arm(raw),std::invalid_argument);EXPECT_EQ(final.IssuedProbes(),0u);
    EXPECT_THROW(final.Consume(ProbeObservation{},f.Revision()),std::invalid_argument);EXPECT_FALSE(final.Certificate());
    EXPECT_THROW(CapturedReferences::Capture(f.protocol,{}),std::invalid_argument);
    // Protocol4 now has an explicit portable declaration codec. Encoding it
    // grants neither raw admission nor a live composite measurement lease.
    const auto declaration=EncodeVerificationProtocol(f.protocol);EXPECT_EQ(declaration["schema_version"],QJsonValue(4));
    EXPECT_EQ(DecodeVerificationProtocol(declaration),f.protocol);
    auto stripped=declaration;stripped.remove("composite_measurement");EXPECT_THROW(DecodeVerificationProtocol(stripped),std::invalid_argument);
    auto mislabeled=declaration;mislabeled["schema_version"]=3;EXPECT_THROW(DecodeVerificationProtocol(mislabeled),std::invalid_argument);
    EXPECT_EQ(final.IssuedProbes(),0u);EXPECT_EQ(final.AcceptedInputs(),0u);EXPECT_FALSE(final.Certificate());
}
template<class Owner> void ReplayedGroup() {
    NativeCompositeFixture<Owner> f;const auto refs=f.Capture();FinalVerificationSession final(refs,{"final",f.Revision(),4,0,0});
    const auto request=final.NextRequest();ASSERT_TRUE(request);
    f.Run(*request,CompositeMeasurementPurpose::Final,[&](const auto& p){final.ArmComposite(p);});
    ASSERT_TRUE(f.attempt->Measurement());const auto proof=*f.attempt->Measurement();final.ConsumeComposite(proof,f.Revision());
    ASSERT_EQ(final.AcceptedInputs(),1u);ASSERT_TRUE(final.NextRequest());final.ArmComposite(proof.Prepared());
    EXPECT_EQ(final.Status(),VerificationStatus::InvalidObservation);EXPECT_EQ(final.AcceptedInputs(),1u);EXPECT_FALSE(final.Certificate());
}
template<class Owner> void ChangedDeclaredWindow() {
    NativeCompositeFixture<Owner> f;const auto refs=f.Capture();auto changed=f.protocol;
    changed.compositeMeasurement->inputWindows[0].endOffset+=.001;
    EXPECT_THROW(CapturedReferences::CaptureComposite(changed,f.referenceMeasurements),std::invalid_argument);
    EXPECT_NE(refs.Inputs()[0].measurementGroupId,refs.Inputs()[1].measurementGroupId);
    EXPECT_NE(refs.Inputs()[0].semanticProofId,refs.Inputs()[1].semanticProofId);
}
template<class Owner> void GroupBudget() {
    NativeCompositeFixture<Owner> f(2000,false,1);f.Run(f.Request(0,"budget","budget/0"),CompositeMeasurementPurpose::Reference);
    ASSERT_TRUE(f.attempt->Measurement());const auto raw=f.attempt->IssuedNativeProbes();const auto frames=f.rawSamples;
    EXPECT_THROW(f.attempt->StartMeasurement(f.Request(1,"budget","budget/1"),CompositeMeasurementPurpose::Reference,
        f.prototype,2.,60.,f.Time(),Wall()),std::invalid_argument);
    EXPECT_FALSE(f.attempt->Measurement());EXPECT_EQ(f.attempt->IssuedGroups(),1u);
    EXPECT_EQ(f.attempt->IssuedNativeProbes(),raw);EXPECT_EQ(f.rawSamples,frames);EXPECT_EQ(raw,4u);
}
template<class Owner> void DefaultSyncOutsideTolerance() {
    NativeCompositeFixture<Owner> f;const auto refs=f.Capture();VerificationConfig cfg{"default_sync",f.Revision(),4,0,0};
    ASSERT_DOUBLE_EQ(cfg.tolerances.sync,.02);FinalVerificationSession final(refs,cfg);
    while(const auto request=final.NextRequest()) {
        f.Run(*request,CompositeMeasurementPurpose::Final,[&](const auto& p){final.ArmComposite(p);});
        ASSERT_TRUE(f.attempt->Measurement())<<f.attempt->RejectionReason();final.ConsumeComposite(*f.attempt->Measurement(),f.Revision());
    }
    ASSERT_EQ(final.Status(),VerificationStatus::OutsideTolerance);ASSERT_TRUE(final.Certificate());
    EXPECT_FALSE(final.Certificate()->Exact());EXPECT_DOUBLE_EQ(final.Certificate()->Tolerances().sync,.02);
    EXPECT_DOUBLE_EQ(final.Certificate()->Tolerances().amplitudeAbsolute,1e-5);
    bool observedOutside=false;for(const auto& r:final.Certificate()->Residuals()) {
        EXPECT_TRUE(r.withinAmplitude);if(!r.withinTiming)observedOutside=true;
    }
    EXPECT_TRUE(observedOutside);
}
template<class Owner> void OwnerResetInvalidatesProof() {
    NativeCompositeFixture<Owner> f;const auto refs=f.Capture();FinalVerificationSession final(refs,{"reset_final",f.Revision(),4,0,0});
    const auto request=final.NextRequest();ASSERT_TRUE(request);
    f.Run(*request,CompositeMeasurementPurpose::Final,[&](const auto& p){final.ArmComposite(p);});
    ASSERT_TRUE(f.attempt->Measurement());const auto proof=*f.attempt->Measurement();const auto physical=f.Revision();
    f.owner->Reset();EXPECT_EQ(f.Revision(),physical);final.ConsumeComposite(proof,f.Revision());
    EXPECT_EQ(final.Status(),VerificationStatus::InvalidObservation);EXPECT_EQ(final.AcceptedInputs(),0u);EXPECT_FALSE(final.Certificate());
}
template<class Owner> void OwnerDefaultOrPoolInvalidatesProof(bool pool) {
    NativeCompositeFixture<Owner> f;const auto refs=f.Capture();FinalVerificationSession final(refs,{"lifecycle_final",f.Revision(),4,0,0});
    const auto request=final.NextRequest();ASSERT_TRUE(request);
    f.Run(*request,CompositeMeasurementPurpose::Final,[&](const auto& p){final.ArmComposite(p);});
    ASSERT_TRUE(f.attempt->Measurement());const auto proof=*f.attempt->Measurement();const auto physical=f.Revision();
    if(pool) {
        f.model->DelComponent("Learner",false);f.storage->ReturnObject(f.owner);
        const auto reused=dynamic_pointer_cast<Owner>(f.storage->TakeObject(NativeCompositeFixture<Owner>::branch?"NNeuronTimeLearnerBranch":"NNeuronTimeLearner"));
        ASSERT_TRUE(reused);ASSERT_EQ(reused,f.owner);f.owner=reused;f.owner->Name="Learner";
        UEPtr<UContainer> component=f.owner;ASSERT_NE(f.model->AddComponent(component),ForbiddenId);
    }
    else f.owner->Default();
    f.owner->SetGlobalTimeStep(f.frequency);f.owner->ControllerVersion=1;f.owner->CalculateMode=1;f.owner->StructureBuildMode=1;
    f.owner->EnablePostTrainTuning=false;f.owner->AutoCalibrateFixedLTZThreshold=false;f.owner->IsNeedToTrain=false;
    const auto rebuilt=f.owner->ConstructNativeModel(f.modelSpec);ASSERT_EQ(rebuilt.status,NativeModelBuildStatus::Constructed)<<rebuilt.reason;
    f.model->Init();f.model->Reset();f.owner->IsNeedToTrain=true;
    ASSERT_EQ(f.Revision(),physical);ASSERT_EQ(f.owner->NativeProbeState(),NativeProbeStatus::Idle);
    final.ConsumeComposite(proof,f.Revision());EXPECT_EQ(final.Status(),VerificationStatus::InvalidObservation);
    EXPECT_EQ(final.AcceptedInputs(),0u);EXPECT_FALSE(final.Certificate());EXPECT_EQ(f.owner->NativeProbeState(),NativeProbeStatus::Idle);
}
template<class Owner> void PreparedOwnerReset() {
    NativeCompositeFixture<Owner> f;const auto refs=f.Capture();FinalVerificationSession final(refs,{"prepared_reset",f.Revision(),4,0,0});
    const auto request=final.NextRequest();ASSERT_TRUE(request);std::optional<PreparedCompositeMeasurement> prepared;bool reset=false;
    f.Run(*request,CompositeMeasurementPurpose::Final,[&](const auto& p){prepared=p;},[&](){
        if(prepared && !reset){reset=true;f.owner->Reset();}
    });
    ASSERT_TRUE(reset);ASSERT_TRUE(prepared);EXPECT_FALSE(f.attempt->Measurement());
    final.ArmComposite(*prepared);EXPECT_EQ(final.Status(),VerificationStatus::InvalidObservation);
    EXPECT_EQ(final.AcceptedInputs(),0u);EXPECT_FALSE(final.Certificate());EXPECT_EQ(f.owner->NativeProbeState(),NativeProbeStatus::Idle);
}
enum class RequestStop { Setter,DirectData,Connected };
template<class Owner> void RequestRemovedBeforeFinalConsume(RequestStop mode) {
    NativeCompositeFixture<Owner> f(2000,false,64,false,false,mode==RequestStop::Connected);const auto refs=f.Capture();
    VerificationConfig cfg{"request_final",f.Revision(),4,0,0};cfg.tolerances.sync=.2;FinalVerificationSession final(refs,cfg);
    for(std::size_t input=0;input<2;++input) {
        const auto request=final.NextRequest();ASSERT_TRUE(request);
        f.Run(*request,CompositeMeasurementPurpose::Final,[&](const auto& p){final.ArmComposite(p);});
        ASSERT_TRUE(f.attempt->Measurement());const auto proof=*f.attempt->Measurement();
        if(input==1) {
            const auto model=f.Revision();
            if(mode==RequestStop::Setter)f.owner->IsNeedToTrain=false;
            else if(mode==RequestStop::DirectData)f.owner->IsNeedToTrain.SetDataDirect(false);
            else {ASSERT_TRUE(f.flag);f.flag->Value=false;ASSERT_TRUE(f.owner->IsNeedToTrain.IsConnected());}
            EXPECT_FALSE(f.owner->IsNeedToTrain.GetData());EXPECT_EQ(f.Revision(),model);
        }
        final.ConsumeComposite(proof,f.Revision());
    }
    EXPECT_EQ(final.Status(),VerificationStatus::ExternalStop);EXPECT_EQ(final.AcceptedInputs(),1u);
    EXPECT_EQ(final.InvalidObservations(),0u);EXPECT_FALSE(final.Certificate());
}
template<class Owner> void DirectRequestRemovedDuringGroup() {
    NativeCompositeFixture<Owner> f;bool removed=false;
    f.Run(f.Request(0,"request_partial","request_partial/0"),CompositeMeasurementPurpose::Reference,{},[&](){
        if(!removed && f.rawSamples){removed=true;f.owner->IsNeedToTrain.SetDataDirect(false);}
    });
    EXPECT_TRUE(removed);EXPECT_FALSE(f.attempt->Measurement());EXPECT_FALSE(f.attempt->RejectionReason().empty());
    ASSERT_TRUE(f.attempt->Group());EXPECT_NE(f.attempt->Group()->reason,"omission_group_closed");
    EXPECT_EQ(f.attempt->RetainedSamples(),f.rawSamples);
}
}
TEST(NativeCompositeTraining,ClassicCaptureSearchFinal2000){SearchAndFinal<NNeuronTimeLearner>(2000);}
TEST(NativeCompositeTraining,BranchCaptureSearchFinal2000){SearchAndFinal<NNeuronTimeLearnerBranch>(2000);}
TEST(NativeCompositeTraining,ClassicCaptureSearchFinal20000){SearchAndFinal<NNeuronTimeLearner>(20000);}
TEST(NativeCompositeTraining,BranchCaptureSearchFinal20000){SearchAndFinal<NNeuronTimeLearnerBranch>(20000);}
TEST(NativeCompositeTraining,ClassicReferencePurposeCannotCertifyFinal){WrongPurpose<NNeuronTimeLearner>();}
TEST(NativeCompositeTraining,BranchReferencePurposeCannotCertifyFinal){WrongPurpose<NNeuronTimeLearnerBranch>();}
TEST(NativeCompositeTraining,ClassicStoppedPartialGroupCannotCreateProof){StoppedGroup<NNeuronTimeLearner>();}
TEST(NativeCompositeTraining,BranchStoppedPartialGroupCannotCreateProof){StoppedGroup<NNeuronTimeLearnerBranch>();}
TEST(NativeCompositeTraining,ClassicPhysicalEditInvalidatesFinal){ChangedPhysicalGraph<NNeuronTimeLearner>();}
TEST(NativeCompositeTraining,BranchPhysicalEditInvalidatesFinal){ChangedPhysicalGraph<NNeuronTimeLearnerBranch>();}
TEST(NativeCompositeTraining,ClassicExpiredLiveAttemptRejectsClosedProof){ExpiredLiveProof<NNeuronTimeLearner>();}
TEST(NativeCompositeTraining,BranchExpiredLiveAttemptRejectsClosedProof){ExpiredLiveProof<NNeuronTimeLearnerBranch>();}
TEST(NativeCompositeTraining,ClassicMergedVertexRemainsRejected){MergedVertex<NNeuronTimeLearner>();}
TEST(NativeCompositeTraining,BranchMergedVertexRemainsRejected){MergedVertex<NNeuronTimeLearnerBranch>();}
TEST(NativeCompositeTraining,ClassicRawProbeCannotEnterCompositeProtocol){RawAdmission<NNeuronTimeLearner>();}
TEST(NativeCompositeTraining,BranchRawProbeCannotEnterCompositeProtocol){RawAdmission<NNeuronTimeLearnerBranch>();}
TEST(NativeCompositeTraining,ClassicClosedGroupCannotServeNextFinalInput){ReplayedGroup<NNeuronTimeLearner>();}
TEST(NativeCompositeTraining,BranchClosedGroupCannotServeNextFinalInput){ReplayedGroup<NNeuronTimeLearnerBranch>();}
TEST(NativeCompositeTraining,ClassicChangedDeclaredWindowCannotRelabelCapture){ChangedDeclaredWindow<NNeuronTimeLearner>();}
TEST(NativeCompositeTraining,BranchChangedDeclaredWindowCannotRelabelCapture){ChangedDeclaredWindow<NNeuronTimeLearnerBranch>();}
TEST(NativeCompositeTraining,ClassicExistingC0CaptureSearchFinal2000){SearchAndFinal<NNeuronTimeLearner>(2000,true);}
TEST(NativeCompositeTraining,BranchExistingC0CaptureSearchFinal2000){SearchAndFinal<NNeuronTimeLearnerBranch>(2000,true);}
TEST(NativeCompositeTraining,ClassicGroupBudgetRejectsBeforeNativeQueue){GroupBudget<NNeuronTimeLearner>();}
TEST(NativeCompositeTraining,BranchGroupBudgetRejectsBeforeNativeQueue){GroupBudget<NNeuronTimeLearnerBranch>();}
TEST(NativeCompositeTraining,ClassicCachedRevisionCannotHideActualPhysicalEdit){ChangedPhysicalGraph<NNeuronTimeLearner>(true);}
TEST(NativeCompositeTraining,BranchCachedRevisionCannotHideActualPhysicalEdit){ChangedPhysicalGraph<NNeuronTimeLearnerBranch>(true);}
TEST(NativeCompositeTraining,ClassicDefaultSyncRemainsOutsideTolerance){DefaultSyncOutsideTolerance<NNeuronTimeLearner>();}
TEST(NativeCompositeTraining,BranchDefaultSyncRemainsOutsideTolerance){DefaultSyncOutsideTolerance<NNeuronTimeLearnerBranch>();}
TEST(NativeCompositeTraining,ClassicOwnerResetExpiresUnchangedPhysicalProof){OwnerResetInvalidatesProof<NNeuronTimeLearner>();}
TEST(NativeCompositeTraining,BranchOwnerResetExpiresUnchangedPhysicalProof){OwnerResetInvalidatesProof<NNeuronTimeLearnerBranch>();}
TEST(NativeCompositeTraining,ClassicOwnerDefaultReconstructExpiresIdenticalProof){OwnerDefaultOrPoolInvalidatesProof<NNeuronTimeLearner>(false);}
TEST(NativeCompositeTraining,BranchOwnerDefaultReconstructExpiresIdenticalProof){OwnerDefaultOrPoolInvalidatesProof<NNeuronTimeLearnerBranch>(false);}
TEST(NativeCompositeTraining,ClassicPoolReuseReconstructExpiresIdenticalProof){OwnerDefaultOrPoolInvalidatesProof<NNeuronTimeLearner>(true);}
TEST(NativeCompositeTraining,BranchPoolReuseReconstructExpiresIdenticalProof){OwnerDefaultOrPoolInvalidatesProof<NNeuronTimeLearnerBranch>(true);}
TEST(NativeCompositeTraining,ClassicPreparedDeclarationExpiresAfterOwnerReset){PreparedOwnerReset<NNeuronTimeLearner>();}
TEST(NativeCompositeTraining,BranchPreparedDeclarationExpiresAfterOwnerReset){PreparedOwnerReset<NNeuronTimeLearnerBranch>();}
TEST(NativeCompositeTraining,ClassicN0FreshRepeatCaptureSearchFinal2000){SearchAndFinal<NNeuronTimeLearner>(2000,false,true);}
TEST(NativeCompositeTraining,BranchN0FreshRepeatCaptureSearchFinal2000){SearchAndFinal<NNeuronTimeLearnerBranch>(2000,false,true);}

namespace {
template<class Owner> void SaveMeasuredCountGroup(NativeCompositeFixture<Owner>& f,const std::string& stage) {
    const auto output=std::getenv("TIMELEARNER_COMPOSITE_OUTPUT");if(!output)return;
    const auto folder=QString::fromLocal8Bit(output)+"/measured-count/"+
        (NativeCompositeFixture<Owner>::branch?"branch-":"classic-")+QString::number(f.frequency)+"/"+QString::fromStdString(stage);
    Require(QDir().mkpath(folder),"measured_count_output_directory");
    const auto write=[&](const QString& name,const QByteArray& bytes) {
        QFile file(folder+"/"+name);Require(file.open(QIODevice::WriteOnly|QIODevice::NewOnly),"measured_count_output_new_only");
        Require(file.write(bytes)==bytes.size() && file.flush(),"measured_count_output_write");
    };
    Require(bool(f.attempt->Group()),"measured_count_group_missing");
    const auto& group=*f.attempt->Group();std::vector<const MatchedOmissionTrace*> traces{&group.witness.fullBefore};
    for(const auto& t:group.witness.omitEachInput)traces.push_back(&t);traces.push_back(&group.witness.fullAfter);
    MatchedOmissionPrimary primary;std::vector<QString> paths;
    for(std::size_t i=0;i<traces.size();++i) {
        const auto path=QString("trace-%1.csv").arg(qulonglong(i));paths.push_back(path);
        const auto bytes=EncodeMatchedOmissionPrimaryTrace(*traces[i],group.packets[i]);primary.emplace(path,bytes);write(path,bytes);
    }
    write("group.json",QJsonDocument(EncodeMatchedOmissionEvidence(group,paths,primary)).toJson());
    if(f.attempt->Selection())write("selection.json",QJsonDocument(EncodeNativeCompositeSelection(*f.attempt->Selection())).toJson());
}

// A warm recovery control, not a cold-training or classification result. Capture
// actual per-input goals at Ns=8, deliberately return only input0 to Ns=1, then
// ask the production controller to propose and MEASURE an integer from the two
// actual same-geometry responses. No waveform, peak or reference is invented.
template<class Owner> void MeasuredCountNativeProposal(unsigned frequency) {
    // Declare the reference graph before native construction. Parameter edits
    // require a consumed probe boundary; a newly built actor has none yet.
    NativeCompositeFixture<Owner> f(frequency,false,32,false,true,false,2,0.,false,0.,8,8);
    const auto captured=f.owner->ReadNativeParameters();auto original=captured;original[0].synapses=1;
    ASSERT_EQ(captured[0].synapses,8);
    ASSERT_EQ(f.owner->ReadNativeParameters(),captured);
    for(std::size_t i=0;i<f.protocol.inputs.size();++i) {
        f.Run(f.Request(i,"count-reference","count-reference/"+std::to_string(i)),CompositeMeasurementPurpose::Reference);
        SaveMeasuredCountGroup(f,"reference-"+std::to_string(i));
        ASSERT_TRUE(f.attempt->Measurement())<<f.attempt->RejectionReason();
        f.referenceMeasurements.push_back(*f.attempt->Measurement());
    }
    const auto references=CapturedReferences::CaptureComposite(f.protocol,f.referenceMeasurements);
    const auto edit=f.owner->ApplyNativeParameters(original);ASSERT_EQ(edit.status,NativeEditStatus::Applied)<<edit.reason;
    ASSERT_EQ(f.owner->ReadNativeParameters(),original);
    BoundedTrainingConfig cfg;cfg.runId="native-measured-count";cfg.initialModelRevision=f.Revision();cfg.initialModelEpoch=1;
    cfg.normalization=Normalization::SynapseCount;cfg.maximumProbes=32;cfg.maximumEdits=16;
    cfg.maximumCandidatesPerInput=8;cfg.maximumSweeps=1;cfg.tolerances.sync=.2;
    for(const auto& p:original)cfg.bounds.push_back({p.length,p.length,p.synapses,p.synapses,p.resistance,p.resistance});
    cfg.bounds[0].maximumSynapses=16;
    BoundedTrainingSession search(references,cfg,original,NativeCompositeFixture<Owner>::branch,f.owner->ReadNativeTrainingCapacitance());
    std::vector<CandidateEvidence> measured;std::size_t actions=0;std::optional<int> expectedProposal;
    while(const auto action=search.NextAction()) {
        ASSERT_LT(++actions,32u);ASSERT_FALSE(action->finalVerification);EXPECT_FALSE(search.Certificate());
        if(action->kind==TrainingActionKind::Edit) {
            const auto before=f.owner->ReadNativeParameters();EXPECT_EQ(before,search.Parameters());
            const auto changed=f.owner->ApplyNativeTrainingParameters(action->parameters,action->capacitance);
            ASSERT_EQ(changed.status,NativeEditStatus::Applied)<<changed.reason;
            const auto effective=f.owner->ReadNativeParameters();ASSERT_EQ(effective,action->parameters);
            for(std::size_t i=0;i<effective.size();++i) {
                EXPECT_EQ(effective[i].length,original[i].length);EXPECT_DOUBLE_EQ(effective[i].resistance,original[i].resistance);
                if(i)EXPECT_EQ(effective[i].synapses,original[i].synapses);
            }
            search.Applied(action->serial,effective,f.Revision(),f.owner->ReadNativeTrainingCapacitance());continue;
        }
        ASSERT_EQ(action->kind,TrainingActionKind::Probe);
        const auto before=search.Evidence().size();const auto revision=f.Revision();
        f.Run(f.Request(action->inputIndex,action->runId,action->trialId,action->modelEpoch),CompositeMeasurementPurpose::Search,
            [&,serial=action->serial](const auto& prepared){search.ArmComposite(serial,prepared);});
        SaveMeasuredCountGroup(f,"search-"+std::to_string(action->serial));
        ASSERT_TRUE(f.attempt->Measurement())<<f.attempt->RejectionReason();ASSERT_EQ(f.Revision(),revision);
        search.ConsumeComposite(*f.attempt->Measurement(),revision);
        if(search.Evidence().size()==before)continue; // The fresh anchor is not an active-input residual.
        const auto& e=search.Evidence().back();ASSERT_EQ(e.inputIndex,0u);ASSERT_TRUE(e.withinTiming);
        EXPECT_EQ(e.modelRevision,revision);EXPECT_EQ(e.fullParameters,f.owner->ReadNativeParameters());
        EXPECT_DOUBLE_EQ(e.measuredRawPotential,f.observedScalars.at(action->trialId).rawPotential);
        EXPECT_TRUE(std::isfinite(e.amplitudeResidual));measured.push_back(e);
        if(measured.size()==1)EXPECT_EQ(e.parameters.synapses,1);
        if(measured.size()==2) {
            EXPECT_EQ(e.parameters.synapses,2);
            const auto& a=measured[0];const auto& b=measured[1];
            ASSERT_LT(a.amplitudeResidual,0.);ASSERT_GT(b.amplitudeResidual,a.amplitudeResidual);
            ASSERT_LT(b.amplitudeResidual,0.);
            const double fitted=double(b.parameters.synapses)-b.amplitudeResidual*
                (b.parameters.synapses-a.parameters.synapses)/(b.amplitudeResidual-a.amplitudeResidual);
            ASSERT_TRUE(std::isfinite(fitted));expectedProposal=int(std::round(std::clamp(fitted,1.,16.)));
            ASSERT_GT(*expectedProposal,2);
        }
        if(measured.size()==3) {
            ASSERT_TRUE(expectedProposal);EXPECT_EQ(e.parameters.synapses,*expectedProposal);
            EXPECT_NE(e.modelRevision,measured[1].modelRevision);EXPECT_FALSE(search.Certificate());
            search.ExternalStop();break;
        }
    }
    ASSERT_EQ(measured.size(),3u)<<search.Reason();EXPECT_EQ(search.Status(),TrainingStatus::ExternalStop);
    EXPECT_FALSE(search.Certificate());EXPECT_EQ(search.AcceptedCompositeObservations(),6u);
    EXPECT_EQ(search.IssuedProbes(),6u);EXPECT_EQ(f.attempt->IssuedNativeProbes(),32u);EXPECT_EQ(f.preparations,32u);
}
}
TEST(NativeMeasuredCount,ClassicActualSameGeometry2000){MeasuredCountNativeProposal<NNeuronTimeLearner>(2000);}
TEST(NativeMeasuredCount,BranchActualSameGeometry2000){MeasuredCountNativeProposal<NNeuronTimeLearnerBranch>(2000);}
TEST(NativeMeasuredCount,ClassicActualSameGeometry20000){MeasuredCountNativeProposal<NNeuronTimeLearner>(20000);}
TEST(NativeMeasuredCount,BranchActualSameGeometry20000){MeasuredCountNativeProposal<NNeuronTimeLearnerBranch>(20000);}

TEST(NativeCompositeTraining,ClassicSetterStopBetweenFinalCloseAndConsume){RequestRemovedBeforeFinalConsume<NNeuronTimeLearner>(RequestStop::Setter);}
TEST(NativeCompositeTraining,BranchSetterStopBetweenFinalCloseAndConsume){RequestRemovedBeforeFinalConsume<NNeuronTimeLearnerBranch>(RequestStop::Setter);}
TEST(NativeCompositeTraining,ClassicDirectDataStopBetweenFinalCloseAndConsume){RequestRemovedBeforeFinalConsume<NNeuronTimeLearner>(RequestStop::DirectData);}
TEST(NativeCompositeTraining,BranchDirectDataStopBetweenFinalCloseAndConsume){RequestRemovedBeforeFinalConsume<NNeuronTimeLearnerBranch>(RequestStop::DirectData);}
TEST(NativeCompositeTraining,ClassicConnectedStopBetweenFinalCloseAndConsume){RequestRemovedBeforeFinalConsume<NNeuronTimeLearner>(RequestStop::Connected);}
TEST(NativeCompositeTraining,BranchConnectedStopBetweenFinalCloseAndConsume){RequestRemovedBeforeFinalConsume<NNeuronTimeLearnerBranch>(RequestStop::Connected);}
TEST(NativeCompositeTraining,ClassicDirectDataStopDuringNativeGroup){DirectRequestRemovedDuringGroup<NNeuronTimeLearner>();}
TEST(NativeCompositeTraining,BranchDirectDataStopDuringNativeGroup){DirectRequestRemovedDuringGroup<NNeuronTimeLearnerBranch>();}

namespace {
template<class Owner> NativeTrainingPlan ServicePlan(NativeCompositeFixture<Owner>& f,double sync=.2) {
    NativeTrainingPlan p;p.protocol=f.protocol;p.probe=f.prototype;
    // The service validates the request declaration BEFORE creating its actor.
    // Direct actor fixtures fill these fields when a logical group is queued.
    p.probe.routing=p.protocol.routing;p.probe.protocolRevision=p.protocol.revision;
    p.maximumReferenceProbes=4;p.maximumInvalidReferenceProbes=0;p.maximumModelSeconds=120.;p.maximumWallSeconds=1800.;
    p.search.runId="actual-native-composite-service";p.search.initialModelRevision=f.Revision();
    p.search.maximumProbes=32;p.search.maximumEdits=4;p.search.maximumCandidatesPerInput=1;
    p.search.normalization=Normalization::SynapseCount;p.search.n0CandidateRepeats=1;p.search.tolerances.sync=sync;
    for(const auto& actual:f.owner->ReadNativeParameters())
        p.search.bounds.push_back({actual.length,actual.length,actual.synapses,actual.synapses,actual.resistance,actual.resistance});
    for(std::size_t i=0;i<f.protocol.inputs.size();++i) {
        const auto& w=f.protocol.compositeMeasurement->inputWindows[i];
        p.inputWindows.push_back({f.protocol.inputs[i].id,NativeCompositeFixture<Owner>::branch?0u:i,
            w.beginOffset,w.endOffset,f.protocol.inputs[i].stimulusId});
    }
    NativeCompositeTrainingPolicy policy;policy.contextPolicy=f.protocol.compositeMeasurement->contextPolicy;
    policy.geometryPolicy=f.protocol.compositeMeasurement->geometryPolicy;policy.maximumGroups=64;
    policy.maximumNativeProbes=256;policy.maximumTotalSamples=64*policy.contextPolicy.maximumTotalSamples;
    policy.maximumTotalPrimaryBytes=64*1024*1024;policy.maximumGroupModelSeconds=2.;policy.maximumGroupWallSeconds=300.;
    p.composite=policy;return p;
}
template<class Owner> void ServiceTicks(NativeCompositeFixture<Owner>& f,std::function<void()> afterTick={}) {
    std::size_t ticks=0;
    while(f.owner->NativeTrainingController().State()!=NativeTrainingState::Finished && ++ticks<120*2000) {
        f.model->Calculate();f.environment->IncreaseModelTimeByStep();if(afterTick)afterTick();
    }
    ASSERT_LT(ticks,120*2000u)<<f.owner->NativeTrainingController().Reason();
}
template<class Owner> void ServiceStart(NativeCompositeFixture<Owner>& f,NativeTrainingPlan plan) {
    f.attempt.reset();f.owner->BeginNativeTraining(std::move(plan));
    ASSERT_EQ(f.owner->NativeTrainingController().State(),NativeTrainingState::CapturingReferences)
        <<f.owner->NativeTrainingController().Reason();
}
template<class Owner> void ServiceExact(int mode) {
    NativeCompositeFixture<Owner> f(2000,false,64,false,true);f.owner->CalculateMode=mode;
    std::size_t rawClosed=0;auto p=ServicePlan(f);p.observationSink=[&](const auto&){++rawClosed;};
    ServiceStart(f,p);ServiceTicks(f);const auto& service=f.owner->NativeTrainingController();
    ASSERT_EQ(service.Outcome(),TrainingStatus::Exact)<<service.Reason();ASSERT_TRUE(service.Certificate());
    ASSERT_TRUE(service.References());EXPECT_EQ(service.Certificate()->SchemaVersion(),2u);
    EXPECT_TRUE(f.owner->OwnedNativeCapacitanceState().isEmpty());
    EXPECT_EQ(service.CompositeReferenceGroupIds().size(),2u);EXPECT_EQ(service.CompositeFinalGroupIds().size(),2u);
    EXPECT_EQ(rawClosed,service.CompositeNativeProbes());EXPECT_EQ(rawClosed,f.preparations);
    EXPECT_EQ(rawClosed,4*service.CompositeGroups());EXPECT_EQ(service.CompositeSampledFrames(),f.rawSamples);
    EXPECT_EQ(service.Search()->IssuedProbes(),service.CompositeGroups()-2);
    EXPECT_EQ(service.Search()->AcceptedCompositeObservations(),service.Search()->IssuedProbes());
    std::size_t primary=0;for(const auto& record:service.CompositeMeasurements()) {
        EXPECT_TRUE(record.consumed);EXPECT_EQ(record.rawTrials.size(),4u);EXPECT_EQ(record.group.packets.size(),4u);
        EXPECT_TRUE(record.capacitanceWitnesses.empty());EXPECT_TRUE(record.nativeTrialWitnessIds.empty());
        primary+=CompositeRecordPrimaryBytes(record);
    }
    EXPECT_EQ(primary,service.CompositePrimaryBytes());
    const auto& source=service.CompositeSourceBinding();EXPECT_EQ(source["schema_version"].toInt(),2);
    EXPECT_TRUE(source["initial_native_snapshot"].isObject());EXPECT_TRUE(source["initial_dataset"].isObject());
}
template<class Owner> void ServiceDefaultSync() {
    NativeCompositeFixture<Owner> f(2000,false,64,false,true);auto p=ServicePlan(f,.02);
    ServiceStart(f,p);ServiceTicks(f);const auto& service=f.owner->NativeTrainingController();
    EXPECT_EQ(service.Outcome(),TrainingStatus::BudgetExhausted);EXPECT_FALSE(service.Certificate());
    ASSERT_TRUE(service.Search());const auto& negativeFinal=service.Search()->Certificate();ASSERT_TRUE(negativeFinal);
    // One configured sweep cannot promote an outside-tolerance final pass.
    EXPECT_FALSE(negativeFinal->Exact());EXPECT_DOUBLE_EQ(negativeFinal->Tolerances().sync,.02);
    EXPECT_GT(std::max(std::fabs(negativeFinal->Residuals().front().timingResidualLow),
        std::fabs(negativeFinal->Residuals().front().timingResidualHigh)),.02);
}
template<class Owner> void ServiceWarmReset() {
    NativeCompositeFixture<Owner> f(2000,false,64,true,true);auto p=ServicePlan(f);ServiceStart(f,p);ServiceTicks(f);
    const auto& old=f.owner->NativeTrainingController();ASSERT_EQ(old.Outcome(),TrainingStatus::Exact)<<old.Reason();
    const auto source=old.CompositeSourceBinding();const auto references=old.CompositeReferenceGroupIds();
    const auto oldProof=old.Certificate()->CompositeProofIds();const auto oldC0=f.owner->ReadNativeTrainingCapacitance()->origin;
    const auto prepared=f.preparations;f.owner->Reset();
    ASSERT_EQ(f.owner->NativeTrainingController().State(),NativeTrainingState::Idle);
    ASSERT_TRUE(f.owner->NativeTrainingController().References());
    f.owner->BeginNativeTraining(p);ASSERT_EQ(f.owner->NativeTrainingController().State(),NativeTrainingState::Searching)
        <<f.owner->NativeTrainingController().Reason();ServiceTicks(f);
    const auto& warm=f.owner->NativeTrainingController();ASSERT_EQ(warm.Outcome(),TrainingStatus::Exact)<<warm.Reason();
    EXPECT_EQ(warm.CompositeSourceBinding(),source);EXPECT_EQ(warm.CompositeReferenceGroupIds(),references);
    EXPECT_NE(warm.Certificate()->CompositeProofIds(),oldProof);EXPECT_EQ(f.owner->ReadNativeTrainingCapacitance()->origin,oldC0);
    EXPECT_EQ(f.preparations-prepared,4*warm.Search()->IssuedProbes());EXPECT_EQ(warm.SessionAttempt(),f.serviceAttemptAtConstruction+2);
    EXPECT_EQ(warm.CompositeNativeProbes(),f.preparations-prepared);
    ASSERT_GE(warm.CompositeMeasurements().size(),2u);
    EXPECT_NE(warm.CompositeMeasurements().front().liveAttemptBinding,warm.CompositeMeasurements().back().liveAttemptBinding);
}
template<class Owner> void ServiceStopBeforeConsume(bool setter) {
    NativeCompositeFixture<Owner> f(2000,false,64,false,true);auto p=ServicePlan(f);bool stopped=false;
    p.beforeCompositeConsume=[&](const NativeCompositeMeasurementRecord& record){
        if(record.purpose==CompositeMeasurementPurpose::Final && !stopped) {
            stopped=true;if(setter)f.owner->IsNeedToTrain=false;else f.owner->IsNeedToTrain.SetDataDirect(false);
        }
    };
    ServiceStart(f,p);ServiceTicks(f);const auto& service=f.owner->NativeTrainingController();
    EXPECT_TRUE(stopped);EXPECT_EQ(service.Outcome(),TrainingStatus::ExternalStop);EXPECT_FALSE(service.Certificate());
    EXPECT_TRUE(service.CompositeFinalGroupIds().empty());ASSERT_FALSE(service.CompositeMeasurements().empty());
    EXPECT_FALSE(service.CompositeMeasurements().back().consumed);
}
template<class Owner> void ServicePreparedStop() {
    NativeCompositeFixture<Owner> f(2000,false,64,false,true);auto p=ServicePlan(f);std::size_t prepared=0,closed=0;
    const auto original=p.probe.onPrepared;p.probe.onPrepared=[&](const auto& a,const auto& s){if(original)original(a,s);++prepared;f.owner->IsNeedToTrain=false;};
    p.observationSink=[&](const auto& result){++closed;EXPECT_EQ(result.status,NativeProbeStatus::Cancelled);};
    ServiceStart(f,p);ServiceTicks(f);const auto& service=f.owner->NativeTrainingController();
    EXPECT_EQ(service.Outcome(),TrainingStatus::ExternalStop);EXPECT_EQ(prepared,1u);EXPECT_EQ(closed,1u);
    EXPECT_EQ(f.rawSamples,0u);EXPECT_FALSE(service.References());EXPECT_FALSE(service.Certificate());
    ASSERT_EQ(service.CompositeMeasurements().size(),1u);EXPECT_FALSE(service.CompositeMeasurements()[0].consumed);
    EXPECT_EQ(service.CompositeMeasurements()[0].rawTrials.size(),1u);
}
enum class RawSinkAction { Throw,Reset,Default,Retarget,RecursiveStop };
template<class Owner> void ServicePreparedSinkAction(RawSinkAction action) {
    NativeCompositeFixture<Owner> f(2000,false,64,false,true);auto p=ServicePlan(f);std::size_t closed=0;
    const auto original=p.probe.onPrepared;p.probe.onPrepared=[&](const auto& a,const auto& s){
        if(original)original(a,s);f.owner->IsNeedToTrain=false;
    };
    p.observationSink=[&](const NativeProbeResult& packet){
        ++closed;EXPECT_EQ(closed,1u);EXPECT_EQ(packet.status,NativeProbeStatus::Cancelled);
        EXPECT_TRUE(packet.requiresFreshVerification);ASSERT_TRUE(packet.observation);EXPECT_FALSE(packet.observation->valid);
        EXPECT_EQ(f.owner->NativeTrainingController().State(),NativeTrainingState::Finished);
        if(action==RawSinkAction::Throw)throw std::runtime_error("intentional_cancelled_raw_sink_failure");
        if(action==RawSinkAction::Reset)f.owner->Reset();
        if(action==RawSinkAction::Default)f.owner->Default();
        if(action==RawSinkAction::Retarget){auto target=f.owner->InputPattern.GetData();target(1,0)+=.01;f.owner->InputPattern=target;}
        if(action==RawSinkAction::RecursiveStop){f.owner->IsNeedToTrain=false;f.owner->IsNeedToTrain=false;}
    };
    ServiceStart(f,p);
    for(std::size_t ticks=0;ticks<4000 && !closed;++ticks){f.model->Calculate();f.environment->IncreaseModelTimeByStep();}
    ASSERT_EQ(closed,1u);EXPECT_EQ(f.rawSamples,0u);const auto& service=f.owner->NativeTrainingController();
    EXPECT_FALSE(service.References());EXPECT_FALSE(service.Certificate());
    if(action==RawSinkAction::Reset){EXPECT_EQ(service.State(),NativeTrainingState::Idle);EXPECT_FALSE(service.CompositeSourceBinding().isEmpty());}
    else if(action==RawSinkAction::Default){EXPECT_EQ(service.State(),NativeTrainingState::Idle);EXPECT_TRUE(service.CompositeSourceBinding().isEmpty());EXPECT_TRUE(service.CompositeMeasurements().empty());}
    else if(action==RawSinkAction::Retarget){EXPECT_EQ(service.Outcome(),TrainingStatus::InvalidModel);EXPECT_TRUE(service.CompositeSourceBinding().isEmpty());}
    else {
        EXPECT_EQ(service.Outcome(),TrainingStatus::ExternalStop);
        ASSERT_EQ(service.CompositeMeasurements().size(),1u);EXPECT_FALSE(service.CompositeMeasurements()[0].consumed);
        ASSERT_EQ(service.CompositeMeasurements()[0].rawTrials.size(),1u);EXPECT_TRUE(service.CompositeMeasurements()[0].rawTrials[0].packet);
        if(action==RawSinkAction::Throw)EXPECT_NE(service.Reason().find("raw_sink_failed"),std::string::npos);
    }
}
template<class Owner> void ServiceWarmDoesNotReplayCancelledRaw() {
    NativeCompositeFixture<Owner> f(2000,false,64,false,true);auto p=ServicePlan(f);std::size_t closed=0;bool stopOnce=true;
    std::set<std::pair<std::string,std::string>> identities;
    const auto original=p.probe.onPrepared;p.probe.onPrepared=[&](const auto& a,const auto& s){
        if(original)original(a,s);if(stopOnce){stopOnce=false;f.owner->IsNeedToTrain=false;}
    };
    p.observationSink=[&](const NativeProbeResult& packet){
        ++closed;ASSERT_TRUE(packet.requestedSpecification);
        EXPECT_TRUE(identities.emplace(packet.requestedSpecification->runId,packet.requestedSpecification->trialId).second);
    };
    ServiceStart(f,p);ServiceTicks(f);ASSERT_EQ(closed,1u);ASSERT_EQ(f.owner->NativeTrainingController().Outcome(),TrainingStatus::ExternalStop);
    f.owner->Reset();f.owner->BeginNativeTraining(p);EXPECT_EQ(closed,1u);ServiceTicks(f);
    const auto& service=f.owner->NativeTrainingController();EXPECT_EQ(service.SessionAttempt(),f.serviceAttemptAtConstruction+2);
    EXPECT_EQ(service.Outcome(),TrainingStatus::Exact)<<service.Reason();EXPECT_TRUE(service.Certificate());
    EXPECT_EQ(closed,1+service.CompositeNativeProbes());EXPECT_EQ(identities.size(),closed);
}
template<class Owner> void ServiceNormalSink(bool reset) {
    NativeCompositeFixture<Owner> f(2000,false,64,false,true);auto p=ServicePlan(f);std::size_t closed=0;
    p.observationSink=[&](const NativeProbeResult& packet){
        ++closed;EXPECT_EQ(packet.status,NativeProbeStatus::Completed);
        if(reset)f.owner->Reset();else throw std::runtime_error("intentional_normal_raw_sink_failure");
    };
    ServiceStart(f,p);
    for(std::size_t ticks=0;ticks<4000 && !closed;++ticks){f.model->Calculate();f.environment->IncreaseModelTimeByStep();}
    ASSERT_EQ(closed,1u);const auto& service=f.owner->NativeTrainingController();
    EXPECT_FALSE(service.References());EXPECT_FALSE(service.Certificate());
    if(reset)EXPECT_EQ(service.State(),NativeTrainingState::Idle);
    else {EXPECT_EQ(service.Outcome(),TrainingStatus::InvalidObservation);EXPECT_NE(service.Reason().find("raw_sink_failed"),std::string::npos);}
}
template<class Owner> void ServiceInvalidRawStillDelivered() {
    NativeCompositeFixture<Owner> f(2000,false,64,false,true);auto p=ServicePlan(f);std::size_t closed=0;bool changed=false;
    const auto original=p.probe.onSample;p.probe.onSample=[&](const auto& frame){
        if(original)original(frame);if(changed)return;changed=true;
        // Deliberate actual-physics fault, not a fabricated rejected packet.
        auto synapse=f.owner->template GetComponentL<NPulseSynapse>("Neuron.Dendrite1_2.ExcSynapse1",true);
        ASSERT_TRUE(synapse);synapse->Resistance=synapse->Resistance.GetData()*1.01;
    };
    p.observationSink=[&](const NativeProbeResult& packet){
        ++closed;ASSERT_TRUE(packet.requestedSpecification);ASSERT_TRUE(packet.observation);
        EXPECT_TRUE(packet.status!=NativeProbeStatus::Completed || !packet.observation->valid);
    };
    ServiceStart(f,p);ServiceTicks(f);EXPECT_TRUE(changed);EXPECT_EQ(closed,1u);
    const auto& service=f.owner->NativeTrainingController();EXPECT_FALSE(service.References());EXPECT_FALSE(service.Certificate());
    EXPECT_EQ(service.Outcome(),TrainingStatus::InvalidObservation);
    ASSERT_EQ(service.CompositeMeasurements().size(),1u);ASSERT_EQ(service.CompositeMeasurements()[0].rawTrials.size(),1u);
    EXPECT_TRUE(service.CompositeMeasurements()[0].rawTrials[0].packet);EXPECT_FALSE(service.CompositeMeasurements()[0].consumed);
}
template<class Owner> void ServiceSlowRawSinkUsesRealDeadline() {
    NativeCompositeFixture<Owner> f(2000,false,64,false,true);auto p=ServicePlan(f);std::size_t closed=0;double elapsed=0.;
    p.maximumWallSeconds=1800.;p.composite->maximumGroupWallSeconds=60.;
    p.observationSink=[&](const NativeProbeResult& packet){
        ++closed;EXPECT_EQ(packet.status,NativeProbeStatus::Completed);
        if(closed==f.protocol.inputs.size()+2) {
            const double before=NativeTrainingWallTime();std::this_thread::sleep_for(std::chrono::seconds(61));
            elapsed=NativeTrainingWallTime()-before;
        }
    };
    ServiceStart(f,p);ServiceTicks(f);const auto& service=f.owner->NativeTrainingController();
    EXPECT_GE(elapsed,60.);EXPECT_EQ(closed,f.protocol.inputs.size()+2);
    EXPECT_EQ(service.Outcome(),TrainingStatus::BudgetExhausted);EXPECT_FALSE(service.References());EXPECT_FALSE(service.Certificate());
    EXPECT_NE(service.Reason().find("group_time_budget"),std::string::npos);
    ASSERT_EQ(service.CompositeMeasurements().size(),1u);EXPECT_FALSE(service.CompositeMeasurements()[0].consumed);
}
template<class Owner> void ServiceCancelWithChangedC0StillTerminalizes() {
    NativeCompositeFixture<Owner> f(2000,false,64,true,true);auto p=ServicePlan(f);std::size_t closed=0;
    const auto original=p.probe.onPrepared;p.probe.onPrepared=[&](const auto& a,const auto& s){
        if(original)original(a,s);
        auto channel=f.owner->template GetComponentL<NPulseChannel>("Neuron.Dendrite1_2.ExcChannel",true);
        ASSERT_TRUE(channel);channel->Capacity=channel->Capacity.GetData()*1.01;
        f.owner->IsNeedToTrain=false;
    };
    p.observationSink=[&](const NativeProbeResult& packet){++closed;EXPECT_TRUE(packet.requiresFreshVerification);};
    ServiceStart(f,p);ServiceTicks(f);const auto& service=f.owner->NativeTrainingController();
    EXPECT_EQ(closed,1u);EXPECT_EQ(service.Outcome(),TrainingStatus::ExternalStop);
    EXPECT_FALSE(service.Certificate());EXPECT_FALSE(service.References());
    EXPECT_NE(service.Reason().find("cancel_C0_unverified"),std::string::npos);
    ASSERT_EQ(service.CompositeMeasurements().size(),1u);const auto& record=service.CompositeMeasurements()[0];
    EXPECT_FALSE(record.consumed);EXPECT_FALSE(record.capacitanceWitnesses.empty());
    ASSERT_EQ(record.rawTrials.size(),1u);EXPECT_TRUE(record.rawTrials[0].packet);
}
template<class Owner> void ServiceRecordSinkLifetime(bool postConsume,bool throws) {
    NativeCompositeFixture<Owner> f(2000,false,64,false,true);auto p=ServicePlan(f);std::size_t fired=0;
    const auto callback=[&](const NativeCompositeMeasurementRecord& record){
        if(postConsume && throws && !(record.purpose==CompositeMeasurementPurpose::Final && record.consumed &&
            f.owner->NativeTrainingController().CompositeFinalGroupIds().size()==f.protocol.inputs.size()))return;
        ++fired;EXPECT_EQ(fired,1u);const auto id=record.groupId,origin=record.sourceOrigin;
        const auto count=record.rawTrials.size();EXPECT_FALSE(f.owner->NativeTrainingController().Certificate());
        if(throws)throw std::runtime_error("intentional_composite_record_sink_failure");
        f.owner->Default();
        // These references must name an independent snapshot after Default has
        // destroyed the service plan and its original records vector.
        EXPECT_EQ(record.groupId,id);EXPECT_EQ(record.sourceOrigin,origin);EXPECT_EQ(record.rawTrials.size(),count);
    };
    if(postConsume)p.compositeSink=callback;else p.beforeCompositeConsume=callback;
    ServiceStart(f,p);
    for(std::size_t ticks=0;ticks<120*2000 && !fired;++ticks){f.model->Calculate();f.environment->IncreaseModelTimeByStep();}
    ASSERT_EQ(fired,1u);const auto& service=f.owner->NativeTrainingController();EXPECT_FALSE(service.Certificate());
    if(throws){EXPECT_EQ(service.Outcome(),TrainingStatus::InvalidObservation);EXPECT_NE(service.Reason().find("sink_failed"),std::string::npos);}
    else {EXPECT_EQ(service.State(),NativeTrainingState::Idle);EXPECT_TRUE(service.CompositeSourceBinding().isEmpty());EXPECT_TRUE(service.CompositeMeasurements().empty());}
}
template<class Owner> void ServiceLastCompositeSinkUsesRealGroupDeadline() {
    NativeCompositeFixture<Owner> f(2000,false,64,false,true);auto p=ServicePlan(f);bool slept=false;double elapsed=0.;
    p.maximumWallSeconds=1800.;p.composite->maximumGroupWallSeconds=60.;
    p.compositeSink=[&](const NativeCompositeMeasurementRecord& record){
        if(record.purpose!=CompositeMeasurementPurpose::Final || !record.consumed ||
            f.owner->NativeTrainingController().CompositeFinalGroupIds().size()!=f.protocol.inputs.size())return;
        EXPECT_FALSE(f.owner->NativeTrainingController().Certificate());
        slept=true;const double before=NativeTrainingWallTime();std::this_thread::sleep_for(std::chrono::seconds(61));
        elapsed=NativeTrainingWallTime()-before;
    };
    ServiceStart(f,p);ServiceTicks(f);const auto& service=f.owner->NativeTrainingController();
    EXPECT_TRUE(slept);EXPECT_GE(elapsed,60.);EXPECT_EQ(service.Outcome(),TrainingStatus::BudgetExhausted);
    EXPECT_FALSE(service.Certificate());EXPECT_NE(service.Reason().find("group_time_budget"),std::string::npos);
}

// Diagnostic only: keep the existing native model, mathematical tolerances and
// ordinary 300-second engineering group budget. No clock is replaced and no
// callback sleeps. Record the path before choosing a cheaper deadline control.
template<class Owner> void ServiceLastCompositeSinkReachabilityDiagnostic() {
    NativeCompositeFixture<Owner> f(2000,false,64,false,true);auto p=ServicePlan(f);
    QJsonArray events;bool reachedLastFinal=false;
    const auto observe=[&](const char* stage,const NativeCompositeMeasurementRecord& record) {
        const double now=NativeTrainingWallTime();
        const auto finals=f.owner->NativeTrainingController().CompositeFinalGroupIds().size();
        const bool last=record.purpose==CompositeMeasurementPurpose::Final && record.consumed && finals==f.protocol.inputs.size();
        if(last && std::string(stage)=="after_consume")reachedLastFinal=true;
        events.append(QJsonObject{{"stage",QString::fromLatin1(stage)},{"wall",now},{"group_id",QString::fromStdString(record.groupId)},
            {"run_id",QString::fromStdString(record.logical.runId)},{"input_id",QString::fromStdString(record.logical.inputId)},
            {"purpose",int(record.purpose)},{"consumed",record.consumed},{"final_group_count",double(finals)},
            {"last_final",last},{"elapsed_from_group_start",now-record.startWall}});
    };
    p.beforeCompositeConsume=[&](const auto& record){observe("before_consume",record);};
    p.compositeSink=[&](const auto& record){observe("after_consume",record);};
    ServiceStart(f,p);ServiceTicks(f);const auto& service=f.owner->NativeTrainingController();
    QJsonArray groups;
    for(const auto& record:service.CompositeMeasurements())groups.append(QJsonObject{
        {"group_id",QString::fromStdString(record.groupId)},{"run_id",QString::fromStdString(record.logical.runId)},
        {"input_id",QString::fromStdString(record.logical.inputId)},{"purpose",int(record.purpose)},
        {"state",int(record.groupState)},{"reason",QString::fromStdString(record.reason)},{"consumed",record.consumed},
        {"start_wall",record.startWall},{"end_wall",record.endWall},{"elapsed",record.endWall-record.startWall},
        {"maximum_group_wall_seconds",record.maximumGroupWallSeconds},
        {"raw_trials",double(record.rawTrials.size())},{"sampled_frames",double(record.sampledFrames)}});
    const QJsonObject diagnostic{{"kind","native_composite_last_final_reachability"},{"schema_version",1},
        {"topology",NativeCompositeFixture<Owner>::branch?"Branch":"Classic"},
        {"declared_group_wall_seconds",p.composite->maximumGroupWallSeconds},{"contains_sleep",false},
        {"last_final_entered",reachedLastFinal},{"outcome",int(service.Outcome())},
        {"reason",QString::fromStdString(service.Reason())},{"groups",groups},{"callback_events",events},
        {"contains_evaluation_verdict",false}};
    if(const auto output=std::getenv("TIMELEARNER_COMPOSITE_OUTPUT")) {
        const auto base=QString::fromLocal8Bit(output)+"/deadline-reachability";
        Require(QDir().mkpath(base),"deadline_diagnostic_output_directory");
        QFile file(base+(NativeCompositeFixture<Owner>::branch?"/branch.json":"/classic.json"));
        Require(file.open(QIODevice::WriteOnly|QIODevice::NewOnly),"deadline_diagnostic_output_new_only");
        const auto bytes=QJsonDocument(diagnostic).toJson();
        Require(file.write(bytes)==bytes.size() && file.flush(),"deadline_diagnostic_output_write");
    }
    EXPECT_TRUE(reachedLastFinal)<<service.Reason();EXPECT_EQ(service.Outcome(),TrainingStatus::Exact)<<service.Reason();
    EXPECT_EQ(p.composite->maximumGroupWallSeconds,300.);EXPECT_TRUE(service.Certificate());
}
enum class MutableSinkStage { Raw,BeforeConsume,Composite };
template<class Owner> void ServiceMutableNthStop(MutableSinkStage stage) {
    NativeCompositeFixture<Owner> f(2000,false,64,false,true);auto p=ServicePlan(f);std::size_t seen=0;bool hit=false;
    if(stage==MutableSinkStage::Raw) {
        p.observationSink=[&,inside=0u](const NativeProbeResult&) mutable {
            ++seen;if(++inside==2){hit=true;f.owner->IsNeedToTrain=false;}
        };
    } else {
        const auto sink=[&,inside=0u](const NativeCompositeMeasurementRecord&) mutable {
            ++seen;if(++inside==2){hit=true;f.owner->IsNeedToTrain=false;}
        };
        if(stage==MutableSinkStage::BeforeConsume)p.beforeCompositeConsume=sink;else p.compositeSink=sink;
    }
    ServiceStart(f,p);ServiceTicks(f);const auto& service=f.owner->NativeTrainingController();
    EXPECT_TRUE(hit);EXPECT_EQ(seen,2u);EXPECT_EQ(service.Outcome(),TrainingStatus::ExternalStop);
    EXPECT_FALSE(service.Certificate());
}
template<class Owner> void ObsoleteActorCannotCancelForeignProbe() {
    {
    NativeCompositeFixture<Owner> f;const auto logical=f.Request(0,"old-owner","old-owner/1");
    f.attempt->StartMeasurement(logical,CompositeMeasurementPurpose::Reference,f.prototype,2.,300.,f.Time(),Wall());
    f.attempt->BeforeTick(f.Time(),Wall());ASSERT_EQ(f.owner->NativeProbeState(),NativeProbeStatus::Queued);
    f.owner->CancelNativeProbe("fixture_closes_old_trial");const auto old=f.owner->TakeNativeProbeResult();
    ASSERT_TRUE(old);ASSERT_TRUE(old->requestedSpecification);
    EXPECT_NE(old->status,NativeProbeStatus::Completed);EXPECT_TRUE(old->requiresFreshVerification);
    EXPECT_EQ(old->requestedSpecification->runId,"old-owner");
    auto foreign=f.prototype;foreign.specification.runId="separate-probe";foreign.specification.trialId="separate-probe/1";
    foreign.routing=f.protocol.routing;foreign.activeInput=0;foreign.inputId=f.protocol.inputs[0].id;
    foreign.protocolRevision=f.protocol.revision;foreign.baseModelRevision=f.Revision();
    foreign.readModelRevision=[&](){return f.Revision();};foreign.readFullModelRevision=foreign.readModelRevision;
    f.owner->QueueNativeProbe(foreign);f.attempt.reset();
    EXPECT_EQ(f.owner->NativeProbeState(),NativeProbeStatus::Queued);
    f.owner->CancelNativeProbe("fixture_closes_its_separate_probe");const auto result=f.owner->TakeNativeProbeResult();
    ASSERT_TRUE(result);ASSERT_TRUE(result->requestedSpecification);
    EXPECT_EQ(result->requestedSpecification->trialId,"separate-probe/1");
    }
    {
    NativeCompositeFixture<Owner> f(2000,false,64,false,true);auto p=ServicePlan(f);
    const auto original=p.probe.onPrepared;p.probe.onPrepared=[&](const auto& a,const auto& s){if(original)original(a,s);f.owner->IsNeedToTrain=false;};
    ServiceStart(f,p);ServiceTicks(f);ASSERT_EQ(f.owner->NativeTrainingController().ObservedPackets().size(),1u);
    const auto old=f.owner->NativeTrainingController().ObservedPackets()[0];ASSERT_TRUE(old.requestedSpecification);
    f.owner->Reset();auto foreign=p.probe;foreign.specification=*old.requestedSpecification;
    foreign.activeInput=0;foreign.inputId=f.protocol.inputs[0].id;foreign.baseModelRevision=f.Revision();
    foreign.readModelRevision=[&](){return f.Revision();};foreign.readFullModelRevision=foreign.readModelRevision;
    // Reset permits the same text IDs, but this is a new actual executor
    // creation. The old service hook must not cancel or consume that request.
    f.owner->QueueNativeProbe(foreign);
    NativeLearnerLifecycle::InterruptComposite(*f.owner,"fixture_obsolete_service_hook");
    EXPECT_EQ(f.owner->NativeProbeState(),NativeProbeStatus::Queued);
    f.owner->CancelNativeProbe("fixture_closes_reused_text_id_probe");const auto result=f.owner->TakeNativeProbeResult();
    ASSERT_TRUE(result);ASSERT_TRUE(result->requestedSpecification);
    EXPECT_EQ(result->requestedSpecification->trialId,old.requestedSpecification->trialId);
    }
}
template<class Owner> void ActorDestructorDoesNotNotifyApplication() {
    NativeCompositeFixture<Owner> f;std::size_t callbacks=0;const auto request=f.Request(0,"destructor","destructor/1");
    f.attempt->StartMeasurement(request,CompositeMeasurementPurpose::Reference,f.prototype,2.,300.,f.Time(),Wall(),{},{},
        [&](const auto&){++callbacks;});
    f.attempt->BeforeTick(f.Time(),Wall());ASSERT_EQ(f.owner->NativeProbeState(),NativeProbeStatus::Queued);
    f.attempt.reset();EXPECT_EQ(callbacks,0u);EXPECT_NE(f.owner->NativeProbeState(),NativeProbeStatus::Queued);
}
template<class Owner> void ServicePartialReset(bool useDefault) {
    NativeCompositeFixture<Owner> f(2000,false,64,false,true);auto p=ServicePlan(f);ServiceStart(f,p);
    bool interrupted=false;
    for(std::size_t ticks=0;ticks<4000 && !interrupted;++ticks) {
        f.model->Calculate();f.environment->IncreaseModelTimeByStep();
        if(f.rawSamples) {interrupted=true;if(useDefault)f.owner->Default();else f.owner->Reset();}
    }
    EXPECT_TRUE(interrupted);const auto& service=f.owner->NativeTrainingController();
    EXPECT_EQ(service.State(),NativeTrainingState::Idle);EXPECT_FALSE(service.Certificate());
    if(useDefault){EXPECT_TRUE(service.CompositeSourceBinding().isEmpty());EXPECT_TRUE(service.CompositeMeasurements().empty());}
    else {EXPECT_FALSE(service.CompositeSourceBinding().isEmpty());ASSERT_EQ(service.CompositeMeasurements().size(),1u);
        EXPECT_FALSE(service.CompositeMeasurements().back().consumed);EXPECT_GT(service.CompositeMeasurements().back().sampledFrames,0u);}
}
template<class Owner> void ServiceRetarget() {
    NativeCompositeFixture<Owner> f(2000,false,64,false,true);auto p=ServicePlan(f);ServiceStart(f,p);
    for(std::size_t ticks=0;ticks<4000 && !f.rawSamples;++ticks){f.model->Calculate();f.environment->IncreaseModelTimeByStep();}
    ASSERT_GT(f.rawSamples,0u);auto target=f.owner->InputPattern.GetData();target(1,0)+=.01;
    f.owner->InputPattern=target;const auto& service=f.owner->NativeTrainingController();
    EXPECT_EQ(service.Outcome(),TrainingStatus::InvalidModel);EXPECT_FALSE(service.References());EXPECT_FALSE(service.Certificate());
    EXPECT_TRUE(service.CompositeSourceBinding().isEmpty());EXPECT_TRUE(service.CompositeMeasurements().empty());
}
template<class Owner> void ServicePrimaryBudget() {
    NativeCompositeFixture<Owner> f(2000,false,64,false,true);auto p=ServicePlan(f);p.composite->maximumTotalPrimaryBytes=1;
    ServiceStart(f,p);ServiceTicks(f);const auto& service=f.owner->NativeTrainingController();
    EXPECT_EQ(service.Outcome(),TrainingStatus::BudgetExhausted);EXPECT_EQ(f.preparations,0u);EXPECT_EQ(f.rawSamples,0u);
    EXPECT_TRUE(service.CompositeMeasurements().empty());EXPECT_FALSE(service.Certificate());
}
}
TEST(NativeCompositeService,ClassicCalculateMode0Exact){ServiceExact<NNeuronTimeLearner>(0);}
TEST(NativeCompositeService,ClassicCalculateMode1Exact){ServiceExact<NNeuronTimeLearner>(1);}
TEST(NativeCompositeService,BranchCalculateMode0Exact){ServiceExact<NNeuronTimeLearnerBranch>(0);}
TEST(NativeCompositeService,BranchCalculateMode1Exact){ServiceExact<NNeuronTimeLearnerBranch>(1);}
TEST(NativeCompositeService,ClassicDefaultSyncOutsideTolerance){ServiceDefaultSync<NNeuronTimeLearner>();}
TEST(NativeCompositeService,BranchDefaultSyncOutsideTolerance){ServiceDefaultSync<NNeuronTimeLearnerBranch>();}
TEST(NativeCompositeService,ClassicWarmResetPreservesInitialFamilyAndC0){ServiceWarmReset<NNeuronTimeLearner>();}
TEST(NativeCompositeService,BranchWarmResetPreservesInitialFamilyAndC0){ServiceWarmReset<NNeuronTimeLearnerBranch>();}
TEST(NativeCompositeService,ClassicSetterStopBeforeFinalConsume){ServiceStopBeforeConsume<NNeuronTimeLearner>(true);}
TEST(NativeCompositeService,BranchSetterStopBeforeFinalConsume){ServiceStopBeforeConsume<NNeuronTimeLearnerBranch>(true);}
TEST(NativeCompositeService,ClassicDirectDataStopBeforeFinalConsume){ServiceStopBeforeConsume<NNeuronTimeLearner>(false);}
TEST(NativeCompositeService,BranchDirectDataStopBeforeFinalConsume){ServiceStopBeforeConsume<NNeuronTimeLearnerBranch>(false);}
TEST(NativeCompositeService,ClassicPreparedStopHasSingleRawResult){ServicePreparedStop<NNeuronTimeLearner>();}
TEST(NativeCompositeService,BranchPreparedStopHasSingleRawResult){ServicePreparedStop<NNeuronTimeLearnerBranch>();}
TEST(NativeCompositeService,ClassicCancelledSinkThrowIsSingleAttempt){ServicePreparedSinkAction<NNeuronTimeLearner>(RawSinkAction::Throw);}
TEST(NativeCompositeService,BranchCancelledSinkThrowIsSingleAttempt){ServicePreparedSinkAction<NNeuronTimeLearnerBranch>(RawSinkAction::Throw);}
TEST(NativeCompositeService,ClassicCancelledSinkResetDoesNotFinishOldControl){ServicePreparedSinkAction<NNeuronTimeLearner>(RawSinkAction::Reset);}
TEST(NativeCompositeService,BranchCancelledSinkResetDoesNotFinishOldControl){ServicePreparedSinkAction<NNeuronTimeLearnerBranch>(RawSinkAction::Reset);}
TEST(NativeCompositeService,ClassicCancelledSinkDefaultCannotReviveFamily){ServicePreparedSinkAction<NNeuronTimeLearner>(RawSinkAction::Default);}
TEST(NativeCompositeService,BranchCancelledSinkDefaultCannotReviveFamily){ServicePreparedSinkAction<NNeuronTimeLearnerBranch>(RawSinkAction::Default);}
TEST(NativeCompositeService,ClassicCancelledSinkRetargetCannotBeOverwritten){ServicePreparedSinkAction<NNeuronTimeLearner>(RawSinkAction::Retarget);}
TEST(NativeCompositeService,BranchCancelledSinkRetargetCannotBeOverwritten){ServicePreparedSinkAction<NNeuronTimeLearnerBranch>(RawSinkAction::Retarget);}
TEST(NativeCompositeService,ClassicRecursiveStopDoesNotRepeatRawDelivery){ServicePreparedSinkAction<NNeuronTimeLearner>(RawSinkAction::RecursiveStop);}
TEST(NativeCompositeService,BranchRecursiveStopDoesNotRepeatRawDelivery){ServicePreparedSinkAction<NNeuronTimeLearnerBranch>(RawSinkAction::RecursiveStop);}
TEST(NativeCompositeService,ClassicWarmDoesNotReplayCancelledRaw){ServiceWarmDoesNotReplayCancelledRaw<NNeuronTimeLearner>();}
TEST(NativeCompositeService,BranchWarmDoesNotReplayCancelledRaw){ServiceWarmDoesNotReplayCancelledRaw<NNeuronTimeLearnerBranch>();}
TEST(NativeCompositeService,ClassicNormalSinkThrowStopsBeforeConsume){ServiceNormalSink<NNeuronTimeLearner>(false);}
TEST(NativeCompositeService,BranchNormalSinkThrowStopsBeforeConsume){ServiceNormalSink<NNeuronTimeLearnerBranch>(false);}
TEST(NativeCompositeService,ClassicNormalSinkResetHasNoStaleContinuation){ServiceNormalSink<NNeuronTimeLearner>(true);}
TEST(NativeCompositeService,BranchNormalSinkResetHasNoStaleContinuation){ServiceNormalSink<NNeuronTimeLearnerBranch>(true);}
TEST(NativeCompositeService,ClassicInvalidActualPacketStillReachesSink){ServiceInvalidRawStillDelivered<NNeuronTimeLearner>();}
TEST(NativeCompositeService,BranchInvalidActualPacketStillReachesSink){ServiceInvalidRawStillDelivered<NNeuronTimeLearnerBranch>();}
TEST(NativeCompositeService,ClassicSlowSinkCannotCrossRealDeadlineIntoConsume){ServiceSlowRawSinkUsesRealDeadline<NNeuronTimeLearner>();}
TEST(NativeCompositeService,BranchSlowSinkCannotCrossRealDeadlineIntoConsume){ServiceSlowRawSinkUsesRealDeadline<NNeuronTimeLearnerBranch>();}
TEST(NativeCompositeService,ClassicObsoleteActorCannotCancelForeignProbe){ObsoleteActorCannotCancelForeignProbe<NNeuronTimeLearner>();}
TEST(NativeCompositeService,BranchObsoleteActorCannotCancelForeignProbe){ObsoleteActorCannotCancelForeignProbe<NNeuronTimeLearnerBranch>();}
TEST(NativeCompositeService,ClassicDestructorDoesNotNotifyApplication){ActorDestructorDoesNotNotifyApplication<NNeuronTimeLearner>();}
TEST(NativeCompositeService,BranchDestructorDoesNotNotifyApplication){ActorDestructorDoesNotNotifyApplication<NNeuronTimeLearnerBranch>();}
TEST(NativeCompositeService,ClassicC0MutationCannotPreventCancelledTerminalization){ServiceCancelWithChangedC0StillTerminalizes<NNeuronTimeLearner>();}
TEST(NativeCompositeService,BranchC0MutationCannotPreventCancelledTerminalization){ServiceCancelWithChangedC0StillTerminalizes<NNeuronTimeLearnerBranch>();}
TEST(NativeCompositeService,ClassicBeforeConsumeDefaultUsesStableRecord){ServiceRecordSinkLifetime<NNeuronTimeLearner>(false,false);}
TEST(NativeCompositeService,BranchBeforeConsumeDefaultUsesStableRecord){ServiceRecordSinkLifetime<NNeuronTimeLearnerBranch>(false,false);}
TEST(NativeCompositeService,ClassicBeforeConsumeThrowStopsWithoutCertificate){ServiceRecordSinkLifetime<NNeuronTimeLearner>(false,true);}
TEST(NativeCompositeService,BranchBeforeConsumeThrowStopsWithoutCertificate){ServiceRecordSinkLifetime<NNeuronTimeLearnerBranch>(false,true);}
TEST(NativeCompositeService,ClassicCompositeSinkDefaultUsesStableRecord){ServiceRecordSinkLifetime<NNeuronTimeLearner>(true,false);}
TEST(NativeCompositeService,BranchCompositeSinkDefaultUsesStableRecord){ServiceRecordSinkLifetime<NNeuronTimeLearnerBranch>(true,false);}
TEST(NativeCompositeService,ClassicLastCompositeSinkThrowCannotPublishExact){ServiceRecordSinkLifetime<NNeuronTimeLearner>(true,true);}
TEST(NativeCompositeService,BranchLastCompositeSinkThrowCannotPublishExact){ServiceRecordSinkLifetime<NNeuronTimeLearnerBranch>(true,true);}
TEST(NativeCompositeService,ClassicLastCompositeSinkCannotCrossRealGroupDeadline){ServiceLastCompositeSinkUsesRealGroupDeadline<NNeuronTimeLearner>();}
TEST(NativeCompositeService,BranchLastCompositeSinkCannotCrossRealGroupDeadline){ServiceLastCompositeSinkUsesRealGroupDeadline<NNeuronTimeLearnerBranch>();}
TEST(NativeCompositeDeadlineDiagnostic,ClassicUnchangedLastFinalReachability){ServiceLastCompositeSinkReachabilityDiagnostic<NNeuronTimeLearner>();}
TEST(NativeCompositeDeadlineDiagnostic,BranchUnchangedLastFinalReachability){ServiceLastCompositeSinkReachabilityDiagnostic<NNeuronTimeLearnerBranch>();}
TEST(NativeCompositeService,ClassicMutableRawSinkStopsOnSecondActualPacket){ServiceMutableNthStop<NNeuronTimeLearner>(MutableSinkStage::Raw);}
TEST(NativeCompositeService,BranchMutableRawSinkStopsOnSecondActualPacket){ServiceMutableNthStop<NNeuronTimeLearnerBranch>(MutableSinkStage::Raw);}
TEST(NativeCompositeService,ClassicMutableBeforeConsumeStopsOnSecondActualGroup){ServiceMutableNthStop<NNeuronTimeLearner>(MutableSinkStage::BeforeConsume);}
TEST(NativeCompositeService,BranchMutableBeforeConsumeStopsOnSecondActualGroup){ServiceMutableNthStop<NNeuronTimeLearnerBranch>(MutableSinkStage::BeforeConsume);}
TEST(NativeCompositeService,ClassicMutableCompositeSinkStopsOnSecondActualGroup){ServiceMutableNthStop<NNeuronTimeLearner>(MutableSinkStage::Composite);}
TEST(NativeCompositeService,BranchMutableCompositeSinkStopsOnSecondActualGroup){ServiceMutableNthStop<NNeuronTimeLearnerBranch>(MutableSinkStage::Composite);}
TEST(NativeCompositeService,ClassicResetPreservesPartialEvidence){ServicePartialReset<NNeuronTimeLearner>(false);}
TEST(NativeCompositeService,BranchResetPreservesPartialEvidence){ServicePartialReset<NNeuronTimeLearnerBranch>(false);}
TEST(NativeCompositeService,ClassicDefaultInvalidatesSourceFamily){ServicePartialReset<NNeuronTimeLearner>(true);}
TEST(NativeCompositeService,BranchDefaultInvalidatesSourceFamily){ServicePartialReset<NNeuronTimeLearnerBranch>(true);}
TEST(NativeCompositeService,ClassicRetargetInvalidatesSourceFamily){ServiceRetarget<NNeuronTimeLearner>();}
TEST(NativeCompositeService,BranchRetargetInvalidatesSourceFamily){ServiceRetarget<NNeuronTimeLearnerBranch>();}
TEST(NativeCompositeService,ClassicPrimaryBudgetStopsBeforeQueue){ServicePrimaryBudget<NNeuronTimeLearner>();}
TEST(NativeCompositeService,BranchPrimaryBudgetStopsBeforeQueue){ServicePrimaryBudget<NNeuronTimeLearnerBranch>();}

namespace {
template<class Owner> ConfiguredNativeTraining CompositeCold(NativeCompositeFixture<Owner>& f) {
    const auto p=ServicePlan(f);ConfiguredNativeTraining c;c.model=f.modelSpec;c.stimulusProfile=*f.protocol.stimulusProfile;
    c.runId="cold6-native-service";c.protocolRevision=f.protocol.revision;c.sampleId=f.protocol.sampleId;
    c.duration=f.prototype.specification.end;c.maximumSampleGap=f.protocol.maximumSampleGap;c.minimumAmplitude=f.protocol.minimumAmplitude;
    c.maximumSamples=f.prototype.specification.maximumSamples;c.peakSelection=PeakSelectionPolicy::IsolatedWindow;
    for(const auto& w:f.protocol.compositeMeasurement->inputWindows)c.windows.emplace_back(w.beginOffset,w.endOffset);
    c.search=p.search;c.search.runId=c.runId;c.search.initialModelRevision.clear();c.search.initialModelEpoch=0;
    c.maximumReferenceProbes=p.maximumReferenceProbes;c.maximumInvalidReferenceProbes=p.maximumInvalidReferenceProbes;
    c.maximumModelSeconds=p.maximumModelSeconds;c.maximumWallSeconds=p.maximumWallSeconds;c.composite=p.composite;return c;
}
void SaveColdEnvelopeWire(bool branch,const std::string& stage,const QJsonObject& object) {
    const auto output=std::getenv("TIMELEARNER_COMPOSITE_OUTPUT");if(!output)return;
    const auto directory=QString::fromLocal8Bit(output)+"/"+(branch?"branch-cold6-envelope/":"classic-cold6-envelope/")+QString::fromStdString(stage);
    Require(QDir().mkpath(directory),"cold_envelope_output_directory");QFile file(directory+"/producer-wire.json");
    Require(file.open(QIODevice::WriteOnly|QIODevice::NewOnly),"cold_envelope_output_new_only");
    const auto bytes=QJsonDocument(object).toJson(QJsonDocument::Compact);Require(file.write(bytes)==bytes.size() && file.flush(),"cold_envelope_output_write");
}
template<class Owner> void ColdAndProtocolRoundtrip() {
    NativeCompositeFixture<Owner> f(2000,false,64,false,true);const auto c=CompositeCold(f);
    const auto wire=EncodeConfiguredNativeTraining(c);EXPECT_EQ(wire["schema_version"].toInt(),6);
    SaveColdEnvelopeWire(NativeCompositeFixture<Owner>::branch,"original-roundtrip",wire);
    ASSERT_TRUE(wire.value("base_schema_version").isDouble());ASSERT_EQ(wire.value("base_schema_version"),QJsonValue(1));
    EXPECT_EQ(EncodeConfiguredNativeTraining(DecodeConfiguredNativeTraining(wire)),wire);
    const auto bytes=QJsonDocument(wire).toJson(QJsonDocument::Compact);
    EXPECT_EQ(EncodeConfiguredNativeTraining(ParseConfiguredNativeTraining(bytes.toStdString())),wire);
    const auto protocol=MakeConfiguredNativeTrainingPlan(c).protocol;const auto encoded=EncodeVerificationProtocol(protocol);
    EXPECT_EQ(DecodeVerificationProtocol(encoded),protocol);EXPECT_EQ(encoded["schema_version"].toInt(),4);
    EXPECT_EQ(CompositeTrainingProtocolBinding(protocol),CompositeTrainingProtocolBinding(DecodeVerificationProtocol(encoded)));
    auto bad=wire;auto policy=bad["composite_measurement"].toObject();auto limits=policy["attempt_limits"].toObject();
    limits["maximum_groups"]=true;policy["attempt_limits"]=limits;bad["composite_measurement"]=policy;
    EXPECT_THROW(DecodeConfiguredNativeTraining(bad),std::invalid_argument);
    bad=wire;bad["base_schema_version"]=5;EXPECT_THROW(DecodeConfiguredNativeTraining(bad),std::invalid_argument);
    bad=wire;bad["schema_version"]=1;bad.remove("base_schema_version");EXPECT_THROW(DecodeConfiguredNativeTraining(bad),std::invalid_argument);
    auto source=wire["stimulus_profile"].toObject();source["use_transit_signal"]=true;bad=wire;bad["stimulus_profile"]=source;
    EXPECT_THROW(DecodeConfiguredNativeTraining(bad),std::invalid_argument);
    auto wrong=encoded;wrong["schema_version"]=3;EXPECT_THROW(DecodeVerificationProtocol(wrong),std::invalid_argument);
    wrong=encoded;auto geometry=wrong["composite_measurement"].toObject();geometry["unused"]=0;wrong["composite_measurement"]=geometry;
    EXPECT_THROW(DecodeVerificationProtocol(wrong),std::invalid_argument);
}
template<class Owner> void ColdEnvelopeAllBaseSchemasHaveOwningNumbers() {
    NativeCompositeFixture<Owner> f(2000,false,64,false,true);const auto original=CompositeCold(f);
    for(int schema=1;schema<=4;++schema) {
        SCOPED_TRACE(schema);auto c=original;
        if(schema==2)c.search.n0CandidateRepeats=2;
        if(schema>=3){c.recordCapacitanceHistory=true;c.capacitanceMaximumRelativeChange=.2;}
        if(schema==4){c.search.capacitanceSearch=CapacitanceSearchPolicy{};c.search.maximumCandidatesPerInput=8;}
        // Only the declared cold policy changes. No C0 or response is invented:
        // these are actual model-backed encoder/decoder checks, not training.
        auto flat=c;flat.composite.reset();const auto flatWire=EncodeConfiguredNativeTraining(flat);
        ASSERT_EQ(flatWire.value("schema_version"),QJsonValue(schema));
        const auto wire=EncodeConfiguredNativeTraining(c);SaveColdEnvelopeWire(NativeCompositeFixture<Owner>::branch,"base-"+std::to_string(schema),wire);
        ASSERT_TRUE(wire.value("base_schema_version").isDouble());ASSERT_EQ(wire.value("base_schema_version"),QJsonValue(schema));
        EXPECT_EQ(wire.value("schema_version"),QJsonValue(6));EXPECT_TRUE(wire.value("record_spikes").isBool());
        auto actualFlat=wire;actualFlat.remove("base_schema_version");actualFlat.remove("composite_measurement");actualFlat["schema_version"]=schema;
        EXPECT_EQ(actualFlat,flatWire); // The envelope must preserve EVERY original flat field.
        EXPECT_EQ(EncodeConfiguredNativeTraining(DecodeConfiguredNativeTraining(wire)),wire);
        const auto bytes=QJsonDocument(wire).toJson(QJsonDocument::Compact);
        EXPECT_EQ(EncodeConfiguredNativeTraining(ParseConfiguredNativeTraining(bytes.toStdString())),wire);
        for(const auto& invalid:{QJsonValue(true),QJsonValue(false),QJsonValue(QString::number(schema)),QJsonValue(QJsonValue::Null)}) {
            auto bad=wire;bad["base_schema_version"]=invalid;
            EXPECT_THROW(DecodeConfiguredNativeTraining(bad),std::invalid_argument);
            EXPECT_THROW(ParseConfiguredNativeTraining(QJsonDocument(bad).toJson(QJsonDocument::Compact).toStdString()),std::invalid_argument);
        }
    }
}
template<class Owner> void ColdAutostart(int mode) {
    NativeCompositeFixture<Owner> f(2000,false,64,false,true);const auto c=CompositeCold(f);f.attempt.reset();
    // The production setter intentionally refuses ControllerVersion changes
    // while a native model is owned. Start a real cold owner before opting in.
    f.owner->Default();f.owner->SetGlobalTimeStep(2000);f.owner->EnablePostTrainTuning=false;
    f.owner->AutoCalibrateFixedLTZThreshold=false;f.owner->IsNeedToTrain=false;
    f.owner->CalculateMode=mode;f.owner->ControllerConfiguration=QJsonDocument(EncodeConfiguredNativeTraining(c)).toJson(QJsonDocument::Compact).toStdString();
    f.owner->ControllerVersion=2;ASSERT_EQ(f.owner->ControllerVersion.GetData(),2);
    f.owner->Build();ASSERT_TRUE(f.owner->IsReady());f.model->Init();f.model->Reset();
    ASSERT_TRUE(f.owner->IsInit());ASSERT_TRUE(f.owner->ConfiguredModelInitialized.GetData());
    std::size_t raw=0,groups=0;ConfiguredNativeEvidenceSinks sinks;
    sinks.onPrepared=[&](const auto&,const auto&){++raw;};sinks.onComposite=[&](const auto&){++groups;};
    f.owner->SetConfiguredNativeEvidenceSinks(sinks);f.owner->IsNeedToTrain=true;ServiceTicks(f);
    const auto& service=f.owner->NativeTrainingController();ASSERT_EQ(service.Outcome(),TrainingStatus::Exact)<<service.Reason();
    ASSERT_TRUE(service.Certificate());EXPECT_EQ(service.Plan().protocol.schemaVersion,4u);EXPECT_EQ(raw,4*groups);
    EXPECT_EQ(groups,service.CompositeGroups());EXPECT_EQ(raw,service.CompositeNativeProbes());
}
template<class Owner> void ActualDimensions(std::size_t n) {
    NativeCompositeFixture<Owner> f(2000,false,4,false,true,false,n,7200.);const auto groupLimit=(f.prototype.specification.end+.02)*(n+2)+.1;
    f.Run(f.Request(n-1,"dimensions","dimensions/last"),CompositeMeasurementPurpose::Reference,{},{},groupLimit,6000.);
    ASSERT_TRUE(f.attempt->Group());const auto& group=*f.attempt->Group();
    EXPECT_EQ(group.sourceIsi.size(),n);EXPECT_EQ(group.packets.size(),n+2);EXPECT_EQ(f.preparations,n+2);
    EXPECT_EQ(f.attempt->IssuedNativeProbes(),n+2);EXPECT_EQ(f.attempt->RetainedSamples(),f.rawSamples);
    ASSERT_TRUE(f.attempt->Selection())<<f.attempt->RejectionReason();
    EXPECT_NE(f.attempt->Selection()->status,NativeDeclaredWindowBasinStatus::Rejected);
    MatchedOmissionPrimary primary;std::vector<QString> paths;std::vector<const MatchedOmissionTrace*> traces{&group.witness.fullBefore};
    for(const auto& t:group.witness.omitEachInput)traces.push_back(&t);traces.push_back(&group.witness.fullAfter);
    for(std::size_t i=0;i<traces.size();++i){const auto path=QString("dimension-%1.csv").arg(qulonglong(i));paths.push_back(path);
        primary.emplace(path,EncodeMatchedOmissionPrimaryTrace(*traces[i],group.packets[i]));}
    EXPECT_NO_THROW(DecodeMatchedOmissionEvidence(EncodeMatchedOmissionEvidence(group,paths,primary),primary));
    if(f.attempt->Selection()->status==NativeDeclaredWindowBasinStatus::CausalityRejected) {
        EXPECT_FALSE(f.attempt->Measurement());EXPECT_FALSE(f.attempt->Selection()->geometry);EXPECT_FALSE(f.attempt->Selection()->reasons.empty());return;
    }
    ASSERT_TRUE(f.attempt->Selection()->geometry);const auto& selected=*f.attempt->Selection()->geometry;
    for(const auto& candidate:selected.candidates)EXPECT_EQ(candidate.controls.size(),n);
    if(selected.validity==DeclaredWindowBasinValidity::Valid && f.attempt->Selection()->status==NativeDeclaredWindowBasinStatus::Completed) {
        ASSERT_TRUE(f.attempt->Measurement());ASSERT_TRUE(selected.measuredMaximum);
        EXPECT_GE(selected.measuredMaximum->time,*f.attempt->Selection()->actualAssignedOnset);
    } else {EXPECT_FALSE(f.attempt->Measurement());EXPECT_FALSE(f.attempt->RejectionReason().empty());}
    // This is dimension/context/plumbing coverage, never a convergence claim.
}
}
TEST(NativeCompositeDeclarations,ClassicCold6AndProtocol4StrictRoundtrip){ColdAndProtocolRoundtrip<NNeuronTimeLearner>();}
TEST(NativeCompositeDeclarations,BranchCold6AndProtocol4StrictRoundtrip){ColdAndProtocolRoundtrip<NNeuronTimeLearnerBranch>();}
TEST(NativeCompositeDeclarations,ClassicCold6AllBaseSchemasKeepNumericTypeThroughSerializedBytes){ColdEnvelopeAllBaseSchemasHaveOwningNumbers<NNeuronTimeLearner>();}
TEST(NativeCompositeDeclarations,BranchCold6AllBaseSchemasKeepNumericTypeThroughSerializedBytes){ColdEnvelopeAllBaseSchemasHaveOwningNumbers<NNeuronTimeLearnerBranch>();}
TEST(NativeCompositeAutostart,ClassicCalculateMode0){ColdAutostart<NNeuronTimeLearner>(0);}
TEST(NativeCompositeAutostart,ClassicCalculateMode1){ColdAutostart<NNeuronTimeLearner>(1);}
TEST(NativeCompositeAutostart,BranchCalculateMode0){ColdAutostart<NNeuronTimeLearnerBranch>(0);}
TEST(NativeCompositeAutostart,BranchCalculateMode1){ColdAutostart<NNeuronTimeLearnerBranch>(1);}
TEST(NativeCompositeDimensions,ClassicN4ActualLastInput){ActualDimensions<NNeuronTimeLearner>(4);}
TEST(NativeCompositeDimensions,BranchN4ActualLastInput){ActualDimensions<NNeuronTimeLearnerBranch>(4);}
TEST(NativeCompositeDimensions,ClassicN6ActualLastInput){ActualDimensions<NNeuronTimeLearner>(6);}
TEST(NativeCompositeDimensions,BranchN6ActualLastInput){ActualDimensions<NNeuronTimeLearnerBranch>(6);}

namespace {
void RebindArchive(QJsonObject& object){object.remove("artifact_document_sha256");object["artifact_document_sha256"]=NmsdkTools::CanonicalModelDataSha256(object);}
void SaveCompositeArchive(const NativeCompositeArchiveDocument& archive,const char* name) {
    const auto output=std::getenv("TIMELEARNER_COMPOSITE_OUTPUT");if(!output)return;const auto base=QString::fromLocal8Bit(output)+"/"+name;
    const auto write=[&](const QString& path,const QByteArray& bytes){const auto slash=path.lastIndexOf('/');Require(QDir().mkpath(path.left(slash)),"composite_archive_output_directory");
        QFile file(path);Require(file.open(QIODevice::WriteOnly|QIODevice::NewOnly),"composite_archive_output_new_only");
        Require(file.write(bytes)==bytes.size() && file.flush(),"composite_archive_output_write");};
    write(base+"/composite-measurements/index.json",QJsonDocument(archive.document).toJson());
    for(const auto& [path,bytes]:archive.primary)write(base+"/"+path,bytes);
    const auto records=archive.document["records"].toArray();for(int i=0;i<records.size();++i)
        write(base+QString("/composite-measurements/group-%1.json").arg(i+1,6,10,QLatin1Char('0')),QJsonDocument(records[i].toObject()).toJson());
}
template<class Owner> void SaveCompositeBoundary(NativeCompositeFixture<Owner>& f,const char* name,std::optional<std::size_t> coreEpoch={}) {
    const auto output=std::getenv("TIMELEARNER_COMPOSITE_OUTPUT");if(!output)return;const auto base=QString::fromLocal8Bit(output)+"/"+name;
    Require(QDir().mkpath(base),"composite_boundary_output_directory");const auto write=[&](const char* name,const QJsonObject& data) {
        QFile file(base+"/"+name);Require(file.open(QIODevice::WriteOnly|QIODevice::NewOnly),"composite_boundary_output_new_only");
        const auto bytes=QJsonDocument(data).toJson();Require(file.write(bytes)==bytes.size() && file.flush(),"composite_boundary_output_write");};
    const auto neuron=f.owner->template GetComponentL<NPulseNeuron>("Neuron",true);
    const auto dataset=f.owner->template GetComponentL<NDatasetMatrix>("DatasetMatrix",true);
    const auto generator=dataset->template GetComponentL<NPulseGeneratorTransit>("Generator1",true);
    const auto snapshot=NmsdkTools::ExportPhysicalGraphForEdit(neuron.Get(),{{&generator->Output,"burst"}});
    QJsonArray parameters;for(const auto& p:f.owner->ReadNativeParameters())parameters.append(QJsonObject{
        {"length",p.length},{"synapses",p.synapses},{"resistance",p.resistance}});
    const auto& service=f.owner->NativeTrainingController();
    if(service.Plan().protocol.schemaVersion==4) {
        write("initial-configuration.json",service.CompositeInitialConfiguration());
        write("runtime-plan.json",EncodeCompositeRuntimePlan(service.Plan()));
    } else if(service.Plan().protocol.schemaVersion==5) {
        write("initial-configuration.json",service.CompositeInitialConfiguration());
        // The successfully started service owns both documents. Manual actors
        // without a service5 plan deliberately do not acquire these files.
        write("runtime-plan.json",EncodeCandidateWindowRuntimePlan(service.Plan()));
    }
    QJsonObject boundary{
        {"kind","native_composite_fixture_actual_boundary"},{"schema_version",1},{"neuron",snapshot},
        {"dataset",NmsdkTools::ExportDatasetSnapshot(dataset.Get())},{"actual_inputs",parameters},
        {"model_revision",QString::fromStdString(f.Revision())},{"model_epoch",double(service.ModelEpoch())},
        {"optional_C0_state",f.owner->OwnedNativeCapacitanceState().isEmpty()?QJsonValue(QJsonValue::Null):QJsonValue(f.owner->OwnedNativeCapacitanceState())}};
    if(coreEpoch){boundary["model_epoch"]=double(*coreEpoch);boundary["model_epoch_scope"]="typed_core_controller";}
    write("after-model.json",boundary);
    QJsonArray references;if(service.References())for(const auto& ref:service.References()->Inputs())references.append(QJsonObject{
        {"input_id",QString::fromStdString(ref.id)},{"group_id",QString::fromStdString(ref.measurementGroupId)},
        {"semantic_proof_id",QString::fromStdString(ref.semanticProofId)},{"raw_potential",ref.rawPotential}});
    QJsonObject math{{"kind","native_composite_fixture_boundary_math"},{"schema_version",1},
        {"reference_complete",bool(service.References())},{"references",references},{"outcome",TrainingStatusName(service.Outcome())},
        {"reason",QString::fromStdString(service.Reason())},{"certificate",service.Certificate()?QJsonValue(EncodeTrainingCertificate(*service.Certificate())):QJsonValue(QJsonValue::Null)}};
    if(coreEpoch)math["scope"]="inactive_native_service_not_the_typed_core";
    write("boundary-math.json",math);
}
template<class Owner> QJsonObject& ActualServiceCertificateData(){static QJsonObject data;return data;}
template<class Owner> const NativeCompositeArchiveDocument& ActualServiceArchive() {
    // One real native service execution per topology/process. Later adversarial
    // cases replay immutable exported data; they do not synthesize waveforms.
    static std::optional<NativeCompositeArchiveDocument> archive;if(!archive) {
        NativeCompositeFixture<Owner> f(2000,false,64,false,true);ServiceStart(f,ServicePlan(f));ServiceTicks(f);
        const auto& service=f.owner->NativeTrainingController();Require(service.Outcome()==TrainingStatus::Exact,service.Reason().c_str());
        ActualServiceCertificateData<Owner>()=EncodeTrainingCertificate(*service.Certificate());
        archive=EncodeNativeCompositeTrainingArchive(service);const auto* name=NativeCompositeFixture<Owner>::branch?"branch-service":"classic-service";
        SaveCompositeArchive(*archive,name);SaveCompositeBoundary(f,name);
    }return *archive;
}
template<class Owner> void ArchiveRoundtrip() {
    const auto& archive=ActualServiceArchive<Owner>();const auto decoded=DecodeNativeCompositeTrainingArchive(archive.document,[&](const QString& path){return archive.primary.at(path);});
    EXPECT_EQ(decoded.Document(),archive.document);EXPECT_EQ(decoded.ReferenceGroups().size(),2u);EXPECT_EQ(decoded.FinalGroups().size(),2u);
    EXPECT_EQ(decoded.Records().size(),archive.document["records"].toArray().size());
    const auto bytes=QJsonDocument(archive.document).toJson(QJsonDocument::Compact);EXPECT_NO_THROW(DecodeNativeCompositeTrainingArchive(bytes));
}
void MutateFirstRecord(QJsonObject& archive,const std::function<void(QJsonObject&)>& change) {
    auto records=archive["records"].toArray();auto record=records[0].toObject();change(record);records[0]=record;archive["records"]=records;RebindArchive(archive);
}
void ExpectArchiveReject(const std::function<void(QJsonObject&)>& change) {
    auto artifact=ActualServiceArchive<NNeuronTimeLearner>().document;change(artifact);EXPECT_THROW(DecodeNativeCompositeTrainingArchive(artifact),std::invalid_argument);
}
void ArchiveRename() {
    const auto& source=ActualServiceArchive<NNeuronTimeLearner>();auto renamed=source.document;auto records=renamed["records"].toArray();std::map<QString,QString> names;
    for(int i=0;i<records.size();++i){auto record=records[i].toObject();auto raw=record["raw_trials"].toArray();auto native=record["native_group"].toObject();auto traces=native["traces"].toArray();
        for(int j=0;j<raw.size();++j){auto item=raw[j].toObject();auto ref=item["primary_ref"].toObject();const auto old=ref["relative_path"].toString();const auto name="renamed/"+old;
            names.emplace(name,old);ref["relative_path"]=name;item["primary_ref"]=ref;raw[j]=item;auto trace=traces[j].toObject();trace["relative_path"]=name;traces[j]=trace;}
        record["raw_trials"]=raw;native["traces"]=traces;record["native_group"]=native;records[i]=record;}
    renamed["records"]=records;RebindArchive(renamed);EXPECT_NE(renamed["artifact_document_sha256"],source.document["artifact_document_sha256"]);
    const auto decoded=DecodeNativeCompositeTrainingArchive(renamed,[&](const QString& name){return source.primary.at(names.at(name));});
    ASSERT_EQ(decoded.Records().size(),source.document["records"].toArray().size());for(int i=0;i<records.size();++i)
        EXPECT_EQ(QString::fromStdString(decoded.Records()[i].semanticProofId),records[i].toObject()["measurement"].toObject()["semantic_proof_id"].toString());
}
void PartialArchive() {
    NativeCompositeFixture<NNeuronTimeLearner> f(2000,false,64,false,true);ServiceStart(f,ServicePlan(f));bool stopped=false;
    ServiceTicks(f,[&](){if(f.rawSamples && !stopped){stopped=true;f.owner->IsNeedToTrain.SetDataDirect(false);}});
    ASSERT_EQ(f.owner->NativeTrainingController().Outcome(),TrainingStatus::ExternalStop);
    auto archive=EncodeNativeCompositeTrainingArchive(f.owner->NativeTrainingController());SaveCompositeArchive(archive,"classic-partial");SaveCompositeBoundary(f,"classic-partial");
    const auto decoded=DecodeNativeCompositeTrainingArchive(archive.document);ASSERT_EQ(decoded.Records().size(),1u);
    EXPECT_FALSE(decoded.Records()[0].consumed);EXPECT_TRUE(decoded.Records()[0].semanticProofId.empty());EXPECT_TRUE(decoded.ReferenceGroups().empty());EXPECT_TRUE(decoded.FinalGroups().empty());
    MutateFirstRecord(archive.document,[](auto& r){r["consumed"]=true;r["training_requested_at_consume"]=true;});
    EXPECT_THROW(DecodeNativeCompositeTrainingArchive(archive.document),std::invalid_argument);
}
}
TEST(NativeCompositeArchive,ClassicActualServiceStrictReplay){ArchiveRoundtrip<NNeuronTimeLearner>();}
TEST(NativeCompositeArchive,BranchActualServiceStrictReplay){ArchiveRoundtrip<NNeuronTimeLearnerBranch>();}
TEST(NativeCompositeArchive,CsvRenameChangesDocumentOnly){ArchiveRename();}
TEST(NativeCompositeArchive,MissingExternalPrimaryCannotFallBack){const auto& a=ActualServiceArchive<NNeuronTimeLearner>();EXPECT_THROW(DecodeNativeCompositeTrainingArchive(a.document,[](const QString&){return QByteArray{};}),std::invalid_argument);}
TEST(NativeCompositeArchive,ChangedExternalPrimaryRejected){const auto& a=ActualServiceArchive<NNeuronTimeLearner>();EXPECT_THROW(DecodeNativeCompositeTrainingArchive(a.document,[&](const QString& p){return a.primary.at(p)+"0";}),std::invalid_argument);}
TEST(NativeCompositeArchive,ExtraEmbeddedBlobRejected){ExpectArchiveReject([](auto& a){auto blobs=a["primary_blobs"].toObject();const QByteArray bytes="unreferenced";blobs[QString::fromLatin1(QCryptographicHash::hash(bytes,QCryptographicHash::Sha256).toHex())]=QJsonObject{{"bytes",double(bytes.size())},{"base64",QString::fromLatin1(bytes.toBase64())}};a["primary_blobs"]=blobs;RebindArchive(a);});}
TEST(NativeCompositeArchive,BooleanSchemaRejected){ExpectArchiveReject([](auto& a){a["schema_version"]=true;RebindArchive(a);});}
TEST(NativeCompositeArchive,BooleanCounterRejected){ExpectArchiveReject([](auto& a){MutateFirstRecord(a,[](auto& r){auto c=r["counters"].toObject();c["native_probes"]=true;r["counters"]=c;});});}
TEST(NativeCompositeArchive,ChangedAttemptNamespaceRejected){ExpectArchiveReject([](auto& a){MutateFirstRecord(a,[](auto& r){r["attempt_id"]="other-attempt";});});}
TEST(NativeCompositeArchive,ChangedCandidateModelRejected){ExpectArchiveReject([](auto& a){MutateFirstRecord(a,[](auto& r){auto c=r["candidate_binding"].toObject();c["storage_images_sha256"]="changed";r["candidate_binding"]=c;r["candidate_witness_id"]=NmsdkTools::CanonicalModelDataSha256(c);});});}
TEST(NativeCompositeArchive,ChangedModelEpochRejected){ExpectArchiveReject([](auto& a){MutateFirstRecord(a,[](auto& r){auto q=r["logical_request"].toObject();q["model_epoch"]=2;r["logical_request"]=q;});});}
TEST(NativeCompositeArchive,ChangedActualOriginRejected){ExpectArchiveReject([](auto& a){MutateFirstRecord(a,[](auto& r){auto m=r["measurement"].toObject();m["actual_origin_time"]=m["actual_origin_time"].toDouble()+.01;r["measurement"]=m;});});}
TEST(NativeCompositeArchive,ChangedGeometryPolicyRejected){ExpectArchiveReject([](auto& a){MutateFirstRecord(a,[](auto& r){auto policy=r["geometry_policy"].toObject();policy["repeatability_absolute"]=.5;r["geometry_policy"]=policy;});});}
TEST(NativeCompositeArchive,ChangedMeasuredPeakRejected){ExpectArchiveReject([](auto& a){MutateFirstRecord(a,[](auto& r){auto m=r["measurement"].toObject();m["raw_potential"]=m["raw_potential"].toDouble()+1.;r["measurement"]=m;});});}
TEST(NativeCompositeArchive,ChangedActualEventTimestampRejected){ExpectArchiveReject([](auto& a){MutateFirstRecord(a,[](auto& r){auto raw=r["raw_trials"].toArray();auto item=raw[0].toObject();auto events=item["actual_stimuli"].toArray();auto event=events[0].toObject();event["time"]=event["time"].toDouble()+.0005;events[0]=event;item["actual_stimuli"]=events;raw[0]=item;r["raw_trials"]=raw;});});}
TEST(NativeCompositeArchive,ChangedRawSpecificationRejected){ExpectArchiveReject([](auto& a){MutateFirstRecord(a,[](auto& r){auto raw=r["raw_trials"].toArray();auto item=raw[0].toObject();auto spec=item["actual_specification"].toObject();spec["begin"]=spec["begin"].toDouble()+.0001;item["actual_specification"]=spec;raw[0]=item;r["raw_trials"]=raw;});});}
TEST(NativeCompositeArchive,MissingControlRejected){ExpectArchiveReject([](auto& a){MutateFirstRecord(a,[](auto& r){auto raw=r["raw_trials"].toArray();raw.removeAt(1);r["raw_trials"]=raw;});});}
TEST(NativeCompositeArchive,DuplicateControlRejected){ExpectArchiveReject([](auto& a){MutateFirstRecord(a,[](auto& r){auto raw=r["raw_trials"].toArray();raw[1]=raw[0];r["raw_trials"]=raw;});});}
TEST(NativeCompositeArchive,StaleCurrentAttemptFinalsRejected){ExpectArchiveReject([](auto& a){a["current_attempt_id"]="another-current-attempt";auto c=a["counters"].toObject();c["attempt"]=QJsonObject{{"logical_groups",0},{"native_probes",0},{"sampled_frames",0}};a["counters"]=c;RebindArchive(a);});}
TEST(NativeCompositeArchive,ActualPartialStopNeverPromotes){PartialArchive();}

namespace {
template<class Owner> void SaveGrowthGroup(NativeCompositeFixture<Owner>& f,const char* stage) {
    const auto output=std::getenv("TIMELEARNER_COMPOSITE_OUTPUT");if(!output)return;
    const std::string relative=std::string(NativeCompositeFixture<Owner>::branch?"branch-growth/":"classic-growth/")+stage;
    const auto base=QString::fromLocal8Bit(output)+"/"+QString::fromStdString(relative);Require(QDir().mkpath(base),"growth_output_directory");
    const auto write=[&](const QString& name,const QByteArray& bytes){QFile file(base+"/"+name);Require(file.open(QIODevice::WriteOnly|QIODevice::NewOnly),"growth_output_new_only");
        Require(file.write(bytes)==bytes.size() && file.flush(),"growth_output_write");};
    const auto& group=*f.attempt->Group();std::vector<const MatchedOmissionTrace*> traces{&group.witness.fullBefore};
    for(const auto& t:group.witness.omitEachInput)traces.push_back(&t);traces.push_back(&group.witness.fullAfter);
    MatchedOmissionPrimary primary;std::vector<QString> paths;for(std::size_t i=0;i<traces.size();++i) {
        const auto path=i==0?QString("full-before.csv"):i+1==traces.size()?QString("full-after.csv"):QString("omit-%1.csv").arg(qulonglong(i-1));
        paths.push_back(path);const auto bytes=EncodeMatchedOmissionPrimaryTrace(*traces[i],group.packets[i]);primary.emplace(path,bytes);write(path,bytes);
    }
    write("matched-witness.json",QJsonDocument(EncodeMatchedOmissionEvidence(group,paths,primary)).toJson());
    const auto& window=f.protocol.compositeMeasurement->inputWindows[0];write("declared-window.json",QJsonDocument(QJsonObject{
        {"kind","native_composite_window_limitation_fixture"},{"schema_version",1},{"diagnostic_only",true},{"training_certificate_eligible",false},
        {"source_binding",f.attempt->SourceBinding()},{"source_origin",QString::fromStdString(f.attempt->SourceOrigin())},
        {"assigned_input",0},{"window_begin_offset",window.beginOffset},{"window_end_offset",window.endOffset},
        {"geometry_policy",EncodeCompositeGeometryPolicy(f.protocol.compositeMeasurement->geometryPolicy)},
        {"selection",f.attempt->Selection()?QJsonValue(EncodeNativeCompositeSelection(*f.attempt->Selection())):QJsonValue(QJsonValue::Null)}}).toJson());
    SaveCompositeBoundary(f,relative.c_str());
}
template<class Owner> void GrowthLeavesInitialDeclaredWindow() {
    NativeCompositeFixture<Owner> f(2000,false,16,false,true);
    f.Run(f.Request(0,"growth-initial","growth-initial/0"),CompositeMeasurementPurpose::Reference);
    SaveGrowthGroup(f,"initial-broad");ASSERT_TRUE(f.attempt->Measurement())<<f.attempt->RejectionReason();
    const auto initial=*f.attempt->Selection()->geometry->measuredMaximum;
    const double initialOffset=initial.time-f.attempt->Group()->witness.fullBefore.observation.begin;
    // Declared NOW, before the edit and either subsequent independent group.
    // This is a geometry window, not a synchronization/training tolerance.
    const CompositeInputWindow initialWindow{initialOffset-.001,initial.plateauEnd-f.attempt->Group()->witness.fullBefore.observation.begin+.001};
    const auto broadWindow=f.protocol.compositeMeasurement->inputWindows[0];
    const auto resetAttempt=[&](){f.attempt.reset();const auto& c=f.protocol.compositeMeasurement->contextPolicy;
        f.attempt=std::make_unique<NativeCompositeTrainingAttempt>(*f.owner,f.protocol,
            CompositeAttemptLimits{16,64,16*c.maximumTotalSamples,120.,1800.},f.Time(),Wall());};
    f.protocol.compositeMeasurement->inputWindows[0]=initialWindow;resetAttempt();
    f.Run(f.Request(0,"growth-initial-tight","growth-initial-tight/0"),CompositeMeasurementPurpose::Reference);
    SaveGrowthGroup(f,"initial-tight");ASSERT_TRUE(f.attempt->Measurement())<<f.attempt->RejectionReason();
    f.attempt.reset();auto parameters=f.owner->ReadNativeParameters();ASSERT_EQ(parameters[0].length,2);
    parameters[0].length=3;const auto changed=f.owner->ApplyNativeParameters(parameters);
    ASSERT_EQ(changed.status,NativeEditStatus::Applied)<<changed.reason;
    f.protocol.compositeMeasurement->inputWindows[0]=broadWindow;
    resetAttempt();f.Run(f.Request(0,"growth-wide","growth-wide/0"),CompositeMeasurementPurpose::Reference);
    SaveGrowthGroup(f,"after-growth-wide");ASSERT_TRUE(f.attempt->Measurement())<<f.attempt->RejectionReason();
    const auto shifted=*f.attempt->Selection()->geometry->measuredMaximum;
    const auto shiftedOffset=shifted.time-f.attempt->Group()->witness.fullBefore.observation.begin;
    ASSERT_GT(shiftedOffset,initialWindow.endOffset); // Actual native measurement, no delay prediction.
    f.protocol.compositeMeasurement->inputWindows[0]=initialWindow;resetAttempt();
    f.Run(f.Request(0,"growth-initial-window","growth-initial-window/0"),CompositeMeasurementPurpose::Reference);
    SaveGrowthGroup(f,"after-growth-initial-window");ASSERT_TRUE(f.attempt->Selection());EXPECT_EQ(f.attempt->Selection()->status,NativeDeclaredWindowBasinStatus::Completed);
    ASSERT_TRUE(f.attempt->Selection()->geometry);EXPECT_NE(f.attempt->Selection()->geometry->validity,DeclaredWindowBasinValidity::Valid);
    EXPECT_FALSE(f.attempt->Measurement());EXPECT_FALSE(f.attempt->RejectionReason().empty());
    // These deliberately independent measurement families demonstrate a fixed
    // window limitation. They do not relabel an old capture or authorize Train.
}
}
TEST(NativeCompositeWindowLimitation,ClassicActualGrowthLeavesInitialWindow){GrowthLeavesInitialDeclaredWindow<NNeuronTimeLearner>();}
TEST(NativeCompositeWindowLimitation,BranchActualGrowthLeavesInitialWindow){GrowthLeavesInitialDeclaredWindow<NNeuronTimeLearnerBranch>();}

namespace {
void ActualC0Archive() {
    NativeCompositeFixture<NNeuronTimeLearnerBranch> f(2000,false,64,true,true);ServiceStart(f,ServicePlan(f));ServiceTicks(f);
    const auto& service=f.owner->NativeTrainingController();ASSERT_EQ(service.Outcome(),TrainingStatus::Exact)<<service.Reason();
    const auto archive=EncodeNativeCompositeTrainingArchive(service);SaveCompositeArchive(archive,"branch-C0");SaveCompositeBoundary(f,"branch-C0");
    const auto decoded=DecodeNativeCompositeTrainingArchive(archive.document);for(const auto& record:decoded.Records()) {
        ASSERT_EQ(record.nativeTrialWitnessIds.size(),4u);ASSERT_FALSE(record.capacitanceWitnesses.empty());
        for(const auto& [trial,id]:record.nativeTrialWitnessIds)EXPECT_EQ(record.capacitanceWitnesses.at(id).modelRevision,record.logical.baseModelRevision);
    }
}
void ActualWarmArchive() {
    NativeCompositeFixture<NNeuronTimeLearner> f(2000,false,64,false,true);auto plan=ServicePlan(f);ServiceStart(f,plan);ServiceTicks(f);
    ASSERT_EQ(f.owner->NativeTrainingController().Outcome(),TrainingStatus::Exact);const auto initial=f.owner->NativeTrainingController().CompositeInitialConfiguration();
    const auto refs=f.owner->NativeTrainingController().CompositeReferenceGroupIds();f.owner->Reset();f.owner->BeginNativeTraining(plan);ServiceTicks(f);
    const auto& service=f.owner->NativeTrainingController();ASSERT_EQ(service.Outcome(),TrainingStatus::Exact)<<service.Reason();
    const auto archive=EncodeNativeCompositeTrainingArchive(service);SaveCompositeArchive(archive,"classic-warm");SaveCompositeBoundary(f,"classic-warm");
    const auto decoded=DecodeNativeCompositeTrainingArchive(archive.document);EXPECT_EQ(decoded.ReferenceGroups(),refs);EXPECT_EQ(service.CompositeInitialConfiguration(),initial);
    ASSERT_FALSE(decoded.Records().empty());EXPECT_NE(decoded.Records().front().attemptId,decoded.CurrentAttemptId());
    const auto counters=archive.document["counters"].toObject();EXPECT_EQ(counters["archive"].toObject()["groups"].toDouble(),
        counters["attempt"].toObject()["logical_groups"].toDouble()+2.);
}
void ActualAmbiguousArchive() {
    NativeCompositeFixture<NNeuronTimeLearnerBranch> f(2000,true,64,false,true);ServiceStart(f,ServicePlan(f));ServiceTicks(f);
    const auto& service=f.owner->NativeTrainingController();EXPECT_NE(service.Outcome(),TrainingStatus::Exact);EXPECT_FALSE(service.Certificate());
    const auto archive=EncodeNativeCompositeTrainingArchive(service);SaveCompositeArchive(archive,"branch-ambiguous");SaveCompositeBoundary(f,"branch-ambiguous");
    const auto decoded=DecodeNativeCompositeTrainingArchive(archive.document);ASSERT_FALSE(decoded.Records().empty());const auto& record=decoded.Records().back();
    ASSERT_TRUE(record.selection);ASSERT_TRUE(record.selection->geometry);EXPECT_NE(record.selection->geometry->validity,DeclaredWindowBasinValidity::Valid);
    EXPECT_FALSE(record.consumed);EXPECT_TRUE(record.semanticProofId.empty());EXPECT_TRUE(decoded.FinalGroups().empty());
}
}
TEST(NativeCompositeArchive,ActualBoundC0RawWitnessesBindUnmutedBase){ActualC0Archive();}
TEST(NativeCompositeArchive,ActualWarmReferencesAreNotNewAttemptWork){ActualWarmArchive();}
TEST(NativeCompositeArchive,ActualMergedAmbiguousGroupStaysDiagnostic){ActualAmbiguousArchive();}

namespace {
template<class Owner> void SourceChangedBeforeConsume() {
    NativeCompositeFixture<Owner> f(2000,false,64,false,true);auto plan=ServicePlan(f);bool changed=false;
    plan.beforeCompositeConsume=[&](const auto& record){if(record.purpose==CompositeMeasurementPurpose::Final && !changed){
        changed=true;const auto revision=f.Revision();const auto source=f.owner->template GetComponentL<NPulseGeneratorTransit>("DatasetMatrix.Generator1",true);
        source->Amplitude=1.5;EXPECT_EQ(f.Revision(),revision); // Source numbers are outside the neuron's boundary-port identity.
    }};
    ServiceStart(f,plan);ServiceTicks(f);const auto& service=f.owner->NativeTrainingController();EXPECT_TRUE(changed);
    EXPECT_EQ(service.Outcome(),TrainingStatus::InvalidObservation);EXPECT_FALSE(service.Certificate());EXPECT_TRUE(service.CompositeFinalGroupIds().empty());
    ASSERT_FALSE(service.CompositeMeasurements().empty());EXPECT_FALSE(service.CompositeMeasurements().back().consumed);
    EXPECT_NE(service.Reason().find("source_boundary_changed"),std::string::npos);
}
}
TEST(NativeCompositeSourceGuard,ClassicActualSourceChangedBetweenCloseAndConsume){SourceChangedBeforeConsume<NNeuronTimeLearner>();}
TEST(NativeCompositeSourceGuard,BranchActualSourceChangedBetweenCloseAndConsume){SourceChangedBeforeConsume<NNeuronTimeLearnerBranch>();}

namespace {
template<class Owner> void PortableFinalMath() {
    const auto& source=ActualServiceArchive<Owner>();const auto& expected=ActualServiceCertificateData<Owner>();
    const auto decoded=DecodeNativeCompositeTrainingArchive(source.document);const auto t=expected["tolerances"].toObject();
    const VerificationTolerances tolerances{t["amplitude_absolute"].toDouble(),t["amplitude_relative"].toDouble(),t["sync"].toDouble()};
    const auto proof=CompositePortableTrainingProof::Replay(decoded,tolerances,expected["model_revision"].toString().toStdString(),std::size_t(expected["model_epoch"].toDouble()));
    ASSERT_TRUE(proof.References());ASSERT_TRUE(proof.Certificate());EXPECT_EQ(EncodeTrainingCertificate(*proof.Certificate()),expected);
    EXPECT_FALSE(proof.Certificate()->Matches(proof.ModelRevision(),*proof.References(),tolerances,ModelStateKind::Recognition,proof.ModelEpoch()));
    EXPECT_THROW(CompositePortableTrainingProof::Replay(decoded,tolerances,"different-model",proof.ModelEpoch()),std::invalid_argument);
    EXPECT_THROW(CompositePortableTrainingProof::Replay(decoded,tolerances,proof.ModelRevision(),proof.ModelEpoch()+1),std::invalid_argument);
}
void PortableDefaultSync() {
    const auto& source=ActualServiceArchive<NNeuronTimeLearner>();const auto& expected=ActualServiceCertificateData<NNeuronTimeLearner>();
    const auto proof=CompositePortableTrainingProof::Replay(DecodeNativeCompositeTrainingArchive(source.document),
        {1e-5,0.,.02},expected["model_revision"].toString().toStdString(),std::size_t(expected["model_epoch"].toDouble()));
    ASSERT_TRUE(proof.Certificate());EXPECT_FALSE(proof.Certificate()->Exact());EXPECT_DOUBLE_EQ(proof.Certificate()->Tolerances().sync,.02);
    EXPECT_GT(std::max(std::fabs(proof.Certificate()->Residuals().front().timingResidualLow),
        std::fabs(proof.Certificate()->Residuals().front().timingResidualHigh)),.02);
}
const NativeCompositeArchiveDocument& ActualTwoSweepArchive() {
    static std::optional<NativeCompositeArchiveDocument> archive;if(!archive) {
        NativeCompositeFixture<NNeuronTimeLearner> f(2000,false,64,false,true);auto plan=ServicePlan(f,.02);plan.search.maximumSweeps=2;
        ServiceStart(f,plan);ServiceTicks(f);const auto& service=f.owner->NativeTrainingController();
        Require(service.Outcome()==TrainingStatus::BudgetExhausted,"two_sweep_fixture_must_not_promote_outside_tolerance");Require(!service.Certificate(),"two_sweep_fixture_certificate");
        archive=EncodeNativeCompositeTrainingArchive(service);SaveCompositeArchive(*archive,"classic-two-final-sweeps");SaveCompositeBoundary(f,"classic-two-final-sweeps");
    }return *archive;
}
void FreshFinalSweeps(int selection) {
    const auto& source=ActualTwoSweepArchive();auto object=source.document;const auto decoded=DecodeNativeCompositeTrainingArchive(object);
    std::map<std::string,std::vector<std::string>> runs;for(const auto& record:decoded.Records())if(record.purpose==CompositeMeasurementPurpose::Final && record.consumed)
        runs[record.logical.runId].push_back(record.groupId);
    ASSERT_EQ(runs.size(),2u);for(const auto& [run,groups]:runs)EXPECT_EQ(groups.size(),2u);
    if(selection) {
        auto finals=object["final_group_ids"].toArray();const auto first=runs.begin()->second.front();finals[0]=QString::fromStdString(first);
        if(selection==2)finals[1]=QString::fromStdString(runs.begin()->second.back());
        object["final_group_ids"]=finals;RebindArchive(object);EXPECT_THROW(DecodeNativeCompositeTrainingArchive(object),std::invalid_argument);
    } else {
        const auto current=decoded.FinalGroups();ASSERT_EQ(current.size(),2u);for(const auto& id:current) {
            const auto found=std::find_if(decoded.Records().begin(),decoded.Records().end(),[&](const auto& r){return r.groupId==id;});
            ASSERT_NE(found,decoded.Records().end());EXPECT_EQ(found->logical.runId,runs.rbegin()->first);
        }
    }
}
template<class Owner> void RejectedWarmRetainsHistoricalData() {
    NativeCompositeFixture<Owner> f(2000,false,64,false,true);auto plan=ServicePlan(f);ServiceStart(f,plan);ServiceTicks(f);
    const auto& before=f.owner->NativeTrainingController();ASSERT_EQ(before.Outcome(),TrainingStatus::Exact);
    const auto oldSource=before.CompositeSourceBinding();const auto refs=before.CompositeReferenceGroupIds();const auto count=before.CompositeMeasurements().size();
    const auto raw=f.preparations;const auto attempt=before.SessionAttempt();f.owner->Reset();plan.composite->maximumTotalPrimaryBytes=1;
    f.owner->BeginNativeTraining(plan);const auto& failed=f.owner->NativeTrainingController();EXPECT_EQ(failed.Outcome(),TrainingStatus::InvalidModel);
    EXPECT_FALSE(failed.Certificate());EXPECT_EQ(failed.SessionAttempt(),attempt);EXPECT_EQ(f.preparations,raw);
    EXPECT_EQ(failed.CompositeSourceBinding(),oldSource);EXPECT_EQ(failed.CompositeReferenceGroupIds(),refs);EXPECT_EQ(failed.CompositeMeasurements().size(),count);
    EXPECT_NO_THROW(DecodeNativeCompositeTrainingArchive(EncodeNativeCompositeTrainingArchive(failed).document));
}
}
TEST(NativeCompositePortableMath,ClassicMatchesLiveCertificateByteSemantics){PortableFinalMath<NNeuronTimeLearner>();}
TEST(NativeCompositePortableMath,BranchMatchesLiveCertificateByteSemantics){PortableFinalMath<NNeuronTimeLearnerBranch>();}
TEST(NativeCompositePortableMath,DefaultSyncRemainsOutsideTolerance){PortableDefaultSync();}
TEST(NativeCompositePortableMath,CurrentFinalSetUsesOnlyLatestActualSweep){FreshFinalSweeps(0);}
TEST(NativeCompositePortableMath,MixedActualFinalSweepsRejected){FreshFinalSweeps(1);}
TEST(NativeCompositePortableMath,ClassicRejectedWarmKeepsHistoricalReferenceData){RejectedWarmRetainsHistoricalData<NNeuronTimeLearner>();}
TEST(NativeCompositePortableMath,BranchRejectedWarmKeepsHistoricalReferenceData){RejectedWarmRetainsHistoricalData<NNeuronTimeLearnerBranch>();}

TEST(NativeCompositePortableMath,WholeOlderActualFinalSweepRejected){FreshFinalSweeps(2);}


namespace {
constexpr const char* CompositePackageImplementation="native-composite-package-fixture-v1";
template<class Owner> void ConfigurePortableCold(NativeCompositeFixture<Owner>& f,bool c0=false,bool growth=false) {
    auto c=CompositeCold(f);c.recordCapacitanceHistory=c0;c.capacitanceMaximumRelativeChange=c0?.2:0.;
    if(growth){
        c.search.bounds.front().maximumLength=3;c.search.tolerances.sync=.02;c.search.maximumSweeps=2;
        // The ordinary fixture admits only the initial length2 candidate.
        // A real owned edit to length3 requires a second declared candidate.
        c.search.maximumCandidatesPerInput=2;
    }
    f.attempt.reset();
    f.owner->Default();f.owner->SetGlobalTimeStep(2000);f.owner->EnablePostTrainTuning=false;
    f.owner->AutoCalibrateFixedLTZThreshold=false;f.owner->IsNeedToTrain=false;f.owner->CalculateMode=1;
    f.owner->ControllerConfiguration=QJsonDocument(EncodeConfiguredNativeTraining(c)).toJson(QJsonDocument::Compact).toStdString();
    f.owner->ControllerVersion=2;Require(f.owner->ControllerVersion.GetData()==2,"package_fixture_controller_readback");
    f.owner->Build();f.model->Init();f.model->Reset();Require(f.owner->IsReady() && f.owner->IsInit(),"package_fixture_not_ready");
    Require(f.owner->ConfiguredModelInitialized.GetData(),"package_fixture_cold_not_constructed");
}
void SavePortableObject(const char* directory,const char* name,const QJsonObject& document) {
    const auto output=std::getenv("TIMELEARNER_COMPOSITE_OUTPUT");if(!output)return;
    const auto base=QString::fromLocal8Bit(output)+"/"+directory;Require(QDir().mkpath(base),"package_fixture_directory");
    QFile file(base+"/"+name);Require(file.open(QIODevice::WriteOnly|QIODevice::NewOnly),"package_fixture_new_only");
    const auto bytes=QJsonDocument(document).toJson();Require(file.write(bytes)==bytes.size() && file.flush(),"package_fixture_write");
}
template<class Owner> void SavePortableBoundary(NativeCompositeFixture<Owner>& f,const char* name,const QJsonObject& package) {
    SaveCompositeArchive(EncodeNativeCompositeTrainingArchive(f.owner->NativeTrainingController()),name);SaveCompositeBoundary(f,name);
    const bool stopped=package["kind"]==QJsonValue("timelearner_stopped_state");
    SavePortableObject(name,stopped?"train_stopped_state.json":"train_learned_state.json",package);
    SavePortableObject(name,stopped?"train_stopped_summary.json":"train_learned_summary.json",
        EncodeNativeTrainingState(f.owner->NativeTrainingController(),f.Revision(),f.owner->ReadNativeParameters()));
}
template<class Owner,bool C0=false> const QJsonObject& ActualPortablePackage() {
    static QJsonObject package;if(package.isEmpty()) {
        NativeCompositeFixture<Owner> f(2000,false,64,false,true);ConfigurePortableCold(f,C0);f.owner->IsNeedToTrain=true;ServiceTicks(f);
        Require(f.owner->NativeTrainingController().Outcome()==TrainingStatus::Exact,f.owner->NativeTrainingController().Reason().c_str());
        package=f.owner->ExportNativeLearnedState(CompositePackageImplementation);
        const auto name=C0?(NativeCompositeFixture<Owner>::branch?"package5-branch-C0":"package5-classic-C0"):
            (NativeCompositeFixture<Owner>::branch?"package5-branch":"package5-classic");SavePortableBoundary(f,name,package);
    }return package;
}
template<class Owner,bool C0=false> void PortablePackageRoundtrip(bool warm) {
    const auto source=ActualPortablePackage<Owner,C0>();NativeCompositeFixture<Owner> f(2000,false,64,false,true);f.attempt.reset();f.owner->IsNeedToTrain=false;
    const auto imported=f.owner->ImportNativeLearnedState(source,CompositePackageImplementation);ASSERT_EQ(imported.status,NativeModelBuildStatus::Adopted)<<imported.reason;
    const auto& service=f.owner->NativeTrainingController();ASSERT_TRUE(service.Certificate());ASSERT_TRUE(service.References());
    EXPECT_EQ(f.Revision(),source["model_revision"].toString().toStdString());EXPECT_EQ(service.Plan().protocol.schemaVersion,4u);
    EXPECT_EQ(service.CompositeSourceBinding(),source["measurement_archive"].toObject()["source_binding"].toObject());
    EXPECT_FALSE(f.owner->IsNeedToTrain.GetData());EXPECT_EQ(f.owner->NativeProbeState(),NativeProbeStatus::Idle);
    const auto summary=EncodeNativeTrainingState(service,f.Revision(),f.owner->ReadNativeParameters());EXPECT_EQ(summary["schema_version"].toInt(),6);
    EXPECT_EQ(summary["search_history_retained"],QJsonValue(false));EXPECT_TRUE(summary["search_probes"].isNull());EXPECT_TRUE(summary["accepted_parameters"].isNull());
    EXPECT_EQ(NmsdkTests::LearnedStateComparisonView(f.owner->ExportNativeLearnedState(CompositePackageImplementation)),
        NmsdkTests::LearnedStateComparisonView(source));
    if(!warm)return;
    const auto family=service.CompositeOwnerFamilyBinding();const auto binding=service.CompositeSourceBinding();const auto ids=service.CompositeReferenceGroupIds();
    const auto capture=service.CaptureRevision();const auto oldAttempt=service.SessionAttempt();const auto oldOrigin=f.owner->ReadNativeTrainingCapacitance();
    f.owner->Build();f.model->Init();f.model->Reset();ASSERT_TRUE(f.owner->IsReady());f.owner->IsNeedToTrain=true;ServiceTicks(f);
    const auto& restarted=f.owner->NativeTrainingController();ASSERT_EQ(restarted.Outcome(),TrainingStatus::Exact)<<restarted.Reason();
    EXPECT_EQ(restarted.CompositeSourceBinding(),binding);EXPECT_EQ(restarted.CompositeOwnerFamilyBinding(),family);EXPECT_EQ(restarted.CompositeReferenceGroupIds(),ids);
    EXPECT_EQ(restarted.CaptureRevision(),capture);EXPECT_EQ(restarted.SessionAttempt(),oldAttempt+1);EXPECT_EQ(f.owner->ReadNativeTrainingCapacitance(),oldOrigin);
    EXPECT_NE(restarted.Configuration().runId,source["runtime_plan"].toObject()["run_id"].toString().toStdString());
    const auto result=f.owner->ExportNativeLearnedState(CompositePackageImplementation);
    SavePortableBoundary(f,NativeCompositeFixture<Owner>::branch?(C0?"package5-branch-C0-warm":"package5-branch-warm"):
        (C0?"package5-classic-C0-warm":"package5-classic-warm"),result);
}
template<class Owner> void SaveEditedStoppedDiagnostics(const NativeCompositeFixture<Owner>& f) {
    const auto& service=f.owner->NativeTrainingController();const auto& p=service.Plan().protocol;QJsonArray records;
    for(const auto& r:service.CompositeMeasurements()) {
        QJsonObject diagnostic{{"group_id",QString::fromStdString(r.groupId)},{"purpose",int(r.purpose)},
            {"group_state",int(r.groupState)},{"consumed",r.consumed},{"raw_trials",double(r.rawTrials.size())},
            {"packets",double(r.group.packets.size())},{"stored_proof",QString::fromStdString(r.semanticProofId)}};
        try {
            NativeDeclaredWindowBasinSpecification spec;spec.groupId=r.groupId;spec.inputId=p.inputs.at(r.logical.inputIndex).id;
            spec.assignedInput=r.logical.inputIndex;spec.channel=p.routing==ProbeRouting::ClassicBurst?r.logical.inputIndex:0;
            const auto& window=p.compositeMeasurement->inputWindows.at(r.logical.inputIndex);
            spec.windowBeginOffset=window.beginOffset;spec.windowEndOffset=window.endOffset;
            const auto fresh=SelectNativeDeclaredWindowBasinMaximum(spec,p.compositeMeasurement->geometryPolicy,r.group);
            diagnostic["fresh_selection"]=EncodeNativeCompositeSelection(fresh);
            diagnostic["stored_selection"]=r.selection?QJsonValue(EncodeNativeCompositeSelection(*r.selection)):QJsonValue(QJsonValue::Null);
        } catch(const std::exception& e){diagnostic["selection_error"]=e.what();}
        if(!r.semanticProofId.empty())try {
            diagnostic["recomputed_proof"]=QString::fromStdString(CompositeTrainingSemanticProofId(p,r));
        } catch(const std::exception& e){diagnostic["proof_error"]=e.what();}
        try {
            MatchedOmissionPrimary primary;std::vector<QString> paths;
            for(std::size_t i=0;i<r.rawTrials.size();++i) {
                const auto path=QString("growth-diagnostic/trial-%1.csv").arg(qulonglong(i));
                paths.push_back(path);primary.emplace(path,EncodeCompositeRawPrimary(r.rawTrials[i]));
            }
            (void)EncodeMatchedOmissionEvidence(r.group,paths,primary);diagnostic["native_closure_valid"]=true;
        } catch(const std::exception& e){diagnostic["native_closure_valid"]=false;diagnostic["native_closure_error"]=e.what();}
        records.append(diagnostic);
    }
    SavePortableObject("package5-growth-diagnostic","stopped-records.json",QJsonObject{
        {"reason",QString::fromStdString(service.Reason())},{"records",records},
        {"protocol",EncodeVerificationProtocol(p)},{"actual_first_length",f.owner->ReadNativeParameters().front().length}});
}
template<class Owner> const QJsonObject& ActualEditedStoppedPackage() {
    static QJsonObject package;if(package.isEmpty()) {
        NativeCompositeFixture<Owner> f(2000,false,64,false,true);ConfigurePortableCold(f,false,true);f.owner->IsNeedToTrain=true;
        bool edited=false;for(std::size_t tick=0;tick<60000 && f.owner->NativeTrainingController().State()!=NativeTrainingState::Finished;++tick) {
            f.model->Calculate();f.environment->IncreaseModelTimeByStep();
            if(f.owner->ReadNativeParameters().front().length==3){
                edited=true;const auto& service=f.owner->NativeTrainingController();
                std::map<std::string,std::pair<std::string,std::string>> historical;
                for(const auto& record:service.CompositeMeasurements()) {
                    historical.emplace(record.groupId,std::make_pair(record.liveAttemptBinding,record.semanticProofId));
                    if(!record.semanticProofId.empty())EXPECT_EQ(CompositeTrainingSemanticProofId(service.Plan().protocol,record),record.semanticProofId);
                }
                f.owner->IsNeedToTrain=false;
                EXPECT_EQ(service.CompositeMeasurements().size(),historical.size());
                for(const auto& record:service.CompositeMeasurements()) {
                    const auto previous=historical.find(record.groupId);Require(previous!=historical.end(),"stop_replaced_historical_group");
                    EXPECT_EQ(record.liveAttemptBinding,previous->second.first)<<record.groupId;
                    EXPECT_EQ(record.semanticProofId,previous->second.second)<<record.groupId;
                    if(!record.semanticProofId.empty())EXPECT_EQ(CompositeTrainingSemanticProofId(service.Plan().protocol,record),record.semanticProofId);
                }
                break;
            }
        }
        if(!edited) {
            SavePortableObject("package5-growth-diagnostic","initial-configuration.json",f.owner->NativeTrainingController().CompositeInitialConfiguration());
            SavePortableObject("package5-growth-diagnostic","training-state.json",EncodeNativeTrainingState(
                f.owner->NativeTrainingController(),f.Revision(),f.owner->ReadNativeParameters()));
        }
        Require(edited,"owned_search_did_not_reach_declared_growth_control");
        Require(f.owner->NativeTrainingController().State()==NativeTrainingState::Finished,"edited_package_not_stopped");
        SaveEditedStoppedDiagnostics(f);
        package=f.owner->ExportNativeLearnedState(CompositePackageImplementation);
        SavePortableBoundary(f,NativeCompositeFixture<Owner>::branch?"package5-branch-edited-stopped":"package5-classic-edited-stopped",package);
    }return package;
}
template<class Owner> void PortableEditedStopped() {
    const auto source=ActualEditedStoppedPackage<Owner>();NativeCompositeFixture<Owner> f(2000,false,64,false,true);f.attempt.reset();f.owner->IsNeedToTrain=false;
    ASSERT_EQ(source["schema_version"].toInt(),5);ASSERT_TRUE(source["certificate"].isNull());
    const auto imported=f.owner->ImportNativeLearnedState(source,CompositePackageImplementation);ASSERT_EQ(imported.status,NativeModelBuildStatus::Adopted)<<imported.reason;
    EXPECT_EQ(f.owner->ReadNativeParameters().front().length,3);EXPECT_EQ(f.Revision(),source["model_revision"].toString().toStdString());
    EXPECT_NE(f.Revision(),source["capture_revision"].toString().toStdString());EXPECT_FALSE(f.owner->NativeTrainingController().Certificate());
    EXPECT_EQ(source["configuration"].toObject()["model"].toObject()["inputs"].toArray().at(0).toObject()["attachment"].toInt(),2);
    EXPECT_EQ(NmsdkTests::LearnedStateComparisonView(f.owner->ExportNativeLearnedState(CompositePackageImplementation)),
        NmsdkTests::LearnedStateComparisonView(source));
}
template<class Owner> void PortablePartialStopped() {
    NativeCompositeFixture<Owner> f(2000,false,64,false,true);ConfigurePortableCold(f);bool interrupted=false;ConfiguredNativeEvidenceSinks sinks;
    std::size_t sampled=0;sinks.onSample=[&](const auto&){++sampled;};
    f.owner->SetConfiguredNativeEvidenceSinks(sinks);f.owner->IsNeedToTrain=true;
    for(std::size_t tick=0;tick<4000 && !interrupted;++tick){f.model->Calculate();f.environment->IncreaseModelTimeByStep();
        if(sampled){interrupted=true;f.owner->IsNeedToTrain=false;}}
    ASSERT_TRUE(interrupted);
    const auto source=f.owner->ExportNativeLearnedState(CompositePackageImplementation);EXPECT_TRUE(source["certificate"].isNull());EXPECT_EQ(source["reference_complete"],QJsonValue(false));
    SavePortableBoundary(f,NativeCompositeFixture<Owner>::branch?"package5-branch-partial":"package5-classic-partial",source);
    const auto prepared=PrepareNativeLearnedState(source,f.storage,f.environment,CompositePackageImplementation);EXPECT_FALSE(prepared->service.References());EXPECT_FALSE(prepared->service.Certificate());
    EXPECT_EQ(prepared->service.CompositeMeasurements().size(),1u);EXPECT_FALSE(prepared->service.CompositeMeasurements().front().consumed);
}
void RebindPortable(QJsonObject& source){source.remove("sha256");source["sha256"]=NmsdkTools::CanonicalModelDataSha256(source);}
void PortableTamper(unsigned kind) {
    auto source=ActualPortablePackage<NNeuronTimeLearner>();NativeCompositeFixture<NNeuronTimeLearner> f(2000,false,64,false,true);
    if(kind==0)source["unreleased_unknown_field"]=true;
    if(kind==1){auto values=source["trained_inputs"].toArray();auto first=values[0].toObject();first["length"]=3;values[0]=first;source["trained_inputs"]=values;}
    if(kind==2){auto cert=source["certificate"].toObject();cert["exact"]=false;source["certificate"]=cert;}
    if(kind==3){auto cfg=source["configuration"].toObject();auto model=cfg["model"].toObject();auto values=model["inputs"].toArray();auto first=values[0].toObject();
        first["attachment"]=3;values[0]=first;model["inputs"]=values;cfg["model"]=model;source["configuration"]=cfg;}
    if(kind==4){auto runtime=source["runtime_plan"].toObject();runtime["initial_model_revision"]="fake-template";source["runtime_plan"]=runtime;}
    RebindPortable(source);EXPECT_THROW(PrepareNativeLearnedState(source,f.storage,f.environment,CompositePackageImplementation),std::invalid_argument);
}
}
TEST(NativeCompositePackage,ClassicPhysicalRoundtrip){PortablePackageRoundtrip<NNeuronTimeLearner>(false);}
TEST(NativeCompositePackage,BranchPhysicalRoundtrip){PortablePackageRoundtrip<NNeuronTimeLearnerBranch>(false);}
TEST(NativeCompositePackage,ClassicImportedWarmPreservesInitialFamily){PortablePackageRoundtrip<NNeuronTimeLearner>(true);}
TEST(NativeCompositePackage,BranchImportedWarmPreservesInitialFamily){PortablePackageRoundtrip<NNeuronTimeLearnerBranch>(true);}
TEST(NativeCompositePackage,ClassicImportedC0WarmPreservesBaseline){PortablePackageRoundtrip<NNeuronTimeLearner,true>(true);}
TEST(NativeCompositePackage,BranchImportedC0WarmPreservesBaseline){PortablePackageRoundtrip<NNeuronTimeLearnerBranch,true>(true);}
TEST(NativeCompositePackage,ClassicStoppedActualEditIsNotInitialTemplate){PortableEditedStopped<NNeuronTimeLearner>();}
TEST(NativeCompositePackage,BranchStoppedActualEditIsNotInitialTemplate){PortableEditedStopped<NNeuronTimeLearnerBranch>();}
TEST(NativeCompositePackage,ClassicPartialGroupNeverClaimsClosure){PortablePartialStopped<NNeuronTimeLearner>();}
TEST(NativeCompositePackage,BranchPartialGroupNeverClaimsClosure){PortablePartialStopped<NNeuronTimeLearnerBranch>();}
TEST(NativeCompositePackage,UnknownPackageFieldRejected){PortableTamper(0);}
TEST(NativeCompositePackage,ChangedCurrentParametersRejected){PortableTamper(1);}
TEST(NativeCompositePackage,ChangedCertificateRejected){PortableTamper(2);}
TEST(NativeCompositePackage,FakeInitialTemplateRejected){PortableTamper(3);}
TEST(NativeCompositePackage,RuntimeInitialModelRelabelRejected){PortableTamper(4);}


namespace {
QByteArray CompositeFile(const QString& directory,const QString& name) {
    QFile file(QDir(directory).filePath(name));Require(file.open(QIODevice::ReadOnly),"composite_writer_test_primary_missing");return file.readAll();
}
template<class Owner> void PortableArtifactMirror(bool tamper=false,bool duplicate=false) {
    const auto package=ActualPortablePackage<Owner>();QTemporaryDir directory;ASSERT_TRUE(directory.isValid());QJsonArray artifacts;
    const auto ref=NmsdkWorker::PublishNativeCompositeArchive(directory.path(),package,artifacts).toObject();
    const auto index=ParseStrictNativeJsonObject(CompositeFile(directory.path(),"composite-measurements/index.json").toStdString());
    EXPECT_EQ(index,package["measurement_archive"].toObject());EXPECT_EQ(ref["bytes"],QJsonValue(double(CompositeFile(directory.path(),"composite-measurements/index.json").size())));
    const auto resolver=[&](const QString& name){return CompositeFile(directory.path(),name);};
    EXPECT_NO_THROW(DecodeNativeCompositeTrainingArchive(index,resolver));
    const auto records=index["records"].toArray();std::size_t primary=0;
    for(int i=0;i<records.size();++i) {
        const auto name=QString("composite-measurements/group-%1.json").arg(i+1,6,10,QLatin1Char('0'));
        EXPECT_EQ(ParseStrictNativeJsonObject(CompositeFile(directory.path(),name).toStdString()),records[i].toObject());
        primary+=std::size_t(records[i].toObject()["raw_trials"].toArray().size());
    }
    EXPECT_EQ(std::size_t(artifacts.size()),1+std::size_t(records.size())+primary);
    if(tamper){const auto path=records[0].toObject()["raw_trials"].toArray()[0].toObject()["primary_ref"].toObject()["relative_path"].toString();
        QFile file(QDir(directory.path()).filePath(path));ASSERT_TRUE(file.open(QIODevice::Append));ASSERT_EQ(file.write("0\n"),2);file.close();
        EXPECT_THROW(DecodeNativeCompositeTrainingArchive(index,resolver),std::invalid_argument);}
    if(duplicate){const auto before=CompositeFile(directory.path(),"composite-measurements/index.json");QJsonArray again;
        EXPECT_THROW(NmsdkWorker::PublishNativeCompositeArchive(directory.path(),package,again),std::invalid_argument);
        EXPECT_EQ(CompositeFile(directory.path(),"composite-measurements/index.json"),before);}
}
void PortableStreamCounters() {
    const auto package=ActualPortablePackage<NNeuronTimeLearner>();const auto archive=DecodeNativeCompositeTrainingArchive(package["measurement_archive"].toObject());
    QTemporaryDir directory;ASSERT_TRUE(directory.isValid());NmsdkWorker::EvidenceWriter stream(directory.path(),2);std::size_t trials=0,samples=0;
    for(const auto& record:archive.Records())for(const auto& raw:record.rawTrials) {
        ASSERT_TRUE(raw.packet);stream.Prepared(raw.prepared,raw.actual);for(const auto& sample:raw.samples){stream.Sample(sample);++samples;}
        stream.Observation(*raw.packet);++trials;
    }
    EXPECT_EQ(stream.NativeTrials(),trials);EXPECT_EQ(stream.SampledFrames(),samples);const auto files=stream.Finalize(false);EXPECT_EQ(std::size_t(files.size()),trials*2);
    const auto counters=package["measurement_archive"].toObject()["counters"].toObject()["attempt"].toObject();
    EXPECT_EQ(stream.NativeTrials(),std::size_t(counters["native_probes"].toDouble()));EXPECT_EQ(stream.SampledFrames(),std::size_t(counters["sampled_frames"].toDouble()));
}
void PortableExecutionEnvelope(bool preflight) {
    const QJsonObject base{{"kind",preflight?"timelearner_native_preflight_execution":"timelearner_native_training_execution"},
        {"schema_version",1},{"execution",preflight?"completed":"training_start_failed"}};
    const auto execution=NmsdkWorker::WrapNativeCompositeExecution(true,base,{},QJsonValue(QJsonValue::Null),"actual-model",0,0,preflight);
    EXPECT_EQ(execution["schema_version"],QJsonValue(3));EXPECT_EQ(execution["base_schema_version"],QJsonValue(1));
    EXPECT_TRUE(execution.value("base_schema_version").isDouble());
    const auto bytes=QJsonDocument(execution).toJson(QJsonDocument::Compact);const auto parsed=QJsonDocument::fromJson(bytes);
    ASSERT_TRUE(parsed.isObject());EXPECT_EQ(parsed.object(),execution);
    EXPECT_EQ(execution["model_semantic_hash"],QJsonValue("actual-model"));EXPECT_TRUE(execution["source_origin"].isNull());EXPECT_TRUE(execution["measurement_archive"].isNull());
    const auto counters=execution["composite_counters"].toObject();if(preflight){EXPECT_EQ(counters["attempt"].toObject()["logical_groups"],QJsonValue(0));
        EXPECT_EQ(counters["archive"].toObject()["groups"],QJsonValue(0));}else{EXPECT_TRUE(counters["attempt"].isNull());EXPECT_TRUE(counters["archive"].isNull());}
    EXPECT_EQ(NmsdkWorker::WrapNativeCompositeExecution(false,base,{},QJsonValue(QJsonValue::Null),"actual-model",0,0),NmsdkWorker::Signed(base));
}
void PortableExecutionEnvelopeOwnsNumericBase() {
    // Exercise the real writer on the two base versions used by the console:
    // ordinary execution/preflight (1), and live finalization execution (2).
    // This is a wire contract test; no native execution is claimed by the data.
    for(int schema=1;schema<=2;++schema) {
        SCOPED_TRACE(schema);QJsonObject base{{"kind","timelearner_native_training_execution"},{"schema_version",schema},
            {"execution","training_start_failed"},{"training_started",false},{"sample_id","sample0"},
            {"model_ticks",0},{"artifacts",QJsonArray{}},{"package_path",QJsonValue(QJsonValue::Null)}};
        if(schema==2){base["finalization_path"]="finalization.json";base["finalization_sha256"]="declared-writer-input";}
        const auto execution=NmsdkWorker::WrapNativeCompositeExecution(true,base,{},QJsonValue(QJsonValue::Null),"actual-model",0,0,false);
        ASSERT_TRUE(execution.value("base_schema_version").isDouble());EXPECT_EQ(execution.value("base_schema_version"),QJsonValue(schema));
        EXPECT_EQ(execution.value("schema_version"),QJsonValue(3));
        const auto bytes=QJsonDocument(execution).toJson(QJsonDocument::Compact);const auto parsed=QJsonDocument::fromJson(bytes);
        ASSERT_TRUE(parsed.isObject());EXPECT_EQ(parsed.object(),execution);
        for(auto it=base.constBegin();it!=base.constEnd();++it)if(it.key()!="schema_version")EXPECT_EQ(parsed.object().value(it.key()),it.value());
        auto unwrapped=parsed.object();for(const auto* key:{"base_schema_version","measurement_method","measurement_archive",
            "model_semantic_hash","source_origin","composite_counters","sha256"})unwrapped.remove(key);
        unwrapped["schema_version"]=schema;EXPECT_EQ(unwrapped,base);
        auto unsignedExecution=execution;unsignedExecution.remove("sha256");
        EXPECT_EQ(execution.value("sha256"),QJsonValue(NmsdkTools::CanonicalModelDataSha256(unsignedExecution)));
        const auto name="console-envelope-owned/base-"+std::to_string(schema);SavePortableObject(name.c_str(),"producer-wire.json",execution);
        EXPECT_EQ(NmsdkWorker::WrapNativeCompositeExecution(false,base,{},QJsonValue(QJsonValue::Null),"actual-model",0,0),NmsdkWorker::Signed(base));
    }
}
}
TEST(NativeCompositeConsoleArtifacts,ClassicAllPrimaryAndSidecarsMirrored){PortableArtifactMirror<NNeuronTimeLearner>();}
TEST(NativeCompositeConsoleArtifacts,BranchAllPrimaryAndSidecarsMirrored){PortableArtifactMirror<NNeuronTimeLearnerBranch>();}
TEST(NativeCompositeConsoleArtifacts,TamperedExternalMirrorRejected){PortableArtifactMirror<NNeuronTimeLearner>(true);}
TEST(NativeCompositeConsoleArtifacts,ExistingPrimaryNeverOverwritten){PortableArtifactMirror<NNeuronTimeLearner>(false,true);}
TEST(NativeCompositeConsoleArtifacts,ActualAllNPlus2StreamCounters){PortableStreamCounters();}
TEST(NativeCompositeConsoleArtifacts,PreflightKnownZeroAccounting){PortableExecutionEnvelope(true);}
TEST(NativeCompositeConsoleArtifacts,FailedStartNeverInventsArchiveAccounting){PortableExecutionEnvelope(false);}
TEST(NativeCompositeConsoleArtifacts,BaseSchemasKeepOwningNumericTypeAndAllFieldsThroughBytes){PortableExecutionEnvelopeOwnsNumericBase();}


namespace {
template<class Owner> void ActualPortableCliJob(bool defaultSync) {
    const auto package=ActualPortablePackage<Owner>();auto configuration=package["configuration"].toObject();
    configuration["run_id"]=QString("cli-composite-%1%2").arg(NativeCompositeFixture<Owner>::branch?"branch":"classic",defaultSync?"-default-sync":"");
    if(defaultSync){auto search=configuration["search"].toObject();auto tolerances=search["tolerances"].toObject();tolerances["sync"]=.02;
        search["tolerances"]=tolerances;search["maximum_sweeps"]=1;configuration["search"]=search;}
    const auto decoded=DecodeConfiguredNativeTraining(configuration);EXPECT_TRUE(decoded.composite);EXPECT_EQ(MakeConfiguredNativeTrainingPlan(decoded).protocol.schemaVersion,4u);
    const auto job=NmsdkWorker::Signed({{"kind","timelearner_native_training_job"},{"schema_version",1},
        {"owner_class",NativeCompositeFixture<Owner>::branch?"NNeuronTimeLearnerBranch":"NNeuronTimeLearner"},
        {"implementation_id",CompositePackageImplementation},{"configuration",configuration},{"profile_archives",QJsonArray{package["neuron"]}},
        {"optional_modes",QJsonObject{{"sync_capacitance_trim",0},{"post_train_tuning",false},{"auto_calibrate_threshold",false}}},
        {"calculate_mode",1},{"structure_build_mode",1},{"maximum_model_ticks",240000}});
    const auto name=NativeCompositeFixture<Owner>::branch?(defaultSync?"branch-default-sync-job.json":"branch-job.json"):
        (defaultSync?"classic-default-sync-job.json":"classic-job.json");SavePortableObject("native-composite-cli-inputs",name,job);
    EXPECT_EQ(job["configuration"].toObject()["model"].toObject()["inputs"].toArray()[0].toObject()["attachment"],QJsonValue(2));
    EXPECT_EQ(decoded.search.tolerances.sync,defaultSync?.02:.2);
    // The remote CLI must execute these actual profile/source declarations;
    // writing a job is not evidence that Train/evaluate ran or converged.
}
}
TEST(NativeCompositeConsoleJobs,ClassicActualProfileCold6Job){ActualPortableCliJob<NNeuronTimeLearner>(false);}
TEST(NativeCompositeConsoleJobs,BranchActualProfileCold6Job){ActualPortableCliJob<NNeuronTimeLearnerBranch>(false);}
TEST(NativeCompositeConsoleJobs,ClassicDefaultSyncMustNotBecomeExact){ActualPortableCliJob<NNeuronTimeLearner>(true);}
TEST(NativeCompositeConsoleJobs,BranchDefaultSyncMustNotBecomeExact){ActualPortableCliJob<NNeuronTimeLearnerBranch>(true);}

namespace {
enum class FrameSpecTamper { None,MissingFrames,DuplicateControl,MissingControl,ChangedModel,ChangedEvent,ChangedRepeat,WrongGroup };
template<class Owner> void NativeFrameSpecification(FrameSpecTamper tamper=FrameSpecTamper::None,bool referenceTime=false,bool c0=false) {
    NativeCompositeFixture<Owner> f(2000,false,4,c0);
    // Fixed BEFORE queue, independent of the actual selected peak. This test
    // exercises native frame projection; it does not mint a policy proposal.
    CandidateWindowBasinSpecification declared;declared.inputId="input0";declared.assignedInput=0;
    declared.channel=NativeCompositeFixture<Owner>::branch?0u:0u;
    if(referenceTime)declared.referenceTime=CompositeInputWindow{.009,.07};
    else {declared.coordinateMode=CandidateWindowCoordinateMode::CandidateFrame;declared.candidateFrame=CandidateFrameWindow{18,140};}
    f.Run(f.Request(0,"frame-spec2","frame-spec2/reference"),CompositeMeasurementPurpose::Reference);
    ASSERT_TRUE(f.attempt->Measurement())<<f.attempt->RejectionReason();ASSERT_TRUE(f.attempt->Group());
    auto group=*f.attempt->Group();declared.groupId=group.specification.groupId;
    ASSERT_EQ(f.owner->OwnedNativeCapacitanceState().isEmpty(),!c0);
    const auto& original=*f.attempt->Selection()->geometry->measuredMaximum;
    if(tamper==FrameSpecTamper::MissingFrames)declared.candidateFrame=CandidateFrameWindow{18,100000};
    if(tamper==FrameSpecTamper::DuplicateControl)group.witness.omitEachInput.push_back(group.witness.omitEachInput.front());
    if(tamper==FrameSpecTamper::MissingControl)group.witness.omitEachInput.pop_back();
    if(tamper==FrameSpecTamper::ChangedModel)group.witness.fullBefore.currentBaseRevision="changed";
    if(tamper==FrameSpecTamper::ChangedEvent)group.witness.fullBefore.observation.events[0].time+=.0005;
    if(tamper==FrameSpecTamper::ChangedRepeat)group.witness.fullAfter.observation.channels[0].samples[30].rawPotential+=1.;
    if(tamper==FrameSpecTamper::WrongGroup)declared.groupId+="-wrong";
    const auto selected=SelectNativeDeclaredWindowBasinMaximum(declared,f.protocol.compositeMeasurement->geometryPolicy,group);
    if(tamper!=FrameSpecTamper::None) {
        EXPECT_EQ(selected.status,NativeDeclaredWindowBasinStatus::Rejected);EXPECT_FALSE(selected.geometry);EXPECT_FALSE(selected.reasons.empty());
        if(tamper==FrameSpecTamper::MissingFrames)EXPECT_EQ(selected.reasons.front(),"window_frames_not_captured");return;
    }
    ASSERT_EQ(selected.status,NativeDeclaredWindowBasinStatus::Completed);ASSERT_TRUE(selected.geometry);
    ASSERT_EQ(selected.geometry->validity,DeclaredWindowBasinValidity::Valid);ASSERT_TRUE(selected.geometry->measuredMaximum);
    const auto& peak=*selected.geometry->measuredMaximum;const auto& samples=group.witness.fullBefore.observation.channels[0].samples;
    EXPECT_DOUBLE_EQ(peak.rawPotential,original.rawPotential);EXPECT_DOUBLE_EQ(peak.time,original.time);
    EXPECT_DOUBLE_EQ(peak.time,samples.at(peak.firstSample).time);EXPECT_DOUBLE_EQ(peak.plateauEnd,samples.at(peak.lastSample).time);
    EXPECT_FALSE(NativeDeclaredWindowBasinResult::TrainingCertificateEligible);
    if(!referenceTime && !c0) {
        const std::string stage="frame-spec2-candidate";SaveGrowthGroup(f,stage.c_str());
        const std::string directory=std::string(NativeCompositeFixture<Owner>::branch?"branch-growth/":"classic-growth/")+stage;
        SavePortableObject(directory.c_str(),"frame-spec2.json",QJsonObject{{"kind","native_frame_spec2_diagnostic"},{"schema_version",1},
            {"training_certificate_eligible",false},{"frame_specification",EncodeCandidateWindowBasinSpecification(declared)},
            {"geometry_policy",EncodeCompositeGeometryPolicy(f.protocol.compositeMeasurement->geometryPolicy)},
            {"selection",EncodeNativeCompositeSelection(selected)}});
    }
}
}
TEST(NativeCandidateWindowFrames,ClassicActualFrameTimestampsAndOffWithoutC0){NativeFrameSpecification<NNeuronTimeLearner>();}
TEST(NativeCandidateWindowFrames,BranchActualFrameTimestampsAndOffWithoutC0){NativeFrameSpecification<NNeuronTimeLearnerBranch>();}
TEST(NativeCandidateWindowFrames,ClassicReferenceTimeSpec2KeepsSpec1Result){NativeFrameSpecification<NNeuronTimeLearner>(FrameSpecTamper::None,true);}
TEST(NativeCandidateWindowFrames,BranchReferenceTimeSpec2KeepsSpec1Result){NativeFrameSpecification<NNeuronTimeLearnerBranch>(FrameSpecTamper::None,true);}
TEST(NativeCandidateWindowFrames,ActualBoundC0DoesNotInventNewBaseline){NativeFrameSpecification<NNeuronTimeLearner>(FrameSpecTamper::None,false,true);}
TEST(NativeCandidateWindowFrames,MissingActualFramesNeverUseDtPadding){NativeFrameSpecification<NNeuronTimeLearner>(FrameSpecTamper::MissingFrames);}
TEST(NativeCandidateWindowFrames,DuplicateOmissionCannotReachGeometry){NativeFrameSpecification<NNeuronTimeLearner>(FrameSpecTamper::DuplicateControl);}
TEST(NativeCandidateWindowFrames,MissingOmissionCannotReachGeometry){NativeFrameSpecification<NNeuronTimeLearner>(FrameSpecTamper::MissingControl);}
TEST(NativeCandidateWindowFrames,ChangedActualModelCannotReachGeometry){NativeFrameSpecification<NNeuronTimeLearner>(FrameSpecTamper::ChangedModel);}
TEST(NativeCandidateWindowFrames,ChangedActualEventCannotReachGeometry){NativeFrameSpecification<NNeuronTimeLearner>(FrameSpecTamper::ChangedEvent);}
TEST(NativeCandidateWindowFrames,ChangedFullRepeatCannotReachGeometry){NativeFrameSpecification<NNeuronTimeLearner>(FrameSpecTamper::ChangedRepeat);}
TEST(NativeCandidateWindowFrames,ChangedDeclaredGroupCannotReachGeometry){NativeFrameSpecification<NNeuronTimeLearner>(FrameSpecTamper::WrongGroup);}

namespace {
template<class Owner> NativeProbeBindings ObservedBankBindings(NativeCompositeFixture<Owner>& f,bool prepared=false) {
    // Read-only graph DATA for the public bank/selector helpers below. This is
    // not the owner's private executor descriptor or a live-admission factory;
    // never pass it to NativeProbeExecutor. The actual attempt still owns all
    // native lifecycle and scheduler hooks.
    Require(f.modelSpec.editPolicy.inhibition.empty() &&
        std::all_of(f.modelSpec.inputs.begin(),f.modelSpec.inputs.end(),[](const auto& input){return input.synapses==1;}),
        "bank_fixture_requires_single_synapse_without_inhibition");
    NativeProbeBindings b;b.owner=f.owner.Get();b.branch=NativeCompositeFixture<Owner>::branch;
    b.neuron=f.owner->template GetComponentL<NPulseNeuron>("Neuron",true);
    b.dataset=f.owner->template GetComponentL<NDatasetMatrix>("DatasetMatrix",true);
    b.inputCount=f.owner->NumInputDendrite.GetData();
    Require(b.neuron && b.dataset,"bank_fixture_actual_graph_missing");
    if(b.branch && prepared) {
        const auto source=f.owner->template GetComponentL<NPulseGeneratorTransit>("DatasetMatrix.Generator1",true);
        Require(bool(source),"bank_fixture_actual_source_missing");
        // Observe connections, not expected ordinal/path data. With this
        // fixture's Ns=1/no-inhibition scope the prepared Branch has exactly
        // one source-connected synapse; the tests independently check its bank.
        const std::function<void(UContainer*)> collect=[&](UContainer* node) {
            if(auto synapse=dynamic_cast<NPulseSynapseCommon*>(node)) {
                Require(synapse->Input.CanInspectDataSources() && !synapse->Input.UsesExternalDataSource(),
                    "bank_fixture_input_connections_not_inspectable");
                const auto links=synapse->Input.GetDataSources();
                if(links.size()==1 && links.front()==&source->Output)b.soloSynapses.push_back(synapse);
            }
            std::vector<NameT> names;node->GetComponentsList(names);
            for(const auto& name:names) {const auto child=node->GetComponent(name,true);Require(bool(child),"bank_fixture_actual_child_missing");collect(child.Get());}
        };
        collect(b.neuron.Get());Require(b.soloSynapses.size()==1,"bank_fixture_prepared_single_connected_synapse");
    }
    return b;
}

template<class Owner> CandidateWindowPhysicalReadback ActualBankData(NativeCompositeFixture<Owner>& f) {
    // Attachment EXPECTATIONS in tests come from the separately declared fixture
    // model, not from the readback helper's output or its path formatter.
    std::vector<int> attachments;for(const auto& p:f.owner->ReadNativeParameters())attachments.push_back(p.length);
    return ReadNativeCandidateWindowPhysical(ObservedBankBindings(f),attachments,f.protocol,f.modelSpec,
        f.owner->ReadNativeTrainingCapacitance());
}
template<class Owner> void ExpectDeclaredBanks(NativeCompositeFixture<Owner>& f,const CandidateWindowPhysicalReadback& data) {
    ASSERT_EQ(data.inputBanks.size(),f.modelSpec.inputs.size());ASSERT_EQ(data.parameters.size(),f.modelSpec.inputs.size());
    for(std::size_t i=0;i<f.modelSpec.inputs.size();++i) {
        const auto& spec=f.modelSpec.inputs[i];const auto& bank=data.inputBanks[i];
        const std::string path="$.Dendrite"+std::to_string(NativeCompositeFixture<Owner>::branch?1:i+1)+"_"+std::to_string(spec.attachment);
        EXPECT_EQ(data.parameters[i].length,spec.attachment);EXPECT_EQ(data.parameters[i].synapses,spec.synapses);
        EXPECT_EQ(bank.inputOrdinal,i);EXPECT_EQ(bank.inputId,"input"+std::to_string(i));EXPECT_EQ(bank.stimulusId,"pulse"+std::to_string(i));
        EXPECT_EQ(bank.bankPath,path);EXPECT_EQ(bank.receiverPath,path+".ExcChannel");
        ASSERT_EQ(bank.excitationSynapsePaths.size(),std::size_t(spec.synapses));
        EXPECT_EQ(bank.excitationSynapsePaths.front(),path+".ExcSynapse1");
    }
}
template<class Owner> void ActualDistinctBankData(std::size_t n) {
    NativeCompositeFixture<Owner> f(2000,false,n+2,false,true,false,n,7200.,true);const auto data=ActualBankData(f);
    ExpectDeclaredBanks(f,data);EXPECT_FALSE(data.capacitance);EXPECT_EQ(f.preparations,0u);
    for(std::size_t i=0;i<n;++i)EXPECT_EQ(f.modelSpec.inputs[i].attachment,int(n-i));
    if(NativeCompositeFixture<Owner>::branch) {std::set<std::string> banks;for(const auto& b:data.inputBanks)banks.insert(b.bankPath);EXPECT_EQ(banks.size(),n);}
}
template<class Owner> void SaveNativeRoutingControl(NativeCompositeFixture<Owner>& f,std::size_t input,
    const CandidateWindowPhysicalReadback& before,const CandidateWindowPhysicalReadback& after,const QJsonArray& prepared) {
    const auto output=std::getenv("TIMELEARNER_COMPOSITE_OUTPUT");if(!output)return;
    const std::string directory=std::string(NativeCompositeFixture<Owner>::branch?"branch-distinct-routing-N":"classic-distinct-routing-N")+
        std::to_string(f.modelSpec.inputs.size())+"/input-"+std::to_string(input);
    const auto base=QString::fromLocal8Bit(output)+"/"+QString::fromStdString(directory);Require(QDir().mkpath(base),"routing_output_directory");
    const auto write=[&](const QString& name,const QByteArray& bytes){QFile file(base+"/"+name);Require(file.open(QIODevice::WriteOnly|QIODevice::NewOnly),"routing_output_new_only");
        Require(file.write(bytes)==bytes.size() && file.flush(),"routing_output_write");};
    const auto& group=*f.attempt->Group();std::vector<const MatchedOmissionTrace*> traces{&group.witness.fullBefore};
    for(const auto& t:group.witness.omitEachInput)traces.push_back(&t);traces.push_back(&group.witness.fullAfter);
    MatchedOmissionPrimary primary;std::vector<QString> paths;
    for(std::size_t i=0;i<traces.size();++i) {
        const auto name=i==0?QString("full-before.csv"):i+1==traces.size()?QString("full-after.csv"):QString("omit-%1.csv").arg(qulonglong(i-1));
        const auto bytes=EncodeMatchedOmissionPrimaryTrace(*traces[i],group.packets[i]);paths.push_back(name);primary.emplace(name,bytes);write(name,bytes);
    }
    write("matched-witness.json",QJsonDocument(EncodeMatchedOmissionEvidence(group,paths,primary)).toJson());
    write("routing.json",QJsonDocument(QJsonObject{{"kind","native_candidate_window_routing_control"},{"schema_version",1},
        {"diagnostic_only",true},{"training_certificate_eligible",false},{"protocol",EncodeVerificationProtocol(f.protocol)},
        {"expected_fixture_model",EncodeNativeModelSpec(f.modelSpec)},{"assigned_input",double(input)},
        {"source_binding",f.attempt->SourceBinding()},{"source_origin",QString::fromStdString(f.attempt->SourceOrigin())},
        {"before",EncodeCandidateWindowPhysicalReadback(before)},{"after",EncodeCandidateWindowPhysicalReadback(after)},
        {"prepared_routes",prepared},{"selection",f.attempt->Selection()?QJsonValue(EncodeNativeCompositeSelection(*f.attempt->Selection())):QJsonValue(QJsonValue::Null)}}).toJson());
    SaveCompositeBoundary(f,directory.c_str());
}
template<class Owner> void ActualDistinctBankRouting(std::size_t n) {
    NativeCompositeFixture<Owner> f(2000,false,n+2,false,true,false,n,7200.,true);const auto initial=f.Revision();
    for(std::size_t input=0;input<n;++input) {
        const auto before=ActualBankData(f);ExpectDeclaredBanks(f,before);QJsonArray preparations;const auto caller=f.prototype.onPrepared;
        f.prototype.onPrepared=[&,input,caller](const auto& prepared,const auto& spec) {
            if(caller)caller(prepared,spec);const auto b=ObservedBankBindings(f,true);
            EXPECT_NO_THROW(ValidateNativeCandidateWindowPreparedSelector(b,before,f.protocol,f.modelSpec,input,prepared));
            const auto source=f.owner->template GetComponentL<NPulseGeneratorTransit>("DatasetMatrix.Generator1",true);
            QJsonArray connected;
            for(std::size_t i=0;i<n;++i) {
                const auto name="Dendrite"+std::to_string(NativeCompositeFixture<Owner>::branch?1:i+1)+"_"+std::to_string(f.modelSpec.inputs[i].attachment)+".ExcSynapse1";
                const auto synapse=b.neuron->template GetComponentL<NPulseSynapseCommon>(name,true);ASSERT_TRUE(synapse);
                const auto links=synapse->Input.GetDataSources();const bool active=links.size()==1 && links.front()==&source->Output;
                EXPECT_EQ(active,NativeCompositeFixture<Owner>::branch?i==input:true);connected.append(active);
                if(NativeCompositeFixture<Owner>::branch && i==input) {ASSERT_FALSE(b.soloSynapses.empty());EXPECT_EQ(b.soloSynapses.front(),synapse.Get());}
            }
            const auto identity=NmsdkTools::IdentifyModel(b.neuron.Get(),{{&source->Output,"burst"}});
            EXPECT_EQ(identity["sha256"],QJsonValue(QString::fromStdString(prepared.effectiveModelRevision)));
            preparations.append(QJsonObject{{"prepared",EncodeNativeProbePreparation(prepared)},{"actual_effective_identity",identity},{"actual_fixture_bank_connections",connected}});
        };
        const auto limit=(f.prototype.specification.end+.02)*(n+2)+.1;
        f.Run(f.Request(input,"distinct-routing","distinct-routing/"+std::to_string(input)),CompositeMeasurementPurpose::Reference,{},{},limit,600.);
        f.prototype.onPrepared=caller;ASSERT_TRUE(f.attempt->Group());const auto& group=*f.attempt->Group();
        ASSERT_EQ(group.reason,"omission_group_closed")<<f.attempt->RejectionReason();EXPECT_EQ(group.packets.size(),n+2);
        EXPECT_EQ(std::size_t(preparations.size()),n+2);const auto after=ActualBankData(f);ExpectDeclaredBanks(f,after);
        EXPECT_EQ(EncodeCandidateWindowPhysicalReadback(before),EncodeCandidateWindowPhysicalReadback(after));EXPECT_EQ(f.Revision(),initial);
        SaveNativeRoutingControl(f,input,before,after,preparations);
        // Geometry may honestly be Missing/Ambiguous for a declared window.
        // Routing/source dimension coverage makes no Exact or allN target claim.
    }
}
void SharedBankReadbackIsLegitimateData() {
    NativeCompositeFixture<NNeuronTimeLearnerBranch> f(2000,false,4,false,true,false,4);const auto data=ActualBankData(f);
    ExpectDeclaredBanks(f,data);ASSERT_EQ(data.inputBanks.size(),4u);
    EXPECT_EQ(data.inputBanks[0].bankPath,data.inputBanks[1].bankPath);EXPECT_EQ(data.inputBanks[1].bankPath,data.inputBanks[2].bankPath);
    EXPECT_NE(data.inputBanks[2].bankPath,data.inputBanks[3].bankPath);
}
void ActualWrongSelectorDataIsRejected() {
    NativeCompositeFixture<NNeuronTimeLearnerBranch> f(2000,false,4,false,true,false,2,1800.,true);const auto before=ActualBankData(f);
    const auto caller=f.prototype.onPrepared;std::size_t checked=0;
    f.prototype.onPrepared=[&](const auto& prepared,const auto& spec) {
        if(caller)caller(prepared,spec);auto b=ObservedBankBindings(f,true);
        EXPECT_NO_THROW(ValidateNativeCandidateWindowPreparedSelector(b,before,f.protocol,f.modelSpec,1,prepared));
        const auto wrong=b.neuron->GetComponentL<NPulseSynapseCommon>("Dendrite1_2.ExcSynapse1",true);ASSERT_TRUE(wrong);ASSERT_FALSE(b.soloSynapses.empty());
        b.soloSynapses[0]=wrong.Get();EXPECT_THROW(ValidateNativeCandidateWindowPreparedSelector(b,before,f.protocol,f.modelSpec,1,prepared),std::invalid_argument);++checked;
    };
    f.Run(f.Request(1,"wrong-selector","wrong-selector/reference"),CompositeMeasurementPurpose::Reference);EXPECT_EQ(checked,4u);
}
}
TEST(NativeCandidateWindowBanks,ClassicN4ActualDistinctBankReadback){ActualDistinctBankData<NNeuronTimeLearner>(4);}
TEST(NativeCandidateWindowBanks,BranchN4ActualDistinctBankReadback){ActualDistinctBankData<NNeuronTimeLearnerBranch>(4);}
TEST(NativeCandidateWindowBanks,ClassicN6ActualDistinctBankReadback){ActualDistinctBankData<NNeuronTimeLearner>(6);}
TEST(NativeCandidateWindowBanks,BranchN6ActualDistinctBankReadback){ActualDistinctBankData<NNeuronTimeLearnerBranch>(6);}
TEST(NativeCandidateWindowBanks,ClassicN4EachActualInputRoutesNPlus2){ActualDistinctBankRouting<NNeuronTimeLearner>(4);}
TEST(NativeCandidateWindowBanks,BranchN4EachActualInputRoutesNPlus2){ActualDistinctBankRouting<NNeuronTimeLearnerBranch>(4);}
TEST(NativeCandidateWindowBanks,ClassicN6EachActualInputRoutesNPlus2){ActualDistinctBankRouting<NNeuronTimeLearner>(6);}
TEST(NativeCandidateWindowBanks,BranchN6EachActualInputRoutesNPlus2){ActualDistinctBankRouting<NNeuronTimeLearnerBranch>(6);}
TEST(NativeCandidateWindowBanks,BranchSharedBankIsLegitimateButNotDistinct){SharedBankReadbackIsLegitimateData();}
TEST(NativeCandidateWindowBanks,ActualPreparedWrongBankDescriptorRejected){ActualWrongSelectorDataIsRejected();}

namespace {
template<class Owner> void EnableCandidateWindow(NativeCompositeFixture<Owner>& f,const std::string& attemptId="candidate-attempt",
    std::size_t primaryBudget=128u*1024u*1024u,
    std::function<void(CandidateWindowMeasurementContract&)> configure={}) {
    f.attempt.reset();const auto fixed=*f.protocol.compositeMeasurement;
    f.protocol.schemaVersion=5;f.protocol.compositeMeasurement.reset();CandidateWindowMeasurementContract c;
    c.contextPolicy=fixed.contextPolicy;c.geometryPolicy=fixed.geometryPolicy;c.referenceInputWindows=fixed.inputWindows;
    // A declared narrow source/reference window, not adjusted after seeing
    // this family's observations. Growth must use a new candidate-frame spec.
    c.referenceInputWindows.front().endOffset=.035;
    c.candidateWindowPolicy.maximumFeatureTerms=4096;c.candidateWindowPolicy.inputs.resize(f.protocol.inputs.size());
    for(auto& input:c.candidateWindowPolicy.inputs) {
        // An explicit engineering proposal, frozen before capture. Neither the
        // candidate waveform nor its residual is used to tune these values.
        input.delayFramesPerSegment=f.frequency/100;input.baseLeftGuardFrames=f.frequency/100;
        input.baseRightGuardFrames=f.frequency/100;input.hardFirstFrame=1;
        input.hardLastFrame=f.prototype.specification.maximumSamples-1;
        input.maximumWindowFrames=f.frequency/20;
    }
    if(configure)configure(c);
    f.protocol.candidateWindowMeasurement=c;
    const auto groups=64u;const auto n=f.protocol.inputs.size();
    f.attempt=std::make_unique<NativeCompositeTrainingAttempt>(*f.owner,f.protocol,
        CompositeAttemptLimits{groups,groups*(n+2),groups*c.contextPolicy.maximumTotalSamples,120.,7200.},
        NativeCandidateWindowAttemptDeclaration{attemptId,primaryBudget},f.Time(),Wall());
}
template<class Owner> void SaveCandidateWindowGroup(NativeCompositeFixture<Owner>& f,const std::string& stage) {
    const auto output=std::getenv("TIMELEARNER_COMPOSITE_OUTPUT");if(!output)return;
    const auto* test=::testing::UnitTest::GetInstance()->current_test_info();
    Require(test,"window5_current_test_required");
    const auto testId=std::string(test->test_suite_name())+"."+test->name();
    // A stage name is unique within a case, not within a combined invocation.
    // Keep NewOnly and a bounded path component on Windows as well as Linux.
    const auto scope=QCryptographicHash::hash(QByteArray::fromStdString(testId),QCryptographicHash::Sha256).toHex();
    const std::string directory="case-"+scope.toStdString()+"/"+
        (NativeCompositeFixture<Owner>::branch?"branch-native-window5/":"classic-native-window5/")+stage;
    const auto base=QString::fromLocal8Bit(output)+"/"+QString::fromStdString(directory);Require(QDir().mkpath(base),"window5_output_directory");
    const auto write=[&](const QString& name,const QByteArray& bytes){QFile file(base+"/"+name);Require(file.open(QIODevice::WriteOnly|QIODevice::NewOnly),"window5_output_new_only");
        Require(file.write(bytes)==bytes.size() && file.flush(),"window5_output_write");};
    const auto record=f.attempt->Record();QJsonArray raw;
    for(std::size_t i=0;i<record.rawTrials.size();++i) {
        const auto& trial=record.rawTrials[i];const auto path=QString("raw-%1.csv").arg(qulonglong(i));
        write(path,EncodeCompositeRawPrimary(trial));raw.append(QJsonObject{{"path",path},{"prepared",EncodeNativeProbePreparation(trial.prepared)},
            {"actual_specification",EncodeNativeProbeSpecification(trial.actual)},{"packet",trial.packet?QJsonValue(EncodeNativeProbeEvidence(*trial.packet)):QJsonValue(QJsonValue::Null)}});
    }
    const auto& group=record.group;const bool complete=record.groupState==NativeMatchedOmissionState::Completed;
    if(complete) {
        std::vector<QString> paths;MatchedOmissionPrimary primary;
        for(std::size_t i=0;i<record.rawTrials.size();++i){const auto path=QString("raw-%1.csv").arg(qulonglong(i));paths.push_back(path);primary.emplace(path,EncodeCompositeRawPrimary(record.rawTrials[i]));}
        write("matched-witness.json",QJsonDocument(EncodeMatchedOmissionEvidence(group,paths,primary)).toJson());
    }
    write("window5-boundary.json",QJsonDocument(QJsonObject{{"kind","native_candidate_window5_factory_fixture"},{"schema_version",1},
        {"training_certificate_eligible",false},{"protocol",EncodeVerificationProtocol(f.protocol)},
        {"source_binding",f.attempt->SourceBinding()},{"source_origin",QString::fromStdString(f.attempt->SourceOrigin())},
        {"owner_family_binding",QString::fromStdString(f.attempt->OwnerFamilyBinding())},{"group_id",QString::fromStdString(record.groupId)},
        {"candidate_binding",ParseStrictNativeJsonObject(record.candidateBindingJson,128u*1024u*1024u)},
        {"method_specification",record.candidateWindowSpecification?QJsonValue(EncodeCandidateWindowBasinSpecification(*record.candidateWindowSpecification)):QJsonValue(QJsonValue::Null)},
        {"proposal",record.windowProposal?QJsonValue(EncodeCandidateWindowProposalData(*record.windowProposal)):QJsonValue(QJsonValue::Null)},
        {"semantic_proof_id",QString::fromStdString(record.semanticProofId)},{"complete_group",complete},{"raw_trials",raw},
        {"reason",QString::fromStdString(record.reason)},{"selection",record.selection?QJsonValue(EncodeNativeCompositeSelection(*record.selection)):QJsonValue(QJsonValue::Null)}}).toJson());
    SaveCompositeBoundary(f,directory.c_str());
}
template<class Owner> CapturedReferences CaptureWindowReferences(NativeCompositeFixture<Owner>& f,bool save=true,const std::string& prefix="reference",
    const std::string& attemptId="candidate-attempt",double groupLimit=2.) {
    f.referenceMeasurements.clear();
    for(std::size_t i=0;i<f.protocol.inputs.size();++i) {
        const std::string run=attemptId+"/capture/1";
        f.Run(f.Request(i,run,run+"/"+std::to_string(i)),CompositeMeasurementPurpose::Reference,{},{},groupLimit);
        if(save)SaveCandidateWindowGroup(f,prefix+"-"+std::to_string(i));
        Require(bool(f.attempt->Measurement()),f.attempt->RejectionReason().c_str());
        f.referenceMeasurements.push_back(*f.attempt->Measurement());EXPECT_EQ(f.attempt->CandidateWindowReferences(),nullptr);
    }
    auto references=CapturedReferences::CaptureComposite(f.protocol,f.referenceMeasurements);
    f.attempt->CompleteCandidateWindowReferences(references);return references;
}
template<class Owner> void WindowReferencesThenCandidate(unsigned hz=2000,bool c0=false,bool growth=false) {
    NativeCompositeFixture<Owner> f(hz,false,64,c0,true);EnableCandidateWindow(f);
    const auto initial=f.owner->ReadNativeParameters();const auto originalC0=f.owner->OwnedNativeCapacitanceState();
    const auto refs=CaptureWindowReferences(f);ASSERT_TRUE(f.attempt->CandidateWindowReferences());
    EXPECT_EQ(f.attempt->CandidateWindowReferences()->InputCount(),2u);EXPECT_EQ(refs.Inputs().size(),2u);
    const auto origin=f.attempt->SourceOrigin(),family=f.attempt->OwnerFamilyBinding();
    if(growth) {
        auto parameters=initial;parameters[0].length=3;const auto edit=f.owner->ApplyNativeParameters(parameters);
        ASSERT_EQ(edit.status,NativeEditStatus::Applied)<<edit.reason;ASSERT_NE(f.Revision(),refs.InitialModelRevision());
    }
    const auto request=f.Request(0,"candidate-attempt","candidate-attempt/search/1",growth?1:0);
    bool prepared=false;f.Run(request,CompositeMeasurementPurpose::Search,[&](const auto&){prepared=true;});
    SaveCandidateWindowGroup(f,growth?"candidate-growth":c0?"candidate-C0":hz==20000?"candidate-20000":"candidate");
    ASSERT_TRUE(prepared);ASSERT_TRUE(f.attempt->Measurement())<<f.attempt->RejectionReason();
    const auto record=f.attempt->Record();ASSERT_TRUE(record.windowProposal);ASSERT_TRUE(record.candidateWindowSpecification);
    const auto& proposal=*record.windowProposal;EXPECT_EQ(proposal.reference.initialParameters,initial);
    EXPECT_EQ(proposal.referenceProofId,refs.Inputs()[0].semanticProofId);EXPECT_EQ(proposal.sourceOrigin,origin);EXPECT_EQ(proposal.ownerFamilyBinding,family);
    EXPECT_EQ(record.candidateWindowSpecification->coordinateMode,CandidateWindowCoordinateMode::CandidateFrame);
    EXPECT_EQ(record.candidateWindowSpecification->candidateFrame,proposal.computation.window);
    const auto& peak=*record.selection->geometry->measuredMaximum;const auto& full=record.group.witness.fullBefore.observation;
    const auto& samples=full.channels.at(0).samples;
    EXPECT_DOUBLE_EQ(peak.time,samples.at(peak.firstSample).time);EXPECT_DOUBLE_EQ(peak.rawPotential,samples.at(peak.firstSample).rawPotential);
    EXPECT_GE(peak.firstSample,proposal.computation.window->firstFrame);EXPECT_LE(peak.lastSample,proposal.computation.window->lastFrame);
    if(growth) {
        EXPECT_GT(peak.firstSample,proposal.reference.lastFrame+std::uint64_t(hz/1000));
        EXPECT_GT(peak.time-full.begin,f.protocol.candidateWindowMeasurement->referenceInputWindows[0].endOffset);
        EXPECT_EQ(proposal.computation.lengthChange,1u);EXPECT_EQ(proposal.computation.shiftFrames,std::int64_t(hz/100));
    }
    EXPECT_EQ(f.owner->OwnedNativeCapacitanceState(),originalC0); // Off has no invented baseline; bound C0 remains the original family.
    EXPECT_EQ(record.semanticProofId,CandidateWindowTrainingSemanticProofId(f.protocol,record));
    auto nonfinitePrimary=record;
    nonfinitePrimary.group.witness.fullBefore.observation.channels.at(0).samples.at(1).rawPotential=std::numeric_limits<double>::quiet_NaN();
    EXPECT_THROW(CandidateWindowTrainingSemanticProofId(f.protocol,nonfinitePrimary),std::invalid_argument);
    const auto binding=CandidateWindowProposalReplayFactory::CheckCandidateBinding(*f.attempt->CandidateWindowReferences(),f.protocol,
        ParseStrictNativeJsonObject(record.candidateBindingJson,128u*1024u*1024u));
    EXPECT_NO_THROW(CandidateWindowProposalReplayFactory::Replay(*f.attempt->CandidateWindowReferences(),f.protocol,binding,request,
        "candidate-attempt",record.groupId,f.prototype.specification.maximumSamples,CompositeMeasurementPurpose::Search,proposal));
    auto falseArithmetic=proposal;++falseArithmetic.computation.shiftFrames;
    falseArithmetic.windowRecipeId=NmsdkTools::CanonicalModelDataSha256(CandidateWindowRecipeContent(falseArithmetic)).toStdString();
    falseArithmetic.measurementInstanceId=NmsdkTools::CanonicalModelDataSha256(CandidateWindowInstanceContent(falseArithmetic)).toStdString();
    EXPECT_THROW(CandidateWindowProposalReplayFactory::Replay(*f.attempt->CandidateWindowReferences(),f.protocol,binding,request,
        "candidate-attempt",record.groupId,f.prototype.specification.maximumSamples,CompositeMeasurementPurpose::Search,falseArithmetic),std::invalid_argument);
    // This step supplies measurement factories, not a new search/final admission.
    FinalVerificationSession final(refs,{"candidate-attempt/final/1",f.Revision(),4,0,0});ASSERT_TRUE(final.NextRequest());
    EXPECT_THROW(final.ArmComposite(f.attempt->Measurement()->Prepared()),std::invalid_argument);
    EXPECT_THROW(final.ConsumeComposite(*f.attempt->Measurement(),f.Revision()),std::invalid_argument);EXPECT_FALSE(final.Certificate());
}
enum class WindowReferenceStop { NeedSetter,NeedDirect,NeedConnected,Reset,Default,ChangedModel,RebuiltSameSemanticGraph };
template<class Owner> void WindowReferenceBoundary(WindowReferenceStop action) {
    NativeCompositeFixture<Owner> f(2000,false,64,false,true,action==WindowReferenceStop::NeedConnected);EnableCandidateWindow(f);
    std::vector<ValidatedCompositeMeasurement> evidence;
    for(std::size_t i=0;i<2;++i){const std::string run="candidate-attempt/capture/1";
        f.Run(f.Request(i,run,run+"/"+std::to_string(i)),CompositeMeasurementPurpose::Reference);
        ASSERT_TRUE(f.attempt->Measurement())<<f.attempt->RejectionReason();evidence.push_back(*f.attempt->Measurement());}
    const auto refs=CapturedReferences::CaptureComposite(f.protocol,evidence);
    if(action==WindowReferenceStop::NeedSetter)f.owner->IsNeedToTrain=false;
    if(action==WindowReferenceStop::NeedDirect)f.owner->IsNeedToTrain.SetDataDirect(false);
    if(action==WindowReferenceStop::NeedConnected)f.flag->Value=false;
    if(action==WindowReferenceStop::Reset)f.owner->Reset();
    if(action==WindowReferenceStop::Default)f.owner->Default();
    if(action==WindowReferenceStop::ChangedModel){auto p=f.owner->ReadNativeParameters();p[0].resistance*=1.01;
        ASSERT_EQ(f.owner->ApplyNativeParameters(p).status,NativeEditStatus::Applied);}
    if(action==WindowReferenceStop::RebuiltSameSemanticGraph) {
        const auto original=f.owner->ReadNativeParameters();auto grown=original;grown[0].length=3;
        ASSERT_EQ(f.owner->ApplyNativeParameters(grown).status,NativeEditStatus::Applied);
        ASSERT_EQ(f.owner->ApplyNativeParameters(original).status,NativeEditStatus::Applied);
        ASSERT_EQ(f.Revision(),refs.InitialModelRevision());
    }
    EXPECT_THROW(f.attempt->CompleteCandidateWindowReferences(refs),std::exception);EXPECT_EQ(f.attempt->CandidateWindowReferences(),nullptr);
}
void PartialWindowReferencesCannotQueueCandidate() {
    NativeCompositeFixture<NNeuronTimeLearner> f(2000,false,64,false,true);EnableCandidateWindow(f);
    f.Run(f.Request(0,"candidate-attempt/capture/1","candidate-attempt/capture/1/0"),CompositeMeasurementPurpose::Reference);
    ASSERT_TRUE(f.attempt->Measurement())<<f.attempt->RejectionReason();EXPECT_EQ(f.attempt->CandidateWindowReferences(),nullptr);
    EXPECT_THROW(CapturedReferences::CaptureComposite(f.protocol,{*f.attempt->Measurement()}),std::invalid_argument);
    EXPECT_THROW(f.attempt->StartMeasurement(f.Request(0,"candidate-attempt","candidate-attempt/search/1"),CompositeMeasurementPurpose::Search,
        f.prototype,2.,300.,f.Time(),Wall()),std::invalid_argument);
    EXPECT_EQ(f.attempt->IssuedNativeProbes(),4u);
}
void WindowPrimaryReservationRejectsBeforeQueue() {
    NativeCompositeFixture<NNeuronTimeLearner> f(2000,false,64,false,true);EnableCandidateWindow(f,"candidate-attempt",1);
    EXPECT_THROW(f.attempt->StartMeasurement(f.Request(0,"candidate-attempt/capture/1","candidate-attempt/capture/1/0"),CompositeMeasurementPurpose::Reference,
        f.prototype,2.,300.,f.Time(),Wall()),CompositeTrainingBudgetExhausted);
    EXPECT_EQ(f.attempt->IssuedNativeProbes(),0u);EXPECT_EQ(f.rawSamples,0u);
}
}
TEST(NativeCandidateWindowFactory,ClassicCompleteReferencesAndActualReplayedCandidate){WindowReferencesThenCandidate<NNeuronTimeLearner>();}
TEST(NativeCandidateWindowFactory,BranchCompleteReferencesAndActualReplayedCandidate){WindowReferencesThenCandidate<NNeuronTimeLearnerBranch>();}
TEST(NativeCandidateWindowFactory,Classic20000ActualReplayedCandidate){WindowReferencesThenCandidate<NNeuronTimeLearner>(20000);}
TEST(NativeCandidateWindowFactory,Branch20000ActualReplayedCandidate){WindowReferencesThenCandidate<NNeuronTimeLearnerBranch>(20000);}
TEST(NativeCandidateWindowFactory,ClassicGrowthKeepsImmutableP0AndUsesMovedFrameWindow){WindowReferencesThenCandidate<NNeuronTimeLearner>(2000,false,true);}
TEST(NativeCandidateWindowFactory,BranchGrowthKeepsImmutableP0AndUsesMovedFrameWindow){WindowReferencesThenCandidate<NNeuronTimeLearnerBranch>(2000,false,true);}
TEST(NativeCandidateWindowFactory,BoundC0UsesOriginalFamily){WindowReferencesThenCandidate<NNeuronTimeLearner>(2000,true);}
TEST(NativeCandidateWindowFactory,PartialReferencesNeverReleaseSeedSet){PartialWindowReferencesCannotQueueCandidate();}
TEST(NativeCandidateWindowFactory,PrimaryByteReservationBeforeQueue){WindowPrimaryReservationRejectsBeforeQueue();}
TEST(NativeCandidateWindowFactory,NeedSetterFalseBeforeReferenceCompletion){WindowReferenceBoundary<NNeuronTimeLearner>(WindowReferenceStop::NeedSetter);}
TEST(NativeCandidateWindowFactory,NeedDirectFalseBeforeReferenceCompletion){WindowReferenceBoundary<NNeuronTimeLearner>(WindowReferenceStop::NeedDirect);}
TEST(NativeCandidateWindowFactory,ConnectedNeedFalseBeforeReferenceCompletion){WindowReferenceBoundary<NNeuronTimeLearnerBranch>(WindowReferenceStop::NeedConnected);}
TEST(NativeCandidateWindowFactory,OwnerResetExpiresPreparedReferences){WindowReferenceBoundary<NNeuronTimeLearner>(WindowReferenceStop::Reset);}
TEST(NativeCandidateWindowFactory,OwnerDefaultExpiresPreparedReferences){WindowReferenceBoundary<NNeuronTimeLearnerBranch>(WindowReferenceStop::Default);}
TEST(NativeCandidateWindowFactory,ChangedNativeModelBeforeReferenceCompletion){WindowReferenceBoundary<NNeuronTimeLearner>(WindowReferenceStop::ChangedModel);}
TEST(NativeCandidateWindowFactory,RebuiltSameSemanticGraphCannotReviveReferences){WindowReferenceBoundary<NNeuronTimeLearner>(WindowReferenceStop::RebuiltSameSemanticGraph);}

namespace {
template<class Owner> const NativeCompositeArchiveDocument& ActualWindowArchive(bool c0=false) {
    static std::map<bool,NativeCompositeArchiveDocument> cached;const auto found=cached.find(c0);if(found!=cached.end())return found->second;
    NativeCompositeFixture<Owner> f(2000,false,64,c0,true);EnableCandidateWindow(f);CaptureWindowReferences(f);
    f.Run(f.Request(0,"candidate-attempt","candidate-attempt/search/1"),CompositeMeasurementPurpose::Search);
    Require(bool(f.attempt->Measurement()),f.attempt->RejectionReason().c_str());
    auto archive=EncodeNativeCandidateWindowTrainingArchive(*f.attempt);
    const auto name=NativeCompositeFixture<Owner>::branch?(c0?"branch-window-archive2-C0":"branch-window-archive2"):
        (c0?"classic-window-archive2-C0":"classic-window-archive2");
    SaveCompositeArchive(archive,name);SaveCompositeBoundary(f,name);
    return cached.emplace(c0,std::move(archive)).first->second;
}
template<class Owner> void WindowArchiveReplay(bool c0=false) {
    const auto& archive=ActualWindowArchive<Owner>(c0);const auto decoded=DecodeNativeCompositeTrainingArchive(archive.document,[&](const QString& p){return archive.primary.at(p);});
    EXPECT_EQ(decoded.Document(),archive.document);EXPECT_EQ(decoded.Protocol().schemaVersion,5u);EXPECT_EQ(decoded.ReferenceGroups().size(),2u);
    EXPECT_TRUE(decoded.FinalGroups().empty());const auto refs=CandidateWindowPortableReferenceFactory::Replay(decoded);
    EXPECT_EQ(refs.InputCount(),2u);EXPECT_EQ(refs.SourceOrigin(),decoded.SourceOrigin());EXPECT_EQ(refs.OwnerFamilyBinding(),decoded.OwnerFamilyBinding());
    EXPECT_NO_THROW(DecodeNativeCompositeTrainingArchive(QJsonDocument(archive.document).toJson(QJsonDocument::Compact)));
    EXPECT_THROW(CompositePortableTrainingProof::Replay(decoded,VerificationTolerances{},decoded.Records().back().logical.baseModelRevision,0),std::invalid_argument);
}
void WindowArchiveReject(const std::function<void(QJsonObject&)>& tamper) {
    auto data=ActualWindowArchive<NNeuronTimeLearner>().document;tamper(data);RebindArchive(data);
    EXPECT_THROW(DecodeNativeCompositeTrainingArchive(data),std::invalid_argument);
}
void MutateWindowRecord(QJsonObject& data,int index,const std::function<void(QJsonObject&)>& tamper) {
    auto records=data["records"].toArray();auto record=records[index].toObject();tamper(record);records[index]=record;data["records"]=records;
}
void WindowArchiveRename() {
    const auto& source=ActualWindowArchive<NNeuronTimeLearner>();auto data=source.document;auto records=data["records"].toArray();std::map<QString,QString> names;
    for(int i=0;i<records.size();++i) {auto record=records[i].toObject();auto raw=record["raw_trials"].toArray();auto native=record["native_group"].toObject();auto traces=native["traces"].toArray();
        for(int j=0;j<raw.size();++j){auto item=raw[j].toObject();auto ref=item["primary_ref"].toObject();const auto old=ref["relative_path"].toString();const auto name="renamed/"+old;
            names.emplace(name,old);ref["relative_path"]=name;item["primary_ref"]=ref;raw[j]=item;auto trace=traces[j].toObject();trace["relative_path"]=name;traces[j]=trace;}
        record["raw_trials"]=raw;native["traces"]=traces;record["native_group"]=native;records[i]=record;}
    data["records"]=records;RebindArchive(data);EXPECT_NE(data["artifact_document_sha256"],source.document["artifact_document_sha256"]);
    const auto replay=DecodeNativeCompositeTrainingArchive(data,[&](const QString& name){return source.primary.at(names.at(name));});
    const auto original=DecodeNativeCompositeTrainingArchive(source.document);ASSERT_EQ(replay.Records().size(),original.Records().size());
    for(std::size_t i=0;i<replay.Records().size();++i)EXPECT_EQ(replay.Records()[i].semanticProofId,original.Records()[i].semanticProofId);
}
void ReboundWindowClaimStillRequiresReplay(bool falsePhysicalReadback) {
    const auto& original=ActualWindowArchive<NNeuronTimeLearner>();const auto decoded=DecodeNativeCompositeTrainingArchive(original.document);
    auto record=decoded.Records().back();ASSERT_TRUE(record.windowProposal);auto& proposal=*record.windowProposal;
    if(falsePhysicalReadback) {
        auto binding=ParseStrictNativeJsonObject(record.candidateBindingJson,128u*1024u*1024u);auto physical=binding["physical_readback"].toObject();
        auto values=physical["parameters"].toArray();auto first=values[0].toObject();first["resistance"]=first["resistance"].toDouble()*1.1;
        values[0]=first;physical["parameters"]=values;binding["physical_readback"]=physical;
        record.candidateBindingJson=QJsonDocument(binding).toJson(QJsonDocument::Compact).toStdString();
        proposal.candidateBinding=NmsdkTools::CanonicalModelDataSha256(binding).toStdString();proposal.candidate.parameters[0].resistance*=1.1;
        proposal.computation=CalculateCandidateWindowArithmetic(decoded.Protocol().candidateWindowMeasurement->candidateWindowPolicy,proposal.reference,proposal.candidate);
        ASSERT_EQ(proposal.computation.status,CandidateWindowComputationStatus::Computed);
    } else ++proposal.computation.shiftFrames;
    proposal.windowRecipeId=NmsdkTools::CanonicalModelDataSha256(CandidateWindowRecipeContent(proposal)).toStdString();
    proposal.measurementInstanceId=NmsdkTools::CanonicalModelDataSha256(CandidateWindowInstanceContent(proposal)).toStdString();
    EXPECT_NO_THROW(DecodeCandidateWindowProposalData(EncodeCandidateWindowProposalData(proposal)));
    record.semanticProofId=CandidateWindowTrainingSemanticProofId(decoded.Protocol(),record);
    auto data=original.document;MutateWindowRecord(data,2,[&](auto& wire){wire["window_proposal"]=EncodeCandidateWindowProposalData(proposal);
        const auto binding=ParseStrictNativeJsonObject(record.candidateBindingJson,128u*1024u*1024u);wire["candidate_binding"]=binding;
        wire["candidate_witness_id"]=NmsdkTools::CanonicalModelDataSha256(binding);auto measured=wire["measurement"].toObject();
        measured["semantic_proof_id"]=QString::fromStdString(record.semanticProofId);wire["measurement"]=measured;});RebindArchive(data);
    // Every public content ID is self-consistent; rejection must still follow
    // from real graph/control-knob or independently recomputed policy facts.
    EXPECT_THROW(DecodeNativeCompositeTrainingArchive(data),std::invalid_argument);
}
void WindowInstanceBindingIsSemanticContent() {
    const auto& original=ActualWindowArchive<NNeuronTimeLearner>();const auto decoded=DecodeNativeCompositeTrainingArchive(original.document);
    auto record=decoded.Records().back();const auto changed=record.group.specification.modelInstanceBinding+"-changed";
    record.group.specification.modelInstanceBinding=changed;record.group.witness.fullBefore.modelInstanceBinding=changed;
    record.group.witness.fullAfter.modelInstanceBinding=changed;for(auto& control:record.group.witness.omitEachInput)control.modelInstanceBinding=changed;
    EXPECT_NE(CandidateWindowTrainingSemanticProofId(decoded.Protocol(),record),record.semanticProofId);
    auto data=original.document;MutateWindowRecord(data,2,[&](auto& r){auto native=r["native_group"].toObject();
        auto spec=native["specification"].toObject();spec["model_instance_binding"]=QString::fromStdString(changed);native["specification"]=spec;
        auto traces=native["traces"].toArray();for(int i=0;i<traces.size();++i){auto trace=traces[i].toObject();auto binding=trace["binding"].toObject();
            binding["model_instance_binding"]=QString::fromStdString(changed);trace["binding"]=binding;traces[i]=trace;}
        native["traces"]=traces;r["native_group"]=native;});RebindArchive(data);
    // Consistent changed opaque labels are DATA, not a new execution claim.
    // They nevertheless cannot reuse the previous measurement content ID.
    EXPECT_THROW(DecodeNativeCompositeTrainingArchive(data),std::invalid_argument);
}
template<class Owner> void WindowArchiveWarm(bool c0=false) {
    NativeCompositeFixture<Owner> f(2000,false,64,c0,true);EnableCandidateWindow(f);const auto references=CaptureWindowReferences(f);
    const auto cold=EncodeNativeCandidateWindowTrainingArchive(*f.attempt);const auto replay=DecodeNativeCompositeTrainingArchive(cold.document);
    const auto originalParameters=f.owner->ReadNativeParameters();const auto source=f.attempt->SourceOrigin(),family=f.attempt->OwnerFamilyBinding();
    f.attempt.reset();auto candidate=originalParameters;candidate[0].length=3;
    const auto edit=f.owner->ApplyNativeParameters(candidate);ASSERT_EQ(edit.status,NativeEditStatus::Applied)<<edit.reason;
    f.owner->Reset();f.owner->IsNeedToTrain=true;const auto& context=f.protocol.candidateWindowMeasurement->contextPolicy;
    f.attempt=std::make_unique<NativeCompositeTrainingAttempt>(*f.owner,replay,CompositeAttemptLimits{64,256,64*context.maximumTotalSamples,120.,7200.},
        NativeCandidateWindowAttemptDeclaration{"warm-candidate",128u*1024u*1024u},f.Time(),Wall());
    ASSERT_TRUE(f.attempt->CandidateWindowReferences());EXPECT_EQ(f.attempt->SourceOrigin(),source);EXPECT_EQ(f.attempt->OwnerFamilyBinding(),family);
    EXPECT_EQ(f.attempt->IssuedGroups(),0u);EXPECT_EQ(f.attempt->IssuedNativeProbes(),0u);
    f.Run(f.Request(0,"warm-candidate","warm-candidate/search/1",1),CompositeMeasurementPurpose::Search);ASSERT_TRUE(f.attempt->Measurement())<<f.attempt->RejectionReason();
    const auto record=f.attempt->Record();ASSERT_TRUE(record.windowProposal);EXPECT_EQ(record.windowProposal->reference.initialParameters,originalParameters);
    EXPECT_EQ(record.windowProposal->referenceProofId,references.Inputs()[0].semanticProofId);EXPECT_EQ(record.windowProposal->computation.lengthChange,1u);
    EXPECT_EQ(f.attempt->CandidateWindowRecords().size(),3u);const auto after=EncodeNativeCandidateWindowTrainingArchive(*f.attempt);
    const auto decoded=DecodeNativeCompositeTrainingArchive(after.document);EXPECT_EQ(decoded.ReferenceGroups(),replay.ReferenceGroups());
    EXPECT_EQ(decoded.CurrentAttemptId(),"warm-candidate");EXPECT_EQ(decoded.Records()[0].semanticProofId,replay.Records()[0].semanticProofId);
    const auto counters=after.document["counters"].toObject();EXPECT_EQ(counters["attempt"].toObject()["logical_groups"],QJsonValue(1));
    EXPECT_EQ(counters["archive"].toObject()["groups"],QJsonValue(3));
    const auto name=NativeCompositeFixture<Owner>::branch?(c0?"branch-window-warm2-C0":"branch-window-warm2"):(c0?"classic-window-warm2-C0":"classic-window-warm2");
    SaveCompositeArchive(after,name);SaveCompositeBoundary(f,name);
}
void WindowPartialArchive() {
    NativeCompositeFixture<NNeuronTimeLearner> f(2000,false,64,false,true);EnableCandidateWindow(f);CaptureWindowReferences(f);
    bool stopped=false;f.Run(f.Request(0,"candidate-attempt","candidate-attempt/search/1"),CompositeMeasurementPurpose::Search,{},[&](){
        if(!stopped && f.rawSamples){stopped=true;f.owner->IsNeedToTrain.SetDataDirect(false);}});
    ASSERT_TRUE(stopped);EXPECT_FALSE(f.attempt->Measurement());const auto archive=EncodeNativeCandidateWindowTrainingArchive(*f.attempt);
    const auto replay=DecodeNativeCompositeTrainingArchive(archive.document);ASSERT_EQ(replay.Records().size(),3u);
    EXPECT_FALSE(replay.Records().back().consumed);EXPECT_TRUE(replay.Records().back().semanticProofId.empty());
    EXPECT_NO_THROW(CandidateWindowPortableReferenceFactory::Replay(replay));SaveCompositeArchive(archive,"classic-window-partial2");SaveCompositeBoundary(f,"classic-window-partial2");
    auto promoted=archive.document;MutateWindowRecord(promoted,2,[](auto& r){r["consumed"]=true;r["training_requested_at_consume"]=true;});RebindArchive(promoted);
    EXPECT_THROW(DecodeNativeCompositeTrainingArchive(promoted),std::invalid_argument);
}
template<class Owner> void WindowDimensionArchive(std::size_t n) {
    NativeCompositeFixture<Owner> f(2000,false,64,false,true,false,n,7200.,true);EnableCandidateWindow(f);
    for(std::size_t input=0;input<n;++input) {
        const std::string run="candidate-attempt/capture/1";const auto limit=(f.prototype.specification.end+.02)*(n+2)+.1;
        f.Run(f.Request(input,run,run+"/"+std::to_string(input)),CompositeMeasurementPurpose::Reference,{},{},limit,600.);
        ASSERT_TRUE(f.attempt->Group());const auto record=f.attempt->Record();ASSERT_EQ(record.groupState,NativeMatchedOmissionState::Completed)<<record.reason;
        EXPECT_EQ(record.group.packets.size(),n+2);EXPECT_EQ(record.rawTrials.size(),n+2);EXPECT_EQ(record.logical.inputIndex,input);
        EXPECT_EQ(f.attempt->CandidateWindowReferences(),nullptr);
        // Independent declared fixture expectations, not helper-formatted paths.
        const auto readback=ParseStrictNativeJsonObject(record.candidateBindingJson,128u*1024u*1024u)["physical_readback"].toObject()["input_banks"].toArray();
        ASSERT_EQ(std::size_t(readback.size()),n);
        for(std::size_t i=0;i<n;++i)EXPECT_EQ(readback[int(i)].toObject()["bank_path"],QString("$.Dendrite%1_%2").arg(NativeCompositeFixture<Owner>::branch?1:int(i+1)).arg(int(n-i)));
    }
    const auto archive=EncodeNativeCandidateWindowTrainingArchive(*f.attempt);const auto decoded=DecodeNativeCompositeTrainingArchive(archive.document);
    EXPECT_EQ(decoded.Records().size(),n);EXPECT_TRUE(decoded.ReferenceGroups().empty());EXPECT_TRUE(decoded.FinalGroups().empty());
    EXPECT_THROW(CandidateWindowPortableReferenceFactory::Replay(decoded),std::invalid_argument);
    const auto name=std::string(NativeCompositeFixture<Owner>::branch?"branch-window-distinct2-N":"classic-window-distinct2-N")+std::to_string(n);
    SaveCompositeArchive(archive,name.c_str());SaveCompositeBoundary(f,name.c_str());
    // Positive actual dimension/routing closure; geometry/targets remain
    // honestly unpromoted. This does not promise allN training convergence.
}
}
TEST(NativeCandidateWindowArchive,ClassicActualPrimaryReplaysCompleteReferencesAndProposal){WindowArchiveReplay<NNeuronTimeLearner>();}
TEST(NativeCandidateWindowArchive,BranchActualPrimaryReplaysCompleteReferencesAndProposal){WindowArchiveReplay<NNeuronTimeLearnerBranch>();}
TEST(NativeCandidateWindowArchive,ActualBoundC0MapsReplayedWithoutFakeBaseline){WindowArchiveReplay<NNeuronTimeLearner>(true);}
TEST(NativeCandidateWindowArchive,CsvRenameChangesArtifactDocumentOnly){WindowArchiveRename();}
TEST(NativeCandidateWindowArchive,MissingExternalPrimaryNeverFallsBack){const auto& a=ActualWindowArchive<NNeuronTimeLearner>();EXPECT_THROW(DecodeNativeCompositeTrainingArchive(a.document,[](const QString&){return QByteArray{};}),std::invalid_argument);}
TEST(NativeCandidateWindowArchive,ChangedPrimaryRejected){const auto& a=ActualWindowArchive<NNeuronTimeLearner>();EXPECT_THROW(DecodeNativeCompositeTrainingArchive(a.document,[&](const QString& p){return a.primary.at(p)+"0";}),std::invalid_argument);}
TEST(NativeCandidateWindowArchive,NewRecordCannotMasqueradeAsArchive1){WindowArchiveReject([](auto& a){a["schema_version"]=1;});}
TEST(NativeCandidateWindowArchive,Protocol4CannotCarryArchive2){WindowArchiveReject([](auto& a){auto p=a["protocol"].toObject();p["schema_version"]=4;a["protocol"]=p;});}
TEST(NativeCandidateWindowArchive,IncompleteSelectedReferencesCannotMintProposalAuthority){WindowArchiveReject([](auto& a){auto refs=a["reference_group_ids"].toArray();refs.removeLast();a["reference_group_ids"]=refs;});}
TEST(NativeCandidateWindowArchive,ChangedReferenceFrameOrNativeInstanceBindingRejected){WindowArchiveReject([](auto& a){MutateWindowRecord(a,2,[](auto& r){auto p=r["window_proposal"].toObject();auto seed=p["reference"].toObject();seed["first_frame"]=seed["first_frame"].toDouble()+1;p["reference"]=seed;r["window_proposal"]=p;});});WindowInstanceBindingIsSemanticContent();}
TEST(NativeCandidateWindowArchive,ChangedPolicyRejectedBeforeAuthority){WindowArchiveReject([](auto& a){auto p=a["protocol"].toObject();auto c=p["composite_measurement"].toObject();auto w=c["candidate_window_policy"].toObject();w["maximum_feature_terms"]=true;c["candidate_window_policy"]=w;p["composite_measurement"]=c;a["protocol"]=p;});}
TEST(NativeCandidateWindowArchive,ChangedCandidateReadbackRejected){WindowArchiveReject([](auto& a){MutateWindowRecord(a,2,[](auto& r){auto b=r["candidate_binding"].toObject();auto physical=b["physical_readback"].toObject();auto parameters=physical["parameters"].toArray();auto first=parameters[0].toObject();first["resistance"]=first["resistance"].toDouble()*1.1;parameters[0]=first;physical["parameters"]=parameters;b["physical_readback"]=physical;r["candidate_binding"]=b;r["candidate_witness_id"]=NmsdkTools::CanonicalModelDataSha256(b);});});}
TEST(NativeCandidateWindowArchive,ReboundFalseReadbackAndProofStillFailActualGraphReplay){ReboundWindowClaimStillRequiresReplay(true);}
TEST(NativeCandidateWindowArchive,ReboundFalseArithmeticAndProofStillFailPolicyReplay){ReboundWindowClaimStillRequiresReplay(false);}
TEST(NativeCandidateWindowArchive,ChangedPrimaryByteCapChangesSemanticProof){WindowArchiveReject([](auto& a){MutateWindowRecord(a,2,[](auto& r){auto b=r["budgets"].toObject();b["maximum_total_primary_bytes"]=b["maximum_total_primary_bytes"].toDouble()-1;r["budgets"]=b;});});}
TEST(NativeCandidateWindowArchive,ChangedAttemptRelabelCannotReuseProof){WindowArchiveReject([](auto& a){MutateWindowRecord(a,2,[](auto& r){r["attempt_id"]="relabelled";});});}
TEST(NativeCandidateWindowArchive,ActualPartialCandidateIsNeverPromoted){WindowPartialArchive();}
TEST(NativeCandidateWindowArchive,ClassicWarmUsesPortableOriginalReferencesAfterGrowth){WindowArchiveWarm<NNeuronTimeLearner>();}
TEST(NativeCandidateWindowArchive,BranchWarmUsesPortableOriginalReferencesAfterGrowth){WindowArchiveWarm<NNeuronTimeLearnerBranch>();}
TEST(NativeCandidateWindowArchive,BoundC0WarmKeepsOriginalFamily){WindowArchiveWarm<NNeuronTimeLearner>(true);}
TEST(NativeCandidateWindowArchive,ClassicN4ActualDistinctAllOrdinalClosure){WindowDimensionArchive<NNeuronTimeLearner>(4);}
TEST(NativeCandidateWindowArchive,BranchN4ActualDistinctAllOrdinalClosure){WindowDimensionArchive<NNeuronTimeLearnerBranch>(4);}
TEST(NativeCandidateWindowArchive,ClassicN6ActualDistinctAllOrdinalClosure){WindowDimensionArchive<NNeuronTimeLearner>(6);}
TEST(NativeCandidateWindowArchive,BranchN6ActualDistinctAllOrdinalClosure){WindowDimensionArchive<NNeuronTimeLearnerBranch>(6);}

namespace {
const NativeCompositeArchiveDocument& ActualRetainedWindowBudgetArchive(bool withMiddleCandidate=false) {
    static std::map<bool,NativeCompositeArchiveDocument> cached;const auto found=cached.find(withMiddleCandidate);if(found!=cached.end())return found->second;
    NativeCompositeFixture<NNeuronTimeLearner> f(2000,false,64,false,true);EnableCandidateWindow(f);CaptureWindowReferences(f,false);
    const auto limits=CompositeAttemptLimits{64,256,64*f.protocol.candidateWindowMeasurement->contextPolicy.maximumTotalSamples,120.,7200.};
    const auto original=DecodeNativeCompositeTrainingArchive(EncodeNativeCandidateWindowTrainingArchive(*f.attempt).document);
    f.attempt.reset();f.owner->Reset();f.owner->IsNeedToTrain=true;
    f.attempt=std::make_unique<NativeCompositeTrainingAttempt>(*f.owner,original,limits,
        NativeCandidateWindowAttemptDeclaration{"budget-attempt-B",256u*1024u*1024u},f.Time(),Wall());
    if(withMiddleCandidate) {
        f.Run(f.Request(0,"budget-attempt-B","budget-attempt-B/search/1"),CompositeMeasurementPurpose::Search);
        Require(bool(f.attempt->Measurement()),f.attempt->RejectionReason().c_str());
        const auto middle=DecodeNativeCompositeTrainingArchive(EncodeNativeCandidateWindowTrainingArchive(*f.attempt).document);
        f.attempt.reset();f.owner->Reset();f.owner->IsNeedToTrain=true;
        f.attempt=std::make_unique<NativeCompositeTrainingAttempt>(*f.owner,middle,limits,
            NativeCandidateWindowAttemptDeclaration{"budget-attempt-C",512u*1024u*1024u},f.Time(),Wall());
    }
    // The current warm attempt has NO observations. It is a declaration with
    // zero current counters, not an invented native execution or certificate.
    Require(f.attempt->IssuedGroups()==0,"budget_fixture_current_attempt_not_empty");
    auto archive=EncodeNativeCandidateWindowTrainingArchive(*f.attempt);
    const auto name=withMiddleCandidate?"classic-window-budget-A-B-empty-C":"classic-window-budget-refs-A-empty-B";
    SaveCompositeArchive(archive,name);SaveCompositeBoundary(f,name);
    return cached.emplace(withMiddleCandidate,std::move(archive)).first->second;
}
void RebindHistoricalWindowCap(QJsonObject& document,const std::string& attempt,std::size_t cap) {
    const auto decoded=DecodeNativeCompositeTrainingArchive(document);auto wire=document["records"].toArray();std::size_t changed=0;
    for(std::size_t i=0;i<decoded.Records().size();++i)if(decoded.Records()[i].attemptId==attempt) {
        auto record=decoded.Records()[i];record.policy.maximumTotalPrimaryBytes=cap;
        record.semanticProofId=CandidateWindowTrainingSemanticProofId(decoded.Protocol(),record);
        auto item=wire[int(i)].toObject();auto budget=item["budgets"].toObject();budget["maximum_total_primary_bytes"]=double(cap);item["budgets"]=budget;
        auto measurement=item["measurement"].toObject();measurement["semantic_proof_id"]=QString::fromStdString(record.semanticProofId);item["measurement"]=measurement;
        wire[int(i)]=item;++changed;
    }
    Require(changed>0,"budget_fixture_no_historical_records_changed");document["records"]=wire;RebindArchive(document);
}
void HistoricalAttemptTotalMustFitItsOwnCap() {
    auto document=ActualRetainedWindowBudgetArchive().document;const auto decoded=DecodeNativeCompositeTrainingArchive(document);
    ASSERT_EQ(decoded.Records().size(),2u);EXPECT_EQ(decoded.CurrentAttemptId(),"budget-attempt-B");
    EXPECT_TRUE(std::all_of(decoded.Records().begin(),decoded.Records().end(),[](const auto& r){return r.purpose==CompositeMeasurementPurpose::Reference && !r.windowProposal;}));
    std::size_t total=0,largest=0;for(const auto& r:decoded.Records()){const auto bytes=CompositeRecordPrimaryBytes(r);total+=bytes;largest=std::max(largest,bytes);}
    ASSERT_GT(total,largest+1);const auto falseCap=largest+(total-largest)/2;ASSERT_GT(falseCap,largest);ASSERT_LT(falseCap,total);
    RebindHistoricalWindowCap(document,"candidate-attempt",falseCap);
    // All individual records fit. Every public measurement/document content ID
    // was rebound, no candidate proposal can reject this refs-only counterexample.
    EXPECT_THROW(DecodeNativeCompositeTrainingArchive(document),std::invalid_argument);
}
void HistoricalLaterCapMustIncludeRetainedEarlierReferences() {
    auto document=ActualRetainedWindowBudgetArchive(true).document;const auto decoded=DecodeNativeCompositeTrainingArchive(document);
    ASSERT_EQ(decoded.Records().size(),3u);EXPECT_EQ(decoded.CurrentAttemptId(),"budget-attempt-C");
    const auto prior=CompositeRecordPrimaryBytes(decoded.Records()[0])+CompositeRecordPrimaryBytes(decoded.Records()[1]);
    const auto own=CompositeRecordPrimaryBytes(decoded.Records()[2]);ASSERT_GT(prior,own+1);
    const auto falseCap=prior-1;ASSERT_GT(falseCap,own);RebindHistoricalWindowCap(document,"budget-attempt-B",falseCap);
    // B's own sum fits, but B's cap could not even retain original A refs.
    // C's larger CURRENT cap cannot retroactively make that history affordable.
    EXPECT_THROW(DecodeNativeCompositeTrainingArchive(document),std::invalid_argument);
}
}
TEST(NativeCandidateWindowBudgetReplay,ActualRefsOnlyHistoryAndEmptyHigherCapWarmReplay){const auto& a=ActualRetainedWindowBudgetArchive();const auto d=DecodeNativeCompositeTrainingArchive(a.document);EXPECT_EQ(d.CurrentAttemptId(),"budget-attempt-B");EXPECT_EQ(a.document["counters"].toObject()["attempt"].toObject()["logical_groups"],QJsonValue(0));EXPECT_NO_THROW(CandidateWindowPortableReferenceFactory::Replay(d));}
TEST(NativeCandidateWindowBudgetReplay,RehashedHistoricalAttemptCapCannotHideBehindNewLargerCap){HistoricalAttemptTotalMustFitItsOwnCap();}
TEST(NativeCandidateWindowBudgetReplay,RehashedLaterAttemptCapMustIncludeRetainedOriginalRefs){HistoricalLaterCapMustIncludeRetainedEarlierReferences();}
TEST(NativeCandidateWindowBudgetReplay,EmptyWarmCurrentCapCannotDropRetainedEarlierBytes){auto a=ActualRetainedWindowBudgetArchive().document;const auto d=DecodeNativeCompositeTrainingArchive(a);std::size_t bytes=0;for(const auto& r:d.Records())bytes+=CompositeRecordPrimaryBytes(r);ASSERT_GT(bytes,1u);a["maximum_total_primary_bytes"]=double(bytes-1);RebindArchive(a);EXPECT_THROW(DecodeNativeCompositeTrainingArchive(a),std::invalid_argument);}
TEST(NativeCandidateWindowBudgetReplay,RetainedGroupsCannotReverseIssuedOrder) {
    auto a=ActualRetainedWindowBudgetArchive().document;auto r=a["records"].toArray();ASSERT_EQ(r.size(),2);
    const QJsonValue first=r.at(0);const QJsonValue second=r.at(1);
    const auto firstId=first.toObject().value("group_id").toString();
    const auto secondId=second.toObject().value("group_id").toString();
    ASSERT_FALSE(firstId.isEmpty());ASSERT_FALSE(secondId.isEmpty());ASSERT_NE(firstId,secondId);
    r[0]=second;r[1]=first;
    ASSERT_EQ(r.at(0).toObject().value("group_id").toString(),secondId);
    ASSERT_EQ(r.at(1).toObject().value("group_id").toString(),firstId);
    a["records"]=r;RebindArchive(a);
    try {
        (void)DecodeNativeCompositeTrainingArchive(a);
        FAIL()<<"Reversed retained groups were accepted";
    } catch(const std::invalid_argument& error) {
        EXPECT_STREQ(error.what(),"candidate_window_archive_group_order");
    }
}
TEST(NativeCandidateWindowBudgetReplay,CandidateCannotBeMovedBeforeItsOriginalReferences){auto a=ActualRetainedWindowBudgetArchive(true).document;auto r=a["records"].toArray();ASSERT_EQ(r.size(),3);QJsonArray moved{r[2],r[0],r[1]};a["records"]=moved;RebindArchive(a);EXPECT_THROW(DecodeNativeCompositeTrainingArchive(a),std::invalid_argument);}

namespace {
template<class Owner> void SaveWindowCoreCertificate(NativeCompositeFixture<Owner>& f,const char* stage,const TrainingCertificate& certificate) {
    const auto name=std::string(NativeCompositeFixture<Owner>::branch?"branch-window-core5/":"classic-window-core5/")+stage;
    SavePortableObject(name.c_str(),"certificate3.json",QJsonObject{{"kind","native_candidate_window_typed_core_boundary"},{"schema_version",1},
        {"scope","typed_core_before_service_package6"},{"protocol",EncodeVerificationProtocol(f.protocol)},
        {"source_origin",QString::fromStdString(f.attempt->SourceOrigin())},{"source_binding",f.attempt->SourceBinding()},
        {"model_revision",QString::fromStdString(f.Revision())},{"certificate",EncodeTrainingCertificate(certificate)}});
    SaveCompositeArchive(EncodeNativeCandidateWindowTrainingArchive(*f.attempt),name.c_str());SaveCompositeBoundary(f,name.c_str(),certificate.ModelEpoch());
    // The archive here remains the actor measurement journal (no service
    // consumption/final selection). This is not a completed package6 export.
}
template<class Owner> void WindowTypedSearch(bool n0=true,bool c0=false) {
    NativeCompositeFixture<Owner> f(2000,false,64,c0,n0);EnableCandidateWindow(f);const auto references=CaptureWindowReferences(f);
    ASSERT_TRUE(f.attempt->CandidateWindowReferences());const auto closed=*f.attempt->CandidateWindowReferences();
    BoundedTrainingConfig cfg;cfg.runId="candidate-attempt";cfg.initialModelRevision=f.Revision();cfg.maximumProbes=32;cfg.maximumEdits=8;
    cfg.maximumCandidatesPerInput=2;cfg.maximumSweeps=1;cfg.normalization=n0?Normalization::SynapseCount:Normalization::TipResistance;
    cfg.n0CandidateRepeats=n0?2:1;cfg.tolerances.sync=.2;
    const auto parameters=f.owner->ReadNativeParameters();for(const auto& p:parameters)cfg.bounds.push_back({p.length,p.length,p.synapses,p.synapses,p.resistance,p.resistance});
    // This fixed-parameter standalone core fixture does not claim native N1
    // service/domain orchestration; that remains the next service substep.
    BoundedTrainingSession search(references,closed,cfg,parameters,false,f.owner->ReadNativeTrainingCapacitance());std::size_t logical=0;
    while(const auto action=search.NextAction()) {
        ASSERT_EQ(action->kind,TrainingActionKind::Probe);ASSERT_LT(++logical,32u);
        const auto request=f.Request(action->inputIndex,action->runId,action->trialId,action->modelEpoch);std::size_t arms=0;
        const auto rawPrepared=f.prototype.onPrepared;f.prototype.onPrepared=[&,rawPrepared,serial=action->serial](const auto& p,const auto& spec){
            if(rawPrepared)rawPrepared(p,spec);EXPECT_THROW(search.Arm(serial,p),std::invalid_argument);
        };
        f.Run(request,action->finalVerification?CompositeMeasurementPurpose::Final:CompositeMeasurementPurpose::Search,[&,serial=action->serial](const auto& p){
            ++arms;EXPECT_THROW(search.ArmComposite(serial,p),std::invalid_argument);search.ArmCandidateWindow(serial,p);
        });
        f.prototype.onPrepared=rawPrepared;
        SaveCandidateWindowGroup(f,"core-search-"+std::to_string(action->serial));ASSERT_EQ(arms,1u);
        ASSERT_TRUE(f.attempt->Measurement())<<f.attempt->RejectionReason();
        ASSERT_TRUE(f.attempt->Group()->packets.front().observation);
        EXPECT_THROW(search.Consume(*f.attempt->Group()->packets.front().observation,f.Revision()),std::invalid_argument);
        EXPECT_THROW(search.ConsumeComposite(*f.attempt->Measurement(),f.Revision()),std::invalid_argument);
        search.ConsumeCandidateWindow(*f.attempt->Measurement(),f.Revision());
    }
    ASSERT_EQ(search.Status(),TrainingStatus::Exact)<<search.Reason();ASSERT_TRUE(search.Certificate());const auto& cert=*search.Certificate();
    EXPECT_EQ(cert.SchemaVersion(),3u);EXPECT_EQ(cert.CompositeProofIds().size(),2u);EXPECT_EQ(cert.FinalWindowRecipeIds().size(),2u);
    EXPECT_EQ(cert.FinalMeasurementInstanceIds().size(),2u);EXPECT_EQ(cert.CandidateWindowAttemptId(),"candidate-attempt");
    EXPECT_TRUE(cert.Matches(f.Revision(),references,cfg.tolerances,ModelStateKind::LearnedSolo,search.ModelEpoch()));
    EXPECT_FALSE(cert.Matches(f.Revision(),references,cfg.tolerances,ModelStateKind::Recognition,search.ModelEpoch()));
    EXPECT_EQ(f.attempt->IssuedGroups(),logical+2);EXPECT_EQ(f.attempt->IssuedNativeProbes(),(logical+2)*4);EXPECT_EQ(search.IssuedProbes(),logical);
    if(n0){ASSERT_EQ(search.CandidateRepeats().size(),1u);EXPECT_EQ(search.CandidateRepeats()[0].trialIds.size(),2u);}
    EXPECT_EQ(f.owner->OwnedNativeCapacitanceState().isEmpty(),!c0);
    const auto wire=EncodeTrainingCertificate(cert);EXPECT_EQ(wire["schema_version"],QJsonValue(3));
    EXPECT_EQ(wire["protocol_binding"],QJsonValue(NmsdkTools::CanonicalModelDataSha256(EncodeVerificationProtocol(f.protocol))));
    auto unsignedWire=wire;unsignedWire.remove("semantic_certificate_id");EXPECT_EQ(wire["semantic_certificate_id"],QJsonValue(NmsdkTools::CanonicalModelDataSha256(unsignedWire)));
    SaveWindowCoreCertificate(f,n0?c0?"search-N0-C0":"search-N0":"search-N1-fixed",cert);
    QJsonArray evidence;for(const auto& e:search.Evidence())evidence.append(QJsonObject{{"input_index",double(e.inputIndex)},
        {"trial_id",QString::fromStdString(e.trialId)},{"anchor_trial_id",QString::fromStdString(e.anchorTrialId)},
        {"model_revision",QString::fromStdString(e.modelRevision)},{"model_epoch",double(e.modelEpoch)},
        {"actual_raw_potential",e.measuredRawPotential},{"amplitude_residual",e.amplitudeResidual},
        {"timing_low",e.timingResidualLow},{"timing_high",e.timingResidualHigh},{"within_amplitude",e.withinAmplitude},{"within_timing",e.withinTiming}});
    const auto dir=std::string(NativeCompositeFixture<Owner>::branch?"branch-window-core5/":"classic-window-core5/")+(n0?c0?"search-N0-C0":"search-N0":"search-N1-fixed");
    SavePortableObject(dir.c_str(),"core-search.json",QJsonObject{{"kind","native_candidate_window_core_search"},{"schema_version",1},
        {"normalization",n0?"N0":"N1"},{"standalone_fixed_parameters",true},{"native_N1_domain_service_exercised",false},
        {"outcome",TrainingStatusName(search.Status())},{"reason",QString::fromStdString(search.Reason())},
        {"issued_core_probes",double(search.IssuedProbes())},{"native_probes",double(f.attempt->IssuedNativeProbes())},
        {"raw_samples",double(f.attempt->RetainedSamples())},{"n0_candidate_repeats",double(cfg.n0CandidateRepeats)},{"candidate_evidence",evidence}});
}
template<class Owner> void WindowTypedFinal(unsigned hz=2000,bool defaultSync=false,bool c0=false) {
    NativeCompositeFixture<Owner> f(hz,false,64,c0,true);EnableCandidateWindow(f);const auto refs=CaptureWindowReferences(f);
    VerificationConfig cfg{"candidate-attempt/final/1",f.Revision(),4,0,0};if(!defaultSync)cfg.tolerances.sync=.2;
    FinalVerificationSession final(refs,*f.attempt->CandidateWindowReferences(),cfg);std::size_t probes=0;
    while(const auto request=final.NextRequest()) {
        f.Run(*request,CompositeMeasurementPurpose::Final,[&](const auto& prepared){final.ArmCandidateWindow(prepared);});
        SaveCandidateWindowGroup(f,"core-final-"+std::to_string(++probes));ASSERT_TRUE(f.attempt->Measurement())<<f.attempt->RejectionReason();
        final.ConsumeCandidateWindow(*f.attempt->Measurement(),f.Revision());
    }
    ASSERT_TRUE(final.Certificate());const auto& cert=*final.Certificate();EXPECT_EQ(cert.SchemaVersion(),3u);EXPECT_EQ(final.AcceptedInputs(),2u);
    EXPECT_EQ(cert.Exact(),!defaultSync);EXPECT_EQ(final.Status(),defaultSync?VerificationStatus::OutsideTolerance:VerificationStatus::Exact);
    EXPECT_EQ(cert.Tolerances().sync,defaultSync?.02:.2);EXPECT_EQ(cert.Tolerances().amplitudeAbsolute,1e-5);EXPECT_EQ(f.protocol.minimumAmplitude,1e-6);
    ASSERT_GE(f.groupBegins.size(),4u);EXPECT_GT(f.groupBegins.back()-f.groupBegins[f.groupBegins.size()-2],cfg.tolerances.sync);
    const auto& anchor=f.observedScalars.at(cert.Residuals().back().trialId);
    for(std::size_t i=0;i<2;++i){const auto& r=cert.Residuals()[i];const auto& actual=f.observedScalars.at(r.trialId);
        EXPECT_DOUBLE_EQ(r.targetRawPotential,refs.Inputs()[i].rawPotential);EXPECT_DOUBLE_EQ(r.measuredRawPotential,actual.rawPotential);
        EXPECT_DOUBLE_EQ(r.timingResidualLow,i==1?0.:actual.arrival-anchor.plateauEnd);EXPECT_DOUBLE_EQ(r.timingResidualHigh,i==1?0.:actual.plateauEnd-anchor.arrival);}
    SaveWindowCoreCertificate(f,defaultSync?"default-sync":hz==20000?"final-20000":c0?"final-C0":"final",cert);
}
enum class CoreWindowRevocation { NeedSetter,NeedDirect,NeedConnected,Reset,Default,Edit,StructuralABA,C0Edit };
template<class Owner> void WindowCoreConsumeRevoked(CoreWindowRevocation kind) {
    const bool c0=kind==CoreWindowRevocation::C0Edit;
    NativeCompositeFixture<Owner> f(2000,false,64,c0,true,kind==CoreWindowRevocation::NeedConnected);EnableCandidateWindow(f);
    const auto refs=CaptureWindowReferences(f);FinalVerificationSession final(refs,*f.attempt->CandidateWindowReferences(),{"candidate-attempt/final/1",f.Revision(),4,0,0});
    const auto request=final.NextRequest();ASSERT_TRUE(request);f.Run(*request,CompositeMeasurementPurpose::Final,[&](const auto& p){final.ArmCandidateWindow(p);});
    SaveCandidateWindowGroup(f,"core-before-revocation");ASSERT_TRUE(f.attempt->Measurement())<<f.attempt->RejectionReason();
    const auto measurement=*f.attempt->Measurement();const auto cachedRevision=f.Revision();
    if(kind==CoreWindowRevocation::NeedSetter)f.owner->IsNeedToTrain=false;
    if(kind==CoreWindowRevocation::NeedDirect)f.owner->IsNeedToTrain.SetDataDirect(false);
    if(kind==CoreWindowRevocation::NeedConnected)f.flag->Value=false;
    if(kind==CoreWindowRevocation::Reset)f.owner->Reset();
    if(kind==CoreWindowRevocation::Default)f.owner->Default();
    if(kind==CoreWindowRevocation::Edit || kind==CoreWindowRevocation::StructuralABA) {
        const auto original=f.owner->ReadNativeParameters();auto changed=original;changed[0].length=3;
        ASSERT_EQ(f.owner->ApplyNativeParameters(changed).status,NativeEditStatus::Applied);
        if(kind==CoreWindowRevocation::StructuralABA){ASSERT_EQ(f.owner->ApplyNativeParameters(original).status,NativeEditStatus::Applied);ASSERT_EQ(f.Revision(),cachedRevision);}
    }
    if(kind==CoreWindowRevocation::C0Edit) {
        auto correction=f.owner->ReadNativeTrainingCapacitance();ASSERT_TRUE(correction);ASSERT_FALSE(correction->membraneScales.empty());
        correction->membraneScales.begin()->second=1.01;
        const auto edit=f.owner->ApplyNativeTrainingParameters(f.owner->ReadNativeParameters(),correction);ASSERT_EQ(edit.status,NativeEditStatus::Applied)<<edit.reason;
    }
    // Cached caller strings cannot revive the actual expired/changed owner.
    final.ConsumeCandidateWindow(measurement,cachedRevision);EXPECT_EQ(final.AcceptedInputs(),0u);EXPECT_FALSE(final.Certificate());
    EXPECT_EQ(final.Status(),kind==CoreWindowRevocation::NeedSetter || kind==CoreWindowRevocation::NeedDirect || kind==CoreWindowRevocation::NeedConnected?
        VerificationStatus::ExternalStop:VerificationStatus::InvalidObservation);
    const auto directory=std::string(NativeCompositeFixture<Owner>::branch?"branch-window-core5/":"classic-window-core5/")+"revoked";
    const bool graph=bool(f.owner->template GetComponentL<NPulseNeuron>("Neuron",true)) &&
        bool(f.owner->template GetComponentL<NDatasetMatrix>("DatasetMatrix",true)) &&
        bool(f.owner->template GetComponentL<NPulseGeneratorTransit>("DatasetMatrix.Generator1",true));
    const bool inspect=graph && kind!=CoreWindowRevocation::Default;
    SavePortableObject(directory.c_str(),"core-revocation.json",QJsonObject{{"kind","native_candidate_window_core_revocation"},{"schema_version",1},
        {"revocation_case",int(kind)},{"actual_final_status",VerificationStatusName(final.Status())},{"accepted_inputs",double(final.AcceptedInputs())},
        {"cached_model_revision_before",QString::fromStdString(cachedRevision)},{"actual_graph_available_after",graph},
        {"actual_model_revision_read",inspect},{"actual_model_revision_after",inspect?QJsonValue(QString::fromStdString(f.Revision())):QJsonValue(QJsonValue::Null)},
        {"certificate",final.Certificate()?QJsonValue(EncodeTrainingCertificate(*final.Certificate())):QJsonValue(QJsonValue::Null)}});
    if(inspect)SaveCompositeBoundary(f,directory.c_str(),final.ModelEpoch());
}
void ReferenceAndLegacyTokensCannotEnterWindowFinal() {
    NativeCompositeFixture<NNeuronTimeLearner> f(2000,false,64,false,true);EnableCandidateWindow(f);const auto refs=CaptureWindowReferences(f);
    FinalVerificationSession noClosed(refs,{"candidate-attempt/final/1",f.Revision(),4,0,0});ASSERT_TRUE(noClosed.NextRequest());
    const auto& raw=f.attempt->Group()->packets.front();ASSERT_TRUE(raw.prepared);ASSERT_TRUE(raw.observation);
    EXPECT_THROW(noClosed.Arm(*raw.prepared),std::invalid_argument);
    EXPECT_THROW(noClosed.Consume(*raw.observation,f.Revision()),std::invalid_argument);
    EXPECT_THROW(noClosed.ArmCandidateWindow(f.referenceMeasurements[0].Prepared()),std::invalid_argument);
    FinalVerificationSession final(refs,*f.attempt->CandidateWindowReferences(),{"candidate-attempt/final/1",f.Revision(),4,0,0});ASSERT_TRUE(final.NextRequest());
    final.ArmCandidateWindow(f.referenceMeasurements[0].Prepared());EXPECT_EQ(final.Status(),VerificationStatus::InvalidObservation);EXPECT_FALSE(final.Certificate());
}
void SearchAndOldSweepCannotEnterWindowFinal(bool oldSweep) {
    NativeCompositeFixture<NNeuronTimeLearner> f(2000,false,64,false,true);EnableCandidateWindow(f);const auto refs=CaptureWindowReferences(f);
    const auto source=oldSweep?f.Request(0,"candidate-attempt/final/1","candidate-attempt/final/1/verify/0/1"):
        f.Request(0,"candidate-attempt","candidate-attempt/search/1");
    f.Run(source,oldSweep?CompositeMeasurementPurpose::Final:CompositeMeasurementPurpose::Search);ASSERT_TRUE(f.attempt->Measurement());
    SaveCandidateWindowGroup(f,"core-wrong-purpose-or-sweep");
    FinalVerificationSession final(refs,*f.attempt->CandidateWindowReferences(),{"candidate-attempt/final/2",f.Revision(),4,0,0});ASSERT_TRUE(final.NextRequest());
    final.ArmCandidateWindow(f.attempt->Measurement()->Prepared());EXPECT_EQ(final.Status(),VerificationStatus::InvalidObservation);EXPECT_FALSE(final.Certificate());
}
void WindowCoreRejectsAnotherClosedFamily() {
    std::optional<CandidateWindowReferenceSet> old;
    {NativeCompositeFixture<NNeuronTimeLearner> f(2000,false,64,false,true);EnableCandidateWindow(f);CaptureWindowReferences(f,true,"family-A");old=*f.attempt->CandidateWindowReferences();}
    NativeCompositeFixture<NNeuronTimeLearner> f(2000,false,64,false,true);EnableCandidateWindow(f);const auto refs=CaptureWindowReferences(f,true,"family-B");
    ASSERT_NE(old->OwnerFamilyBinding(),f.attempt->OwnerFamilyBinding());
    EXPECT_THROW(FinalVerificationSession(refs,*old,VerificationConfig{"candidate-attempt/final/1",f.Revision(),4,0,0}),std::invalid_argument);
}
void WindowCoreModelDeadlineIncludesDelayedAdmission() {
    NativeCompositeFixture<NNeuronTimeLearner> f(2000,false,64,false,true);EnableCandidateWindow(f);const auto refs=CaptureWindowReferences(f);
    FinalVerificationSession final(refs,*f.attempt->CandidateWindowReferences(),{"candidate-attempt/final/1",f.Revision(),4,0,0});
    const auto request=final.NextRequest();ASSERT_TRUE(request);f.Run(*request,CompositeMeasurementPurpose::Final,[&](const auto& p){final.ArmCandidateWindow(p);});
    ASSERT_TRUE(f.attempt->Measurement())<<f.attempt->RejectionReason();SaveCandidateWindowGroup(f,"core-before-deadline");
    const auto measured=*f.attempt->Measurement();const auto revision=f.Revision();const auto raw=f.rawSamples;const auto native=f.attempt->IssuedNativeProbes();
    // Advance the REAL scheduler/model clock once per tick, not a zero/fake
    // clock or a sleep too short to prove that a native callback was reached.
    for(unsigned tick=0;tick<4200;++tick){f.model->Calculate();f.environment->IncreaseModelTimeByStep();}
    ASSERT_EQ(f.Revision(),revision);EXPECT_EQ(f.rawSamples,raw);EXPECT_EQ(f.attempt->IssuedNativeProbes(),native);
    final.ConsumeCandidateWindow(measured,revision);EXPECT_EQ(final.Status(),VerificationStatus::BudgetExhausted);
    EXPECT_EQ(final.AcceptedInputs(),0u);EXPECT_FALSE(final.Certificate());
}
void WindowCoreBranchEditInvalidatesAllFinalInputs() {
    NativeCompositeFixture<NNeuronTimeLearnerBranch> f(2000,false,64,false,true);EnableCandidateWindow(f);const auto refs=CaptureWindowReferences(f);
    FinalVerificationSession final(refs,*f.attempt->CandidateWindowReferences(),{"candidate-attempt/final/1",f.Revision(),4,0,0});
    const auto request=final.NextRequest();ASSERT_TRUE(request);ASSERT_EQ(request->inputIndex,1u);
    f.Run(*request,CompositeMeasurementPurpose::Final,[&](const auto& p){final.ArmCandidateWindow(p);});ASSERT_TRUE(f.attempt->Measurement());
    SaveCandidateWindowGroup(f,"core-before-branch-edit");final.ConsumeCandidateWindow(*f.attempt->Measurement(),f.Revision());ASSERT_EQ(final.AcceptedInputs(),1u);
    auto changed=f.owner->ReadNativeParameters();changed[0].length=3;const auto edit=f.owner->ApplyNativeParameters(changed);ASSERT_EQ(edit.status,NativeEditStatus::Applied)<<edit.reason;
    final.Invalidate(f.Revision());EXPECT_EQ(final.AcceptedInputs(),0u);EXPECT_EQ(final.ModelEpoch(),1u);EXPECT_FALSE(final.Certificate());
    const auto fresh=final.NextRequest();ASSERT_TRUE(fresh);EXPECT_EQ(fresh->inputIndex,1u);EXPECT_EQ(fresh->epoch,1u);EXPECT_NE(fresh->trialId,request->trialId);
    EXPECT_EQ(fresh->baseModelRevision,f.Revision());SaveCompositeBoundary(f,"branch-window-core5/after-coupled-edit",final.ModelEpoch());
}
}
TEST(NativeCandidateWindowTrainingCore,ClassicN0FreshSearchAndFinalCertificate3){WindowTypedSearch<NNeuronTimeLearner>();}
TEST(NativeCandidateWindowTrainingCore,BranchN0FreshSearchAndFinalCertificate3){WindowTypedSearch<NNeuronTimeLearnerBranch>();}
TEST(NativeCandidateWindowTrainingCore,ClassicN1FixedParameterStandaloneCore){WindowTypedSearch<NNeuronTimeLearner>(false);}
TEST(NativeCandidateWindowTrainingCore,BranchN1FixedParameterStandaloneCore){WindowTypedSearch<NNeuronTimeLearnerBranch>(false);}
TEST(NativeCandidateWindowTrainingCore,ClassicBoundC0KeepsOriginalTargetFamily){WindowTypedSearch<NNeuronTimeLearner>(true,true);}
TEST(NativeCandidateWindowTrainingCore,BranchBoundC0FreshAllNFinal){WindowTypedFinal<NNeuronTimeLearnerBranch>(2000,false,true);}
TEST(NativeCandidateWindowTrainingCore,Classic20000FreshActualFinal){WindowTypedFinal<NNeuronTimeLearner>(20000);}
TEST(NativeCandidateWindowTrainingCore,Branch20000FreshActualFinal){WindowTypedFinal<NNeuronTimeLearnerBranch>(20000);}
TEST(NativeCandidateWindowTrainingCore,ClassicDefaultSyncRemainsOutsideTolerance){WindowTypedFinal<NNeuronTimeLearner>(2000,true);}
TEST(NativeCandidateWindowTrainingCore,BranchDefaultSyncRemainsOutsideTolerance){WindowTypedFinal<NNeuronTimeLearnerBranch>(2000,true);}
TEST(NativeCandidateWindowTrainingCore,SetterFalseBetweenCloseAndConsume){WindowCoreConsumeRevoked<NNeuronTimeLearner>(CoreWindowRevocation::NeedSetter);}
TEST(NativeCandidateWindowTrainingCore,DirectFalseBetweenCloseAndConsume){WindowCoreConsumeRevoked<NNeuronTimeLearnerBranch>(CoreWindowRevocation::NeedDirect);}
TEST(NativeCandidateWindowTrainingCore,ConnectedFalseBetweenCloseAndConsume){WindowCoreConsumeRevoked<NNeuronTimeLearner>(CoreWindowRevocation::NeedConnected);}
TEST(NativeCandidateWindowTrainingCore,OwnerResetExpiresClosedMeasurement){WindowCoreConsumeRevoked<NNeuronTimeLearner>(CoreWindowRevocation::Reset);}
TEST(NativeCandidateWindowTrainingCore,OwnerDefaultExpiresClosedMeasurement){WindowCoreConsumeRevoked<NNeuronTimeLearnerBranch>(CoreWindowRevocation::Default);}
TEST(NativeCandidateWindowTrainingCore,ActualStructuralEditDefeatsCachedRevision){WindowCoreConsumeRevoked<NNeuronTimeLearner>(CoreWindowRevocation::Edit);}
TEST(NativeCandidateWindowTrainingCore,SameSemanticGraphAfterRebuildCannotReviveMeasurement){WindowCoreConsumeRevoked<NNeuronTimeLearner>(CoreWindowRevocation::StructuralABA);}
TEST(NativeCandidateWindowTrainingCore,OwnedC0EditDefeatsCachedRevision){WindowCoreConsumeRevoked<NNeuronTimeLearner>(CoreWindowRevocation::C0Edit);}
TEST(NativeCandidateWindowTrainingCore,ReferenceAndUnqualifiedLegacyApiCannotArmFinal){ReferenceAndLegacyTokensCannotEnterWindowFinal();}
TEST(NativeCandidateWindowTrainingCore,SearchPurposeCannotBecomeFinal){SearchAndOldSweepCannotEnterWindowFinal(false);}
TEST(NativeCandidateWindowTrainingCore,PreviousWholeSweepCannotArmNewFinal){SearchAndOldSweepCannotEnterWindowFinal(true);}
TEST(NativeCandidateWindowTrainingCore,IdenticalModelDifferentOwnerFamilyCannotReplaceOriginalRefs){WindowCoreRejectsAnotherClosedFamily();}
TEST(NativeCandidateWindowTrainingCore,RealModelClockDeadlineGuardsDelayedConsume){WindowCoreModelDeadlineIncludesDelayedAdmission();}
TEST(NativeCandidateWindowTrainingCore,BranchControlledEditRequiresFreshAllNFinal){WindowCoreBranchEditInvalidatesAllFinalInputs();}

namespace {
template<class Owner> void ExpectWindowReferenceStage(const NativeCompositeFixture<Owner>& f,std::size_t count,bool complete) {
    EXPECT_EQ(bool(f.attempt->CandidateWindowReferences()),complete);
    ASSERT_EQ(f.attempt->CandidateWindowRecords().size(),count);
    for(const auto& record:f.attempt->CandidateWindowRecords()) {
        EXPECT_EQ(record.purpose,CompositeMeasurementPurpose::Reference);EXPECT_EQ(record.consumed,complete);
        if(complete)EXPECT_EQ(record.trainingRequestedAtConsume,std::optional<bool>(true));
        else EXPECT_FALSE(record.trainingRequestedAtConsume);
    }
}
template<class Owner> std::vector<ValidatedCompositeMeasurement> StageWindowAllReferences(NativeCompositeFixture<Owner>& f,const std::string& prefix) {
    std::vector<ValidatedCompositeMeasurement> measurements;
    for(std::size_t input=0;input<f.protocol.inputs.size();++input) {
        const std::string run="candidate-attempt/capture/1";
        f.Run(f.Request(input,run,run+"/"+std::to_string(input)),CompositeMeasurementPurpose::Reference);
        Require(bool(f.attempt->Measurement()),f.attempt->RejectionReason().c_str());
        measurements.push_back(*f.attempt->Measurement());ExpectWindowReferenceStage(f,input+1,false);
        SaveCandidateWindowGroup(f,prefix+"-"+std::to_string(input));
    }
    return measurements;
}
template<class Owner> void SaveWindowReferenceRelease(NativeCompositeFixture<Owner>& f,const char* stage) {
    const auto name=std::string(NativeCompositeFixture<Owner>::branch?"branch-window-reference-release5/":"classic-window-reference-release5/")+stage;
    const auto* closed=f.attempt->CandidateWindowReferences();QJsonArray groups,proofs,targets;
    if(closed){for(const auto& id:closed->ReferenceGroupIds())groups.append(QString::fromStdString(id));
        for(const auto& id:closed->ReferenceProofIds())proofs.append(QString::fromStdString(id));for(const auto raw:closed->TargetRawPotentials())targets.append(raw);}
    SaveCompositeArchive(EncodeNativeCandidateWindowTrainingArchive(*f.attempt),name.c_str());
    SavePortableObject(name.c_str(),"reference-release.json",{{"kind","native_candidate_window_reference_release_boundary"},{"schema_version",1},
        {"scope","actor_allN_release_before_service5"},{"reference_complete",bool(closed)},
        {"selected_original_group_ids",groups},{"selected_original_proof_ids",proofs},{"actual_original_raw_targets",targets},
        {"service_or_package6_completed",false}});
}
template<class Owner> void WindowReferenceReleaseCommitsAllN() {
    NativeCompositeFixture<Owner> f(2000,false,64,false,true);EnableCandidateWindow(f);
    const auto measured=StageWindowAllReferences(f,"release-staged");const auto refs=CapturedReferences::CaptureComposite(f.protocol,measured);
    ExpectWindowReferenceStage(f,2,false);SaveWindowReferenceRelease(f,"before-complete");
    f.attempt->CompleteCandidateWindowReferences(refs);ExpectWindowReferenceStage(f,2,true);
    ASSERT_TRUE(f.attempt->CandidateWindowReferences());EXPECT_EQ(f.attempt->CandidateWindowReferences()->TargetRawPotentials().size(),2u);
    for(std::size_t i=0;i<2;++i)EXPECT_DOUBLE_EQ(f.attempt->CandidateWindowReferences()->TargetRawPotentials()[i],refs.Inputs()[i].rawPotential);
    SaveWindowReferenceRelease(f,"complete");
}
template<class Owner> void WindowReferenceReleaseRejectsOtherFamily() {
    std::optional<CapturedReferences> previous;
    {NativeCompositeFixture<Owner> f(2000,false,64,false,true);EnableCandidateWindow(f);previous=CaptureWindowReferences(f,true,"release-family-A");}
    NativeCompositeFixture<Owner> f(2000,false,64,false,true);EnableCandidateWindow(f);const auto measured=StageWindowAllReferences(f,"release-family-B");
    const auto refs=CapturedReferences::CaptureComposite(f.protocol,measured);ASSERT_NE(previous->CompositeOwnerScope(),refs.CompositeOwnerScope());
    const auto before=EncodeNativeCandidateWindowTrainingArchive(*f.attempt).document;
    EXPECT_THROW(f.attempt->CompleteCandidateWindowReferences(*previous),std::invalid_argument);
    ExpectWindowReferenceStage(f,2,false);EXPECT_EQ(EncodeNativeCandidateWindowTrainingArchive(*f.attempt).document,before);
    SaveWindowReferenceRelease(f,"wrong-family-not-promoted");
    f.attempt->CompleteCandidateWindowReferences(refs);ExpectWindowReferenceStage(f,2,true);SaveWindowReferenceRelease(f,"correct-family-after-refusal");
}
template<class Owner> void WindowReferenceReleaseRejectsDuplicateEvidence() {
    NativeCompositeFixture<Owner> f(2000,false,64,false,true);EnableCandidateWindow(f);const auto measured=StageWindowAllReferences(f,"release-duplicate-control");
    const std::vector<ValidatedCompositeMeasurement> duplicate{measured[0],measured[0]};
    EXPECT_THROW(CapturedReferences::CaptureComposite(f.protocol,duplicate),std::invalid_argument);ExpectWindowReferenceStage(f,2,false);
    SaveWindowReferenceRelease(f,"duplicate-data-not-promoted");
    const auto refs=CapturedReferences::CaptureComposite(f.protocol,measured);f.attempt->CompleteCandidateWindowReferences(refs);
    ExpectWindowReferenceStage(f,2,true);SaveWindowReferenceRelease(f,"complete-after-duplicate-refusal");
}
enum class WindowReleaseRevocation { StructuralEdit,Reset,Default };
template<class Owner> void WindowReferenceReleaseRechecksOwner(WindowReleaseRevocation kind) {
    NativeCompositeFixture<Owner> f(2000,false,64,false,true);EnableCandidateWindow(f);const auto measured=StageWindowAllReferences(f,"release-before-revocation");
    const auto refs=CapturedReferences::CaptureComposite(f.protocol,measured);SaveWindowReferenceRelease(f,"before-revocation");
    const auto before=EncodeNativeCandidateWindowTrainingArchive(*f.attempt).document;
    if(kind==WindowReleaseRevocation::StructuralEdit){auto p=f.owner->ReadNativeParameters();p[0].length=3;
        const auto edit=f.owner->ApplyNativeParameters(p);ASSERT_EQ(edit.status,NativeEditStatus::Applied)<<edit.reason;}
    else if(kind==WindowReleaseRevocation::Reset)f.owner->Reset();else f.owner->Default();
    EXPECT_THROW(f.attempt->CompleteCandidateWindowReferences(refs),std::invalid_argument);ExpectWindowReferenceStage(f,2,false);
    EXPECT_EQ(EncodeNativeCandidateWindowTrainingArchive(*f.attempt).document,before);SaveWindowReferenceRelease(f,"revoked-not-promoted");
    if(kind==WindowReleaseRevocation::StructuralEdit)SaveCompositeBoundary(f,NativeCompositeFixture<Owner>::branch?
        "branch-window-reference-release5/actual-after-edit":"classic-window-reference-release5/actual-after-edit",0);
}
}
TEST(NativeCandidateWindowReferenceRelease,ClassicStagedPrefixCommitsOnlyAsCompleteAllN){WindowReferenceReleaseCommitsAllN<NNeuronTimeLearner>();}
TEST(NativeCandidateWindowReferenceRelease,BranchStagedPrefixCommitsOnlyAsCompleteAllN){WindowReferenceReleaseCommitsAllN<NNeuronTimeLearnerBranch>();}
TEST(NativeCandidateWindowReferenceRelease,ClassicWrongFamilyCannotPromoteAnyRecord){WindowReferenceReleaseRejectsOtherFamily<NNeuronTimeLearner>();}
TEST(NativeCandidateWindowReferenceRelease,BranchWrongFamilyCannotPromoteAnyRecord){WindowReferenceReleaseRejectsOtherFamily<NNeuronTimeLearnerBranch>();}
TEST(NativeCandidateWindowReferenceRelease,ClassicDuplicateEvidenceDoesNotPromotePrefix){WindowReferenceReleaseRejectsDuplicateEvidence<NNeuronTimeLearner>();}
TEST(NativeCandidateWindowReferenceRelease,BranchDuplicateEvidenceDoesNotPromotePrefix){WindowReferenceReleaseRejectsDuplicateEvidence<NNeuronTimeLearnerBranch>();}
TEST(NativeCandidateWindowReferenceRelease,ClassicActualEditBeforeReleaseIsRejected){WindowReferenceReleaseRechecksOwner<NNeuronTimeLearner>(WindowReleaseRevocation::StructuralEdit);}
TEST(NativeCandidateWindowReferenceRelease,BranchActualEditBeforeReleaseIsRejected){WindowReferenceReleaseRechecksOwner<NNeuronTimeLearnerBranch>(WindowReleaseRevocation::StructuralEdit);}
TEST(NativeCandidateWindowReferenceRelease,ClassicOwnerResetBeforeReleaseIsRejected){WindowReferenceReleaseRechecksOwner<NNeuronTimeLearner>(WindowReleaseRevocation::Reset);}
TEST(NativeCandidateWindowReferenceRelease,BranchOwnerDefaultBeforeReleaseIsRejected){WindowReferenceReleaseRechecksOwner<NNeuronTimeLearnerBranch>(WindowReleaseRevocation::Default);}

namespace {
template<class Owner> ConfiguredNativeTraining ActualCold7Declaration(NativeCompositeFixture<Owner>& f) {
    auto c=CompositeCold(f);EnableCandidateWindow(f);c.composite->schemaVersion=2;
    c.candidateWindowPolicy=f.protocol.candidateWindowMeasurement->candidateWindowPolicy;c.windows.clear();
    for(const auto& w:f.protocol.candidateWindowMeasurement->referenceInputWindows)c.windows.emplace_back(w.beginOffset,w.endOffset);
    return c;
}
template<class Owner> void ActualCold7AllBaseSchemasHaveOwningNumbers() {
    NativeCompositeFixture<Owner> f(2000,false,64,false,true);const auto original=ActualCold7Declaration(f);
    for(int schema=1;schema<=4;++schema) {
        SCOPED_TRACE(schema);auto c=original;
        if(schema==2)c.search.n0CandidateRepeats=2;
        if(schema>=3){c.recordCapacitanceHistory=true;c.capacitanceMaximumRelativeChange=.2;}
        if(schema==4){c.search.capacitanceSearch=CapacitanceSearchPolicy{};c.search.maximumCandidatesPerInput=8;}
        // Model-backed declaration only: this does not mint live references,
        // a capacitance baseline, a measurement or a Train5 certificate.
        auto flat=c;flat.composite.reset();flat.candidateWindowPolicy.reset();
        const auto flatWire=EncodeConfiguredNativeTraining(flat);ASSERT_EQ(flatWire.value("schema_version"),QJsonValue(schema));
        const auto wire=EncodeConfiguredNativeTraining(c);
        const auto name=std::string(NativeCompositeFixture<Owner>::branch?"branch-cold7-envelope/base-":"classic-cold7-envelope/base-")+std::to_string(schema);
        SavePortableObject(name.c_str(),"producer-wire.json",wire);
        ASSERT_TRUE(wire.value("base_schema_version").isDouble());ASSERT_EQ(wire.value("base_schema_version"),QJsonValue(schema));
        EXPECT_EQ(wire.value("schema_version"),QJsonValue(7));EXPECT_TRUE(wire.value("record_spikes").isBool());
        auto actualFlat=wire;actualFlat.remove("base_schema_version");actualFlat.remove("composite_measurement");actualFlat["schema_version"]=schema;
        EXPECT_EQ(actualFlat,flatWire);
        EXPECT_EQ(EncodeConfiguredNativeTraining(DecodeConfiguredNativeTraining(wire)),wire);
        const auto bytes=QJsonDocument(wire).toJson(QJsonDocument::Compact);
        EXPECT_EQ(EncodeConfiguredNativeTraining(ParseConfiguredNativeTraining(bytes.toStdString())),wire);
        for(const auto& invalid:{QJsonValue(true),QJsonValue(false),QJsonValue(QString::number(schema)),QJsonValue(QJsonValue::Null)}) {
            auto bad=wire;bad["base_schema_version"]=invalid;
            EXPECT_THROW(DecodeConfiguredNativeTraining(bad),std::invalid_argument);
            EXPECT_THROW(ParseConfiguredNativeTraining(QJsonDocument(bad).toJson(QJsonDocument::Compact).toStdString()),std::invalid_argument);
        }
    }
}
template<class Owner> void ActualCold7InitialReadback() {
    NativeCompositeFixture<Owner> f(2000,false,64,false,true);auto c=ActualCold7Declaration(f);
    // A freshly constructed Idle executor has no consumed-probe edit boundary.
    // Characterize once through the real native scheduler/runner; the actor
    // consumes all raw results and restores routing before the public edit.
    ASSERT_EQ(f.owner->NativeProbeState(),NativeProbeStatus::Idle);
    const std::string run="candidate-attempt/capture/1";
    f.Run(f.Request(0,run,run+"/0"),CompositeMeasurementPurpose::Reference);
    ASSERT_TRUE(f.attempt->Measurement())<<f.attempt->RejectionReason();
    ASSERT_EQ(f.owner->NativeProbeState(),NativeProbeStatus::Completed);
    ASSERT_TRUE(f.owner->NativeProbeOwnsControl());ASSERT_TRUE(f.owner->IsNativeProbeAtEditBoundary());
    ASSERT_FALSE(f.attempt->CandidateWindowReferences());EXPECT_FALSE(f.attempt->Record().consumed);
    EXPECT_EQ(f.owner->NativeTrainingController().State(),NativeTrainingState::Idle);
    EXPECT_FALSE(f.owner->NativeTrainingController().References());EXPECT_FALSE(f.owner->NativeTrainingController().Certificate());
    const auto characterizationGroups=f.attempt->IssuedGroups(),characterizationProbes=f.attempt->IssuedNativeProbes();
    const auto characterizationSamples=f.attempt->RetainedSamples();
    ASSERT_EQ(characterizationGroups,1u);ASSERT_EQ(characterizationProbes,f.protocol.inputs.size()+2);
    EXPECT_EQ(characterizationProbes,f.preparations);EXPECT_GT(characterizationSamples,0u);
    SaveCandidateWindowGroup(f,"cold7-pre-edit-characterization");f.attempt.reset();
    ASSERT_EQ(f.owner->NativeProbeState(),NativeProbeStatus::Completed);ASSERT_TRUE(f.owner->IsNativeProbeAtEditBoundary());
    for(auto& b:c.search.bounds){b.minimumLength=1;b.maximumLength=8;b.minimumSynapses=1;b.maximumSynapses=3;}
    auto actual=f.owner->ReadNativeParameters();actual[0].length=3;actual[0].synapses=2;
    const auto edit=f.owner->ApplyNativeParameters(actual);ASSERT_EQ(edit.status,NativeEditStatus::Applied)<<edit.reason;
    actual=f.owner->ReadNativeParameters();const auto plan=MakeConfiguredNativeTrainingPlan(c);
    const auto captured=CaptureCandidateWindowInitialConfiguration(f.modelSpec,plan,actual,0.);
    const auto wire=EncodeConfiguredNativeTraining(captured);EXPECT_EQ(wire["schema_version"],QJsonValue(7));
    ASSERT_TRUE(wire.value("base_schema_version").isDouble());EXPECT_EQ(wire.value("base_schema_version"),QJsonValue(1));
    EXPECT_EQ(captured.model.inputs[0].attachment,3);EXPECT_EQ(captured.model.inputs[0].synapses,2);
    ASSERT_TRUE(captured.model.inputs[0].resistance);EXPECT_DOUBLE_EQ(*captured.model.inputs[0].resistance,actual[0].resistance);
    EXPECT_EQ(f.modelSpec.inputs[0].attachment,2);EXPECT_EQ(f.modelSpec.inputs[0].synapses,1);EXPECT_FALSE(f.modelSpec.inputs[0].resistance);
    EXPECT_TRUE(captured.search.initialModelRevision.empty());EXPECT_EQ(captured.search.initialModelEpoch,0u);
    EXPECT_FALSE(captured.recordCapacitanceHistory);EXPECT_TRUE(f.owner->OwnedNativeCapacitanceState().isEmpty());
    EXPECT_EQ(EncodeConfiguredNativeTraining(DecodeConfiguredNativeTraining(wire)),wire);
    EXPECT_EQ(EncodeConfiguredNativeTraining(ParseConfiguredNativeTraining(QJsonDocument(wire).toJson(QJsonDocument::Compact).toStdString())),wire);
    EXPECT_EQ(MakeConfiguredNativeTrainingPlan(captured).protocol.candidateWindowMeasurement->referenceInputWindows,
        plan.protocol.candidateWindowMeasurement->referenceInputWindows);
    const auto name=NativeCompositeFixture<Owner>::branch?"cold7-native-initial-declarations/branch":"cold7-native-initial-declarations/classic";
    SavePortableObject(name,"initial-configuration.json",wire);SaveCompositeBoundary(f,name);
    SavePortableObject(name,"declaration-scope.json",{{"kind","native_candidate_window_initial_declaration_scope"},{"schema_version",1},
        {"actual_model_revision",QString::fromStdString(f.Revision())},{"native_groups_issued",double(characterizationGroups)},
        {"native_probes_issued",double(characterizationProbes)},{"sampled_frames",double(characterizationSamples)},
        {"characterization_only",true},{"training_executed",false},{"selected_peak_used_for_declaration",false},
        {"scope","one actual pre-edit characterization supplies the consumed native edit boundary; declaration uses edited physical readback, not its peak; no training certificate"}});
}
template<class Owner> void ActualCold7InitialBindingRefusal(bool wrongWindow) {
    NativeCompositeFixture<Owner> f(2000,false,64,false,true);const auto c=ActualCold7Declaration(f);auto plan=MakeConfiguredNativeTrainingPlan(c);
    if(wrongWindow)plan.inputWindows[0].end+=.001;else plan.composite->geometryPolicy.repeatabilityAbsolute+=1e-6;
    EXPECT_THROW(CaptureCandidateWindowInitialConfiguration(f.modelSpec,plan,f.owner->ReadNativeParameters(),0.),std::invalid_argument);
    EXPECT_EQ(f.attempt->IssuedGroups(),0u);EXPECT_FALSE(f.attempt->CandidateWindowReferences());
    const auto name=wrongWindow?"cold7-native-initial-declarations/wrong-reference-window":"cold7-native-initial-declarations/wrong-common-policy";
    SavePortableObject(name,"original-configuration.json",EncodeConfiguredNativeTraining(c));SaveCompositeBoundary(f,name);
}
}
TEST(NativeCandidateWindowCold7,ClassicInitialDeclarationUsesActualParametersRatherThanTemplate){ActualCold7InitialReadback<NNeuronTimeLearner>();}
TEST(NativeCandidateWindowCold7,BranchInitialDeclarationUsesActualParametersRatherThanTemplate){ActualCold7InitialReadback<NNeuronTimeLearnerBranch>();}
TEST(NativeCandidateWindowCold7,ClassicAllBaseSchemasKeepNumericTypeThroughSerializedBytes){ActualCold7AllBaseSchemasHaveOwningNumbers<NNeuronTimeLearner>();}
TEST(NativeCandidateWindowCold7,BranchAllBaseSchemasKeepNumericTypeThroughSerializedBytes){ActualCold7AllBaseSchemasHaveOwningNumbers<NNeuronTimeLearnerBranch>();}
TEST(NativeCandidateWindowCold7,ActualCommonPolicyMismatchCannotBecomeInitialDeclaration){ActualCold7InitialBindingRefusal<NNeuronTimeLearner>(false);}
TEST(NativeCandidateWindowCold7,ActualReferenceWindowMismatchCannotBecomeInitialDeclaration){ActualCold7InitialBindingRefusal<NNeuronTimeLearnerBranch>(true);}

namespace {
template<class Owner> void CandidateWindowServiceStartsBeforeAnyNativeQueue() {
    NativeCompositeFixture<Owner> f(2000,false,64,false,true);const auto configuration=ActualCold7Declaration(f);
    const auto plan=MakeConfiguredNativeTrainingPlan(configuration);const auto initial=f.Revision();f.attempt.reset();
    f.owner->BeginNativeTraining(plan);const auto& service=f.owner->NativeTrainingController();
    ASSERT_EQ(service.State(),NativeTrainingState::CapturingReferences)<<service.Reason();
    EXPECT_EQ(service.SessionAttempt(),f.serviceAttemptAtConstruction+1);EXPECT_EQ(service.Plan().protocol.schemaVersion,5u);
    EXPECT_EQ(service.Configuration().runId,configuration.runId+"/session/"+std::to_string(f.serviceAttemptAtConstruction+1));
    EXPECT_EQ(service.CompositeInitialConfiguration()["schema_version"],QJsonValue(7));
    EXPECT_EQ(service.CompositeInitialConfiguration()["run_id"],QJsonValue(QString::fromStdString(configuration.runId)));
    EXPECT_FALSE(service.References());EXPECT_FALSE(service.Certificate());EXPECT_TRUE(service.CompositeReferenceGroupIds().empty());
    EXPECT_EQ(service.CompositeGroups(),0u);EXPECT_EQ(service.CompositeNativeProbes(),0u);EXPECT_EQ(service.CompositeSampledFrames(),0u);
    EXPECT_EQ(f.Revision(),initial);EXPECT_TRUE(f.owner->OwnedNativeCapacitanceState().isEmpty());
    const auto archive=EncodeNativeCandidateWindowServiceArchive(service);const auto decoded=DecodeNativeCompositeTrainingArchive(archive.document);
    EXPECT_EQ(decoded.CurrentAttemptId(),service.Configuration().runId);EXPECT_TRUE(decoded.Records().empty());EXPECT_TRUE(decoded.ReferenceGroups().empty());
    const auto name=NativeCompositeFixture<Owner>::branch?"branch-native-window-service5/bootstrap":"classic-native-window-service5/bootstrap";
    SaveCompositeArchive(archive,name);SaveCompositeBoundary(f,name);f.owner->IsNeedToTrain=false;
    EXPECT_EQ(service.Outcome(),TrainingStatus::ExternalStop);EXPECT_FALSE(service.Certificate());EXPECT_EQ(service.CompositeNativeProbes(),0u);
}
}
TEST(NativeCandidateWindowServiceBootstrap,ClassicIdentityAndCold7ExistBeforeFirstQueue){CandidateWindowServiceStartsBeforeAnyNativeQueue<NNeuronTimeLearner>();}
TEST(NativeCandidateWindowServiceBootstrap,BranchIdentityAndCold7ExistBeforeFirstQueue){CandidateWindowServiceStartsBeforeAnyNativeQueue<NNeuronTimeLearnerBranch>();}

namespace {
template<class Owner> NativeTrainingPlan ActualWindowServicePlan(NativeCompositeFixture<Owner>& f,double sync=.2,bool repeat=true,bool c0=false,bool sampleGrid=false) {
    auto c=ActualCold7Declaration(f);c.runId="actual-native-window-service5";c.search.runId=c.runId;
    if(sampleGrid)c.protocolRevision+="/sample-grid-v1/1/5";
    c.search.normalization=f.modelSpec.normalization;c.search.n0CandidateRepeats=repeat && c.search.normalization==Normalization::SynapseCount?2:1;
    c.search.maximumSweeps=1;c.search.tolerances.sync=sync;c.maximumWallSeconds=7200.;
    if(c0){c.recordCapacitanceHistory=true;c.capacitanceMaximumRelativeChange=.2;}
    auto plan=MakeConfiguredNativeTrainingPlan(c);plan.probe.onPrepared=f.prototype.onPrepared;plan.probe.onSample=f.prototype.onSample;return plan;
}
template<class Owner> void SaveWindowService(NativeCompositeFixture<Owner>& f,const std::string& stage) {
    const auto name=std::string(NativeCompositeFixture<Owner>::branch?"branch-native-window-service5/":"classic-native-window-service5/")+stage;
    const auto& service=f.owner->NativeTrainingController();const auto archive=EncodeNativeCandidateWindowServiceArchive(service);
    const auto runtime=EncodeCandidateWindowRuntimePlan(service.Plan());
    EXPECT_EQ(EncodeCandidateWindowRuntimePlan(DecodeCandidateWindowRuntimePlan(runtime,service.Plan().protocol)),runtime);
    EXPECT_EQ(runtime["run_id"],QString::fromStdString(service.Configuration().runId));
    SaveCompositeArchive(archive,name.c_str());SaveCompositeBoundary(f,name.c_str());QJsonArray evidence,domains,references;
    if(service.References())for(const auto& r:service.References()->Inputs())references.append(QJsonObject{{"input_id",QString::fromStdString(r.id)},
        {"group_id",QString::fromStdString(r.measurementGroupId)},{"semantic_proof_id",QString::fromStdString(r.semanticProofId)},{"actual_raw_target",r.rawPotential}});
    const auto& policy=*service.Plan().composite;
    if(service.Search()) {
        for(const auto& d:service.Search()->Domains())domains.append(EncodeResistanceDomainAssessment(d));
        for(const auto& e:service.Search()->Evidence())evidence.append(QJsonObject{{"input_index",double(e.inputIndex)},
            {"trial_id",QString::fromStdString(e.trialId)},{"anchor_trial_id",QString::fromStdString(e.anchorTrialId)},
            {"model_revision",QString::fromStdString(e.modelRevision)},{"model_epoch",double(e.modelEpoch)},
            {"actual_raw_potential",e.measuredRawPotential},{"amplitude_residual",e.amplitudeResidual},
            {"timing_low",e.timingResidualLow},{"timing_high",e.timingResidualHigh},
            {"within_amplitude",e.withinAmplitude},{"within_timing",e.withinTiming}});
    }
    SavePortableObject(name.c_str(),"service5-boundary.json",{{"kind","native_candidate_window_service_boundary"},{"schema_version",1},
        {"scope","actual Service5 before separate runtime2/learned6/summary7 codec stage"},{"outcome",TrainingStatusName(service.Outcome())},
        {"reason",QString::fromStdString(service.Reason())},{"session_attempt",double(service.SessionAttempt())},
        {"model_epoch",double(service.ModelEpoch())},{"reference_complete",bool(service.References())},
        {"original_references",references},{"current_attempt_id",QString::fromStdString(service.Configuration().runId)},
        {"current_attempt_limits",QJsonObject{{"maximum_groups",double(policy.maximumGroups)},{"maximum_native_probes",double(policy.maximumNativeProbes)},
            {"maximum_total_samples",double(policy.maximumTotalSamples)},{"maximum_model_seconds",service.Plan().maximumModelSeconds},
            {"maximum_wall_seconds",service.Plan().maximumWallSeconds},{"maximum_group_model_seconds",policy.maximumGroupModelSeconds},
            {"maximum_group_wall_seconds",policy.maximumGroupWallSeconds},{"maximum_total_primary_bytes",double(policy.maximumTotalPrimaryBytes)}}},
        {"certificate",service.Certificate()?QJsonValue(EncodeTrainingCertificate(*service.Certificate())):QJsonValue(QJsonValue::Null)},
        {"last_core_certificate",service.Search() && service.Search()->Certificate()?QJsonValue(EncodeTrainingCertificate(*service.Search()->Certificate())):QJsonValue(QJsonValue::Null)},
        {"actual_candidate_evidence",evidence},{"actual_resistance_domains",domains},{"completed_portable_package6",false}});
}
template<class Owner> void WindowServiceExact(int mode,bool n0=true,bool c0=false,bool defaultSync=false) {
    NativeCompositeFixture<Owner> f(2000,false,64,c0,n0);auto plan=ActualWindowServicePlan(f,defaultSync?.02:.2,true,c0);f.owner->CalculateMode=mode;
    std::size_t rawClosed=0,completeReferences=0,finals=0;plan.observationSink=[&](const auto&){++rawClosed;};
    plan.compositeSink=[&](const auto& record){const auto& service=f.owner->NativeTrainingController();
        if(record.purpose==CompositeMeasurementPurpose::Reference) {
            ++completeReferences;
            if(completeReferences==1){EXPECT_FALSE(service.References());EXPECT_TRUE(service.CompositeReferenceGroupIds().empty());EXPECT_FALSE(record.consumed);EXPECT_FALSE(record.trainingRequestedAtConsume);}
            else {ASSERT_TRUE(service.References());EXPECT_EQ(service.CompositeReferenceGroupIds().size(),2u);
                for(const auto& r:service.CompositeMeasurements())if(r.purpose==CompositeMeasurementPurpose::Reference){EXPECT_TRUE(r.consumed);EXPECT_EQ(r.trainingRequestedAtConsume,std::optional<bool>(true));}}
        }
        if(record.purpose==CompositeMeasurementPurpose::Final && record.consumed){++finals;EXPECT_FALSE(service.Certificate());}
    };
    ServiceStart(f,plan);ServiceTicks(f);const auto& service=f.owner->NativeTrainingController();ASSERT_TRUE(service.Search());ASSERT_TRUE(service.References());
    EXPECT_EQ(service.Outcome(),defaultSync?TrainingStatus::BudgetExhausted:TrainingStatus::Exact)<<service.Reason();
    if(defaultSync){EXPECT_FALSE(service.Certificate());ASSERT_TRUE(service.Search()->Certificate());EXPECT_FALSE(service.Search()->Certificate()->Exact());}
    else {ASSERT_TRUE(service.Certificate());EXPECT_EQ(service.Certificate()->SchemaVersion(),3u);EXPECT_TRUE(service.Certificate()->Exact());}
    EXPECT_EQ(completeReferences,2u);EXPECT_EQ(finals,2u);EXPECT_EQ(rawClosed,service.CompositeNativeProbes());EXPECT_EQ(rawClosed,f.preparations);
    EXPECT_EQ(service.CompositeSampledFrames(),f.rawSamples);EXPECT_EQ(service.CompositeNativeProbes(),4*service.CompositeGroups());
    EXPECT_EQ(service.Search()->IssuedProbes(),service.CompositeGroups()-2);EXPECT_EQ(service.Configuration().tolerances.sync,defaultSync?.02:.2);
    EXPECT_EQ(service.Configuration().tolerances.amplitudeAbsolute,1e-5);EXPECT_EQ(service.Plan().protocol.minimumAmplitude,1e-6);
    if(n0) {ASSERT_FALSE(service.Search()->CandidateRepeats().empty());EXPECT_EQ(service.Search()->CandidateRepeats()[0].trialIds.size(),2u);}
    else {ASSERT_FALSE(service.Search()->Domains().empty());for(const auto& domain:service.Search()->Domains())EXPECT_EQ(domain.status,ResistanceDomainStatus::Available);}
    for(const auto& r:service.CompositeMeasurements()){EXPECT_EQ(r.attemptId,service.Configuration().runId);EXPECT_EQ(r.semanticProofId,CandidateWindowTrainingSemanticProofId(service.Plan().protocol,r));
        EXPECT_EQ(r.policy.maximumGroupModelSeconds,r.maximumGroupModelSeconds);EXPECT_EQ(r.policy.maximumGroupWallSeconds,r.maximumGroupWallSeconds);}
    if(c0){for(const auto& r:service.CompositeMeasurements()){ASSERT_EQ(r.nativeTrialWitnessIds.size(),4u);for(const auto& [trial,id]:r.nativeTrialWitnessIds)
        EXPECT_EQ(r.capacitanceWitnesses.at(id).modelRevision,r.logical.baseModelRevision);}}
    else EXPECT_TRUE(f.owner->OwnedNativeCapacitanceState().isEmpty());
    SaveWindowService(f,defaultSync?"default-sync":c0?"bound-C0":n0?mode?"N0-mode1":"N0-mode0":"N1-real-domain");
}
template<class Owner> void WindowServiceGrowth(bool warm) {
    NativeCompositeFixture<Owner> f(2000,false,64,false,true);auto plan=ActualWindowServicePlan(f,.02,false);plan.search.maximumCandidatesPerInput=2;
    plan.search.bounds[0].minimumLength=2;plan.search.bounds[0].maximumLength=3;bool stoppedOnOwnedGrowth=false;
    ServiceStart(f,plan);
    ServiceTicks(f,[&](){const auto& service=f.owner->NativeTrainingController();if(warm && !stoppedOnOwnedGrowth && service.State()==NativeTrainingState::Searching &&
        service.ModelEpoch()>0 && f.owner->ReadNativeParameters()[0].length==3){stoppedOnOwnedGrowth=true;f.owner->IsNeedToTrain=false;}});
    const auto& first=f.owner->NativeTrainingController();ASSERT_TRUE(first.References());const auto references=*first.References();
    const auto source=first.CompositeSourceBinding();const auto initial=first.CompositeInitialConfiguration();const auto oldGroups=first.CompositeReferenceGroupIds();
    const auto history=first.CompositeMeasurements().size();ASSERT_TRUE(first.Search());EXPECT_GT(first.Search()->AppliedEdits(),0u);
    if(warm) {
        ASSERT_TRUE(stoppedOnOwnedGrowth);ASSERT_EQ(f.owner->ReadNativeParameters()[0].length,3);ASSERT_NE(f.Revision(),references.InitialModelRevision());
        SaveWindowService(f,"grown-before-warm");f.owner->Reset();bool stoppedOnFreshInput=false;
        plan.compositeSink=[&](const auto& record){if(record.purpose==CompositeMeasurementPurpose::Search && record.logical.inputIndex==0 && record.consumed){
            stoppedOnFreshInput=true;f.owner->IsNeedToTrain=false;}};
        f.owner->BeginNativeTraining(plan);ASSERT_EQ(first.State(),NativeTrainingState::Searching)<<first.Reason();EXPECT_EQ(first.SessionAttempt(),f.serviceAttemptAtConstruction+2);
        EXPECT_EQ(first.CompositeMeasurements().size(),history);EXPECT_EQ(first.CompositeGroups(),0u);EXPECT_EQ(first.CompositeNativeProbes(),0u);
        EXPECT_EQ(first.References()->Inputs(),references.Inputs());EXPECT_EQ(f.owner->ReadNativeParameters()[0].length,3);
        ServiceTicks(f);ASSERT_TRUE(stoppedOnFreshInput);EXPECT_EQ(first.Outcome(),TrainingStatus::ExternalStop);EXPECT_FALSE(first.Certificate());
        EXPECT_EQ(first.CompositeSourceBinding(),source);EXPECT_EQ(first.CompositeInitialConfiguration(),initial);EXPECT_EQ(first.CompositeReferenceGroupIds(),oldGroups);
        EXPECT_GT(first.CompositeMeasurements().size(),history);
        for(const auto& r:first.CompositeMeasurements())if(r.attemptId==first.Configuration().runId && r.windowProposal)
            EXPECT_EQ(r.windowProposal->reference.initialParameters[0].length,2);
        for(const auto& id:oldGroups){const auto found=std::find_if(first.CompositeMeasurements().begin(),first.CompositeMeasurements().end(),[&](const auto& r){return r.groupId==id;});
            ASSERT_NE(found,first.CompositeMeasurements().end());EXPECT_NE(found->attemptId,first.Configuration().runId);}
        SaveWindowService(f,"warm-after-owned-growth");
    } else {
        EXPECT_NE(first.Outcome(),TrainingStatus::Exact);EXPECT_FALSE(first.Certificate());bool observedGrowth=false;
        for(const auto& r:first.CompositeMeasurements())if(r.purpose==CompositeMeasurementPurpose::Search && r.logical.inputIndex==0 && r.windowProposal &&
            r.windowProposal->candidate.parameters[0].length==3 && r.selection && r.selection->geometry && r.selection->geometry->measuredMaximum) {
            const auto& peak=*r.selection->geometry->measuredMaximum;EXPECT_GT(peak.time-r.group.witness.fullBefore.observation.begin,
                first.Plan().protocol.candidateWindowMeasurement->referenceInputWindows[0].endOffset);EXPECT_FALSE(r.semanticProofId.empty());observedGrowth=true;}
        EXPECT_TRUE(observedGrowth);EXPECT_EQ(first.CompositeFinalGroupIds().size(),2u);SaveWindowService(f,"actual-owned-growth-outside-initial-window");
    }
}
template<class Owner> void WindowServiceN1ActualDomain() {
    NativeCompositeFixture<Owner> f(2000,false,64,false,false);auto plan=ActualWindowServicePlan(f,.02,false);plan.search.maximumCandidatesPerInput=2;
    // The initial physical candidate deliberately misses default sync. A
    // second bounded point requires the REAL native effective-domain action;
    // an engineering .2 immediate success would never reach that provider.
    ServiceStart(f,plan);ServiceTicks(f);const auto& service=f.owner->NativeTrainingController();ASSERT_TRUE(service.Search());
    EXPECT_EQ(service.Outcome(),TrainingStatus::BudgetExhausted)<<service.Reason();EXPECT_FALSE(service.Certificate());
    ASSERT_FALSE(service.Search()->Domains().empty());bool available=false;
    for(const auto& d:service.Search()->Domains())if(d.status==ResistanceDomainStatus::Available) {
        available=true;EXPECT_FALSE(d.previewModelJson.empty());EXPECT_FALSE(d.previewModelRevision.empty());EXPECT_EQ(d.geometry.size(),2u);
    }
    EXPECT_TRUE(available);EXPECT_EQ(service.Configuration().tolerances.sync,.02);EXPECT_EQ(service.Configuration().tolerances.amplitudeAbsolute,1e-5);
    EXPECT_EQ(service.CompositeFinalGroupIds().size(),2u);SaveWindowService(f,"N1-real-domain-default-sync");
}
template<class Owner> void WindowServicePartialWarm() {
    NativeCompositeFixture<Owner> f(2000,false,64,false,true);auto plan=ActualWindowServicePlan(f,.2,false);bool stopped=false;
    plan.compositeSink=[&](const auto& r){if(!stopped && r.purpose==CompositeMeasurementPurpose::Reference && r.logical.inputIndex==0){stopped=true;f.owner->IsNeedToTrain=false;}};
    ServiceStart(f,plan);ServiceTicks(f);const auto& service=f.owner->NativeTrainingController();ASSERT_TRUE(stopped);ASSERT_FALSE(service.References());
    ASSERT_EQ(service.CompositeMeasurements().size(),1u);const auto old=service.CompositeMeasurements()[0].groupId;const auto source=service.CompositeSourceBinding();
    EXPECT_FALSE(service.CompositeMeasurements()[0].consumed);EXPECT_FALSE(service.CompositeMeasurements()[0].trainingRequestedAtConsume);SaveWindowService(f,"partial-before-warm");
    f.owner->Reset();f.owner->BeginNativeTraining(plan);ASSERT_EQ(service.State(),NativeTrainingState::CapturingReferences)<<service.Reason();
    EXPECT_EQ(service.SessionAttempt(),f.serviceAttemptAtConstruction+2);EXPECT_FALSE(service.References());EXPECT_EQ(service.CompositeGroups(),0u);ServiceTicks(f);
    ASSERT_EQ(service.Outcome(),TrainingStatus::Exact)<<service.Reason();ASSERT_TRUE(service.References());EXPECT_EQ(service.CompositeSourceBinding(),source);
    ASSERT_FALSE(service.CompositeMeasurements().empty());EXPECT_EQ(service.CompositeMeasurements()[0].groupId,old);EXPECT_FALSE(service.CompositeMeasurements()[0].consumed);
    EXPECT_FALSE(service.CompositeMeasurements()[0].trainingRequestedAtConsume);for(const auto& id:service.CompositeReferenceGroupIds())EXPECT_NE(id,old);
    SaveWindowService(f,"partial-warm-fresh-allN");
}
enum class WindowServiceFault { NeedSetter,NeedDirect,NeedConnected,Source,FinalSinkStop,FinalSinkThrow };
template<class Owner> void WindowServiceRejectsCallbackFault(WindowServiceFault fault) {
    NativeCompositeFixture<Owner> f(2000,false,64,false,true,fault==WindowServiceFault::NeedConnected);auto plan=ActualWindowServicePlan(f,.2,false);bool reached=false;
    if(fault==WindowServiceFault::FinalSinkStop || fault==WindowServiceFault::FinalSinkThrow)plan.compositeSink=[&](const auto& r){
        if(r.purpose==CompositeMeasurementPurpose::Final && r.logical.inputIndex==(NativeCompositeFixture<Owner>::branch?0u:1u)) {
            reached=true;EXPECT_FALSE(f.owner->NativeTrainingController().Certificate());
            if(fault==WindowServiceFault::FinalSinkThrow)throw std::runtime_error("service5-final-sink-control");f.owner->IsNeedToTrain=false;}};
    else plan.beforeCompositeConsume=[&](const auto& r){if(r.purpose==CompositeMeasurementPurpose::Reference && r.logical.inputIndex==1){
        reached=true;EXPECT_FALSE(f.owner->NativeTrainingController().References());
        if(fault==WindowServiceFault::NeedSetter)f.owner->IsNeedToTrain=false;
        else if(fault==WindowServiceFault::NeedDirect)f.owner->IsNeedToTrain.SetDataDirect(false);
        else if(fault==WindowServiceFault::NeedConnected)f.flag->Value=false;
        else {const auto before=f.Revision();f.owner->template GetComponentL<NPulseGeneratorTransit>("DatasetMatrix.Generator1",true)->Amplitude=1.5;EXPECT_EQ(f.Revision(),before);}}};
    ServiceStart(f,plan);ServiceTicks(f);const auto& service=f.owner->NativeTrainingController();ASSERT_TRUE(reached);EXPECT_FALSE(service.Certificate());
    EXPECT_EQ(service.Outcome(),fault==WindowServiceFault::Source || fault==WindowServiceFault::FinalSinkThrow?TrainingStatus::InvalidObservation:TrainingStatus::ExternalStop);
    if(fault!=WindowServiceFault::FinalSinkStop && fault!=WindowServiceFault::FinalSinkThrow){EXPECT_FALSE(service.References());EXPECT_TRUE(service.CompositeReferenceGroupIds().empty());
        for(const auto& r:service.CompositeMeasurements()){EXPECT_FALSE(r.consumed);EXPECT_FALSE(r.trainingRequestedAtConsume);}}
    SaveWindowService(f,"callback-fault");
}
template<class Owner> void WindowServiceMergedIsDiagnostic() {
    NativeCompositeFixture<Owner> f(2000,true,64,false,true);auto plan=ActualWindowServicePlan(f,.2,false);ServiceStart(f,plan);ServiceTicks(f);
    const auto& service=f.owner->NativeTrainingController();EXPECT_EQ(service.Outcome(),TrainingStatus::InvalidObservation);EXPECT_FALSE(service.References());EXPECT_FALSE(service.Certificate());
    ASSERT_FALSE(service.CompositeMeasurements().empty());const auto& r=service.CompositeMeasurements().back();EXPECT_FALSE(r.consumed);
    ASSERT_TRUE(r.selection);ASSERT_TRUE(r.selection->geometry);EXPECT_NE(r.selection->geometry->validity,DeclaredWindowBasinValidity::Valid);SaveWindowService(f,"merged-diagnostic");
}
template<class Owner> void WindowServicePreservesClippedGroupBudget() {
    NativeCompositeFixture<Owner> f(2000,false,64,false,true);auto plan=ActualWindowServicePlan(f,.2,false);plan.maximumModelSeconds=.8;plan.composite->maximumGroupModelSeconds=.8;
    ServiceStart(f,plan);ServiceTicks(f);const auto& service=f.owner->NativeTrainingController();EXPECT_EQ(service.Outcome(),TrainingStatus::BudgetExhausted);
    EXPECT_FALSE(service.Certificate());EXPECT_FALSE(service.References());bool clipped=false;
    for(const auto& r:service.CompositeMeasurements()){EXPECT_EQ(r.policy.maximumGroupModelSeconds,r.maximumGroupModelSeconds);
        if(r.maximumGroupModelSeconds<plan.composite->maximumGroupModelSeconds){clipped=true;EXPECT_FALSE(r.consumed);EXPECT_NE(r.groupState,NativeMatchedOmissionState::Completed);}}
    EXPECT_TRUE(clipped);EXPECT_GT(service.CompositeSampledFrames(),0u);SaveWindowService(f,"actual-clipped-group-budget");
}
}
TEST(NativeCandidateWindowService,BranchReservesFullGroupBeforeIssuingNextProbe)
{
    NativeCompositeFixture<NNeuronTimeLearnerBranch> f(2000,false,64,false,true);
    auto c=ActualCold7Declaration(f);
    c.protocolRevision="reserve-group-v1/"+c.protocolRevision+"/sample-grid-v1/1/5";
    c.search.tolerances.sync=.2;
    c.maximumModelSeconds=c.composite->maximumGroupModelSeconds+.1;
    auto plan=MakeConfiguredNativeTrainingPlan(c);
    plan.probe.onPrepared=f.prototype.onPrepared;
    plan.probe.onSample=f.prototype.onSample;
    ServiceStart(f,plan);
    ServiceTicks(f);
    const auto& service=f.owner->NativeTrainingController();
    ASSERT_EQ(service.Outcome(),TrainingStatus::BudgetExhausted)<<service.Reason();
    EXPECT_EQ(service.Reason(),"native_composite_insufficient_group_reserve");
    EXPECT_FALSE(service.Certificate());
    EXPECT_FALSE(service.References());
    ASSERT_EQ(service.CompositeMeasurements().size(),1u);
    EXPECT_EQ(service.CompositeMeasurements().front().groupState,NativeMatchedOmissionState::Completed);
    EXPECT_EQ(f.preparations,4u);
}
TEST(NativeCandidateWindowService,BranchSampleGridChecksBothRepeatedSearchAndPortableFinal)
{
    NativeCompositeFixture<NNeuronTimeLearnerBranch> f(2000,false,64,false,true);
    auto plan=ActualWindowServicePlan(f,.2,true,false,true);
    f.owner->CalculateMode=0;
    ServiceStart(f,plan);
    ServiceTicks(f);
    const auto& service=f.owner->NativeTrainingController();
    ASSERT_TRUE(service.Search())<<service.Reason();
    ASSERT_TRUE(service.Certificate())<<service.Reason();
    ASSERT_TRUE(service.Certificate()->Exact());
    ASSERT_EQ(service.Search()->CandidateRepeats().size(),1u);
    EXPECT_EQ(service.Search()->CandidateRepeats()[0].trialIds.size(),2u);
    auto checked=EncodeAndValidateNativeCandidateWindowServiceArchive(service);
    const auto proof=CandidateWindowPortableTrainingProof::Replay(std::move(checked.second),
        service.Plan().search.tolerances,f.Revision(),service.ModelEpoch());
    ASSERT_TRUE(proof.Certificate());
    EXPECT_NO_THROW(proof.RequireCertificate(EncodeTrainingCertificate(*service.Certificate())));
    SaveWindowService(f,"sample-grid-v1");
}
TEST(NativeCandidateWindowService,ClassicN0CalculateMode0FreshAllNFinal){WindowServiceExact<NNeuronTimeLearner>(0);}
TEST(NativeCandidateWindowService,BranchN0CalculateMode0FreshAllNFinal){WindowServiceExact<NNeuronTimeLearnerBranch>(0);}
TEST(NativeCandidateWindowService,ClassicN0CalculateMode1FreshAllNFinal){WindowServiceExact<NNeuronTimeLearner>(1);}
TEST(NativeCandidateWindowService,BranchN0CalculateMode1FreshAllNFinal){WindowServiceExact<NNeuronTimeLearnerBranch>(1);}
TEST(NativeCandidateWindowService,ClassicN1UsesActualEffectiveDomainProvider){WindowServiceN1ActualDomain<NNeuronTimeLearner>();}
TEST(NativeCandidateWindowService,BranchN1UsesActualEffectiveDomainProvider){WindowServiceN1ActualDomain<NNeuronTimeLearnerBranch>();}
TEST(NativeCandidateWindowService,ClassicDefaultSyncRemainsNonExact){WindowServiceExact<NNeuronTimeLearner>(1,true,false,true);}
TEST(NativeCandidateWindowService,BranchDefaultSyncRemainsNonExact){WindowServiceExact<NNeuronTimeLearnerBranch>(1,true,false,true);}
TEST(NativeCandidateWindowService,ClassicBoundC0WitnessesStayOnBaseRevision){WindowServiceExact<NNeuronTimeLearner>(1,true,true);}
TEST(NativeCandidateWindowService,BranchBoundC0WitnessesStayOnBaseRevision){WindowServiceExact<NNeuronTimeLearnerBranch>(1,true,true);}
TEST(NativeCandidateWindowService,ClassicWarmAfterOwnedGrowthKeepsOriginalTargetsAndHistory){WindowServiceGrowth<NNeuronTimeLearner>(true);}
TEST(NativeCandidateWindowService,BranchWarmAfterOwnedGrowthKeepsOriginalTargetsAndHistory){WindowServiceGrowth<NNeuronTimeLearnerBranch>(true);}
TEST(NativeCandidateWindowService,ClassicPartialWarmDiscardsExpiredSeedsAndRecapturesAllN){WindowServicePartialWarm<NNeuronTimeLearner>();}
TEST(NativeCandidateWindowService,BranchPartialWarmDiscardsExpiredSeedsAndRecapturesAllN){WindowServicePartialWarm<NNeuronTimeLearnerBranch>();}
TEST(NativeCandidateWindowService,ClassicSetterFalseBeforeAllNDoesNotPromotePrefix){WindowServiceRejectsCallbackFault<NNeuronTimeLearner>(WindowServiceFault::NeedSetter);}
TEST(NativeCandidateWindowService,BranchDirectFalseBeforeAllNDoesNotPromotePrefix){WindowServiceRejectsCallbackFault<NNeuronTimeLearnerBranch>(WindowServiceFault::NeedDirect);}
TEST(NativeCandidateWindowService,ClassicConnectedFalseBeforeAllNDoesNotPromotePrefix){WindowServiceRejectsCallbackFault<NNeuronTimeLearner>(WindowServiceFault::NeedConnected);}
TEST(NativeCandidateWindowService,BranchActualSourceEditBeforeReleaseDoesNotPromotePrefix){WindowServiceRejectsCallbackFault<NNeuronTimeLearnerBranch>(WindowServiceFault::Source);}
TEST(NativeCandidateWindowService,ClassicLastSinkStopCannotPublishCertificate){WindowServiceRejectsCallbackFault<NNeuronTimeLearner>(WindowServiceFault::FinalSinkStop);}
TEST(NativeCandidateWindowService,BranchLastSinkThrowCannotPublishCertificate){WindowServiceRejectsCallbackFault<NNeuronTimeLearnerBranch>(WindowServiceFault::FinalSinkThrow);}
TEST(NativeCandidateWindowService,ClassicOwnedGrowthMeasuresPeakBeyondInitialReferenceWindow){WindowServiceGrowth<NNeuronTimeLearner>(false);}
TEST(NativeCandidateWindowService,BranchOwnedGrowthMeasuresPeakBeyondInitialReferenceWindow){WindowServiceGrowth<NNeuronTimeLearnerBranch>(false);}
TEST(NativeCandidateWindowService,ClassicMergedVertexRemainsDiagnostic){WindowServiceMergedIsDiagnostic<NNeuronTimeLearner>();}
TEST(NativeCandidateWindowService,BranchMergedVertexRemainsDiagnostic){WindowServiceMergedIsDiagnostic<NNeuronTimeLearnerBranch>();}
TEST(NativeCandidateWindowService,ClassicActualClippedGroupBudgetIsNotReplacedByPlanCap){WindowServicePreservesClippedGroupBudget<NNeuronTimeLearner>();}
TEST(NativeCandidateWindowService,BranchActualClippedGroupBudgetIsNotReplacedByPlanCap){WindowServicePreservesClippedGroupBudget<NNeuronTimeLearnerBranch>();}

namespace {
template<class Owner> void WindowManualClosedMeasurementAuthority(bool foreignService,bool newManualAfterFinished=false) {
    NativeCompositeFixture<Owner> f(2000,false,64,false,true);
    // Declare the foreign plan before the manual reference capture. This also
    // enables protocol5 once; no late window/source retarget is involved.
    const auto earliestAttemptModel=f.Time(),earliestAttemptWall=Wall();
    const auto foreignPlan=ActualWindowServicePlan(f,.2,false);
    const auto refs=CaptureWindowReferences(f);
    VerificationConfig config{"candidate-attempt/final/1",f.Revision(),4,0,0};config.tolerances.sync=.2;
    FinalVerificationSession final(refs,*f.attempt->CandidateWindowReferences(),config);
    const auto request=final.NextRequest();ASSERT_TRUE(request);
    std::unique_ptr<FinalVerificationSession> afterNewToken;
    if(newManualAfterFinished) {
        afterNewToken=std::make_unique<FinalVerificationSession>(refs,*f.attempt->CandidateWindowReferences(),config);
        const auto repeated=afterNewToken->NextRequest();ASSERT_TRUE(repeated);ASSERT_EQ(repeated->trialId,request->trialId);
    }
    // Keep the original, REAL group/attempt clocks alive across several later
    // native groups. A short default deadline would mask the ownership issue.
    constexpr double groupModelLimit=30.,groupWallLimit=3600.;
    f.Run(*request,CompositeMeasurementPurpose::Final,[&](const auto& p){final.ArmCandidateWindow(p);if(afterNewToken)afterNewToken->ArmCandidateWindow(p);},{},groupModelLimit,groupWallLimit);
    ASSERT_TRUE(f.attempt->Measurement())<<f.attempt->RejectionReason();
    const auto pending=*f.attempt->Measurement();const auto pendingRecord=f.attempt->Record();
    const auto cachedRevision=f.Revision();const auto ownerLife=f.owner->ObserveLifecycle();
    const auto oldC0=f.owner->OwnedNativeCapacitanceState();ASSERT_TRUE(oldC0.isEmpty());
    ASSERT_TRUE(pendingRecord.windowProposal);ASSERT_TRUE(pendingRecord.candidateWindowSpecification);
    ASSERT_EQ(pendingRecord.windowProposal->candidateModelRevision,cachedRevision);
    const auto frozenProposal=EncodeCandidateWindowProposalData(*pendingRecord.windowProposal);
    const auto neuron=f.owner->template GetComponentL<NPulseNeuron>("Neuron",true);
    const auto dataset=f.owner->template GetComponentL<NDatasetMatrix>("DatasetMatrix",true);
    const auto source=f.owner->template GetComponentL<NPulseGeneratorTransit>("DatasetMatrix.Generator1",true);
    ASSERT_TRUE(neuron);ASSERT_TRUE(dataset);ASSERT_TRUE(source);
    const auto datasetIdentity=NmsdkTools::IdentifyModel(dataset.Get());ASSERT_TRUE(datasetIdentity["valid"].toBool());
    const auto beforeTime=f.Time();const auto oldGroups=f.attempt->IssuedGroups(),oldProbes=f.attempt->IssuedNativeProbes();
    const auto stage=foreignService?"foreign-service-old-pending":"own-next-group-old-pending";
    SaveCandidateWindowGroup(f,stage);
    const auto name=std::string(NativeCompositeFixture<Owner>::branch?"branch-window-live-authority/":"classic-window-live-authority/")+
        (foreignService?"foreign-finished":"own-next-group");
    const auto historicalArchive=EncodeNativeCandidateWindowTrainingArchive(*f.attempt);
    SaveCompositeArchive(historicalArchive,(name+"/old-manual-journal").c_str());
    ASSERT_EQ(final.AcceptedInputs(),0u);ASSERT_FALSE(final.Certificate());
    const auto oldFamily=f.attempt->OwnerFamilyBinding();
    std::unique_ptr<NativeCompositeTrainingAttempt> retainedManual;
    if(foreignService) {
        // Deliberately retain the old public manual actor. ServiceStart would
        // destroy it, preventing this exact takeover/release regression.
        retainedManual=std::move(f.attempt);
        f.owner->CalculateMode=1;f.owner->BeginNativeTraining(foreignPlan,true);
        ASSERT_EQ(f.owner->NativeTrainingController().State(),NativeTrainingState::CapturingReferences)
            <<f.owner->NativeTrainingController().Reason();
        ServiceTicks(f);const auto& service=f.owner->NativeTrainingController();
        ASSERT_EQ(service.State(),NativeTrainingState::Finished);ASSERT_EQ(service.Outcome(),TrainingStatus::Exact)<<service.Reason();
        ASSERT_TRUE(service.Search());ASSERT_EQ(service.Search()->AppliedEdits(),0u);
        ASSERT_EQ(service.SessionAttempt(),f.serviceAttemptAtConstruction+1);ASSERT_NE(service.CompositeOwnerFamilyBinding(),oldFamily);
        ASSERT_EQ(retainedManual->IssuedGroups(),oldGroups);ASSERT_EQ(retainedManual->IssuedNativeProbes(),oldProbes);
        SaveWindowService(f,"foreign-finished-while-manual-proof-pending");
    } else {
        // A new raw executor generation belonging to THIS manual actor must
        // not revoke an otherwise current closed measurement by itself.
        const auto next=f.Request(0,"candidate-attempt","candidate-attempt/search/999");
        f.Run(next,CompositeMeasurementPurpose::Search,{},{},groupModelLimit,groupWallLimit);
        ASSERT_TRUE(f.attempt->Measurement())<<f.attempt->RejectionReason();SaveCandidateWindowGroup(f,"own-intervening-group");
        ASSERT_EQ(f.attempt->IssuedGroups(),oldGroups+1);ASSERT_EQ(f.attempt->IssuedNativeProbes(),oldProbes+4);
        const auto ownRecord=f.attempt->Record();ASSERT_TRUE(ownRecord.windowProposal);
        ASSERT_EQ(ownRecord.windowProposal->candidateModelRevision,pendingRecord.windowProposal->candidateModelRevision);
        ASSERT_EQ(ownRecord.windowProposal->candidateBinding,pendingRecord.windowProposal->candidateBinding);
    }
    // Ordinary scheduler execution advanced native time. No Reset, Build,
    // source/parameter edit, graph replacement or synthetic clock is used.
    ASSERT_GT(f.Time(),beforeTime);ASSERT_TRUE(ownerLife.IsCurrent());ASSERT_TRUE(f.owner->IsNeedToTrain.GetData());
    ASSERT_EQ(f.owner->template GetComponentL<NPulseNeuron>("Neuron",true).Get(),neuron.Get());
    ASSERT_EQ(f.owner->template GetComponentL<NDatasetMatrix>("DatasetMatrix",true).Get(),dataset.Get());
    ASSERT_EQ(f.owner->template GetComponentL<NPulseGeneratorTransit>("DatasetMatrix.Generator1",true).Get(),source.Get());
    ASSERT_EQ(f.Revision(),cachedRevision);
    ASSERT_EQ(f.owner->OwnedNativeCapacitanceState(),oldC0);EXPECT_FALSE(f.owner->ReadNativeTrainingCapacitance());
    const auto afterDataset=NmsdkTools::IdentifyModel(dataset.Get());ASSERT_TRUE(afterDataset["valid"].toBool());
    ASSERT_EQ(afterDataset["model"],datasetIdentity["model"]);
    // Portable replay is intentionally independent of the current executor
    // owner. A takeover does not erase valid historical full/omit/repeat DATA.
    const auto historicalReplay=DecodeNativeCompositeTrainingArchive(historicalArchive.document);
    ASSERT_EQ(historicalReplay.ReferenceGroups().size(),2u);ASSERT_EQ(historicalReplay.Records().size(),3u);
    ASSERT_EQ(historicalReplay.Records().back().groupId,pendingRecord.groupId);
    ASSERT_EQ(historicalReplay.Records().back().semanticProofId,pending.SemanticProofId());
    ASSERT_TRUE(historicalReplay.Records().back().windowProposal);
    ASSERT_EQ(EncodeCandidateWindowProposalData(*historicalReplay.Records().back().windowProposal),frozenProposal);
    const auto admissionModel=f.Time(),admissionWall=Wall();
    ASSERT_LT(admissionModel-pendingRecord.startModel,pendingRecord.maximumGroupModelSeconds);
    ASSERT_LT(admissionWall-pendingRecord.startWall,pendingRecord.maximumGroupWallSeconds);
    // These REAL timestamps precede actor construction, so the differences
    // conservatively upper-bound the attempt's own elapsed values.
    ASSERT_LT(admissionModel-earliestAttemptModel,pendingRecord.attemptLimits.maximumModelSeconds);
    ASSERT_LT(admissionWall-earliestAttemptWall,pendingRecord.attemptLimits.maximumWallSeconds);
    final.ConsumeCandidateWindow(pending,cachedRevision);
    // Save the ACTUAL observation even when the proposed negative assertion
    // below is red. Historical data validity is not a current live lease.
    SavePortableObject(name.c_str(),"live-authority-observation.json",{{"kind","candidate_window_manual_live_authority_control"},{"schema_version",1},
        {"foreign_service_executed",foreignService},{"declared_expected_live_revocation",foreignService},
        {"old_group_id",QString::fromStdString(pendingRecord.groupId)},{"old_family",QString::fromStdString(oldFamily)},
        {"old_logical_run",QString::fromStdString(pendingRecord.logical.runId)},{"old_logical_trial",QString::fromStdString(pendingRecord.logical.trialId)},
        {"historical_measurement_primary_retained",true},{"historical_archive_replayed_after_intervening_work",true},
        {"historical_semantic_proof_id",QString::fromStdString(pending.SemanticProofId())},
        {"owner_lifecycle_current",ownerLife.IsCurrent()},{"actual_need_to_train",f.owner->IsNeedToTrain.GetData()},
        {"model_revision_before",QString::fromStdString(cachedRevision)},{"model_revision_after",QString::fromStdString(f.Revision())},
        {"group_start_model",pendingRecord.startModel},{"admission_model",admissionModel},{"group_model_limit",pendingRecord.maximumGroupModelSeconds},
        {"group_start_wall",pendingRecord.startWall},{"admission_wall",admissionWall},{"group_wall_limit",pendingRecord.maximumGroupWallSeconds},
        {"earliest_attempt_model",earliestAttemptModel},{"earliest_attempt_wall",earliestAttemptWall},
        {"attempt_model_limit",pendingRecord.attemptLimits.maximumModelSeconds},{"attempt_wall_limit",pendingRecord.attemptLimits.maximumWallSeconds},
        {"actual_C0_remains_absent",f.owner->OwnedNativeCapacitanceState().isEmpty()},
        {"executor_control_generation_publicly_observed",false},{"actual_final_status",VerificationStatusName(final.Status())},
        {"actual_accepted_inputs",double(final.AcceptedInputs())},{"certificate",final.Certificate()?QJsonValue(EncodeTrainingCertificate(*final.Certificate())):QJsonValue(QJsonValue::Null)}});
    SaveCompositeBoundary(f,name.c_str());
    if(foreignService) {
        // Expected control contract, not a claim that Pulse800 implements it.
        // Foreign Begin takes over the same executor; Finished/Need=true must
        // not revive the old actor's authority to accept a NEW final input.
        EXPECT_EQ(final.Status(),VerificationStatus::InvalidObservation);EXPECT_EQ(final.AcceptedInputs(),0u);EXPECT_FALSE(final.Certificate());
        if(newManualAfterFinished) {
            // A NEW explicit manual family is legal after Finished. Its token
            // must neither inherit nor revive the retained old native lease.
            f.attempt=std::make_unique<NativeCompositeTrainingAttempt>(*f.owner,f.protocol,pendingRecord.attemptLimits,
                NativeCandidateWindowAttemptDeclaration{"manual-after-finished",128u*1024u*1024u},f.Time(),Wall());
            ASSERT_NE(f.attempt->OwnerFamilyBinding(),oldFamily);
            ASSERT_NE(f.attempt->OwnerFamilyBinding(),f.owner->NativeTrainingController().CompositeOwnerFamilyBinding());
            ASSERT_TRUE(ownerLife.IsCurrent());ASSERT_TRUE(f.owner->IsNeedToTrain.GetData());ASSERT_EQ(f.Revision(),cachedRevision);
            ASSERT_EQ(f.owner->OwnedNativeCapacitanceState(),oldC0);
            ASSERT_LT(f.Time()-pendingRecord.startModel,pendingRecord.maximumGroupModelSeconds);ASSERT_LT(Wall()-pendingRecord.startWall,pendingRecord.maximumGroupWallSeconds);
            ASSERT_LT(f.Time()-earliestAttemptModel,pendingRecord.attemptLimits.maximumModelSeconds);ASSERT_LT(Wall()-earliestAttemptWall,pendingRecord.attemptLimits.maximumWallSeconds);
            ASSERT_TRUE(afterNewToken);afterNewToken->ConsumeCandidateWindow(pending,cachedRevision);
            EXPECT_EQ(afterNewToken->Status(),VerificationStatus::InvalidObservation);EXPECT_EQ(afterNewToken->AcceptedInputs(),0u);
            ASSERT_FALSE(afterNewToken->Rejected().empty());EXPECT_EQ(afterNewToken->Rejected().back().reason,"native_training_owner_control_replaced");
            SavePortableObject(name.c_str(),"after-new-token-observation.json",{{"kind","old_manual_after_new_manual_factory"},{"schema_version",1},
                {"old_family",QString::fromStdString(oldFamily)},{"new_manual_family",QString::fromStdString(f.attempt->OwnerFamilyBinding())},
                {"new_manual_groups_issued",double(f.attempt->IssuedGroups())},{"old_consumer_status",VerificationStatusName(afterNewToken->Status())},
                {"old_consumer_accepted_inputs",double(afterNewToken->AcceptedInputs())},{"old_rejection_reason",QString::fromStdString(afterNewToken->Rejected().back().reason)},
                {"private_token_serialized",false},{"actual_native_time",f.Time()}});
            const auto freshRefs=CaptureWindowReferences(f,true,"manual-after-finished-reference","manual-after-finished");
            VerificationConfig freshConfig{"manual-after-finished/final/1",f.Revision(),4,0,0};freshConfig.tolerances.sync=.2;
            FinalVerificationSession fresh(freshRefs,*f.attempt->CandidateWindowReferences(),freshConfig);
            std::size_t freshInputs=0;while(const auto next=fresh.NextRequest()) {
                f.Run(*next,CompositeMeasurementPurpose::Final,[&](const auto& p){fresh.ArmCandidateWindow(p);},{},groupModelLimit,groupWallLimit);
                ASSERT_TRUE(f.attempt->Measurement())<<f.attempt->RejectionReason();SaveCandidateWindowGroup(f,"manual-after-finished-final-"+std::to_string(++freshInputs));
                fresh.ConsumeCandidateWindow(*f.attempt->Measurement(),f.Revision());
            }
            ASSERT_EQ(freshInputs,2u);ASSERT_EQ(fresh.AcceptedInputs(),2u);ASSERT_TRUE(fresh.Certificate());EXPECT_EQ(fresh.Status(),VerificationStatus::Exact);
            SaveWindowCoreCertificate(f,"new-manual-after-finished",*fresh.Certificate());
        }
    } else {
        ASSERT_EQ(final.AcceptedInputs(),1u);ASSERT_EQ(final.Status(),VerificationStatus::Collecting);
        const auto last=final.NextRequest();ASSERT_TRUE(last);
        f.Run(*last,CompositeMeasurementPurpose::Final,[&](const auto& p){final.ArmCandidateWindow(p);},{},groupModelLimit,groupWallLimit);
        ASSERT_TRUE(f.attempt->Measurement())<<f.attempt->RejectionReason();SaveCandidateWindowGroup(f,"own-next-group-final-input1");
        final.ConsumeCandidateWindow(*f.attempt->Measurement(),f.Revision());
        ASSERT_TRUE(final.Certificate());EXPECT_EQ(final.AcceptedInputs(),2u);EXPECT_EQ(final.Status(),VerificationStatus::Exact);
        SaveWindowCoreCertificate(f,"own-next-groups-still-allowed",*final.Certificate());
        SaveCompositeArchive(EncodeNativeCandidateWindowTrainingArchive(*f.attempt),(name+"/after-own-groups-journal").c_str());
    }
}
}
TEST(NativeCandidateWindowManualAuthority,ClassicForeignBeginThenFinishedDoesNotReviveOldManualConsume){WindowManualClosedMeasurementAuthority<NNeuronTimeLearner>(true);}
TEST(NativeCandidateWindowManualAuthority,BranchForeignBeginThenFinishedDoesNotReviveOldManualConsume){WindowManualClosedMeasurementAuthority<NNeuronTimeLearnerBranch>(true);}
TEST(NativeCandidateWindowManualAuthority,ClassicOwnNextGroupsKeepCurrentClosedMeasurementUsable){WindowManualClosedMeasurementAuthority<NNeuronTimeLearner>(false);}
TEST(NativeCandidateWindowManualAuthority,BranchOwnNextGroupsKeepCurrentClosedMeasurementUsable){WindowManualClosedMeasurementAuthority<NNeuronTimeLearnerBranch>(false);}

namespace {
enum class ManualTakeoverKind { FailedBegin,ScalarThree,FixedFour };
template<class Owner> void WindowManualOtherServiceTakeover(ManualTakeoverKind kind) {
    NativeCompositeFixture<Owner> f(2000,false,64,false,true);auto legacy=CompositeCold(f);
    if(kind==ManualTakeoverKind::ScalarThree)legacy.composite.reset();
    auto foreign=MakeConfiguredNativeTrainingPlan(legacy);
    const auto earliestAttemptModel=f.Time(),earliestAttemptWall=Wall();
    if(kind==ManualTakeoverKind::FailedBegin) {
        foreign=ActualWindowServicePlan(f,.2,false);foreign.maximumReferenceProbes=0;
    } else EnableCandidateWindow(f);
    const auto refs=CaptureWindowReferences(f);VerificationConfig config{"candidate-attempt/final/1",f.Revision(),4,0,0};config.tolerances.sync=.2;
    FinalVerificationSession final(refs,*f.attempt->CandidateWindowReferences(),config);const auto request=final.NextRequest();ASSERT_TRUE(request);
    f.Run(*request,CompositeMeasurementPurpose::Final,[&](const auto& p){final.ArmCandidateWindow(p);},{},30.,3600.);
    ASSERT_TRUE(f.attempt->Measurement())<<f.attempt->RejectionReason();const auto pending=*f.attempt->Measurement();const auto record=f.attempt->Record();
    const auto beforeRevision=f.Revision();const auto beforeC0=f.owner->OwnedNativeCapacitanceState();
    const auto life=f.owner->ObserveLifecycle();const auto neuron=f.owner->template GetComponentL<NPulseNeuron>("Neuron",true);
    const auto dataset=f.owner->template GetComponentL<NDatasetMatrix>("DatasetMatrix",true);
    const auto source=f.owner->template GetComponentL<NPulseGeneratorTransit>("DatasetMatrix.Generator1",true);
    const auto beforeSource=NmsdkTools::IdentifyModel(dataset.Get());ASSERT_TRUE(beforeSource["valid"].toBool());ASSERT_TRUE(beforeC0.isEmpty());
    const auto name=std::string(NativeCompositeFixture<Owner>::branch?"branch-window-control-lifetime/":"classic-window-control-lifetime/")+
        (kind==ManualTakeoverKind::FailedBegin?"failed-begin":kind==ManualTakeoverKind::ScalarThree?"scalar3-takeover":"fixed4-takeover");
    SaveCandidateWindowGroup(f,"old-before-other-service");const auto historical=EncodeNativeCandidateWindowTrainingArchive(*f.attempt);
    SaveCompositeArchive(historical,(name+"/old-journal").c_str());
    std::size_t foreignSamples=0,foreignPrepared=0;std::unique_ptr<NmsdkWorker::EvidenceWriter> scalarWriter;
    if(kind==ManualTakeoverKind::ScalarThree) {
        // A real scalar3 source/probe dispatch, stopped by ACTUAL model time.
        // No Exact claim or invented complete scalar observation is needed.
        foreign.maximumModelSeconds=.03;foreign.maximumWallSeconds=7200.;
        if(const auto output=std::getenv("TIMELEARNER_COMPOSITE_OUTPUT")) {
            const auto directory=QString::fromLocal8Bit(output)+"/"+QString::fromStdString(name)+"/foreign-scalar3";
            Require(QDir().mkpath(directory),"control_lifetime_scalar_directory");
            scalarWriter=std::make_unique<NmsdkWorker::EvidenceWriter>(directory,NativeCompositeFixture<Owner>::branch?1u:2u);
        }
        foreign.probe.onPrepared=[&](const auto& p,const auto& s){++foreignPrepared;if(scalarWriter)scalarWriter->Prepared(p,s);};
        foreign.probe.onSample=[&](const auto& s){++foreignSamples;if(scalarWriter)scalarWriter->Sample(s);};
        foreign.observationSink=[&](const auto& p){if(scalarWriter)scalarWriter->Observation(p);};
    }
    if(kind==ManualTakeoverKind::FixedFour) {
        // This is an actual admitted protocol4 takeover, not the failed-Begin
        // control above. Its group budget must fit inside its attempt budget.
        foreign.maximumModelSeconds=.8;foreign.composite->maximumGroupModelSeconds=.8;
    }
    auto old=std::move(f.attempt);const auto beforeTime=f.Time();f.owner->CalculateMode=1;f.owner->BeginNativeTraining(foreign,true);
    const auto& service=f.owner->NativeTrainingController();
    if(kind==ManualTakeoverKind::FailedBegin) {
        ASSERT_EQ(service.State(),NativeTrainingState::Finished);ASSERT_EQ(service.Outcome(),TrainingStatus::InvalidModel);
        ASSERT_EQ(service.SessionAttempt(),f.serviceAttemptAtConstruction);ASSERT_EQ(service.CompositeNativeProbes(),0u);ASSERT_EQ(f.Time(),beforeTime);
        ASSERT_TRUE(service.CompositeSourceBinding().isEmpty()); // Failed BEFORE any service-owned actor exists.
    } else {
        ASSERT_EQ(service.State(),NativeTrainingState::CapturingReferences)<<service.Reason();ASSERT_EQ(service.SessionAttempt(),f.serviceAttemptAtConstruction+1);
        ASSERT_EQ(service.Plan().protocol.schemaVersion,kind==ManualTakeoverKind::ScalarThree?3u:4u);
        ServiceTicks(f);ASSERT_EQ(service.State(),NativeTrainingState::Finished);ASSERT_GT(f.Time(),beforeTime);
        ASSERT_EQ(service.Outcome(),TrainingStatus::BudgetExhausted)<<service.Reason();
        EXPECT_FALSE(service.Search() && service.Search()->AppliedEdits());
        if(kind==ManualTakeoverKind::ScalarThree) {
            ASSERT_GT(foreignPrepared,0u);ASSERT_GT(foreignSamples,0u);ASSERT_FALSE(service.ObservedPackets().empty());
            if(scalarWriter)SavePortableObject((name+"/foreign-scalar3").c_str(),"artifacts.json",{{"primary_files",scalarWriter->FinalizeWithPrefix("foreign_scalar3_trial_")}});
        } else {
            ASSERT_GT(service.CompositeNativeProbes(),0u);
            SaveCompositeArchive(EncodeNativeCompositeTrainingArchive(service),(name+"/foreign-fixed4").c_str());
        }
    }
    ASSERT_TRUE(life.IsCurrent());ASSERT_TRUE(f.owner->IsNeedToTrain.GetData());ASSERT_EQ(f.Revision(),beforeRevision);
    ASSERT_EQ(f.owner->OwnedNativeCapacitanceState(),beforeC0);
    ASSERT_EQ(f.owner->template GetComponentL<NPulseNeuron>("Neuron",true).Get(),neuron.Get());
    ASSERT_EQ(f.owner->template GetComponentL<NDatasetMatrix>("DatasetMatrix",true).Get(),dataset.Get());
    ASSERT_EQ(f.owner->template GetComponentL<NPulseGeneratorTransit>("DatasetMatrix.Generator1",true).Get(),source.Get());
    const auto afterSource=NmsdkTools::IdentifyModel(dataset.Get());ASSERT_TRUE(afterSource["valid"].toBool());ASSERT_EQ(afterSource["model"],beforeSource["model"]);
    const auto replay=DecodeNativeCompositeTrainingArchive(historical.document);ASSERT_EQ(replay.Records().back().semanticProofId,pending.SemanticProofId());
    ASSERT_LT(f.Time()-record.startModel,record.maximumGroupModelSeconds);ASSERT_LT(Wall()-record.startWall,record.maximumGroupWallSeconds);
    ASSERT_LT(f.Time()-earliestAttemptModel,record.attemptLimits.maximumModelSeconds);ASSERT_LT(Wall()-earliestAttemptWall,record.attemptLimits.maximumWallSeconds);
    final.ConsumeCandidateWindow(pending,beforeRevision);
    QJsonArray rejections;for(const auto& r:final.Rejected())rejections.append(QString::fromStdString(r.reason));
    SavePortableObject(name.c_str(),"actual-authority-boundary.json",{{"kind","manual_control_lifetime_other_service_boundary"},{"schema_version",1},
        {"case",int(kind)},{"foreign_state",NativeTrainingStateName(service.State())},{"foreign_outcome",TrainingStatusName(service.Outcome())},
        {"foreign_declared_protocol",EncodeVerificationProtocol(foreign.protocol)},
        {"foreign_actual_protocol",kind==ManualTakeoverKind::FailedBegin?QJsonValue(QJsonValue::Null):QJsonValue(EncodeVerificationProtocol(service.Plan().protocol))},
        {"foreign_maximum_model_seconds",foreign.maximumModelSeconds},{"foreign_maximum_wall_seconds",foreign.maximumWallSeconds},
        {"foreign_reason",QString::fromStdString(service.Reason())},{"foreign_session_attempt",double(service.SessionAttempt())},
        {"foreign_prepared",double(foreignPrepared)},{"foreign_sampled_frames",double(foreignSamples)},
        {"actual_final_status",VerificationStatusName(final.Status())},{"actual_accepted_inputs",double(final.AcceptedInputs())},{"rejections",rejections},
        {"historical_archive_replayed",true},{"actual_need",f.owner->IsNeedToTrain.GetData()},
        {"actual_model_revision",QString::fromStdString(f.Revision())},{"native_time",f.Time()},{"group_start_model",record.startModel},
        {"group_model_limit",record.maximumGroupModelSeconds},{"actual_group_wall_elapsed",Wall()-record.startWall},{"group_wall_limit",record.maximumGroupWallSeconds}});
    SaveCompositeBoundary(f,name.c_str());EXPECT_EQ(final.Status(),VerificationStatus::InvalidObservation);EXPECT_EQ(final.AcceptedInputs(),0u);EXPECT_FALSE(final.Certificate());
    ASSERT_FALSE(final.Rejected().empty());EXPECT_EQ(final.Rejected().back().reason,"native_training_owner_control_replaced");
}
}
TEST(NativeManualControlLifetime,ClassicFailedBeginWithoutStoredCompositeRevokesClosedConsume){WindowManualOtherServiceTakeover<NNeuronTimeLearner>(ManualTakeoverKind::FailedBegin);}
TEST(NativeManualControlLifetime,BranchFailedBeginWithoutStoredCompositeRevokesClosedConsume){WindowManualOtherServiceTakeover<NNeuronTimeLearnerBranch>(ManualTakeoverKind::FailedBegin);}
TEST(NativeManualControlLifetime,ClassicActualScalar3TakeoverRevokesClosedConsume){WindowManualOtherServiceTakeover<NNeuronTimeLearner>(ManualTakeoverKind::ScalarThree);}
TEST(NativeManualControlLifetime,BranchActualScalar3TakeoverRevokesClosedConsume){WindowManualOtherServiceTakeover<NNeuronTimeLearnerBranch>(ManualTakeoverKind::ScalarThree);}
TEST(NativeManualControlLifetime,ClassicActualFixed4TakeoverRevokesClosedConsume){WindowManualOtherServiceTakeover<NNeuronTimeLearner>(ManualTakeoverKind::FixedFour);}
TEST(NativeManualControlLifetime,BranchActualFixed4TakeoverRevokesClosedConsume){WindowManualOtherServiceTakeover<NNeuronTimeLearnerBranch>(ManualTakeoverKind::FixedFour);}

namespace {
template<class Owner> void WindowManualOwnedEditAllowsFreshPreparation() {
    NativeCompositeFixture<Owner> f(2000,false,64,false,true);EnableCandidateWindow(f);const auto refs=CaptureWindowReferences(f);
    const auto family=f.attempt->OwnerFamilyBinding(),origin=f.attempt->SourceOrigin();
    VerificationConfig oldConfig{"candidate-attempt/final/1",f.Revision(),4,0,0};oldConfig.tolerances.sync=.2;
    FinalVerificationSession old(refs,*f.attempt->CandidateWindowReferences(),oldConfig);const auto request=old.NextRequest();ASSERT_TRUE(request);
    f.Run(*request,CompositeMeasurementPurpose::Final,[&](const auto& p){old.ArmCandidateWindow(p);},{},30.,3600.);
    ASSERT_TRUE(f.attempt->Measurement());const auto pending=*f.attempt->Measurement();const auto cached=f.Revision();SaveCandidateWindowGroup(f,"before-own-edit");
    auto current=f.owner->ReadNativeParameters();current[0].length=3;
    const auto changed=f.owner->ApplyNativeParameters(current);ASSERT_EQ(changed.status,NativeEditStatus::Applied)<<changed.reason;ASSERT_NE(f.Revision(),cached);
    old.ConsumeCandidateWindow(pending,cached);ASSERT_EQ(old.AcceptedInputs(),0u);ASSERT_EQ(old.Status(),VerificationStatus::InvalidObservation);
    ASSERT_FALSE(old.Rejected().empty());EXPECT_NE(old.Rejected().back().reason,"native_training_owner_control_replaced");
    EXPECT_EQ(f.attempt->OwnerFamilyBinding(),family);EXPECT_EQ(f.attempt->SourceOrigin(),origin);
    VerificationConfig freshConfig{"candidate-attempt/final/2",f.Revision(),4,0,1};freshConfig.tolerances.sync=.2;
    FinalVerificationSession fresh(refs,*f.attempt->CandidateWindowReferences(),freshConfig);std::size_t inputs=0;
    while(const auto next=fresh.NextRequest()) {
        f.Run(*next,CompositeMeasurementPurpose::Final,[&](const auto& p){fresh.ArmCandidateWindow(p);},{},30.,3600.);
        ASSERT_TRUE(f.attempt->Measurement())<<f.attempt->RejectionReason();SaveCandidateWindowGroup(f,"after-own-edit-final-"+std::to_string(++inputs));
        fresh.ConsumeCandidateWindow(*f.attempt->Measurement(),f.Revision());
    }
    ASSERT_EQ(inputs,2u);ASSERT_EQ(fresh.AcceptedInputs(),2u);ASSERT_TRUE(fresh.Certificate());
    EXPECT_TRUE(fresh.Status()==VerificationStatus::Exact || fresh.Status()==VerificationStatus::OutsideTolerance);
    EXPECT_EQ(fresh.Certificate()->ReferenceModelRevision(),refs.InitialModelRevision());EXPECT_NE(fresh.Certificate()->ModelRevision(),refs.InitialModelRevision());
    const auto name=NativeCompositeFixture<Owner>::branch?"branch-window-control-lifetime/own-edit":"classic-window-control-lifetime/own-edit";
    SavePortableObject(name,"actual-owned-edit.json",{{"kind","manual_owned_edit_control_lifetime"},{"schema_version",1},
        {"old_rejection_reason",QString::fromStdString(old.Rejected().back().reason)},{"actual_fresh_status",VerificationStatusName(fresh.Status())},
        {"actual_fresh_accepted_inputs",double(fresh.AcceptedInputs())},{"initial_model_revision",QString::fromStdString(refs.InitialModelRevision())},
        {"actual_current_model_revision",QString::fromStdString(f.Revision())},{"family_preserved",f.attempt->OwnerFamilyBinding()==family},
        {"source_origin_preserved",f.attempt->SourceOrigin()==origin}});
    SaveWindowCoreCertificate(f,"own-controlled-edit-new-preparation",*fresh.Certificate());
}

template<class Owner> void WindowManualOpenArmAfterFailedBeginIsRejected() {
    NativeCompositeFixture<Owner> f(2000,false,64,false,true);auto foreign=ActualWindowServicePlan(f,.2,false);foreign.maximumReferenceProbes=0;
    const auto refs=CaptureWindowReferences(f);VerificationConfig config{"candidate-attempt/final/1",f.Revision(),4,0,0};config.tolerances.sync=.2;
    FinalVerificationSession final(refs,*f.attempt->CandidateWindowReferences(),config);const auto first=final.NextRequest();ASSERT_TRUE(first);
    f.Run(*first,CompositeMeasurementPurpose::Final,[&](const auto& p){final.ArmCandidateWindow(p);},{},30.,3600.);
    ASSERT_TRUE(f.attempt->Measurement());final.ConsumeCandidateWindow(*f.attempt->Measurement(),f.Revision());ASSERT_EQ(final.AcceptedInputs(),1u);
    SaveCandidateWindowGroup(f,"open-arm-prior-accepted");const auto next=final.NextRequest();ASSERT_TRUE(next);
    ASSERT_EQ(first->inputIndex,NativeCompositeFixture<Owner>::branch?1u:0u);
    ASSERT_EQ(next->inputIndex,NativeCompositeFixture<Owner>::branch?0u:1u);
    const auto base=f.Revision();const auto life=f.owner->ObserveLifecycle();bool reached=false;std::string preparedRevision;
    f.Run(*next,CompositeMeasurementPurpose::Final,[&](const auto& prepared){
        reached=true;ASSERT_TRUE(f.attempt->Running());preparedRevision=f.Revision();ASSERT_FALSE(preparedRevision.empty());
        // Branch final verification keeps its native reverse order: the
        // second input is0 and its temporary solo route may differ from the
        // baseline. Failed Begin must restore that route and revoke this arm.
        if constexpr(!NativeCompositeFixture<Owner>::branch)ASSERT_EQ(preparedRevision,base);
        f.owner->BeginNativeTraining(foreign,true);ASSERT_EQ(f.owner->NativeTrainingController().State(),NativeTrainingState::Finished);
        ASSERT_EQ(f.owner->NativeTrainingController().Outcome(),TrainingStatus::InvalidModel);ASSERT_TRUE(life.IsCurrent());
        ASSERT_TRUE(f.owner->IsNeedToTrain.GetData());ASSERT_EQ(f.Revision(),base);ASSERT_TRUE(f.owner->OwnedNativeCapacitanceState().isEmpty());
        // This is still the ORIGINAL open group's actual prepared callback,
        // not Arm of a closed token (which would fail for an unrelated reason).
        final.ArmCandidateWindow(prepared);
    },{},30.,3600.);
    ASSERT_TRUE(reached);SaveCandidateWindowGroup(f,"open-arm-after-control-takeover");
    const auto name=NativeCompositeFixture<Owner>::branch?"branch-window-control-lifetime/open-arm":"classic-window-control-lifetime/open-arm";
    SavePortableObject(name,"open-arm-routing-context.json",{{"kind","native_manual_open_arm_routing_context"},{"schema_version",1},
        {"first_accepted_input_index",double(first->inputIndex)},{"open_input_index",double(next->inputIndex)},
        {"baseline_model_revision",QString::fromStdString(base)},{"prepared_model_revision",QString::fromStdString(preparedRevision)},
        {"after_failed_begin_model_revision",QString::fromStdString(f.Revision())},{"scientific_verdict",QJsonValue(QJsonValue::Null)}});
    QJsonArray reasons;for(const auto& r:final.Rejected())reasons.append(QString::fromStdString(r.reason));
    SavePortableObject(name,"actual-open-arm.json",{{"kind","native_manual_open_arm_after_failed_begin"},{"schema_version",1},
        {"actual_final_status",VerificationStatusName(final.Status())},{"accepted_inputs_before",1},{"actual_accepted_inputs_after",double(final.AcceptedInputs())},
        {"rejections",reasons},{"actual_owner_lifecycle_current",life.IsCurrent()},{"actual_model_revision",QString::fromStdString(f.Revision())}});
    SaveCompositeBoundary(f,name);EXPECT_EQ(final.Status(),VerificationStatus::InvalidObservation);EXPECT_EQ(final.AcceptedInputs(),1u);EXPECT_FALSE(final.Certificate());
    ASSERT_FALSE(final.Rejected().empty());EXPECT_EQ(final.Rejected().back().reason,"native_training_owner_control_replaced");
}

template<class Owner> void WindowManualBeforeQueueTakeoverDoesNotQueueOldTrial() {
    NativeCompositeFixture<Owner> f(2000,false,64,false,true);auto foreign=ActualWindowServicePlan(f,.2,false);foreign.maximumReferenceProbes=0;
    CaptureWindowReferences(f);const auto before=f.Revision();const auto life=f.owner->ObserveLifecycle();const auto nativeBefore=f.attempt->IssuedNativeProbes();
    const auto modelTime=f.Time(),wall=Wall();std::size_t callbacks=0;
    f.attempt->StartMeasurement(f.Request(0,"candidate-attempt","candidate-attempt/search/999"),CompositeMeasurementPurpose::Search,
        f.prototype,30.,3600.,modelTime,wall,{},[&](const auto&){
            ++callbacks;f.owner->BeginNativeTraining(foreign,true);ASSERT_EQ(f.owner->NativeTrainingController().Outcome(),TrainingStatus::InvalidModel);
        });
    // The real before-queue boundary invokes application code before touching
    // the executor. No nested Calculate and no artificial native tick occurs.
    f.attempt->BeforeTick(f.Time(),Wall());
    ASSERT_EQ(callbacks,1u);ASSERT_TRUE(life.IsCurrent());ASSERT_TRUE(f.owner->IsNeedToTrain.GetData());ASSERT_EQ(f.Revision(),before);ASSERT_EQ(f.Time(),modelTime);
    EXPECT_FALSE(f.attempt->Running());EXPECT_EQ(f.attempt->IssuedNativeProbes(),nativeBefore);EXPECT_EQ(f.owner->NativeProbeState(),NativeProbeStatus::Idle);
    EXPECT_FALSE(f.attempt->Measurement());ASSERT_TRUE(f.attempt->Group());
    EXPECT_EQ(f.attempt->Group()->reason,"native_training_owner_control_replaced");
    EXPECT_NE(f.attempt->RejectionReason().find("native_training_owner_control_replaced"),std::string::npos);
    const auto record=f.attempt->Record();EXPECT_TRUE(record.rawTrials.empty());EXPECT_EQ(record.sampledFrames,0u);SaveCandidateWindowGroup(f,"before-queue-takeover");
    const auto name=NativeCompositeFixture<Owner>::branch?"branch-window-control-lifetime/before-queue":"classic-window-control-lifetime/before-queue";
    SavePortableObject(name,"actual-before-queue.json",{{"kind","native_manual_before_queue_takeover"},{"schema_version",1},
        {"callback_count",double(callbacks)},{"old_native_probes_before",double(nativeBefore)},{"old_native_probes_after",double(f.attempt->IssuedNativeProbes())},
        {"actual_probe_state",NativeProbeStatusName(f.owner->NativeProbeState())},{"reason",QString::fromStdString(f.attempt->RejectionReason())},
        {"actual_group_reason",QString::fromStdString(f.attempt->Group()->reason)},
        {"actual_sampled_frames",double(record.sampledFrames)},{"measurement_created",bool(f.attempt->Measurement())}});
    SaveCompositeBoundary(f,name);
}
}
TEST(NativeManualControlLifetime,ClassicNewManualAfterFinishedHasFreshAuthorityWithoutRevivingOldLease){WindowManualClosedMeasurementAuthority<NNeuronTimeLearner>(true,true);}
TEST(NativeManualControlLifetime,BranchNewManualAfterFinishedHasFreshAuthorityWithoutRevivingOldLease){WindowManualClosedMeasurementAuthority<NNeuronTimeLearnerBranch>(true,true);}
TEST(NativeManualControlLifetime,ClassicOwnControlledEditAllowsFreshPreparedFinal){WindowManualOwnedEditAllowsFreshPreparation<NNeuronTimeLearner>();}
TEST(NativeManualControlLifetime,BranchOwnControlledEditAllowsFreshPreparedFinal){WindowManualOwnedEditAllowsFreshPreparation<NNeuronTimeLearnerBranch>();}
TEST(NativeManualControlLifetime,ClassicOpenArmCannotOutliveFailedBegin){WindowManualOpenArmAfterFailedBeginIsRejected<NNeuronTimeLearner>();}
TEST(NativeManualControlLifetime,BranchOpenArmCannotOutliveFailedBegin){WindowManualOpenArmAfterFailedBeginIsRejected<NNeuronTimeLearnerBranch>();}
TEST(NativeManualControlLifetime,ClassicBeforeQueueTakeoverDoesNotQueueOldRawTrial){WindowManualBeforeQueueTakeoverDoesNotQueueOldTrial<NNeuronTimeLearner>();}
TEST(NativeManualControlLifetime,BranchBeforeQueueTakeoverDoesNotQueueOldRawTrial){WindowManualBeforeQueueTakeoverDoesNotQueueOldTrial<NNeuronTimeLearnerBranch>();}

namespace {
template<class Owner> void WindowManualImportedNoActorPublicInterruptRevokes() {
    NativeCompositeFixture<Owner> f(2000,false,64,false,true);const auto cold=CompositeCold(f);ConfigurePortableCold(f);
    // A real stopped package5 with immutable source but ZERO native groups.
    // Restore installs portable proof/plan4, never an executable native actor.
    f.owner->BeginNativeTraining(MakeConfiguredNativeTrainingPlan(cold),true);
    ASSERT_EQ(f.owner->NativeTrainingController().State(),NativeTrainingState::CapturingReferences);
    f.owner->IsNeedToTrain=false;ASSERT_EQ(f.owner->NativeTrainingController().Outcome(),TrainingStatus::ExternalStop);
    ASSERT_EQ(f.owner->NativeTrainingController().CompositeNativeProbes(),0u);
    const auto package=f.owner->ExportNativeLearnedState(CompositePackageImplementation);
    ASSERT_EQ(package["schema_version"],QJsonValue(5));ASSERT_TRUE(package["certificate"].isNull());ASSERT_EQ(package["reference_complete"],QJsonValue(false));
    const auto name=NativeCompositeFixture<Owner>::branch?"branch-window-control-lifetime/no-actor-interrupt":"classic-window-control-lifetime/no-actor-interrupt";
    SavePortableBoundary(f,(std::string(name)+"/actual-stopped-source").c_str(),package);
    const auto imported=f.owner->ImportNativeLearnedState(package,CompositePackageImplementation);
    ASSERT_EQ(imported.status,NativeModelBuildStatus::Adopted)<<imported.reason;
    f.owner->Build();f.model->Init();f.model->Reset();ASSERT_TRUE(f.owner->IsReady());ASSERT_TRUE(f.owner->IsInit());
    ASSERT_EQ(f.owner->ControllerVersion.GetData(),2);const auto& service=f.owner->NativeTrainingController();
    ASSERT_EQ(service.State(),NativeTrainingState::Idle);ASSERT_EQ(service.Plan().protocol.schemaVersion,4u);
    ASSERT_EQ(service.SessionAttempt(),f.serviceAttemptAtConstruction+1);ASSERT_EQ(service.CompositeGroups(),0u);ASSERT_EQ(service.CompositeNativeProbes(),0u);ASSERT_FALSE(service.Search());
    const auto importedSource=service.CompositeSourceBinding();ASSERT_FALSE(importedSource.isEmpty());
    f.owner->IsNeedToTrain=true; // V2 edge Reset happens BEFORE the new manual observation.
    const auto earliest=f.Time(),earliestWall=Wall();EnableCandidateWindow(f);const auto refs=CaptureWindowReferences(f);
    VerificationConfig config{"candidate-attempt/final/1",f.Revision(),4,0,0};config.tolerances.sync=.2;
    FinalVerificationSession final(refs,*f.attempt->CandidateWindowReferences(),config);const auto request=final.NextRequest();ASSERT_TRUE(request);
    f.Run(*request,CompositeMeasurementPurpose::Final,[&](const auto& p){final.ArmCandidateWindow(p);},{},30.,3600.);
    ASSERT_TRUE(f.attempt->Measurement())<<f.attempt->RejectionReason();const auto pending=*f.attempt->Measurement();const auto record=f.attempt->Record();
    SaveCandidateWindowGroup(f,"before-public-empty-actor-interrupt");const auto historical=EncodeNativeCandidateWindowTrainingArchive(*f.attempt);
    SaveCompositeArchive(historical,(std::string(name)+"/old-manual-journal").c_str());
    // Queued manual trials suppress V2 autostart. The imported service still
    // holds only portable proof, not a native actor, throughout these groups.
    ASSERT_EQ(service.State(),NativeTrainingState::Idle);ASSERT_EQ(service.SessionAttempt(),f.serviceAttemptAtConstruction+1);
    ASSERT_EQ(service.CompositeGroups(),0u);ASSERT_EQ(service.CompositeNativeProbes(),0u);ASSERT_EQ(service.CompositeSourceBinding(),importedSource);
    const auto life=f.owner->ObserveLifecycle();const auto revision=f.Revision();const auto beforeTime=f.Time();
    const auto neuron=f.owner->template GetComponentL<NPulseNeuron>("Neuron",true);
    const auto dataset=f.owner->template GetComponentL<NDatasetMatrix>("DatasetMatrix",true);
    const auto source=f.owner->template GetComponentL<NPulseGeneratorTransit>("DatasetMatrix.Generator1",true);
    const auto sourceIdentity=NmsdkTools::IdentifyModel(dataset.Get());ASSERT_TRUE(sourceIdentity["valid"].toBool());
    const auto probeState=f.owner->NativeProbeState();ASSERT_TRUE(f.owner->IsNeedToTrain.GetData());ASSERT_TRUE(f.owner->OwnedNativeCapacitanceState().isEmpty());
    // Existing PUBLIC friend routing4 -> the actual public service method and
    // BindNativeTraining. No const_cast, private-access hook or UM reset.
    NativeLearnerLifecycle::InterruptComposite(*f.owner,"manual_control_no_stored_actor");
    ASSERT_TRUE(life.IsCurrent());ASSERT_TRUE(f.owner->IsNeedToTrain.GetData());ASSERT_EQ(f.Time(),beforeTime);ASSERT_EQ(f.Revision(),revision);
    ASSERT_EQ(f.owner->NativeProbeState(),probeState);ASSERT_TRUE(f.owner->OwnedNativeCapacitanceState().isEmpty());
    ASSERT_EQ(f.owner->template GetComponentL<NPulseNeuron>("Neuron",true).Get(),neuron.Get());
    ASSERT_EQ(f.owner->template GetComponentL<NDatasetMatrix>("DatasetMatrix",true).Get(),dataset.Get());
    ASSERT_EQ(f.owner->template GetComponentL<NPulseGeneratorTransit>("DatasetMatrix.Generator1",true).Get(),source.Get());
    const auto afterSourceIdentity=NmsdkTools::IdentifyModel(dataset.Get());ASSERT_TRUE(afterSourceIdentity["valid"].toBool());
    ASSERT_EQ(afterSourceIdentity["model"],sourceIdentity["model"]);
    ASSERT_EQ(service.State(),NativeTrainingState::Idle);ASSERT_EQ(service.SessionAttempt(),f.serviceAttemptAtConstruction+1);ASSERT_EQ(service.CompositeSourceBinding(),importedSource);
    ASSERT_EQ(service.CompositeGroups(),0u);ASSERT_EQ(service.CompositeNativeProbes(),0u);
    const auto replay=DecodeNativeCompositeTrainingArchive(historical.document);ASSERT_EQ(replay.Records().back().semanticProofId,pending.SemanticProofId());
    ASSERT_LT(f.Time()-record.startModel,record.maximumGroupModelSeconds);ASSERT_LT(Wall()-record.startWall,record.maximumGroupWallSeconds);
    ASSERT_LT(f.Time()-earliest,record.attemptLimits.maximumModelSeconds);ASSERT_LT(Wall()-earliestWall,record.attemptLimits.maximumWallSeconds);
    final.ConsumeCandidateWindow(pending,revision);
    QJsonArray reasons;for(const auto& r:final.Rejected())reasons.append(QString::fromStdString(r.reason));
    SavePortableObject(name,"actual-public-interrupt.json",{{"kind","low_level_manual_control_no_stored_service_actor_interrupt"},{"schema_version",1},
        {"route","actual stopped package5 import -> plan4 portable-only service -> public NativeLearnerLifecycle::InterruptComposite"},
        {"actual_final_status",VerificationStatusName(final.Status())},{"actual_accepted_inputs",double(final.AcceptedInputs())},{"rejections",reasons},
        {"owner_lifecycle_current",life.IsCurrent()},{"actual_need",f.owner->IsNeedToTrain.GetData()},
        {"actual_service_state",NativeTrainingStateName(service.State())},{"actual_service_session",double(service.SessionAttempt())},
        {"actual_service_native_probes",double(service.CompositeNativeProbes())},{"native_time_before",beforeTime},{"native_time_after",f.Time()},
        {"actual_group_wall_elapsed",Wall()-record.startWall},{"group_wall_limit",record.maximumGroupWallSeconds}});
    SaveCompositeBoundary(f,name);EXPECT_EQ(final.Status(),VerificationStatus::InvalidObservation);EXPECT_EQ(final.AcceptedInputs(),0u);EXPECT_FALSE(final.Certificate());
    ASSERT_FALSE(final.Rejected().empty());EXPECT_EQ(final.Rejected().back().reason,"native_training_owner_control_replaced");
}
}
TEST(NativeManualControlLifetime,ClassicImportedPlan4WithoutLiveActorPublicInterruptRevokesManualConsume){WindowManualImportedNoActorPublicInterruptRevokes<NNeuronTimeLearner>();}
TEST(NativeManualControlLifetime,BranchImportedPlan4WithoutLiveActorPublicInterruptRevokesManualConsume){WindowManualImportedNoActorPublicInterruptRevokes<NNeuronTimeLearnerBranch>();}

namespace {
enum class PortableWindowSource { Complete,DefaultSync,BoundC0,PartialReference,Merged,TwoSweeps,WarmAfterGrowth };
struct PortableWindowBoundary {
    NativeCompositeArchiveDocument archive;
    QJsonObject liveCertificate;
    VerificationTolerances tolerances;
    std::string revision;
    std::size_t epoch=0;
    TrainingStatus outcome=TrainingStatus::InvalidModel;
};
template<class Owner> const PortableWindowBoundary& ActualPortableWindowBoundary(PortableWindowSource kind=PortableWindowSource::Complete) {
    // Shared immutable real producer output, never a fabricated scalar packet
    // or an actor journal re-labelled as a service-completed final selection.
    static std::map<PortableWindowSource,PortableWindowBoundary> saved;
    const auto found=saved.find(kind);if(found!=saved.end())return found->second;
    const bool merged=kind==PortableWindowSource::Merged,c0=kind==PortableWindowSource::BoundC0;
    NativeCompositeFixture<Owner> f(2000,merged,64,c0,true);
    const bool outside=kind==PortableWindowSource::DefaultSync || kind==PortableWindowSource::TwoSweeps || kind==PortableWindowSource::WarmAfterGrowth;
    auto plan=ActualWindowServicePlan(f,outside?.02:.2,kind!=PortableWindowSource::WarmAfterGrowth,c0);bool stopped=false;
    if(kind==PortableWindowSource::TwoSweeps)plan.search.maximumSweeps=2;
    if(kind==PortableWindowSource::PartialReference)plan.compositeSink=[&](const auto& r){
        if(!stopped && r.purpose==CompositeMeasurementPurpose::Reference && r.logical.inputIndex==0){stopped=true;f.owner->IsNeedToTrain=false;}};
    if(kind==PortableWindowSource::WarmAfterGrowth) {
        plan.search.maximumCandidatesPerInput=2;plan.search.bounds[0].minimumLength=2;plan.search.bounds[0].maximumLength=3;
        ServiceStart(f,plan);ServiceTicks(f,[&](){const auto& s=f.owner->NativeTrainingController();
            if(!stopped && s.State()==NativeTrainingState::Searching && s.ModelEpoch()>0 && f.owner->ReadNativeParameters()[0].length==3)
            {stopped=true;f.owner->IsNeedToTrain=false;}});
        const auto& before=f.owner->NativeTrainingController();Require(stopped && before.References(),"portable_window_growth_source_not_reached");
        const auto targets=before.References()->Inputs();const auto origin=before.CompositeSourceBinding();
        const auto oldGroups=before.CompositeReferenceGroupIds();const auto oldCount=before.CompositeMeasurements().size();
        SaveWindowService(f,"portable-proof6-before-warm");f.owner->Reset();stopped=false;
        plan.compositeSink=[&](const auto& r){if(r.purpose==CompositeMeasurementPurpose::Search && r.logical.inputIndex==0 && r.consumed)
            {stopped=true;f.owner->IsNeedToTrain=false;}};
        f.owner->BeginNativeTraining(plan);ServiceTicks(f);const auto& after=f.owner->NativeTrainingController();
        Require(stopped && after.References() && after.References()->Inputs()==targets && after.CompositeSourceBinding()==origin &&
            after.CompositeReferenceGroupIds()==oldGroups && after.CompositeMeasurements().size()>oldCount &&
            f.Revision()!=after.References()->InitialModelRevision(),"portable_window_warm_original_targets_not_retained");
    } else {ServiceStart(f,plan);ServiceTicks(f);}
    const auto& service=f.owner->NativeTrainingController();PortableWindowBoundary value;
    value.archive=EncodeNativeCandidateWindowServiceArchive(service);value.tolerances=service.Configuration().tolerances;
    value.revision=f.Revision();value.epoch=service.ModelEpoch();value.outcome=service.Outcome();
    if(service.Certificate())value.liveCertificate=EncodeTrainingCertificate(*service.Certificate());
    const auto suffix=std::string("portable-proof6-")+std::to_string(int(kind));SaveWindowService(f,suffix);
    const auto decoded=DecodeNativeCompositeTrainingArchive(value.archive.document);
    if(kind==PortableWindowSource::Complete || kind==PortableWindowSource::BoundC0) {
        Require(service.Certificate() && service.Certificate()->Exact() && decoded.FinalGroups().size()==2,
            "portable_window_source_requires_actual_completed_service");
    }
    const auto proof=CandidateWindowPortableTrainingProof::Replay(decoded,value.tolerances,value.revision,value.epoch);
    const auto name=std::string(NativeCompositeFixture<Owner>::branch?"branch-native-window-service5/":"classic-native-window-service5/")+suffix;
    SavePortableObject(name.c_str(),"portable-proof.json",{{"kind","candidate_window_portable_boundary_proof"},{"schema_version",1},
        {"scope","archive2/native/geometry/proposal and accepted residual DATA; not package6 or controller execution replay"},
        {"actual_model_revision",QString::fromStdString(value.revision)},{"actual_model_epoch",double(value.epoch)},
        {"service_outcome",TrainingStatusName(value.outcome)},{"service_certificate",value.liveCertificate.isEmpty()?QJsonValue(QJsonValue::Null):QJsonValue(value.liveCertificate)},
        {"complete_original_references",bool(proof.References())},{"replayed_certificate",proof.Certificate()?QJsonValue(EncodeTrainingCertificate(*proof.Certificate())):QJsonValue(QJsonValue::Null)},
        {"completed_portable_package6",false},{"native_execution_attested_by_portable_proof",false}});
    return saved.emplace(kind,std::move(value)).first->second;
}
CandidateWindowPortableTrainingProof WindowProof(const PortableWindowBoundary& source) {
    return CandidateWindowPortableTrainingProof::Replay(DecodeNativeCompositeTrainingArchive(source.archive.document),
        source.tolerances,source.revision,source.epoch);
}
template<class Owner> void PortableWindowMatchesLive(bool c0=false) {
    const auto& source=ActualPortableWindowBoundary<Owner>(c0?PortableWindowSource::BoundC0:PortableWindowSource::Complete);
    const auto proof=WindowProof(source);ASSERT_TRUE(proof.References());ASSERT_TRUE(proof.WindowReferences());ASSERT_TRUE(proof.Certificate());
    EXPECT_EQ(proof.Certificate()->SchemaVersion(),3u);EXPECT_TRUE(proof.Certificate()->Exact());
    EXPECT_EQ(EncodeTrainingCertificate(*proof.Certificate()),source.liveCertificate);EXPECT_NO_THROW(proof.RequireCertificate(source.liveCertificate));
    EXPECT_FALSE(proof.Certificate()->Matches(source.revision,*proof.References(),source.tolerances,ModelStateKind::Recognition,source.epoch));
    const auto& p=proof.Archive().Protocol();double previousBegin=0.;bool separated=false;
    for(const auto& id:proof.Archive().FinalGroups()) {
        const auto r=std::find_if(proof.Archive().Records().begin(),proof.Archive().Records().end(),[&](const auto& r){return r.groupId==id;});
        ASSERT_NE(r,proof.Archive().Records().end());if(previousBegin!=0.)separated=std::fabs(r->group.witness.fullBefore.observation.begin-previousBegin)>source.tolerances.sync;
        previousBegin=r->group.witness.fullBefore.observation.begin;
        ASSERT_TRUE(r->windowProposal);EXPECT_EQ(r->windowProposal->protocolBinding,proof.WindowReferences()->ProtocolBinding());
        if(c0) {EXPECT_EQ(r->nativeTrialWitnessIds.size(),p.inputs.size()+2);for(const auto& [trial,witness]:r->nativeTrialWitnessIds)
            EXPECT_EQ(r->capacitanceWitnesses.at(witness).modelRevision,r->logical.baseModelRevision);}
        else EXPECT_TRUE(r->capacitanceWitnesses.empty());
    }
    EXPECT_TRUE(separated); // Different absolute clocks cannot become arrival residuals.
}
void PortableWindowTwoSweeps(int tamper) {
    const auto& source=ActualPortableWindowBoundary<NNeuronTimeLearner>(PortableWindowSource::TwoSweeps);
    auto document=source.archive.document;const auto decoded=DecodeNativeCompositeTrainingArchive(document);
    std::map<std::string,std::vector<std::string>> runs;for(const auto& r:decoded.Records())
        if(r.purpose==CompositeMeasurementPurpose::Final && r.consumed)runs[r.logical.runId].push_back(r.groupId);
    ASSERT_EQ(runs.size(),2u);for(const auto& [run,ids]:runs)ASSERT_EQ(ids.size(),2u);
    if(tamper) {
        auto ids=document["final_group_ids"].toArray();ids[0]=QString::fromStdString(runs.begin()->second[0]);
        if(tamper==2)ids[1]=QString::fromStdString(runs.begin()->second[1]);document["final_group_ids"]=ids;RebindArchive(document);
        EXPECT_THROW(CandidateWindowPortableTrainingProof::Replay(DecodeNativeCompositeTrainingArchive(document),source.tolerances,source.revision,source.epoch),std::invalid_argument);
    } else {
        const auto proof=WindowProof(source);ASSERT_TRUE(proof.Certificate());EXPECT_FALSE(proof.Certificate()->Exact());
        EXPECT_EQ(proof.Certificate()->CandidateWindowFinalRunId(),runs.rbegin()->first);
    }
}
}
TEST(NativeCandidateWindowPortableMath,ClassicActualServiceCertificateMatchesExactly){PortableWindowMatchesLive<NNeuronTimeLearner>();}
TEST(NativeCandidateWindowPortableMath,BranchActualServiceCertificateMatchesExactly){PortableWindowMatchesLive<NNeuronTimeLearnerBranch>();}
TEST(NativeCandidateWindowPortableMath,ActualBoundC0KeepsOriginalBaseWitness){PortableWindowMatchesLive<NNeuronTimeLearnerBranch>(true);}
TEST(NativeCandidateWindowPortableMath,DefaultSyncCannotBecomeExact) {
    const auto& source=ActualPortableWindowBoundary<NNeuronTimeLearner>(PortableWindowSource::DefaultSync);const auto proof=WindowProof(source);
    ASSERT_TRUE(proof.Certificate());EXPECT_FALSE(proof.Certificate()->Exact());EXPECT_TRUE(source.liveCertificate.isEmpty());
    EXPECT_EQ(source.outcome,TrainingStatus::BudgetExhausted);EXPECT_DOUBLE_EQ(proof.Certificate()->Tolerances().sync,.02);
    EXPECT_GT(std::max(std::fabs(proof.Certificate()->Residuals()[0].timingResidualLow),std::fabs(proof.Certificate()->Residuals()[0].timingResidualHigh)),.02);
}
TEST(NativeCandidateWindowPortableMath,WrongCurrentModelOrEpochRejected) {
    const auto& s=ActualPortableWindowBoundary<NNeuronTimeLearner>();const auto decoded=DecodeNativeCompositeTrainingArchive(s.archive.document);
    EXPECT_THROW(CandidateWindowPortableTrainingProof::Replay(decoded,s.tolerances,"another-model",s.epoch),std::invalid_argument);
    EXPECT_THROW(CandidateWindowPortableTrainingProof::Replay(decoded,s.tolerances,s.revision,s.epoch+1),std::invalid_argument);
}
TEST(NativeCandidateWindowPortableMath,NegativeAndNonfiniteTolerancesRejected) {
    const auto& s=ActualPortableWindowBoundary<NNeuronTimeLearner>();const auto decoded=DecodeNativeCompositeTrainingArchive(s.archive.document);
    EXPECT_THROW(CandidateWindowPortableTrainingProof::Replay(decoded,{-1.,0.,.02},s.revision,s.epoch),std::invalid_argument);
    EXPECT_THROW(CandidateWindowPortableTrainingProof::Replay(decoded,{1e-5,0.,std::numeric_limits<double>::quiet_NaN()},s.revision,s.epoch),std::invalid_argument);
}
TEST(NativeCandidateWindowPortableMath,RehashedCertificateCannotReplaceActualWindowIdentities) {
    const auto& s=ActualPortableWindowBoundary<NNeuronTimeLearner>();const auto proof=WindowProof(s);
    for(const auto& key:{"final_window_recipe_ids","final_measurement_instance_ids","final_semantic_proof_ids"}) {
        auto claim=s.liveCertificate;auto ids=claim[key].toArray();ASSERT_FALSE(ids.isEmpty());ids[0]="different-proof";claim[key]=ids;
        claim.remove("semantic_certificate_id");claim["semantic_certificate_id"]=NmsdkTools::CanonicalModelDataSha256(claim);
        EXPECT_THROW(proof.RequireCertificate(claim),std::invalid_argument);
    }
}
TEST(NativeCandidateWindowPortableMath,LatestActualSweepReplaysOutsideTolerance){PortableWindowTwoSweeps(0);}
TEST(NativeCandidateWindowPortableMath,MixedActualSweepsRejected){PortableWindowTwoSweeps(1);}
TEST(NativeCandidateWindowPortableMath,WholeOlderActualSweepRejected){PortableWindowTwoSweeps(2);}
TEST(NativeCandidateWindowPortableMath,PartialReferenceHasNoClosedTargetsOrCertificate) {
    const auto& s=ActualPortableWindowBoundary<NNeuronTimeLearner>(PortableWindowSource::PartialReference);const auto proof=WindowProof(s);
    EXPECT_FALSE(proof.References());EXPECT_FALSE(proof.WindowReferences());EXPECT_FALSE(proof.Certificate());
    ASSERT_EQ(proof.Archive().Records().size(),1u);EXPECT_FALSE(proof.Archive().Records()[0].consumed);
    EXPECT_THROW(proof.RequireCertificate(ActualPortableWindowBoundary<NNeuronTimeLearner>().liveCertificate),std::invalid_argument);
}
TEST(NativeCandidateWindowPortableMath,MergedReferenceRemainsDiagnostic) {
    const auto& s=ActualPortableWindowBoundary<NNeuronTimeLearnerBranch>(PortableWindowSource::Merged);const auto proof=WindowProof(s);
    EXPECT_FALSE(proof.References());EXPECT_FALSE(proof.Certificate());EXPECT_EQ(s.outcome,TrainingStatus::InvalidObservation);
}
TEST(NativeCandidateWindowPortableMath,WarmGrowthRetainsOriginalTargetsWithoutBorrowingOldFinals) {
    const auto& s=ActualPortableWindowBoundary<NNeuronTimeLearner>(PortableWindowSource::WarmAfterGrowth);const auto proof=WindowProof(s);
    ASSERT_TRUE(proof.References());ASSERT_TRUE(proof.WindowReferences());EXPECT_FALSE(proof.Certificate());
    EXPECT_NE(s.revision,proof.References()->InitialModelRevision());EXPECT_EQ(s.outcome,TrainingStatus::ExternalStop);
    for(const auto& id:proof.Archive().ReferenceGroups()) {const auto& records=proof.Archive().Records();
        const auto found=std::find_if(records.begin(),records.end(),[&](const auto& r){return r.groupId==id;});ASSERT_NE(found,records.end());
        EXPECT_NE(found->attemptId,proof.Archive().CurrentAttemptId());}
}
TEST(NativeCandidateWindowPortableMath,MissingExternalPrimaryCannotFallBackToEmbeddedBytes) {
    const auto& s=ActualPortableWindowBoundary<NNeuronTimeLearner>();
    EXPECT_THROW(CandidateWindowPortableTrainingProof::Replay(DecodeNativeCompositeTrainingArchive(s.archive.document,[](const QString&){return QByteArray{};}),s.tolerances,s.revision,s.epoch),std::invalid_argument);
}
TEST(NativeCandidateWindowPortableMath,FixedProtocol4CannotEnterPortableProtocol5Proof) {
    const auto& s=ActualServiceArchive<NNeuronTimeLearner>();
    EXPECT_THROW(CandidateWindowPortableTrainingProof::Replay(DecodeNativeCompositeTrainingArchive(s.document),{1e-5,0.,.02},"model",0),std::invalid_argument);
}
TEST(NativeCandidateWindowPortableMath,IncompleteSelectedFinalSetHasNoCertificate) {
    const auto& s=ActualPortableWindowBoundary<NNeuronTimeLearner>();auto document=s.archive.document;
    auto finals=document["final_group_ids"].toArray();ASSERT_EQ(finals.size(),2);finals.removeLast();document["final_group_ids"]=finals;RebindArchive(document);
    const auto proof=CandidateWindowPortableTrainingProof::Replay(DecodeNativeCompositeTrainingArchive(document),s.tolerances,s.revision,s.epoch);
    ASSERT_TRUE(proof.References());EXPECT_FALSE(proof.Certificate());EXPECT_THROW(proof.RequireCertificate(s.liveCertificate),std::invalid_argument);
}
TEST(NativeCandidateWindowPortableMath,RehashedForeignReferenceProofCannotJoinActualFinal) {
    const auto& s=ActualPortableWindowBoundary<NNeuronTimeLearner>();const auto decoded=DecodeNativeCompositeTrainingArchive(s.archive.document);
    const auto id=decoded.FinalGroups().front();const auto found=std::find_if(decoded.Records().begin(),decoded.Records().end(),[&](const auto& r){return r.groupId==id;});
    ASSERT_NE(found,decoded.Records().end());auto record=*found;ASSERT_TRUE(record.windowProposal);auto& proposal=*record.windowProposal;
    // Use an actual well-formed proof belonging to another input. An arbitrary
    // label would fail wire syntax before the reference ownership check.
    const auto foreign=std::find_if(decoded.Records().begin(),decoded.Records().end(),[&](const auto& r){
        return r.purpose==CompositeMeasurementPurpose::Reference && r.logical.inputIndex!=record.logical.inputIndex &&
            !r.semanticProofId.empty();});
    ASSERT_NE(foreign,decoded.Records().end());ASSERT_NE(foreign->semanticProofId,proposal.referenceProofId);
    proposal.referenceProofId=foreign->semanticProofId;
    proposal.windowRecipeId=NmsdkTools::CanonicalModelDataSha256(CandidateWindowRecipeContent(proposal)).toStdString();
    proposal.measurementInstanceId=NmsdkTools::CanonicalModelDataSha256(CandidateWindowInstanceContent(proposal)).toStdString();
    ASSERT_NO_THROW(DecodeCandidateWindowProposalData(EncodeCandidateWindowProposalData(proposal)));
    record.semanticProofId=CandidateWindowTrainingSemanticProofId(decoded.Protocol(),record);auto document=s.archive.document;
    MutateWindowRecord(document,std::size_t(found-decoded.Records().begin()),[&](auto& wire){
        wire["window_proposal"]=EncodeCandidateWindowProposalData(proposal);auto measurement=wire["measurement"].toObject();
        measurement["semantic_proof_id"]=QString::fromStdString(record.semanticProofId);wire["measurement"]=measurement;});RebindArchive(document);
    EXPECT_EQ(document["primary_blobs"],s.archive.document["primary_blobs"]);
    try {
        (void)CandidateWindowPortableTrainingProof::Replay(DecodeNativeCompositeTrainingArchive(document),s.tolerances,s.revision,s.epoch);
        FAIL()<<"foreign input reference must not join the actual final measurement";
    } catch(const std::invalid_argument& error) {
        EXPECT_STREQ(error.what(),"candidate_window_proposal_replay_mismatch");
    }
}

namespace {
constexpr const char* CandidateWindowPackageImplementation="native-candidate-window-package6-fixture-v1";
enum class WindowPackageSource { Complete,AsymmetricC0,GrownStopped,RawPartial,ReferencePrefix,DefaultSync,StopAfterFinal };

// Bounded diagnostics only: no graph capture, hashing, Reset or Calculate.
// Each phase has one atomic file; the training heartbeat replaces one file.
void WindowPackagePhase(const char* phase,WindowPackageSource kind,
    const NativeTrainingService* service=nullptr,std::optional<double> modelTime=std::nullopt,
    const QJsonObject& details={}) {
    const auto output=std::getenv("TIMELEARNER_COMPOSITE_OUTPUT");if(!output)return;
    const auto* test=::testing::UnitTest::GetInstance()->current_test_info();Require(test,"package_phase_test_context");
    const auto directory=QString::fromLocal8Bit(output)+"/package6-phases/"+
        QString::fromLatin1(test->test_suite_name())+"."+QString::fromLatin1(test->name())+"/source-"+QString::number(int(kind));
    Require(QDir().mkpath(directory),"package_phase_directory");
    QJsonObject document{{"kind","native_package6_phase"},{"schema_version",1},{"phase",QString::fromLatin1(phase)},
        {"source_variant",int(kind)},{"wall_steady_seconds",Wall()},
        {"model_time",modelTime && std::isfinite(*modelTime)?QJsonValue(*modelTime):QJsonValue(QJsonValue::Null)},
        {"details",details},{"process_self_peak_rss_bytes",QJsonValue(QJsonValue::Null)},
        {"scientific_verdict",QJsonValue(QJsonValue::Null)}};
#if defined(__linux__)
    rusage usage{};if(getrusage(RUSAGE_SELF,&usage)==0)document["process_self_peak_rss_bytes"]=double(usage.ru_maxrss)*1024.;
#endif
    if(service)document["training"]=QJsonObject{{"state_code",int(service->State())},
        {"outcome_code",int(service->Outcome())},{"certificate_present",bool(service->Certificate())},
        {"groups",QString::number(qulonglong(service->CompositeGroups()))},
        {"native_probes",QString::number(qulonglong(service->CompositeNativeProbes()))},
        {"sampled_frames",QString::number(qulonglong(service->CompositeSampledFrames()))}};
    QSaveFile file(directory+"/"+QString::fromLatin1(phase)+".json");Require(file.open(QIODevice::WriteOnly),"package_phase_open");
    const auto bytes=QJsonDocument(document).toJson();Require(file.write(bytes)==bytes.size() && file.commit(),"package_phase_commit");
}
template<class Owner> std::map<WindowPackageSource,QJsonObject>& WindowPackageSummaries() {
    static std::map<WindowPackageSource,QJsonObject> values;return values;
}
template<class Owner> void ConfigureWindowPackageCold(NativeCompositeFixture<Owner>& f,WindowPackageSource kind) {
    auto c=ActualCold7Declaration(f);const bool c0=kind==WindowPackageSource::AsymmetricC0;
    c.search.tolerances.sync=kind==WindowPackageSource::GrownStopped || kind==WindowPackageSource::DefaultSync?.02:.2;
    if(kind==WindowPackageSource::GrownStopped){c.search.maximumCandidatesPerInput=2;c.search.bounds[0].maximumLength=3;}
    if(c0) {
        // Uniform values belong to storage images, not live child overlays.
        // Different excitation/inhibition capacities exercise actual asymmetric
        // child physics and immutable per-role C0 without changing input banks.
        StorageProfileSpec profile;const auto* test=::testing::UnitTest::GetInstance()->current_test_info();
        profile.name=std::string(test->test_suite_name())+"_"+test->name()+"_Package6Asymmetric";
        profile.neuronBaseClass="NSPNeuronGen";profile.frequencyHz=2000;profile.initialThreshold=1.;
        profile.body.inhChannel.capacity=2e-9;profile.body.inhChannel.resistance=9e7;profile.body.inhChannel.restingResistance=9e7;
        c.model.neuronClass=RegisterStorageProfile(f.storage,f.environment,profile).neuronClass;
        c.recordCapacitanceHistory=true;c.capacitanceMaximumRelativeChange=.2;
    }
    f.attempt.reset();f.owner->Default();f.owner->SetGlobalTimeStep(2000);f.owner->EnablePostTrainTuning=false;
    f.owner->AutoCalibrateFixedLTZThreshold=false;f.owner->IsNeedToTrain=false;f.owner->CalculateMode=1;
    f.owner->ControllerConfiguration=QJsonDocument(EncodeConfiguredNativeTraining(c)).toJson(QJsonDocument::Compact).toStdString();
    f.owner->ControllerVersion=2;Require(f.owner->ControllerVersion.GetData()==2,"window_package_controller_readback");
    f.owner->Build();f.model->Init();f.model->Reset();f.modelSpec=c.model;
    Require(f.owner->IsReady() && f.owner->IsInit() && f.owner->ConfiguredModelInitialized.GetData(),"window_package_cold_not_constructed");
}
template<class Owner> void SaveWindowPackage(NativeCompositeFixture<Owner>& f,const std::string& stage,const QJsonObject& package) {
    const auto name=std::string(NativeCompositeFixture<Owner>::branch?"package6-branch/":"package6-classic/")+stage;
    auto archive=EncodeNativeCandidateWindowServiceArchive(f.owner->NativeTrainingController());
    const auto packageArchive=package["measurement_archive"].toObject();
    // Both original document digests and every exact plaintext CSV hash are
    // mandatory. Package compression changes transport, not records or CSV.
    Require(NmsdkTests::CompositePrimaryComparisonView(archive.document)==
        NmsdkTests::CompositePrimaryComparisonView(packageArchive),"window_package_primary_not_exact_export");
    archive.document=packageArchive;SaveCompositeArchive(archive,name.c_str());
    const auto source=archive.document["source_binding"].toObject();
    SavePortableObject(name.c_str(),package["kind"]==QJsonValue("timelearner_stopped_state")?"train_stopped_state.json":"train_learned_state.json",package);
    SavePortableObject(name.c_str(),package["kind"]==QJsonValue("timelearner_stopped_state")?"train_stopped_summary.json":"train_learned_summary.json",
        EncodeNativeTrainingState(f.owner->NativeTrainingController(),f.Revision(),f.owner->ReadNativeParameters()));
    SavePortableObject(name.c_str(),"initial-configuration.json",package["configuration"].toObject());
    SavePortableObject(name.c_str(),"runtime-plan.json",package["runtime_plan"].toObject());
    SavePortableObject(name.c_str(),"source-model.json",source["initial_native_snapshot"].toObject());
    SavePortableObject(name.c_str(),"after-model.json",package["neuron"].toObject()["graph"].toObject());
    SavePortableObject(name.c_str(),"actual-dataset.json",package["dataset"].toObject());
    SavePortableObject(name.c_str(),"package-scope.json",{{"kind","native_package6_roundtrip_scope"},{"schema_version",1},
        {"native_package6_exported",true},{"runtime_plan2_exported",true},{"state_summary7_exported",true},
        {"Console_execution4_exported",false},{"Python_package6_audited",false},{"scientific_acceptance",false}});
}
std::string LivePackageComponentXml(const UEPtr<UNet>& component) {
    Require(bool(component),"package_export_live_component_missing");USerStorageXML xml;std::string bytes;
    Require(xml.Create("PackageExportLiveGuard") && component->SaveComponent(&xml,true,ptPubParameter|ptPubState|pgSystem),
        "package_export_live_component_save");
    xml.SelectRoot();Require(xml.Save(bytes),"package_export_live_component_xml");return bytes;
}
template<class Owner> const QJsonObject& ActualWindowPackage(WindowPackageSource kind=WindowPackageSource::Complete) {
    static std::map<WindowPackageSource,QJsonObject> packages;const auto found=packages.find(kind);
    if(found!=packages.end()){WindowPackagePhase("source-cache-hit",kind);return found->second;}
    WindowPackagePhase("source-fixture-begin",kind);
    NativeCompositeFixture<Owner> f(2000,false,64,false,true);WindowPackagePhase("source-fixture-created",kind);
    ConfigureWindowPackageCold(f,kind);WindowPackagePhase("source-configured",kind,&f.owner->NativeTrainingController(),f.Time());
    bool stopped=false;std::size_t samples=0;ConfiguredNativeEvidenceSinks sinks;
    if(kind==WindowPackageSource::RawPartial)sinks.onSample=[&](const auto&){++samples;};
    if(kind==WindowPackageSource::ReferencePrefix || kind==WindowPackageSource::StopAfterFinal)sinks.onComposite=[&](const auto& r){
        const bool prefix=kind==WindowPackageSource::ReferencePrefix && r.purpose==CompositeMeasurementPurpose::Reference && r.logical.inputIndex==0;
        const bool final=kind==WindowPackageSource::StopAfterFinal && r.purpose==CompositeMeasurementPurpose::Final && r.consumed &&
            r.logical.inputIndex==(NativeCompositeFixture<Owner>::branch?0u:1u);
        if(!stopped && (prefix || final)){stopped=true;f.owner->IsNeedToTrain=false;}};
    f.owner->SetConfiguredNativeEvidenceSinks(sinks);f.owner->IsNeedToTrain=true;
    WindowPackagePhase("training-loop-begin",kind,&f.owner->NativeTrainingController(),f.Time());double nextHeartbeat=Wall()+10.;
    ServiceTicks(f,[&](){if(!stopped && ((kind==WindowPackageSource::RawPartial && samples>0) ||
        (kind==WindowPackageSource::GrownStopped && f.owner->NativeTrainingController().ModelEpoch()>0 && f.owner->ReadNativeParameters()[0].length==3)))
        {stopped=true;f.owner->IsNeedToTrain=false;}
        const auto now=Wall();if(now>=nextHeartbeat){WindowPackagePhase("training-loop-latest",kind,&f.owner->NativeTrainingController(),f.Time());nextHeartbeat=now+10.;}});
    f.owner->SetConfiguredNativeEvidenceSinks({});const auto& service=f.owner->NativeTrainingController();
    WindowPackagePhase("training-loop-returned",kind,&service,f.Time());
    const bool completed=kind==WindowPackageSource::Complete || kind==WindowPackageSource::AsymmetricC0;
    Require(service.State()==NativeTrainingState::Finished,"window_package_not_closed");
    if(completed)Require(service.Certificate() && service.Outcome()==TrainingStatus::Exact,"window_package_source_not_completed");
    else {Require(!service.Certificate(),"window_package_stopped_source_has_certificate");
        if(kind!=WindowPackageSource::DefaultSync)Require(stopped,"window_package_stop_control_not_reached");}
    const auto liveNeuron=f.owner->template GetComponentL<UNet>("Neuron",true);
    const auto liveDataset=f.owner->template GetComponentL<UNet>("DatasetMatrix",true);
    WindowPackagePhase("source-live-xml-begin",kind,&service,f.Time());
    const auto neuronBefore=LivePackageComponentXml(liveNeuron),datasetBefore=LivePackageComponentXml(liveDataset);
    WindowPackagePhase("source-export-begin",kind,&service,f.Time());
    const auto package=f.owner->ExportNativeLearnedState(CandidateWindowPackageImplementation);
    WindowPackagePhase("source-export-returned",kind,&service,f.Time());
    EXPECT_EQ(LivePackageComponentXml(liveNeuron),neuronBefore)<<"export must reset its private copy, not live neuron dynamics";
    EXPECT_EQ(LivePackageComponentXml(liveDataset),datasetBefore)<<"export must not reset the live stimulus clock or generator";
    Require(package["schema_version"]==QJsonValue(6),"window_package_public_dispatch_not_schema6");
    WindowPackageSummaries<Owner>().emplace(kind,EncodeNativeTrainingState(service,f.Revision(),f.owner->ReadNativeParameters()));
    WindowPackagePhase("source-save-begin",kind,&service,f.Time());
    SaveWindowPackage(f,"source-"+std::to_string(int(kind)),package);
    WindowPackagePhase("source-saved",kind,&service,f.Time());return packages.emplace(kind,package).first->second;
}
// Preserve raw field differences as diagnostics. The physical transport contract
// compares image parameters/structure/bindings, not transient image buffers;
// every non-image package field and the full live graph remain exact.
void WindowPackageDifferences(const QJsonValue& expected,const QJsonValue& actual,
    const QString& path,QJsonArray& differences,bool& truncated,unsigned depth=0) {
    if(expected==actual)return;
    if(differences.size()>=32){truncated=true;return;}
    if(depth<16 && expected.isObject() && actual.isObject()) {
        const auto left=expected.toObject(),right=actual.toObject();std::set<QString> keys;
        for(const auto& key:left.keys())keys.insert(key);for(const auto& key:right.keys())keys.insert(key);
        for(const auto& key:keys) {
            auto escaped=key;escaped.replace("~","~0");escaped.replace("/","~1");
            WindowPackageDifferences(left.value(key),right.value(key),path+"/"+escaped,differences,truncated,depth+1);
            if(truncated)return;
        }
        return;
    }
    if(depth<16 && expected.isArray() && actual.isArray()) {
        const auto left=expected.toArray(),right=actual.toArray();
        if(left.size()!=right.size())differences.append(QJsonObject{{"path",path},{"expected_count",left.size()},{"actual_count",right.size()}});
        for(int i=0;i<std::min(left.size(),right.size());++i) {
            WindowPackageDifferences(left[i],right[i],path+"/"+QString::number(i),differences,truncated,depth+1);
            if(truncated)return;
        }
        return;
    }
    auto bounded=[](const QJsonValue& value)->QJsonValue {
        if(value.isString() && value.toString().size()>256) {
            const auto text=value.toString();return QJsonObject{{"type","string"},{"characters",text.size()},
                {"prefix",text.left(128)},{"suffix",text.right(128)}};
        }
        if(value.isObject() || value.isArray())return QJsonObject{{"type",value.isObject()?"object":"array"},{"depth_limit",true}};
        if(value.isUndefined())return QJsonObject{{"type","missing"}};
        return value;
    };
    QJsonObject difference{{"path",path},{"expected",bounded(expected)},{"actual",bounded(actual)}};
    if(expected.isString() && actual.isString()) {
        const auto left=expected.toString(),right=actual.toString();int first=0;
        while(first<std::min(left.size(),right.size()) && left[first]==right[first])++first;
        const int start=std::max(0,first-160);
        difference["first_difference_character"]=first;
        difference["expected_difference_context"]=left.mid(start,480);
        difference["actual_difference_context"]=right.mid(start,480);
    }
    differences.append(difference);
}
template<class Owner> void WindowPackageRoundtrip(bool asymmetric=false,bool warm=false) {
    const auto kind=asymmetric?WindowPackageSource::AsymmetricC0:WindowPackageSource::Complete;
    const auto source=ActualWindowPackage<Owner>(kind);WindowPackagePhase("roundtrip-source-returned",kind);
    WindowPackagePhase("destination-fixture-begin",kind);
    NativeCompositeFixture<Owner> f(2000,false,64,false,true);f.attempt.reset();f.owner->IsNeedToTrain=false;
    WindowPackagePhase("destination-import-begin",kind,&f.owner->NativeTrainingController(),f.Time());
    const auto imported=f.owner->ImportNativeLearnedState(source,CandidateWindowPackageImplementation);
    WindowPackagePhase("destination-import-returned",kind,&f.owner->NativeTrainingController(),f.Time(),
        {{"status_code",int(imported.status)},{"reason",QString::fromStdString(imported.reason)}});
    ASSERT_EQ(imported.status,NativeModelBuildStatus::Adopted)<<imported.reason;
    const auto& service=f.owner->NativeTrainingController();ASSERT_TRUE(service.References());ASSERT_TRUE(service.Certificate());
    EXPECT_EQ(service.State(),NativeTrainingState::Finished);EXPECT_EQ(service.Plan().protocol.schemaVersion,5u);
    EXPECT_EQ(f.owner->NativeProbeState(),NativeProbeStatus::Idle);EXPECT_FALSE(f.owner->IsNeedToTrain.GetData());EXPECT_FALSE(service.Search());
    EXPECT_EQ(f.Revision(),source["model_revision"].toString().toStdString());
    WindowPackagePhase("destination-reexport-begin",kind,&service,f.Time());
    const auto reexport=f.owner->ExportNativeLearnedState(CandidateWindowPackageImplementation);
    WindowPackagePhase("destination-reexport-returned",kind,&service,f.Time());
    WindowPackagePhase("comparison-views-begin",kind,&service,f.Time());
    const auto expectedTransport=NmsdkTests::LearnedStateComparisonView(source);
    const auto actualTransport=NmsdkTests::LearnedStateComparisonView(reexport);
    WindowPackagePhase("comparison-views-created",kind,&service,f.Time());
    if(reexport!=source) {
        QJsonArray differences;bool truncated=false;WindowPackageDifferences(source,reexport,"",differences,truncated);
        const auto name=std::string(NativeCompositeFixture<Owner>::branch?"package6-branch/":"package6-classic/")+
            (asymmetric?"roundtrip-C0-diagnostics":"roundtrip-diagnostics");
        SavePortableObject(name.c_str(),"package-differences.json",{{"kind","native_package6_roundtrip_differences"},
            {"schema_version",2},{"differences",differences},{"truncated",truncated},
            {"raw_equal",false},{"transport_equal",actualTransport==expectedTransport},
            {"comparison_policy","model-spec-semantic-images-v1"},{"scientific_acceptance",false}});
    }
    EXPECT_EQ(actualTransport,expectedTransport);
    WindowPackagePhase("comparison-returned",kind,&service,f.Time());
    EXPECT_EQ(EncodeCandidateWindowRuntimePlan(service.Plan()),source["runtime_plan"].toObject());
    const auto summary=EncodeNativeTrainingState(service,f.Revision(),f.owner->ReadNativeParameters());EXPECT_EQ(summary.value("schema_version"),QJsonValue(7));
    EXPECT_EQ(summary.value("search_history_retained"),QJsonValue(false));EXPECT_TRUE(summary.value("search_probes").isNull());
    EXPECT_TRUE(summary.value("accepted_parameters").isNull());EXPECT_EQ(summary.value("certificate"),source.value("certificate"));
    if(asymmetric) {
        const auto exc=f.owner->template GetComponentL<NPulseChannel>("Neuron.Soma1.ExcChannel",true);
        const auto inh=f.owner->template GetComponentL<NPulseChannel>("Neuron.Soma1.InhChannel",true);ASSERT_TRUE(exc);ASSERT_TRUE(inh);
        EXPECT_DOUBLE_EQ(exc->Capacity.GetData(),1e-9);EXPECT_DOUBLE_EQ(inh->Capacity.GetData(),2e-9);EXPECT_DOUBLE_EQ(inh->Resistance.GetData(),9e7);
        ASSERT_FALSE(f.owner->OwnedNativeCapacitanceState().isEmpty());
        EXPECT_EQ(f.owner->OwnedNativeCapacitanceState()["baseline"],source["capacitance_state"].toObject()["baseline"]);
    } else EXPECT_TRUE(f.owner->OwnedNativeCapacitanceState().isEmpty());
    if(!warm)return;
    const auto originalRefs=service.References()->Inputs();const auto ids=service.CompositeReferenceGroupIds();const auto family=service.CompositeOwnerFamilyBinding();
    const auto original=service.CompositeInitialConfiguration(),binding=service.CompositeSourceBinding();const auto oldCount=service.CompositeMeasurements().size();
    const auto oldAttempt=service.SessionAttempt();auto plan=service.Plan();plan.search.runId="package6-imported-warm";
    plan.search.tolerances.sync=.25;plan.maximumWallSeconds+=60.;plan.composite->maximumTotalPrimaryBytes*=2;
    WindowPackagePhase("warm-control-begin",kind,&service,f.Time());
    f.owner->Reset();f.owner->BeginNativeTraining(plan);
    WindowPackagePhase("warm-loop-begin",kind,&service,f.Time());double warmHeartbeat=Wall()+10.;
    ServiceTicks(f,[&](){const auto now=Wall();if(now>=warmHeartbeat){
        WindowPackagePhase("warm-loop-latest",kind,&service,f.Time());warmHeartbeat=now+10.;}});
    WindowPackagePhase("warm-loop-returned",kind,&service,f.Time());ASSERT_TRUE(service.Certificate())<<service.Reason();
    EXPECT_EQ(service.References()->Inputs(),originalRefs);EXPECT_EQ(service.CompositeReferenceGroupIds(),ids);
    EXPECT_EQ(service.CompositeOwnerFamilyBinding(),family);EXPECT_EQ(service.CompositeSourceBinding(),binding);EXPECT_EQ(service.CompositeInitialConfiguration(),original);
    EXPECT_EQ(service.SessionAttempt(),oldAttempt+1);EXPECT_GT(service.CompositeMeasurements().size(),oldCount);
    EXPECT_EQ(service.Plan().search.tolerances.sync,.25);EXPECT_NE(service.Plan().maximumWallSeconds,source["runtime_plan"].toObject()["maximum_wall_seconds"].toDouble());
    WindowPackagePhase("warm-export-begin",kind,&service,f.Time());
    const auto result=f.owner->ExportNativeLearnedState(CandidateWindowPackageImplementation);
    WindowPackagePhase("warm-export-returned",kind,&service,f.Time());
    EXPECT_EQ(result["configuration"],source["configuration"]);EXPECT_NE(result["runtime_plan"],source["runtime_plan"]);
    WindowPackagePhase("warm-prepare-begin",kind,&service,f.Time());
    auto prepared=PrepareNativeLearnedState(result,f.storage,f.environment,CandidateWindowPackageImplementation);
    WindowPackagePhase("warm-prepare-returned",kind,&service,f.Time());
    EXPECT_EQ(prepared->service.References()->Inputs(),originalRefs);EXPECT_EQ(prepared->service.Plan().search.tolerances.sync,.25);
    SaveWindowPackage(f,asymmetric?"asymmetric-imported-warm":"imported-warm",result);
}
template<class Owner> void WindowPackageStopped(WindowPackageSource kind) {
    const auto source=ActualWindowPackage<Owner>(kind);ASSERT_EQ(source["kind"],QJsonValue("timelearner_stopped_state"));ASSERT_TRUE(source["certificate"].isNull());
    NativeCompositeFixture<Owner> f(2000,false,64,false,true);f.attempt.reset();f.owner->IsNeedToTrain=false;
    const auto imported=f.owner->ImportNativeLearnedState(source,CandidateWindowPackageImplementation);ASSERT_EQ(imported.status,NativeModelBuildStatus::Adopted)<<imported.reason;
    const auto& service=f.owner->NativeTrainingController();EXPECT_EQ(service.State(),NativeTrainingState::Finished);EXPECT_FALSE(service.Certificate());EXPECT_FALSE(service.Search());
    EXPECT_EQ(f.Revision(),source["model_revision"].toString().toStdString());
    EXPECT_EQ(NmsdkTests::LearnedStateComparisonView(f.owner->ExportNativeLearnedState(CandidateWindowPackageImplementation)),
        NmsdkTests::LearnedStateComparisonView(source));
    const auto proof=CandidateWindowPortableTrainingProof::Replay(DecodeNativeCompositeTrainingArchive(source["measurement_archive"].toObject()),
        service.Plan().search.tolerances,f.Revision(),service.ModelEpoch());
    if(kind==WindowPackageSource::GrownStopped){EXPECT_EQ(f.owner->ReadNativeParameters()[0].length,3);ASSERT_TRUE(service.References());
        EXPECT_NE(f.Revision(),service.References()->InitialModelRevision());EXPECT_EQ(service.References()->InitialModelRevision(),source["capture_revision"].toString().toStdString());}
    if(kind==WindowPackageSource::RawPartial || kind==WindowPackageSource::ReferencePrefix){EXPECT_FALSE(service.References());EXPECT_FALSE(proof.WindowReferences());
        ASSERT_FALSE(service.CompositeMeasurements().empty());for(const auto& r:service.CompositeMeasurements())EXPECT_FALSE(r.consumed);}
    if(kind==WindowPackageSource::DefaultSync){ASSERT_TRUE(proof.Certificate());EXPECT_FALSE(proof.Certificate()->Exact());EXPECT_DOUBLE_EQ(service.Plan().search.tolerances.sync,.02);}
    if(kind==WindowPackageSource::StopAfterFinal){ASSERT_TRUE(proof.Certificate());EXPECT_TRUE(proof.Certificate()->Exact());
        EXPECT_EQ(service.Outcome(),TrainingStatus::ExternalStop);EXPECT_TRUE(source["certificate"].isNull());}
}
enum class WindowPackageTamper { Extra,TrainedParameters,InitialParameters,ModelRevision,Epoch,Certificate,Protocol4,Archive1,Runtime1,Cold6,C0Lost,StoppedCertificate };
void RejectWindowPackageTamper(WindowPackageTamper kind) {
    auto package=ActualWindowPackage<NNeuronTimeLearner>(kind==WindowPackageTamper::C0Lost?WindowPackageSource::AsymmetricC0:
        kind==WindowPackageTamper::StoppedCertificate?WindowPackageSource::StopAfterFinal:WindowPackageSource::Complete);
    if(kind==WindowPackageTamper::Extra)package["unreleased_unknown_field"]=true;
    if(kind==WindowPackageTamper::TrainedParameters || kind==WindowPackageTamper::InitialParameters) {
        auto configuration=package["configuration"].toObject();auto model=configuration["model"].toObject();
        auto values=package["trained_inputs"].toArray();
        if(kind==WindowPackageTamper::InitialParameters)values=model["inputs"].toArray();auto first=values[0].toObject();
        first[kind==WindowPackageTamper::TrainedParameters?"length":"attachment"]=3;values[0]=first;
        if(kind==WindowPackageTamper::TrainedParameters)package["trained_inputs"]=values;
        else {model["inputs"]=values;configuration["model"]=model;package["configuration"]=configuration;}
    }
    if(kind==WindowPackageTamper::ModelRevision)package["model_revision"]="fake-initial-template";
    if(kind==WindowPackageTamper::Epoch)package["model_epoch"]=package["model_epoch"].toDouble()+1.;
    if(kind==WindowPackageTamper::Protocol4 || kind==WindowPackageTamper::Archive1 || kind==WindowPackageTamper::Runtime1 || kind==WindowPackageTamper::Cold6) {
        const auto key=kind==WindowPackageTamper::Protocol4?"protocol":kind==WindowPackageTamper::Archive1?"measurement_archive":kind==WindowPackageTamper::Runtime1?"runtime_plan":"configuration";
        auto item=package[key].toObject();item["schema_version"]=kind==WindowPackageTamper::Protocol4?4:kind==WindowPackageTamper::Cold6?6:1;package[key]=item;
    }
    if(kind==WindowPackageTamper::C0Lost)package["capacitance_state"]=QJsonValue(QJsonValue::Null);
    if(kind==WindowPackageTamper::Certificate){auto cert=package["certificate"].toObject();auto ids=cert["final_window_recipe_ids"].toArray();ids[0]="foreign-recipe";
        cert["final_window_recipe_ids"]=ids;cert.remove("semantic_certificate_id");cert["semantic_certificate_id"]=NmsdkTools::CanonicalModelDataSha256(cert);package["certificate"]=cert;}
    if(kind==WindowPackageTamper::StoppedCertificate){const auto runtime=DecodeCandidateWindowRuntimePlan(package["runtime_plan"].toObject(),DecodeVerificationProtocol(package["protocol"].toObject()));
        const auto proof=CandidateWindowPortableTrainingProof::Replay(DecodeNativeCompositeTrainingArchive(package["measurement_archive"].toObject()),runtime.search.tolerances,
            package["model_revision"].toString().toStdString(),std::size_t(package["model_epoch"].toDouble()));Require(bool(proof.Certificate()),"stopped_math_certificate_source");package["certificate"]=EncodeTrainingCertificate(*proof.Certificate());}
    RebindPortable(package);NativeCompositeFixture<NNeuronTimeLearner> f(2000,false,64,false,true);
    EXPECT_THROW(PrepareNativeLearnedState(package,f.storage,f.environment,CandidateWindowPackageImplementation),std::invalid_argument);
}
}
TEST(NativeCandidateWindowPackage,ClassicActualPhysicalRoundtrip){WindowPackageRoundtrip<NNeuronTimeLearner>();}
TEST(NativeCandidateWindowPackage,BranchActualPhysicalRoundtrip){WindowPackageRoundtrip<NNeuronTimeLearnerBranch>();}
TEST(NativeCandidateWindowPackage,AsymmetricChildPhysicsAndC0Roundtrip){WindowPackageRoundtrip<NNeuronTimeLearnerBranch>(true);}
TEST(NativeCandidateWindowPackage,ClassicImportedWarmPreservesOriginalFamilyAndAllowsCurrentRuntime){WindowPackageRoundtrip<NNeuronTimeLearner>(false,true);}
TEST(NativeCandidateWindowPackage,BranchImportedC0WarmPreservesOriginalFamilyAndAllowsCurrentRuntime){WindowPackageRoundtrip<NNeuronTimeLearnerBranch>(true,true);}
TEST(NativeCandidateWindowPackage,ClassicStoppedActualGrowthIsNotInitialTemplate){WindowPackageStopped<NNeuronTimeLearner>(WindowPackageSource::GrownStopped);}
TEST(NativeCandidateWindowPackage,BranchStoppedActualGrowthIsNotInitialTemplate){WindowPackageStopped<NNeuronTimeLearnerBranch>(WindowPackageSource::GrownStopped);}
TEST(NativeCandidateWindowPackage,ClassicRawPartialKeepsNativeDataWithoutTargets){WindowPackageStopped<NNeuronTimeLearner>(WindowPackageSource::RawPartial);}
TEST(NativeCandidateWindowPackage,BranchRawPartialKeepsNativeDataWithoutTargets){WindowPackageStopped<NNeuronTimeLearnerBranch>(WindowPackageSource::RawPartial);}
TEST(NativeCandidateWindowPackage,ReferencePrefixCannotBecomeCompleteTargets){WindowPackageStopped<NNeuronTimeLearner>(WindowPackageSource::ReferencePrefix);}
TEST(NativeCandidateWindowPackage,DefaultSyncStoppedPackageKeepsNullCertificate){WindowPackageStopped<NNeuronTimeLearner>(WindowPackageSource::DefaultSync);}
TEST(NativeCandidateWindowPackage,StopAfterCompleteExactFinalRemainsDiagnostic){WindowPackageStopped<NNeuronTimeLearner>(WindowPackageSource::StopAfterFinal);}
TEST(NativeCandidateWindowPackage,UnknownFieldRejected){RejectWindowPackageTamper(WindowPackageTamper::Extra);}
TEST(NativeCandidateWindowPackage,ChangedCurrentParametersRejected){RejectWindowPackageTamper(WindowPackageTamper::TrainedParameters);}
TEST(NativeCandidateWindowPackage,FakeInitialTemplateRejected){RejectWindowPackageTamper(WindowPackageTamper::InitialParameters);}
TEST(NativeCandidateWindowPackage,ChangedCurrentModelRejected){RejectWindowPackageTamper(WindowPackageTamper::ModelRevision);}
TEST(NativeCandidateWindowPackage,ChangedCurrentEpochRejected){RejectWindowPackageTamper(WindowPackageTamper::Epoch);}
TEST(NativeCandidateWindowPackage,RehashedForeignCertificateRecipeRejected){RejectWindowPackageTamper(WindowPackageTamper::Certificate);}
TEST(NativeCandidateWindowPackage,Protocol4CannotMasqueradeInPackage6){RejectWindowPackageTamper(WindowPackageTamper::Protocol4);}
TEST(NativeCandidateWindowPackage,Archive1CannotMasqueradeInPackage6){RejectWindowPackageTamper(WindowPackageTamper::Archive1);}
TEST(NativeCandidateWindowPackage,Runtime1CannotMasqueradeInPackage6){RejectWindowPackageTamper(WindowPackageTamper::Runtime1);}
TEST(NativeCandidateWindowPackage,Cold6CannotMasqueradeInPackage6){RejectWindowPackageTamper(WindowPackageTamper::Cold6);}
TEST(NativeCandidateWindowPackage,OwnedC0CannotBeDropped){RejectWindowPackageTamper(WindowPackageTamper::C0Lost);}
TEST(NativeCandidateWindowPackage,StoppedPackageCannotCarryExactMathematicalCertificate){RejectWindowPackageTamper(WindowPackageTamper::StoppedCertificate);}
TEST(NativeCandidateWindowPackage,ActualForeignDatasetCannotReplaceRestoredFullSource) {
    auto package=ActualWindowPackage<NNeuronTimeLearner>();NativeCompositeFixture<NNeuronTimeLearner> f(2000,false,64,false,true);
    const auto dataset=f.owner->template GetComponentL<NDatasetMatrix>("DatasetMatrix",true);ASSERT_TRUE(dataset);
    auto pattern=dataset->MatrixData.GetData();pattern(0,0)+=.001;dataset->MatrixData=pattern;
    ASSERT_FALSE(dataset->IsReady());
    // MatrixData invalidates this component's structural readiness. Apply it
    // through the dataset lifecycle before exporting a physical snapshot.
    dataset->Build();dataset->Init();
    ASSERT_TRUE(dataset->IsReady());ASSERT_TRUE(dataset->IsInit());
    ASSERT_DOUBLE_EQ(dataset->MatrixData.GetData()(0,0),pattern(0,0));
    const auto foreign=NmsdkTools::ExportDatasetSnapshot(dataset.Get());
    ASSERT_NE(foreign,package["dataset"].toObject());package["dataset"]=foreign;RebindPortable(package);
    try {
        (void)PrepareNativeLearnedState(package,f.storage,f.environment,CandidateWindowPackageImplementation);
        FAIL()<<"a changed actual dataset must not replace the captured training source";
    } catch(const std::invalid_argument& error) {
        EXPECT_STREQ(error.what(),"composite_package_source_isi_changed");
    }
}
TEST(NativeCandidateWindowPackage,ActualInitialSnapshotCannotReplaceGrownCurrentGraph) {
    auto package=ActualWindowPackage<NNeuronTimeLearner>(WindowPackageSource::GrownStopped);const auto source=package["measurement_archive"].toObject()["source_binding"].toObject();
    ASSERT_NE(package["model_revision"],source["initial_model"].toObject()["sha256"]);auto physical=package["neuron"].toObject();
    physical["graph"]=source["initial_native_snapshot"];physical.remove("sha256");physical["sha256"]=NmsdkTools::CanonicalModelDataSha256(physical);
    package["neuron"]=physical;RebindPortable(package);NativeCompositeFixture<NNeuronTimeLearner> f(2000,false,64,false,true);
    EXPECT_THROW(PrepareNativeLearnedState(package,f.storage,f.environment,CandidateWindowPackageImplementation),std::invalid_argument);
}
TEST(NativeCandidateWindowPackage,Old5AndNew6HaveNoWireAlias) {
    auto old=ActualPortablePackage<NNeuronTimeLearner>();auto current=ActualWindowPackage<NNeuronTimeLearner>();
    NativeCompositeFixture<NNeuronTimeLearner> f(2000,false,64,false,true);f.attempt.reset();old["schema_version"]=6;RebindPortable(old);
    EXPECT_THROW(PrepareNativeLearnedState(old,f.storage,f.environment,CompositePackageImplementation),std::invalid_argument);
    current["schema_version"]=5;RebindPortable(current);
    EXPECT_THROW(PrepareNativeLearnedState(current,f.storage,f.environment,CandidateWindowPackageImplementation),std::invalid_argument);
}
TEST(NativeCandidateWindowPackage,CoherentTerminalRewriteNeedsOriginalExportBinding) {
    // Archive DATA has no authoritative final service outcome. This deliberately
    // demonstrates the semantic-import limit; it must never be counted as a
    // completed producer execution or accepted classification provenance.
    const auto original=ActualWindowPackage<NNeuronTimeLearner>(WindowPackageSource::StopAfterFinal);
    ASSERT_EQ(original["kind"],QJsonValue("timelearner_stopped_state"));ASSERT_TRUE(original["certificate"].isNull());
    const auto protocol=DecodeVerificationProtocol(original["protocol"].toObject());
    const auto runtime=DecodeCandidateWindowRuntimePlan(original["runtime_plan"].toObject(),protocol);
    const auto proof=CandidateWindowPortableTrainingProof::Replay(DecodeNativeCompositeTrainingArchive(original["measurement_archive"].toObject()),
        runtime.search.tolerances,original["model_revision"].toString().toStdString(),std::size_t(original["model_epoch"].toDouble()));
    ASSERT_TRUE(proof.Certificate());ASSERT_TRUE(proof.Certificate()->Exact());auto data=original;
    data["kind"]="timelearner_completed_state";data["state_kind"]="learned_solo";data["training_outcome"]="exact";data["reason"]="exact";
    data["certificate"]=EncodeTrainingCertificate(*proof.Certificate());auto physical=data["neuron"].toObject();
    auto metadata=physical["metadata"].toObject();metadata["state_kind"]="learned_solo";auto training=metadata["training"].toObject();
    training["status"]="exact";training["certificate"]=QJsonObject{{"state_identity",data["model_revision"]},{"status","exact"}};
    for(const auto& key:{"reference_complete","capture_revision","capture_epoch","reason"})training.remove(key);
    metadata["training"]=training;physical["metadata"]=metadata;physical.remove("sha256");
    physical["sha256"]=NmsdkTools::CanonicalModelDataSha256(physical);data["neuron"]=physical;RebindPortable(data);
    EXPECT_EQ(data["measurement_archive"],original["measurement_archive"]);EXPECT_EQ(data["neuron"].toObject()["graph"],original["neuron"].toObject()["graph"]);
    EXPECT_NE(data["sha256"],original["sha256"]); // Existing execution.package_sha256 must still bind the ORIGINAL export.
    const auto oldBytes=QJsonDocument(original).toJson(),newBytes=QJsonDocument(data).toJson();
    EXPECT_NE(QCryptographicHash::hash(oldBytes,QCryptographicHash::Sha256),QCryptographicHash::hash(newBytes,QCryptographicHash::Sha256));
    NativeCompositeFixture<NNeuronTimeLearner> f(2000,false,64,false,true);
    const auto prepared=PrepareNativeLearnedState(data,f.storage,f.environment,CandidateWindowPackageImplementation);
    ASSERT_TRUE(prepared->service.Certificate());EXPECT_EQ(prepared->service.State(),NativeTrainingState::Finished);EXPECT_FALSE(prepared->service.Search());
    SavePortableObject("package6-classic/coherent-data-only-promotion","original-export.json",original);
    SavePortableObject("package6-classic/coherent-data-only-promotion","recomputed-data.json",data);
    SavePortableObject("package6-classic/coherent-data-only-promotion","scope.json",{{"native_DATA_semantics_replayed",true},
        {"original_service_completed",false},{"completed_classification_authorized",false},{"external_original_execution_binding_required",true}});
}
TEST(NativeCandidateWindowPackage,StartedZeroGroupAttemptIsDiagnosticWithRealInitialSource) {
    NativeCompositeFixture<NNeuronTimeLearner> f(2000,false,64,false,true);ConfigureWindowPackageCold(f,WindowPackageSource::Complete);
    const auto configuration=ParseConfiguredNativeTraining(f.owner->ControllerConfiguration.GetData());
    f.owner->BeginNativeTraining(MakeConfiguredNativeTrainingPlan(configuration));const auto& service=f.owner->NativeTrainingController();
    ASSERT_EQ(service.State(),NativeTrainingState::CapturingReferences);ASSERT_FALSE(service.CompositeSourceBinding().isEmpty());
    EXPECT_TRUE(service.CompositeMeasurements().empty());EXPECT_EQ(service.CompositeGroups(),0u);f.owner->IsNeedToTrain=false;
    const auto package=f.owner->ExportNativeLearnedState(CandidateWindowPackageImplementation);
    EXPECT_EQ(package["kind"],QJsonValue("timelearner_stopped_state"));EXPECT_TRUE(package["certificate"].isNull());
    const auto prepared=PrepareNativeLearnedState(package,f.storage,f.environment,CandidateWindowPackageImplementation);
    EXPECT_EQ(prepared->service.State(),NativeTrainingState::Finished);EXPECT_FALSE(prepared->service.References());EXPECT_FALSE(prepared->service.Certificate());
    EXPECT_TRUE(prepared->service.CompositeMeasurements().empty());SaveWindowPackage(f,"started-zero-group",package);
}

namespace {
template<class Owner> const QJsonObject& ActualWindowSummary(WindowPackageSource kind=WindowPackageSource::Complete) {
    (void)ActualWindowPackage<Owner>(kind);return WindowPackageSummaries<Owner>().at(kind);
}
template<class Owner> void WindowSummaryMatchesActualBoundary(WindowPackageSource kind=WindowPackageSource::Complete) {
    const auto& package=ActualWindowPackage<Owner>(kind);const auto& summary=ActualWindowSummary<Owner>(kind);
    EXPECT_EQ(summary.value("schema_version"),QJsonValue(7));EXPECT_EQ(summary.value("state"),QJsonValue("finished"));
    EXPECT_EQ(summary.value("runtime_plan"),package.value("runtime_plan"));EXPECT_EQ(summary.value("certificate"),package.value("certificate"));
    EXPECT_EQ(summary.value("actual_model_revision"),package.value("model_revision"));EXPECT_EQ(summary.value("actual_parameters"),package.value("trained_inputs"));
    EXPECT_EQ(summary.value("reference_complete"),package.value("reference_complete"));EXPECT_EQ(summary.value("model_state_kind"),package.value("state_kind"));
    EXPECT_EQ(summary.value("contains_evaluation_verdict"),QJsonValue(false));
    const auto archive=package["measurement_archive"].toObject();EXPECT_EQ(summary.value("reference_group_ids"),archive.value("reference_group_ids"));
    EXPECT_EQ(summary.value("final_group_ids"),archive.value("final_group_ids"));EXPECT_EQ(summary.value("composite_counters"),archive.value("counters"));
    const auto decoded=DecodeNativeCompositeTrainingArchive(archive);const auto candidates=summary["candidates"].toArray();
    for(const auto& value:candidates) {const auto c=value.toObject();for(const auto& pair:{std::pair{"measurement_group_id","semantic_proof_id"},std::pair{"anchor_group_id","anchor_semantic_proof_id"}}) {
        const auto id=c[pair.first].toString().toStdString();const auto found=std::find_if(decoded.Records().begin(),decoded.Records().end(),[&](const auto& r){return r.groupId==id;});
        ASSERT_NE(found,decoded.Records().end());EXPECT_TRUE(found->consumed);EXPECT_EQ(found->semanticProofId,c[pair.second].toString().toStdString());}}
    if(package["certificate"].isNull())EXPECT_EQ(summary.value("certificate_matches_actual_model"),QJsonValue(false));
    else EXPECT_EQ(summary.value("certificate_matches_actual_model"),QJsonValue(true));
}
void WindowPackageArtifactMirror(bool tamper) {
    const auto package=ActualWindowPackage<NNeuronTimeLearner>();QTemporaryDir directory;ASSERT_TRUE(directory.isValid());QJsonArray artifacts;
    const auto descriptor=NmsdkWorker::PublishNativeCompositeArchive(directory.path(),package,artifacts).toObject();
    const auto index=ParseStrictNativeJsonObject(CompositeFile(directory.path(),"composite-measurements/index.json").toStdString());
    EXPECT_EQ(index,package["measurement_archive"].toObject());EXPECT_EQ(index.value("schema_version"),QJsonValue(2));
    const auto resolver=[&](const QString& path){return CompositeFile(directory.path(),path);};
    EXPECT_NO_THROW(DecodeNativeCompositeTrainingArchive(index,resolver));
    EXPECT_EQ(descriptor.value("sha256"),QJsonValue(QString::fromLatin1(QCryptographicHash::hash(CompositeFile(directory.path(),"composite-measurements/index.json"),QCryptographicHash::Sha256).toHex())));
    if(tamper) {const auto records=index["records"].toArray();const auto path=records[0].toObject()["raw_trials"].toArray()[0].toObject()["primary_ref"].toObject()["relative_path"].toString();
        QFile file(QDir(directory.path()).filePath(path));ASSERT_TRUE(file.open(QIODevice::Append));ASSERT_EQ(file.write("0\n"),2);file.close();
        EXPECT_THROW(DecodeNativeCompositeTrainingArchive(index,resolver),std::invalid_argument);}
}
void CandidateWindowExecutionWire(bool preflight) {
    const auto configuration=DecodeConfiguredNativeTraining(ActualWindowPackage<NNeuronTimeLearner>()["configuration"].toObject());
    for(int version=1;version<=2;++version) {const QJsonObject base{{"kind",preflight?"timelearner_native_preflight_execution":"timelearner_native_training_execution"},
        {"schema_version",version},{"execution",preflight?"completed":"training_start_failed"},{"sample_id","sample0"}};
        const auto value=NmsdkWorker::WrapConfiguredNativeExecution(configuration,base,{},QJsonValue(QJsonValue::Null),"actual-initial-model",0,0,preflight);
        EXPECT_EQ(value.value("schema_version"),QJsonValue(4));EXPECT_EQ(value.value("base_schema_version"),QJsonValue(version));EXPECT_TRUE(value.value("base_schema_version").isDouble());
        const auto parsed=ParseStrictNativeJsonObject(QJsonDocument(value).toJson(QJsonDocument::Compact).toStdString());EXPECT_EQ(parsed,value);
        EXPECT_TRUE(value.value("source_origin").isNull());EXPECT_TRUE(value.value("measurement_archive").isNull());const auto counters=value["composite_counters"].toObject();
        if(preflight){EXPECT_EQ(counters["attempt"].toObject().value("logical_groups"),QJsonValue(0));EXPECT_EQ(counters["archive"].toObject().value("groups"),QJsonValue(0));}
        else {EXPECT_TRUE(counters.value("attempt").isNull());EXPECT_TRUE(counters.value("archive").isNull());}}
}
template<class Owner> void WindowSourceRecognition(bool diagnostic=false,bool mutateSource=false) {
    const auto source=ActualWindowPackage<Owner>(diagnostic?WindowPackageSource::GrownStopped:WindowPackageSource::Complete);
    NativeCompositeFixture<Owner> f(2000,false,64,false,true);f.attempt.reset();f.owner->IsNeedToTrain=false;NativeRecognitionSpec conversion;
    const auto recognition=diagnostic?ConvertNativeStoppedToDiagnosticRecognition(source,conversion,f.storage,f.environment,CandidateWindowPackageImplementation):
        ConvertNativeSoloToRecognition(source,conversion,f.storage,f.environment,CandidateWindowPackageImplementation);
    EXPECT_EQ(recognition.value("schema_version"),QJsonValue(1));EXPECT_EQ(recognition.value("source_solo"),QJsonValue(source));
    EXPECT_TRUE(recognition.value("recognition_certificate").isNull());const auto metadata=recognition["neuron"].toObject()["metadata"].toObject();
    EXPECT_EQ(metadata["recognition_verification"].toObject().value("status"),QJsonValue("unverified"));
    EXPECT_TRUE(metadata["recognition_verification"].toObject().value("certificate").isNull());
    EXPECT_EQ(metadata["training"].toObject().value("scope"),QJsonValue("source_solo"));
    const auto imported=diagnostic?f.owner->ImportNativeDiagnosticRecognitionState(recognition,CandidateWindowPackageImplementation):
        f.owner->ImportNativeRecognitionState(recognition,CandidateWindowPackageImplementation);
    ASSERT_EQ(imported.status,NativeModelBuildStatus::Adopted)<<imported.reason;
    f.owner->Build();f.model->Init();f.model->Reset();EXPECT_EQ(f.owner->ExportNativeRecognitionState(CandidateWindowPackageImplementation),recognition);
    EXPECT_FALSE(f.owner->IsNeedToTrain.GetData());EXPECT_FALSE(f.owner->NativeTrainingController().Certificate());
    EXPECT_THROW(f.owner->BeginNativeTraining(NativeTrainingPlan{}),std::logic_error);
    NativeRecognitionTrialRequest request;request.runId="native-package6-frozen-test";request.trialId="whole-target";request.sampleId="sample0";request.label="target";
    request.pattern=f.owner->InputPattern.GetData();request.patternHash=source["protocol"].toObject()["pattern_hash"].toString().toStdString();
    request.duration=.3;request.maximumSamples=1200;request.recordThresholdPotential=true;
    f.owner->QueueNativeRecognitionTrial(request);std::optional<NativeRecognitionTrialObservation> observation;std::size_t ticks=0;
    while(!observation && ++ticks<2000){f.model->Calculate();f.environment->IncreaseModelTimeByStep();observation=f.owner->TakeNativeRecognitionTrialResult();
        if(mutateSource && ticks==1){auto generator=f.owner->template GetComponentL<NPulseGeneratorTransit>("DatasetMatrix.Generator1",true);ASSERT_TRUE(generator);
            ASSERT_GT(generator->AvgInterval.GetData(),0.);
            generator->AvgInterval=std::nextafter(generator->AvgInterval.GetData(),std::numeric_limits<double>::infinity());}}
    ASSERT_TRUE(observation);
    if(mutateSource){
        EXPECT_FALSE(observation->complete);EXPECT_FALSE(observation->valid);EXPECT_EQ(observation->reason,"recognition_stimulus_control_changed");
        const auto name=std::string("typed-source-guard/")+(NativeCompositeFixture<Owner>::branch?"branch":"classic");
        SavePortableObject(name.c_str(),"one-ulp-source.json",NativeRecognitionTrialJson(*observation));return;
    }
    ASSERT_TRUE(observation->complete)<<observation->reason;ASSERT_TRUE(observation->valid)<<observation->reason;
    EXPECT_NO_THROW(ValidateNativeRecognitionObservation(request,*observation));ASSERT_FALSE(observation->samples.empty());
    EXPECT_EQ(observation->modelBefore,observation->modelAfter);EXPECT_EQ(observation->modelAfter,recognition["model_revision"].toString().toStdString());
    EXPECT_EQ(f.owner->ExportNativeRecognitionState(CandidateWindowPackageImplementation),recognition);
    double maximum=-std::numeric_limits<double>::infinity();for(const auto& sample:observation->samples)maximum=std::max(maximum,sample.thresholdPotential);
    const auto name=std::string("package6-recognition/")+(NativeCompositeFixture<Owner>::branch?"branch":"classic")+(diagnostic?"-diagnostic":"");
    SavePortableObject(name.c_str(),"source-package.json",source);SavePortableObject(name.c_str(),"recognition-model.json",recognition);
    SavePortableObject(name.c_str(),"whole-target-trial.json",NativeRecognitionTrialJson(*observation));
    SavePortableObject(name.c_str(),"scope.json",{{"global_threshold_potential",maximum},{"recorded_frames",double(observation->samples.size())},
        {"actual_spikes",double(observation->spikeTimes.size())},{"assigned_Train_window_applied",false},{"classification_success_claimed",false},{"diagnostic",diagnostic}});
    if(const auto output=std::getenv("TIMELEARNER_COMPOSITE_OUTPUT")){QJsonArray files;const auto directory=QString::fromLocal8Bit(output)+"/"+QString::fromStdString(name);
        NmsdkWorker::PublishNativeCompositeArchive(directory,source,files);SavePortableObject(name.c_str(),"source-primary-artifacts.json",{{"artifacts",files}});}
}
}
TEST(NativeCandidateWindowConsoleArtifact,ClassicSummary7MatchesActualSourceGroups){WindowSummaryMatchesActualBoundary<NNeuronTimeLearner>();}
TEST(NativeCandidateWindowConsoleArtifact,BranchSummary7MatchesActualSourceGroups){WindowSummaryMatchesActualBoundary<NNeuronTimeLearnerBranch>();}
TEST(NativeCandidateWindowConsoleArtifact,StoppedExactMathSummaryKeepsNullServiceCertificate){WindowSummaryMatchesActualBoundary<NNeuronTimeLearner>(WindowPackageSource::StopAfterFinal);}
TEST(NativeCandidateWindowConsoleArtifact,PartialSummaryDoesNotInventReferenceSet){WindowSummaryMatchesActualBoundary<NNeuronTimeLearner>(WindowPackageSource::RawPartial);}
TEST(NativeCandidateWindowConsoleArtifact,Publisher6WritesExactNativePrimaryMirror){WindowPackageArtifactMirror(false);}
TEST(NativeCandidateWindowConsoleArtifact,Publisher6ChangedExternalPrimaryRejected){WindowPackageArtifactMirror(true);}
TEST(NativeCandidateWindowConsoleArtifact,Preflight4OwnsNumericBaseAndKnownZeros){CandidateWindowExecutionWire(true);}
TEST(NativeCandidateWindowConsoleArtifact,BeforeOwnedStartFailure4KeepsUnknownAttemptCounters){CandidateWindowExecutionWire(false);}
TEST(NativeCandidateWindowConsoleArtifact,Execution4KeepsRetainedAndProcessCountersSeparate) {
    const auto package=ActualWindowPackage<NNeuronTimeLearner>();QTemporaryDir directory;ASSERT_TRUE(directory.isValid());QJsonArray files;
    const auto descriptor=NmsdkWorker::PublishNativeCompositeArchive(directory.path(),package,files);
    const auto configuration=DecodeConfiguredNativeTraining(package["configuration"].toObject());
    const QJsonObject base{{"kind","timelearner_native_training_execution"},{"schema_version",1},{"execution","completed"}};
    const auto value=NmsdkWorker::WrapConfiguredNativeExecution(configuration,base,package,descriptor,package.value("model_revision"),0,0);
    const auto counters=value["composite_counters"].toObject();EXPECT_GT(counters["archive"].toObject()["native_probes"].toDouble(),0.);
    EXPECT_EQ(counters["execution"].toObject().value("native_trials"),QJsonValue(0));EXPECT_EQ(value.value("measurement_archive"),descriptor);
    EXPECT_EQ(value.value("source_origin"),package["measurement_archive"].toObject().value("source_origin"));
    EXPECT_THROW(NmsdkWorker::WrapConfiguredNativeExecution(configuration,base,package,descriptor,"different-current-model",0,0),std::invalid_argument);
}
TEST(NativeCandidateWindowConsoleArtifact,PublisherRejectsMixedVersionBeforeWrites) {
    auto package=ActualWindowPackage<NNeuronTimeLearner>();package["schema_version"]=5;RebindPortable(package);QTemporaryDir directory;ASSERT_TRUE(directory.isValid());QJsonArray files;
    EXPECT_THROW(NmsdkWorker::PublishNativeCompositeArchive(directory.path(),package,files),std::invalid_argument);EXPECT_TRUE(files.isEmpty());EXPECT_TRUE(QDir(directory.path()).entryList(QDir::Files|QDir::Dirs|QDir::NoDotAndDotDot).isEmpty());
}
TEST(NativeCandidateWindowConsoleArtifact,Cold6ConfiguredDispatchRetainsExactExecution3) {
    const auto configuration=DecodeConfiguredNativeTraining(ActualPortablePackage<NNeuronTimeLearner>()["configuration"].toObject());
    const QJsonObject base{{"kind","timelearner_native_preflight_execution"},{"schema_version",1},{"execution","completed"}};
    EXPECT_EQ(NmsdkWorker::WrapConfiguredNativeExecution(configuration,base,{},QJsonValue(QJsonValue::Null),"initial",0,0,true),
        NmsdkWorker::WrapNativeCompositeExecution(true,base,{},QJsonValue(QJsonValue::Null),"initial",0,0,true));
}
TEST(NativeCandidateWindowSource6Recognition,ClassicFrozenWholePatternKeepsSourceExactSeparate){WindowSourceRecognition<NNeuronTimeLearner>();}
TEST(NativeCandidateWindowSource6Recognition,BranchFrozenWholePatternKeepsSourceExactSeparate){WindowSourceRecognition<NNeuronTimeLearnerBranch>();}
TEST(NativeCandidateWindowSource6Recognition,ClassicRejectsOneUlpSourceMutation){WindowSourceRecognition<NNeuronTimeLearner>(false,true);}
TEST(NativeCandidateWindowSource6Recognition,BranchRejectsOneUlpSourceMutation){WindowSourceRecognition<NNeuronTimeLearnerBranch>(false,true);}
TEST(NativeCandidateWindowSource6Recognition,StoppedSourceRemainsDiagnosticDuringWholePatternTrial){WindowSourceRecognition<NNeuronTimeLearner>(true);}

namespace {
template<class Owner> void AttachObservedRequestFlag(NativeCompositeFixture<Owner>& f) {
    f.flag=UEPtr<CompositeTrainingFlag>(new CompositeTrainingFlag);f.flag->SetStorage(f.storage);f.flag->SetEnvironment(f.environment);
    f.flag->Default();f.flag->Name="ObservedRequestFlag";f.flag->Activity=true;f.flag->SetGlobalTimeStep(f.frequency);
    UEPtr<UContainer> component=f.flag;Require(f.model->AddComponent(component)!=ForbiddenId,"observed_request_flag_attach");
    f.flag->Init();f.flag->Value=false;
    Require(f.owner->IsNeedToTrain.SetPointer(0,&f.flag->Value),"observed_request_flag_connect");
}
template<class Owner> void ObservedRequestRestart(bool connected,int mode,bool stopPartial=false) {
    NativeCompositeFixture<Owner> f(2000,false,64,false,true);ConfigureWindowPackageCold(f,WindowPackageSource::Complete);
    f.owner->CalculateMode=mode;if(connected)AttachObservedRequestFlag(f);
    const auto request=[&](bool value){if(connected)f.flag->Value=value;else f.owner->IsNeedToTrain.SetDataDirect(value);};
    const auto tick=[&](){f.model->Calculate();f.environment->IncreaseModelTimeByStep();};
    std::size_t samples=0;bool stopped=false;ConfiguredNativeEvidenceSinks sinks;
    if(stopPartial)sinks.onSample=[&](const auto&){++samples;};
    f.owner->SetConfiguredNativeEvidenceSinks(sinks);request(true);
    ServiceTicks(f,[&](){if(stopPartial && samples && !stopped){stopped=true;request(false);}});
    const auto& service=f.owner->NativeTrainingController();ASSERT_EQ(service.SessionAttempt(),f.serviceAttemptAtConstruction+1);
    ASSERT_EQ(service.Outcome(),stopPartial?TrainingStatus::ExternalStop:TrainingStatus::Exact)<<service.Reason();
    ASSERT_EQ(bool(service.Certificate()),!stopPartial);ASSERT_EQ(bool(service.References()),!stopPartial);
    const auto source=service.CompositeSourceBinding(),configuration=service.CompositeInitialConfiguration();
    const auto family=service.CompositeOwnerFamilyBinding(),capture=service.CaptureRevision(),revision=f.Revision();
    const auto epoch=service.CaptureEpoch();const auto oldGroups=service.CompositeMeasurements().size();
    const auto oldReferences=service.CompositeReferenceGroupIds();
    const auto captured=service.References();ASSERT_FALSE(service.CompositeMeasurements().empty());
    ASSERT_FALSE(service.CompositeMeasurements().front().rawTrials.empty());
    const auto firstRaw=EncodeCompositeRawPrimary(service.CompositeMeasurements().front().rawTrials.front());
    SaveWindowPackage(f,stopPartial?"request-partial":"request-cold",f.owner->ExportNativeLearnedState(CandidateWindowPackageImplementation));
    if(!stopPartial && (connected || mode==1)) {
        ASSERT_TRUE(f.owner->IsNeedToTrain.GetData());
        for(unsigned i=0;i<8;++i)tick();
        EXPECT_EQ(service.SessionAttempt(),f.serviceAttemptAtConstruction+1);EXPECT_EQ(service.State(),NativeTrainingState::Finished);
        // An unobserved connected/direct false->true between native ticks is
        // not claimed as an edge. This deliberately bypasses the local setter.
        request(false);request(true);tick();EXPECT_EQ(service.SessionAttempt(),f.serviceAttemptAtConstruction+1);
    }
    request(false);tick();ASSERT_EQ(service.State(),NativeTrainingState::Finished);
    request(true);tick();ASSERT_EQ(service.SessionAttempt(),f.serviceAttemptAtConstruction+2)<<service.Reason();
    EXPECT_EQ(service.CompositeSourceBinding(),source);EXPECT_EQ(service.CompositeInitialConfiguration(),configuration);
    EXPECT_EQ(service.CompositeOwnerFamilyBinding(),family);EXPECT_EQ(service.CaptureRevision(),capture);EXPECT_EQ(service.CaptureEpoch(),epoch);
    EXPECT_EQ(f.Revision(),revision);EXPECT_TRUE(f.owner->OwnedNativeCapacitanceState().isEmpty());
    ASSERT_GE(service.CompositeMeasurements().size(),oldGroups);
    if(!stopPartial) {
        EXPECT_EQ(service.CompositeReferenceGroupIds(),oldReferences);ASSERT_TRUE(service.References());
        EXPECT_EQ(service.References()->Inputs(),captured->Inputs());
    }
    EXPECT_EQ(EncodeCompositeRawPrimary(service.CompositeMeasurements().front().rawTrials.front()),firstRaw);
    ServiceTicks(f);ASSERT_EQ(service.Outcome(),TrainingStatus::Exact)<<service.Reason();ASSERT_TRUE(service.Certificate());
    EXPECT_EQ(service.SessionAttempt(),f.serviceAttemptAtConstruction+2);EXPECT_EQ(service.CompositeSourceBinding(),source);EXPECT_EQ(service.CompositeOwnerFamilyBinding(),family);
    EXPECT_EQ(service.CaptureRevision(),capture);EXPECT_EQ(service.CaptureEpoch(),epoch);
    EXPECT_GT(service.CompositeMeasurements().size(),oldGroups);EXPECT_TRUE(f.owner->OwnedNativeCapacitanceState().isEmpty());
    EXPECT_EQ(EncodeCompositeRawPrimary(service.CompositeMeasurements().front().rawTrials.front()),firstRaw);
    if(captured)EXPECT_EQ(service.References()->Inputs(),captured->Inputs());
    SaveWindowPackage(f,"request-warm",f.owner->ExportNativeLearnedState(CandidateWindowPackageImplementation));
    for(unsigned i=0;i<8;++i)tick();EXPECT_EQ(service.SessionAttempt(),f.serviceAttemptAtConstruction+2);
    SavePortableObject(NativeCompositeFixture<Owner>::branch?"branch-observed-request":"classic-observed-request","request-boundary.json",
        {{"kind","native_observed_request_restart"},{"schema_version",1},{"connected",connected},{"calculate_mode",mode},
         {"stopped_partial",stopPartial},{"observed_raw_samples",double(samples)},
         {"initial_attempt",double(f.serviceAttemptAtConstruction+1)},{"warm_attempt",double(f.serviceAttemptAtConstruction+2)},
         {"original_family_preserved",service.CompositeOwnerFamilyBinding()==family},{"original_source_preserved",service.CompositeSourceBinding()==source},
         {"scientific_acceptance",false}});
}
}
TEST(NativeObservedRequest,ClosedSessionRequiresObservedLowAndAvailableBoundary) {
    NativeTrainingService service;service.FailConfiguration("closed-request-test");
    EXPECT_FALSE(service.ObserveTrainingRequestAtBoundary(true,true));EXPECT_EQ(service.State(),NativeTrainingState::Finished);
    EXPECT_FALSE(service.ObserveTrainingRequestAtBoundary(false,true));
    EXPECT_FALSE(service.ObserveTrainingRequestAtBoundary(true,false));EXPECT_EQ(service.Reason(),"closed-request-test");
    EXPECT_TRUE(service.ObserveTrainingRequestAtBoundary(true,true));EXPECT_EQ(service.State(),NativeTrainingState::Idle);
    EXPECT_FALSE(service.ObserveTrainingRequestAtBoundary(true,true));
    service.FailConfiguration("second-closed-request-test");EXPECT_FALSE(service.ObserveTrainingRequestAtBoundary(true,true));
    EXPECT_FALSE(service.ObserveTrainingRequestAtBoundary(false,true));service.ResetControl();service.FailConfiguration("reset-disarms-edge");
    EXPECT_FALSE(service.ObserveTrainingRequestAtBoundary(true,true));EXPECT_EQ(service.Reason(),"reset-disarms-edge");
}
TEST(NativeObservedRequest,ClassicConnectedMode0WarmKeepsOriginalFamily){ObservedRequestRestart<NNeuronTimeLearner>(true,0);}
TEST(NativeObservedRequest,ClassicConnectedMode1WarmKeepsOriginalFamily){ObservedRequestRestart<NNeuronTimeLearner>(true,1);}
TEST(NativeObservedRequest,BranchConnectedMode0WarmKeepsOriginalFamily){ObservedRequestRestart<NNeuronTimeLearnerBranch>(true,0);}
TEST(NativeObservedRequest,BranchConnectedMode1WarmKeepsOriginalFamily){ObservedRequestRestart<NNeuronTimeLearnerBranch>(true,1);}
TEST(NativeObservedRequest,ClassicDirectMode0WarmKeepsOriginalFamily){ObservedRequestRestart<NNeuronTimeLearner>(false,0);}
TEST(NativeObservedRequest,ClassicDirectMode1WarmKeepsOriginalFamily){ObservedRequestRestart<NNeuronTimeLearner>(false,1);}
TEST(NativeObservedRequest,BranchDirectMode0WarmKeepsOriginalFamily){ObservedRequestRestart<NNeuronTimeLearnerBranch>(false,0);}
TEST(NativeObservedRequest,BranchDirectMode1WarmKeepsOriginalFamily){ObservedRequestRestart<NNeuronTimeLearnerBranch>(false,1);}
TEST(NativeObservedRequest,ClassicConnectedPartialStopKeepsCancelledRaw){ObservedRequestRestart<NNeuronTimeLearner>(true,1,true);}
TEST(NativeObservedRequest,BranchConnectedPartialStopKeepsCancelledRaw){ObservedRequestRestart<NNeuronTimeLearnerBranch>(true,1,true);}
TEST(NativeObservedRequest,ClassicDirectPartialStopKeepsCancelledRaw){ObservedRequestRestart<NNeuronTimeLearner>(false,1,true);}
TEST(NativeObservedRequest,BranchDirectPartialStopKeepsCancelledRaw){ObservedRequestRestart<NNeuronTimeLearnerBranch>(false,1,true);}

namespace {
template<class Owner> void PrepareRejectedSearch(NativeCompositeFixture<Owner>& f,bool ambiguous,bool enabled=true) {
    EnableCandidateWindow(f,"candidate-attempt",128u*1024u*1024u,[&](auto& contract) {
        if(ambiguous)for(auto& policy:contract.candidateWindowPolicy.inputs) {
            policy.delayFramesPerSegment=0;
            // Cover the delayed merged response without asking the arithmetic
            // proposal to clip an interval extending before frame zero.
            policy.baseLeftGuardFrames=0;
            policy.baseRightGuardFrames=f.frequency;
            policy.hardLastFrame=18*f.frequency/10-1;
            policy.maximumWindowFrames=18*f.frequency/10;
        }
        else {
            auto& policy=contract.candidateWindowPolicy.inputs[0];
            policy.delayFramesPerSegment=3*f.frequency/100;
            policy.baseLeftGuardFrames=policy.baseRightGuardFrames=2;
        }
    });
    if(enabled)f.attempt->EnableRejectedSearchAdmission();
    const double limit=ambiguous?10.:2.;
    (void)CaptureWindowReferences(f,false,"reference","candidate-attempt",limit);
    Require(!f.attempt->RejectedMeasurement(),"reference_capture_minted_rejection_capability");
    auto parameters=f.owner->ReadNativeParameters();parameters[0].length=ambiguous?54:3;
    const auto edited=f.owner->ApplyNativeParameters(parameters);
    Require(edited.status==NativeEditStatus::Applied,edited.reason.c_str());
    f.Run(f.Request(0,"candidate-attempt","candidate-attempt/search/1",1),
        CompositeMeasurementPurpose::Search,{},{},limit);
    Require(f.attempt->Selection() && f.attempt->Selection()->geometry &&
        f.attempt->Selection()->geometry->validity==(ambiguous?DeclaredWindowBasinValidity::Ambiguous:DeclaredWindowBasinValidity::Missing),
        f.attempt->RejectionReason().c_str());
    Require(!f.attempt->Measurement(),"rejected_search_exposed_scalar_measurement");
}
template<class Owner> void RejectedSearchCapability(bool ambiguous,bool enabled=true,unsigned hz=2000) {
    NativeCompositeFixture<Owner> f(hz,false,64,false,true,false,2,1800.,false,ambiguous?1.8:0.,ambiguous?64:8);
    ASSERT_NO_FATAL_FAILURE(PrepareRejectedSearch(f,ambiguous,enabled));
    SaveCandidateWindowGroup(f,std::string("rejected-")+::testing::UnitTest::GetInstance()->current_test_info()->name());
    if(!enabled) {
        EXPECT_FALSE(f.attempt->RejectedMeasurement());
        EXPECT_THROW(f.attempt->EnableRejectedSearchAdmission(),std::invalid_argument);
        return;
    }
    ASSERT_TRUE(f.attempt->RejectedMeasurement())<<f.attempt->RejectionReason();
    const auto proof=*f.attempt->RejectedMeasurement();
    EXPECT_NO_THROW(proof.RequireCurrent());
    EXPECT_EQ(proof.Validity(),ambiguous?DeclaredWindowBasinValidity::Ambiguous:DeclaredWindowBasinValidity::Missing);
    EXPECT_EQ(proof.Prepared().GroupId(),f.attempt->Record().groupId);
    EXPECT_EQ(proof.ContentId().size(),64u);
    EXPECT_EQ(proof.ContentId(),CandidateWindowRejectedGroupContentId(f.protocol,f.attempt->Record()));
    EXPECT_THROW(CandidateWindowTrainingSemanticProofId(f.protocol,f.attempt->Record()),std::invalid_argument);
    auto falseContext=f.attempt->Record();++falseContext.logical.epoch;
    EXPECT_THROW(CandidateWindowRejectedGroupContentId(f.protocol,falseContext),std::invalid_argument);
    auto nonfinite=f.attempt->Record();
    nonfinite.group.witness.fullBefore.observation.channels.at(0).samples.at(1).rawPotential=std::numeric_limits<double>::quiet_NaN();
    EXPECT_THROW(CandidateWindowRejectedGroupContentId(f.protocol,nonfinite),std::invalid_argument);
}
enum class RejectedProofExpiry { Cancel,Reset,NextGroup,DestroyAttempt,SameGraphRebuilt,ExternalStop };
template<class Owner> void RejectedSearchExpires(RejectedProofExpiry action) {
    NativeCompositeFixture<Owner> f(2000,false,64,false,true);
    ASSERT_NO_FATAL_FAILURE(PrepareRejectedSearch(f,false));
    ASSERT_TRUE(f.attempt->RejectedMeasurement())<<f.attempt->RejectionReason();
    const auto proof=*f.attempt->RejectedMeasurement();ASSERT_NO_THROW(proof.RequireCurrent());
    if(action==RejectedProofExpiry::Cancel)f.attempt->Cancel("explicit-cancel");
    if(action==RejectedProofExpiry::Reset)f.owner->Reset();
    if(action==RejectedProofExpiry::ExternalStop)f.owner->IsNeedToTrain=false;
    if(action==RejectedProofExpiry::DestroyAttempt)f.attempt.reset();
    if(action==RejectedProofExpiry::NextGroup) {
        f.Run(f.Request(0,"candidate-attempt","candidate-attempt/search/2",1),CompositeMeasurementPurpose::Search);
        ASSERT_TRUE(f.attempt->RejectedMeasurement());
        EXPECT_NE(f.attempt->RejectedMeasurement()->Prepared().GroupId(),proof.Prepared().GroupId());
        EXPECT_NO_THROW(f.attempt->RejectedMeasurement()->RequireCurrent());
    }
    if(action==RejectedProofExpiry::SameGraphRebuilt) {
        const auto original=f.owner->ReadNativeParameters();const auto revision=f.Revision();
        auto changed=original;changed[0].length=4;
        ASSERT_EQ(f.owner->ApplyNativeParameters(changed).status,NativeEditStatus::Applied);
        ASSERT_EQ(f.owner->ApplyNativeParameters(original).status,NativeEditStatus::Applied);
        ASSERT_EQ(f.Revision(),revision);
    }
    EXPECT_THROW(proof.RequireCurrent(),std::exception);
}
template<class Owner> void RejectedSearchPartialCannotPromote() {
    NativeCompositeFixture<Owner> f(2000,false,64,false,true);
    EnableCandidateWindow(f);f.attempt->EnableRejectedSearchAdmission();
    (void)CaptureWindowReferences(f,false);
    bool cancelled=false;
    f.Run(f.Request(0,"candidate-attempt","candidate-attempt/search/3",0),CompositeMeasurementPurpose::Search,{},[&]() {
        if(!cancelled && f.rawSamples>0){cancelled=true;f.attempt->Cancel("partial-search-cancel");}
    });
    EXPECT_TRUE(cancelled);EXPECT_FALSE(f.attempt->Measurement());EXPECT_FALSE(f.attempt->RejectedMeasurement());
    EXPECT_FALSE(f.attempt->Running());
}
template<class Owner> void RejectedReferenceCannotPromote() {
    NativeCompositeFixture<Owner> f(2000,true,64,false,true);
    EnableCandidateWindow(f);f.attempt->EnableRejectedSearchAdmission();
    f.Run(f.Request(0,"candidate-attempt/capture/1","candidate-attempt/capture/1/0"),CompositeMeasurementPurpose::Reference);
    ASSERT_TRUE(f.attempt->Selection());ASSERT_TRUE(f.attempt->Selection()->geometry);
    EXPECT_NE(f.attempt->Selection()->geometry->validity,DeclaredWindowBasinValidity::Valid);
    EXPECT_FALSE(f.attempt->Measurement());EXPECT_FALSE(f.attempt->RejectedMeasurement());
}
template<class Owner> void RejectedFinalCannotPromote() {
    NativeCompositeFixture<Owner> f(2000,false,64,false,true);
    ASSERT_NO_FATAL_FAILURE(PrepareRejectedSearch(f,false));
    ASSERT_TRUE(f.attempt->RejectedMeasurement());const auto previous=*f.attempt->RejectedMeasurement();
    const std::string run="candidate-attempt/final/1";
    f.Run(f.Request(0,run,run+"/verify/1/0",1),CompositeMeasurementPurpose::Final);
    ASSERT_TRUE(f.attempt->Selection());ASSERT_TRUE(f.attempt->Selection()->geometry);
    EXPECT_EQ(f.attempt->Selection()->geometry->validity,DeclaredWindowBasinValidity::Missing);
    EXPECT_FALSE(f.attempt->Measurement());EXPECT_FALSE(f.attempt->RejectedMeasurement());
    EXPECT_THROW(previous.RequireCurrent(),std::exception);
}
template<class Owner> void RejectedBudgetCannotPromote() {
    NativeCompositeFixture<Owner> f(2000,false,64,false,true);
    EnableCandidateWindow(f);f.attempt->EnableRejectedSearchAdmission();(void)CaptureWindowReferences(f,false);
    bool declined=false;
    try {
        f.attempt->StartMeasurement(f.Request(0,"candidate-attempt","candidate-attempt/search/1"),
            CompositeMeasurementPurpose::Search,f.prototype,1./f.frequency,300.,f.Time(),Wall());
    } catch(const CompositeTrainingBudgetExhausted&) {declined=true;}
    // A test driver deadline is separate from the group's one-native-tick
    // budget, so it can observe that budget expiring on the following tick.
    for(unsigned tick=0;tick<4 && f.attempt->Running();++tick) {
        f.attempt->BeforeTick(f.Time(),Wall());if(!f.attempt->Running())break;
        f.model->Calculate();f.attempt->AfterTick(f.Time(),Wall());f.environment->IncreaseModelTimeByStep();
    }
    // A native group's deadline can expire before the whole attempt budget.
    // Require the typed budget state; an arbitrary rejection is insufficient.
    EXPECT_TRUE(declined || f.attempt->TimeBudgetExhausted() ||
        f.attempt->Record().groupState==NativeMatchedOmissionState::BudgetExhausted)
        <<f.attempt->RejectionReason();
    EXPECT_FALSE(f.attempt->Running());EXPECT_FALSE(f.attempt->Measurement());EXPECT_FALSE(f.attempt->RejectedMeasurement());
}
}
TEST(NativeCandidateWindowRejection,ClassicCompleteMissingSearchHasClosedCapability){RejectedSearchCapability<NNeuronTimeLearner>(false);}
TEST(NativeCandidateWindowRejection,BranchCompleteMissingSearchHasClosedCapability){RejectedSearchCapability<NNeuronTimeLearnerBranch>(false);}
TEST(NativeCandidateWindowRejection,Classic20000MissingSearchHasClosedCapability){RejectedSearchCapability<NNeuronTimeLearner>(false,true,20000);}
TEST(NativeCandidateWindowRejection,Branch20000MissingSearchHasClosedCapability){RejectedSearchCapability<NNeuronTimeLearnerBranch>(false,true,20000);}
TEST(NativeCandidateWindowRejection,ClassicCompleteAmbiguousSearchHasClosedCapability){RejectedSearchCapability<NNeuronTimeLearner>(true);}
TEST(NativeCandidateWindowRejection,BranchCompleteAmbiguousSearchHasClosedCapability){RejectedSearchCapability<NNeuronTimeLearnerBranch>(true);}
TEST(NativeCandidateWindowRejection,ClassicDefaultDoesNotCreateCapability){RejectedSearchCapability<NNeuronTimeLearner>(false,false);}
TEST(NativeCandidateWindowRejection,BranchDefaultDoesNotCreateCapability){RejectedSearchCapability<NNeuronTimeLearnerBranch>(false,false);}
TEST(NativeCandidateWindowRejection,ClassicPartialSearchCannotPromote){RejectedSearchPartialCannotPromote<NNeuronTimeLearner>();}
TEST(NativeCandidateWindowRejection,BranchPartialSearchCannotPromote){RejectedSearchPartialCannotPromote<NNeuronTimeLearnerBranch>();}
TEST(NativeCandidateWindowRejection,ClassicRejectedReferenceCannotPromote){RejectedReferenceCannotPromote<NNeuronTimeLearner>();}
TEST(NativeCandidateWindowRejection,BranchRejectedReferenceCannotPromote){RejectedReferenceCannotPromote<NNeuronTimeLearnerBranch>();}
TEST(NativeCandidateWindowRejection,ClassicRejectedFinalCannotPromote){RejectedFinalCannotPromote<NNeuronTimeLearner>();}
TEST(NativeCandidateWindowRejection,BranchRejectedFinalCannotPromote){RejectedFinalCannotPromote<NNeuronTimeLearnerBranch>();}
TEST(NativeCandidateWindowRejection,ClassicExpiredGroupBudgetCannotPromote){RejectedBudgetCannotPromote<NNeuronTimeLearner>();}
TEST(NativeCandidateWindowRejection,BranchExpiredGroupBudgetCannotPromote){RejectedBudgetCannotPromote<NNeuronTimeLearnerBranch>();}
TEST(NativeCandidateWindowRejection,CapabilityExpiresAfterCancel){RejectedSearchExpires<NNeuronTimeLearner>(RejectedProofExpiry::Cancel);}
TEST(NativeCandidateWindowRejection,CapabilityExpiresAfterLearnerReset){RejectedSearchExpires<NNeuronTimeLearner>(RejectedProofExpiry::Reset);}
TEST(NativeCandidateWindowRejection,CapabilityExpiresWhenNextGroupCloses){RejectedSearchExpires<NNeuronTimeLearner>(RejectedProofExpiry::NextGroup);}
TEST(NativeCandidateWindowRejection,CapabilityExpiresAfterAttemptDestruction){RejectedSearchExpires<NNeuronTimeLearner>(RejectedProofExpiry::DestroyAttempt);}
TEST(NativeCandidateWindowRejection,CapabilityExpiresAfterSameSemanticGraphRebuild){RejectedSearchExpires<NNeuronTimeLearner>(RejectedProofExpiry::SameGraphRebuilt);}
TEST(NativeCandidateWindowRejection,CapabilityExpiresAfterExternalStop){RejectedSearchExpires<NNeuronTimeLearner>(RejectedProofExpiry::ExternalStop);}

namespace {
enum class WindowRecoveryCase { Advance, RepeatedN0, DefaultRetry, StringOnly, InvalidBudget, ProbeBudget, EditBudget, ExternalStop, WrongRevision };

template<class Owner> void WindowRecoveryCore(WindowRecoveryCase mode,bool n1=false,bool ambiguous=false,bool wide=false,bool varyResistance=false,std::size_t dimension=2) {
    constexpr bool branch=NativeCompositeFixture<Owner>::branch;
    const std::size_t active=branch?dimension-2:0;
    const double groupLimit=ambiguous || dimension>2?12.:2.;
    NativeCompositeFixture<Owner> f(2000,false,64,false,!n1,false,dimension,1800.,false,
        ambiguous || dimension>2?1.8:0.,(ambiguous || wide)?64:8);
    EnableCandidateWindow(f,"candidate-attempt",128u*1024u*1024u,[&](auto& contract) {
        if(ambiguous) {
            // Shared-cable growth may also move the freshly measured anchor.
            // Declare both windows before capture; never reuse a stale anchor.
            for(auto& policy:contract.candidateWindowPolicy.inputs) {
                policy.delayFramesPerSegment=0;policy.baseLeftGuardFrames=f.frequency/200;
                policy.baseRightGuardFrames=f.frequency;policy.hardLastFrame=18*f.frequency/10-1;
                policy.maximumWindowFrames=18*f.frequency/10;
            }
            return;
        }
        auto& policy=contract.candidateWindowPolicy.inputs[active];
        policy.delayFramesPerSegment=3*f.frequency/100;policy.baseLeftGuardFrames=policy.baseRightGuardFrames=2;
    });
    f.attempt->EnableRejectedSearchAdmission();
    const auto references=CaptureWindowReferences(f,true,"reference","candidate-attempt",groupLimit);
    if(ambiguous) {
        auto current=f.owner->ReadNativeParameters();current[active].length=54;
        ASSERT_EQ(f.owner->ApplyNativeParameters(current).status,NativeEditStatus::Applied);
    }
    const auto initial=f.owner->ReadNativeParameters();
    BoundedTrainingConfig cfg;cfg.runId="candidate-attempt";cfg.initialModelRevision=f.Revision();
    cfg.initialModelEpoch=ambiguous?1:0;cfg.maximumProbes=mode==WindowRecoveryCase::ProbeBudget?4:64;
    cfg.maximumEdits=mode==WindowRecoveryCase::EditBudget?1:8;cfg.maximumCandidatesPerInput=4;
    cfg.maximumSweeps=1;cfg.maximumInvalidObservations=mode==WindowRecoveryCase::InvalidBudget?1:2;
    cfg.normalization=n1?Normalization::TipResistance:Normalization::SynapseCount;cfg.resistanceSubdivisionDepth=0;
    cfg.n0CandidateRepeats=mode==WindowRecoveryCase::RepeatedN0?2:1;cfg.tolerances.sync=0.;
    cfg.invalidMeasurementRecovery=mode==WindowRecoveryCase::DefaultRetry?
        InvalidMeasurementRecovery::RetrySameCandidate:InvalidMeasurementRecovery::AdvanceRejectedCandidateWindow;
    for(const auto& p:initial)cfg.bounds.push_back({p.length,p.length,p.synapses,p.synapses,p.resistance,p.resistance});
    cfg.bounds[active].maximumLength=wide?64:ambiguous?55:4;
    for(std::size_t i=0;i<active;++i)cfg.bounds[i].maximumLength=64;
    if(varyResistance)cfg.bounds[active].minimumResistance=1e6;
    BoundedTrainingSession search(references,*f.attempt->CandidateWindowReferences(),cfg,initial,n1,
        f.owner->ReadNativeTrainingCapacitance());
    std::size_t logical=0,domains=0;bool recovered=false,editedAfterRecovery=false;
    std::vector<InputParameters> rejectedPoint;std::size_t probesAtFailure=0;
    std::optional<ResistanceDomainAssessment> recoveryDomain;
    while(const auto action=search.NextAction()) {
        ASSERT_LT(++logical,64u);
        if(action->kind==TrainingActionKind::ResistanceDomain) {
            const auto revision=f.Revision();
            const auto domain=f.owner->AssessNativeTrainingResistanceDomain(action->parameters,action->inputIndex,action->capacitance);
            EXPECT_EQ(f.Revision(),revision);
            if(recovered)recoveryDomain=domain;
            search.AssessedDomain(action->serial,domain,revision);++domains;continue;
        }
        if(action->kind==TrainingActionKind::Edit) {
            if(recovered) {
                if(varyResistance) {
                    ASSERT_TRUE(recoveryDomain);ASSERT_EQ(recoveryDomain->status,ResistanceDomainStatus::Available);
                    EXPECT_EQ(action->parameters.at(active).length,rejectedPoint.at(active).length);
                    EXPECT_LT(action->parameters.at(active).resistance,rejectedPoint.at(active).resistance);
                    EXPECT_DOUBLE_EQ(action->parameters.at(active).resistance,
                        std::max(cfg.bounds[active].minimumResistance,recoveryDomain->minimumResistance));
                    EXPECT_LE(action->parameters.at(active).resistance,recoveryDomain->maximumResistance);
                    for(std::size_t i=0;i<initial.size();++i) {
                        EXPECT_EQ(action->parameters[i].synapses,rejectedPoint[i].synapses);
                        if(i!=active)EXPECT_EQ(action->parameters[i].resistance,rejectedPoint[i].resistance);
                        if(!branch || i>active)EXPECT_EQ(action->parameters[i].length,rejectedPoint[i].length);
                    }
                    if(branch && active) {
                        // The active bank must become independently adjustable,
                        // while every downstream/committed input stays fixed.
                        EXPECT_GT(action->parameters[active-1].length,action->parameters[active].length);
                    }
                } else {
                    EXPECT_NE(action->parameters.at(active).length,rejectedPoint.at(active).length);
                    if(wide)EXPECT_EQ(action->parameters.at(active).length,n1?6:64); // outside nearest four-length mesh
                }
                EXPECT_EQ(f.owner->ReadNativeParameters(),rejectedPoint); // queued edits have no physical side effects
                editedAfterRecovery=true;
            }
            const auto result=f.owner->ApplyNativeTrainingParameters(action->parameters,action->capacitance);
            ASSERT_EQ(result.status,NativeEditStatus::Applied)<<result.reason;
            search.Applied(action->serial,f.owner->ReadNativeParameters(),f.Revision(),f.owner->ReadNativeTrainingCapacitance());
            continue;
        }
        ASSERT_EQ(action->kind,TrainingActionKind::Probe);ASSERT_FALSE(action->finalVerification);
        if(editedAfterRecovery && (mode==WindowRecoveryCase::Advance || mode==WindowRecoveryCase::RepeatedN0)) {
            EXPECT_EQ(action->inputIndex,initial.size()-1); // fresh anchor, never the retired one
            EXPECT_EQ(search.CandidateWindowRecoveries().size(),1u);EXPECT_FALSE(search.Certificate());
            if(n1)EXPECT_GE(domains,2u);
            return;
        }
        f.Run(f.Request(action->inputIndex,action->runId,action->trialId,action->modelEpoch),CompositeMeasurementPurpose::Search,
            [&,serial=action->serial](const auto& p){search.ArmCandidateWindow(serial,p);},{},groupLimit);
        if(f.attempt->Measurement()) {
            SaveCandidateWindowGroup(f,"core-valid-"+std::to_string(action->serial));
            search.ConsumeCandidateWindow(*f.attempt->Measurement(),f.Revision());continue;
        }
        ASSERT_TRUE(f.attempt->RejectedMeasurement())<<f.attempt->RejectionReason();
        const auto failure=*f.attempt->RejectedMeasurement();
        EXPECT_EQ(failure.Validity(),ambiguous?DeclaredWindowBasinValidity::Ambiguous:DeclaredWindowBasinValidity::Missing);
        const auto evidence=search.Evidence().size(),accepted=search.AcceptedCompositeObservations(),invalid=search.InvalidObservations();
        probesAtFailure=search.IssuedProbes();rejectedPoint=search.Parameters();
        SaveCandidateWindowGroup(f,"core-rejected-"+std::to_string(action->serial));
        if(mode==WindowRecoveryCase::DefaultRetry || mode==WindowRecoveryCase::StringOnly) {
            if(mode==WindowRecoveryCase::DefaultRetry) {
                EXPECT_THROW(search.RejectCandidateWindow(failure,f.Revision()),std::invalid_argument);
                EXPECT_EQ(search.InvalidObservations(),invalid);
            }
            search.RejectCandidateWindow("composite_train_assignment_missing");
            EXPECT_TRUE(search.CandidateWindowRecoveries().empty());
            const auto next=search.NextAction();ASSERT_TRUE(next);EXPECT_EQ(next->kind,TrainingActionKind::Probe);
            EXPECT_EQ(next->parameters,rejectedPoint);EXPECT_EQ(search.Parameters(),rejectedPoint);
            EXPECT_EQ(search.IssuedProbes(),probesAtFailure);EXPECT_EQ(search.InvalidObservations(),invalid+1);
            EXPECT_FALSE(search.Certificate());return;
        }
        if(mode==WindowRecoveryCase::ExternalStop) {
            f.owner->IsNeedToTrain=false;search.RejectCandidateWindow(failure,f.Revision());
            EXPECT_EQ(search.Status(),TrainingStatus::ExternalStop);EXPECT_TRUE(search.CandidateWindowRecoveries().empty());
            EXPECT_EQ(search.InvalidObservations(),invalid);EXPECT_FALSE(search.Certificate());return;
        }
        if(mode==WindowRecoveryCase::WrongRevision) {
            search.RejectCandidateWindow(failure,"wrong-native-model-revision");
            EXPECT_EQ(search.Status(),TrainingStatus::InvalidModel);EXPECT_TRUE(search.CandidateWindowRecoveries().empty());
            EXPECT_EQ(search.InvalidObservations(),invalid);EXPECT_FALSE(search.Certificate());return;
        }
        search.RejectCandidateWindow(failure,f.Revision());recovered=true;
        EXPECT_EQ(search.Evidence().size(),evidence);EXPECT_EQ(search.AcceptedCompositeObservations(),accepted);
        EXPECT_EQ(search.IssuedProbes(),probesAtFailure);EXPECT_EQ(search.Parameters(),rejectedPoint);
        EXPECT_EQ(search.InvalidObservations(),invalid+1);EXPECT_FALSE(search.Certificate());
        const auto& event=search.CandidateWindowRecoveries().back();
        EXPECT_EQ(event.groupId,failure.Prepared().GroupId());EXPECT_EQ(event.rejectedContentId,failure.ContentId());
        EXPECT_EQ(event.transition.trialId,action->trialId);EXPECT_EQ(event.transition.actionSerial,action->serial);
        EXPECT_EQ(event.transition.modelEpoch,action->modelEpoch);EXPECT_EQ(event.transition.fullParameters,rejectedPoint);
        EXPECT_EQ(event.issuedProbes,probesAtFailure);EXPECT_EQ(event.acceptedCompositeObservations,accepted);
        EXPECT_EQ(event.transition.invalidBefore,invalid);EXPECT_EQ(event.transition.invalidAfter,invalid+1);
        const auto eventDocument=EncodeCandidateWindowRecoveryEvidence(event);
        EXPECT_EQ(EncodeCandidateWindowRecoveryEvidence(DecodeCandidateWindowRecoveryEvidence(eventDocument)),eventDocument);
        EXPECT_EQ(eventDocument["kind"].toString(),"timelearner_candidate_window_recovery_event");
        EXPECT_EQ(eventDocument["schema_version"].toInt(),1);
        EXPECT_EQ(eventDocument["rejected_content_id"].toString().toStdString(),failure.ContentId());
        EXPECT_EQ(EncodeCandidateWindowRecoveryEvidence(event),eventDocument);
        const auto eventName="event-"+std::to_string(action->serial)+".json";
        SavePortableObject("recovery-events",eventName.c_str(),eventDocument);
        auto malformed=event;malformed.groupId.clear();
        EXPECT_THROW(EncodeCandidateWindowRecoveryEvidence(malformed),std::invalid_argument);
        malformed=event;malformed.transition.invalidAfter=malformed.transition.invalidBefore;
        EXPECT_THROW(EncodeCandidateWindowRecoveryEvidence(malformed),std::invalid_argument);
        malformed=event;malformed.rejectedContentId="not-a-content-hash";
        EXPECT_THROW(EncodeCandidateWindowRecoveryEvidence(malformed),std::invalid_argument);
        malformed=event;malformed.transition.fullParameters[0].resistance=std::numeric_limits<double>::quiet_NaN();
        EXPECT_THROW(EncodeCandidateWindowRecoveryEvidence(malformed),std::invalid_argument);
        malformed=event;malformed.acceptedCompositeObservations=malformed.issuedProbes+1;
        EXPECT_THROW(EncodeCandidateWindowRecoveryEvidence(malformed),std::invalid_argument);
        malformed=event;malformed.ownerScope+="/different-owner";
        EXPECT_NE(EncodeCandidateWindowRecoveryEvidence(malformed)["event_id"],eventDocument["event_id"]);
        if(search.Status()==TrainingStatus::Searching) {
            EXPECT_EQ(event.transition.disposition,CandidateRecoveryDisposition::CursorAdvanced);
            EXPECT_THROW(search.RejectCandidateWindow(failure,f.Revision()),std::invalid_argument);
            EXPECT_EQ(search.InvalidObservations(),invalid+1); // replay does not spend/restore another allowance
        }
    }
    if(mode==WindowRecoveryCase::InvalidBudget) {
        EXPECT_EQ(search.Status(),TrainingStatus::InvalidObservation);ASSERT_EQ(search.CandidateWindowRecoveries().size(),2u);
        EXPECT_EQ(search.CandidateWindowRecoveries().back().transition.disposition,CandidateRecoveryDisposition::InvalidBudgetStop);
        EXPECT_EQ(search.InvalidObservations(),2u);
    } else if(mode==WindowRecoveryCase::ProbeBudget || mode==WindowRecoveryCase::EditBudget) {
        EXPECT_EQ(search.Status(),TrainingStatus::BudgetExhausted);ASSERT_EQ(search.CandidateWindowRecoveries().size(),1u);
        EXPECT_EQ(search.IssuedProbes(),probesAtFailure);EXPECT_EQ(search.InvalidObservations(),1u);
        if(mode==WindowRecoveryCase::ProbeBudget)EXPECT_EQ(search.IssuedProbes(),cfg.maximumProbes);
        else EXPECT_EQ(search.AppliedEdits(),cfg.maximumEdits);
    } else ADD_FAILURE()<<"Recovery never queued a fresh candidate/anchor: "<<search.Reason();
    EXPECT_FALSE(search.Certificate());EXPECT_TRUE(recovered);
}

template<class Owner> void WindowRecoveryWireBoundaries() {
    NativeCompositeFixture<Owner> f(2000,false,64,false,true);
    auto config=ActualCold7Declaration(f);const auto old=EncodeConfiguredNativeTraining(config);
    const auto baseline=MakeConfiguredNativeTrainingPlan(config);
    config.search.invalidMeasurementRecovery=InvalidMeasurementRecovery::AdvanceRejectedCandidateWindow;
    config.search.maximumInvalidObservations=1;
    const auto encoded=EncodeConfiguredNativeTraining(config);
    EXPECT_EQ(encoded["schema_version"].toInt(),8);
    EXPECT_EQ(encoded["invalid_measurement_recovery"].toString(),"advance_rejected_candidate_window");
    const auto decoded=DecodeConfiguredNativeTraining(encoded);
    EXPECT_EQ(decoded.search.invalidMeasurementRecovery,config.search.invalidMeasurementRecovery);
    EXPECT_EQ(EncodeConfiguredNativeTraining(decoded),encoded);
    EXPECT_EQ(MakeConfiguredNativeTrainingPlan(decoded).search.invalidMeasurementRecovery,config.search.invalidMeasurementRecovery);
    auto bad=encoded;bad["schema_version"]=7;EXPECT_THROW(DecodeConfiguredNativeTraining(bad),std::invalid_argument);
    bad=encoded;bad["invalid_measurement_recovery"]="retry_same_candidate";
    EXPECT_THROW(DecodeConfiguredNativeTraining(bad),std::invalid_argument);
    bad=encoded;auto limits=bad["search"].toObject();limits["maximum_invalid_observations"]=0;bad["search"]=limits;
    EXPECT_THROW(DecodeConfiguredNativeTraining(bad),std::invalid_argument);
    bad=encoded;bad["unknown_recovery_field"]=true;EXPECT_THROW(DecodeConfiguredNativeTraining(bad),std::invalid_argument);
    auto flat=config;flat.composite.reset();flat.candidateWindowPolicy.reset();
    EXPECT_THROW(EncodeConfiguredNativeTraining(flat),std::invalid_argument); // no silent default-policy export
    auto runtime=baseline;runtime.search.initialModelRevision=f.Revision();
    const auto oldRuntime=EncodeCandidateWindowRuntimePlan(runtime);
    EXPECT_EQ(oldRuntime["schema_version"].toInt(),2);
    EXPECT_EQ(EncodeCandidateWindowRuntimePlan(DecodeCandidateWindowRuntimePlan(oldRuntime,runtime.protocol)),oldRuntime);
    runtime.search.invalidMeasurementRecovery=config.search.invalidMeasurementRecovery;
    runtime.search.maximumInvalidObservations=1;
    const auto encodedRuntime=EncodeCandidateWindowRuntimePlan(runtime);
    EXPECT_EQ(encodedRuntime["schema_version"].toInt(),3);
    EXPECT_EQ(EncodeCandidateWindowRuntimePlan(DecodeCandidateWindowRuntimePlan(encodedRuntime,runtime.protocol)),encodedRuntime);
    SavePortableObject("recovery-wire","initial-configuration.json",encoded);
    SavePortableObject("recovery-wire","runtime-plan.json",encodedRuntime);
    SavePortableObject("recovery-wire","protocol.json",EncodeVerificationProtocol(runtime.protocol));
    SavePortableObject("recovery-wire","legacy-configuration.json",old);
    SavePortableObject("recovery-wire","legacy-runtime-plan.json",oldRuntime);
    bad=encodedRuntime;bad["schema_version"]=2;
    EXPECT_THROW(DecodeCandidateWindowRuntimePlan(bad,runtime.protocol),std::invalid_argument);
    bad=encodedRuntime;limits=bad["search"].toObject();limits["invalid_measurement_recovery"]="retry_same_candidate";bad["search"]=limits;
    EXPECT_THROW(DecodeCandidateWindowRuntimePlan(bad,runtime.protocol),std::invalid_argument);
    bad=encodedRuntime;limits=bad["search"].toObject();limits["maximum_invalid_observations"]=0;bad["search"]=limits;
    EXPECT_THROW(DecodeCandidateWindowRuntimePlan(bad,runtime.protocol),std::invalid_argument);
    bad=encodedRuntime;bad["unknown_recovery_field"]=true;
    EXPECT_THROW(DecodeCandidateWindowRuntimePlan(bad,runtime.protocol),std::invalid_argument);
    const auto revision=f.Revision();f.attempt.reset();
    EXPECT_NO_THROW(f.owner->BeginNativeTraining(runtime));
    EXPECT_EQ(f.owner->NativeTrainingController().State(),NativeTrainingState::CapturingReferences);
    EXPECT_TRUE(f.owner->NativeTrainingController().CandidateWindowRecoveryDeliveryLogIntact());
    EXPECT_TRUE(f.owner->NativeTrainingController().CandidateWindowRecoveryDeliveries().empty());
    EXPECT_FALSE(f.owner->NativeTrainingController().Search());EXPECT_FALSE(f.owner->NativeTrainingController().Certificate());
    EXPECT_EQ(f.Revision(),revision);
    EXPECT_THROW(EncodeNativeTrainingState(f.owner->NativeTrainingController(),revision,f.owner->ReadNativeParameters()),std::invalid_argument);
    f.owner->Reset();EXPECT_EQ(f.owner->NativeTrainingController().State(),NativeTrainingState::Idle);
    EXPECT_EQ(EncodeConfiguredNativeTraining(DecodeConfiguredNativeTraining(old)),old);
    EXPECT_THROW(ValidateInvalidMeasurementRecovery(config.search.invalidMeasurementRecovery,0),std::invalid_argument);
    EXPECT_THROW(ValidateInvalidMeasurementRecovery(static_cast<InvalidMeasurementRecovery>(99),1),std::invalid_argument);
}
}
TEST(NativeCandidateWindowRecovery,ClassicN0AdvancesAndRejectsReplay){WindowRecoveryCore<NNeuronTimeLearner>(WindowRecoveryCase::Advance);}
TEST(NativeCandidateWindowRecovery,BranchN0AdvancesAndRejectsReplay){WindowRecoveryCore<NNeuronTimeLearnerBranch>(WindowRecoveryCase::Advance);}
TEST(NativeCandidateWindowRecovery,ClassicN1ReassessesActualDomains){WindowRecoveryCore<NNeuronTimeLearner>(WindowRecoveryCase::Advance,true);}
TEST(NativeCandidateWindowRecovery,BranchN1ReassessesActualDomains){WindowRecoveryCore<NNeuronTimeLearnerBranch>(WindowRecoveryCase::Advance,true);}
TEST(NativeCandidateWindowRecovery,ClassicN1FixedRsExploresBeyondNearestMesh){WindowRecoveryCore<NNeuronTimeLearner>(WindowRecoveryCase::Advance,true,false,true);}
TEST(NativeCandidateWindowRecovery,BranchN1FixedRsExploresBeyondNearestMesh){WindowRecoveryCore<NNeuronTimeLearnerBranch>(WindowRecoveryCase::Advance,true,false,true);}
TEST(NativeCandidateWindowRecovery,ClassicN1RejectedWindowExploresFreshRs){WindowRecoveryCore<NNeuronTimeLearner>(WindowRecoveryCase::Advance,true,false,false,true);}
TEST(NativeCandidateWindowRecovery,BranchN1RejectedWindowExploresFreshRs){WindowRecoveryCore<NNeuronTimeLearnerBranch>(WindowRecoveryCase::Advance,true,false,false,true);}
TEST(NativeCandidateWindowRecovery,BranchN1FourInputsSeparateOnlyUpstreamBank){WindowRecoveryCore<NNeuronTimeLearnerBranch>(WindowRecoveryCase::Advance,true,false,false,true,4);}
TEST(NativeCandidateWindowRecovery,ClassicN0RepeatedCandidatesRequireFreshAnchor){WindowRecoveryCore<NNeuronTimeLearner>(WindowRecoveryCase::RepeatedN0);}
TEST(NativeCandidateWindowRecovery,BranchN0RepeatedCandidatesRequireFreshAnchor){WindowRecoveryCore<NNeuronTimeLearnerBranch>(WindowRecoveryCase::RepeatedN0);}
TEST(NativeCandidateWindowRecovery,ClassicDefaultPolicyCannotAdvance){WindowRecoveryCore<NNeuronTimeLearner>(WindowRecoveryCase::DefaultRetry);}
TEST(NativeCandidateWindowRecovery,BranchDefaultPolicyCannotAdvance){WindowRecoveryCore<NNeuronTimeLearnerBranch>(WindowRecoveryCase::DefaultRetry);}
TEST(NativeCandidateWindowRecovery,ClassicStringCannotAuthorizeAdvance){WindowRecoveryCore<NNeuronTimeLearner>(WindowRecoveryCase::StringOnly);}
TEST(NativeCandidateWindowRecovery,BranchStringCannotAuthorizeAdvance){WindowRecoveryCore<NNeuronTimeLearnerBranch>(WindowRecoveryCase::StringOnly);}
TEST(NativeCandidateWindowRecovery,RecoveryDoesNotReplenishInvalidBudget){WindowRecoveryCore<NNeuronTimeLearner>(WindowRecoveryCase::InvalidBudget);}
TEST(NativeCandidateWindowRecovery,RecoveryDoesNotReplenishProbeBudget){WindowRecoveryCore<NNeuronTimeLearner>(WindowRecoveryCase::ProbeBudget);}
TEST(NativeCandidateWindowRecovery,RecoveryDoesNotReplenishEditBudget){WindowRecoveryCore<NNeuronTimeLearnerBranch>(WindowRecoveryCase::EditBudget);}
TEST(NativeCandidateWindowRecovery,ExternalStopRevokesPendingRecovery){WindowRecoveryCore<NNeuronTimeLearner>(WindowRecoveryCase::ExternalStop);}
TEST(NativeCandidateWindowRecovery,WrongRevisionCannotAdvance){WindowRecoveryCore<NNeuronTimeLearnerBranch>(WindowRecoveryCase::WrongRevision);}
TEST(NativeCandidateWindowRecovery,ClassicAmbiguousSearchQueuesFreshCandidate){WindowRecoveryCore<NNeuronTimeLearner>(WindowRecoveryCase::Advance,false,true);}
TEST(NativeCandidateWindowRecovery,BranchAmbiguousSearchQueuesFreshCandidate){WindowRecoveryCore<NNeuronTimeLearnerBranch>(WindowRecoveryCase::Advance,false,true);}
TEST(NativeCandidateWindowRecovery,BranchN0MissingWindowExploresBeyondNearestMesh){WindowRecoveryCore<NNeuronTimeLearnerBranch>(WindowRecoveryCase::Advance,false,false,true);}
TEST(NativeCandidateWindowRecovery,BranchN0AmbiguousWindowExploresBeyondNearestMesh){WindowRecoveryCore<NNeuronTimeLearnerBranch>(WindowRecoveryCase::Advance,false,true,true);}
TEST(NativeCandidateWindowRecovery,ClassicVersionedWireRoundtripStartsNativeService){WindowRecoveryWireBoundaries<NNeuronTimeLearner>();}
TEST(NativeCandidateWindowRecovery,BranchVersionedWireRoundtripStartsNativeService){WindowRecoveryWireBoundaries<NNeuronTimeLearnerBranch>();}

namespace {
enum class ServiceRecoveryIntervention { None, ExternalStop, Reset };

template<class Call> void RequireRecoveryDiagnostic(Call call,const char* reason) {
    try{call();ADD_FAILURE()<<"Expected explicit refusal: "<<reason;}
    catch(const std::invalid_argument& e){EXPECT_EQ(std::string(e.what()),reason);}
}

template<class Owner> void NativeRecoveryService(bool n1=false,ServiceRecoveryIntervention intervention=ServiceRecoveryIntervention::None) {
    NativeCompositeFixture<Owner> f(2000,false,64,false,!n1);auto c=ActualCold7Declaration(f);
    c.search.normalization=c.model.normalization;
    c.search.invalidMeasurementRecovery=InvalidMeasurementRecovery::AdvanceRejectedCandidateWindow;
    c.search.maximumInvalidObservations=2;c.search.maximumCandidatesPerInput=4;
    c.search.maximumProbes=32;c.search.maximumEdits=8;c.search.maximumSweeps=1;
    c.search.resistanceSubdivisionDepth=0;c.search.tolerances.sync=0.;c.maximumModelSeconds=100.;
    c.search.bounds[0].minimumLength=2;c.search.bounds[0].maximumLength=4;
    auto& window=c.candidateWindowPolicy->inputs[0];window.delayFramesPerSegment=3*f.frequency/100;
    window.baseLeftGuardFrames=window.baseRightGuardFrames=2;
    auto plan=MakeConfiguredNativeTrainingPlan(c);bool intervened=false,advanced=false;
    plan.beforeCompositeConsume=[&](const NativeCompositeMeasurementRecord& r) {
        if(intervention==ServiceRecoveryIntervention::None || intervened || r.purpose!=CompositeMeasurementPurpose::Search ||
            !r.selection || !r.selection->geometry ||
            r.selection->geometry->validity!=DeclaredWindowBasinValidity::Missing)return;
        intervened=true;
        if(intervention==ServiceRecoveryIntervention::ExternalStop)f.owner->IsNeedToTrain=false;
        else f.owner->Reset();
    };
    plan.compositeSink=[&](const NativeCompositeMeasurementRecord& r) {
        const auto& delivered=f.owner->NativeTrainingController().CandidateWindowRecoveryDeliveries();
        if(!delivered.empty() && r.purpose==CompositeMeasurementPurpose::Search && r.groupId!=delivered.front().event.groupId &&
            f.owner->ReadNativeParameters()!=delivered.front().event.transition.fullParameters)advanced=true;
    };
    ServiceStart(f,plan);std::size_t ticks=0;
    while(++ticks<120*f.frequency) {
        f.model->Calculate();f.environment->IncreaseModelTimeByStep();
        const auto state=f.owner->NativeTrainingController().State();
        if(state==NativeTrainingState::Finished || (intervened && state==NativeTrainingState::Idle))break;
    }
    ASSERT_LT(ticks,120*f.frequency);const auto& service=f.owner->NativeTrainingController();
    ASSERT_TRUE(service.CandidateWindowRecoveryDeliveryLogIntact());
    if(intervention!=ServiceRecoveryIntervention::None) {
        ASSERT_TRUE(intervened);EXPECT_TRUE(service.CandidateWindowRecoveryDeliveries().empty());EXPECT_FALSE(service.Certificate());
        if(intervention==ServiceRecoveryIntervention::ExternalStop) {
            EXPECT_EQ(service.State(),NativeTrainingState::Finished);EXPECT_EQ(service.Outcome(),TrainingStatus::ExternalStop);
        } else EXPECT_EQ(service.State(),NativeTrainingState::Idle);
        SaveCompositeArchive(EncodeNativeCandidateWindowServiceArchive(service),"recovery-service");
        SavePortableObject("recovery-service","intervention.json",QJsonObject{{"kind","native_recovery_intervention_fixture"},
            {"schema_version",1},{"state",NativeTrainingStateName(service.State())},{"events",0},{"certificate",QJsonValue(QJsonValue::Null)}});
    } else {
        ASSERT_EQ(service.State(),NativeTrainingState::Finished);ASSERT_FALSE(service.CandidateWindowRecoveryDeliveries().empty());
        EXPECT_TRUE(advanced);ASSERT_TRUE(service.Search());
        EXPECT_EQ(service.CandidateWindowRecoveryDeliveries().size(),service.Search()->CandidateWindowRecoveries().size());
        std::set<std::string> groups;QJsonArray events;
        for(const auto& delivery:service.CandidateWindowRecoveryDeliveries()) {
            const auto& e=delivery.event;ASSERT_TRUE(groups.insert(e.groupId).second);
            EXPECT_EQ(delivery.runtimePlan,EncodeCandidateWindowRuntimePlan(service.Plan()));
            const auto found=std::find_if(service.CompositeMeasurements().begin(),service.CompositeMeasurements().end(),
                [&](const auto& r){return r.groupId==e.groupId;});ASSERT_NE(found,service.CompositeMeasurements().end());
            EXPECT_FALSE(found->consumed);ASSERT_TRUE(found->trainingRequestedAtConsume);EXPECT_TRUE(*found->trainingRequestedAtConsume);
            EXPECT_TRUE(found->semanticProofId.empty());EXPECT_EQ(e.rejectedContentId,CandidateWindowRejectedGroupContentId(service.Plan().protocol,*found));
            events.append(QJsonObject{{"event",EncodeCandidateWindowRecoveryEvidence(e)},{"runtime_plan",delivery.runtimePlan}});
        }
        const auto savedArchive=EncodeNativeCandidateWindowServiceArchive(service);
        SaveCompositeArchive(savedArchive,"recovery-service");
        const auto replayedArchive=DecodeNativeCompositeTrainingArchive(savedArchive.document);
        const auto ledger=EncodeCandidateWindowRecoveryLedger(service.CandidateWindowRecoveryDeliveries(),replayedArchive,
            service.CandidateWindowRecoveryDeliveryLogIntact());
        const auto restoredDeliveries=DecodeCandidateWindowRecoveryLedger(ledger,replayedArchive);
        EXPECT_EQ(restoredDeliveries.size(),service.CandidateWindowRecoveryDeliveries().size());
        EXPECT_EQ(EncodeCandidateWindowRecoveryLedger(restoredDeliveries,replayedArchive,true),ledger);
        SavePortableObject("recovery-service","recovery-ledger.json",ledger);
        EXPECT_THROW(EncodeCandidateWindowRecoveryLedger(restoredDeliveries,replayedArchive,false),std::invalid_argument);
        auto bad=restoredDeliveries;bad.push_back(bad.front());
        EXPECT_THROW(EncodeCandidateWindowRecoveryLedger(bad,replayedArchive,true),std::invalid_argument);
        bad=restoredDeliveries;bad.front().event.transition.fullParameters[0].length+=1;
        EXPECT_THROW(EncodeCandidateWindowRecoveryLedger(bad,replayedArchive,true),std::invalid_argument);
        auto badClaim=ledger;badClaim["independent_delivery_completeness_verified"]=true;badClaim.remove("sha256");
        badClaim["sha256"]=NmsdkTools::CanonicalModelDataSha256(badClaim);
        EXPECT_THROW(DecodeCandidateWindowRecoveryLedger(badClaim,replayedArchive),std::invalid_argument);
        SavePortableObject("recovery-service","initial-configuration.json",service.CompositeInitialConfiguration());
        SavePortableObject("recovery-service","runtime-plan.json",EncodeCandidateWindowRuntimePlan(service.Plan()));
        SavePortableObject("recovery-service","deliveries.json",QJsonObject{{"kind","native_recovery_service_fixture"},{"schema_version",1},{"deliveries",events}});
        const auto revision=f.Revision();
        RequireRecoveryDiagnostic([&]{EncodeNativeCandidateWindowTrainingState(service,revision,f.owner->ReadNativeParameters());},
            "candidate_window_recovery_requires_versioned_summary_ledger");
        RequireRecoveryDiagnostic([&]{NativeCandidateWindowStateFactory::Export(*f.owner,f.modelSpec,service,
            f.owner->ReadNativeParameters(),2,1,1,"native-recovery-service-fixture",nullptr);},
            "candidate_window_recovery_requires_versioned_model_ledger");
        const auto count=service.CandidateWindowRecoveryDeliveries().size();f.owner->Reset();
        EXPECT_EQ(service.CandidateWindowRecoveryDeliveries().size(),count);
        auto retry=plan;retry.search.invalidMeasurementRecovery=InvalidMeasurementRecovery::RetrySameCandidate;
        f.owner->BeginNativeTraining(retry);ASSERT_EQ(service.State(),NativeTrainingState::Searching)<<service.Reason();
        EXPECT_EQ(service.CandidateWindowRecoveryDeliveries().size(),count);
        RequireRecoveryDiagnostic([&]{EncodeNativeTrainingState(service,f.Revision(),f.owner->ReadNativeParameters());},
            "candidate_window_summary_requires_owned_finished_boundary");
        f.owner->Reset();auto target=f.owner->InputPattern.GetData();target(1,0)+=.01;f.owner->InputPattern=target;
        EXPECT_TRUE(service.CandidateWindowRecoveryDeliveries().empty());EXPECT_TRUE(service.CandidateWindowRecoveryDeliveryLogIntact());
    }
}
}
TEST(NativeCandidateWindowRecoveryService,ClassicN0MissingAdvancesAndRetainsLedger){NativeRecoveryService<NNeuronTimeLearner>();}
TEST(NativeCandidateWindowRecoveryService,BranchN0MissingAdvancesAndRetainsLedger){NativeRecoveryService<NNeuronTimeLearnerBranch>();}
TEST(NativeCandidateWindowRecoveryService,ClassicN1MissingAdvancesAndRetainsLedger){NativeRecoveryService<NNeuronTimeLearner>(true);}
TEST(NativeCandidateWindowRecoveryService,BranchN1MissingAdvancesAndRetainsLedger){NativeRecoveryService<NNeuronTimeLearnerBranch>(true);}
TEST(NativeCandidateWindowRecoveryService,ClassicStopBeforeDeliveryCannotRecover){NativeRecoveryService<NNeuronTimeLearner>(false,ServiceRecoveryIntervention::ExternalStop);}
TEST(NativeCandidateWindowRecoveryService,BranchStopBeforeDeliveryCannotRecover){NativeRecoveryService<NNeuronTimeLearnerBranch>(false,ServiceRecoveryIntervention::ExternalStop);}
TEST(NativeCandidateWindowRecoveryService,ClassicResetBeforeDeliveryCannotRecover){NativeRecoveryService<NNeuronTimeLearner>(false,ServiceRecoveryIntervention::Reset);}
TEST(NativeCandidateWindowRecoveryService,BranchResetBeforeDeliveryCannotRecover){NativeRecoveryService<NNeuronTimeLearnerBranch>(false,ServiceRecoveryIntervention::Reset);}

namespace {
template<class Owner> void NativeServiceResetFromRevisionReadback() {
    NativeCompositeFixture<Owner> f(2000,false,64,false,true);
    const auto c=ActualCold7Declaration(f);auto plan=MakeConfiguredNativeTrainingPlan(c);f.attempt.reset();
    NativeTrainingService service;NativeProbeExecutor unusedScalarProbe;unsigned editDepth=0;
    auto adapter=BindNativeTraining(*f.owner,unusedScalarProbe,editDepth);
    bool armed=false,reset=false;plan.beforeCompositeConsume=[&](const NativeCompositeMeasurementRecord& r) {
        if(r.purpose==CompositeMeasurementPurpose::Search)armed=true;
    };
    const auto actualReadback=adapter.readModelRevision;
    adapter.readModelRevision=[&] {
        const auto revision=actualReadback();
        if(armed && !reset){reset=true;service.ResetControl();}
        return revision;
    };
    // Real native adapter/model/scheduler; only the public callback boundary
    // injects reentrancy. The revision itself is never fabricated.
    service.Start(plan,adapter,f.Time(),Wall());ASSERT_EQ(service.State(),NativeTrainingState::CapturingReferences);
    std::size_t ticks=0;
    while(!reset && ++ticks<120*f.frequency) {
        service.BeforeTick(adapter,f.Time(),Wall());f.model->Calculate();service.AfterTick(adapter,f.Time(),Wall());
        f.environment->IncreaseModelTimeByStep();
    }
    ASSERT_TRUE(reset);EXPECT_EQ(service.State(),NativeTrainingState::Idle);
    EXPECT_FALSE(service.Search());EXPECT_FALSE(service.Certificate());EXPECT_TRUE(service.References());
    SaveCompositeArchive(EncodeNativeCandidateWindowServiceArchive(service),"recovery-readback-reset");
}
}
TEST(NativeServiceCallbackReentrancy,ClassicRevisionReadbackResetCannotConsumeRetiredSearch){NativeServiceResetFromRevisionReadback<NNeuronTimeLearner>();}
TEST(NativeServiceCallbackReentrancy,BranchRevisionReadbackResetCannotConsumeRetiredSearch){NativeServiceResetFromRevisionReadback<NNeuronTimeLearnerBranch>();}

namespace {
QJsonObject RecoveryCodecData(bool capacitance=false) {
    // Deliberately DATA only: this fixture has no native proof or live owner.
    CandidateWindowRecoveryEvidence event;auto& e=event.transition;
    e.actionSerial=3;e.inputIndex=0;e.candidateInputIndex=0;e.modelEpoch=2;e.invalidBefore=1;e.invalidAfter=2;
    e.runId="codec-run";e.trialId="codec-run/search/3";e.baseModelRevision="before";e.effectiveModelRevision="effective";
    e.fullParameters={{3,2,86e6},{1,1,42e6}};e.validity=PeakValidity::Missing;
    e.disposition=CandidateRecoveryDisposition::CursorAdvanced;e.statusAfter=TrainingStatus::Searching;
    if(capacitance)e.capacitance=TrainingCapacitance{std::string(64,'d'),.5,{{"Dendrite1_1",.8},{"Dendrite1_3",1.2}}};
    event.groupId="codec-group";event.rejectedContentId=std::string(64,'a');event.sourceOrigin=std::string(64,'b');
    event.ownerScope="codec-owner";event.candidateWitnessId=std::string(64,'c');
    event.issuedProbes=4;event.appliedEdits=2;event.acceptedCompositeObservations=2;
    return EncodeCandidateWindowRecoveryEvidence(event);
}
QJsonObject RehashRecoveryData(QJsonObject value) {
    value.remove("event_id");value["event_id"]=NmsdkTools::CanonicalModelDataSha256(value);return value;
}
}
TEST(NativeCandidateWindowRecoveryEventCodec,RoundtripRetainsFullHeterogeneousCapacitanceData) {
    const auto wire=RecoveryCodecData(true);const auto value=DecodeCandidateWindowRecoveryEvidence(wire);
    ASSERT_TRUE(value.transition.capacitance);EXPECT_EQ(value.transition.capacitance->membraneScales.size(),2u);
    EXPECT_DOUBLE_EQ(value.transition.capacitance->membraneScales.at("Dendrite1_1"),.8);
    EXPECT_DOUBLE_EQ(value.transition.capacitance->membraneScales.at("Dendrite1_3"),1.2);
    EXPECT_EQ(EncodeCandidateWindowRecoveryEvidence(value),wire);
}
TEST(NativeCandidateWindowRecoveryEventCodec,RehashedUnknownFieldsAndEnumsCannotBeNormalizedAway) {
    auto wire=RecoveryCodecData();wire["unknown"]=1;
    EXPECT_THROW(DecodeCandidateWindowRecoveryEvidence(RehashRecoveryData(wire)),std::invalid_argument);
    for(const auto& key:{"phase","validity","disposition","status_after"}) {
        wire=RecoveryCodecData();auto transition=wire["transition"].toObject();transition[key]="unknown";
        wire["transition"]=transition;
        EXPECT_THROW(DecodeCandidateWindowRecoveryEvidence(RehashRecoveryData(wire)),std::invalid_argument);
    }
    wire=RecoveryCodecData();wire["schema_version"]=2;
    EXPECT_THROW(DecodeCandidateWindowRecoveryEvidence(RehashRecoveryData(wire)),std::invalid_argument);
}
TEST(NativeCandidateWindowRecoveryEventCodec,RehashedFractionBooleanOverflowAndLostCMapAreRejected) {
    for(const auto& number:{QJsonValue(true),QJsonValue(.5),QJsonValue(-1),QJsonValue(9007199254740992.)}) {
        auto wire=RecoveryCodecData();wire["issued_probes"]=number;
        EXPECT_THROW(DecodeCandidateWindowRecoveryEvidence(RehashRecoveryData(wire)),std::invalid_argument);
    }
    auto wire=RecoveryCodecData(true);auto transition=wire["transition"].toObject();auto c=transition["capacitance"].toObject();
    c.remove("membrane_scales");transition["capacitance"]=c;wire["transition"]=transition;
    EXPECT_THROW(DecodeCandidateWindowRecoveryEvidence(RehashRecoveryData(wire)),std::invalid_argument);
}
TEST(NativeCandidateWindowRecoveryEventCodec,ChangedBytesAndInconsistentOutcomeCannotSurviveReadback) {
    auto wire=RecoveryCodecData();wire["group_id"]="changed";
    EXPECT_THROW(DecodeCandidateWindowRecoveryEvidence(wire),std::invalid_argument);
    wire=RecoveryCodecData();auto transition=wire["transition"].toObject();transition["status_after"]="invalid_observation";
    wire["transition"]=transition;
    EXPECT_THROW(DecodeCandidateWindowRecoveryEvidence(RehashRecoveryData(wire)),std::invalid_argument);
}

namespace {
constexpr const char* RecoveryPackageImplementation="native-recovery-package7-fixture";
struct RecoveryPackageFixtureData {QJsonObject package;std::vector<NativeProbeSample> response;QJsonObject summary;};
std::string RecoveryPackageDirectory() {
    const auto* test=::testing::UnitTest::GetInstance()->current_test_info();
    Require(test,"recovery_package_test_identity_missing");
    return std::string("package7/")+test->test_suite_name()+"/"+test->name();
}

template<class Owner> std::vector<NativeProbeSample> RecoveryBoundaryResponse(NativeCompositeFixture<Owner>& f) {
    const auto& service=f.owner->NativeTrainingController();Require(service.State()==NativeTrainingState::Finished,"recovery_response_requires_closed_boundary");
    f.owner->IsNeedToTrain=false;auto request=service.Plan().probe;
    request.specification.runId="package7-response";request.specification.trialId="package7-response/solo0";
    request.routing=service.Plan().protocol.routing;request.activeInput=0;
    request.inputId=service.Plan().protocol.inputs[0].id;request.protocolRevision=service.Plan().protocol.revision;
    request.baseModelRevision=f.Revision();request.modelEpoch=service.ModelEpoch();
    auto& spec=request.specification;spec.schemaVersion=6;spec.windows.clear();spec.characterization.reset();
    spec.waveAssignment=WaveAssignmentPolicy::WindowOnly;spec.peakSelection=PeakSelectionPolicy::IsolatedWindow;
    spec.expectedStimulusIds=service.Plan().protocol.stimulusIds;
    StimulusSubsetCharacterization subset{service.Plan().protocol.patternHash,service.Plan().protocol.inputs.size(),{}};
    for(std::size_t i=0;i<subset.physicalInputCount;++i)subset.sourceOrdinals.push_back(i);
    spec.stimulusSubset=std::move(subset); // Complete native burst, no scalar peak admission.
    request.readModelRevision=[&f]{return f.Revision();};request.readFullModelRevision=request.readModelRevision;
    auto samples=std::make_shared<std::vector<NativeProbeSample>>();
    request.onSample=[samples](const NativeProbeSample& sample){samples->push_back(sample);};
    f.owner->QueueNativeProbe(std::move(request));std::size_t ticks=0;
    while(++ticks<4*f.frequency) {
        f.model->Calculate();f.environment->IncreaseModelTimeByStep();
        const auto state=f.owner->NativeProbeState();if(state!=NativeProbeStatus::Queued && state!=NativeProbeStatus::Running)break;
    }
    Require(ticks<4*f.frequency,"recovery_response_timeout");const auto result=f.owner->TakeNativeProbeResult();
    Require(result && result->status==NativeProbeStatus::Completed && result->observation && result->observation->complete &&
        !samples->empty(),"recovery_response_incomplete");
    // Raw waveform readback only; an ambiguous scalar peak does not make this
    // a training reference, a certificate, or a classification evaluation.
    return *samples;
}
void SaveRecoveryResponse(const char* name,const std::vector<NativeProbeSample>& samples) {
    QJsonArray rows;const auto begin=samples.front().time;
    for(const auto& sample:samples) {QJsonArray row{sample.time-begin,sample.stimulus};
        for(double value:sample.potentials)row.append(value);rows.append(row);}
    SavePortableObject(RecoveryPackageDirectory().c_str(),name,{{"kind","native_boundary_response_fixture"},{"schema_version",1},
        {"routing","native_burst_active_input0"},{"relative_time_stimulus_potentials",rows},{"scientific_verdict",QJsonValue(QJsonValue::Null)}});
}
template<class Owner> const RecoveryPackageFixtureData& ActualRecoveryPackage(bool n1=false,bool completed=false,bool c0=false,
    bool verifyCheckedArchive=false) {
    static std::map<std::tuple<bool,bool,bool,bool>,RecoveryPackageFixtureData> cache;
    const auto key=std::make_tuple(n1,completed,c0,verifyCheckedArchive);const auto found=cache.find(key);if(found!=cache.end())return found->second;
    NativeCompositeFixture<Owner> f(2000,false,64,false,!n1);auto c=ActualCold7Declaration(f);
    c.search.invalidMeasurementRecovery=InvalidMeasurementRecovery::AdvanceRejectedCandidateWindow;
    c.search.maximumInvalidObservations=2;c.search.maximumProbes=32;c.search.maximumEdits=8;
    c.search.maximumCandidatesPerInput=completed?1:4;c.search.maximumSweeps=1;c.search.resistanceSubdivisionDepth=0;
    c.search.normalization=c.model.normalization;c.search.tolerances.sync=completed?.2:0.;c.maximumModelSeconds=100.;
    if(!completed) {
        c.search.bounds[0].minimumLength=2;c.search.bounds[0].maximumLength=4;
        auto& window=c.candidateWindowPolicy->inputs[0];window.delayFramesPerSegment=3*f.frequency/100;
        window.baseLeftGuardFrames=window.baseRightGuardFrames=2;
    }
    if(c0) {
        StorageProfileSpec profile;const auto* test=::testing::UnitTest::GetInstance()->current_test_info();
        profile.name=std::string(test->test_suite_name())+"_"+test->name()+"_RecoveryAsymmetric";
        profile.neuronBaseClass="NSPNeuronGen";profile.frequencyHz=2000;profile.initialThreshold=1.;
        profile.body.inhChannel.capacity=2e-9;profile.body.inhChannel.resistance=9e7;profile.body.inhChannel.restingResistance=9e7;
        c.model.neuronClass=RegisterStorageProfile(f.storage,f.environment,profile).neuronClass;
        c.recordCapacitanceHistory=true;c.capacitanceMaximumRelativeChange=.2;
    }
    f.attempt.reset();f.owner->Default();f.owner->SetGlobalTimeStep(2000);f.owner->EnablePostTrainTuning=false;
    f.owner->AutoCalibrateFixedLTZThreshold=false;f.owner->IsNeedToTrain=false;f.owner->CalculateMode=1;
    f.owner->ControllerConfiguration=QJsonDocument(EncodeConfiguredNativeTraining(c)).toJson(QJsonDocument::Compact).toStdString();
    f.owner->ControllerVersion=2;f.owner->Build();f.model->Init();f.model->Reset();f.modelSpec=c.model;
    Require(f.owner->IsReady() && f.owner->IsInit() && f.owner->ConfiguredModelInitialized.GetData(),
        "recovery_package_configured_cold_not_ready_initialized");
    f.owner->IsNeedToTrain=true;ServiceTicks(f);const auto& service=f.owner->NativeTrainingController();
    Require(service.State()==NativeTrainingState::Finished,"recovery_package_boundary_not_finished");
    Require(bool(service.Certificate())==completed,"recovery_package_unexpected_certificate");
    Require(service.CandidateWindowRecoveryDeliveries().empty()==completed,"recovery_package_event_fixture_not_reached");
    if(verifyCheckedArchive) {
        const auto neuron=f.owner->template GetComponentL<UNet>("Neuron",true);
        const auto dataset=f.owner->template GetComponentL<UNet>("DatasetMatrix",true);
        const auto neuronBefore=LivePackageComponentXml(neuron),datasetBefore=LivePackageComponentXml(dataset);
        auto checked=EncodeAndValidateNativeCandidateWindowServiceArchive(service);
        const auto legacy=EncodeNativeCandidateWindowServiceArchive(service);
        EXPECT_EQ(QJsonDocument(checked.first.document).toJson(QJsonDocument::Compact),
            QJsonDocument(legacy.document).toJson(QJsonDocument::Compact));
        EXPECT_EQ(checked.first.primary,legacy.primary);
        EXPECT_EQ(checked.second.Document(),checked.first.document);
        const auto independent=DecodeNativeCompositeTrainingArchive(checked.first.document,
            [&](const QString& name){return checked.first.primary.at(name);});
        EXPECT_EQ(independent.Document(),checked.second.Document());
        Require(!checked.first.primary.empty(),"validated_archive_export_missing_real_primary");
        const auto badPath=checked.first.primary.begin()->first;
        EXPECT_THROW(DecodeNativeCompositeTrainingArchive(checked.first.document,[&](const QString& name){
            auto bytes=checked.first.primary.at(name);if(name==badPath)bytes.append("changed");return bytes;
        }),std::invalid_argument);
        auto changed=checked.first.document;changed["source_origin"]=QString(64,QLatin1Char('0'));
        changed.remove("artifact_document_sha256");changed["artifact_document_sha256"]=NmsdkTools::CanonicalModelDataSha256(changed);
        EXPECT_THROW(DecodeNativeCompositeTrainingArchive(changed),std::invalid_argument);
        const auto proof=CandidateWindowPortableTrainingProof::Replay(std::move(checked.second),
            service.Plan().search.tolerances,f.Revision(),service.ModelEpoch());
        EXPECT_EQ(bool(proof.References()),bool(service.References()));
        if(service.References())EXPECT_EQ(proof.References()->Inputs(),service.References()->Inputs());
        if(service.Certificate())EXPECT_NO_THROW(proof.RequireCertificate(EncodeTrainingCertificate(*service.Certificate())));
        EXPECT_EQ(LivePackageComponentXml(neuron),neuronBefore);EXPECT_EQ(LivePackageComponentXml(dataset),datasetBefore);
        EXPECT_EQ(service.State(),NativeTrainingState::Finished);
    }
    auto response=RecoveryBoundaryResponse(f);const auto neuron=f.owner->template GetComponentL<UNet>("Neuron",true);
    const auto dataset=f.owner->template GetComponentL<UNet>("DatasetMatrix",true);
    const auto neuronBefore=LivePackageComponentXml(neuron),datasetBefore=LivePackageComponentXml(dataset);
    QJsonObject deliveredState;std::size_t deliveries=0;
    const auto exportedBoundary=f.owner->ExportNativeLearnedBoundary(RecoveryPackageImplementation,[&](const QJsonObject& ready) {
        ++deliveries;deliveredState=ready;
    });
    EXPECT_EQ(deliveries,1u);EXPECT_EQ(deliveredState,exportedBoundary.learnedState);
    const auto& package=exportedBoundary.learnedState;const auto& summary=exportedBoundary.summary;
    EXPECT_EQ(LivePackageComponentXml(neuron),neuronBefore);EXPECT_EQ(LivePackageComponentXml(dataset),datasetBefore);
    Require(package["schema_version"]==QJsonValue(7),"recovery_package_public_export_not_version7");
    // The public combined path must retain the standalone summary contract.
    // Both are exercised on the same real native service, including stopped,
    // completed, N0/N1 and heterogeneous C0 fixtures.
    EXPECT_EQ(summary,EncodeNativeTrainingState(service,f.Revision(),f.owner->ReadNativeParameters()));
    if(verifyCheckedArchive)EXPECT_EQ(NmsdkTests::LearnedStateComparisonView(package),
        NmsdkTests::LearnedStateComparisonView(f.owner->ExportNativeLearnedState(RecoveryPackageImplementation)));
    if(c0) {
        std::string cRevision;
        const auto correction=ParseNativeCapacitanceState(QJsonDocument(f.owner->OwnedNativeCapacitanceState()).toJson(QJsonDocument::Compact).toStdString(),cRevision);
        const auto explicitBoundary=f.owner->ExportNativeLearnedBoundary(RecoveryPackageImplementation,correction);
        EXPECT_EQ(explicitBoundary.summary,summary);
        EXPECT_EQ(NmsdkTests::LearnedStateComparisonView(explicitBoundary.learnedState),NmsdkTests::LearnedStateComparisonView(package));
    }
    EXPECT_EQ(summary["schema_version"],QJsonValue(8));EXPECT_EQ(summary["recovery_ledger"],package["recovery_ledger"]);
    SaveCompositeArchive(EncodeNativeCandidateWindowServiceArchive(service),RecoveryPackageDirectory().c_str());
    SavePortableObject(RecoveryPackageDirectory().c_str(),"source-package.json",package);
    SavePortableObject(RecoveryPackageDirectory().c_str(),"source-summary.json",summary);
    SaveRecoveryResponse("source-response.json",response);
    return cache.emplace(key,RecoveryPackageFixtureData{package,std::move(response),summary}).first->second;
}
template<class Owner> void RecoveryPackageRoundtrip(bool n1=false,bool completed=false,bool c0=false,bool warm=false) {
    const auto source=ActualRecoveryPackage<Owner>(n1,completed,c0);
    NativeCompositeFixture<Owner> f(2000,false,64,false,!n1);f.attempt.reset();f.owner->IsNeedToTrain=false;
    const auto imported=f.owner->ImportNativeLearnedState(source.package,RecoveryPackageImplementation);
    ASSERT_EQ(imported.status,NativeModelBuildStatus::Adopted)<<imported.reason;
    ASSERT_TRUE(f.owner->NativeTrainingController().HasDetachedCompositeBoundary());
    // Adoption marks the owner not ready. Complete its ordinary native
    // lifecycle before a probe; never bypass the readiness guard.
    const auto adoptedRevision=f.Revision();
    f.owner->Build();f.owner->Init();
    ASSERT_TRUE(f.owner->IsReady());ASSERT_TRUE(f.owner->IsInit());
    EXPECT_EQ(f.Revision(),adoptedRevision);
    EXPECT_TRUE(f.owner->NativeTrainingController().HasDetachedCompositeBoundary());
    const auto& service=f.owner->NativeTrainingController();
    ASSERT_EQ(service.State(),NativeTrainingState::Finished);EXPECT_FALSE(service.Search());EXPECT_FALSE(f.owner->IsNeedToTrain.GetData());
    EXPECT_EQ(f.owner->NativeProbeState(),NativeProbeStatus::Idle);EXPECT_EQ(bool(service.Certificate()),completed);
    EXPECT_EQ(f.Revision(),source.package["model_revision"].toString().toStdString());
    const auto exported=f.owner->ExportNativeLearnedState(RecoveryPackageImplementation);
    EXPECT_EQ(NmsdkTests::LearnedStateComparisonView(exported),NmsdkTests::LearnedStateComparisonView(source.package));
    const auto summary=EncodeNativeTrainingState(service,f.Revision(),f.owner->ReadNativeParameters());
    EXPECT_EQ(summary["schema_version"],QJsonValue(8));EXPECT_EQ(summary["recovery_ledger"],source.package["recovery_ledger"]);
    EXPECT_EQ(summary["search_history_retained"],QJsonValue(false));EXPECT_EQ(summary["contains_controller_checkpoint"],QJsonValue(false));
    const auto response=RecoveryBoundaryResponse(f);ASSERT_EQ(response.size(),source.response.size());
    for(std::size_t i=0;i<response.size();++i) {
        EXPECT_NEAR(response[i].time-response.front().time,source.response[i].time-source.response.front().time,5e-10);
        EXPECT_DOUBLE_EQ(response[i].stimulus,source.response[i].stimulus);ASSERT_EQ(response[i].potentials.size(),source.response[i].potentials.size());
        for(std::size_t j=0;j<response[i].potentials.size();++j) {
            ASSERT_TRUE(std::isfinite(response[i].potentials[j]));ASSERT_TRUE(std::isfinite(source.response[i].potentials[j]));
            EXPECT_NEAR(response[i].potentials[j],source.response[i].potentials[j],1e-12);
        }
    }
    EXPECT_EQ(f.Revision(),source.package["model_revision"].toString().toStdString());
    SavePortableObject(RecoveryPackageDirectory().c_str(),"imported-package.json",exported);
    SavePortableObject(RecoveryPackageDirectory().c_str(),"imported-summary.json",summary);
    SaveRecoveryResponse("imported-response.json",response);
    if(c0) {
        const auto exc=f.owner->template GetComponentL<NPulseChannel>("Neuron.Soma1.ExcChannel",true);
        const auto inh=f.owner->template GetComponentL<NPulseChannel>("Neuron.Soma1.InhChannel",true);ASSERT_TRUE(exc);ASSERT_TRUE(inh);
        EXPECT_DOUBLE_EQ(exc->Capacity.GetData(),1e-9);EXPECT_DOUBLE_EQ(inh->Capacity.GetData(),2e-9);
        EXPECT_EQ(f.owner->OwnedNativeCapacitanceState()["baseline"],source.package["capacitance_state"].toObject()["baseline"]);
    }
    if(!warm)return;
    const auto originalLedger=source.package["recovery_ledger"].toObject();const auto refs=service.References()->Inputs();
    auto retry=service.Plan();retry.search.runId="package7-imported-warm-retry";
    retry.search.invalidMeasurementRecovery=InvalidMeasurementRecovery::RetrySameCandidate;
    const auto attempts=service.SessionAttempt();f.owner->Reset();
    EXPECT_EQ(service.State(),NativeTrainingState::Idle);
    EXPECT_FALSE(service.HasDetachedCompositeBoundary());
    f.owner->BeginNativeTraining(retry);ServiceTicks(f);
    ASSERT_EQ(service.State(),NativeTrainingState::Finished);EXPECT_EQ(service.SessionAttempt(),attempts+1);
    EXPECT_EQ(service.References()->Inputs(),refs);const auto warmed=f.owner->ExportNativeLearnedState(RecoveryPackageImplementation);
    EXPECT_EQ(warmed["schema_version"],QJsonValue(7));EXPECT_EQ(warmed["runtime_plan"].toObject()["schema_version"],QJsonValue(2));
    EXPECT_EQ(warmed["recovery_ledger"].toObject()["deliveries"],originalLedger["deliveries"]);
    EXPECT_NE(warmed["recovery_ledger"].toObject()["measurement_archive_document_id"],originalLedger["measurement_archive_document_id"]);
    auto prepared=PrepareNativeLearnedState(warmed,f.storage,f.environment,RecoveryPackageImplementation);
    EXPECT_EQ(prepared->service.CandidateWindowRecoveryDeliveries().size(),service.CandidateWindowRecoveryDeliveries().size());
    SavePortableObject(RecoveryPackageDirectory().c_str(),"warm-retry-package.json",warmed);
}
template<class Owner> void RejectRecoveryPackageTampering() {
    const auto source=ActualRecoveryPackage<Owner>().package;
    NativeCompositeFixture<Owner> f;f.attempt.reset();f.owner->IsNeedToTrain=false;const auto before=f.Revision();
    for(int mutation=0;mutation<4;++mutation) {
        auto bad=source;
        if(mutation==0)bad.remove("recovery_ledger");
        else if(mutation==1)bad["schema_version"]=6;
        else {
            auto ledger=bad["recovery_ledger"].toObject();auto entries=ledger["deliveries"].toArray();ASSERT_FALSE(entries.isEmpty());
            if(mutation==2)entries.append(entries[0]);
            else {auto entry=entries[0].toObject();auto event=entry["event"].toObject();event["group_id"]="missing-native-group";
                entry["event"]=RehashRecoveryData(event);entries[0]=entry;}
            ledger["deliveries"]=entries;ledger.remove("sha256");ledger["sha256"]=NmsdkTools::CanonicalModelDataSha256(ledger);
            bad["recovery_ledger"]=ledger;
        }
        bad.remove("sha256");bad["sha256"]=NmsdkTools::CanonicalModelDataSha256(bad);
        const auto result=f.owner->ImportNativeLearnedState(bad,RecoveryPackageImplementation);
        EXPECT_EQ(result.status,NativeModelBuildStatus::Rejected);EXPECT_FALSE(result.modelMayHaveChanged);EXPECT_EQ(f.Revision(),before);
    }
}
template<class Owner> void LegacyPackageCannotMasqueradeAsRecovery() {
    const auto source=ActualWindowPackage<Owner>();
    const auto archive=DecodeNativeCompositeTrainingArchive(source["measurement_archive"].toObject());
    auto promoted=source;promoted["schema_version"]=7;
    promoted["recovery_ledger"]=EncodeCandidateWindowRecoveryLedger({},archive,true);
    promoted.remove("sha256");promoted["sha256"]=NmsdkTools::CanonicalModelDataSha256(promoted);
    NativeCompositeFixture<Owner> f;f.attempt.reset();f.owner->IsNeedToTrain=false;const auto before=f.Revision();
    const auto rejected=f.owner->ImportNativeLearnedState(promoted,CandidateWindowPackageImplementation);
    EXPECT_EQ(rejected.status,NativeModelBuildStatus::Rejected);EXPECT_EQ(rejected.reason,"recovery_package_requires_explicit_recovery_family");
    EXPECT_FALSE(rejected.modelMayHaveChanged);EXPECT_EQ(f.Revision(),before);
    const auto accepted=f.owner->ImportNativeLearnedState(source,CandidateWindowPackageImplementation);
    ASSERT_EQ(accepted.status,NativeModelBuildStatus::Adopted)<<accepted.reason;
    EXPECT_EQ(f.owner->ExportNativeLearnedState(CandidateWindowPackageImplementation)["schema_version"],QJsonValue(6));
}
}
TEST(NativeRecoveryPackage7,ClassicN0StoppedRoundtripKeepsResponse){RecoveryPackageRoundtrip<NNeuronTimeLearner>();}
TEST(NativeRecoveryPackage7,BranchN0StoppedRoundtripKeepsResponse){RecoveryPackageRoundtrip<NNeuronTimeLearnerBranch>();}
TEST(NativeRecoveryPackage7,ClassicN1StoppedRoundtripKeepsResponse){RecoveryPackageRoundtrip<NNeuronTimeLearner>(true);}
TEST(NativeRecoveryPackage7,BranchN1StoppedRoundtripKeepsResponse){RecoveryPackageRoundtrip<NNeuronTimeLearnerBranch>(true);}
TEST(NativeRecoveryPackage7,ClassicCompletedEmptyLedgerIsExplicitRecovery){RecoveryPackageRoundtrip<NNeuronTimeLearner>(false,true);}
TEST(NativeRecoveryPackage7,BranchCompletedEmptyLedgerIsExplicitRecovery){RecoveryPackageRoundtrip<NNeuronTimeLearnerBranch>(false,true);}
TEST(NativeRecoveryPackage7,ClassicAsymmetricC0KeepsChildPhysicsAndResponse){RecoveryPackageRoundtrip<NNeuronTimeLearner>(false,true,true);}
TEST(NativeRecoveryPackage7,BranchAsymmetricC0KeepsChildPhysicsAndResponse){RecoveryPackageRoundtrip<NNeuronTimeLearnerBranch>(false,true,true);}
TEST(NativeRecoveryPackage7,ClassicImportedWarmRetryRetainsEarlierRecovery){RecoveryPackageRoundtrip<NNeuronTimeLearner>(false,false,false,true);}
TEST(NativeRecoveryPackage7,BranchImportedWarmRetryRetainsEarlierRecovery){RecoveryPackageRoundtrip<NNeuronTimeLearnerBranch>(false,false,false,true);}
TEST(NativeRecoveryPackage7,ClassicMissingForeignOrDuplicateLedgerCannotMutateOwner){RejectRecoveryPackageTampering<NNeuronTimeLearner>();}
TEST(NativeRecoveryPackage7,BranchMissingForeignOrDuplicateLedgerCannotMutateOwner){RejectRecoveryPackageTampering<NNeuronTimeLearnerBranch>();}
TEST(NativeRecoveryPackage7,ClassicLegacy6CannotMasqueradeAsRecovery7){LegacyPackageCannotMasqueradeAsRecovery<NNeuronTimeLearner>();}
TEST(NativeRecoveryPackage7,BranchLegacy6CannotMasqueradeAsRecovery7){LegacyPackageCannotMasqueradeAsRecovery<NNeuronTimeLearnerBranch>();}

namespace {
template<class Owner> void ActiveBuildStillRevokesComposite(bool candidateWindows) {
    NativeCompositeFixture<Owner> f(2000,false,64,false,true);auto plan=ServicePlan(f);
    if(candidateWindows)plan=MakeConfiguredNativeTrainingPlan(ActualCold7Declaration(f));
    ServiceStart(f,std::move(plan));const auto revision=f.Revision();
    const auto& service=f.owner->NativeTrainingController();
    ASSERT_EQ(service.State(),NativeTrainingState::CapturingReferences);
    ASSERT_FALSE(service.HasDetachedCompositeBoundary());
    // A real registered structural setter requests native Build. This is not
    // a manual write to Ready, nor an implicit Reset used to repair a test.
    f.owner->SetStructureBuildMode(1);ASSERT_FALSE(f.owner->IsReady());
    f.owner->Build();ASSERT_TRUE(f.owner->IsReady());
    EXPECT_EQ(service.State(),NativeTrainingState::Idle);
    EXPECT_FALSE(service.HasDetachedCompositeBoundary());
    EXPECT_FALSE(service.Certificate());EXPECT_EQ(f.Revision(),revision);
}
}
TEST(NativeCompositeBuildBoundary,ClassicActiveProtocol4BuildStillRevokesControl){ActiveBuildStillRevokesComposite<NNeuronTimeLearner>(false);}
TEST(NativeCompositeBuildBoundary,BranchActiveProtocol4BuildStillRevokesControl){ActiveBuildStillRevokesComposite<NNeuronTimeLearnerBranch>(false);}
TEST(NativeCompositeBuildBoundary,ClassicActiveProtocol5BuildStillRevokesControl){ActiveBuildStillRevokesComposite<NNeuronTimeLearner>(true);}
TEST(NativeCompositeBuildBoundary,BranchActiveProtocol5BuildStillRevokesControl){ActiveBuildStillRevokesComposite<NNeuronTimeLearnerBranch>(true);}

namespace {
template<class Owner> void RecoveryRecognition(bool n1,bool completed,bool c0=false) {
    const auto source=ActualRecoveryPackage<Owner>(n1,completed,c0).package;
    const auto sourceHash=source["sha256"];
    NativeCompositeFixture<Owner> f(2000,false,64,false,!n1);f.attempt.reset();f.owner->IsNeedToTrain=false;
    NativeRecognitionSpec conversion;
    if(n1 && NativeCompositeFixture<Owner>::branch) {
        conversion.mode=RecognitionConversionMode::HistoricalBranchN1;
        for(const auto& value:source["trained_inputs"].toArray()) {
            const auto resistance=value.toObject()["resistance"].toDouble();
            conversion.resistanceBounds.push_back({resistance/10.,resistance*10.});
        }
    }
    const auto convert=[&](){return completed?
        ConvertNativeSoloToRecognition(source,conversion,f.storage,f.environment,RecoveryPackageImplementation):
        ConvertNativeStoppedToDiagnosticRecognition(source,conversion,f.storage,f.environment,RecoveryPackageImplementation);};
    const auto recognition=convert(),repeated=convert();
    // Re-derive from the same immutable solo model, never multiply live Rs twice.
    EXPECT_EQ(repeated["model_revision"],recognition["model_revision"]);
    EXPECT_EQ(repeated["conversion_record"],recognition["conversion_record"]);
    EXPECT_EQ(repeated["recognition_inputs"],recognition["recognition_inputs"]);
    EXPECT_EQ(recognition["source_solo"],QJsonValue(source));EXPECT_EQ(source["sha256"],sourceHash);
    EXPECT_TRUE(recognition["recognition_certificate"].isNull());
    const auto metadata=recognition["neuron"].toObject()["metadata"].toObject();
    EXPECT_EQ(metadata["recognition_verification"].toObject()["status"],QJsonValue("unverified"));
    EXPECT_EQ(metadata["training"].toObject()["scope"],QJsonValue("source_solo"));
    const auto imported=completed?f.owner->ImportNativeRecognitionState(recognition,RecoveryPackageImplementation):
        f.owner->ImportNativeDiagnosticRecognitionState(recognition,RecoveryPackageImplementation);
    ASSERT_EQ(imported.status,NativeModelBuildStatus::Adopted)<<imported.reason;
    f.owner->Build();f.model->Init();f.model->Reset();
    EXPECT_EQ(f.owner->ExportNativeRecognitionState(RecoveryPackageImplementation),recognition);
    EXPECT_FALSE(f.owner->IsNeedToTrain.GetData());EXPECT_FALSE(f.owner->NativeTrainingController().Certificate());
    EXPECT_THROW(f.owner->BeginNativeTraining(NativeTrainingPlan{}),std::logic_error);
    const auto originalPattern=f.owner->InputPattern.GetData();
    QJsonArray scope;
    for(int trial=0;trial<2;++trial) {
        NativeRecognitionTrialRequest request;request.runId="package7-frozen-target-foil";
        request.trialId=trial?"foil":"target";request.sampleId=request.trialId;request.label=request.trialId;
        request.pattern=originalPattern;
        if(trial)request.pattern(1,0)*=.5;
        QJsonArray isi;for(int i=0;i<request.pattern.GetRows();++i)isi.append(request.pattern(i,0));
        request.patternHash=NmsdkTools::CanonicalModelDataSha256(isi).toStdString();
        request.duration=.3;request.maximumSamples=1200;request.recordThresholdPotential=true;
        f.owner->QueueNativeRecognitionTrial(request);std::optional<NativeRecognitionTrialObservation> observation;
        std::size_t ticks=0;
        while(!observation && ++ticks<2000) {
            f.model->Calculate();f.environment->IncreaseModelTimeByStep();
            observation=f.owner->TakeNativeRecognitionTrialResult();
        }
        ASSERT_TRUE(observation);ASSERT_TRUE(observation->complete)<<observation->reason;
        ASSERT_TRUE(observation->valid)<<observation->reason;
        EXPECT_NO_THROW(ValidateNativeRecognitionObservation(request,*observation));
        ASSERT_FALSE(observation->samples.empty());
        EXPECT_EQ(observation->modelBefore,observation->modelAfter);
        EXPECT_EQ(observation->modelAfter,recognition["model_revision"].toString().toStdString());
        EXPECT_EQ(f.owner->ExportNativeRecognitionState(RecoveryPackageImplementation),recognition);
        const auto channels=observation->samples.front().somaPotentials.size();ASSERT_GT(channels,0u);
        std::vector<double> somaMax(channels,-std::numeric_limits<double>::infinity());
        double thresholdMax=-std::numeric_limits<double>::infinity();
        for(const auto& sample:observation->samples) {
            ASSERT_TRUE(std::isfinite(sample.thresholdPotential));
            thresholdMax=std::max(thresholdMax,sample.thresholdPotential);
            ASSERT_EQ(sample.somaPotentials.size(),channels);
            for(std::size_t i=0;i<channels;++i) {
                ASSERT_TRUE(std::isfinite(sample.somaPotentials[i]));somaMax[i]=std::max(somaMax[i],sample.somaPotentials[i]);
            }
        }
        QJsonArray maxima;for(double value:somaMax)maxima.append(value);
        scope.append(QJsonObject{{"trial_id",QString::fromStdString(request.trialId)},
            {"global_soma_maxima",maxima},{"global_threshold_potential",thresholdMax},
            {"actual_spikes",double(observation->spikeTimes.size())},{"recorded_frames",double(observation->samples.size())}});
        const auto filename=trial?"recognition-foil-trial.json":"recognition-target-trial.json";
        SavePortableObject(RecoveryPackageDirectory().c_str(),filename,NativeRecognitionTrialJson(*observation));
    }
    SavePortableObject(RecoveryPackageDirectory().c_str(),"recognition-model.json",recognition);
    SavePortableObject(RecoveryPackageDirectory().c_str(),"recognition-repeat-model.json",repeated);
    SavePortableObject(RecoveryPackageDirectory().c_str(),"recognition-scope.json",{{"schema_version",1},{"trials",scope},
        {"assigned_Train_window_applied",false},{"classification_success_claimed",false},{"diagnostic",!completed}});
}
}
TEST(NativeRecoveryRecognition7,ClassicCompletedN0FrozenTargetAndFoil){RecoveryRecognition<NNeuronTimeLearner>(false,true);}
TEST(NativeRecoveryRecognition7,BranchCompletedN0FrozenTargetAndFoil){RecoveryRecognition<NNeuronTimeLearnerBranch>(false,true);}
TEST(NativeRecoveryRecognition7,ClassicStoppedN0DiagnosticTargetAndFoil){RecoveryRecognition<NNeuronTimeLearner>(false,false);}
TEST(NativeRecoveryRecognition7,BranchStoppedN0DiagnosticTargetAndFoil){RecoveryRecognition<NNeuronTimeLearnerBranch>(false,false);}
TEST(NativeRecoveryRecognition7,ClassicCompletedN1FrozenTargetAndFoil){RecoveryRecognition<NNeuronTimeLearner>(true,true);}
TEST(NativeRecoveryRecognition7,BranchCompletedN1ScaledTargetAndFoil){RecoveryRecognition<NNeuronTimeLearnerBranch>(true,true);}
TEST(NativeRecoveryRecognition7,ClassicStoppedN1DiagnosticTargetAndFoil){RecoveryRecognition<NNeuronTimeLearner>(true,false);}
TEST(NativeRecoveryRecognition7,BranchStoppedN1ScaledDiagnosticTargetAndFoil){RecoveryRecognition<NNeuronTimeLearnerBranch>(true,false);}
TEST(NativeRecoveryRecognition7,ClassicAsymmetricC0FrozenTargetAndFoil){RecoveryRecognition<NNeuronTimeLearner>(false,true,true);}
TEST(NativeRecoveryRecognition7,BranchAsymmetricC0FrozenTargetAndFoil){RecoveryRecognition<NNeuronTimeLearnerBranch>(false,true,true);}

TEST(NativeValidatedArchiveExport,ClassicStoppedSameBytesAndIndependentReplay) {
    (void)ActualRecoveryPackage<NNeuronTimeLearner>(false,false,false,true);
}
TEST(NativeValidatedArchiveExport,BranchStoppedSameBytesAndIndependentReplay) {
    (void)ActualRecoveryPackage<NNeuronTimeLearnerBranch>(false,false,false,true);
}
TEST(NativeValidatedArchiveExport,ClassicCompletedSameBytesAndIndependentReplay) {
    (void)ActualRecoveryPackage<NNeuronTimeLearner>(false,true,false,true);
}
TEST(NativeValidatedArchiveExport,BranchCompletedSameBytesAndIndependentReplay) {
    (void)ActualRecoveryPackage<NNeuronTimeLearnerBranch>(false,true,false,true);
}

namespace {
template<class Owner> void RecoveryConsoleArtifact(bool completed) {
    const auto source=ActualRecoveryPackage<Owner>(false,completed);
    QTemporaryDir temporary;ASSERT_TRUE(temporary.isValid());QString output=temporary.path();
    if(const auto root=std::getenv("TIMELEARNER_COMPOSITE_OUTPUT"))
        output=QString::fromLocal8Bit(root)+"/"+QString::fromStdString(RecoveryPackageDirectory())+"/console-artifacts";
    QJsonArray artifacts;
    const auto publication=NmsdkWorker::PublishCheckedNativeCompositeArchive(output,source.package,artifacts);
    const auto descriptor=publication.Descriptor();
    ASSERT_TRUE(descriptor.isObject());
    const auto archive=source.package["measurement_archive"].toObject();
    const auto counters=archive["counters"].toObject()["attempt"].toObject();
    const auto raw=std::size_t(counters["native_probes"].toDouble());
    const auto frames=std::size_t(counters["sampled_frames"].toDouble());
    const auto configuration=DecodeConfiguredNativeTraining(source.package["configuration"].toObject());
    const auto resolver=[&](const QString& path){return CompositeFile(output,path);};
    EXPECT_NO_THROW(DecodeNativeCompositeTrainingArchive(archive,resolver));
    artifacts.append(NmsdkWorker::Write(output,completed?"train_learned_state.json":"train_stopped_state.json",source.package));
    artifacts.append(NmsdkWorker::Write(output,completed?"train_learned_summary.json":"train_stopped_summary.json",source.summary));
    for(int base=1;base<=2;++base) {
        // These are explicit wrapper test arguments, not execution counters
        // claimed to have been observed by an external Console process.
        const QJsonObject original{{"kind","timelearner_native_training_execution"},{"schema_version",base},
            {"execution","completed"},{"model_revision",source.package["model_revision"]}};
        const auto wire=NmsdkWorker::WrapConfiguredNativeExecution(configuration,original,source.package,descriptor,
            source.package["model_revision"],raw,frames);
        const auto shared=NmsdkWorker::WrapConfiguredNativeExecution(configuration,original,source.package,descriptor,
            source.package["model_revision"],raw,frames,false,&publication);
        EXPECT_EQ(shared,wire); // Byte-identical signed wire to the independent full replay.
        auto changed=source.package;changed["training_outcome"]="receipt-test-change";RebindPortable(changed);
        EXPECT_THROW(NmsdkWorker::WrapConfiguredNativeExecution(configuration,original,changed,descriptor,
                changed["model_revision"],raw,frames,false,&publication),std::invalid_argument);
        auto wrongDescriptor=descriptor.toObject();wrongDescriptor["sha256"]=QString(64,QLatin1Char('0'));
        EXPECT_THROW(NmsdkWorker::WrapConfiguredNativeExecution(configuration,original,source.package,wrongDescriptor,
            source.package["model_revision"],raw,frames,false,&publication),std::invalid_argument);
        EXPECT_EQ(original["schema_version"],QJsonValue(base));EXPECT_EQ(wire["schema_version"],QJsonValue(5));
        EXPECT_EQ(wire["base_schema_version"],QJsonValue(base));
        EXPECT_EQ(wire["recovery_ledger_sha256"],source.package["recovery_ledger"].toObject()["sha256"]);
        EXPECT_EQ(wire["recovery_delivery_count"],QJsonValue(source.package["recovery_ledger"].toObject()["deliveries"].toArray().size()));
        EXPECT_EQ(wire["composite_counters"].toObject()["attempt"],QJsonValue(counters));
        EXPECT_EQ(ParseStrictNativeJsonObject(QJsonDocument(wire).toJson(QJsonDocument::Compact).toStdString()),wire);
        NmsdkWorker::Write(output,QString("wrapper-base%1.json").arg(base),wire);
    }
    NmsdkWorker::Write(output,"wrapper-scope.json",{{"actual_console_process_executed",false},
        {"execution_counters_are_test_arguments",true},{"scientific_verdict",QJsonValue(QJsonValue::Null)}});
}
void RecoveryPreSourceExecution(bool preflight) {
    const auto source=ActualRecoveryPackage<NNeuronTimeLearner>().package;
    const auto configuration=DecodeConfiguredNativeTraining(source["configuration"].toObject());
    for(int base=1;base<=2;++base) {
        const QJsonObject original{{"kind",preflight?"timelearner_native_preflight_execution":"timelearner_native_training_execution"},
            {"schema_version",base},{"execution",preflight?"completed":"training_start_failed"},{"model_revision","actual-initial-model"}};
        const auto wire=NmsdkWorker::WrapConfiguredNativeExecution(configuration,original,{},QJsonValue(QJsonValue::Null),"actual-initial-model",0,0,preflight);
        EXPECT_EQ(wire["schema_version"],QJsonValue(5));EXPECT_EQ(wire["base_schema_version"],QJsonValue(base));
        EXPECT_TRUE(wire["recovery_ledger_sha256"].isNull());EXPECT_TRUE(wire["recovery_delivery_count"].isNull());
        EXPECT_TRUE(wire["source_origin"].isNull());EXPECT_TRUE(wire["measurement_archive"].isNull());
        const auto counters=wire["composite_counters"].toObject();
        if(preflight)EXPECT_EQ(counters["attempt"].toObject()["logical_groups"],QJsonValue(0));
        else EXPECT_TRUE(counters["attempt"].isNull());
        SavePortableObject(RecoveryPackageDirectory().c_str(),(std::string(preflight?"preflight":"start-failure")+"-base"+std::to_string(base)+".json").c_str(),wire);
    }
}
}
TEST(NativeRecoveryConsoleArtifact,ClassicStoppedPublicationAndExecution5){RecoveryConsoleArtifact<NNeuronTimeLearner>(false);}
TEST(NativeRecoveryConsoleArtifact,BranchStoppedPublicationAndExecution5){RecoveryConsoleArtifact<NNeuronTimeLearnerBranch>(false);}
TEST(NativeRecoveryConsoleArtifact,ClassicCompletedPublicationAndExecution5){RecoveryConsoleArtifact<NNeuronTimeLearner>(true);}
TEST(NativeRecoveryConsoleArtifact,BranchCompletedPublicationAndExecution5){RecoveryConsoleArtifact<NNeuronTimeLearnerBranch>(true);}
TEST(NativeRecoveryConsoleArtifact,Preflight5KeepsNullLedgerAndKnownZeroCounters){RecoveryPreSourceExecution(true);}
TEST(NativeRecoveryConsoleArtifact,BeforeSourceFailure5DoesNotInventLedger){RecoveryPreSourceExecution(false);}
TEST(NativeRecoveryConsoleArtifact,RehashedForeignLedgerRejectedBeforeAnyPublication) {
    auto package=ActualRecoveryPackage<NNeuronTimeLearner>().package;
    auto ledger=package["recovery_ledger"].toObject();ledger["source_origin"]=QString(64,QLatin1Char('0'));RebindPortable(ledger);
    package["recovery_ledger"]=ledger;auto neuron=package["neuron"].toObject();auto metadata=neuron["metadata"].toObject();
    metadata["recovery_ledger_sha256"]=ledger["sha256"];neuron["metadata"]=metadata;RebindPortable(neuron);
    package["neuron"]=neuron;RebindPortable(package);
    QTemporaryDir temporary;ASSERT_TRUE(temporary.isValid());QJsonArray artifacts;
    EXPECT_THROW(NmsdkWorker::PublishNativeCompositeArchive(temporary.path(),package,artifacts),std::invalid_argument);
    EXPECT_TRUE(artifacts.isEmpty());EXPECT_FALSE(QFileInfo::exists(temporary.path()+"/composite-measurements"));
}

#if defined(NMSDK_RECORDED_MODEL_INPUT_TESTS)
namespace {
QJsonObject RecordedRecoveryInput(bool branch) {
    const char* output=std::getenv("TIMELEARNER_EXECUTION_OUTPUT");
    Require(output && *output,"recorded_model_requires_owned_native_output");
    QFile file(QDir(QString::fromLocal8Bit(output)).filePath(branch?
        "../native-inputs/branch-recorded-model.qz":"../native-inputs/classic-recorded-model.qz"));
    Require(file.open(QIODevice::ReadOnly) && file.size()>4 && file.size()<=64*1024*1024,
        "recorded_model_input_missing_or_oversize");
    const auto packed=file.readAll();const auto expected=branch?192607805u:175521654u;
    const auto* bytes=reinterpret_cast<const unsigned char*>(packed.constData());
    const auto declared=(unsigned(bytes[0])<<24)|(unsigned(bytes[1])<<16)|(unsigned(bytes[2])<<8)|unsigned(bytes[3]);
    Require(declared==expected,"recorded_model_compressed_size_header");
    const auto raw=qUncompress(packed);Require(raw.size()==int(expected),"recorded_model_raw_size");
    const auto sha=branch?"d10368eb17016819387daf4ee614bddffda46dbe774c440109fa741e222308d9":
        "6107b4b0762ae2d5247bc2356a8fb533d872af2f0aafeb972783aeb85555a078";
    Require(QCryptographicHash::hash(raw,QCryptographicHash::Sha256).toHex()==QByteArray(sha),"recorded_model_raw_sha256");
    QJsonParseError error;const auto document=QJsonDocument::fromJson(raw,&error);
    Require(error.error==QJsonParseError::NoError && document.isObject(),"recorded_model_json");
    return document.object();
}
template<class Owner> void RecordedRecoveryRoundtrip() {
    constexpr bool branch=NativeCompositeFixture<Owner>::branch;
    const double readStart=Wall();const auto source=RecordedRecoveryInput(branch);const double readSeconds=Wall()-readStart;
    ASSERT_EQ(source["schema_version"],QJsonValue(7));ASSERT_TRUE(source["certificate"].isNull());
    ASSERT_EQ(source["training_outcome"],QJsonValue(branch?"budget_exhausted":"invalid_observation"));
    const auto implementation=source["implementation_id"].toString().toStdString();
    QJsonObject exported,summary;std::vector<NativeProbeSample> before,after;
    double firstImport=0.,exportSeconds=0.,summarySeconds=0.,secondImport=0.;
    {
        NativeCompositeFixture<Owner> f;f.attempt.reset();f.owner->IsNeedToTrain=false;
        double start=Wall();const auto imported=f.owner->ImportNativeLearnedState(source,implementation);firstImport=Wall()-start;
        ASSERT_EQ(imported.status,NativeModelBuildStatus::Adopted)<<imported.reason;
        f.owner->Build();f.owner->Init();ASSERT_TRUE(f.owner->IsReady());ASSERT_TRUE(f.owner->IsInit());
        ASSERT_EQ(f.Revision(),source["model_revision"].toString().toStdString());
        const auto& service=f.owner->NativeTrainingController();ASSERT_EQ(service.State(),NativeTrainingState::Finished);
        ASSERT_TRUE(service.HasDetachedCompositeBoundary());EXPECT_FALSE(service.Search());EXPECT_FALSE(service.Certificate());
        ASSERT_EQ(f.owner->ReadNativeParameters().size(),4u);
        start=Wall();exported=f.owner->ExportNativeLearnedState(implementation);exportSeconds=Wall()-start;
        EXPECT_EQ(NmsdkTests::LearnedStateComparisonView(exported),NmsdkTests::LearnedStateComparisonView(source));
        start=Wall();summary=EncodeNativeTrainingState(service,f.Revision(),f.owner->ReadNativeParameters());summarySeconds=Wall()-start;
        EXPECT_EQ(summary["schema_version"],QJsonValue(8));
        EXPECT_EQ(summary["recovery_ledger"],exported["recovery_ledger"]);
        EXPECT_EQ(NmsdkTests::RecoveryLedgerComparisonView(summary["recovery_ledger"].toObject(),exported["measurement_archive"].toObject()),
            NmsdkTests::RecoveryLedgerComparisonView(source["recovery_ledger"].toObject(),source["measurement_archive"].toObject()));
        EXPECT_EQ(summary["search_history_retained"],QJsonValue(false));EXPECT_EQ(summary["contains_controller_checkpoint"],QJsonValue(false));
        before=RecoveryBoundaryResponse(f);EXPECT_EQ(f.Revision(),source["model_revision"].toString().toStdString());
    }
    {
        NativeCompositeFixture<Owner> f;f.attempt.reset();f.owner->IsNeedToTrain=false;
        const double start=Wall();const auto imported=f.owner->ImportNativeLearnedState(exported,implementation);secondImport=Wall()-start;
        ASSERT_EQ(imported.status,NativeModelBuildStatus::Adopted)<<imported.reason;
        f.owner->Build();f.owner->Init();ASSERT_TRUE(f.owner->IsReady());ASSERT_TRUE(f.owner->IsInit());
        ASSERT_EQ(f.Revision(),source["model_revision"].toString().toStdString());
        EXPECT_FALSE(f.owner->NativeTrainingController().Search());EXPECT_FALSE(f.owner->IsNeedToTrain.GetData());
        after=RecoveryBoundaryResponse(f);EXPECT_EQ(f.Revision(),source["model_revision"].toString().toStdString());
    }
    ASSERT_FALSE(before.empty());ASSERT_EQ(before.size(),after.size());
    ASSERT_FALSE(before.front().potentials.empty());
    std::size_t stimulusEdges=0;bool previousStimulus=false;double maximumExcursion=0.;
    for(std::size_t i=0;i<before.size();++i) {
        ASSERT_TRUE(std::isfinite(before[i].time));ASSERT_TRUE(std::isfinite(after[i].time));
        ASSERT_TRUE(std::isfinite(before[i].stimulus));ASSERT_TRUE(std::isfinite(after[i].stimulus));
        const bool stimulus=before[i].stimulus>0.;if(stimulus && !previousStimulus)++stimulusEdges;previousStimulus=stimulus;
        EXPECT_NEAR(before[i].time-before.front().time,after[i].time-after.front().time,5e-10);
        EXPECT_DOUBLE_EQ(before[i].stimulus,after[i].stimulus);ASSERT_EQ(before[i].potentials.size(),after[i].potentials.size());
        ASSERT_EQ(before[i].potentials.size(),before.front().potentials.size());
        for(std::size_t j=0;j<before[i].potentials.size();++j) {
            ASSERT_TRUE(std::isfinite(before[i].potentials[j]));ASSERT_TRUE(std::isfinite(after[i].potentials[j]));
            maximumExcursion=std::max(maximumExcursion,std::abs(before[i].potentials[j]-before.front().potentials[j]));
            EXPECT_NEAR(before[i].potentials[j],after[i].potentials[j],1e-12);
        }
    }
    EXPECT_EQ(stimulusEdges,4u);EXPECT_GT(maximumExcursion,1e-6);
    const char* output=std::getenv("TIMELEARNER_COMPOSITE_OUTPUT");Require(output && *output,"recorded_model_output_missing");
    const auto directory=QDir(QString::fromLocal8Bit(output)).filePath(QString::fromStdString(RecoveryPackageDirectory()));
    Require(QDir().mkpath(directory),"recorded_model_output_directory");
    QSaveFile file(QDir(directory).filePath("roundtrip-package.json.qz"));Require(file.open(QIODevice::WriteOnly),"recorded_model_output_open");
    const auto raw=QJsonDocument(exported).toJson(QJsonDocument::Compact);const auto packed=qCompress(raw,9);
    Require(file.write(packed)==packed.size() && file.commit(),"recorded_model_output_write");
    SavePortableObject(RecoveryPackageDirectory().c_str(),"roundtrip-summary.json",summary);
    SaveRecoveryResponse("response-before.json",before);SaveRecoveryResponse("response-after.json",after);
    SavePortableObject(RecoveryPackageDirectory().c_str(),"phase-times.json",{
        {"read_decompress_parse_seconds",readSeconds},{"first_import_seconds",firstImport},{"export_seconds",exportSeconds},
        {"summary_seconds",summarySeconds},{"second_import_seconds",secondImport},
        {"model_revision",source["model_revision"]},{"training_outcome",source["training_outcome"]},
        {"source_package_sha256",source["sha256"]},{"exported_package_sha256",exported["sha256"]},
        {"actual_stimulus_edges",double(stimulusEdges)},{"maximum_soma_excursion",maximumExcursion},
        {"exported_raw_bytes",double(raw.size())},{"exported_raw_sha256",QString::fromLatin1(QCryptographicHash::hash(raw,QCryptographicHash::Sha256).toHex())},
        {"cold_training_replayed",false},{"controller_checkpoint_restored",false},{"scientific_verdict",QJsonValue(QJsonValue::Null)}});
}
}
TEST(NativeRecordedRecoveryArchive,ClassicFullDomainN4Roundtrip){RecordedRecoveryRoundtrip<NNeuronTimeLearner>();}
TEST(NativeRecordedRecoveryArchive,BranchFullDomainN4Roundtrip){RecordedRecoveryRoundtrip<NNeuronTimeLearnerBranch>();}
#endif

namespace {
QJsonObject TerminalColdConsoleJob(ConfiguredNativeTraining configuration,const QJsonObject& profile) {
    configuration.runId+="/fresh-public-cold9";
    const auto encoded=EncodeConfiguredNativeTraining(configuration);
    if(encoded.value("schema_version")!=QJsonValue(9))throw std::invalid_argument("terminal_console_fixture_requires_cold9");
    return NmsdkWorker::Signed({{"kind","timelearner_native_training_job"},{"schema_version",1},
        {"owner_class",configuration.model.branch?"NNeuronTimeLearnerBranch":"NNeuronTimeLearner"},
        {"implementation_id",CompositePackageImplementation},{"configuration",encoded},{"profile_archives",QJsonArray{profile}},
        {"optional_modes",QJsonObject{{"sync_capacitance_trim",0},{"post_train_tuning",false},{"auto_calibrate_threshold",false}}},
        {"calculate_mode",1},{"structure_build_mode",1},
        {"maximum_model_ticks",std::ceil((configuration.maximumModelSeconds+configuration.duration+1.)*configuration.model.frequencyHz)}});
}
template<class Owner> void NativeTerminalCompositePackage(bool window,bool n0,bool completed,bool configured=false,bool recovery=false)
{
    NativeCompositeFixture<Owner> f(2000,false,64,false,n0);f.owner->ControllerVersion.SetDataDirect(2);
    // Existing fixed-geometry transport control. The broad .2 case exercises
    // an unchanged completed certificate; .02 is the original scientific sync
    // default and must remain an honestly stopped/no-certificate boundary.
    auto plan=window?ActualWindowServicePlan(f,completed?.2:.02,false):ServicePlan(f,completed?.2:.02);
    plan.search.normalization=f.modelSpec.normalization;plan.search.bounds.clear();
    for(const auto& p:f.owner->ReadNativeParameters())plan.search.bounds.push_back({p.length,p.length,p.synapses,p.synapses,p.resistance,p.resistance});
    plan.search.maximumCandidatesPerInput=1;plan.search.maximumSweeps=1;plan.search.n0CandidateRepeats=1;
    if(recovery) {
        ASSERT_TRUE(window);
        plan.search.invalidMeasurementRecovery=InvalidMeasurementRecovery::AdvanceRejectedCandidateWindow;
        plan.search.maximumInvalidObservations=2;
    }
    plan.terminalSelection=NativeTerminalSelectionPolicy{configured?7.25:30.};
    const auto coldConfiguration=window?CaptureCandidateWindowInitialConfiguration(f.modelSpec,plan,f.owner->ReadNativeParameters(),0.):
        CaptureCompositeInitialConfiguration(f.modelSpec,plan,f.owner->ReadNativeParameters(),0.);
    if(configured) {
        const auto encoded=EncodeConfiguredNativeTraining(coldConfiguration);ASSERT_EQ(encoded.value("schema_version"),QJsonValue(9));
        f.attempt.reset();f.owner->IsNeedToTrain=false;
        f.owner->ControllerConfiguration=QJsonDocument(encoded).toJson(QJsonDocument::Compact).toStdString();
        f.owner->Build();f.model->Init();f.model->Reset();ASSERT_TRUE(f.owner->ConfiguredModelInitialized.GetData());
        ASSERT_TRUE(f.owner->IsReady() && f.owner->IsInit());f.owner->IsNeedToTrain=true;
        // Start through the ordinary configured owner tick, not Begin(plan).
    }else ServiceStart(f,plan);
    ServiceTicks(f);
    const auto& service=f.owner->NativeTrainingController();
    ASSERT_EQ(service.State(),NativeTrainingState::Finished)<<service.Reason();
    ASSERT_EQ(service.Outcome(),completed?TrainingStatus::Exact:TrainingStatus::BudgetExhausted)<<service.Reason();
    ASSERT_TRUE(service.Plan().terminalSelection);
    EXPECT_DOUBLE_EQ(service.Plan().terminalSelection->maximumWallSeconds,configured?7.25:30.);
    EXPECT_EQ(bool(service.Certificate()),completed);
    QTemporaryDir savedModelDirectory;ASSERT_TRUE(savedModelDirectory.isValid());std::size_t deliveries=0;
    const auto exported=f.owner->ExportNativeLearnedBoundary(CompositePackageImplementation,[&](const QJsonObject& ready) {
        ++deliveries;NmsdkWorker::WriteStaged(savedModelDirectory.path(),"closed-model.json",ready);
    });const auto& package=exported.learnedState;
    EXPECT_EQ(deliveries,1u);
    const auto savedModelPath=QDir(savedModelDirectory.path()).filePath("closed-model.json");
    EXPECT_EQ(NmsdkWorker::ReadDocument(savedModelPath),package);
    EXPECT_FALSE(QFile::exists(savedModelPath+".pending"));
    // An interrupted downstream step leaves an importable closed model,
    // but never an invented execution completion marker.
    QTemporaryDir interruptedDirectory;ASSERT_TRUE(interruptedDirectory.isValid());
    EXPECT_THROW(f.owner->ExportNativeLearnedBoundary(CompositePackageImplementation,[&](const QJsonObject& ready) {
        NmsdkWorker::WriteStaged(interruptedDirectory.path(),"closed-model.json",ready);
        throw std::runtime_error("fixture_after_state_delivery");
    }),std::runtime_error);
    EXPECT_EQ(NmsdkWorker::ReadDocument(QDir(interruptedDirectory.path()).filePath("closed-model.json")),package);
    EXPECT_FALSE(QFile::exists(QDir(interruptedDirectory.path()).filePath("execution.json")));
    EXPECT_THROW(NmsdkWorker::WriteStaged(savedModelDirectory.path(),"closed-model.json",QJsonObject{}),std::invalid_argument);
    EXPECT_EQ(NmsdkWorker::ReadDocument(savedModelPath),package);
    // Compare the shared checked export against the independent public summary
    // path. Reusing evidence must preserve every field, not merely its digest.
    EXPECT_EQ(exported.summary,EncodeNativeTrainingState(service,f.Revision(),f.owner->ReadNativeParameters()));
    ASSERT_EQ(package.value("schema_version"),QJsonValue(8));EXPECT_EQ(exported.summary.value("schema_version"),QJsonValue(9));
    const auto historicalSummary=exported.summary.value("historical_summary").toObject();ASSERT_FALSE(historicalSummary.isEmpty());
    const auto historicalState=package.value("historical_state").toObject();
    if(historicalState.value("configuration").toObject().value("schema_version")==QJsonValue(9))
        EXPECT_THROW(PrepareNativeLearnedState(historicalState,f.storage,f.environment,CompositePackageImplementation),std::invalid_argument);
    EXPECT_EQ(historicalSummary.value("model_epoch"),historicalState.value("model_epoch"));
    EXPECT_EQ(historicalSummary.value("actual_model_revision"),historicalState.value("model_revision"));
    EXPECT_EQ(historicalSummary.value("actual_parameters"),historicalState.value("trained_inputs"));
    EXPECT_EQ(package.value("historical_state").toObject().value("schema_version"),QJsonValue(window?(recovery?7:6):5));
    if(recovery) {
        EXPECT_EQ(historicalSummary.value("schema_version"),QJsonValue(8));
        EXPECT_EQ(historicalSummary.value("recovery_ledger"),historicalState.value("recovery_ledger"));
    }
    EXPECT_EQ(package.value("certificate").isNull(),!completed);
    const auto name=std::string(configured?"configured9-":"")+(NativeCompositeFixture<Owner>::branch?"branch":"classic")+"-terminal-"+(recovery?"recovery5":window?"window5":"fixed4")+
        (n0?"-N0":"-N1")+(completed?"-completed":"-stopped");
    QTemporaryDir publicationDirectory;ASSERT_TRUE(publicationDirectory.isValid());QJsonArray publishedArtifacts;
    const auto publication=NmsdkWorker::PublishCheckedNativeCompositeArchive(publicationDirectory.path(),package,publishedArtifacts);
    ASSERT_TRUE(publication.Descriptor().isObject());
    EXPECT_EQ(publication.RecoveryDeliveries(package,publication.Descriptor()),0u);
    const auto descriptor=publication.Descriptor().toObject();
    QFile publishedIndex(QDir(publicationDirectory.path()).filePath(descriptor.value("path").toString()));
    ASSERT_TRUE(publishedIndex.open(QIODevice::ReadOnly));
    EXPECT_EQ(QJsonDocument::fromJson(publishedIndex.readAll()).object(),historicalState.value("measurement_archive").toObject());
    auto substituted=package;substituted["model_revision"]="other-actual-model";substituted.remove("sha256");
    substituted["sha256"]=NmsdkTools::CanonicalModelDataSha256(substituted);
    EXPECT_THROW(publication.RecoveryDeliveries(substituted,publication.Descriptor()),std::invalid_argument);
    EXPECT_THROW(publication.RecoveryDeliveries(historicalState,publication.Descriptor()),std::invalid_argument);
    if(configured) {
        const QJsonObject base{{"kind","timelearner_native_training_execution"},{"schema_version",1},
            {"execution","completed"},{"model_revision",package.value("model_revision")}};
        const auto wire=NmsdkWorker::WrapConfiguredNativeExecution(coldConfiguration,base,package,publication.Descriptor(),
            package.value("model_revision"),service.CompositeNativeProbes(),service.CompositeSampledFrames(),false,&publication);
        EXPECT_EQ(wire.value("schema_version"),QJsonValue(6));EXPECT_EQ(wire.value("base_schema_version"),QJsonValue(1));
        EXPECT_EQ(wire.value("terminal_selection"),package.value("terminal_policy"));
        const auto boundary=wire.value("terminal_boundary").toObject();
        EXPECT_EQ(boundary.value("actual_model_epoch"),package.value("model_epoch"));
        EXPECT_EQ(boundary.value("historical_model_epoch"),historicalState.value("model_epoch"));
        EXPECT_EQ(boundary.value("historical_package_sha256"),historicalState.value("sha256"));
        EXPECT_EQ(wire.value("source_measurements").toObject().value("measurement_archive"),publication.Descriptor());
        EXPECT_THROW(NmsdkWorker::WrapConfiguredNativeExecution(coldConfiguration,base,package,publication.Descriptor(),
            "other-model",0,0,false,&publication),std::invalid_argument);
        auto wrongPolicy=coldConfiguration;wrongPolicy.terminalSelection->maximumWallSeconds+=.125;
        EXPECT_THROW(NmsdkWorker::WrapConfiguredNativeExecution(wrongPolicy,base,package,publication.Descriptor(),
            package.value("model_revision"),0,0,false,&publication),std::invalid_argument);
        SavePortableObject(name.c_str(),"terminal-execution6-writer.json",wire);
        SavePortableObject(name.c_str(),"cold9-job.json",TerminalColdConsoleJob(coldConfiguration,historicalState.value("neuron").toObject()));
    }
    SavePortableObject(name.c_str(),"terminal-state8.json",package);SavePortableObject(name.c_str(),"terminal-summary9.json",exported.summary);
    const auto test=::testing::UnitTest::GetInstance()->current_test_info();ASSERT_TRUE(test);
    SavePortableObject(name.c_str(),configured?"configuration9-case.json":"terminal-case.json",{{"kind",configured?"native_configured_terminal_case":"native_terminal_portable_case"},{"schema_version",1},
        {"test_id",QString::fromStdString(std::string(test->test_suite_name())+"/"+test->name())},
        {"package","terminal-state8.json"},{"summary","terminal-summary9.json"},
        {"primary_prefix",QJsonValue(QJsonValue::Null)},{"warm_folder",QJsonValue(QJsonValue::Null)}});
    if(configured) {
        NmsdkTests::CheckTerminalPhysicalDataTransfer<Owner>(f,plan,package,[&](const QJsonObject& evidence) {
            SavePortableObject(name.c_str(),"terminal-physical-data.json",evidence);
        });
        ASSERT_FALSE(::testing::Test::HasFatalFailure());
    }
    const auto epoch=service.ModelEpoch(),transcriptEpoch=service.TranscriptModelEpoch();const auto revision=f.Revision();
    const auto referenceIds=service.CompositeReferenceGroupIds();const auto clock=f.Time();
    auto prepared=PrepareNativeLearnedState(package,f.storage,f.environment,CompositePackageImplementation);
    EXPECT_EQ(f.Time(),clock);EXPECT_FALSE(prepared->service.Search());EXPECT_EQ(bool(prepared->service.Certificate()),completed);
    EXPECT_EQ(prepared->modelRevision,revision);EXPECT_EQ(prepared->service.ModelEpoch(),epoch);EXPECT_EQ(prepared->service.TranscriptModelEpoch(),transcriptEpoch);
    EXPECT_EQ(prepared->service.CompositeReferenceGroupIds(),referenceIds);
    const auto imported=f.owner->ImportNativeLearnedState(package,CompositePackageImplementation);
    ASSERT_EQ(imported.status,NativeModelBuildStatus::Adopted)<<imported.reason;
    EXPECT_EQ(f.Revision(),revision);EXPECT_FALSE(f.owner->IsNeedToTrain.GetData());EXPECT_FALSE(f.owner->NativeTrainingController().Search());
    const auto again=f.owner->ExportNativeLearnedBoundary(CompositePackageImplementation);
    EXPECT_EQ(again.learnedState.value("schema_version"),QJsonValue(8));EXPECT_EQ(again.learnedState.value("terminal_event"),package.value("terminal_event"));
    EXPECT_EQ(again.learnedState.value("terminal_journal"),package.value("terminal_journal"));
    EXPECT_EQ(again.learnedState.value("model_revision"),package.value("model_revision"));EXPECT_EQ(again.learnedState.value("model_epoch"),package.value("model_epoch"));
    EXPECT_EQ(again.learnedState.value("certificate"),package.value("certificate"));
    if(!completed) {
        auto warm=plan;warm.search.runId=name+"/warm";
        f.owner->Build();f.model->Init();f.model->Reset();
        ASSERT_TRUE(f.owner->IsReady() && f.owner->IsInit());EXPECT_EQ(f.Revision(),revision);
        f.owner->IsNeedToTrain=true;f.owner->BeginNativeTraining(warm);
        ASSERT_TRUE(f.owner->NativeTrainingController().State()==NativeTrainingState::CapturingReferences ||
            f.owner->NativeTrainingController().State()==NativeTrainingState::Searching)<<f.owner->NativeTrainingController().Reason();
        // Continue through a real, consumed current-attempt measurement before
        // stopping. An immediate Start/Stop cannot establish that the old
        // journal primary survives alongside newly collected native data.
        const auto warmAttempt=f.owner->NativeTrainingController().Configuration().runId;
        bool consumedWarmMeasurement=false;
        ServiceTicks(f,[&]{
            if(consumedWarmMeasurement)return;
            const auto& records=f.owner->NativeTrainingController().CompositeMeasurements();
            consumedWarmMeasurement=std::any_of(records.begin(),records.end(),[&](const auto& r){
                return r.attemptId==warmAttempt && r.consumed;
            });
            if(consumedWarmMeasurement)f.owner->IsNeedToTrain=false;
        });
        ASSERT_TRUE(consumedWarmMeasurement);
        ASSERT_EQ(f.owner->NativeTrainingController().Outcome(),TrainingStatus::ExternalStop);
        const auto next=f.owner->ExportNativeLearnedBoundary(CompositePackageImplementation);
        EXPECT_EQ(next.learnedState.value("terminal_journal"),package.value("terminal_journal"));
        EXPECT_EQ(next.learnedState.value("model_revision"),package.value("model_revision"));
        EXPECT_EQ(next.learnedState.value("model_epoch"),package.value("model_epoch"));
        EXPECT_EQ(next.learnedState.value("session_attempt").toDouble(),package.value("session_attempt").toDouble()+1.);
        auto replay=PrepareNativeLearnedState(next.learnedState,f.storage,f.environment,CompositePackageImplementation);
        EXPECT_EQ(replay->service.State(),NativeTrainingState::Finished);EXPECT_FALSE(replay->service.Search());
        SavePortableObject(name.c_str(),"terminal-warm-state8.json",next.learnedState);
        SavePortableObject(name.c_str(),"terminal-warm-summary9.json",next.summary);
    }
}
}
TEST(NativeTerminalCompositePackage,ClassicFixedN0Stopped){NativeTerminalCompositePackage<NNeuronTimeLearner>(false,true,false);}
TEST(NativeTerminalCompositePackage,BranchFixedN0Stopped){NativeTerminalCompositePackage<NNeuronTimeLearnerBranch>(false,true,false);}
TEST(NativeTerminalCompositePackage,ClassicFixedN1Stopped){NativeTerminalCompositePackage<NNeuronTimeLearner>(false,false,false);}
TEST(NativeTerminalCompositePackage,BranchFixedN1Stopped){NativeTerminalCompositePackage<NNeuronTimeLearnerBranch>(false,false,false);}
TEST(NativeTerminalCompositePackage,ClassicWindowN0Stopped){NativeTerminalCompositePackage<NNeuronTimeLearner>(true,true,false);}
TEST(NativeTerminalCompositePackage,BranchWindowN0Stopped){NativeTerminalCompositePackage<NNeuronTimeLearnerBranch>(true,true,false);}
TEST(NativeTerminalCompositePackage,ClassicWindowN1Stopped){NativeTerminalCompositePackage<NNeuronTimeLearner>(true,false,false);}
TEST(NativeTerminalCompositePackage,BranchWindowN1Stopped){NativeTerminalCompositePackage<NNeuronTimeLearnerBranch>(true,false,false);}
TEST(NativeTerminalCompositePackage,ClassicFixedCompletedWithoutTransition){NativeTerminalCompositePackage<NNeuronTimeLearner>(false,true,true);}
TEST(NativeTerminalCompositePackage,BranchFixedCompletedWithoutTransition){NativeTerminalCompositePackage<NNeuronTimeLearnerBranch>(false,true,true);}
TEST(NativeTerminalCompositePackage,ClassicWindowCompletedWithoutTransition){NativeTerminalCompositePackage<NNeuronTimeLearner>(true,true,true);}
TEST(NativeTerminalCompositePackage,BranchWindowCompletedWithoutTransition){NativeTerminalCompositePackage<NNeuronTimeLearnerBranch>(true,true,true);}

namespace {
template<class Owner> void ActualCompositeTerminalRestore(bool window,bool n0)
{
    NativeCompositeFixture<Owner> f(2000,false,64,false,n0);f.owner->ControllerVersion.SetDataDirect(2);
    auto plan=window?ActualWindowServicePlan(f,.02,false):ServicePlan(f,.02);
    plan.search.normalization=f.modelSpec.normalization;plan.search.maximumCandidatesPerInput=2;
    plan.search.maximumSweeps=1;plan.search.n0CandidateRepeats=1;
    plan.search.bounds[0].minimumLength=2;plan.search.bounds[0].maximumLength=3;
    plan.terminalSelection=NativeTerminalSelectionPolicy{30.};
    // Two references plus a candidate/anchor pair, each with N+2 actual raw
    // trials. Allow bounded scheduler gaps, then stop inside the NEXT group.
    // This uses the real model clock, independent of machine/serialization
    // speed. No synthetic observation, manual physical edit or forged clock.
    const auto rawPerGroup=plan.protocol.inputs.size()+2;
    plan.maximumModelSeconds=double(plan.protocol.inputs.size()+2)*double(rawPerGroup)*
        (plan.probe.specification.end+8./f.frequency)+plan.probe.specification.end/2.;
    ASSERT_GE(plan.maximumModelSeconds,plan.composite->maximumGroupModelSeconds);
    const auto name=std::string(NativeCompositeFixture<Owner>::branch?"branch":"classic")+
        "-terminal-actual-"+(window?"window5":"fixed4")+(n0?"-N0":"-N1");
    const auto coldConfiguration=window?CaptureCandidateWindowInitialConfiguration(f.modelSpec,plan,f.owner->ReadNativeParameters(),0.):
        CaptureCompositeInitialConfiguration(f.modelSpec,plan,f.owner->ReadNativeParameters(),0.);
    std::shared_ptr<const NativeMeasuredTrainingBoundary> selected;
    QJsonObject unmeasured,unmeasuredDataset;std::vector<InputParameters> unmeasuredParameters;
    std::size_t unmeasuredEpoch=0;bool sawUnmeasuredEdit=false,sawFinalizing=false;
    ServiceStart(f,plan);
    ServiceTicks(f,[&]{
        const auto& service=f.owner->NativeTrainingController();
        if(service.SelectedNativeBoundary())selected=service.SelectedNativeBoundary();
        if(!sawUnmeasuredEdit && selected && service.State()==NativeTrainingState::Searching &&
            service.ModelEpoch()>selected->Selection().candidate.modelEpoch &&
            f.Revision()!=selected->NeuronIdentity().value("sha256").toString().toStdString())sawUnmeasuredEdit=true;
        if(service.State()==NativeTrainingState::Finalizing) {
            sawFinalizing=true;unmeasuredEpoch=service.ModelEpoch();unmeasuredParameters=f.owner->ReadNativeParameters();
            auto neuron=f.owner->template GetComponentL<NPulseNeuron>("Neuron",true);
            auto generator=f.owner->template GetComponentL<NPulseGeneratorTransit>("DatasetMatrix.Generator1",true);
            unmeasured=NmsdkTools::IdentifyModel(neuron.Get(),{{&generator->Output,"burst"}});
            unmeasuredDataset=NmsdkTools::IdentifyModel(f.owner->template GetComponentL<NDatasetMatrix>("DatasetMatrix",true).Get());
        }
    });
    const auto& service=f.owner->NativeTrainingController();
    SavePortableObject(name.c_str(),"restore-precondition.json",{{"kind","native_actual_composite_restore_precondition"},{"schema_version",1},
        {"observed_unmeasured_edit",sawUnmeasuredEdit},{"observed_finalizing",sawFinalizing},
        {"model_time_budget",plan.maximumModelSeconds},{"wall_time_budget",plan.maximumWallSeconds},
        {"state",NativeTrainingStateName(service.State())},{"outcome",TrainingStatusName(service.Outcome())},
        {"reason",QString::fromStdString(service.Reason())},{"terminal_event",service.TerminalSelectionEvent()},
        {"scientific_verdict",QJsonValue(QJsonValue::Null)}});
    ASSERT_TRUE(sawUnmeasuredEdit);ASSERT_TRUE(sawFinalizing);ASSERT_TRUE(selected);
    ASSERT_EQ(service.State(),NativeTrainingState::Finished)<<service.Reason();
    ASSERT_EQ(service.Outcome(),TrainingStatus::BudgetExhausted)<<service.Reason();ASSERT_FALSE(service.Certificate());
    ASSERT_EQ(service.TerminalSelectionEvent().value("status"),QJsonValue("restored"));
    EXPECT_EQ(service.TerminalSelectionTransactions(),1u);EXPECT_EQ(service.ModelEpoch(),unmeasuredEpoch+1);
    EXPECT_EQ(service.TranscriptModelEpoch(),unmeasuredEpoch);EXPECT_NE(f.Revision(),unmeasured.value("sha256").toString().toStdString());
    EXPECT_EQ(f.Revision(),selected->NeuronIdentity().value("sha256").toString().toStdString());
    EXPECT_EQ(f.owner->ReadNativeParameters(),selected->Selection().candidate.fullParameters);
    EXPECT_NE(f.owner->ReadNativeParameters(),unmeasuredParameters);
    const auto exported=f.owner->ExportNativeLearnedBoundary(CompositePackageImplementation);
    EXPECT_EQ(exported.summary,EncodeNativeTrainingState(service,f.Revision(),f.owner->ReadNativeParameters()));
    const auto history=exported.learnedState.value("historical_state").toObject();
    EXPECT_EQ(history.value("model_revision"),unmeasured.value("sha256"));
    EXPECT_EQ(history.value("model_epoch"),QJsonValue(double(unmeasuredEpoch)));
    EXPECT_EQ(exported.summary.value("historical_summary").toObject().value("actual_model_revision"),unmeasured.value("sha256"));
    EXPECT_EQ(history.value("schema_version"),QJsonValue(window?6:5));
    EXPECT_EQ(selected->DatasetIdentity(),unmeasuredDataset);
    SavePortableObject(name.c_str(),"terminal-state8.json",exported.learnedState);
    SavePortableObject(name.c_str(),"terminal-summary9.json",exported.summary);
    SavePortableObject(name.c_str(),"cold9-job.json",TerminalColdConsoleJob(coldConfiguration,history.value("neuron").toObject()));
    SavePortableObject(name.c_str(),"source-selected-actual.json",{{"source",unmeasured},
        {"selected",selected->NeuronIdentity()},{"actual",exported.learnedState.value("neuron").toObject().value("graph").toObject().value("identity")},
        {"source_epoch",double(unmeasuredEpoch)},{"actual_epoch",double(service.ModelEpoch())}});
    NmsdkTests::CheckTerminalPhysicalDataTransfer<Owner>(f,plan,exported.learnedState,[&](const QJsonObject& evidence) {
        SavePortableObject(name.c_str(),"terminal-physical-data.json",evidence);
    });
    ASSERT_FALSE(::testing::Test::HasFatalFailure());
    const auto clock=f.Time();
    auto prepared=PrepareNativeLearnedState(exported.learnedState,f.storage,f.environment,CompositePackageImplementation);
    EXPECT_EQ(f.Time(),clock);EXPECT_FALSE(prepared->service.Search());EXPECT_FALSE(prepared->service.Certificate());
    EXPECT_EQ(prepared->modelRevision,f.Revision());EXPECT_EQ(prepared->service.ModelEpoch(),service.ModelEpoch());
    const auto before=RecoveryBoundaryResponse(f);
    const auto imported=f.owner->ImportNativeLearnedState(exported.learnedState,CompositePackageImplementation);
    ASSERT_EQ(imported.status,NativeModelBuildStatus::Adopted)<<imported.reason;
    f.owner->Build();f.model->Init();ASSERT_TRUE(f.owner->IsReady() && f.owner->IsInit());
    const auto after=RecoveryBoundaryResponse(f);ASSERT_FALSE(before.empty());ASSERT_EQ(before.size(),after.size());
    double excursion=0.;std::size_t edges=0;bool previous=false;
    for(std::size_t i=0;i<before.size();++i) {
        EXPECT_NEAR(before[i].time-before.front().time,after[i].time-after.front().time,5e-10);
        EXPECT_DOUBLE_EQ(before[i].stimulus,after[i].stimulus);
        const bool active=before[i].stimulus>0.;if(active && !previous)++edges;previous=active;
        ASSERT_EQ(before[i].potentials.size(),after[i].potentials.size());
        ASSERT_EQ(before[i].potentials.size(),before.front().potentials.size());
        for(std::size_t j=0;j<before[i].potentials.size();++j) {
            ASSERT_TRUE(std::isfinite(before[i].potentials[j]));ASSERT_TRUE(std::isfinite(after[i].potentials[j]));
            EXPECT_NEAR(before[i].potentials[j],after[i].potentials[j],1e-12);
            excursion=std::max(excursion,std::abs(before[i].potentials[j]-before.front().potentials[j]));
        }
    }
    EXPECT_EQ(edges,plan.protocol.inputs.size());EXPECT_GT(excursion,1e-6);
    const auto response=[](const auto& samples){QJsonArray rows;for(const auto& p:samples){QJsonArray row{p.time-samples.front().time,p.stimulus};
        for(double v:p.potentials)row.append(v);rows.append(row);}return QJsonObject{{"relative_time_stimulus_potentials",rows}};};
    SavePortableObject(name.c_str(),"response-before.json",response(before));SavePortableObject(name.c_str(),"response-after.json",response(after));
    const auto test=::testing::UnitTest::GetInstance()->current_test_info();ASSERT_TRUE(test);
    SavePortableObject(name.c_str(),"actual-terminal-case.json",{{"kind","native_actual_terminal_portable_case"},{"schema_version",1},
        {"test_id",QString::fromStdString(std::string(test->test_suite_name())+"/"+test->name())},
        {"package","terminal-state8.json"},{"summary","terminal-summary9.json"}});
    auto warm=plan;warm.search.runId=name+"/warm";f.owner->IsNeedToTrain=true;f.owner->BeginNativeTraining(warm);
    SavePortableObject(name.c_str(),"warm-start.json",{{"state",NativeTrainingStateName(service.State())},
        {"outcome",TrainingStatusName(service.Outcome())},{"reason",QString::fromStdString(service.Reason())},
        {"actual_epoch",double(service.ModelEpoch())},{"transcript_epoch",double(service.TranscriptModelEpoch())}});
    ASSERT_TRUE(service.State()==NativeTrainingState::Searching || service.State()==NativeTrainingState::CapturingReferences)<<service.Reason();
    const auto warmAttempt=service.Configuration().runId;bool consumed=false;
    ServiceTicks(f,[&]{if(consumed)return;const auto& records=service.CompositeMeasurements();
        consumed=std::any_of(records.begin(),records.end(),[&](const auto& r){return r.attemptId==warmAttempt && r.consumed;});
        if(consumed)f.owner->IsNeedToTrain=false;});
    ASSERT_TRUE(consumed);ASSERT_EQ(service.Outcome(),TrainingStatus::ExternalStop);
    const auto continued=f.owner->ExportNativeLearnedBoundary(CompositePackageImplementation);
    EXPECT_EQ(continued.learnedState.value("terminal_journal"),exported.learnedState.value("terminal_journal"));
    auto replay=PrepareNativeLearnedState(continued.learnedState,f.storage,f.environment,CompositePackageImplementation);
    EXPECT_FALSE(replay->service.Search());EXPECT_FALSE(replay->service.Certificate());
    SavePortableObject(name.c_str(),"terminal-warm-state8.json",continued.learnedState);
    SavePortableObject(name.c_str(),"terminal-warm-summary9.json",continued.summary);
}
}
TEST(NativeActualCompositeTerminalRestore,ClassicFixedN0){ActualCompositeTerminalRestore<NNeuronTimeLearner>(false,true);}
TEST(NativeActualCompositeTerminalRestore,BranchFixedN0){ActualCompositeTerminalRestore<NNeuronTimeLearnerBranch>(false,true);}
TEST(NativeActualCompositeTerminalRestore,ClassicFixedN1){ActualCompositeTerminalRestore<NNeuronTimeLearner>(false,false);}
TEST(NativeActualCompositeTerminalRestore,BranchFixedN1){ActualCompositeTerminalRestore<NNeuronTimeLearnerBranch>(false,false);}
TEST(NativeActualCompositeTerminalRestore,ClassicWindowN0){ActualCompositeTerminalRestore<NNeuronTimeLearner>(true,true);}
TEST(NativeActualCompositeTerminalRestore,BranchWindowN0){ActualCompositeTerminalRestore<NNeuronTimeLearnerBranch>(true,true);}
TEST(NativeActualCompositeTerminalRestore,ClassicWindowN1){ActualCompositeTerminalRestore<NNeuronTimeLearner>(true,false);}
TEST(NativeActualCompositeTerminalRestore,BranchWindowN1){ActualCompositeTerminalRestore<NNeuronTimeLearnerBranch>(true,false);}

namespace {
template<class Owner> void TerminalConfigurationAllBaseSchemas()
{
    NativeCompositeFixture<Owner> f(2000,false,64,false,true);
    const auto composite=CompositeCold(f);const auto window=ActualCold7Declaration(f);
    for(int version=1;version<=8;++version) {
        SCOPED_TRACE(version);auto c=version>=7?window:composite;
        if(version<=5)c.composite.reset();
        if(version==2)c.search.n0CandidateRepeats=2;
        if(version==3 || version==4){c.recordCapacitanceHistory=true;c.capacitanceMaximumRelativeChange=.2;}
        if(version==4){c.search.capacitanceSearch=CapacitanceSearchPolicy{};c.search.maximumCandidatesPerInput=8;}
        if(version==5){c.search.invalidMeasurementRecovery=InvalidMeasurementRecovery::AdvanceUnassignedBurst;
            c.search.maximumInvalidObservations=2;c.peakSelection=PeakSelectionPolicy::AssignedBurstWave;}
        if(version==8){c.search.invalidMeasurementRecovery=InvalidMeasurementRecovery::AdvanceRejectedCandidateWindow;c.search.maximumInvalidObservations=2;}
        const auto original=EncodeConfiguredNativeTraining(c);ASSERT_EQ(original.value("schema_version"),QJsonValue(version));
        const auto legacy=DecodeConfiguredNativeTraining(original);EXPECT_FALSE(legacy.terminalSelection);
        EXPECT_FALSE(MakeConfiguredNativeTrainingPlan(legacy).terminalSelection);EXPECT_EQ(EncodeConfiguredNativeTraining(legacy),original);
        c.terminalSelection=NativeTerminalSelectionPolicy{3.5};const auto encoded=EncodeConfiguredNativeTraining(c);
        EXPECT_EQ(encoded.value("schema_version"),QJsonValue(9));EXPECT_EQ(encoded.value("terminal_base_schema_version"),QJsonValue(version));
        EXPECT_EQ(encoded.value("base_schema_version"),original.value("base_schema_version"));
        auto base=encoded;base.remove("terminal_base_schema_version");base.remove("terminal_selection");base["schema_version"]=version;
        EXPECT_EQ(base,original);
        const auto parsed=ParseConfiguredNativeTraining(QJsonDocument(encoded).toJson(QJsonDocument::Compact).toStdString());
        EXPECT_EQ(EncodeConfiguredNativeTraining(parsed),encoded);const auto plan=MakeConfiguredNativeTrainingPlan(parsed);
        ASSERT_TRUE(plan.terminalSelection);EXPECT_DOUBLE_EQ(plan.terminalSelection->maximumWallSeconds,3.5);
        EXPECT_DOUBLE_EQ(plan.search.tolerances.amplitudeAbsolute,c.search.tolerances.amplitudeAbsolute);
        EXPECT_DOUBLE_EQ(plan.search.tolerances.sync,c.search.tolerances.sync);
        const auto folder=std::string(NativeCompositeFixture<Owner>::branch?"branch":"classic")+"-terminal-configuration9/base-"+std::to_string(version);
        SavePortableObject(folder.c_str(),"original.json",original);SavePortableObject(folder.c_str(),"configured9.json",encoded);
        for(bool preflight:{false,true}) {
            const QJsonObject baseExecution{{"schema_version",1},{"model_revision","actual-initial-model"},
                {"execution",preflight?"completed":"training_start_failed"}};
            const auto wire=NmsdkWorker::WrapConfiguredNativeExecution(parsed,baseExecution,{},QJsonValue(QJsonValue::Null),
                "actual-initial-model",0,0,preflight);
            EXPECT_EQ(wire.value("schema_version"),QJsonValue(6));EXPECT_EQ(wire.value("base_schema_version"),QJsonValue(1));
            EXPECT_EQ(wire.value("terminal_selection"),encoded.value("terminal_selection"));
            EXPECT_TRUE(wire.value("terminal_boundary").isNull());EXPECT_TRUE(wire.value("source_measurements").isNull());
            EXPECT_EQ(QJsonDocument::fromJson(QJsonDocument(wire).toJson()).object(),wire);
            SavePortableObject(folder.c_str(),preflight?"execution6-preflight-writer.json":"execution6-start-failure-writer.json",wire);
        }
        QJsonObject liveBase{{"schema_version",2},{"model_revision","actual-initial-model"}};
        EXPECT_THROW(NmsdkWorker::WrapConfiguredNativeExecution(parsed,liveBase,{},QJsonValue(QJsonValue::Null),
            "actual-initial-model",0,0),std::invalid_argument);
        liveBase["schema_version"]=1;
        EXPECT_THROW(NmsdkWorker::WrapConfiguredNativeExecution(parsed,liveBase,{},QJsonValue(QJsonValue::Null),
            "actual-initial-model",1,1,true),std::invalid_argument);
        for(const auto& invalid:{QJsonValue(true),QJsonValue("1"),QJsonValue(0),QJsonValue(9),QJsonValue(QJsonValue::Null)}) {
            auto bad=encoded;bad["terminal_base_schema_version"]=invalid;
            EXPECT_THROW(DecodeConfiguredNativeTraining(bad),std::invalid_argument);
        }
        for(const auto& invalid:{QJsonValue(true),QJsonValue("3.5"),QJsonValue(0),QJsonValue(-1),QJsonValue(QJsonValue::Null)}) {
            auto bad=encoded;auto policy=bad.value("terminal_selection").toObject();policy["maximum_wall_seconds"]=invalid;bad["terminal_selection"]=policy;
            EXPECT_THROW(DecodeConfiguredNativeTraining(bad),std::invalid_argument);
        }
        auto bad=encoded;auto policy=bad.value("terminal_selection").toObject();policy["unknown_control"]=true;bad["terminal_selection"]=policy;
        EXPECT_THROW(DecodeConfiguredNativeTraining(bad),std::invalid_argument);
        bad=encoded;bad["unknown_configuration"]=true;EXPECT_THROW(DecodeConfiguredNativeTraining(bad),std::invalid_argument);
        bad=original;bad["terminal_selection"]=encoded.value("terminal_selection");EXPECT_THROW(DecodeConfiguredNativeTraining(bad),std::invalid_argument);
    }
}
}
TEST(NativeTerminalConfiguration,ClassicAllBaseSchemasAreExplicitAndLossless){TerminalConfigurationAllBaseSchemas<NNeuronTimeLearner>();}
TEST(NativeTerminalConfiguration,BranchAllBaseSchemasAreExplicitAndLossless){TerminalConfigurationAllBaseSchemas<NNeuronTimeLearnerBranch>();}

TEST(NativeTerminalConfiguredEntry,ClassicFixedN0){NativeTerminalCompositePackage<NNeuronTimeLearner>(false,true,true,true);}
TEST(NativeTerminalConfiguredEntry,BranchFixedN0){NativeTerminalCompositePackage<NNeuronTimeLearnerBranch>(false,true,true,true);}
TEST(NativeTerminalConfiguredEntry,ClassicFixedN1){NativeTerminalCompositePackage<NNeuronTimeLearner>(false,false,true,true);}
TEST(NativeTerminalConfiguredEntry,BranchFixedN1){NativeTerminalCompositePackage<NNeuronTimeLearnerBranch>(false,false,true,true);}
TEST(NativeTerminalConfiguredEntry,ClassicWindowN0){NativeTerminalCompositePackage<NNeuronTimeLearner>(true,true,true,true);}
TEST(NativeTerminalConfiguredEntry,BranchWindowN0){NativeTerminalCompositePackage<NNeuronTimeLearnerBranch>(true,true,true,true);}
TEST(NativeTerminalConfiguredEntry,ClassicWindowN1){NativeTerminalCompositePackage<NNeuronTimeLearner>(true,false,true,true);}
TEST(NativeTerminalConfiguredEntry,BranchWindowN1){NativeTerminalCompositePackage<NNeuronTimeLearnerBranch>(true,false,true,true);}
// The long scientific runs use terminal8 over historical recovery7. A plain
// terminal8/window6 fixture cannot exercise the shared checked recovery ledger.
TEST(NativeTerminalRecoveryExport,ClassicN0Stopped){NativeTerminalCompositePackage<NNeuronTimeLearner>(true,true,false,false,true);}
TEST(NativeTerminalRecoveryExport,BranchN0Stopped){NativeTerminalCompositePackage<NNeuronTimeLearnerBranch>(true,true,false,false,true);}
TEST(NativeTerminalRecoveryExport,ClassicN1Stopped){NativeTerminalCompositePackage<NNeuronTimeLearner>(true,false,false,false,true);}
TEST(NativeTerminalRecoveryExport,BranchN1Stopped){NativeTerminalCompositePackage<NNeuronTimeLearnerBranch>(true,false,false,false,true);}
TEST(NativeTerminalRecoveryExport,ClassicN0Completed){NativeTerminalCompositePackage<NNeuronTimeLearner>(true,true,true,false,true);}
TEST(NativeTerminalRecoveryExport,BranchN0Completed){NativeTerminalCompositePackage<NNeuronTimeLearnerBranch>(true,true,true,false,true);}
TEST(NativeTerminalRecoveryExport,ClassicN1Completed){NativeTerminalCompositePackage<NNeuronTimeLearner>(true,false,true,false,true);}
TEST(NativeTerminalRecoveryExport,BranchN1Completed){NativeTerminalCompositePackage<NNeuronTimeLearnerBranch>(true,false,true,false,true);}

namespace {
// Engineering admission for the published declared-envelope policy. Four
// source events reach every native bank; this is not a classifier experiment.
template<class Owner> void DeclaredEnvelopeNativeFoundation(unsigned frequency,bool synapseNormalization) {
    constexpr std::size_t MaximumNativeProbes=48;
    NativeCompositeFixture<Owner> f(frequency,false,8,false,synapseNormalization,false,4,900.,true);
    const auto initial=f.owner->ReadNativeParameters();
    auto configuration=ActualCold7Declaration(f);
    configuration.runId=std::string("declared-envelope-foundation-")+
        (NativeCompositeFixture<Owner>::branch?"branch-":"classic-")+std::to_string(frequency)+(synapseNormalization?"-ns":"-rs");
    configuration.search.runId=configuration.runId;
    configuration.search.maximumProbes=8;configuration.search.maximumEdits=8;
    configuration.search.maximumCandidatesPerInput=1;configuration.search.maximumSweeps=1;
    configuration.maximumModelSeconds=60.;configuration.maximumWallSeconds=900.;
    configuration.maximumReferenceProbes=4;
    double onset=0.;
    for(std::size_t i=0;i<configuration.model.initialIsi.size();++i){onset+=configuration.model.initialIsi[i];
        configuration.windows[i]={onset-.001,onset+.06};}
    for(std::size_t i=0;i<initial.size();++i){auto& b=configuration.search.bounds[i];const auto& p=initial[i];
        b.minimumLength=b.maximumLength=p.length;b.minimumSynapses=b.maximumSynapses=p.synapses;
        b.minimumResistance=b.maximumResistance=p.resistance;}
    auto& policy=*configuration.candidateWindowPolicy;
    policy.schemaVersion=2;policy.policyId="declared-native-envelope-window-v2";
    policy.coordinateMode="declared_native_frame_interval";
    for(auto& input:policy.inputs){input=CandidateInputWindowPolicy{};input.hardFirstFrame=1;
        input.hardLastFrame=frequency*32/100;input.maximumWindowFrames=input.hardLastFrame;}
    auto& limits=*configuration.composite;
    limits.maximumGroups=8;limits.maximumNativeProbes=MaximumNativeProbes;
    limits.maximumTotalSamples=8*limits.contextPolicy.maximumTotalSamples;
    limits.maximumTotalPrimaryBytes=256u*1024u*1024u;limits.maximumGroupModelSeconds=10.;
    const auto wire=EncodeConfiguredNativeTraining(configuration);
    const auto* output=std::getenv("TIMELEARNER_EXECUTION_OUTPUT");
    Require(output && *output,"declared_envelope_primary_output_required");
    const auto relative=QString("DendriticPolicyFoundation/")+
        (NativeCompositeFixture<Owner>::branch?"branch_":"classic_")+QString::number(frequency)+(synapseNormalization?"_ns":"_rs");
    const auto directory=QDir(QString::fromLocal8Bit(output)).filePath(relative);
    Require(!QDir(directory).exists() && QDir().mkpath(directory),"declared_envelope_fresh_output_required");
    QJsonArray artifacts;
    const auto write=[&](const QString& name,const QByteArray& raw){
        Require(!name.isEmpty() && !QDir::isAbsolutePath(name) && !name.contains('\\') && !name.contains(':') &&
            !name.split('/').contains("..") && !name.split('/').contains("."),"declared_envelope_artifact_path");
        const auto path=QDir(directory).filePath(name);
        Require(QDir().mkpath(QFileInfo(path).absolutePath()),"declared_envelope_artifact_directory");
        QFile file(path);Require(file.open(QIODevice::WriteOnly|QIODevice::NewOnly) &&
            file.write(raw)==raw.size() && file.flush(),"declared_envelope_artifact_write");
        artifacts.append(QJsonObject{{"path",name},{"bytes",double(raw.size())},
            {"sha256",QString::fromLatin1(QCryptographicHash::hash(raw,QCryptographicHash::Sha256).toHex())}});
    };
    write("configuration.json",QJsonDocument(wire).toJson());
    write("before.json",QJsonDocument(NmsdkTools::IdentifyModel(f.owner.Get())).toJson());
    try{
        auto plan=MakeConfiguredNativeTrainingPlan(configuration);
        plan.probe.onPrepared=f.prototype.onPrepared;plan.probe.onSample=f.prototype.onSample;
        f.attempt.reset();f.owner->BeginNativeTraining(std::move(plan));
        const auto logger=f.environment->GetLogger();const auto previousMask=logger?logger->GetDebugSysEventsMask():0u;
        struct RestorePolicyLogger{decltype(logger) instance;unsigned mask;
            ~RestorePolicyLogger(){if(instance)instance->SetDebugSysEventsMask(mask);}}restore{logger,previousMask};
        if(logger)logger->SetDebugSysEventsMask(previousMask & ~unsigned(RDK_SYS_DEBUG_PROPERTIES));
        const auto calculationMask=logger?logger->GetDebugSysEventsMask():0u;
        std::size_t ticks=0;const auto maximumTicks=std::size_t(60)*frequency;
        while(f.owner->NativeTrainingController().State()!=NativeTrainingState::Finished && ticks<maximumTicks){
            f.model->Calculate();f.environment->IncreaseModelTimeByStep();++ticks;}
        const bool finished=f.owner->NativeTrainingController().State()==NativeTrainingState::Finished;
        if(!finished){f.owner->IsNeedToTrain=false;f.model->Calculate();f.environment->IncreaseModelTimeByStep();++ticks;}
        if(logger)logger->SetDebugSysEventsMask(previousMask);
        const auto restoredMask=logger?logger->GetDebugSysEventsMask():0u;
        const auto& service=f.owner->NativeTrainingController();
        const auto archive=EncodeNativeCandidateWindowServiceArchive(service);
        for(const auto& [name,raw]:archive.primary)write(name,raw);
        write("composite-measurements/index.json",QJsonDocument(archive.document).toJson());
        write("runtime-plan.json",QJsonDocument(EncodeCandidateWindowRuntimePlan(service.Plan())).toJson());
        write("after.json",QJsonDocument(NmsdkTools::IdentifyModel(f.owner.Get())).toJson());
        const auto decoded=DecodeNativeCompositeTrainingArchive(archive.document,[&](const QString& path){
            const auto found=archive.primary.find(path);Require(found!=archive.primary.end(),"declared_envelope_primary_missing");
            return found->second;});
        std::size_t nativeProbes=0,samples=0;
        for(const auto& record:service.CompositeMeasurements()){nativeProbes+=record.issuedNativeProbes;samples+=record.sampledFrames;}
        const auto referenceCount=service.References()?service.References()->Inputs().size():0;
        QJsonObject study{{"kind","axone_dendritic_policy_native_admission"},{"schema_version",1},{"complete",true},
            {"frequency_hz",int(frequency)},{"M",4},{"branch",NativeCompositeFixture<Owner>::branch},
            {"normalization",synapseNormalization?"N0":"N1"},
            {"finished_within_tick_bound",finished},{"model_ticks",double(ticks)},
            {"native_presentations",double(nativeProbes)},{"prepared_presentations",double(f.preparations)},
            {"raw_samples",double(f.rawSamples)},{"recorded_samples",double(samples)},
            {"reference_inputs",double(referenceCount)},{"model_epoch",double(service.ModelEpoch())},
            {"logger_present",bool(logger)},{"logger_mask_before",double(previousMask)},
            {"logger_mask_during_calculation",double(calculationMask)},
            {"logger_mask_after_calculation",double(restoredMask)},
            {"state",QString::fromStdString(TrainingStatusName(service.Outcome()))},
            {"reason",QString::fromStdString(service.Reason())},{"model_parameters_unchanged",f.owner->ReadNativeParameters()==initial},
            {"maximum_native_presentations",double(MaximumNativeProbes)},{"artifacts",artifacts},
            {"classification_evaluated",false},{"scientific_verdict",QJsonValue()}};
        write("study.json",QJsonDocument(study).toJson());
        EXPECT_TRUE(finished);EXPECT_TRUE(service.References())<<service.Reason();EXPECT_EQ(referenceCount,4u);
        EXPECT_GT(nativeProbes,0u);EXPECT_LE(nativeProbes,MaximumNativeProbes);EXPECT_EQ(nativeProbes,f.preparations);
        EXPECT_EQ(samples,f.rawSamples);EXPECT_EQ(service.ModelEpoch(),0u);EXPECT_EQ(f.owner->ReadNativeParameters(),initial);
        EXPECT_NE(service.Outcome(),TrainingStatus::InvalidModel);EXPECT_NE(service.Outcome(),TrainingStatus::ExternalStop);
        EXPECT_EQ(decoded.Records().size(),service.CompositeMeasurements().size());
        EXPECT_EQ(restoredMask,previousMask);
    }catch(const std::exception& error){
        write("failure.json",QJsonDocument(QJsonObject{{"error",QString::fromUtf8(error.what())},{"artifacts",artifacts}}).toJson());throw;
    }
}
}
TEST(NativeDeclaredEnvelopeFoundation,Classic2000Ns){DeclaredEnvelopeNativeFoundation<NNeuronTimeLearner>(2000,true);}
TEST(NativeDeclaredEnvelopeFoundation,Branch2000Ns){DeclaredEnvelopeNativeFoundation<NNeuronTimeLearnerBranch>(2000,true);}
TEST(NativeDeclaredEnvelopeFoundation,Classic20000Ns){DeclaredEnvelopeNativeFoundation<NNeuronTimeLearner>(20000,true);}
TEST(NativeDeclaredEnvelopeFoundation,Branch20000Ns){DeclaredEnvelopeNativeFoundation<NNeuronTimeLearnerBranch>(20000,true);}
TEST(NativeDeclaredEnvelopeFoundation,Classic2000Rs){DeclaredEnvelopeNativeFoundation<NNeuronTimeLearner>(2000,false);}
TEST(NativeDeclaredEnvelopeFoundation,Branch2000Rs){DeclaredEnvelopeNativeFoundation<NNeuronTimeLearnerBranch>(2000,false);}
TEST(NativeDeclaredEnvelopeFoundation,Classic20000Rs){DeclaredEnvelopeNativeFoundation<NNeuronTimeLearner>(20000,false);}
TEST(NativeDeclaredEnvelopeFoundation,Branch20000Rs){DeclaredEnvelopeNativeFoundation<NNeuronTimeLearnerBranch>(20000,false);}

// The new paired dendritic matrix is deferred by the axone-only research
// scope. Its unaccepted source remains in Support/DendriticMainTraining.inc;
// it is not part of this executable. Existing composite checks above remain.

#include <gtest/gtest.h>
#include "TimeLearner/ModelIdentity.h"
#include "TimeLearner/NumericChecks.h"
#include "TimeLearner/ProbeEvidenceJson.h"
#include "../../../Libraries/Nmsdk-PulseLib/Core/NNeuronTimeLearner.h"
#include "../../../Libraries/Nmsdk-PulseLib/Core/NNeuronTimeLearnerBranch.h"
#include "../../../Libraries/Nmsdk-PulseLib/Core/TimeLearner/StorageProfiles.h"
#include "../Support/ConsoleLikeInit.h"
#include <QJsonArray>
#include <QJsonDocument>
#include <QDir>
#include <QFile>
#include <algorithm>
#include <chrono>
#include <cmath>
#include <cstdlib>
#include <ctime>
#include <functional>
#include <iomanip>
#include <limits>
#include <locale>
#include <sstream>
#include <stdexcept>
#include <tuple>

namespace {
using namespace RDK;
using namespace NMSDK;
using namespace NMSDK::TimeLearner;

// Read-only identity cost, not a physical probe or evidence of Train speedup.
// The fixed eight reads have no performance threshold. Server A/B must retain
// its actual runtimes, quantities, traces and separate complete-probe timings.
class NativeObserverCost : public ::testing::TestWithParam<std::tuple<bool,unsigned,int>> {
protected:
    UEPtr<UEnvironment> environment;
    UEPtr<UNet> model;
    UEPtr<NPulseNeuron> neuron;
    UEPtr<NPulseGeneratorTransit> source;
    NmsdkTools::ModelBoundarySources ports;
    std::vector<double> isi;
    std::string profileName;
    std::function<void(NativeProbeRequest)> queue;
    std::function<NativeProbeStatus()> probeState;
    std::function<std::optional<NativeProbeResult>()> takeResult;
    std::function<void(const std::string&)> cancel;

    template<class Owner> void Construct(bool branch,unsigned hz,int length,bool dynamic=false) {
        const auto& core=NmsdkTests::InitEngineForPulseLibTests();
        environment=core.environment;environment->DestroyModel();
        environment->SetUseIndTimeStepFlag(false);environment->GetTime().SetTime(0);
        ASSERT_TRUE(environment->CreateModel("NModel"));
        model=dynamic_pointer_cast<UNet>(environment->GetModel());ASSERT_TRUE(model);
        model->SetGlobalTimeStep(hz);
        StorageProfileSpec profile;profile.name=std::string(dynamic?"ObserverNativeCost_":"ObserverCost_")+
            (branch?"Branch_":"Classic_")+std::to_string(hz)+"_L"+std::to_string(length);
        profileName=profile.name;
        profile.frequencyHz=hz;profile.neuronBaseClass="NSPNeuronGen";
        if(dynamic)profile.initialThreshold=1.;
        const auto registered=RegisterStorageProfile(core.storage,environment,profile);
        auto owner=dynamic_pointer_cast<Owner>(core.storage->TakeObject(branch?"NNeuronTimeLearnerBranch":"NNeuronTimeLearner"));
        ASSERT_TRUE(owner);owner->Name="Learner";owner->SetGlobalTimeStep(hz);
        owner->ControllerVersion=1;owner->CalculateMode=1;owner->StructureBuildMode=1;
        owner->EnablePostTrainTuning=false;owner->AutoCalibrateFixedLTZThreshold=false;owner->IsNeedToTrain=false;
        UEPtr<UContainer> component=owner;ASSERT_NE(model->AddComponent(component),ForbiddenId);
        NativeModelSpec spec;spec.branch=branch;spec.frequencyHz=hz;spec.neuronClass=registered.neuronClass;
        spec.normalization=Normalization::TipResistance;spec.editPolicy.normalization=spec.normalization;
        spec.editPolicy.maximumCableLength=201;
        for(int i=0;i<4;++i){spec.inputs.push_back({length,1,{}});spec.initialIsi.push_back(dynamic?(i?.002:.001):(i?.5:.01));}
        isi=spec.initialIsi;
        const auto built=owner->ConstructNativeModel(spec);
        ASSERT_EQ(built.status,NativeModelBuildStatus::Constructed)<<built.reason;
        ASSERT_EQ(built.effective.size(),4u);
        for(const auto& input:built.effective)ASSERT_EQ(input.length,length);
        model->Init();model->Reset();
        // Ordinary scheduler startup, as in NativeLearnerExecution. The native
        // executor subsequently resets its physical subtree before presentation.
        if(dynamic){model->Calculate();environment->IncreaseModelTimeByStep();}
        neuron=owner->template GetComponentL<NPulseNeuron>("Neuron",true);ASSERT_TRUE(neuron);
        source=owner->template GetComponentL<NPulseGeneratorTransit>("DatasetMatrix.Generator1",true);
        ASSERT_TRUE(source);ports={{&source->Output,"burst"}};
        queue=[owner](NativeProbeRequest request){owner->QueueNativeProbe(std::move(request));};
        probeState=[owner]{return owner->NativeProbeState();};
        takeResult=[owner]{return owner->TakeNativeProbeResult();};
        cancel=[owner](const std::string& reason){owner->CancelNativeProbe(reason);};
    }
    void SetUp() override {
        const auto [branch,hz,length]=GetParam();
        if(branch)Construct<NNeuronTimeLearnerBranch>(true,hz,length);
        else Construct<NNeuronTimeLearner>(false,hz,length);
    }
    void TearDown() override {
        if(model)model->BreakLinks();
        if(environment)environment->DestroyModel();
    }
};

TEST_P(NativeObserverCost, BoundedCachedReadsMatchIndependentActualIdentity) {
    const auto expected=NmsdkTools::IdentifyModel(neuron,ports);
    ASSERT_TRUE(expected["valid"].toBool())<<QJsonDocument(expected).toJson().constData();
    const auto digest=expected["sha256"].toString();
    NmsdkTools::ModelRevisionObserver observer;ASSERT_EQ(observer.Read(neuron,ports),digest);
    const auto beforeFull=observer.FullReads(),beforeHits=observer.CacheHits();
    constexpr unsigned reads=8;
    const auto cpuBegin=std::clock();const auto wallBegin=std::chrono::steady_clock::now();
    for(unsigned i=0;i<reads;++i)ASSERT_EQ(observer.Read(neuron,ports),digest);
    const auto wallSeconds=std::chrono::duration<double>(std::chrono::steady_clock::now()-wallBegin).count();
    const auto cpuEnd=std::clock();
    EXPECT_EQ(observer.FullReads(),beforeFull);EXPECT_EQ(observer.CacheHits(),beforeHits+reads);
    const auto after=NmsdkTools::IdentifyModel(neuron,ports);
    EXPECT_EQ(after,expected); // Includes the complete semantic graph, not only its digest.
    const auto [branch,hz,length]=GetParam();
    RecordProperty("topology",branch?"Branch":"Classic");RecordProperty("frequency_hz",int(hz));
    RecordProperty("length",length);RecordProperty("read_count",int(reads));
    RecordProperty("nodes",int(expected["model"].toObject()["nodes"].toArray().size()));
    RecordProperty("observer_wall_seconds",std::to_string(wallSeconds));
    RecordProperty("std_clock_available",cpuBegin!=std::clock_t(-1) && cpuEnd!=std::clock_t(-1)?"true":"false");
    if(cpuBegin!=std::clock_t(-1) && cpuEnd!=std::clock_t(-1))
        RecordProperty("observer_std_clock_seconds",std::to_string(double(cpuEnd-cpuBegin)/CLOCKS_PER_SEC));
    RecordProperty("std_clock_is_external_process_cpu_measurement","false");
    RecordProperty("timing_scope","read_only_identity_no_calculate_no_probe");
    RecordProperty("full_probe_speedup_measured","false");
}
INSTANTIATE_TEST_SUITE_P(ClassicBranchL1L201At2k20k,NativeObserverCost,
    ::testing::Combine(::testing::Values(false,true),::testing::Values(2000u,20000u),::testing::Values(1,201)));

class NativeObserverDynamicCost : public NativeObserverCost {
protected:
    void SetUp() override {
        const auto [branch,hz,length]=GetParam();
        if(branch)Construct<NNeuronTimeLearnerBranch>(true,hz,length,true);
        else Construct<NNeuronTimeLearner>(false,hz,length,true);
    }
    void Artifact(const std::string& suffix,const QByteArray& bytes) {
        // Use the production gate's declared artifact directory. The former
        // TIMELEARNER_EXECUTION_OUTPUT was not in ARTIFACT_ENVIRONMENT, so a
        // successful gate retained assertions/timings but no detailed traces.
        if(const char* output=std::getenv("TIMELEARNER_PROBE_OUTPUT")) {
            const auto directory=QString::fromLocal8Bit(output);ASSERT_TRUE(QDir().mkpath(directory));
            QFile file(directory+"/"+QString::fromStdString(profileName+suffix));
            ASSERT_TRUE(file.open(QIODevice::WriteOnly|QIODevice::NewOnly));
            ASSERT_EQ(file.write(bytes),bytes.size());ASSERT_TRUE(file.flush());
        }
    }
};

TEST_P(NativeObserverDynamicCost, ActualNativeTicksRetainIndependentIdentityParityAndReportReadCounts) {
    const auto [branch,hz,length]=GetParam();
    const bool boundedPrefix=length==201;
    constexpr double duration=.025;
    const unsigned prefixTicks=hz/1000+4; // Includes the first actual source pulse at both clocks.
    const unsigned tickLimit=unsigned(std::ceil(duration*hz))+5;
    unsigned ticks=0,sampled=0,sourceEvents=0,nonzeroStimulusFrames=0,changedPotentialFrames=0;
    std::size_t regularReads=0,fullBoundaryReads=0,parityCaptures=0,sameHashFullReads=0;
    std::size_t sourceLifecycleChangedFrames=0,neuronLifecycleChangedFrames=0;
    double observerSeconds=0.,independentSeconds=0.;
    NmsdkTools::ModelRevisionObserver observer;
    QString lastObservedRevision;std::string effectiveRevision;
    std::vector<double> baseline;
    UModuleLifecycleObservation neuronLife,sourceLife;
    QJsonArray parityRecords;
    const auto independent=[&]() {
        const auto begin=std::chrono::steady_clock::now();
        const auto identity=NmsdkTools::IdentifyModel(neuron,ports);
        independentSeconds+=std::chrono::duration<double>(std::chrono::steady_clock::now()-begin).count();
        if(!identity["valid"].toBool())throw std::runtime_error("observer_cost_invalid_actual_identity");
        return identity["sha256"].toString().toStdString();
    };
    const auto base=independent();
    NativeProbeRequest request;
    request.routing=branch?ProbeRouting::BranchSoloBurst:ProbeRouting::ClassicBurst;
    request.activeInput=0;request.inputId="input0";request.protocolRevision="observer_cost_native_subset_v1";
    request.baseModelRevision=base;request.expectedInputIsi=isi;
    request.readModelRevision=[&]() {
        ++regularReads;const auto beforeFull=observer.FullReads();
        const auto begin=std::chrono::steady_clock::now();
        const auto actual=observer.Read(neuron,ports);
        observerSeconds+=std::chrono::duration<double>(std::chrono::steady_clock::now()-begin).count();
        if(observer.FullReads()!=beforeFull && !lastObservedRevision.isEmpty() && actual==lastObservedRevision)
            ++sameHashFullReads;
        lastObservedRevision=actual;return actual.toStdString();
    };
    // Match NativeCompositeTrainingAttempt/TimeLearnerProbeJob: boundary reads
    // are independent full captures, not forced observer reads counted as misses.
    request.readFullModelRevision=[&](){++fullBoundaryReads;return independent();};
    auto& spec=request.specification;
    spec.schemaVersion=6;spec.runId=profileName;spec.trialId=profileName+"/probe0";spec.sampleId="short_burst";
    QJsonArray pattern;for(double gap:isi)pattern.append(gap);
    spec.patternHash=NmsdkTools::CanonicalModelDataSha256(pattern).toStdString();
    spec.stimulusSubset=StimulusSubsetCharacterization{spec.patternHash,4,{0,1,2,3}};
    spec.expectedStimulusIds={"pulse0","pulse1","pulse2","pulse3"};
    spec.end=duration;spec.maximumSampleGap=1./hz;spec.maximumSamples=tickLimit;
    double preparedEnd=0.;
    request.onPrepared=[&](const PreparedVerificationProbe& p,const ProbeSpec& actual) {
        EXPECT_EQ(p.baseModelRevision,base);EXPECT_EQ(actual.modelRevision,p.effectiveModelRevision);
        effectiveRevision=p.effectiveModelRevision;preparedEnd=actual.end;baseline=actual.baseline;
        EXPECT_EQ(baseline.size(),branch?1u:4u);
        neuronLife=neuron->ObserveLifecycle();sourceLife=source->ObserveLifecycle();
    };
    std::ostringstream trace;trace.imbue(std::locale::classic());
    trace<<std::setprecision(17)<<"native_tick_start_s,stimulus";
    for(unsigned i=0;i<(branch?1u:4u);++i)trace<<",raw_soma_"<<i;trace<<'\n';
    request.onSample=[&](const NativeProbeSample& sample) {
        ++sampled;sourceEvents+=unsigned(sample.newStimuli.size());
        EXPECT_EQ(sample.effectiveModelRevision,lastObservedRevision.toStdString());
        EXPECT_EQ(sample.effectiveModelRevision,effectiveRevision);
        EXPECT_EQ(sample.potentials.size(),baseline.size());
        EXPECT_TRUE(std::isfinite(sample.stimulus));if(sample.stimulus!=0.)++nonzeroStimulusFrames;
        bool changed=false;
        for(std::size_t i=0;i<sample.potentials.size();++i) {
            EXPECT_TRUE(std::isfinite(sample.potentials[i]));
            if(i<baseline.size() && sample.potentials[i]!=baseline[i])changed=true;
        }
        if(changed)++changedPotentialFrames;
        if(!neuronLife.IsCurrent())++neuronLifecycleChangedFrames;
        if(!sourceLife.IsCurrent())++sourceLifecycleChangedFrames;
        // Independent actual graph checks during the waveform, including source
        // emissions and the last observed frame. They do not call the observer.
        if(sampled==1 || !sample.newStimuli.empty() ||
           (boundedPrefix?ticks==prefixTicks:!Detail::After(preparedEnd,sample.time))) {
            const auto actual=independent();++parityCaptures;
            EXPECT_EQ(actual,sample.effectiveModelRevision);
            parityRecords.append(QJsonObject{{"native_tick",int(ticks)},{"time_s",sample.time},
                {"source_events",int(sample.newStimuli.size())},{"actual_sha256",QString::fromStdString(actual)},
                {"observer_sha256",lastObservedRevision}});
        }
        trace<<sample.time<<','<<sample.stimulus;
        for(double value:sample.potentials)trace<<','<<value;trace<<'\n';
    };
    independentSeconds=0.; // Initial base capture is outside the measured probe.
    const auto begin=std::chrono::steady_clock::now();
    queue(std::move(request));
    while(probeState()==NativeProbeStatus::Queued || probeState()==NativeProbeStatus::Running) {
        ASSERT_LT(ticks,tickLimit);++ticks;
        model->Calculate();environment->IncreaseModelTimeByStep();
        if(boundedPrefix && ticks==prefixTicks)cancel("observer_cost_bounded_prefix");
    }
    const auto result=takeResult();ASSERT_TRUE(result);
    // Freeze probe counters before artifact encoding and the final restored-base capture.
    const auto fullReads=observer.FullReads(),cacheHits=observer.CacheHits();
    const auto wallSeconds=std::chrono::duration<double>(std::chrono::steady_clock::now()-begin).count();
    ASSERT_TRUE(result->prepared);ASSERT_TRUE(result->observation);
    EXPECT_GT(sampled,0u);EXPECT_EQ(result->observation->sampleCount,sampled);
    EXPECT_GT(sourceEvents,0u);EXPECT_GT(nonzeroStimulusFrames,0u);EXPECT_GE(parityCaptures,2u);
    EXPECT_EQ(fullReads+cacheHits,regularReads);EXPECT_GT(fullReads,0u);
    // No required hit rate or timing threshold: a cache miss with an unchanged
    // digest is measured here, rather than assumed to be a defect or a speedup.
    if(boundedPrefix) {
        EXPECT_EQ(ticks,prefixTicks);EXPECT_EQ(result->status,NativeProbeStatus::Cancelled);
        EXPECT_FALSE(result->observation->complete);EXPECT_FALSE(result->observation->valid);
        EXPECT_NE(std::find(result->reasons.begin(),result->reasons.end(),"observer_cost_bounded_prefix"),result->reasons.end());
    } else {
        EXPECT_EQ(result->status,NativeProbeStatus::Completed);
        EXPECT_TRUE(result->observation->complete);EXPECT_TRUE(result->observation->valid);
        EXPECT_EQ(sourceEvents,4u);EXPECT_GT(changedPotentialFrames,0u);
        EXPECT_TRUE(result->reasons.empty());
    }
    const auto measuredIndependentSeconds=independentSeconds;
    EXPECT_EQ(result->currentBaseRevision,base);EXPECT_EQ(independent(),base);
    const QJsonObject counts{{"schema_version",1},{"kind","native_observer_dynamic_cost"},
        {"scope",boundedPrefix?"bounded_native_prefix":"complete_short_native_probe"},
        {"topology",branch?"Branch":"Classic"},{"frequency_hz",int(hz)},{"cable_length",length},
        {"storage_profile",QString::fromStdString(profileName)},{"run_id",QString::fromStdString(profileName)},
        {"trial_id",QString::fromStdString(profileName+"/probe0")},{"requested_duration_s",duration},
        {"source_isi_seconds",pattern},{"physical_input_count",4},{"synapses_per_input",1},
        {"base_model_revision",QString::fromStdString(base)},
        {"effective_model_revision",QString::fromStdString(effectiveRevision)},
        {"startup_ticks_excluded",1},{"native_ticks",int(ticks)},{"sampled_frames",int(sampled)},
        {"source_events",int(sourceEvents)},{"nonzero_stimulus_frames",int(nonzeroStimulusFrames)},
        {"changed_soma_potential_frames",int(changedPotentialFrames)},
        {"tick_revision_reads",double(regularReads)},{"full_boundary_reads",double(fullBoundaryReads)},
        {"observer_revision_provider","typed"},
        {"boundary_revision_provider","independent_full_identity"},
        {"observer_full_reads",double(fullReads)},{"observer_cache_hits",double(cacheHits)},
        {"same_semantic_hash_unforced_full_reads",double(sameHashFullReads)},
        {"neuron_lifecycle_changed_frames",double(neuronLifecycleChangedFrames)},
        {"source_lifecycle_changed_frames",double(sourceLifecycleChangedFrames)},
        {"independent_sample_captures",double(parityCaptures)},{"identity_parity",parityRecords},
        {"wall_seconds_including_parity",wallSeconds},{"observer_read_wall_seconds",observerSeconds},
        {"independent_identity_wall_seconds",measuredIndependentSeconds},
        {"status",NativeProbeStatusName(result->status)},{"complete",result->observation->complete},
        {"valid",result->observation->valid},{"full_probe_speedup_measured",false},{"scientific_training_result",false}};
    Artifact(".revision_reads.json",QJsonDocument(counts).toJson());
    Artifact(".native.json",QJsonDocument(EncodeNativeProbeEvidence(*result)).toJson());
    Artifact(".csv",QByteArray::fromStdString(trace.str()));
    RecordProperty("timing_scope",boundedPrefix?"bounded_native_prefix_with_parity":"complete_short_native_probe_with_parity");
    RecordProperty("native_ticks",int(ticks));RecordProperty("sampled_frames",int(sampled));
    RecordProperty("observer_full_reads",std::to_string(fullReads));RecordProperty("observer_cache_hits",std::to_string(cacheHits));
    RecordProperty("same_semantic_hash_unforced_full_reads",std::to_string(sameHashFullReads));
    RecordProperty("observer_read_wall_seconds",std::to_string(observerSeconds));
    RecordProperty("wall_seconds_including_parity",std::to_string(wallSeconds));
    RecordProperty("full_probe_speedup_measured","false");
}
INSTANTIATE_TEST_SUITE_P(ClassicBranchL1CompleteL201PrefixAt2k20k,NativeObserverDynamicCost,
    ::testing::Combine(::testing::Values(false,true),::testing::Values(2000u,20000u),::testing::Values(1,201)));

class ObserverCostNode : public UNet {
public:
    UProperty<double,ObserverCostNode,ptPubParameter> Gain;
    ObserverCostNode():Gain("Gain",this){Gain=1.;}
    ObserverCostNode* New(void) override{return new ObserverCostNode;}
    void RemapLookupForTest(const NameT& name,const UId& id){SetLookupComponent(name,id);}
    void DetachForTest(UEPtr<UContainer> child){DelComponent(child,false);}
};

class NativeObserverMembership : public ::testing::Test {
protected:
    UEPtr<UStorage> storage;
    UEPtr<ObserverCostNode> root,first,second;
    NmsdkTools::ModelRevisionObserver observer;
    UEPtr<ObserverCostNode> Node(const char* name) {
        auto node=dynamic_pointer_cast<ObserverCostNode>(storage->TakeObject("NativeObserverCostNode"));
        if(node){node->Name=name;node->SetGlobalTimeStep(2000);}
        return node;
    }
    void SetUp() override {
        const auto& core=NmsdkTests::InitEngineForPulseLibTests();storage=core.storage;
        if(!storage->CheckClass("NativeObserverCostNode"))
            storage->AddClass(new UComponentFactoryMethod(storage,
                +[]()->UComponent*{return new ObserverCostNode;},"NativeObserverCostNode"),"NativeObserverCostNode");
        root=Node("Root");first=Node("First");second=Node("Second");
        ASSERT_TRUE(root);ASSERT_TRUE(first);ASSERT_TRUE(second);root->SetEnvironment(core.environment);
        first->Gain=2.;second->Gain=3.;
        UEPtr<UContainer> a=first,b=second;
        ASSERT_NE(root->AddComponent(a),ForbiddenId);ASSERT_NE(root->AddComponent(b),ForbiddenId);
        root->Init();const auto initial=NmsdkTools::IdentifyModel(root);
        ASSERT_TRUE(initial["valid"].toBool())<<QJsonDocument(initial).toJson().constData();
        ASSERT_EQ(observer.Read(root),initial["sha256"].toString());ASSERT_EQ(observer.FullReads(),1u);
    }
    void TearDown() override {
        if(!root)return;
        if(first && first->GetOwner().Get()!=root.Get())storage->ReturnObject(first);
        if(second && second->GetOwner().Get()!=root.Get())storage->ReturnObject(second);
        while(root->GetNumComponents()) {
            auto child=root->GetComponentByIndex(root->GetNumComponents()-1);
            root->DetachForTest(child);storage->ReturnObject(child);
        }
        storage->ReturnObject(root);
    }
    void CheckParity() {
        const auto actual=NmsdkTools::IdentifyModel(root);
        if(actual["valid"].toBool())EXPECT_EQ(observer.Read(root),actual["sha256"].toString());
        else EXPECT_THROW(observer.Read(root),std::runtime_error);
    }
    void ExpectRefresh() {
        const auto before=observer.FullReads();CheckParity();EXPECT_EQ(observer.FullReads(),before+1);
    }
};

TEST_F(NativeObserverMembership, ChildRenameAndRestoreRefreshTheActualIdentity) {
    ASSERT_TRUE(first->SetName("Renamed"));ExpectRefresh();
    ASSERT_TRUE(first->SetName("First"));ExpectRefresh();
}
TEST_F(NativeObserverMembership, ComputingOrderAndRestoreRefreshTheActualIdentity) {
    ASSERT_TRUE(root->SetComponentPosition("Second",0));ExpectRefresh();
    ASSERT_TRUE(root->SetComponentPosition("First",0));ExpectRefresh();
}
TEST_F(NativeObserverMembership, SameNamesCountAndOrderCannotHideSwappedInstances) {
    ASSERT_TRUE(first->SetName("Temporary"));ASSERT_TRUE(second->SetName("First"));
    ASSERT_TRUE(first->SetName("Second"));ASSERT_TRUE(root->SetComponentPosition("First",0));
    ASSERT_EQ(root->GetNumComponents(),2);ASSERT_EQ(root->GetComponentByIndex(0).Get(),second.Get());
    ExpectRefresh();
}
TEST_F(NativeObserverMembership, IndexedOrderCannotReplaceNamedLookupConsistency) {
    root->RemapLookupForTest("First",second->GetId());
    ASSERT_EQ(root->GetComponentByIndex(0).Get(),first.Get());ASSERT_EQ(first->GetName(),"First");
    ASSERT_EQ(root->GetComponent("First",true).Get(),second.Get());ExpectRefresh();
    root->RemapLookupForTest("First",first->GetId());ExpectRefresh();
}
TEST_F(NativeObserverMembership, RemovedLiveChildIsNotAValidCacheHit) {
    root->DelComponent("Second",false);ExpectRefresh();
    UEPtr<UContainer> restored=second;ASSERT_NE(root->AddComponent(restored),ForbiddenId);ExpectRefresh();
}
TEST_F(NativeObserverMembership, SameNamesAndCountCannotHideAReplacement) {
    root->DelComponent("First",false);
    auto replacement=Node("First");ASSERT_TRUE(replacement);replacement->Gain=4.;
    UEPtr<UContainer> component=replacement;ASSERT_NE(root->AddComponent(component),ForbiddenId);replacement->Init();
    ASSERT_TRUE(root->SetComponentPosition("First",0));
    ASSERT_EQ(root->GetNumComponents(),2);ASSERT_NE(root->GetComponentByIndex(0).Get(),first.Get());
    ExpectRefresh();
}
TEST_F(NativeObserverMembership, DirectTypedValueChangeAndRestoreStillRefresh) {
    const double before=first->Gain.GetData();first->Gain.SetDataDirect(std::nextafter(before,std::numeric_limits<double>::infinity()));
    ExpectRefresh();first->Gain.SetDataDirect(before);ExpectRefresh();
}
TEST_F(NativeObserverMembership, ChildResetWithSameSemanticHashCannotReuseTheSnapshot) {
    const auto initial=observer.Read(root);first->Reset();ExpectRefresh();
    EXPECT_EQ(observer.Read(root),initial);
}
}

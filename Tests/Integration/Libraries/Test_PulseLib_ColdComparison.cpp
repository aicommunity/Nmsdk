#include <gtest/gtest.h>
#include "NNeuronTimeLearner.h"
#include "NNeuronTimeLearnerBranch.h"
#include "NPulseMembrane.h"
#include "TimeLearner/StorageProfiles.h"
#include "TimeLearner/ModelIdentity.h"
#include "TimeLearner/ModelInspection.h"
#include "TimeLearner/ModelArchive.h"
#include "TimeLearner/NativeModelBuilder.h"
#include "TimeLearner/ProbeEvidenceJson.h"
#include "../Support/ConsoleLikeInit.h"
#include <QCryptographicHash>
#include <QDir>
#include <QFile>
#include <QJsonArray>
#include <QJsonDocument>
#include <array>
#include <cmath>
#include <cstdlib>
#include <iomanip>
#include <locale>
#include <limits>
#include <sstream>
#include <stdexcept>
#include <type_traits>

namespace {
using namespace RDK;
using namespace NMSDK;
using namespace NMSDK::TimeLearner;
constexpr unsigned Frequency=2000;
constexpr double Duration=2.;
const std::vector<double> Isi{.01,.08,.16,.24};

void RequireCold(bool value,const std::string& reason)
{if(!value)throw std::runtime_error(reason);}

void WriteCold(const QString& root,const std::string& name,const QByteArray& bytes)
{
    RequireCold(QDir().mkpath(root),"cold_comparison_output_directory");
    QFile file(root+"/"+QString::fromStdString(name));
    RequireCold(file.open(QIODevice::WriteOnly|QIODevice::NewOnly),"cold_comparison_output_exists:"+name);
    RequireCold(file.write(bytes)==bytes.size(),"cold_comparison_output_write:"+name);
}
void WriteCold(const QString& root,const std::string& name,const QJsonObject& value)
{WriteCold(root,name,QJsonDocument(value).toJson());}

struct ColdRole {
    QJsonObject neuron,dataset,startup,definition;
    std::array<QByteArray,4> waveform;
    std::array<QJsonObject,4> observations;
};

// Every role is a newly created real Environment model. No allocation/copy of
// controller dynamics, private ownership writes or nested child Calculate.
template<class Learner> ColdRole MeasureColdRole(int normalization,bool adopt,const QString& output)
{
    constexpr bool branch=std::is_same_v<Learner,NNeuronTimeLearnerBranch>;
    const auto& core=NmsdkTests::InitEngineForPulseLibTests();
    core.environment->DestroyModel();core.environment->SetUseIndTimeStepFlag(false);
    RequireCold(core.environment->CreateModel("NModel"),"cold_comparison_create_model");
    auto model=core.environment->GetModel();core.environment->GetTime().SetTime(0);
    struct Cleanup {
        UEPtr<UEnvironment> environment;UEPtr<UContainer> model;
        ~Cleanup(){if(auto net=dynamic_pointer_cast<UNet>(model))net->BreakLinks();environment->DestroyModel();}
    } cleanup{core.environment,model};

    // Derive complete existing images. No ChannelProfile defaults or extra
    // LT membrane are introduced by this experiment.
    FeedbackStorageProfileSpec profile;profile.name="MatchedColdGen_"+std::to_string(branch)+"_"+std::to_string(normalization);
    profile.frequencyHz=Frequency;profile.neuronBaseClass="NSPNeuronGen";
    const auto images=RegisterFeedbackStorageProfile(core.storage,core.environment,profile);
    auto owner=dynamic_pointer_cast<Learner>(core.storage->TakeObject(branch?"NNeuronTimeLearnerBranch":"NNeuronTimeLearner"));
    RequireCold(bool(owner),"cold_comparison_missing_learner");owner->SetEnvironment(core.environment);
    owner->Name="ColdComparison";owner->ControllerVersion=1;
    owner->StructureBuildMode=1;owner->NumInputDendrite=4;owner->MaxDendriteLength=256;
    owner->NeuronClassName=images.neuronClass;owner->NormalizationMode=normalization;
    owner->DendriteLength=std::vector<int>(4,1);owner->NumSynapse=std::vector<int>(4,1);
    owner->SynapseResistanceBase=86e6;owner->TipSynapseResistance=std::vector<double>(4,86e6);
    owner->CalculateMode=1;owner->ExperimentMode=false;
    owner->EnablePostTrainTuning=false;owner->AutoCalibrateFixedLTZThreshold=false;
    owner->SyncCapacitanceTrim=0.;owner->EnableNextSegmentInhibition=false;owner->EnableSegExcInh=false;
    owner->TrainingLTZThreshold=100.;owner->FixedLTZThreshold=100.;
    owner->ResetNeuronBeforeTrainBurst=true;owner->SyncTolerance=.02;
    MDMatrix<double> pattern;pattern.Assign(4,1,0.);
    for(int i=0;i<4;++i)pattern(i,0)=Isi[std::size_t(i)];owner->InputPattern=pattern;
    UEPtr<UContainer> component=owner;RequireCold(model->AddComponent(component)!=ForbiddenId,"cold_comparison_attach");
    model->SetGlobalTimeStep(Frequency);model->Init();owner->ResetToUntrainedState=true;model->Reset();

    // Ordinary lazy initialization before the first source impulse. Both
    // roles execute the same two scheduler ticks; neither performs Train.
    model->Calculate();core.environment->IncreaseModelTimeByStep();
    auto neuron=owner->template GetComponentL<NPulseNeuron>("Neuron",true);
    auto source=owner->template GetComponentL<NPulseGeneratorTransit>("DatasetMatrix.Generator1",true);
    auto dataset=owner->template GetComponentL<NDatasetMatrix>("DatasetMatrix",true);
    RequireCold(neuron && source && dataset,"cold_comparison_initial_graph");
    RequireCold(source->PulseCounter.GetData()==0,"cold_comparison_initialized_after_stimulus");
    NativeEditSpec policy;policy.normalization=normalization?Normalization::TipResistance:Normalization::SynapseCount;
    policy.maximumCableLength=256;
    auto declaration=DescribeNativeLearnerModel(*owner,branch,policy.normalization,owner->DendriteLength.GetData(),policy);
    auto initial=NmsdkTools::IdentifyModel(neuron,{{&source->Output,"burst"}});
    RequireCold(initial["valid"].toBool(),"cold_comparison_invalid_initial_identity");
    if(adopt) {
        const auto result=owner->AdoptNativeModel(declaration);
        WriteCold(output,"adoption.json",QJsonObject{{"status",NativeModelBuildStatusName(result.status)},
            {"reason",QString::fromStdString(result.reason)},{"model_revision",QString::fromStdString(result.modelRevision)}});
        RequireCold(result.status==NativeModelBuildStatus::Adopted,"cold_comparison_adoption:"+result.reason);
        RequireCold(result.modelRevision==initial["sha256"].toString().toStdString(),"cold_comparison_adoption_changed_physics");
    }
    model->Calculate();core.environment->IncreaseModelTimeByStep();
    RequireCold(source->PulseCounter.GetData()==0 && owner->NativeModelEditFailure().empty(),"cold_comparison_prestimulus_boundary");
    const auto actual=owner->ReadNativeParameters();RequireCold(actual.size()==4,"cold_comparison_input_count");
    for(const auto& input:actual)RequireCold(input.length==1 && input.synapses==1 && input.resistance==86e6,"cold_comparison_not_cold");
    RequireCold(!neuron->GetComponent("LTMembrane",true),"cold_comparison_extra_LT_membrane");
    ColdRole result;result.neuron=NmsdkTools::IdentifyModel(neuron,{{&source->Output,"burst"}});
    result.dataset=NmsdkTools::IdentifyModel(dataset);
    RequireCold(result.neuron["valid"].toBool() && result.dataset["valid"].toBool(),"cold_comparison_identity_invalid");
    result.definition=EncodeNativeModelSpec(declaration);
    result.startup={{"role",adopt?"native_service_adoption":"legacy_dispatch"},
        {"component_controller_version",owner->ControllerVersion.GetData()},{"training_started",false},
        {"source_pulse_counter",source->PulseCounter.GetData()},{"model_time",core.environment->GetTime().GetDoubleTime()},
        {"native_service_state",int(owner->NativeTrainingController().State())},{"adoption_performed",adopt}};
    WriteCold(output,"startup.json",result.startup);WriteCold(output,"neuron-identity.json",result.neuron);
    WriteCold(output,"dataset-identity.json",result.dataset);WriteCold(output,"model-spec.json",result.definition);
    WriteCold(output,"neuron-readback.json",NmsdkTools::InspectModel(neuron,{{&source->Output,"burst"}}));
    WriteCold(output,"neuron-snapshot.json",NmsdkTools::ExportPhysicalGraphForEdit(neuron,{{&source->Output,"burst"}}));
    WriteCold(output,"dataset-snapshot.json",NmsdkTools::ExportDatasetSnapshot(dataset));

    // Both roles use the same read-only characterization mechanism. This
    // compares physics; it does not pretend to exercise either Train search.
    auto observer=std::make_shared<NmsdkTools::ModelRevisionObserver>();
    const auto revision=[&](bool full=false){return observer->Read(neuron,{{&source->Output,"burst"}},full).toStdString();};
    for(std::size_t input=0;input<4;++input) {
        NativeProbeRequest request;request.routing=branch?ProbeRouting::BranchSoloBurst:ProbeRouting::ClassicBurst;
        request.activeInput=int(input);request.inputId="input"+std::to_string(input);
        request.protocolRevision="matched_cold_characterization_v1";request.baseModelRevision=revision(true);
        request.readModelRevision=[&]{return revision();};request.readFullModelRevision=[&]{return revision(true);};request.expectedInputIsi=Isi;
        auto& spec=request.specification;spec.schemaVersion=3;spec.runId="matched-cold-gate";
        spec.trialId="input"+std::to_string(input);spec.sampleId="target";
        spec.patternHash=NmsdkTools::CanonicalModelDataSha256(QJsonArray{.01,.08,.16,.24}).toStdString();
        spec.end=Duration;spec.maximumSampleGap=1./Frequency;spec.maximumSamples=std::size_t((Duration+.02)*Frequency);
        spec.minimumAmplitude=1e-6;spec.waveAssignment=WaveAssignmentPolicy::OrderedWholeBurst;
        spec.peakSelection=PeakSelectionPolicy::AssignedBurstWave;
        for(int ordinal=0;ordinal<4;++ordinal)spec.expectedStimulusIds.push_back("pulse"+std::to_string(ordinal));
        spec.windows={{request.inputId,branch?0u:input,0.,Duration,"pulse"+std::to_string(input)}};
        double begin=0.,low=std::numeric_limits<double>::max(),high=std::numeric_limits<double>::lowest();
        request.onPrepared=[&](const auto&,const ProbeSpec& prepared){begin=prepared.begin;};
        std::ostringstream csv;csv.imbue(std::locale::classic());csv<<std::setprecision(17)<<"time_from_probe_begin,stimulus";
        for(std::size_t channel=0;channel<(branch?1u:4u);++channel)csv<<",soma"<<channel;csv<<'\n';
        request.onSample=[&](const NativeProbeSample& sample) {
            RequireCold(std::isfinite(sample.time) && std::isfinite(sample.stimulus),"cold_comparison_nonfinite_source");
            csv<<sample.time-begin<<','<<sample.stimulus;
            for(double value:sample.potentials){RequireCold(std::isfinite(value),"cold_comparison_nonfinite_waveform");low=std::min(low,value);high=std::max(high,value);csv<<','<<value;}
            csv<<'\n';
        };
        owner->QueueNativeProbe(std::move(request));unsigned ticks=0;
        while(owner->NativeProbeState()==NativeProbeStatus::Queued || owner->NativeProbeState()==NativeProbeStatus::Running) {
            RequireCold(++ticks<unsigned((Duration+.1)*Frequency),"cold_comparison_probe_tick_limit");
            model->Calculate();core.environment->IncreaseModelTimeByStep();
        }
        auto packet=owner->TakeNativeProbeResult();RequireCold(bool(packet),"cold_comparison_missing_probe_result");
        result.observations[input]=EncodeNativeProbeEvidence(*packet);
        WriteCold(output,"input"+std::to_string(input)+"-observation.json",result.observations[input]);
        RequireCold(packet->status==NativeProbeStatus::Completed && packet->observation && packet->observation->complete,
            "cold_comparison_incomplete_characterization");
        RequireCold(packet->observation->stimuli.size()==4,"cold_comparison_actual_stimulus_count");
        WriteCold(output,"input"+std::to_string(input)+"-range.json",QJsonObject{{"minimum",low},{"maximum",high}});
        RequireCold(high-low>1e-8,"cold_comparison_flat_response_does_not_admit_physics");
        const auto bytes=QByteArray::fromStdString(csv.str());WriteCold(output,"input"+std::to_string(input)+".csv",bytes);
        result.waveform[input]=QCryptographicHash::hash(bytes,QCryptographicHash::Sha256).toHex();
        RequireCold(owner->NativeTrainingController().State()==NativeTrainingState::Idle,"cold_comparison_unexpected_Train");
    }
    return result;
}

template<class Learner> void CheckColdPair(int normalization)
{
    const auto root=std::getenv("TIMELEARNER_EXECUTION_OUTPUT");
    if(!root)GTEST_SKIP()<<"Explicit scientific cold-pair admission; no Train or accuracy verdict";
    constexpr bool branch=std::is_same_v<Learner,NNeuronTimeLearnerBranch>;
    const auto name=std::string(branch?"Branch":"Classic")+"-"+(normalization?"Rs":"Ns");
    const auto directory=QString::fromLocal8Bit(root)+"/cold-comparison/"+QString::fromStdString(name);
    const auto legacy=MeasureColdRole<Learner>(normalization,false,directory+"/legacy");
    const auto native=MeasureColdRole<Learner>(normalization,true,directory+"/native");
    QJsonArray waves;bool equal=legacy.neuron==native.neuron && legacy.dataset==native.dataset;
    for(std::size_t input=0;input<4;++input) {
        const bool same=legacy.waveform[input]==native.waveform[input];equal=equal && same;
        waves.append(QJsonObject{{"input",int(input)},{"same_waveform",same},
            {"legacy_sha256",QString::fromLatin1(legacy.waveform[input])},{"native_sha256",QString::fromLatin1(native.waveform[input])}});
    }
    WriteCold(directory,"comparison.json",QJsonObject{{"kind","timelearner_matched_cold_pair_admission"},{"schema_version",1},
        {"case_id",QString::fromStdString(name)},{"same_neuron_identity",legacy.neuron==native.neuron},
        {"same_dataset_identity",legacy.dataset==native.dataset},{"waveforms",waves},{"admitted",equal},
        {"new_Train",false},{"scientific_training_result",false}});
    EXPECT_TRUE(equal)<<"The actual cold models are not a matched pair; inspect preserved readbacks and waveforms";
}
TEST(TimeLearnerColdComparison,ClassicNs){CheckColdPair<NNeuronTimeLearner>(0);}
TEST(TimeLearnerColdComparison,ClassicRs){CheckColdPair<NNeuronTimeLearner>(1);}
TEST(TimeLearnerColdComparison,BranchNs){CheckColdPair<NNeuronTimeLearnerBranch>(0);}
TEST(TimeLearnerColdComparison,BranchRs){CheckColdPair<NNeuronTimeLearnerBranch>(1);}
}

#include <gtest/gtest.h>
#include "NNeuronTimeLearner.h"
#include "NNeuronTimeLearnerBranch.h"
#include "NPulseLTZoneCommon.h"
#include "TimeLearner/StorageProfiles.h"
#include "TimeLearner/ModelArchive.h"
#include "TimeLearner/ModelInspection.h"
#include "TimeLearner/NativePhysicalModelData.h"
#include "TimeLearner/NativeTrainingBindings.h"
#include "TimeLearner/NativeCompositeTrainingEvidence.h"
#include "TimeLearner/ProbeEvidenceJson.h"
#include "../Support/ConsoleLikeInit.h"
#include <QDir>
#include <QFile>
#include <QFileInfo>
#include <QJsonArray>
#include <QJsonDocument>
#include <cmath>
#include <cstdlib>
#include <iomanip>
#include <locale>
#include <sstream>
#include <stdexcept>
#include <type_traits>

namespace {
using namespace RDK;
using namespace NMSDK;
using namespace NMSDK::TimeLearner;
constexpr unsigned Frequency=2000;
constexpr double ModelBudget=160.,WallBudget=1800.;
constexpr const char* Implementation="matched-legacy-native-training-v1";

void RequireMatched(bool value,const std::string& reason)
{if(!value)throw std::runtime_error(reason);}
void WriteMatched(const QString& root,const std::string& name,const QByteArray& data)
{
    QFile file(root+"/"+QString::fromStdString(name));
    RequireMatched(QDir().mkpath(QFileInfo(file).absolutePath()),"matched_training_output_directory");
    RequireMatched(file.open(QIODevice::WriteOnly|QIODevice::NewOnly),"matched_training_output_open:"+name+":"+file.errorString().toStdString());
    RequireMatched(file.write(data)==data.size(),"matched_training_output_write:"+name);
}
void WriteMatched(const QString& root,const std::string& name,const QJsonObject& value)
{WriteMatched(root,name,QJsonDocument(value).toJson());}
template<class T> QJsonArray Numbers(const std::vector<T>& values)
{
    QJsonArray result;
    for(auto value:values){RequireMatched(std::isfinite(double(value)),"matched_training_nonfinite_state");result.append(QJsonValue(double(value)));}
    return result;
}
template<class Learner> QJsonObject ControlState(Learner& owner)
{
    return {{"phase",owner.TrainingPhase.GetData()},{"need",owner.IsNeedToTrain.GetData()},
        {"failure",owner.TrainingFailureReason.GetData()},{"lengths",Numbers(owner.DendriteLength.GetData())},
        {"synapses",Numbers(owner.NumSynapse.GetData())},{"tip_rs",Numbers(owner.TipSynapseResistance.GetData())},
        {"reported_references",Numbers(owner.InitialSomaPotential.GetData())},
        {"minimum_rs",Numbers(owner.ResistanceMinByInput.GetData())},
        {"maximum_rs",Numbers(owner.ResistanceMaxByInput.GetData())}};
}

// This opt-in scientific executor runs the ACTUAL legacy scheduler or the
// actual common service. It never simulates either algorithm in test code.
template<class Learner> void TrainMatchedRole(int normalization,bool native,const QString& output,const QJsonObject& basis,
    bool closedExportRegression=false)
{
    const double modelBudget=closedExportRegression?.005:ModelBudget;
    constexpr bool branch=std::is_same_v<Learner,NNeuronTimeLearnerBranch>;
    const std::string name=std::string(branch?"Branch":"Classic")+"-"+(normalization?"Rs":"Ns");
    auto configuration=DecodeConfiguredNativeTraining(basis["cases"].toObject()[QString::fromStdString(name)].toObject()["configuration"].toObject());
    RequireMatched(configuration.model.frequencyHz==Frequency && configuration.model.inputs.size()==4 &&
        configuration.model.branch==branch && configuration.model.normalization==
            (normalization?Normalization::TipResistance:Normalization::SynapseCount) &&
        configuration.model.initialIsi==std::vector<double>({.01,.08,.16,.24}) &&
        configuration.minimumAmplitude==1e-6 && configuration.search.tolerances.amplitudeAbsolute==1e-5 &&
        configuration.search.tolerances.amplitudeRelative==0. && configuration.search.tolerances.sync==.02,
        "matched_training_basis_math_or_model_mismatch");
    const auto& core=NmsdkTests::InitEngineForPulseLibTests();
    core.environment->DestroyModel();core.environment->SetUseIndTimeStepFlag(false);
    RequireMatched(core.environment->CreateModel("NModel"),"matched_training_create_model");
    auto model=core.environment->GetModel();core.environment->GetTime().SetTime(0);
    struct Cleanup {
        UEPtr<UEnvironment> environment;UEPtr<UContainer> model;
        ~Cleanup(){if(auto net=dynamic_pointer_cast<UNet>(model))net->BreakLinks();environment->DestroyModel();}
    } cleanup{core.environment,model};
    FeedbackStorageProfileSpec profile;profile.name="MatchedColdGen_"+std::to_string(branch)+"_"+std::to_string(normalization);
    profile.frequencyHz=Frequency;profile.neuronBaseClass="NSPNeuronGen";
    const auto images=RegisterFeedbackStorageProfile(core.storage,core.environment,profile);
    auto owner=dynamic_pointer_cast<Learner>(core.storage->TakeObject(branch?"NNeuronTimeLearnerBranch":"NNeuronTimeLearner"));
    RequireMatched(bool(owner),"matched_training_missing_learner");owner->SetEnvironment(core.environment);
    owner->Name="ColdComparison";owner->ControllerVersion=1;
    owner->StructureBuildMode=1;owner->NumInputDendrite=4;owner->MaxDendriteLength=256;
    owner->NeuronClassName=images.neuronClass;owner->NormalizationMode=normalization;
    owner->DendriteLength=std::vector<int>(4,1);owner->NumSynapse=std::vector<int>(4,1);
    owner->SynapseResistanceBase=86e6;owner->TipSynapseResistance=std::vector<double>(4,86e6);
    // Both roles use automatic stop. External false in mode1 zeroes the
    // legacy target and is therefore unsuitable for a transparent handoff.
    owner->CalculateMode=0;owner->ExperimentMode=false;
    owner->EnablePostTrainTuning=false;owner->AutoCalibrateFixedLTZThreshold=false;
    owner->SyncCapacitanceTrim=0.;owner->EnableNextSegmentInhibition=false;owner->EnableSegExcInh=false;
    owner->TrainingLTZThreshold=100.;owner->FixedLTZThreshold=100.;
    owner->ResetNeuronBeforeTrainBurst=true;owner->SyncTolerance=.02;
    MDMatrix<double> pattern;pattern.Assign(4,1,0.);
    for(int i=0;i<4;++i)pattern(i,0)=configuration.model.initialIsi[std::size_t(i)];owner->InputPattern=pattern;
    UEPtr<UContainer> component=owner;RequireMatched(model->AddComponent(component)!=ForbiddenId,"matched_training_attach");
    model->SetGlobalTimeStep(Frequency);model->Init();owner->ResetToUntrainedState=true;model->Reset();
    model->Calculate();core.environment->IncreaseModelTimeByStep();
    auto neuron=owner->template GetComponentL<NPulseNeuron>("Neuron",true);
    auto source=owner->template GetComponentL<NPulseGeneratorTransit>("DatasetMatrix.Generator1",true);
    auto dataset=owner->template GetComponentL<NDatasetMatrix>("DatasetMatrix",true);
    RequireMatched(neuron && source && dataset && source->PulseCounter.GetData()==0,"matched_training_initial_graph_or_late_start");
    NativeEditSpec policy;policy.normalization=normalization?Normalization::TipResistance:Normalization::SynapseCount;
    policy.maximumCableLength=256;
    auto declaration=DescribeNativeLearnerModel(*owner,branch,policy.normalization,owner->DendriteLength.GetData(),policy);
    const auto original=NmsdkTools::IdentifyModel(neuron,{{&source->Output,"burst"}});
    RequireMatched(original["valid"].toBool(),"matched_training_invalid_initial_identity");
    // Read the legacy component's real physical bounds before ownership changes.
    // The common comparison envelope is declared from these values, not from
    // a guessed parent Rm or a fictitious universal 1..86 Mohm interval.
    const auto minima=owner->ResistanceMinByInput.GetData(),maxima=owner->ResistanceMaxByInput.GetData();
    WriteMatched(output,"legacy-resistance-envelope.json",QJsonObject{{"minimum",Numbers(minima)},
        {"maximum",Numbers(maxima)},{"mutable_input_count",3},{"fixed_reference_input",3}});
    // The legacy contract stores only M-1 tunable banks. The reference bank
    // has no R-tune interval and is added below as a fixed86 Mohm constraint.
    if(normalization)RequireMatched(minima.size()==3 && maxima.size()==3,"matched_training_missing_native_legacy_Rs_bounds");
    if(native) {
        const auto adopted=owner->AdoptNativeModel(declaration);
        RequireMatched(adopted.status==NativeModelBuildStatus::Adopted &&
            adopted.modelRevision==original["sha256"].toString().toStdString(),"matched_training_adoption_changed_initial_graph");
    }
    model->Calculate();core.environment->IncreaseModelTimeByStep();
    RequireMatched(source->PulseCounter.GetData()==0 && owner->NativeModelEditFailure().empty(),"matched_training_not_prestimulus");
    const auto actual=owner->ReadNativeParameters();RequireMatched(actual.size()==4,"matched_training_input_dimension");
    for(const auto& input:actual)RequireMatched(input.length==1 && input.synapses==1 && input.resistance==86e6,"matched_training_not_cold");
    RequireMatched(!neuron->GetComponent("LTMembrane",true),"matched_training_extra_LT_membrane");
    configuration.model=declaration;configuration.runId="matched-legacy-V2/"+name+"/"+(native?"native":"legacy");
    // Keep the valid production plan/group budgets. The short regression
    // exercises an EXTERNAL stop; shrinking the plan below one composite group
    // would reject configuration before reaching the export path under test.
    configuration.maximumModelSeconds=ModelBudget;configuration.maximumWallSeconds=WallBudget;
    configuration.search.bounds.clear();
    for(std::size_t i=0;i<4;++i) {
        const double low=normalization && i<3?minima.at(i):86e6,high=normalization && i<3?maxima.at(i):86e6;
        RequireMatched(std::isfinite(low) && std::isfinite(high) && low>0. && low<=86e6 && high>=86e6,"matched_training_invalid_legacy_Rs_envelope");
        configuration.search.bounds.push_back({1,i<3?256:1,1,normalization || i==3?1:128,low,high});
    }
    const auto encodedConfiguration=EncodeConfiguredNativeTraining(configuration);
    WriteMatched(output,"configuration.json",encodedConfiguration);
    WriteMatched(output,"initial-neuron-identity.json",NmsdkTools::IdentifyModel(neuron,{{&source->Output,"burst"}}));
    WriteMatched(output,"initial-dataset-identity.json",NmsdkTools::IdentifyModel(dataset));
    WriteMatched(output,"initial-state.json",ControlState(*owner));
    WriteMatched(output,"declaration.json",QJsonObject{{"role",native?"native_service":"ordinary_legacy_dispatch"},
        {"controller_version_property",owner->ControllerVersion.GetData()},{"calculate_mode",owner->CalculateMode.GetData()},
        {"adoption_performed",native},{"maximum_model_seconds",ModelBudget},{"maximum_wall_seconds",WallBudget},
        {"outer_model_stop_seconds",modelBudget},
        {"purpose",closedExportRegression?"closed_export_regression":"matched_scientific_Train"},
        {"native_training_started",false},{"stimulus_emitted_before_declaration",false},{"amplitude_goal","captured_per_input"},
        {"Rs_bounds_source","effective_per_input_legacy_component_before_adoption"},
        {"configured_V2_execution",false},{"source_pulse_counter",source->PulseCounter.GetData()}});
    if(native)owner->BeginNativeTraining(MakeConfiguredNativeTrainingPlan(configuration));
    else RequireMatched(owner->NativeTrainingController().State()==NativeTrainingState::Idle,"matched_training_legacy_owned_by_native");
    const double begun=core.environment->GetTime().GetDoubleTime(),wall=NativeTrainingWallTime();
    QJsonArray events;QJsonObject last;
    std::ostringstream csv;csv.imbue(std::locale::classic());csv<<std::setprecision(17)<<"model_time,source_output";
    for(unsigned i=0;i<(branch?1u:4u);++i)csv<<",soma"<<i;csv<<",LT_Potential,LT_Output\n";
    bool wallLimit=false,modelLimit=false;
    unsigned ticks=0;
    while(true) {
        const auto& service=owner->NativeTrainingController();
        if(native && service.State()==NativeTrainingState::Finished)break;
        // Classic Failed=4; Branch reserves4 for PostTune and Failed=5.
        if(!native && (!owner->IsNeedToTrain.GetData() || owner->TrainingPhase.GetData()==(branch?5:4)))break;
        wallLimit=NativeTrainingWallTime()-wall>=WallBudget;
        modelLimit=core.environment->GetTime().GetDoubleTime()-begun>=modelBudget+(native?1./Frequency:0.);
        if(wallLimit || modelLimit)break;
        model->Calculate();const double time=core.environment->GetTime().GetDoubleTime();
        neuron=owner->template GetComponentL<NPulseNeuron>("Neuron",true);
        source=owner->template GetComponentL<NPulseGeneratorTransit>("DatasetMatrix.Generator1",true);
        RequireMatched(neuron && source && source->Output.GetData().GetSize()==1 &&
            std::isfinite(source->Output(0,0)),"matched_training_live_graph_missing_or_nonfinite");
        csv<<time<<','<<source->Output(0,0);
        for(unsigned i=0;i<(branch?1u:4u);++i) {
            auto soma=neuron->template GetComponentL<NPulseMembrane>("Soma"+std::to_string(i+1),true);
            RequireMatched(soma && soma->SumPotential.GetData().GetSize()==1 && std::isfinite(soma->SumPotential(0,0)),"matched_training_nonfinite_or_missing_soma");
            csv<<','<<soma->SumPotential(0,0);
        }
        auto zone=neuron->template GetComponentL<NPulseLTZoneCommon>("LTZone",true);
        RequireMatched(zone && std::isfinite(zone->Potential.GetData()) && zone->Output.GetData().GetSize()==1 &&
            std::isfinite(zone->Output(0,0)),"matched_training_invalid_LT_sample");
        csv<<','<<zone->Potential.GetData()<<','<<zone->Output(0,0)<<'\n';
        auto state=ControlState(*owner);
        if(state!=last) {
            RequireMatched(events.size()<20000,"matched_training_control_event_bound");last=state;
            state["model_time"]=time;state["wall_elapsed"]=NativeTrainingWallTime()-wall;events.append(state);
        }
        core.environment->IncreaseModelTimeByStep();++ticks;
    }
    const auto rawFinal=ControlState(*owner);
    if(native && owner->NativeTrainingController().State()!=NativeTrainingState::Finished)owner->IsNeedToTrain=false;
    const auto& service=owner->NativeTrainingController();
    RequireMatched(!native || service.State()==NativeTrainingState::Finished,"matched_training_service_not_closed");
    RequireMatched(native || service.State()==NativeTrainingState::Idle,"matched_training_legacy_changed_to_native");
    WriteMatched(output,"train.csv",QByteArray::fromStdString(csv.str()));
    WriteMatched(output,"events.json",QJsonObject{{"events",events},{"samples",int(ticks)}});
    WriteMatched(output,"raw-final-state.json",rawFinal);
    neuron=owner->template GetComponentL<NPulseNeuron>("Neuron",true);
    dataset=owner->template GetComponentL<NDatasetMatrix>("DatasetMatrix",true);
    source=dataset->template GetComponentL<NPulseGeneratorTransit>("Generator1",true);
    const auto identity=NmsdkTools::IdentifyModel(neuron,{{&source->Output,"burst"}});
    RequireMatched(identity["valid"].toBool(),"matched_training_final_model_invalid");
    QString thresholdPath;
    for(const auto& cache:identity["model"].toObject()["caches"].toArray()) {
        const auto path=cache.toObject()["cached_ltzone"].toString();if(!path.isEmpty()){thresholdPath=path;break;}
    }
    auto zone=neuron->template GetComponentL<NPulseLTZoneCommon>("LTZone",true);
    RequireMatched(zone && !thresholdPath.isEmpty(),"matched_training_missing_final_threshold");
    const QJsonObject metadata{{"implementation_id",Implementation},{"state_kind","diagnostic"},
        {"training",QJsonObject{{"status","search_unresolved"},{"target_id","target"},{"trainer",branch?"Branch":"Classic"},
            {"normalization",normalization?"N1":"N0"},{"target_pattern",QJsonArray{.01,.08,.16,.24}},
            {"captured_per_input",QJsonArray{}},{"reference_complete",false},{"certificate",QJsonValue(QJsonValue::Null)},
            {"reason","physical_transfer_is_not_a_training_certificate"},{"capture_revision",original["sha256"]},{"capture_epoch",0}}},
        {"calibration",QJsonObject{{"status","fixed"},{"protocol","before_separate_calibration"},
            {"threshold",zone->Threshold.GetData()},{"ltzone_path",thresholdPath}}},
        {"conversion",QJsonObject{{"mode","none"}}}};
    const auto snapshot=NmsdkTools::ExportDatasetSnapshot(dataset);std::vector<std::string> additional;
    for(const auto& cls:snapshot["required_class_names"].toArray())additional.push_back(cls.toString().toStdString());
    WriteMatched(output,"dataset-snapshot.json",snapshot);
    WriteMatched(output,"physical-model-archive.json",NmsdkTools::ExportModelArchive(neuron,metadata,{{&source->Output,"burst"}},additional));
    WriteMatched(output,"final-neuron-identity.json",identity);
    // Persist the actual closed outcome BEFORE any potentially expensive history
    // serialization. A later export failure must not erase the observed Train.
    WriteMatched(output,"result.json",QJsonObject{{"kind","matched_legacy_native_training_observation"},{"schema_version",1},
        {"case_id",QString::fromStdString(name)},{"role",native?"native_service":"ordinary_legacy_dispatch"},
        {"controller_version_property",owner->ControllerVersion.GetData()},{"native_service_state",int(service.State())},
        {"training_status",native?TrainingStatusName(service.Outcome()):"legacy_uncertified"},
        {"training_reason",native?QString::fromStdString(service.Reason()):QString("legacy_phase_and_flags_reported_without_Exact_claim")},
        {"outer_model_limit",modelLimit},{"outer_wall_limit",wallLimit},{"model_elapsed",core.environment->GetTime().GetDoubleTime()-begun},
        {"wall_elapsed",NativeTrainingWallTime()-wall},{"scheduler_ticks",int(ticks)},{"raw_final_state",rawFinal},
        {"physical_model_revision",identity["sha256"]},{"recognition_assessed",false},
        {"scientific_verdict",QJsonValue(QJsonValue::Null)}});
    if(native) {
        WriteMatched(output,"native-physical-data.json",CaptureNativePhysicalModelDataAtBoundary(*owner,configuration,service,
            owner->ReadNativeParameters(),owner->ControllerVersion.GetData(),0,1,Implementation));
        // This is an explicitly adopted native service with property version1,
        // not configured V2. Its production archive and summary preserve the
        // real history without inventing a version2 portable learned package.
        const auto archive=EncodeNativeCandidateWindowServiceArchive(service);
        WriteMatched(output,"native-measurement-archive.json",archive.document);
        for(const auto& item:archive.primary)WriteMatched(output,item.first.toStdString(),item.second);
        WriteMatched(output,"native-summary.json",EncodeNativeTrainingState(service,
            identity["sha256"].toString().toStdString(),owner->ReadNativeParameters()));
        WriteMatched(output,"native-export-scope.json",QJsonObject{{"controller_version_property",owner->ControllerVersion.GetData()},
            {"configured_V2_execution",false},{"portable_learned_state",false},{"full_physical_model_archive",true},
            {"native_service_measurement_archive",true},{"controller_checkpoint",false}});
    }
}

template<class Learner> void RunMatched(int normalization,bool native,bool closedExportRegression=false)
{
    const auto root=std::getenv("TIMELEARNER_EXECUTION_OUTPUT");
    if(!root)GTEST_SKIP()<<"Explicit finite scientific Train; source graph/data and owned process limits required";
    const auto base=QString::fromLocal8Bit(root);QFile input(base+"/../native-inputs/matched-training-input.json");
    ASSERT_TRUE(input.open(QIODevice::ReadOnly))<<"Immutable matched-configuration DATA input required";
    QJsonParseError error;const auto document=QJsonDocument::fromJson(input.readAll(),&error);
    ASSERT_EQ(error.error,QJsonParseError::NoError);ASSERT_TRUE(document.isObject());
    const auto name=std::string(std::is_same_v<Learner,NNeuronTimeLearnerBranch>?"Branch":"Classic")+"-"+(normalization?"Rs":"Ns");
    const auto output=base+"/matched-training/"+QString::fromStdString(name)+
        (closedExportRegression?"/native-closed-export":native?"/native":"/legacy");
    try {TrainMatchedRole<Learner>(normalization,native,output,document.object(),closedExportRegression);}
    catch(const UException& e){FAIL()<<e.what();}
    catch(const std::exception& e){FAIL()<<e.what();}
}
TEST(TimeLearnerMatchedTraining,ClassicNsLegacy){RunMatched<NNeuronTimeLearner>(0,false);}
TEST(TimeLearnerMatchedTraining,ClassicNsNative){RunMatched<NNeuronTimeLearner>(0,true);}
TEST(TimeLearnerMatchedTraining,ClassicRsLegacy){RunMatched<NNeuronTimeLearner>(1,false);}
TEST(TimeLearnerMatchedTraining,ClassicRsNative){RunMatched<NNeuronTimeLearner>(1,true);}
TEST(TimeLearnerMatchedTraining,BranchNsLegacy){RunMatched<NNeuronTimeLearnerBranch>(0,false);}
TEST(TimeLearnerMatchedTraining,BranchNsNative){RunMatched<NNeuronTimeLearnerBranch>(0,true);}
TEST(TimeLearnerMatchedTraining,BranchRsLegacy){RunMatched<NNeuronTimeLearnerBranch>(1,false);}
TEST(TimeLearnerMatchedTraining,BranchRsNative){RunMatched<NNeuronTimeLearnerBranch>(1,true);}
// Small, real native closed boundaries exercising the exact export path above.
// These are regression checks, never credited as completed scientific Trains.
TEST(TimeLearnerMatchedTraining,ClassicNsNativeClosedExport){RunMatched<NNeuronTimeLearner>(0,true,true);}
TEST(TimeLearnerMatchedTraining,BranchRsNativeClosedExport){RunMatched<NNeuronTimeLearnerBranch>(1,true,true);}
}

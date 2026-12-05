#include <gtest/gtest.h>
#include "../../../Libraries/Nmsdk-PulseLib/Core/NNeuronTimeLearner.h"
#include "../../../Libraries/Nmsdk-PulseLib/Core/NNeuronTimeLearnerBranch.h"
#include "../../../Libraries/Nmsdk-PulseLib/Core/NDatasetMatrix.h"
#include "../../../Libraries/Nmsdk-PulseLib/Core/NPulseNeuron.h"
#include "../../../Libraries/Nmsdk-PulseLib/Core/NPulseMembrane.h"
#include "../../../Libraries/Nmsdk-PulseLib/Core/NPulseChannel.h"
#include "../../../Libraries/Nmsdk-PulseLib/Core/NPulseSynapse.h"
#include "../../../Libraries/Nmsdk-PulseLib/Core/NPulseGenerator.h"
#include "../Support/ConsoleLikeInit.h"
#include <QJsonDocument>
#include <QJsonObject>
#include <algorithm>
#include <cmath>
#include <cstdlib>
#include <filesystem>
#include <fstream>
#include <iomanip>
#include <locale>
#include <sstream>
#include <stdexcept>
#include <type_traits>
#include <vector>

namespace {
using namespace RDK;
using namespace NMSDK;
class LegacyIntegerSource : public UNet {
public:
 UProperty<int,LegacyIntegerSource,ptOutput|ptPubState> Value;
 LegacyIntegerSource():Value("Value",this){}
 LegacyIntegerSource* New(void) override{return new LegacyIntegerSource;}
};
void SaveLegacyLifecycle(const std::string& path,const std::string& bytes) {
 const char* base=std::getenv("TL_HOT_READOUT_DIR");if(!base)return;
 const auto target=std::filesystem::path(base)/"legacy-lifecycle"/path;
 std::filesystem::create_directories(target.parent_path());
 std::ofstream out(target,std::ios::binary);out<<bytes;EXPECT_TRUE(out.good());
}
template<class Owner> struct LegacyFixture {
 const NmsdkTests::ConsoleInitResult& core;
 UEPtr<UNet> model;
 UEPtr<Owner> owner;
 UEPtr<NPulseNeuron> neuron;
 UEPtr<NPulseGeneratorTransit> generator;
 UEPtr<NDatasetMatrix> dataset;
 static constexpr bool branch=std::is_same_v<Owner,NNeuronTimeLearnerBranch>;
 LegacyFixture(int normalization):core(NmsdkTests::InitEngineForPulseLibTests()) {
  core.environment->DestroyModel();
  if(!core.environment->CreateModel("NModel"))throw std::runtime_error("legacy_fixture_model");
  model=dynamic_pointer_cast<UNet>(core.environment->GetModel());model->SetGlobalTimeStep(2000);
  owner=dynamic_pointer_cast<Owner>(core.storage->TakeObject(branch?"NNeuronTimeLearnerBranch":"NNeuronTimeLearner"));
  if(!owner)throw std::runtime_error("legacy_fixture_storage_owner");
  owner->Name="Learner";owner->ControllerVersion=1;owner->StructureBuildMode=1;
  owner->NumInputDendrite=2;owner->DendriteLength=std::vector<int>(2,1);owner->NumSynapse=std::vector<int>(2,1);
  owner->TipSynapseResistance=std::vector<double>(2,86e6);owner->InitialSomaPotential=std::vector<double>(2,.015);
  owner->NormalizationMode=normalization;owner->CalculateMode=1;owner->EnablePostTrainTuning=false;
  owner->SyncCapacitanceTrim=0;owner->TrainingLTZThreshold=100.;owner->FixedLTZThreshold=100.;owner->LTZThreshold=100.;
  MDMatrix<double> pattern;pattern.Assign(2,1,.01);owner->InputPattern=pattern;owner->IsNeedToTrain=true;
  if(model->AddComponent(owner)==ForbiddenId)throw std::runtime_error("legacy_fixture_attach");
  core.environment->ModelInit();
  neuron=owner->template GetComponentL<NPulseNeuron>("Neuron",true);
  generator=owner->template GetComponentL<NPulseGeneratorTransit>("DatasetMatrix.Generator1",true);
  dataset=owner->template GetComponentL<NDatasetMatrix>("DatasetMatrix",true);
  if(!neuron||!generator||!dataset||!owner->NativeModelEditFailure().empty())throw std::runtime_error("legacy_fixture_initial_graph");
 }
 ~LegacyFixture(){core.environment->DestroyModel();}
 void InvalidateForBuild(int mode) {
  // Equal property assignment may skip the setter: call the native invalidator.
  if(!owner->SetStructureBuildMode(1))throw std::runtime_error("legacy_fixture_invalidate");
  owner->StructureBuildMode.SetDataDirect(mode);
  if(owner->IsReady())throw std::runtime_error("legacy_fixture_still_ready");
 }
};
enum class LegacyFault {BuildStructure,BuildBounds,ResetUntrained,ResetDataset};
template<class Owner> void FailingLifecycle(LegacyFault fault,const char* operation) {
 LegacyFixture<Owner> f(fault==LegacyFault::ResetDataset?0:1);
 const double legalRatio=f.owner->MaxSynapseToMembraneResistanceRatio.GetData();
 UEPtr<LegacyIntegerSource> source;
 if(fault==LegacyFault::ResetDataset) {
  source=UEPtr<LegacyIntegerSource>(new LegacyIntegerSource);source->SetStorage(f.core.storage);source->SetEnvironment(f.core.environment);
  source->Default();source->Name="IncompatibleDatasetCount";source->Activity=true;source->SetGlobalTimeStep(2000);
  UEPtr<UContainer> c=source;ASSERT_NE(f.model->AddComponent(c),ForbiddenId);source->Init();source->Value=3;
  ASSERT_TRUE(f.dataset->MaxSpikesPerFeature.SetPointer(0,&source->Value));ASSERT_EQ(f.dataset->MaxSpikesPerFeature.GetData(),3);
 } else {
  f.owner->MaxSynapseToMembraneResistanceRatio.SetDataDirect(.5);
  ASSERT_DOUBLE_EQ(f.owner->MaxSynapseToMembraneResistanceRatio.GetData(),.5);
 }
 bool lifecycle;
 if(fault==LegacyFault::BuildStructure||fault==LegacyFault::BuildBounds) {
  f.InvalidateForBuild(fault==LegacyFault::BuildStructure?1:0);lifecycle=f.owner->Build();
 } else {
  if(fault==LegacyFault::ResetUntrained)f.owner->ResetToUntrainedState=true;
  lifecycle=f.owner->Reset();
 }
 EXPECT_TRUE(lifecycle);
 const std::string diagnostic=std::string("legacy_lifecycle_")+operation+"_failed";
 EXPECT_EQ(f.owner->NativeModelEditFailure(),diagnostic);
 EXPECT_EQ(f.owner->NativeTrainingController().Outcome(),TimeLearner::TrainingStatus::InvalidModel);
 EXPECT_EQ(f.owner->NativeTrainingController().Reason(),diagnostic);
 EXPECT_FALSE(f.owner->NativeTrainingController().Certificate());EXPECT_FALSE(f.owner->IsNeedToTrain.GetData());
 const auto pulses=f.generator->PulseCounter.GetData();
 for(int i=0;i<8;++i){EXPECT_TRUE(f.model->Calculate());f.core.environment->IncreaseModelTimeByStep();}
 EXPECT_EQ(f.generator->PulseCounter.GetData(),pulses);
 EXPECT_TRUE(f.owner->Reset());EXPECT_EQ(f.owner->NativeModelEditFailure(),diagnostic);
 QJsonObject result{{"operation",operation},{"lifecycle_return",lifecycle},{"diagnostic",QString::fromStdString(f.owner->NativeModelEditFailure())},
  {"invalid_model",f.owner->NativeTrainingController().Outcome()==TimeLearner::TrainingStatus::InvalidModel},
  {"has_certificate",bool(f.owner->NativeTrainingController().Certificate())},{"pulse_counter_unchanged",f.generator->PulseCounter.GetData()==pulses}};
 if(source) {
  ASSERT_TRUE(f.dataset->MaxSpikesPerFeature.ResetPointer(0,&source->Value));
  ASSERT_TRUE(f.dataset->SetMaxSpikesPerFeature(2));
 } else f.owner->MaxSynapseToMembraneResistanceRatio.SetDataDirect(legalRatio);
 f.owner->Delay=.001;f.owner->IsNeedToTrain=true;f.InvalidateForBuild(1);EXPECT_TRUE(f.owner->Build());
 EXPECT_TRUE(f.owner->NativeModelEditFailure().empty());
 EXPECT_EQ(f.owner->NativeTrainingController().Outcome(),TimeLearner::TrainingStatus::Searching);
 EXPECT_FALSE(f.owner->NativeTrainingController().Certificate());
 f.core.environment->Reset();
 auto repairedGenerator=f.owner->template GetComponentL<NPulseGeneratorTransit>("DatasetMatrix.Generator1",true);ASSERT_TRUE(repairedGenerator);
 auto repairedDataset=f.owner->template GetComponentL<NDatasetMatrix>("DatasetMatrix",true);ASSERT_TRUE(repairedDataset);
 // Bound the observation by the effective inter-sample gap, not requested Delay.
 // Observe the first positive counter; a later fixed endpoint can miss it when
 // legacy burst control has reset the counter. This is not a first-onset estimate.
 const double effectiveDelay=repairedDataset->Delay.GetData();
 ASSERT_TRUE(std::isfinite(effectiveDelay)&&effectiveDelay>=0.&&effectiveDelay<10.);
 const int recoveryTicks=static_cast<int>(std::ceil((effectiveDelay+.1)*2000.));
 int observedTicks=0;
 while(observedTicks<recoveryTicks&&repairedGenerator->PulseCounter.GetData()==0) {
  EXPECT_TRUE(f.model->Calculate());f.core.environment->IncreaseModelTimeByStep();++observedTicks;
 }
 EXPECT_GT(repairedGenerator->PulseCounter.GetData(),0);
 EXPECT_TRUE(f.owner->NativeModelEditFailure().empty());
 result["repaired_build_diagnostic_clear"]=f.owner->NativeModelEditFailure().empty();
 result["repaired_pulse_counter"]=repairedGenerator->PulseCounter.GetData();
 result["repaired_effective_dataset_delay_s"]=effectiveDelay;
 result["repaired_observed_ticks"]=observedTicks;
 result["repaired_declared_maximum_ticks"]=recoveryTicks;
 SaveLegacyLifecycle(std::string(LegacyFixture<Owner>::branch?"Branch-":"Classic-")+operation+".json",QJsonDocument(result).toJson().toStdString());
}
template<class Owner> void HealthyLifecycle(int normalization) {
 LegacyFixture<Owner> f(normalization);f.owner->IsNeedToTrain=false;f.InvalidateForBuild(0);
 f.neuron->StructureBuildMode=0;f.neuron->UseElementDefaults=false;
 auto channel=f.neuron->template GetComponentL<NPulseChannel>("Soma1.ExcChannel",true);ASSERT_TRUE(channel);
 auto synapse=f.neuron->template GetComponentL<NPulseSynapse>("Dendrite1_1.ExcSynapse1",true);ASSERT_TRUE(synapse);
 const double capacity=channel->Capacity.GetData(),resistance=synapse->Resistance.GetData();
 const auto lengths=f.owner->DendriteLength.GetData(),counts=f.owner->NumSynapse.GetData();
 std::vector<std::vector<double>> reference;double maximum=0.;std::ostringstream trace;trace.imbue(std::locale::classic());trace<<std::setprecision(17)<<"time_s,input,before,after\n";
 auto soma=f.neuron->template GetComponentL<NPulseMembrane>("Soma1",true);ASSERT_TRUE(soma);
 f.core.environment->Reset();
 for(int i=0;i<1000;++i){f.model->Calculate();f.core.environment->IncreaseModelTimeByStep();reference.push_back({f.generator->Output(0,0),soma->SumPotential(0,0)});maximum=std::max(maximum,std::abs(reference.back()[1]));}
 ASSERT_GT(maximum,1e-8);f.InvalidateForBuild(0);EXPECT_TRUE(f.owner->Build());f.core.environment->Reset();
 EXPECT_TRUE(f.owner->NativeModelEditFailure().empty());EXPECT_DOUBLE_EQ(channel->Capacity.GetData(),capacity);EXPECT_DOUBLE_EQ(synapse->Resistance.GetData(),resistance);
 EXPECT_EQ(f.owner->DendriteLength.GetData(),lengths);EXPECT_EQ(f.owner->NumSynapse.GetData(),counts);
 for(int i=0;i<1000;++i){EXPECT_TRUE(f.model->Calculate());f.core.environment->IncreaseModelTimeByStep();EXPECT_DOUBLE_EQ(f.generator->Output(0,0),reference[i][0]);EXPECT_DOUBLE_EQ(soma->SumPotential(0,0),reference[i][1]);trace<<i/2000.<<','<<reference[i][0]<<','<<reference[i][1]<<','<<soma->SumPotential(0,0)<<'\n';}
 SaveLegacyLifecycle(std::string(LegacyFixture<Owner>::branch?"Branch-":"Classic-")+(normalization?"Rs":"Ns")+"-healthy.csv",trace.str());
}
}
TEST(LegacyLifecycleReturn,ClassicBuildStructureFailureIsTyped){FailingLifecycle<NNeuronTimeLearner>(LegacyFault::BuildStructure,"build_structure");}
TEST(LegacyLifecycleReturn,ClassicBuildBoundsFailureIsTyped){FailingLifecycle<NNeuronTimeLearner>(LegacyFault::BuildBounds,"build_bounds");}
TEST(LegacyLifecycleReturn,ClassicResetUntrainedFailureIsTyped){FailingLifecycle<NNeuronTimeLearner>(LegacyFault::ResetUntrained,"reset_untrained");}
TEST(LegacyLifecycleReturn,ClassicResetDatasetFailureIsTyped){FailingLifecycle<NNeuronTimeLearner>(LegacyFault::ResetDataset,"reset_dataset");}
TEST(LegacyLifecycleReturn,BranchBuildStructureFailureIsTyped){FailingLifecycle<NNeuronTimeLearnerBranch>(LegacyFault::BuildStructure,"build_structure");}
TEST(LegacyLifecycleReturn,BranchBuildBoundsFailureIsTyped){FailingLifecycle<NNeuronTimeLearnerBranch>(LegacyFault::BuildBounds,"build_bounds");}
TEST(LegacyLifecycleReturn,BranchResetUntrainedFailureIsTyped){FailingLifecycle<NNeuronTimeLearnerBranch>(LegacyFault::ResetUntrained,"reset_untrained");}
TEST(LegacyLifecycleReturn,BranchResetDatasetFailureIsTyped){FailingLifecycle<NNeuronTimeLearnerBranch>(LegacyFault::ResetDataset,"reset_dataset");}
TEST(LegacyLifecycleReturn,ClassicHealthyNsBuildResetKeepsResponse){HealthyLifecycle<NNeuronTimeLearner>(0);}
TEST(LegacyLifecycleReturn,ClassicHealthyRsBuildResetKeepsResponse){HealthyLifecycle<NNeuronTimeLearner>(1);}
TEST(LegacyLifecycleReturn,BranchHealthyNsBuildResetKeepsResponse){HealthyLifecycle<NNeuronTimeLearnerBranch>(0);}
TEST(LegacyLifecycleReturn,BranchHealthyRsBuildResetKeepsResponse){HealthyLifecycle<NNeuronTimeLearnerBranch>(1);}

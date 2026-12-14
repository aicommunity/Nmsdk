#include <gtest/gtest.h>
#include "TimeLearner/AxoneReceiverEdit.h"
#include "TimeLearner/NativeModelBuilder.h"
#include "TimeLearner/StorageProfiles.h"
#include "TimeLearner/AxoneConductionObservation.h"
#include "NAxoneDelay.h"
#include "../Support/ConsoleLikeInit.h"
#include <QJsonDocument>
#include <QDir>
#include <QFile>
#include <cmath>
#include <cstdlib>
#include <iomanip>
#include <locale>
#include <sstream>
#include <stdexcept>

namespace {
using namespace RDK;using namespace NMSDK;using namespace NMSDK::TimeLearner;
class AxoneReceiverEdit:public ::testing::Test {
protected:
    UEPtr<UStorage> storage;UEPtr<UEnvironment> environment;UEPtr<UNet> model;
    UEPtr<NPulseNeuron> receiver,other;UEPtr<NDatasetMatrix> dataset;UEPtr<NPulseGeneratorTransit> source;
    UEPtr<NAxoneDelay> first,second;AxoneReceiverEditContext context;ULongTime originalTime=0;int waveIndex=0;
    void SetUp()override{
        const auto& core=NmsdkTests::InitEngineForPulseLibTests();storage=core.storage;environment=core.environment;
        ASSERT_TRUE(storage);ASSERT_TRUE(environment);originalTime=environment->GetTime().GetTime();environment->DestroyModel();
        environment->SetUseIndTimeStepFlag(false);ASSERT_TRUE(environment->CreateModel("NModel"));
        model=dynamic_pointer_cast<UNet>(environment->GetModel());ASSERT_TRUE(model);model->SetGlobalTimeStep(2000);environment->GetTime().SetTime(0);
        StorageProfileSpec profile;profile.name="AxoneReceiverEdit_"+std::string(::testing::UnitTest::GetInstance()->current_test_info()->name());
        profile.neuronBaseClass="NSPNeuronGen";profile.frequencyHz=2000;profile.initialThreshold=1.;profile.body.feedbackGain=2.;
        const auto images=RegisterStorageProfile(storage,environment,profile);
        NativeModelSpec spec;spec.neuronClass=images.neuronClass;spec.frequencyHz=2000;spec.initialIsi={.01,.08};
        spec.inputs={{1,1,86e6},{1,1,86e6}};spec.allocatedCableLengths={1,1};spec.editPolicy.maximumCableLength=1;
        const auto built=ConstructNativeLearnerModel(*model,spec);ASSERT_EQ(built.status,NativeModelBuildStatus::Constructed)<<built.reason;
        receiver=model->GetComponentL<NPulseNeuron>("Neuron",true);dataset=model->GetComponentL<NDatasetMatrix>("DatasetMatrix",true);
        ASSERT_TRUE(receiver);ASSERT_TRUE(dataset);source=dataset->GetComponentL<NPulseGeneratorTransit>("Generator1",true);ASSERT_TRUE(source);
        dataset->StateGeneration=1;dataset->TimeGeneration=1.;dataset->Delay=2.;dataset->LoopSamples=false;dataset->AdvanceSampleAfterBurst=false;
        source->Amplitude=1.;source->PulseLength=.001;source->FrequencyDeviation=0.;source->UseTransitSignal=false;source->UsePatternOutput=false;
        first=Take<NAxoneDelay>("NAxoneDelay","First");second=Take<NAxoneDelay>("NAxoneDelay","Second");ASSERT_TRUE(first);ASSERT_TRUE(second);
        first->DelayTime=.001;second->DelayTime=.001;
        for(int i=1;i<=2;++i){const auto bank="Neuron.Dendrite"+std::to_string(i)+"_1.ExcSynapse1";
            model->BreakLink("DatasetMatrix.Generator1","Output",bank,"Input");
            auto synapse=model->GetComponentL<NPulseSynapseCommon>(bank,true);ASSERT_TRUE(synapse);synapse->Input.DetachFrom();
            ASSERT_TRUE(model->CreateLink("DatasetMatrix.Generator1","Output",i==1?"First":"Second","Input"));
            ASSERT_TRUE(model->CreateLink(i==1?"First":"Second","Output",bank,"Input"));
        }
        other=Take<NPulseNeuron>(images.neuronClass,"Other");ASSERT_TRUE(other);
        other->StructureBuildMode=2;other->NumSomaMembraneParts=2;other->NumDendriteMembranePartsVec=std::vector<int>{1,1};other->Build();
        for(int i=1;i<=2;++i){
            const auto path="Dendrite"+std::to_string(i)+"_1";auto membrane=other->GetComponentL<NPulseMembrane>(path,true);ASSERT_TRUE(membrane);
            if(membrane->NumExcitatorySynapses.GetData()!=1){membrane->NumExcitatorySynapses=1;membrane->Build();}
            auto synapse=membrane->GetComponentL<NPulseSynapseCommon>("ExcSynapse1",true);ASSERT_TRUE(synapse);synapse->Resistance=86e6;
            ASSERT_TRUE(model->CreateLink("DatasetMatrix.Generator1","Output","Other."+path+".ExcSynapse1","Input"));
        }
        ASSERT_TRUE(model->SetComponentPosition("DatasetMatrix",0));ASSERT_TRUE(model->SetComponentPosition("First",1));
        ASSERT_TRUE(model->SetComponentPosition("Second",2));ASSERT_TRUE(model->SetComponentPosition("Neuron",3));ASSERT_TRUE(model->SetComponentPosition("Other",4));
        const auto marker=model->OperationFailureSequence();model->Init();model->Reset();
        ASSERT_TRUE(model->IsReady());ASSERT_TRUE(model->IsInit());ASSERT_FALSE(model->HasOperationFailureSince(marker));
        context.network=model;context.receiver=receiver;context.banks={{"Dendrite1_1","first",&first->Output},{"Dendrite2_1","second",&second->Output}};
        context.checkLease=[]{};
        ASSERT_EQ(ReadAxoneReceivingBanks(context),(std::vector<AxoneBankParameters>{{1,86e6},{1,86e6}}));
    }
    template<class T> UEPtr<T> Take(const std::string& image,const char* name){
        auto object=dynamic_pointer_cast<T>(storage->TakeObject(image));if(!object)return {};
        object->Name=name;object->SetEnvironment(environment);object->SetGlobalTimeStep(2000);UEPtr<UContainer> base=object;
        if(model->AddComponent(base)==ForbiddenId)return {};return object;
    }
    void TearDown()override{if(model)model->BreakLinks();if(environment){environment->DestroyModel();environment->GetTime().SetTime(originalTime);}}
    QJsonObject Identity(){return NmsdkTools::IdentifyModel(receiver,{{&first->Output,"first"},{&second->Output,"second"}});}
    std::string Revision(){return Identity()["sha256"].toString().toStdString();}
    QJsonObject OtherIdentity(){return NmsdkTools::IdentifyModel(other,{{&source->Output,"source"}});}
    void Save(const std::string& suffix,const QByteArray& payload){
        const auto output=std::getenv("TIMELEARNER_EXECUTION_OUTPUT");if(!output)return;
        const auto folder=QDir(QString::fromLocal8Bit(output)).filePath("AxoneReceiverEdit");
        if(!QDir().mkpath(folder))throw std::runtime_error("receiver_edit_fixture_output_directory");
        const auto name=std::string(::testing::UnitTest::GetInstance()->current_test_info()->name())+"_"+suffix;
        QFile file(QDir(folder).filePath(QString::fromStdString(name)));
        if(!file.open(QIODevice::WriteOnly|QIODevice::NewOnly) || file.write(payload)!=payload.size() || !file.flush())
            throw std::runtime_error("receiver_edit_fixture_output_write");
    }
    void Record(const char* step,const AxoneReceiverEditResult& result,const QJsonObject& sourceBefore,const QJsonObject& otherBefore){
        const QJsonObject value{{"kind","axone_receiving_bank_edit_check"},{"schema_version",1},{"step",step},
            {"status",int(result.status)},{"reason",QString::fromStdString(result.reason)},
            {"model_may_have_changed",result.modelMayHaveChanged},{"rollback_verified",result.rollbackVerified},{"no_op",result.noOp},
            {"before_identity",result.beforeIdentity},{"preview_identity",result.previewIdentity},{"after_identity",result.afterIdentity},
            {"integration_admission",result.integrationAdmission},{"rollback_snapshot",result.rollbackSnapshot},
            {"source_identity_before",sourceBefore},{"source_identity_after",NmsdkTools::IdentifyModel(dataset)},
            {"other_identity_before",otherBefore},{"other_identity_after",OtherIdentity()},
            {"training",false},{"scientific_verdict",QJsonValue(QJsonValue::Null)}};
        Save(std::string(step)+".json",QJsonDocument(value).toJson());
    }
    AxoneReceiverEditResult Apply(const std::vector<AxoneBankParameters>& values,const std::string& revision,const char* step){
        const auto sourceBefore=NmsdkTools::IdentifyModel(dataset),otherBefore=OtherIdentity();
        const auto result=ApplyAxoneReceivingBanks(context,values,revision);Record(step,result,sourceBefore,otherBefore);return result;
    }
    std::vector<double> OtherWave(){
        environment->GetTime().SetTime(0);model->Reset();auto soma=other->GetComponentL<NPulseMembrane>("Soma1",true);
        if(!soma)throw std::runtime_error("receiver_edit_fixture_other_soma");std::vector<double> result;
        const auto marker=model->OperationFailureSequence();std::vector<double> sourceWave;
        std::ostringstream csv;csv.imbue(std::locale::classic());csv<<std::setprecision(17)<<"tick,time,source,other_soma1\n";
        for(int tick=0;tick<=600;++tick){model->Calculate();if(model->HasOperationFailureSince(marker))throw std::runtime_error("receiver_edit_fixture_calculation_failed");
            const auto value=soma->SumPotential.GetData();if(value.GetSize()!=1 || !std::isfinite(value(0,0)))throw std::runtime_error("receiver_edit_fixture_nonfinite");
            const double time=environment->GetTime().GetDoubleTime();const auto stimulus=source->Output.GetData();
            if(std::abs(time-tick/2000.)>1e-12 || stimulus.GetSize()!=1 || !std::isfinite(stimulus(0,0)))throw std::runtime_error("receiver_edit_fixture_source_or_clock");
            result.push_back(value(0,0));sourceWave.push_back(stimulus(0,0));csv<<tick<<','<<time<<','<<stimulus(0,0)<<','<<value(0,0)<<'\n';
            environment->IncreaseModelTimeByStep();}
        const auto events=ExtractAxonePulseEvents(sourceWave,.5);
        if(events.size()!=2 || events[0].onsetTick!=20 || events[1].onsetTick!=180)throw std::runtime_error("receiver_edit_fixture_source_events");
        Save("other_wave"+std::to_string(waveIndex++)+".csv",QByteArray::fromStdString(csv.str()));
        return result;
    }
};
TEST_F(AxoneReceiverEdit, SynapseCountEditPreservesSharedSourceOtherReceiverAndFixedReference){
    const auto beforeOther=OtherIdentity();ASSERT_TRUE(beforeOther["valid"].toBool());const auto waveform=OtherWave();
    const auto before=Identity(),sourceBefore=NmsdkTools::IdentifyModel(dataset);const auto time=environment->GetTime().GetTime();
    auto values=ReadAxoneReceivingBanks(context);values[0].synapses=2;
    const auto result=Apply(values,before["sha256"].toString().toStdString(),"edit");
    ASSERT_EQ(result.status,AxoneReceiverEditStatus::Applied)<<result.reason;EXPECT_FALSE(result.noOp);
    EXPECT_EQ(result.previewIdentity,result.afterIdentity);EXPECT_EQ(ReadAxoneReceivingBanks(context),values);
    EXPECT_EQ(environment->GetTime().GetTime(),time);EXPECT_EQ(NmsdkTools::IdentifyModel(dataset),sourceBefore);EXPECT_EQ(OtherIdentity(),beforeOther);
    EXPECT_EQ(OtherWave(),waveform);
}
TEST_F(AxoneReceiverEdit, ResistanceEditUsesActualExternalPortsAndKeepsReference){
    context.normalization=Normalization::TipResistance;auto values=ReadAxoneReceivingBanks(context);values[0].resistance=43e6;
    const auto otherBefore=OtherIdentity();const auto result=Apply(values,Revision(),"edit");
    ASSERT_EQ(result.status,AxoneReceiverEditStatus::Applied)<<result.reason;EXPECT_EQ(ReadAxoneReceivingBanks(context),values);
    EXPECT_EQ(result.afterIdentity,result.previewIdentity);EXPECT_EQ(OtherIdentity(),otherBefore);
}
TEST_F(AxoneReceiverEdit, RejectsUnsafeResistanceBeforeWritingLiveReceiver){
    context.normalization=Normalization::TipResistance;context.minimumResistance=1.;const auto before=Identity();
    auto values=ReadAxoneReceivingBanks(context);values[0].resistance=1.;const auto result=Apply(values,Revision(),"unsafe");
    EXPECT_EQ(result.status,AxoneReceiverEditStatus::Rejected)<<result.reason;EXPECT_FALSE(result.modelMayHaveChanged);EXPECT_EQ(Identity(),before);
}
TEST_F(AxoneReceiverEdit, LeaseLossAfterApplyRestoresCompleteOldIdentityAndLinks){
    int checks=0;context.checkLease=[&]{if(++checks==3)throw std::runtime_error("fixture_lease_lost");};
    const auto before=Identity(),otherBefore=OtherIdentity();auto values=ReadAxoneReceivingBanks(context);values[0].synapses=2;
    const auto result=Apply(values,Revision(),"rollback");EXPECT_EQ(result.status,AxoneReceiverEditStatus::Failed)<<result.reason;
    EXPECT_TRUE(result.rollbackVerified)<<result.reason;EXPECT_FALSE(result.modelMayHaveChanged);EXPECT_EQ(Identity(),before);EXPECT_EQ(OtherIdentity(),otherBefore);
}
TEST_F(AxoneReceiverEdit, StaleRevisionAndChangedReferenceAreRejected){
    const auto before=Identity();auto values=ReadAxoneReceivingBanks(context);values[0].synapses=2;
    const auto stale=Apply(values,"stale","stale");
    EXPECT_EQ(stale.status,AxoneReceiverEditStatus::Rejected);EXPECT_EQ(Identity(),before);
    values=ReadAxoneReceivingBanks(context);values.back().synapses=2;
    const auto reference=Apply(values,Revision(),"reference");
    EXPECT_EQ(reference.status,AxoneReceiverEditStatus::Rejected);EXPECT_EQ(Identity(),before);
}
TEST_F(AxoneReceiverEdit, ForeignSynapseOutputConsumerRejectsBankReplacement){
    auto foreign=Take<NAxoneDelay>("NAxoneDelay","Foreign");ASSERT_TRUE(foreign);foreign->Init();
    for(const std::string port:{"Output","OutInCopy"}){
        ASSERT_TRUE(model->CreateLink("Neuron.Dendrite1_1.ExcSynapse1",port,"Foreign","Input"));
        const auto before=Identity();auto values=std::vector<AxoneBankParameters>{{2,86e6},{1,86e6}};
        const auto result=Apply(values,Revision(),port.c_str());EXPECT_EQ(result.status,AxoneReceiverEditStatus::Rejected);EXPECT_EQ(Identity(),before);
        model->BreakLink("Neuron.Dendrite1_1.ExcSynapse1",port,"Foreign","Input");foreign->Input.DetachFrom();
    }
}
TEST_F(AxoneReceiverEdit, MissingLeaseCheckCannotApplyEvenNoOp){
    const auto values=ReadAxoneReceivingBanks(context);const auto before=Identity();context.checkLease={};
    const auto result=Apply(values,Revision(),"missing_lease");
    EXPECT_EQ(result.status,AxoneReceiverEditStatus::Rejected);EXPECT_EQ(Identity(),before);
}
TEST_F(AxoneReceiverEdit, NoOpDoesNotRebuildPhysicalGraph){
    const auto before=Identity();const auto life=receiver->ObserveLifecycle();const auto values=ReadAxoneReceivingBanks(context);
    const auto result=Apply(values,Revision(),"noop");ASSERT_EQ(result.status,AxoneReceiverEditStatus::Applied)<<result.reason;
    EXPECT_TRUE(result.noOp);EXPECT_FALSE(result.modelMayHaveChanged);EXPECT_TRUE(life.IsCurrent());EXPECT_EQ(Identity(),before);
}
}

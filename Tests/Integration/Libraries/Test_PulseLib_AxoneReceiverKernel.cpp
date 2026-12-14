#include <gtest/gtest.h>
#include "TimeLearner/NativeModelBuilder.h"
#include "TimeLearner/StorageProfiles.h"
#include "TimeLearner/MeasuredResponse.h"
#include "TimeLearner/ModelIdentity.h"
#include "TimeLearner/ModelArchive.h"
#include "NPulseChannel.h"
#include "NPulseSynapse.h"
#include "NPulseLTZoneCommon.h"
#include "../../../Rdk/Core/Engine/UExceptionLogger.h"
#include "../Support/ConsoleLikeInit.h"
#include <QCryptographicHash>
#include <QDir>
#include <QFile>
#include <QJsonArray>
#include <QJsonDocument>
#include <algorithm>
#include <cmath>
#include <cstdlib>
#include <iomanip>
#include <locale>
#include <sstream>
#include <stdexcept>
#include <vector>

namespace {
using namespace RDK;using namespace NMSDK;using namespace NMSDK::TimeLearner;
constexpr unsigned Frequency=20000,LastTick=8000;
void Need(bool value,const char* reason){if(!value)throw std::runtime_error(reason);}
double Scalar(const MDMatrix<double>& value){Need(value.GetSize()==1 && std::isfinite(value(0,0)),"receiver_kernel_scalar");return value(0,0);}
struct KernelCase {bool branch;double capacity;std::string id;};
QJsonObject FixedModel(const QJsonObject& identity){
    Need(identity["valid"].toBool(),"receiver_kernel_invalid_identity");
    auto model=identity["model"].toObject();auto nodes=model["nodes"].toArray();unsigned sources=0;
    for(int i=0;i<nodes.size();++i){auto node=nodes[i].toObject();
        if(node["path"]!=QJsonValue("$.DatasetMatrix.Generator1"))continue;
        auto parameters=node["parameters"].toObject();Need(parameters.contains("Frequency") && parameters.contains("Delay"),"receiver_kernel_missing_source_controls");
        parameters.remove("Frequency");parameters.remove("Delay");node["parameters"]=parameters;nodes[i]=node;++sources;
    }
    Need(sources==1,"receiver_kernel_source_not_unique");model["nodes"]=nodes;return model;
}
QJsonObject Features(const std::vector<ResponseSample>& values){
    const auto extracted=ExtractMeasuredResponse(values,values.front().rawPotential,1e-9);
    Need(extracted.validity==ResponseFeatureValidity::Valid && extracted.globalMaximum && !extracted.globalMaximumClipped,"receiver_kernel_peak_incomplete");
    const auto peak=*extracted.globalMaximum;const double half=values.front().rawPotential+.5*peak.amplitude;
    std::size_t left=peak.firstSample,right=peak.lastSample;
    while(left && values[left-1].rawPotential>=half)--left;
    while(right+1<values.size() && values[right+1].rawPotential>=half)++right;
    Need(left>0 && right+1<values.size(),"receiver_kernel_half_height_clipped");
    const auto crossing=[&](std::size_t a,std::size_t b){
        const auto& x=values[a];const auto& y=values[b];Need(x.rawPotential!=y.rawPotential,"receiver_kernel_crossing_flat");
        return x.time+(half-x.rawPotential)*(y.time-x.time)/(y.rawPotential-x.rawPotential);};
    const double rise=crossing(left-1,left),fall=crossing(right,right+1),width=fall-rise;
    Need(std::isfinite(width) && width>0.,"receiver_kernel_invalid_width");
    return {{"baseline",values.front().rawPotential},{"peak_amplitude",peak.amplitude},{"raw_peak",peak.rawPotential},
        {"peak_time",peak.time},{"plateau_end",peak.plateauEnd},{"half_height",half},{"half_rise",rise},{"half_fall",fall},
        {"fwhm_s",width},{"positive_maxima",int(extracted.positiveMaxima.size())},
        {"suggested_sync_tolerance_s",std::max(2./Frequency,.05*width)},
        {"rule","max(2dt,0.05*FWHM); linear interpolation of adjacent recorded half-height samples"}};
}
class AxoneReceiverKernel:public ::testing::Test,public ::testing::WithParamInterface<KernelCase>{
protected:
    UEPtr<UStorage> storage;UEPtr<UEnvironment> environment;UEPtr<UNet> model;
    UEPtr<UExceptionLogger> logger;ULongTime oldTime=0;unsigned oldMask=0;
    void SetUp()override{
        const auto& core=NmsdkTests::InitEngineForPulseLibTests();storage=core.storage;environment=core.environment;
        ASSERT_TRUE(storage);ASSERT_TRUE(environment);oldTime=environment->GetTime().GetTime();environment->DestroyModel();
        environment->SetUseIndTimeStepFlag(false);ASSERT_TRUE(environment->CreateModel("NModel"));
        model=dynamic_pointer_cast<UNet>(environment->GetModel());ASSERT_TRUE(model);model->SetGlobalTimeStep(Frequency);environment->GetTime().SetTime(0);
        logger=UEPtr<UExceptionLogger>(environment->GetLogger().Get());ASSERT_TRUE(logger);oldMask=logger->GetDebugSysEventsMask();
        logger->SetDebugSysEventsMask(oldMask & ~unsigned(RDK_SYS_DEBUG_PROPERTIES));
    }
    void TearDown()override{
        if(logger)logger->SetDebugSysEventsMask(oldMask);if(model)model->BreakLinks();
        if(environment){environment->DestroyModel();environment->GetTime().SetTime(oldTime);}
    }
    void Save(const std::string& name,const QByteArray& raw){
        const auto output=std::getenv("TIMELEARNER_EXECUTION_OUTPUT");if(!output)return;
        const auto folder=QDir(QString::fromLocal8Bit(output)).filePath("AxoneReceiverKernel/"+QString::fromStdString(GetParam().id));
        Need(QDir().mkpath(folder),"receiver_kernel_output_directory");QFile file(QDir(folder).filePath(QString::fromStdString(name)));
        Need(file.open(QIODevice::WriteOnly|QIODevice::NewOnly) && file.write(raw)==raw.size() && file.flush(),"receiver_kernel_output_write");
    }
};
TEST_P(AxoneReceiverKernel, MeasuresCommonShortPathBeforeAnyDelaySearch){
    const auto c=GetParam();StorageProfileSpec profile;profile.name="AxoneReceiverKernel_"+c.id;
    profile.neuronBaseClass="NSPNeuronGen";profile.frequencyHz=Frequency;profile.initialThreshold=1.;profile.body.feedbackGain=2.;
    profile.body.excChannel.capacity=c.capacity;profile.body.inhChannel.capacity=c.capacity;
    const auto images=RegisterStorageProfile(storage,environment,profile);
    NativeModelSpec spec;spec.frequencyHz=Frequency;spec.neuronClass=images.neuronClass;spec.branch=c.branch;
    spec.inputs.assign(4,NativeInitialInput{1,1,86e6});spec.initialIsi={.01,.08,.16,.24};
    spec.allocatedCableLengths.assign(c.branch?1:4,1);spec.editPolicy.maximumCableLength=1;
    const auto built=ConstructNativeLearnerModel(*model,spec);ASSERT_EQ(built.status,NativeModelBuildStatus::Constructed)<<built.reason;
    auto neuron=model->GetComponentL<NPulseNeuron>("Neuron",true);auto dataset=model->GetComponentL<NDatasetMatrix>("DatasetMatrix",true);
    ASSERT_TRUE(neuron);ASSERT_TRUE(dataset);auto source=dataset->GetComponentL<NPulseGeneratorTransit>("Generator1",true);ASSERT_TRUE(source);
    MDMatrix<double> impulse;impulse.Assign(1,1,.01);dataset->MaxSpikesPerFeature=1;dataset->MatrixData=impulse;dataset->Build();
    ASSERT_EQ(dataset->GetComponentL<NPulseGeneratorTransit>("Generator1",true),source);
    dataset->StateGeneration=2;dataset->Delay=2.;dataset->LoopSamples=false;dataset->AdvanceSampleAfterBurst=false;
    source->Amplitude=1.;source->PulseLength=.001;source->FrequencyDeviation=0.;source->UseTransitSignal=false;source->UsePatternOutput=false;
    model->Init();model->Reset();ASSERT_TRUE(model->IsReady());ASSERT_TRUE(model->IsInit());
    auto zone=neuron->GetComponentL<NPulseLTZoneCommon>("LTZone",true);ASSERT_TRUE(zone);ASSERT_DOUBLE_EQ(zone->Threshold.GetData(),1.);
    const unsigned count=c.branch?1:4;std::vector<UEPtr<NPulseMembrane>> somas;QJsonArray membraneReadback;
    for(unsigned i=0;i<count;++i){
        auto soma=neuron->GetComponentL<NPulseMembrane>("Soma"+std::to_string(i+1),true);ASSERT_TRUE(soma);somas.push_back(soma);
        for(const auto& path:{"Soma"+std::to_string(i+1),"Dendrite"+std::to_string(i+1)+"_1"}){
            auto membrane=neuron->GetComponentL<NPulseMembrane>(path,true);ASSERT_TRUE(membrane);
            auto exc=dynamic_cast<NPulseChannel*>(membrane->GetPosChannel(0));auto inh=dynamic_cast<NPulseChannel*>(membrane->GetNegChannel(0));
            ASSERT_TRUE(exc);ASSERT_TRUE(inh);ASSERT_DOUBLE_EQ(exc->Capacity.GetData(),c.capacity);ASSERT_DOUBLE_EQ(inh->Capacity.GetData(),c.capacity);
            ASSERT_DOUBLE_EQ(exc->Resistance.GetData(),1e7);ASSERT_DOUBLE_EQ(inh->Resistance.GetData(),1e8);
            ASSERT_DOUBLE_EQ(exc->RestingResistance.GetData(),1e7);ASSERT_DOUBLE_EQ(inh->RestingResistance.GetData(),1e8);
            ASSERT_DOUBLE_EQ(membrane->FeedbackGain.GetData(),2.);
            membraneReadback.append(QJsonObject{{"path",QString::fromStdString(path)},{"exc_capacity_f",exc->Capacity.GetData()},
                {"inh_capacity_f",inh->Capacity.GetData()},{"exc_resistance_ohm",exc->Resistance.GetData()},{"inh_resistance_ohm",inh->Resistance.GetData()},
                {"exc_resting_resistance_ohm",exc->RestingResistance.GetData()},{"inh_resting_resistance_ohm",inh->RestingResistance.GetData()},
                {"exc_fb_resistance_ohm",exc->FBResistance.GetData()},{"inh_fb_resistance_ohm",inh->FBResistance.GetData()},
                {"feedback_gain",membrane->FeedbackGain.GetData()},{"average_potential",membrane->UseAveragePotential.GetData()}});
        }
        auto synapse=neuron->GetComponentL<NPulseSynapse>("Dendrite"+std::to_string(i+1)+"_1.ExcSynapse1",true);ASSERT_TRUE(synapse);
        ASSERT_DOUBLE_EQ(synapse->Resistance.GetData(),86e6);ASSERT_DOUBLE_EQ(synapse->SecretionTC.GetData(),.001);
        ASSERT_DOUBLE_EQ(synapse->DissociationTC.GetData(),.001);ASSERT_TRUE(synapse->UsePulseSignal.GetData());
    }
    const auto identity=NmsdkTools::IdentifyModel(model.Get());ASSERT_TRUE(identity["valid"].toBool());
    NmsdkTools::ModelRevisionObserver observer;ASSERT_EQ(observer.Read(model.Get()),identity["sha256"].toString());
    const auto fixed=FixedModel(identity);auto lastRawSha=identity["sha256"].toString();
    std::vector<std::vector<ResponseSample>> values(count);std::vector<ResponseSample> lt;
    std::ostringstream csv;csv.imbue(std::locale::classic());csv<<std::setprecision(17)<<"tick,time,source";
    for(unsigned i=0;i<count;++i)csv<<",soma"<<i+1;csv<<",lt_input,lt_decision,lt_output,neuron_output\n";
    std::vector<unsigned> fronts;bool high=false;const auto marker=model->OperationFailureSequence();
    for(unsigned tick=0;tick<=LastTick;++tick){
        model->Calculate();ASSERT_FALSE(model->HasOperationFailureSince(marker));const double time=environment->GetTime().GetDoubleTime();
        ASSERT_LE(std::abs(time-double(tick)/Frequency),1e-12);
        const auto revision=observer.Read(model.Get());
        if(revision!=lastRawSha){ASSERT_EQ(FixedModel(NmsdkTools::IdentifyModel(model.Get())),fixed);lastRawSha=revision;}
        // Verify the actual native one-shot controls on every frame.
        ASSERT_EQ(source->Delay.GetData(),0.);
        const double expectedFrequency=!dataset->ResetDelay.GetData() && dataset->GetOneShotEndTime(0)>0.?1./source->PulseLength.GetData():0.;
        ASSERT_EQ(source->Frequency.GetData(),expectedFrequency);
        ASSERT_EQ(dataset->StateGeneration.GetData(),2);ASSERT_EQ(dataset->NumFeatures.GetData(),1);ASSERT_EQ(dataset->NumSamples.GetData(),1);
        ASSERT_EQ(dataset->MatrixData.GetRows(),1);ASSERT_EQ(dataset->MatrixData.GetCols(),1);ASSERT_EQ(dataset->MatrixData(0,0),.01);
        ASSERT_EQ(dataset->GetComponentL<NPulseGeneratorTransit>("Generator1",true),source);
        const double src=Scalar(source->Output.GetData());ASSERT_TRUE(src==0. || src==1.);if(src==1. && !high)fronts.push_back(tick);high=src==1.;
        csv<<tick<<','<<time<<','<<src;for(unsigned i=0;i<count;++i){const double value=Scalar(somas[i]->SumPotential.GetData());values[i].push_back({time,value});csv<<','<<value;}
        const double raw=zone->GetNeuralPotential(),decision=zone->Potential.GetData();ASSERT_TRUE(std::isfinite(raw));ASSERT_TRUE(std::isfinite(decision));
        const double out=Scalar(zone->Output.GetData()),neuronOut=Scalar(neuron->Output.GetData());ASSERT_EQ(out,0.);ASSERT_EQ(neuronOut,0.);
        lt.push_back({time,decision});csv<<','<<raw<<','<<decision<<','<<out<<','<<neuronOut<<'\n';environment->IncreaseModelTimeByStep();
    }
    ASSERT_EQ(fronts,(std::vector<unsigned>{200}));ASSERT_FALSE(high);
    const auto identityAfter=NmsdkTools::IdentifyModel(model.Get());ASSERT_EQ(FixedModel(identityAfter),fixed);
    QJsonArray features;for(const auto& samples:values)features.append(Features(samples));
    const auto raw=QByteArray::fromStdString(csv.str());Save("single-pulse.csv",raw);
    const NmsdkTools::ModelBoundarySources ports{{&source->Output,"burst"}};
    const auto receiverArchive=NmsdkTools::ExportModelArchive(neuron.Get(),QJsonObject{
        {"implementation_id","axone-common-receiver-kernel-v1"},{"state_kind","model_spec"},
        {"training",QJsonObject{{"status","not_trained"}}},
        {"calibration",QJsonObject{{"status","fixed"},{"protocol","receiver-kernel-reference-v1"},{"ltzone_path","$.LTZone"},{"threshold",1.}}},
        {"conversion",QJsonObject{{"mode","none"}}}},ports);
    const auto archiveBytes=QJsonDocument(receiverArchive).toJson();Save("receiver-archive.json",archiveBytes);
    Save("kernel.json",QJsonDocument(QJsonObject{{"kind","axone_receiver_kernel_observation"},{"schema_version",1},{"complete",true},
        {"id",QString::fromStdString(c.id)},{"branch",c.branch},{"receiver_capacity_f",c.capacity},{"frequency_hz",int(Frequency)},
        {"samples",int(LastTick+1)},{"source_onset_tick",200},{"source_isi_s",QJsonArray{.01}},{"source_pulse_width_s",.001},
        {"somas",int(count)},{"short_attachment",1},{"initial_threshold",1.},{"membrane_readback",membraneReadback},
        {"soma_features",features},{"lt_features",Features(lt)},{"model_identity",identity},
        {"model_identity_after",identityAfter},{"fixed_model_sha256",NmsdkTools::CanonicalModelDataSha256(fixed)},
        {"checked_dynamic_source_controls",QJsonArray{"$.DatasetMatrix.Generator1.Frequency","$.DatasetMatrix.Generator1.Delay"}},
        {"receiver_neuron_class",QString::fromStdString(images.neuronClass)},
        {"receiver_archive_sha256",QString::fromLatin1(QCryptographicHash::hash(archiveBytes,QCryptographicHash::Sha256).toHex())},
        {"receiver_archive_model_sha256",receiverArchive["graph"].toObject()["identity"].toObject()["sha256"]},
        {"csv_sha256",QString::fromLatin1(QCryptographicHash::hash(raw,QCryptographicHash::Sha256).toHex())},
        {"logger_system_mask",double(logger->GetDebugSysEventsMask())},{"logger_debug_enabled",logger->GetDebugMode()},
        {"training_performed",false},{"axon_present",false},{"classification_evaluated",false}}).toJson());
}
INSTANTIATE_TEST_SUITE_P(P3Kernel,AxoneReceiverKernel,::testing::Values(
    KernelCase{false,1e-9,"independent_c1000pf"},KernelCase{false,25e-12,"independent_c25pf"},
    KernelCase{true,1e-9,"branch_c1000pf"},KernelCase{true,25e-12,"branch_c25pf"}),
    [](const ::testing::TestParamInfo<KernelCase>& info){return info.param.id;});
}

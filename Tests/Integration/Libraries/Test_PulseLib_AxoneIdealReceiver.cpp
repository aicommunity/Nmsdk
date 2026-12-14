#include <gtest/gtest.h>
#include "NAxoneDelay.h"
#include "TimeLearner/NativeModelBuilder.h"
#include "TimeLearner/StorageProfiles.h"
#include "TimeLearner/StrictNativeJson.h"
#include "TimeLearner/AxoneConductionObservation.h"
#include "TimeLearner/MeasuredResponse.h"
#include "NPulseLTZoneCommon.h"
#include "NPulseChannel.h"
#include "../Support/ConsoleLikeInit.h"
#include <QCryptographicHash>
#include <QDir>
#include <QFile>
#include <QJsonArray>
#include <QJsonDocument>
#include <array>
#include <cmath>
#include <cstdlib>
#include <exception>
#include <filesystem>
#include <iomanip>
#include <locale>
#include <sstream>
#include <stdexcept>

namespace {
using namespace RDK;using namespace NMSDK;using namespace NMSDK::TimeLearner;
void Need(bool value,const char* reason){if(!value)throw std::runtime_error(reason);}
double Scalar(const MDMatrix<double>& value){Need(value.GetSize()==1 && std::isfinite(value(0,0)),"ideal_receiver_invalid_scalar");return value(0,0);}
void CheckClock(UEPtr<UContainer> node,unsigned frequency){
    Need(node && node->GetTimeStep()==frequency,"ideal_receiver_descendant_clock");
    std::vector<NameT> names;node->GetComponentsList(names);
    for(const auto& name:names)CheckClock(node->GetComponent(name,true),frequency);
}
QJsonArray Events(const std::vector<AxonePulseEvent>& values){QJsonArray result;
    for(const auto& event:values)result.append(QJsonObject{{"onset_tick",int(event.onsetTick)},{"end_tick",int(event.endTick)},
        {"peak",event.peak},{"right_censored",event.rightCensored}});return result;}
void Save(const std::string& name,const QByteArray& bytes){
    const auto output=std::getenv("TIMELEARNER_EXECUTION_OUTPUT");if(!output)return;
    const auto directory=QDir(QString::fromLocal8Bit(output)).filePath("AxoneIdealReceiver");
    Need(QDir().mkpath(directory),"ideal_receiver_output_directory");QFile file(QDir(directory).filePath(QString::fromStdString(name)));
    Need(file.open(QIODevice::WriteOnly|QIODevice::NewOnly),"ideal_receiver_output_exists");
    Need(file.write(bytes)==bytes.size() && file.flush(),"ideal_receiver_output_write");
}
QJsonObject Maximum(const ResponseMaximum& value){return {{"first_sample",int(value.firstSample)},{"last_sample",int(value.lastSample)},
    {"amplitude",value.amplitude},{"raw_potential",value.rawPotential},{"time_s",value.time},{"plateau_end_s",value.plateauEnd}};}
QJsonObject Features(const std::vector<ResponseSample>& samples,double baseline){
    const auto features=ExtractMeasuredResponse(samples,baseline,1e-6);QJsonArray maxima;
    for(const auto& peak:features.positiveMaxima)maxima.append(Maximum(peak));
    return {{"valid",features.validity==ResponseFeatureValidity::Valid},{"baseline",baseline},{"positive_maxima",maxima},
        {"global_maximum",features.globalMaximum?QJsonValue(Maximum(*features.globalMaximum)):QJsonValue(QJsonValue::Null)},
        {"global_maximum_clipped",features.globalMaximumClipped},{"boundary_response_clipped",features.boundaryResponseClipped},
        {"assignment","unassigned measured maxima; no input-event or training claim"}};
}
struct Request{std::string id;int span,profile;};
class AxoneIdealReceiver:public ::testing::Test,public ::testing::WithParamInterface<Request>{
protected:
    UEPtr<UStorage> storage;UEPtr<UEnvironment> environment;UEPtr<UNet> model;ULongTime originalTime=0;
    void SetUp()override{
        const auto& core=NmsdkTests::InitEngineForPulseLibTests();storage=core.storage;environment=core.environment;
        ASSERT_TRUE(storage);ASSERT_TRUE(environment);originalTime=environment->GetTime().GetTime();
        environment->DestroyModel();environment->SetUseIndTimeStepFlag(false);ASSERT_TRUE(environment->CreateModel("NModel"));
        model=dynamic_pointer_cast<UNet>(environment->GetModel());ASSERT_TRUE(model);model->SetGlobalTimeStep(20000);
        environment->GetTime().SetTime(0);
    }
    void TearDown()override{if(model)model->BreakLinks();if(environment){environment->DestroyModel();environment->GetTime().SetTime(originalTime);}}
};
TEST_P(AxoneIdealReceiver,CapturesTargetAndSilentControlWithoutTraining){
    const auto& request=GetParam();const unsigned frequency=20000;
    const auto root=std::filesystem::path(__FILE__).parent_path().parent_path().parent_path().parent_path();
    Need(root.is_absolute(),"ideal_receiver_absolute_source_root");
    const auto input=root/"Bin/Configs/SpikeSamples/StructTrain/AxoneTimeLearner/P2/manual-delay-calibrated-v1"/
        ("span"+std::to_string(request.span)+"_f20000.json");
    QFile file(QString::fromStdString(input.string()));Need(file.open(QIODevice::ReadOnly),"ideal_receiver_input_config");
    const auto payload=file.readAll();const auto config=ParseStrictNativeJsonObject(payload.toStdString(),65536);
    Need(config["kind"]==QJsonValue("axone_manual_delay_condition") && config["frequency_hz"]==QJsonValue(20000) &&
         config["nominal_span_ms"]==QJsonValue(request.span),"ideal_receiver_input_identity");
    const auto isi=config["source_isi_s"].toArray(),expected=config["calibrated_source_ticks"].toArray(),settings=config["ideal_delay_paths"].toArray();
    Need(isi.size()==4 && expected.size()==4 && settings.size()==4,"ideal_receiver_input_dimension");
    StorageProfileSpec profile;profile.name="AxonIdealReceiver_"+request.id;profile.frequencyHz=frequency;profile.neuronBaseClass="NSPNeuronGen";
    profile.initialThreshold=.0117;profile.body.feedbackGain=2.;
    const double capacity=request.profile?2.5e-11:1e-9;profile.body.excChannel.capacity=capacity;profile.body.inhChannel.capacity=capacity;
    const auto images=RegisterStorageProfile(storage,environment,profile);
    NativeModelSpec specification;specification.frequencyHz=frequency;specification.neuronClass=images.neuronClass;
    specification.allocatedCableLengths={1,1,1,1};specification.editPolicy.maximumCableLength=1;
    for(int i=0;i<4;++i){specification.inputs.push_back({1,1,86e6});specification.initialIsi.push_back(isi[i].toDouble());}
    const auto built=ConstructNativeLearnerModel(*model,specification);Need(built.status==NativeModelBuildStatus::Constructed,built.reason.c_str());
    auto neuron=model->GetComponentL<NPulseNeuron>("Neuron",true);auto dataset=model->GetComponentL<NDatasetMatrix>("DatasetMatrix",true);
    Need(neuron && dataset,"ideal_receiver_physical_children");
    auto source=dataset->GetComponentL<NPulseGeneratorTransit>("Generator1",true);Need(bool(source),"ideal_receiver_source");
    dataset->StateGeneration=1;dataset->TimeGeneration=1.;dataset->Delay=2.;dataset->LoopSamples=false;dataset->AdvanceSampleAfterBurst=false;
    source->Amplitude=1.;source->PulseLength=.001;source->FrequencyDeviation=0.;source->UseTransitSignal=false;source->UsePatternOutput=false;
    std::array<UEPtr<NAxoneDelay>,4> paths;std::array<UEPtr<NPulseMembrane>,4> somas,dendrites;
    NmsdkTools::ModelBoundarySources ports;
    for(int i=0;i<4;++i){const auto name="Path"+std::to_string(i+1);paths[i]=dynamic_pointer_cast<NAxoneDelay>(storage->TakeObject("NAxoneDelay"));
        Need(bool(paths[i]),"ideal_receiver_delay_factory");paths[i]->Name=name;paths[i]->SetEnvironment(environment);paths[i]->SetGlobalTimeStep(frequency);
        paths[i]->DelayTime=settings[i].toObject()["configured_delay_s"].toDouble();UEPtr<UContainer> base=paths[i];
        Need(model->AddComponent(base)!=ForbiddenId && model->CreateLink("DatasetMatrix.Generator1","Output",name,"Input"),"ideal_receiver_delay_attach");
        auto synapse=neuron->GetComponentL<NPulseSynapseCommon>("Dendrite"+std::to_string(i+1)+"_1.ExcSynapse1",true);Need(bool(synapse),"ideal_receiver_synapse");
        source->Disconnect(synapse,"Output","Input",0);
        Need(model->CreateLink(name,"Output","Neuron.Dendrite"+std::to_string(i+1)+"_1.ExcSynapse1","Input"),"ideal_receiver_bank_link");
        ports[&paths[i]->Output]=QString::fromStdString("path"+std::to_string(i+1));
        somas[i]=neuron->GetComponentL<NPulseMembrane>("Soma"+std::to_string(i+1),true);
        dendrites[i]=neuron->GetComponentL<NPulseMembrane>("Dendrite"+std::to_string(i+1)+"_1",true);
        Need(somas[i] && dendrites[i],"ideal_receiver_recording_membranes");
    }
    Need(model->SetComponentPosition("DatasetMatrix",0),"ideal_receiver_source_order");
    for(int i=0;i<4;++i)Need(model->SetComponentPosition("Path"+std::to_string(i+1),i+1),"ideal_receiver_path_order");
    Need(model->SetComponentPosition("Neuron",5),"ideal_receiver_neuron_order");
    const auto marker=model->OperationFailureSequence();model->Init();model->Reset();
    Need(model->IsReady() && model->IsInit() && !model->HasOperationFailureSince(marker),"ideal_receiver_initialization");
    CheckClock(model,frequency);
    auto zone=neuron->GetComponentL<NPulseLTZoneCommon>("LTZone",true);Need(bool(zone),"ideal_receiver_ltzone");
    for(int i=0;i<4;++i)for(const auto& membrane:{somas[i],dendrites[i]}){
        auto exc=membrane->GetComponentL<NPulseChannel>("ExcChannel",true),inh=membrane->GetComponentL<NPulseChannel>("InhChannel",true);
        Need(exc && inh && exc->Capacity.GetData()==capacity && inh->Capacity.GetData()==capacity &&
            exc->Resistance.GetData()==1e7 && inh->Resistance.GetData()==1e8 &&
            exc->RestingResistance.GetData()==1e7 && inh->RestingResistance.GetData()==1e8 &&
            membrane->FeedbackGain.GetData()==2.,"ideal_receiver_actual_membrane_profile");
    }
    const auto identity=NmsdkTools::IdentifyModel(neuron,ports);Need(identity["valid"].toBool(),"ideal_receiver_model_identity");
    QJsonArray phases;
    for(const std::string phase:{"silent","target"}){
        MDMatrix<double> pattern;pattern.Assign(4,1,-1.);if(phase=="target")for(int i=0;i<4;++i)pattern(i,0)=isi[i].toDouble();
        dataset->MatrixData=pattern;dataset->Build();Need(source==dataset->GetComponentL<NPulseGeneratorTransit>("Generator1",true),"ideal_receiver_replaced_source");
        environment->GetTime().SetTime(0);model->Reset();
        CheckClock(model,frequency);
        Need(NmsdkTools::IdentifyModel(neuron,ports)==identity && zone->Threshold.GetData()==.0117,"ideal_receiver_changed_after_reset");
        Need(source->Amplitude.GetData()==1. && source->PulseLength.GetData()==.001 &&
            source->FrequencyDeviation.GetData()==0. && !source->UseTransitSignal.GetData() && !source->UsePatternOutput.GetData(),
            "ideal_receiver_actual_source_profile");
        std::array<double,4> baselines{};for(int i=0;i<4;++i)baselines[i]=Scalar(somas[i]->SumPotential.GetData());
        const double ltBaseline=zone->GetNeuralPotential();Need(std::isfinite(ltBaseline),"ideal_receiver_lt_baseline");
        std::vector<double> inputs,neuronal;std::array<std::vector<double>,4> terminals;std::array<std::vector<ResponseSample>,4> somaSamples;
        std::vector<ResponseSample> ltSamples;
        std::ostringstream csv;csv.imbue(std::locale::classic());csv<<std::setprecision(17)<<"tick,time,source,path1,path2,path3,path4,soma1,soma2,soma3,soma4,dendrite1,dendrite2,dendrite3,dendrite4,lt_input,neuron_output\n";
        bool complete=false;std::string reason;std::exception_ptr failure;
        try{for(unsigned tick=0;tick<=22000;++tick){
            model->Calculate();Need(!model->HasOperationFailureSince(marker),"ideal_receiver_calculate_failure");
            const double time=environment->GetTime().GetDoubleTime(),src=Scalar(source->Output.GetData());
            Need(std::abs(time-double(tick)/frequency)<=1e-12,"ideal_receiver_clock_grid");inputs.push_back(src);csv<<tick<<','<<time<<','<<src;
            for(int i=0;i<4;++i){const double value=Scalar(paths[i]->Output.GetData());terminals[i].push_back(value);csv<<','<<value;}
            for(int i=0;i<4;++i){const double value=Scalar(somas[i]->SumPotential.GetData());somaSamples[i].push_back({time,value});csv<<','<<value;}
            for(int i=0;i<4;++i)csv<<','<<Scalar(dendrites[i]->SumPotential.GetData());
            const double potential=zone->GetNeuralPotential(),output=Scalar(neuron->Output.GetData());Need(std::isfinite(potential),"ideal_receiver_nonfinite_lt_input");
            ltSamples.push_back({time,potential});
            neuronal.push_back(output);csv<<','<<potential<<','<<output<<'\n';environment->IncreaseModelTimeByStep();}
            complete=true;
        }catch(const std::exception& error){reason=error.what();failure=std::current_exception();}catch(...){reason="unknown_native_exception";failure=std::current_exception();}
        const auto events=ExtractAxonePulseEvents(inputs,.5);QJsonArray pathRecords,features;
        const unsigned target=unsigned(config["selected_arrival_tick"].toInt());
        for(int i=0;i<4;++i){const auto out=ExtractAxonePulseEvents(terminals[i],.5);const unsigned delay=unsigned(settings[i].toObject()["desired_delay_ticks"].toInt());
            pathRecords.append(QJsonObject{{"path",i+1},{"delay_ticks",int(delay)},{"effective_delay_s",paths[i]->DelayTime.GetData()},{"events",Events(out)}});
            features.append(Features(somaSamples[i],baselines[i]));EXPECT_EQ(out.size(),phase=="target"?4u:0u);
            if(events.size()==4 && out.size()==4){for(int j=0;j<4;++j){EXPECT_EQ(out[j].onsetTick,events[j].onsetTick+delay);EXPECT_EQ(out[j].endTick,events[j].endTick+delay);}
                EXPECT_EQ(out[i].onsetTick,target);}
        }
        const QJsonObject row{{"phase",QString::fromStdString(phase)},{"complete",complete},{"error",QString::fromStdString(reason)},
            {"source_isi_s",phase=="target"?isi:QJsonArray{-1,-1,-1,-1}},
            {"source_events",Events(events)},{"paths",pathRecords},{"soma_features",features},{"lt_input_features",Features(ltSamples,ltBaseline)},
            {"neuron_events",Events(ExtractAxonePulseEvents(neuronal,.5))},{"receiver_identity_after",NmsdkTools::IdentifyModel(neuron,ports)}};
        phases.append(row);Save(request.id+"_"+phase+".csv",QByteArray::fromStdString(csv.str()));Save(request.id+"_"+phase+".json",QJsonDocument(row).toJson());
        EXPECT_TRUE(complete);EXPECT_EQ(events.size(),phase=="target"?4u:0u);EXPECT_EQ(NmsdkTools::IdentifyModel(neuron,ports),identity);
        for(const auto& event:events){EXPECT_FALSE(event.rightCensored);EXPECT_DOUBLE_EQ(event.peak,1.);
            EXPECT_LE(std::abs(double(event.endTick-event.onsetTick)/frequency-.001),2./frequency);}
        if(phase=="target" && events.size()==4)for(int i=0;i<4;++i)EXPECT_EQ(events[i].onsetTick,std::size_t(expected[i].toInt()));
        if(failure)std::rethrow_exception(failure);
    }
    const QJsonObject result{{"kind","axone_ideal_receiver_diagnostic"},{"schema_version",1},{"id",QString::fromStdString(request.id)},
        {"nominal_span_ms",request.span},{"frequency_hz",int(frequency)},{"capacity_f",capacity},{"threshold",.0117},{"window_s",1.1},
        {"input_config_sha256",QString::fromLatin1(QCryptographicHash::hash(payload,QCryptographicHash::Sha256).toHex())},
        {"manual_delay_config",config},{"receiver_identity_before",identity},{"phases",phases},{"training",false},
        {"classification_assessed",false},{"threshold_calibration_performed",false},{"scientific_verdict",QJsonValue(QJsonValue::Null)}};
    Save(request.id+".json",QJsonDocument(result).toJson());
}
INSTANTIATE_TEST_SUITE_P(P2Receiver,AxoneIdealReceiver,::testing::Values(
    Request{"span25_slow",25,0},Request{"span25_fast",25,1},Request{"span480_slow",480,0},Request{"span480_fast",480,1}),
    [](const ::testing::TestParamInfo<Request>& value){return value.param.id;});
}

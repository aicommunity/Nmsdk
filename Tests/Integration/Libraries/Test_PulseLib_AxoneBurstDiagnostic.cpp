#include <gtest/gtest.h>
#include "NAxoneChain.h"
#include "NAxoneChainAndDelay.h"
#include "NAxoneDelay.h"
#include "NDatasetMatrix.h"
#include "NPulseGenerator.h"
#include "NPulseLTZone.h"
#include "NPulseMembrane.h"
#include "NPulseChannel.h"
#include "TimeLearner/StrictNativeJson.h"
#include "TimeLearner/AxoneConductionObservation.h"
#include "TimeLearner/ModelIdentity.h"
#include "../../../Rdk/Core/Engine/UClassImageRegistry.h"
#include "AxoneHistoricalTargets.inc"
#include "../Support/ConsoleLikeInit.h"
#include <QDir>
#include <QCryptographicHash>
#include <QFile>
#include <QJsonArray>
#include <QJsonDocument>
#include <QJsonObject>
#include <cmath>
#include <cstdlib>
#include <exception>
#include <filesystem>
#include <optional>
#include <iomanip>
#include <locale>
#include <sstream>
#include <stdexcept>
#include <string>
#include <utility>
#include <vector>
#include <map>
#include <set>
#include <cstdint>
#include <algorithm>

namespace {
using namespace RDK;
using namespace NMSDK;
using namespace NMSDK::TimeLearner;
void Need(bool value,const char* reason) { if(!value)throw std::runtime_error(reason); }
double Scalar(const MDMatrix<double>& value) {
    Need(value.GetSize()==1 && std::isfinite(value(0,0)),"axone_burst_invalid_scalar");return value(0,0);
}
void CheckRates(UEPtr<UContainer> node,unsigned frequency) {
    Need(node && node->IsReady() && node->IsInit() && node->GetTimeStep()==frequency,
         "axone_burst_effective_child_clock");
    for(int index=0;index<node->GetNumComponents();++index)CheckRates(node->GetComponentByIndex(index),frequency);
}
void Save(const std::string& id,const char* suffix,const QByteArray& bytes) {
    const char* output=std::getenv("TIMELEARNER_EXECUTION_OUTPUT");if(!output)return;
    const auto folder=QDir(QString::fromLocal8Bit(output)).filePath("AxoneBurstDiagnostic");
    Need(QDir().mkpath(folder),"axone_burst_output_directory");
    QFile file(QDir(folder).filePath(QString::fromStdString(id)+suffix));
    Need(file.open(QIODevice::WriteOnly|QIODevice::NewOnly),"axone_burst_output_exists");
    Need(file.write(bytes)==bytes.size() && file.flush(),"axone_burst_output_write");
}
QJsonArray Events(const std::vector<AxonePulseEvent>& events) {
    QJsonArray result;
    for(const auto& event:events)result.append(QJsonObject{{"onset_tick",int(event.onsetTick)},
        {"end_tick",int(event.endTick)},{"peak",event.peak},{"right_censored",event.rightCensored}});
    return result;
}
QJsonObject Assignment(const std::vector<AxonePulseEvent>& input,const std::vector<AxonePulseEvent>& output,
                       unsigned frequency,std::optional<double> maximumLag={}) {
    const unsigned maximumTicks=maximumLag?unsigned(std::llround(*maximumLag*frequency)):frequency/5;
    const auto match=AssignAxoneConductionEvents(input,output,0,maximumTicks);
    QJsonArray pairs,possibleInputs,possibleOutputs,unmatchedInput,unmatchedOutput;
    for(const auto& pair:match.certainPairs)pairs.append(QJsonObject{{"input",int(pair.input)},
        {"output",int(pair.output)},{"lag_ticks",int(pair.lagTicks)}});
    for(const auto& row:match.possibleInputs){QJsonArray item;for(auto value:row)item.append(int(value));possibleInputs.append(item);}
    for(const auto& row:match.possibleOutputs){QJsonArray item;for(auto value:row)item.append(int(value));possibleOutputs.append(item);}
    for(bool value:match.inputCanBeUnmatched)unmatchedInput.append(value);
    for(bool value:match.outputCanBeUnmatched)unmatchedOutput.append(value);
    return {{"maximum_matched",int(match.maximumMatched)},{"ambiguous",match.ambiguous},
        {"complete_one_to_one",match.completeOneToOne},{"certain_pairs",pairs},
        {"possible_inputs",possibleInputs},{"possible_outputs",possibleOutputs},
        {"input_can_be_unmatched",unmatchedInput},{"output_can_be_unmatched",unmatchedOutput},
        {"minimum_lag_ticks",0},{"maximum_lag_ticks",int(maximumTicks)},
        {"claim_scope","Temporal association, not causal identification."}};
}
struct Request { std::string id,carrier,pattern;unsigned frequency;int segments;std::vector<double> isi;
    double ltTimeConstant=.00144;std::optional<double> capacity;std::string profileInputSha256;
    std::optional<double> windowSeconds,delaySeconds,maximumLagSeconds;
    std::string envelopeFamily,repeatGroup;int repeatIndex=-1;
    std::vector<std::uint64_t> declaredSourceTicks; };
class AxoneBurstDiagnostic:public ::testing::Test,public ::testing::WithParamInterface<Request> {
protected:
    UEPtr<UEnvironment> environment;UEPtr<UStorage> storage;UEPtr<UNet> model;ULongTime originalTime=0;
    void SetUp()override {
        const auto& core=NmsdkTests::InitEngineForPulseLibTests();storage=core.storage;environment=core.environment;
        ASSERT_TRUE(storage);ASSERT_TRUE(environment);originalTime=environment->GetTime().GetTime();
        environment->DestroyModel();environment->SetUseIndTimeStepFlag(false);
        ASSERT_TRUE(environment->CreateModel("NModel"));model=dynamic_pointer_cast<UNet>(environment->GetModel());
        ASSERT_TRUE(model);environment->GetTime().SetTime(ULongTime(0));
    }
    void TearDown()override {
        if(model)model->BreakLinks();
        if(environment){environment->DestroyModel();environment->GetTime().SetTime(originalTime);}
    }
    template<class T> UEPtr<T> Take(const std::string& image,const std::string& name) {
        auto node=dynamic_pointer_cast<T>(storage->TakeObject(image));Need(bool(node),"axone_burst_factory");
        node->Name=name;node->SetEnvironment(environment);node->SetGlobalTimeStep(model->GetTimeStep());
        UEPtr<UContainer> base=node;Need(model->AddComponent(base)!=ForbiddenId,"axone_burst_attach");return node;
    }
};
TEST_P(AxoneBurstDiagnostic,CapturesDeclaredBurstAndLengthCondition)
{
    const auto& request=GetParam();
    Need(1000000u%request.frequency==0,"axone_burst_unsupported_global_clock_grid");
    model->SetGlobalTimeStep(request.frequency);
    auto dataset=Take<NDatasetMatrix>("NDatasetMatrix","Source");
    dataset->NumSamples=1;dataset->NumFeatures=1;dataset->MaxSpikesPerFeature=int(request.isi.size());
    dataset->PulseGeneratorClassName="NPulseGeneratorTransit";
    MDMatrix<double> pattern;pattern.Assign(int(request.isi.size()),1,0.);
    for(std::size_t i=0;i<request.isi.size();++i)pattern(int(i),0)=request.isi[i];
    MDMatrix<int> labels;labels.Assign(1,1,1);
    dataset->MatrixData=pattern;dataset->MatrixClasses=labels;dataset->Iteration=0;
    dataset->Delay=2.;dataset->AdvanceSampleAfterBurst=false;dataset->LoopSamples=false;
    dataset->StateGeneration=1;dataset->TimeGeneration=request.windowSeconds?*request.windowSeconds+1.:1.;dataset->Build();
    auto generator=dataset->GetComponentL<NPulseGeneratorTransit>("Generator1",true);
    Need(bool(generator),"axone_burst_missing_generator");
    generator->Amplitude=1.;generator->PulseLength=.001;generator->FrequencyDeviation=0.;
    generator->UseTransitSignal=false;generator->UsePatternOutput=false;
    auto prototype=dynamic_pointer_cast<NPulseLTZone>(storage->TakeObject("NPLTZone"));
    Need(bool(prototype),"axone_burst_ltz_factory");
    prototype->SetEnvironment(environment);prototype->SetGlobalTimeStep(request.frequency);
    prototype->UseSpikeStabilizer=true;prototype->UseLTZIntegtation=true;prototype->TimeConstant=request.ltTimeConstant;
    prototype->Threshold=.02;prototype->ThresholdOff=0.;prototype->PulseAmplitude=1.;
    const auto prototypeMarker=prototype->OperationFailureSequence();prototype->Init();prototype->Reset();
    Need(prototype->IsReady() && prototype->IsInit() && !prototype->HasOperationFailureSince(prototypeMarker),
         "axone_burst_ltz_initialization");
    const std::string image=(request.capacity?"AxoneP1RecoveryFollowup_f":"AxoneP1BurstStable20_f")+std::to_string(request.frequency);
    UEPtr<UContainer> prototypeBase=prototype;RegisterClassImage(storage,image,prototypeBase);storage->ReturnObject(prototype);
    auto axon=Take<NAxoneCommon>(request.carrier,"Axon");
    if(auto chain=dynamic_pointer_cast<NAxoneChain>(axon)){chain->NumSegments=request.segments;chain->LTZoneClassName=image;}
    if(auto chain=dynamic_pointer_cast<NAxoneChainAndDelay>(axon)){
        chain->NumNodes=request.segments;chain->InternodeDelayTime=request.delaySeconds?*request.delaySeconds:.002;chain->LTZoneClassName=image;
    }
    if(auto delay=dynamic_pointer_cast<NAxoneDelay>(axon)){
        Need(request.delaySeconds.has_value() && request.segments==0,"axone_envelope_ideal_delay_configuration");
        delay->DelayTime=*request.delaySeconds;
    }
    if(request.capacity){
        const auto buildMarker=axon->OperationFailureSequence();axon->Build();
        Need(axon->IsReady() && !axon->HasOperationFailureSince(buildMarker),"axone_followup_build");
        for(int i=1;i<=request.segments;++i){
            auto soma=axon->GetComponentL<NPulseMembrane>("Segment"+std::to_string(i)+".Soma",true);
            Need(bool(soma),"axone_followup_membrane");
            auto exc=dynamic_cast<NPulseChannel*>(soma->GetPosChannel(0)),inh=dynamic_cast<NPulseChannel*>(soma->GetNegChannel(0));
            Need(exc && inh,"axone_followup_channels");exc->Capacity=*request.capacity;inh->Capacity=*request.capacity;
        }
    }
    Need(model->CreateLink("Source.Generator1","Output","Axon","Input"),"axone_burst_source_link");
    const auto marker=model->OperationFailureSequence();model->Init();model->Reset();
    Need(model->IsReady() && model->IsInit() && !model->HasOperationFailureSince(marker),"axone_burst_initialization");
    Need(generator==dataset->GetComponentL<NPulseGeneratorTransit>("Generator1",true) &&
         generator->Amplitude.GetData()==1. && generator->PulseLength.GetData()==.001 &&
         generator->FrequencyDeviation.GetData()==0. && !generator->UseTransitSignal.GetData() &&
         !generator->UsePatternOutput.GetData(),"axone_burst_effective_generator_changed");
    const NmsdkTools::ModelBoundarySources ports{{&generator->Output,"source"}};
    CheckRates(axon,request.frequency);CheckRates(dataset,request.frequency);
    const auto before=NmsdkTools::IdentifyModel(axon,ports);
    EXPECT_TRUE(before["valid"].toBool()) << QJsonDocument(before).toJson(QJsonDocument::Compact).toStdString();
    std::vector<UEPtr<NAxoneSegment>> segments;
    for(int i=1;i<=request.segments;++i){
        auto segment=axon->GetComponentL<NAxoneSegment>("Segment"+std::to_string(i),true);
        Need(bool(segment) && segment->GetTimeStep()==request.frequency,"axone_burst_segment_binding");segments.push_back(segment);
        if(request.capacity){
            auto soma=segment->GetComponentL<NPulseMembrane>("Soma",true);auto zone=segment->GetComponentL<NPulseLTZone>("LTZone",true);
            Need(soma && zone,"axone_followup_effective_children");
            auto exc=dynamic_cast<NPulseChannel*>(soma->GetPosChannel(0)),inh=dynamic_cast<NPulseChannel*>(soma->GetNegChannel(0));
            Need(exc && inh && exc->Capacity.GetData()==*request.capacity && inh->Capacity.GetData()==*request.capacity &&
                zone->TimeConstant.GetData()==request.ltTimeConstant && zone->Threshold.GetData()==.02 &&
                zone->ThresholdOff.GetData()==0. && zone->UseLTZIntegtation.GetData() && zone->UseSpikeStabilizer.GetData(),
                "axone_followup_effective_profile");
        }
    }
    const unsigned endTick=request.windowSeconds?unsigned(std::llround(*request.windowSeconds*request.frequency)):
        request.frequency*(request.pattern=="span480"?3:1)/4;
    std::vector<double> sourceWave,axonWave;std::vector<std::vector<double>> segmentWaves(segments.size());
    std::ostringstream csv;csv.imbue(std::locale::classic());csv<<std::setprecision(17)<<"tick,time,source,axon";
    for(std::size_t i=0;i<segments.size();++i)csv<<",segment"<<i+1;csv<<'\n';
    bool complete=false;std::string error;std::exception_ptr failure;
    try {
        for(unsigned tick=0;tick<=endTick;++tick){
            model->Calculate();Need(!model->HasOperationFailureSince(marker),"axone_burst_calculate");
            const double time=environment->GetTime().GetDoubleTime();
            Need(std::abs(time-double(tick)/request.frequency)<=1e-12,"axone_burst_clock_grid");
            const double input=Scalar(generator->Output.GetData()),output=Scalar(axon->Output.GetData());
            sourceWave.push_back(input);axonWave.push_back(output);csv<<tick<<','<<time<<','<<input<<','<<output;
            for(std::size_t i=0;i<segments.size();++i){const double value=Scalar(segments[i]->Output.GetData());
                segmentWaves[i].push_back(value);csv<<','<<value;}
            csv<<'\n';environment->IncreaseModelTimeByStep();
        }
        complete=true;
    } catch(const std::exception& e){error=e.what();failure=std::current_exception();}
      catch(...){error="unknown native exception";failure=std::current_exception();}
    QJsonObject after;
    try {
        after=NmsdkTools::IdentifyModel(axon,ports);
        EXPECT_TRUE(after["valid"].toBool()) << QJsonDocument(after).toJson(QJsonDocument::Compact).toStdString();
        CheckRates(axon,request.frequency);CheckRates(dataset,request.frequency);
    } catch(const std::exception& e){error+="; readback: "+std::string(e.what());if(!failure)failure=std::current_exception();}
      catch(...){error+="; unknown readback exception";if(!failure)failure=std::current_exception();}
    const auto sourceEvents=ExtractAxonePulseEvents(sourceWave,.5),axonEvents=ExtractAxonePulseEvents(axonWave,.5);
    QJsonArray sourceIsi,nodeEvents;
    for(double value:request.isi)sourceIsi.append(value);
    for(std::size_t i=0;i<segments.size();++i){const auto events=ExtractAxonePulseEvents(segmentWaves[i],.5);
        nodeEvents.append(QJsonObject{{"segment",int(i+1)},{"events",Events(events)},
            {"assignment",Assignment(sourceEvents,events,request.frequency,request.maximumLagSeconds)}});}
    QJsonObject record{{"kind","axone_burst_diagnostic"},{"schema_version",1},{"id",QString::fromStdString(request.id)},
        {"carrier",QString::fromStdString(request.carrier)},{"frequency_hz",int(request.frequency)},
        {"segments",request.segments},{"pattern",QString::fromStdString(request.pattern)},{"source_isi_s",sourceIsi},
        {"expected_source_events",int(request.isi.size())},{"complete",complete},{"error",QString::fromStdString(error)},
        {"window_s",double(endTick)/request.frequency},{"source_events",Events(sourceEvents)},
        {"axon_events",Events(axonEvents)},{"segment_events",nodeEvents},
        {"assignment",Assignment(sourceEvents,axonEvents,request.frequency,request.maximumLagSeconds)},
        {"axon_identity_before",before},{"axon_identity_after",after},
        {"before_children_playback",dataset->WasPlaybackHandledBeforeChildren()},
        {"training",false},{"scientific_verdict",QJsonValue(QJsonValue::Null)},
        {"assertion_scope","Complete finite capture, effective parameters and source; output conduction is measured."}};
    if(request.capacity){record["followup_capacity_f"]=*request.capacity;record["followup_lt_time_constant_s"]=request.ltTimeConstant;
        record["followup_profile_input_sha256"]=QString::fromStdString(request.profileInputSha256);}
    if(request.repeatIndex>=0){
        record["operating_envelope"]=QJsonObject{{"family",QString::fromStdString(request.envelopeFamily)},
            {"cold_repeat_group",QString::fromStdString(request.repeatGroup)},{"cold_repeat_index",request.repeatIndex},
            {"declared_delay_s",*request.delaySeconds},{"independent_random_trial",false},{"physiological_distance_assigned",false}};
    }
    Save(request.id,".csv",QByteArray::fromStdString(csv.str()));Save(request.id,".json",QJsonDocument(record).toJson());
    if(failure)std::rethrow_exception(failure);
    EXPECT_TRUE(complete);EXPECT_EQ(sourceEvents.size(),request.isi.size());EXPECT_EQ(before,after);
    if(!request.declaredSourceTicks.empty()){
        ASSERT_EQ(sourceEvents.size(),request.declaredSourceTicks.size());
        for(std::size_t i=0;i<sourceEvents.size();++i)EXPECT_EQ(sourceEvents[i].onsetTick,request.declaredSourceTicks[i]);
    }
    EXPECT_EQ(dataset->MatrixData.GetData(),pattern);EXPECT_TRUE(dataset->WasPlaybackHandledBeforeChildren());
}
std::vector<Request> Requests(){
    std::vector<Request> result;
    for(unsigned frequency:{20000u,40000u,100000u})for(const std::string carrier:{"NAxoneChain","NAxoneChainAndDelay"}){
        const auto add=[&](int length,const std::string& pattern,const std::vector<double>& isi){
            result.push_back({carrier+"_f"+std::to_string(frequency)+"_n"+std::to_string(length)+"_"+pattern,
                              carrier,pattern,frequency,length,isi});};
        for(int length:{1,3,7,15,31})add(length,"single",{.01});
        for(const auto& target:NmsdkTests::AxoneHistoricalTargets())if(target.spanMs==25 || target.spanMs==480)
            add(3,"span"+std::to_string(target.spanMs),std::vector<double>(target.isi.begin(),target.isi.end()));
        for(const auto& [count,interval]:std::vector<std::pair<int,double>>{{4,.002},{4,.005},{16,.002}}){
            std::vector<double> isi(count,interval);isi.front()=.01;
            add(3,"m"+std::to_string(count)+"_isi"+std::to_string(int(std::lround(interval*1000)))+"ms",isi);
        }
    }
    return result;
}
INSTANTIATE_TEST_SUITE_P(P1Stable,AxoneBurstDiagnostic,::testing::ValuesIn(Requests()),
    [](const ::testing::TestParamInfo<Request>& value){return value.param.id;});
std::vector<Request> FollowupRequests(const char* profileFile="P1/recovery-selected-profile-v1.json",
    const char* contractFile="protocols/P1-recovery-followup-bursts-v1.json",
    const char* contractKind="axone_recovery_followup_burst_contract",std::size_t count=72){
    const auto root=std::filesystem::path(__FILE__).parent_path().parent_path().parent_path().parent_path();
    Need(root.is_absolute(),"axone_followup_absolute_source_root");
    const auto base=root/"Bin/Configs/SpikeSamples/StructTrain/AxoneTimeLearner";
    const auto load=[](const std::filesystem::path& path){QFile file(QString::fromStdString(path.string()));
        Need(file.open(QIODevice::ReadOnly),"axone_followup_input_file");return file.readAll();};
    const auto payload=load(base/profileFile);
    const auto input=ParseStrictNativeJsonObject(payload.toStdString(),65536);
    Need(input["kind"]==QJsonValue("axone_followup_profile_input") && input["selection_available"].toBool(),"axone_followup_profile_unavailable");
    const auto profile=input["selected_profile"].toObject();
    const auto contract=ParseStrictNativeJsonObject(load(base/contractFile).toStdString(),262144);
    Need(contract["kind"]==QJsonValue(contractKind),"axone_followup_contract_kind");
    std::vector<Request> result;
    for(const auto& value:contract["cases"].toArray()){
        const auto item=value.toObject();std::vector<double> isi;for(const auto& interval:item["source_isi_s"].toArray())isi.push_back(interval.toDouble());
        const int frequency=item["frequency_hz"].toInt(),segments=item["segments"].toInt();
        Need(frequency>0 && 1000000%frequency==0 && segments>0 && !isi.empty(),"axone_followup_case_dimension");
        Request request{item["id"].toString().toStdString(),item["carrier"].toString().toStdString(),item["pattern"].toString().toStdString(),
                        unsigned(frequency),segments,isi};
        request.capacity=profile["capacity_f"].toDouble();request.ltTimeConstant=profile["lt_time_constant_s"].toDouble();
        Need(std::isfinite(*request.capacity) && *request.capacity>0 && std::isfinite(request.ltTimeConstant) && request.ltTimeConstant>0,
             "axone_followup_invalid_profile");
        request.profileInputSha256=QCryptographicHash::hash(payload,QCryptographicHash::Sha256).toHex().toStdString();result.push_back(std::move(request));
    }
    Need(result.size()==count,"axone_followup_inventory_changed");return result;
}
INSTANTIATE_TEST_SUITE_P(P1RecoveryFollowup,AxoneBurstDiagnostic,::testing::ValuesIn(FollowupRequests()),
    [](const ::testing::TestParamInfo<Request>& value){return value.param.id;});
INSTANTIATE_TEST_SUITE_P(P1RecoveryAlternative,AxoneBurstDiagnostic,::testing::ValuesIn(FollowupRequests(
    "P1/recovery-alternative-profile-v1.json","protocols/P1-recovery-alternative-screen-v1.json",
    "axone_recovery_alternative_screen_contract",12)),
    [](const ::testing::TestParamInfo<Request>& value){return value.param.id;});
INSTANTIATE_TEST_SUITE_P(P1RecoveryConfirmation,AxoneBurstDiagnostic,::testing::ValuesIn(FollowupRequests(
    "P1/recovery-alternative-profile-v1.json","protocols/P1-recovery-alternative-confirmation-v1.json",
    "axone_recovery_alternative_confirmation_contract",60)),
    [](const ::testing::TestParamInfo<Request>& value){return value.param.id;});
INSTANTIATE_TEST_SUITE_P(P1RecoveryConvergence,AxoneBurstDiagnostic,::testing::ValuesIn(FollowupRequests(
    "P1/recovery-alternative-profile-v1.json","protocols/P1-recovery-convergence-v1.json",
    "axone_recovery_convergence_contract",18)),
    [](const ::testing::TestParamInfo<Request>& value){return value.param.id;});

std::vector<Request> EnvelopeRequests(){
    const auto root=std::filesystem::path(__FILE__).parent_path().parent_path().parent_path().parent_path();
    auto read=[&](const std::string& relative){
        Need(!relative.empty() && relative.find("..") == std::string::npos && relative.find(':')==std::string::npos && relative.front()!='/',"axone_envelope_member");
        QFile file(QString::fromStdString((root/relative).string()));Need(file.open(QIODevice::ReadOnly),"axone_envelope_source_file");
        auto raw=file.readAll();raw.replace("\r\n","\n");return raw;
    };
    auto document=[&](const QJsonObject& ref){
        const auto raw=read(ref["workspace_path"].toString().toStdString());
        Need(raw.size()==ref["canonical_lf_bytes"].toInt() && QCryptographicHash::hash(raw,QCryptographicHash::Sha256).toHex()==
            ref["canonical_lf_sha256"].toString().toLatin1(),"axone_envelope_source_record_changed");
        return ParseStrictNativeJsonObject(raw.toStdString(),65536);
    };
    const auto manifest=ParseStrictNativeJsonObject(read("Bin/Configs/SpikeSamples/StructTrain/AxoneTimeLearner/P1/operating-envelope-v1/manifest.json").toStdString(),262144);
    Need(manifest["kind"]==QJsonValue("axone_conduction_operating_envelope_manifest") && manifest["condition_count"].toInt()==468,"axone_envelope_manifest");
    std::vector<Request> result;std::set<std::string> ids;
    for(const auto& item:manifest["condition_records"].toArray()){
        const auto c=document(item.toObject());const auto carrier=c["carrier"].toString().toStdString();
        const int frequency=c["frequency_hz"].toInt(),nodes=c["segments"].toInt(),repeat=c["cold_repeat_index"].toInt(-1);
        Need(c["kind"]==QJsonValue("axone_conduction_operating_envelope_condition") && c["schema_version"].toInt()==1 &&
            c["runtime_execution_allowed"]==QJsonValue(true) && c["learning_allowed"]==QJsonValue(false) &&
            c["classification_evaluated"]==QJsonValue(false) && c["physiological_distance_assigned"]==QJsonValue(false) &&
            c["repeats_are_independent_random_trials"]==QJsonValue(false),"axone_envelope_condition_scope");
        Need(c["source_amplitude"]==QJsonValue(1.) && c["source_pulse_width_s"]==QJsonValue(.001) &&
            c["source_frequency_deviation"]==QJsonValue(0.) && c["source_dataset"]==QJsonValue("NDatasetMatrix") &&
            c["source_generator"]==QJsonValue("NPulseGeneratorTransit") && c["frequency_hz"].isDouble() &&
            c["segments"].isDouble() && c["cold_repeat_index"].isDouble() && c["source_state_generation"]==QJsonValue(1) &&
            c["source_time_generation_s"].toDouble()==c["window_s"].toDouble()+1.,"axone_envelope_generator_declaration");
        Need((frequency==2000 || frequency==20000 || frequency==40000) && repeat>=0 && repeat<3 &&
            ((carrier=="NAxoneDelay" && nodes==0) || ((carrier=="NAxoneChain" || carrier=="NAxoneChainAndDelay") &&
            (nodes==2 || nodes==3 || nodes==31))),"axone_envelope_dimensions");
        std::vector<double> isi;double elapsed=0.;std::vector<std::uint64_t> expected;
        const auto declared=c["expected_source_ticks"].toArray();
        for(const auto& gap:c["source_isi_s"].toArray()){
            Need(gap.isDouble() && std::isfinite(gap.toDouble()) && gap.toDouble()>0,"axone_envelope_isi");
            isi.push_back(gap.toDouble());elapsed+=gap.toDouble();expected.push_back(std::uint64_t(std::ceil(elapsed*frequency-1e-9)));
        }
        Need(!isi.empty() && isi.size()<=16 && declared.size()==int(isi.size()),"axone_envelope_source_count");
        for(int i=0;i<declared.size();++i)Need(declared[i].isDouble() && declared[i].toDouble()==double(expected[i]),"axone_envelope_source_tick");
        const double delay=c["delay_s"].toDouble(-1),window=c["window_s"].toDouble(-1),maximumLag=c["maximum_association_lag_s"].toDouble(-1);
        const double physicalDelay=carrier=="NAxoneChain"?0.:delay*std::max(1,nodes-1);
        Need(std::isfinite(delay) && delay>=0 && delay<=.5 && std::isfinite(window) && window*frequency<=70000 &&
            window>elapsed+physicalDelay+.1 && std::isfinite(maximumLag) && maximumLag>=physicalDelay && maximumLag<=.65,
            "axone_envelope_complete_window");
        Request request{c["id"].toString().toStdString(),carrier,c["pattern"].toString().toStdString(),unsigned(frequency),nodes,isi};
        Need(!request.id.empty() && ids.insert(request.id).second,"axone_envelope_unique_ids");
        const auto profileRef=c["profile_input_record"].toObject();const auto profile=document(profileRef)["selected_profile"].toObject();
        Need(profile["capacity_f"].toDouble()==2.5e-11 && profile["lt_time_constant_s"].toDouble()==.00144,"axone_envelope_selected_profile");
        if(carrier!="NAxoneDelay")request.capacity=profile["capacity_f"].toDouble();
        request.ltTimeConstant=profile["lt_time_constant_s"].toDouble();request.profileInputSha256=profileRef["canonical_lf_sha256"].toString().toStdString();
        request.windowSeconds=window;request.delaySeconds=delay;request.maximumLagSeconds=maximumLag;
        request.envelopeFamily=c["family"].toString().toStdString();request.repeatGroup=c["cold_repeat_group"].toString().toStdString();
        request.repeatIndex=repeat;request.declaredSourceTicks=std::move(expected);result.push_back(std::move(request));
    }
    Need(result.size()==468,"axone_envelope_complete_inventory");return result;
}
INSTANTIATE_TEST_SUITE_P(P1OperatingEnvelope,AxoneBurstDiagnostic,::testing::ValuesIn(EnvelopeRequests()),
    [](const ::testing::TestParamInfo<Request>& value){return value.param.id;});
TEST(AxoneConductionEnvelopePlan,DeclaresAllFamilies){
    std::map<std::string,int> counts;for(const auto& c:EnvelopeRequests())++counts[c.envelopeFamily];
    EXPECT_EQ(counts,(std::map<std::string,int>{{"historical_grid",90},{"long_chain",30},{"coarse_dense",24},{"delay_range",288},{"continuous_history",36}}));
}
TEST(AxoneConductionEnvelopePlan,DeclaresThreeColdRepeats){
    std::map<std::string,std::set<int>> groups;for(const auto& c:EnvelopeRequests())groups[c.repeatGroup].insert(c.repeatIndex);
    ASSERT_EQ(groups.size(),156);for(const auto& pair:groups)EXPECT_EQ(pair.second,(std::set<int>{0,1,2}));
}
TEST(AxoneConductionEnvelopePlan,IncludesAllThreeCarriers){
    std::set<std::string> carriers;for(const auto& c:EnvelopeRequests())carriers.insert(c.carrier);
    EXPECT_EQ(carriers,(std::set<std::string>{"NAxoneDelay","NAxoneChain","NAxoneChainAndDelay"}));
}
TEST(AxoneConductionEnvelopePlan,CoversThreeClocks){
    std::set<unsigned> clocks;for(const auto& c:EnvelopeRequests())clocks.insert(c.frequency);
    EXPECT_EQ(clocks,(std::set<unsigned>{2000,20000,40000}));
}
TEST(AxoneConductionEnvelopePlan,IncludesHalfSecondDelayAndContinuousSequences){
    bool halfSecond=false,continuous=false;
    for(const auto& c:EnvelopeRequests()){halfSecond=halfSecond || *c.delaySeconds==.5;continuous=continuous || c.isi.size()==12;}
    EXPECT_TRUE(halfSecond);EXPECT_TRUE(continuous);
}
}

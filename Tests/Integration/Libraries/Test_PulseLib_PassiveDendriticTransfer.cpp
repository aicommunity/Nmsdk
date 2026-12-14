#include <gtest/gtest.h>
#include "TimeLearner/NativeModelBuilder.h"
#include "TimeLearner/ModelArchive.h"
#include "TimeLearner/MeasuredResponse.h"
#include "../../../Rdk/Core/Engine/UExceptionLogger.h"
#include "../Support/ConsoleLikeInit.h"
#include "../Support/AxoneStudyArtifacts.h"
#include "../Support/DendriticStudyCapture.h"
#include <QFile>
#include <QJsonArray>
#include <QDir>
#include <algorithm>
#include <iomanip>
#include <locale>
#include <sstream>

namespace {
using namespace RDK;using namespace NMSDK;using namespace NMSDK::TimeLearner;
constexpr unsigned Frequency=20000,LastTick=30000;
void Need(bool v,const char* reason){if(!v)throw std::runtime_error(reason);}
QByteArray Read(const QString& path){QFile f(path);Need(f.open(QIODevice::ReadOnly),"passive_transfer_input_missing");return f.readAll();}
QJsonObject Json(const QByteArray& raw){QJsonParseError error;const auto d=QJsonDocument::fromJson(raw,&error);
    Need(error.error==QJsonParseError::NoError && d.isObject(),"passive_transfer_json_invalid");return d.object();}
QString Sha(const QByteArray& raw){return QString::fromLatin1(QCryptographicHash::hash(raw,QCryptographicHash::Sha256).toHex());}
struct TransferCase {int length;std::string capacity,id;};
std::vector<TransferCase> Cases(){std::vector<TransferCase> out;for(const auto& c:{"c1000pf","c25pf"})
    for(int length:{1,2,4,8,16,32,64,128,256,512})out.push_back({length,c,"length"+std::to_string(length)+"_"+c});return out;}
QJsonObject Features(const std::vector<ResponseSample>& values,double sourceTime){
    Need(std::isfinite(sourceTime),"passive_transfer_nonfinite_source_time");
    const auto f=ExtractMeasuredResponse(values,values.front().rawPotential,1e-9);
    Need(f.validity==ResponseFeatureValidity::Valid,"passive_transfer_invalid_feature_samples");
    const auto maximum=std::max_element(values.begin(),values.end(),[](const auto& a,const auto& b){return a.rawPotential<b.rawPotential;});
    QJsonObject out{{"baseline",values.front().rawPotential},{"maximum_observed_raw",maximum->rawPotential},
        {"maximum_observed_time",maximum->time},{"positive_maxima",int(f.positiveMaxima.size())},
        {"global_maximum_clipped",f.globalMaximumClipped},{"boundary_response_clipped",f.boundaryResponseClipped},
        {"minimum_feature_amplitude",1e-9},{"minimum_training_amplitude",1e-6},
        {"interior_peak_resolved",bool(f.globalMaximum) && !f.globalMaximumClipped}};
    if(!f.globalMaximum || f.globalMaximumClipped){out["delay_map_eligible"]=false;return out;}
    const auto peak=*f.globalMaximum;out["raw_peak"]=peak.rawPotential;out["peak_amplitude"]=peak.amplitude;
    out["peak_time"]=peak.time;out["peak_delay_from_source_s"]=peak.time-sourceTime;
    out["delay_map_eligible"]=peak.amplitude>=1e-6 && peak.time>=sourceTime && !f.boundaryResponseClipped;
    const double half=values.front().rawPotential+.5*peak.amplitude;std::size_t left=peak.firstSample,right=peak.lastSample;
    while(left && values[left-1].rawPotential>=half)--left;
    while(right+1<values.size() && values[right+1].rawPotential>=half)++right;
    if(left==0 || right+1==values.size()){out["half_width_complete"]=false;out["delay_map_eligible"]=false;return out;}
    const auto crossing=[&](std::size_t a,std::size_t b){const auto& x=values[a];const auto& y=values[b];
        Need(x.rawPotential!=y.rawPotential,"passive_transfer_flat_half_crossing");return x.time+(half-x.rawPotential)*(y.time-x.time)/(y.rawPotential-x.rawPotential);};
    const double rise=crossing(left-1,left),fall=crossing(right,right+1);
    out["half_width_complete"]=true;out["half_rise"]=rise;out["half_fall"]=fall;out["fwhm_s"]=fall-rise;return out;
}
class PassiveDendriticTransfer:public ::testing::Test,public ::testing::WithParamInterface<TransferCase>{
protected:
    UEPtr<UStorage> storage;UEPtr<UEnvironment> env;UEPtr<UNet> model;UEPtr<UExceptionLogger> logger;
    unsigned oldMask=0;ULongTime oldTime=0;
    void SetUp()override{
        const auto& core=NmsdkTests::InitEngineForPulseLibTests();storage=core.storage;env=core.environment;
        ASSERT_TRUE(storage);ASSERT_TRUE(env);oldTime=env->GetTime().GetTime();env->DestroyModel();env->SetUseIndTimeStepFlag(false);
        ASSERT_TRUE(env->CreateModel("NModel"));model=dynamic_pointer_cast<UNet>(env->GetModel());ASSERT_TRUE(model);
        model->SetGlobalTimeStep(Frequency);env->GetTime().SetTime(0);logger=UEPtr<UExceptionLogger>(env->GetLogger().Get());ASSERT_TRUE(logger);
        oldMask=logger->GetDebugSysEventsMask();logger->SetDebugSysEventsMask(oldMask & ~unsigned(RDK_SYS_DEBUG_PROPERTIES));
    }
    void TearDown()override{if(logger)logger->SetDebugSysEventsMask(oldMask);if(model)model->BreakLinks();
        if(env){env->DestroyModel();env->GetTime().SetTime(oldTime);}}
};
TEST_P(PassiveDendriticTransfer, MeasuresActualDelayAndLossBeforeSelectingLengthBounds){
    const auto c=GetParam();NmsdkTests::AxoneStudyArtifacts files("PassiveDendriticTransfer/"+c.id);
    QJsonObject report{{"kind","passive_dendritic_transfer_observation"},{"schema_version",1},{"id",QString::fromStdString(c.id)},
        {"complete",false},{"training_performed",false},{"classification_evaluated",false}};
    try{
        const QDir root(QString::fromUtf8(NMSDK_AXONE_CORPUS_ROOT));
        const auto configRaw=Read(root.filePath("Bin/Configs/SpikeSamples/StructTrain/AxoneTimeLearner/P3/passive-transfer-v1/references.json"));
        const auto config=Json(configRaw);files.Write("condition.json",configRaw,false);
        Need(config["kind"]==QJsonValue("passive_dendritic_transfer_conditions") && config["frequency_hz"].toInt()==Frequency &&
            config["last_tick"].toInt()==LastTick,"passive_transfer_frozen_condition_changed");
        const auto reference=config["receiver_references"].toObject()[QString::fromStdString(c.capacity)].toObject();
        const auto archiveRaw=Read(QDir(config["data_root"].toString()).filePath(reference["archive_relative"].toString()));
        Need(Sha(archiveRaw)==reference["archive_sha256"].toString(),"passive_transfer_receiver_archive_changed");
        NmsdkTools::PrepareModelArchive(Json(archiveRaw),storage,env,"axone-common-receiver-kernel-v1");
        NativeModelSpec spec;spec.frequencyHz=Frequency;spec.neuronClass=reference["neuron_class"].toString().toStdString();
        spec.inputs.assign(4,NativeInitialInput{c.length,1,86e6});spec.initialIsi={.01,.08,.16,.24};
        spec.allocatedCableLengths.assign(4,c.length);spec.editPolicy.maximumCableLength=512;
        const auto built=ConstructNativeLearnerModel(*model,spec);Need(built.status==NativeModelBuildStatus::Constructed,"passive_transfer_cold_build_rejected");
        const auto inspected=InspectNativeLearnerModel(*model,spec,std::vector<int>(4,c.length));
        Need(inspected.status==NativeModelBuildStatus::Adopted,"passive_transfer_geometry_readback_failed");
        auto dataset=model->GetComponentL<NDatasetMatrix>("DatasetMatrix",true);auto neuron=model->GetComponentL<NPulseNeuron>("Neuron",true);
        Need(dataset && neuron,"passive_transfer_physical_nodes_missing");auto source=dataset->GetComponentL<NPulseGeneratorTransit>("Generator1",true);Need(bool(source),"passive_transfer_source_missing");
        MDMatrix<double> pattern;pattern.Assign(1,1,.01);dataset->MaxSpikesPerFeature=1;dataset->MatrixData=pattern;dataset->Build();
        Need(dataset->GetComponentL<NPulseGeneratorTransit>("Generator1",true)==source,"passive_transfer_source_replaced");
        dataset->StateGeneration=2;dataset->Delay=2.;dataset->LoopSamples=false;dataset->AdvanceSampleAfterBurst=false;
        source->Amplitude=1.;source->PulseLength=.001;source->FrequencyDeviation=0.;source->UseTransitSignal=false;source->UsePatternOutput=false;
        model->Init();model->Reset();Need(model->IsReady() && model->IsInit(),"passive_transfer_model_not_initialized");
        NativeProbeBindings bindings;bindings.owner=model.Get();bindings.neuron=neuron;bindings.dataset=dataset;bindings.inputCount=1;bindings.branch=false;
        for(int i=1;i<=4;++i){auto soma=neuron->GetComponentL<NPulseMembrane>("Soma"+std::to_string(i),true);Need(bool(soma),"passive_transfer_soma_missing");bindings.somas.push_back(soma);}
        const NmsdkTools::ModelBoundarySources ports{{&source->Output,"burst"}};files.Json("receiver-before.json",NmsdkTools::IdentifyModel(neuron.Get(),ports));
        NmsdkTests::DendriticStudyCapture capture(bindings,[&](const MDMatrix<double>& wanted){
            Need(wanted.GetRows()==1 && wanted.GetCols()==1 && wanted(0,0)==.01 &&
                dataset->MatrixData.GetRows()==1 && dataset->MatrixData.GetCols()==1 && dataset->MatrixData(0,0)==.01,
                "passive_transfer_prepared_pattern_changed");});
        NativeRecognitionTrialRequest request;request.runId="P3-passive-transfer-v1";request.trialId=c.id;request.sampleId="single-pulse";request.label="target";
        request.pattern=pattern;request.patternHash=NmsdkTools::CanonicalModelDataSha256(QJsonArray{.01}).toStdString();request.duration=double(LastTick)/Frequency;
        request.maximumSamples=LastTick+1;request.recordThresholdPotential=true;request.resetPolicy=RecognitionResetPolicy::PerTrial;
        request.somaLayout=RecognitionSomaLayout::FullPhysicalReceiver;
        std::vector<std::vector<ResponseSample>> somas(4);std::vector<ResponseSample> comparator;unsigned count=0;
        std::ostringstream csv;csv.imbue(std::locale::classic());csv<<std::setprecision(17)<<"tick,time,source,soma1,soma2,soma3,soma4,lt_input,lt_decision,lt_output,neuron_output\n";
        capture.Queue(request,[&](const NmsdkTests::DendriticStudySample& sample){Need(sample.tick==count++ && sample.somas.size()==4,"passive_transfer_sample_order");
            csv<<sample.tick<<','<<sample.time<<','<<sample.source;for(unsigned i=0;i<4;++i){csv<<','<<sample.somas[i];somas[i].push_back({sample.time,sample.somas[i]});}
            csv<<','<<sample.ltInput<<','<<sample.ltDecision<<','<<sample.ltOutput<<','<<sample.neuronOutput<<'\n';comparator.push_back({sample.time,sample.ltDecision});});
        const auto marker=model->OperationFailureSequence();
        for(unsigned tick=0;tick<=LastTick;++tick){if(!capture.BeforeTick())break;model->Calculate();
            Need(!model->HasOperationFailureSince(marker),"passive_transfer_native_calculation_failure");
            const bool observed=capture.AfterTick();env->IncreaseModelTimeByStep();if(!observed || capture.Closed())break;}
        const auto observation=capture.Finish();files.Write("single-pulse.csv",QByteArray::fromStdString(csv.str()));
        files.Json("observation.json",NativeRecognitionTrialJson(observation));files.Json("receiver-after.json",NmsdkTools::IdentifyModel(neuron.Get(),ports));
        Need(observation.complete && observation.valid && count==LastTick+1 && observation.stimulusTimes.size()==1 &&
            std::abs(observation.stimulusTimes[0]-.01)<=1e-12,"passive_transfer_incomplete_native_observation");
        const double sourceTime=observation.stimulusTimes.front();
        QJsonArray measured;for(const auto& samples:somas)measured.append(Features(samples,sourceTime));
        report["complete"]=true;report["frequency_hz"]=int(Frequency);report["samples"]=int(count);report["source_spikes"]=1;report["receiving_paths"]=4;
        report["attachment_length"]=c.length;report["receiver_reference"]=reference;report["soma_features"]=measured;report["comparator_features"]=Features(comparator,sourceTime);
        report["nonspiking_control_satisfied"]=observation.spikeTimes.empty();report["actual_lt_spikes"]=int(observation.spikeTimes.size());
        report["logger_debug_enabled"]=logger->GetDebugMode();report["logger_system_mask"]=double(logger->GetDebugSysEventsMask());
        report["absence_of_resolved_peak_is_not_physical_impossibility"]=true;files.Finish(report);
    }catch(const std::exception& error){report["failure"]=QString::fromUtf8(error.what());files.Finish(report);throw;}
}
INSTANTIATE_TEST_SUITE_P(P3Passive,PassiveDendriticTransfer,::testing::ValuesIn(Cases()),
    [](const ::testing::TestParamInfo<TransferCase>& info){return info.param.id;});
void CheckBoundaryTail(bool rising){
    const std::vector<ResponseSample> samples{{0.,0.},{.01,.002},{.02,.004},{.03,.002},{.04,.0001},{.05,rising?.0002:.00005}};
    const auto features=Features(samples,.01);EXPECT_FALSE(features["global_maximum_clipped"].toBool());EXPECT_TRUE(features["half_width_complete"].toBool());
    EXPECT_EQ(features["boundary_response_clipped"].toBool(),rising);EXPECT_EQ(features["delay_map_eligible"].toBool(),!rising);
    QJsonArray source;for(const auto& sample:samples)source.append(QJsonObject{{"time",sample.time},{"soma1",sample.rawPotential}});
    const auto* info=::testing::UnitTest::GetInstance()->current_test_info();
    NmsdkTests::AxoneStudyArtifacts files("PassiveTransferFeatureChecks/"+std::string(info->name()));
    files.Json("input-and-features.json",QJsonObject{{"samples",source},{"features",features}});
    files.Finish(QJsonObject{{"kind","passive_transfer_feature_boundary_check"},{"complete",true},
        {"boundary_rising",rising},{"native_model_executed",false},{"scientific_measurement",false}});
}
TEST(PassiveTransferFeatureCheck,RejectsPartialLaterResponseWithResolvedEarlierPeak){CheckBoundaryTail(true);}
TEST(PassiveTransferFeatureCheck,RetainsCompleteEarlierPeakWithoutBoundaryClip){CheckBoundaryTail(false);}
}

#include <gtest/gtest.h>
#include "NDatasetMatrix.h"
#include "NPulseGenerator.h"
#include "../../../Rdk/Core/Engine/UExceptionLogger.h"
#include "../Support/ConsoleLikeInit.h"
#include <QCryptographicHash>
#include <QDir>
#include <QFile>
#include <QJsonArray>
#include <QJsonDocument>
#include <QJsonObject>
#include <cmath>
#include <cstdlib>
#include <iomanip>
#include <locale>
#include <optional>
#include <set>
#include <sstream>
#include <stdexcept>
#include <vector>

namespace {
using namespace RDK;using namespace NMSDK;
constexpr unsigned Frequency=20000;
void Need(bool value,const char* reason){if(!value)throw std::runtime_error(reason);}
struct CorpusCase {int span;bool monotonic;std::string id;};
class AxoneCommonInputSource:public ::testing::Test,public ::testing::WithParamInterface<CorpusCase> {
protected:
    UEPtr<UStorage> storage;UEPtr<UEnvironment> environment;UEPtr<UNet> model;
    UEPtr<UExceptionLogger> logger;unsigned oldMask=0;ULongTime oldTime=0;
    void SetUp()override{
        const auto& core=NmsdkTests::InitEngineForPulseLibTests();storage=core.storage;environment=core.environment;
        ASSERT_TRUE(storage);ASSERT_TRUE(environment);oldTime=environment->GetTime().GetTime();environment->DestroyModel();
        environment->SetUseIndTimeStepFlag(false);ASSERT_TRUE(environment->CreateModel("NModel"));
        model=dynamic_pointer_cast<UNet>(environment->GetModel());ASSERT_TRUE(model);model->SetGlobalTimeStep(Frequency);
        logger=UEPtr<UExceptionLogger>(environment->GetLogger().Get());ASSERT_TRUE(logger);oldMask=logger->GetDebugSysEventsMask();
        logger->SetDebugSysEventsMask(oldMask & ~unsigned(RDK_SYS_DEBUG_PROPERTIES));environment->GetTime().SetTime(0);
    }
    void TearDown()override{
        if(logger)logger->SetDebugSysEventsMask(oldMask);if(model)model->BreakLinks();
        if(environment){environment->DestroyModel();environment->GetTime().SetTime(oldTime);}
    }
    void Save(const std::string& name,const QByteArray& bytes){
        const auto root=std::getenv("TIMELEARNER_EXECUTION_OUTPUT");if(!root)return;
        const auto folder=QDir(QString::fromLocal8Bit(root)).filePath("AxoneCommonInputs/"+QString::fromStdString(GetParam().id));
        Need(QDir().mkpath(folder),"common_input_output_directory");QFile file(QDir(folder).filePath(QString::fromStdString(name)));
        Need(file.open(QIODevice::WriteOnly|QIODevice::NewOnly) && file.write(bytes)==bytes.size() && file.flush(),"common_input_output_write");
    }
};
TEST_P(AxoneCommonInputSource, ReadsEveryDeclaredFrontWithResetAndMonotonicClocks){
    const auto c=GetParam();const auto path=QDir(QString::fromUtf8(NMSDK_AXONE_CORPUS_ROOT)).filePath(
        "Bin/Configs/SpikeSamples/StructTrain/AxoneTimeLearner/P6/common-inputs-v1/span"+QString::number(c.span)+"_f20000.json");
    QFile input(path);ASSERT_TRUE(input.open(QIODevice::ReadOnly));const auto bytes=input.readAll();
    const auto corpus=QJsonDocument::fromJson(bytes).object();ASSERT_EQ(corpus["kind"],QJsonValue("axone_common_input_corpus"));
    ASSERT_EQ(corpus["frequency_hz"].toInt(),int(Frequency));ASSERT_EQ(corpus["M"].toInt(),4);
    const auto target=corpus["target"].toObject()["expected_source_ticks"].toArray();ASSERT_EQ(target.size(),4);
    QJsonArray rows=corpus["historical_matrix"].toArray();ASSERT_EQ(rows.size(),8);
    ASSERT_EQ(corpus["calibration_foils"].toArray().size(),16);ASSERT_EQ(corpus["independent_test_foils"].toArray().size(),256);
    for(const auto& row:corpus["calibration_foils"].toArray())rows.append(row);
    for(const auto& row:corpus["independent_test_foils"].toArray())rows.append(row);
    auto dataset=dynamic_pointer_cast<NDatasetMatrix>(storage->TakeObject("NDatasetMatrix"));ASSERT_TRUE(dataset);
    dataset->Name="Source";dataset->SetEnvironment(environment);dataset->SetGlobalTimeStep(Frequency);
    dataset->NumSamples=1;dataset->NumFeatures=1;dataset->MaxSpikesPerFeature=4;dataset->PulseGeneratorClassName="NPulseGeneratorTransit";
    dataset->Delay=2.;dataset->AdvanceSampleAfterBurst=false;dataset->LoopSamples=false;dataset->StateGeneration=2;
    MDMatrix<double> pattern;pattern.Assign(4,1,0.);const auto targetIsi=corpus["target"].toObject()["isi_s"].toArray();
    for(int i=0;i<4;++i)pattern(i,0)=targetIsi[i].toDouble();dataset->MatrixData=pattern;
    MDMatrix<int> labels;labels.Assign(1,1,1);dataset->MatrixClasses=labels;dataset->Iteration=0;
    UEPtr<UContainer> base=dataset;ASSERT_NE(model->AddComponent(base),ForbiddenId);model->Init();
    ASSERT_TRUE(model->IsReady());ASSERT_TRUE(model->IsInit());
    auto source=dataset->GetComponentL<NPulseGeneratorTransit>("Generator1",true);ASSERT_TRUE(source);
    source->Amplitude=1.;source->PulseLength=.001;source->FrequencyDeviation=0.;source->UseTransitSignal=false;source->UsePatternOutput=false;
    std::set<std::string> identifiers;std::set<std::vector<unsigned>> occupied;QJsonArray observations;
    for(const auto& item:rows){
        const auto row=item.toObject();const auto id=row["id"].toString().toStdString();ASSERT_TRUE(identifiers.insert(id).second);
        const auto isi=row["isi_s"].toArray(),declared=row["expected_source_ticks"].toArray();ASSERT_EQ(isi.size(),4);ASSERT_EQ(declared.size(),4);
        std::vector<unsigned> wanted;QJsonArray actual,history;
        for(int i=0;i<4;++i){ASSERT_TRUE(isi[i].isDouble());ASSERT_GT(isi[i].toDouble(),0.);pattern(i,0)=isi[i].toDouble();
            ASSERT_TRUE(declared[i].isDouble());ASSERT_EQ(declared[i].toDouble(),double(declared[i].toInt()));
            ASSERT_GT(declared[i].toInt(),0);wanted.push_back(unsigned(declared[i].toInt()));if(i)ASSERT_GT(wanted[i],wanted[i-1]);}
        const bool generated=row["role"]==QJsonValue("calibration_foil") || row["role"]==QJsonValue("test_foil");
        if(generated){ASSERT_EQ(wanted.front(),unsigned(target[0].toInt()));ASSERT_EQ(wanted.back(),unsigned(target[3].toInt()));
            ASSERT_TRUE(occupied.insert(wanted).second);for(int i=1;i<4;++i)ASSERT_GE(wanted[i]-wanted[i-1],40u);}
        else occupied.insert(wanted);
        if(!c.monotonic)environment->GetTime().SetTime(0);
        const auto marker=model->OperationFailureSequence();dataset->MatrixData=pattern;dataset->Iteration=0;dataset->Build();
        ASSERT_EQ(dataset->GetComponentL<NPulseGeneratorTransit>("Generator1",true),source);
        model->Init();model->Reset();ASSERT_FALSE(model->HasOperationFailureSince(marker));
        ASSERT_TRUE(dataset->IsReady());ASSERT_TRUE(dataset->IsInit());
        ASSERT_EQ(source->Amplitude.GetData(),1.);ASSERT_EQ(source->PulseLength.GetData(),.001);
        ASSERT_EQ(source->FrequencyDeviation.GetData(),0.);ASSERT_FALSE(source->UseTransitSignal.GetData());ASSERT_FALSE(source->UsePatternOutput.GetData());
        const double begin=environment->GetTime().GetDoubleTime();
        const unsigned lastTick=wanted.back()+40;bool high=false;std::vector<unsigned> fronts;
        std::vector<double> capturedHistory;std::optional<double> watermark;
        std::ostringstream csv;csv.imbue(std::locale::classic());csv<<std::setprecision(17)<<"tick,time,source\n";
        for(unsigned tick=0;tick<=lastTick;++tick){
            model->Calculate();ASSERT_FALSE(model->HasOperationFailureSince(marker));const double time=environment->GetTime().GetDoubleTime();
            ASSERT_LE(std::abs(time-begin-double(tick)/Frequency),1e-10);
            const auto& out=source->Output.GetData();ASSERT_EQ(out.GetSize(),1);const double value=out(0,0);ASSERT_TRUE(value==0. || value==1.);
            if(value==1. && !high){fronts.push_back(tick);actual.append(int(tick));}high=value==1.;csv<<tick<<','<<time<<','<<value<<'\n';
            // A one-shot pulse switches Frequency back to zero, which clears
            // OutputPulseTimes. Capture the actual history at EVERY frame;
            // a final snapshot alone cannot represent the whole packet.
            const auto& times=source->OutputPulseTimes.GetData();ASSERT_EQ(times.GetRows(),1);std::optional<double> previous;
            for(int index=0;index<times.GetCols();++index){const double event=times(0,index);
                ASSERT_TRUE(std::isfinite(event));ASSERT_GE(event,begin);ASSERT_LE(event,time);
                if(previous)ASSERT_GT(event,*previous);previous=event;
                if(!watermark || event>*watermark)capturedHistory.push_back(event);
            }
            if(previous && (!watermark || *previous>*watermark))watermark=previous;
            environment->IncreaseModelTimeByStep();
        }
        const auto raw=QByteArray::fromStdString(csv.str());Save(id+".csv",raw);
        ASSERT_FALSE(high);ASSERT_EQ(fronts,wanted)<<id;
        ASSERT_EQ(capturedHistory.size(),4u);
        for(int i=0;i<4;++i){ASSERT_LE(std::abs((capturedHistory[i]-begin)*Frequency-wanted[i]),1e-6);history.append(capturedHistory[i]);}
        ASSERT_EQ(dataset->MatrixData.GetData(),pattern);ASSERT_TRUE(dataset->WasPlaybackHandledBeforeChildren());
        observations.append(QJsonObject{{"id",QString::fromStdString(id)},{"role",row["role"]},{"isi_s",isi},{"begin",begin},
            {"end",begin+double(lastTick)/Frequency},{"samples",int(lastTick+1)},{"actual_source_ticks",actual},
            {"actual_source_history",history},{"csv_sha256",QString::fromLatin1(QCryptographicHash::hash(raw,QCryptographicHash::Sha256).toHex())}});
    }
    Save("source-readback.json",QJsonDocument(QJsonObject{{"kind","axone_common_input_source_observation"},{"schema_version",1},
        {"complete",true},{"corpus_id",corpus["corpus_id"]},{"corpus_sha256",QString::fromLatin1(QCryptographicHash::hash(bytes,QCryptographicHash::Sha256).toHex())},
        {"frequency_hz",int(Frequency)},{"clock_policy",c.monotonic?"monotonic":"rewind_before_each_window"},
        {"source_class",QString::fromStdString(source->GetCompClassName())},{"state_generation",dataset->StateGeneration.GetData()},
        {"logger_debug_enabled",logger->GetDebugMode()},{"logger_system_mask",double(logger->GetDebugSysEventsMask())},
        {"original_logger_system_mask",double(oldMask)},{"presentations",observations},{"training_performed",false},
        {"receiver_present",false},{"classification_evaluated",false}}).toJson());
}
std::vector<CorpusCase> CorpusCases(){std::vector<CorpusCase> cases;for(int span:{25,50,100,200,480})for(bool monotonic:{false,true})
    cases.push_back({span,monotonic,"span"+std::to_string(span)+(monotonic?"_monotonic":"_rewind")});return cases;}
INSTANTIATE_TEST_SUITE_P(P4P6Input,AxoneCommonInputSource,::testing::ValuesIn(CorpusCases()),
    [](const ::testing::TestParamInfo<CorpusCase>& info){return info.param.id;});
}

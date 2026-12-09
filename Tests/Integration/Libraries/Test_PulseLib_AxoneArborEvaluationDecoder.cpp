#include <gtest/gtest.h>
#include <QJsonArray>
#include <stdexcept>
#include "TimeLearner/AxoneArborEvaluationDecoder.h"

using namespace NMSDK::TimeLearner;
namespace {
QJsonObject Packet(const char* id,double last,unsigned tick){return {{"sample_id",id},
    {"isi_s",QJsonArray{.001,.004,.005,last}},{"source_ticks",QJsonArray{20,100,200,int(tick)}},{"end_tick",30000}};}
QJsonObject Request(){
    const auto target=Packet("target0",.005,300),second=Packet("target1",.006,320),foil=Packet("test_foil",.007,340);
    QJsonArray recipients;for(unsigned i=0;i<16;++i)recipients.append(QJsonObject{
        {"receiver_id",QString("R%1").arg(i+1,2,10,QChar('0'))},{"target_sample_id",i%2?"target1":"target0"},
        {"model_sha256",QString(64,'d')},{"threshold",1.},{"calibration_state","NoMeasuredGap"}});
    return {{"kind","axone_arbor_independent_evaluation_request"},{"schema_version",1},{"run_id","pure_decoder_fixture"},
        {"frequency_hz",20000},{"phase","IndependentTest"},{"first_ordinal",0},
        {"targets",QJsonArray{target,second}},{"trials",QJsonArray{target,second,foil}},
        {"calibration_foils",QJsonArray{Packet("cal_foil",.008,360)}},{"test_foil_sample_ids",QJsonArray{"test_foil"}},
        {"recipients",recipients},{"freeze",QJsonObject{{"export_manifest_sha256",QString(64,'a')},
        {"calibration_report_sha256",QString(64,'b')},{"tree_sha256",QString(64,'c')},
        {"source_model_sha256",QString(64,'c')},{"bindings_sha256",QString(64,'c')}}},
        {"limits",QJsonObject{{"maximum_window_scalars",16000000},{"maximum_window_events",200000}}}};
}
AxoneArborEvaluationSinks Sinks(){return {
    [](const AxoneArborSample&,const std::vector<NativeRecognitionTrialSample>&){},
    [](const std::string&,unsigned,const std::vector<AxoneArborRecognitionRecipient>&){},
    [](const std::string&,unsigned,const AxoneArborRecognitionResult&){return std::string("metadata_only");}};}
}
TEST(AxoneArborEvaluationDecoder, PreservesM4BitsAndPrimaryProjection){
    const auto c=DecodeAxoneArborEvaluation(Request(),Sinks());EXPECT_EQ(c.frequency,20000u);
    ASSERT_EQ(c.recipients.size(),16u);ASSERT_EQ(c.trials[1].isi.size(),4u);EXPECT_EQ(c.trials[1].isi[3],.006);
    EXPECT_EQ(c.trials[1].sourceTicks,(std::vector<unsigned>{20,100,200,320}));
    const auto p=ProjectAxoneArborEvaluation(c);EXPECT_EQ(p[0],(std::vector<unsigned>{0,2}));EXPECT_EQ(p[1],(std::vector<unsigned>{1,2}));
}
TEST(AxoneArborEvaluationDecoder, RejectsUnknownAndMissingFields){
    auto r=Request();r["pulse_router"]=false;EXPECT_THROW(DecodeAxoneArborEvaluation(r,Sinks()),std::invalid_argument);
    r=Request();r.remove("freeze");EXPECT_THROW(DecodeAxoneArborEvaluation(r,Sinks()),std::invalid_argument);
}
TEST(AxoneArborEvaluationDecoder, RejectsUnfinishedCalAndWrongThresholdType){
    for(bool wrongType:{false,true}){auto r=Request();auto rows=r["recipients"].toArray();auto row=rows[0].toObject();
        if(wrongType)row["threshold"]="1";else row["calibration_state"]="Characterization";rows[0]=row;r["recipients"]=rows;
        EXPECT_THROW(DecodeAxoneArborEvaluation(r,Sinks()),std::invalid_argument);}
}
TEST(AxoneArborEvaluationDecoder, RejectsUnknownPhaseAndSeveralColdWindows){
    auto r=Request();r["phase"]="Calibration";EXPECT_THROW(DecodeAxoneArborEvaluation(r,Sinks()),std::invalid_argument);
    r["phase"]="ColdTargetReplay";r["test_foil_sample_ids"]=QJsonArray{};EXPECT_THROW(DecodeAxoneArborEvaluation(r,Sinks()),std::invalid_argument);
}
TEST(AxoneArborEvaluationDecoder, RejectsRenamedCalibrationPacket){
    auto r=Request();auto trials=r["trials"].toArray();trials[2]=Packet("test_foil",.008,360);r["trials"]=trials;
    EXPECT_THROW(DecodeAxoneArborEvaluation(r,Sinks()),std::invalid_argument);
}
TEST(AxoneArborEvaluationDecoder, RejectsMissingSinkAndFractionalLimits){
    auto sinks=Sinks();sinks.storeWindow={};EXPECT_THROW(DecodeAxoneArborEvaluation(Request(),sinks),std::invalid_argument);
    auto r=Request();auto limits=r["limits"].toObject();limits["maximum_window_events"]=1.5;r["limits"]=limits;
    EXPECT_THROW(DecodeAxoneArborEvaluation(r,Sinks()),std::invalid_argument);
}

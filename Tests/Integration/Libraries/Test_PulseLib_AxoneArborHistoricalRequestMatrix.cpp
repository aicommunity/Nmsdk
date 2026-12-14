#include <gtest/gtest.h>
#include <QDir>
#include <QFile>
#include <QJsonArray>
#include <QJsonDocument>
#include <QJsonParseError>
#include <cstring>
#include <cstdint>
#include <cstdlib>
#include <set>
#include <stdexcept>
#include <tuple>
#include "TimeLearner/AxoneArborEvaluationDecoder.h"

using namespace NMSDK::TimeLearner;
namespace {
QString Bits(double number){
    std::uint64_t bits=0;static_assert(sizeof(bits)==sizeof(number));
    std::memcpy(&bits,&number,sizeof(bits));return QString::number(qulonglong(bits),16).rightJustified(16,'0');
}
QJsonArray Trials(const std::vector<AxoneArborEvaluationTrial>& trials){
    QJsonArray rows;
    for(const auto& trial:trials){
        QJsonArray isi,ticks;for(double gap:trial.isi)isi.append(Bits(gap));
        for(unsigned tick:trial.sourceTicks)ticks.append(int(tick));
        rows.append(QJsonObject{{"sample_id",QString::fromStdString(trial.sampleId)},
            {"isi_bits",isi},{"source_ticks",ticks},{"end_tick",int(trial.endTick)}});
    }return rows;
}
QJsonObject Decoded(const AxoneArborEvaluationConfig& c){
    QJsonArray recipients,projections,foilIds;
    for(const auto& recipient:c.recipients)recipients.append(QJsonObject{
        {"receiver_id",QString::fromStdString(recipient.receiverId)},
        {"target_sample_id",QString::fromStdString(recipient.targetSampleId)},
        {"model_sha256",QString::fromStdString(recipient.expectedModelSha256)},
        {"threshold_bits",Bits(recipient.expectedThreshold)},
        {"calibration_state",QString::fromStdString(recipient.calibrationState)}});
    for(const auto& projection:ProjectAxoneArborEvaluation(c)){
        QJsonArray indices;for(unsigned i:projection)indices.append(int(i));projections.append(indices);
    }
    for(const auto& id:c.testFoilSampleIds)foilIds.append(QString::fromStdString(id));
    return {{"run_id",QString::fromStdString(c.runId)},{"frequency_hz",int(c.frequency)},
        {"phase",QString::fromStdString(AxoneArborEvaluationPhaseName(c.phase))},{"first_ordinal",int(c.firstOrdinal)},
        {"targets",Trials(c.targets)},{"trials",Trials(c.trials)},{"calibration_foils",Trials(c.calibrationFoils)},
        {"recipients",recipients},{"primary_projections",projections},{"test_foil_sample_ids",foilIds},
        {"freeze",QJsonObject{{"export_manifest_sha256",QString::fromStdString(c.exportManifestSha256)},
            {"calibration_report_sha256",QString::fromStdString(c.calibrationReportSha256)},
            {"tree_sha256",QString::fromStdString(c.expectedTreeSha256)},
            {"source_model_sha256",QString::fromStdString(c.expectedSourceModelSha256)},
            {"bindings_sha256",QString::fromStdString(c.expectedBindingsSha256)}}},
        {"limits",QJsonObject{{"maximum_window_scalars",double(c.maximumWindowScalars)},
            {"maximum_window_events",int(c.maximumWindowEvents)}}}};
}
}

// Run once for each admitted span packet. It contains80 real source panels and
//384 phase requests; the five packets cover all400 panels/1920 requests.
// Expectations for freeze/Cal are explicitly metadata-only, never real models.
TEST(AxoneArborHistoricalRequestMatrix, DecodesEveryPublishedRequestWithoutCreatingModels){
    const char* ownedOutput=std::getenv("TIMELEARNER_EXECUTION_OUTPUT");
    ASSERT_TRUE(ownedOutput && *ownedOutput);
    const QDir outputDirectory(QString::fromLocal8Bit(ownedOutput));
    ASSERT_TRUE(outputDirectory.isAbsolute());ASSERT_TRUE(outputDirectory.exists());
    QFile input(outputDirectory.filePath("../native-inputs/P8_request_matrix"));
    ASSERT_TRUE(input.open(QIODevice::ReadOnly));
    ASSERT_LE(input.size(),32*1024*1024);
    auto readObject=[&input](){
        const auto raw=input.readLine(1024*1024+1);QJsonParseError error;
        const auto document=QJsonDocument::fromJson(raw,&error);
        if(raw.isEmpty() || raw.size()>1024*1024 || error.error!=QJsonParseError::NoError || !document.isObject())
            throw std::invalid_argument("P8_historical_request_jsonl");
        return document.object();
    };
    const auto header=readObject();
    ASSERT_EQ(header["kind"].toString(),"axone_P8_historical_native_request_matrix");
    ASSERT_EQ(header["schema_version"].toInt(),1);ASSERT_EQ(header["frequency_hz"].toInt(),20000);
    ASSERT_EQ(header["M"].toInt(),4);ASSERT_EQ(header["expected_panels"].toInt(),80);
    ASSERT_EQ(header["expected_requests"].toInt(),384);
    ASSERT_EQ(header["actual_model_freeze_attested"],QJsonValue(false));
    ASSERT_EQ(header["scientific_P8_admitted"],QJsonValue(false));ASSERT_EQ(header["models_allowed"],QJsonValue(false));
    const int span=header["span_ms"].toInt();ASSERT_TRUE(span==25 || span==50 || span==100 || span==200 || span==480);
    QFile output(outputDirectory.filePath("p8-request-decoded.jsonl"));
    ASSERT_TRUE(output.open(QIODevice::WriteOnly|QIODevice::NewOnly));
    auto writeObject=[&output](const QJsonObject& object){
        const auto raw=QJsonDocument(object).toJson(QJsonDocument::Compact)+'\n';
        if(output.write(raw)!=raw.size() || output.size()>64*1024*1024)
            throw std::runtime_error("P8_historical_decoded_output_budget");
    };
    writeObject(header);std::set<QString> panels;std::set<std::tuple<QString,QString,int>> identities;
    unsigned count=0,callbacks=0;
    AxoneArborEvaluationSinks sinks{
        [&callbacks](const AxoneArborSample&,const std::vector<NativeRecognitionTrialSample>&){++callbacks;},
        [&callbacks](const std::string&,unsigned,const std::vector<AxoneArborRecognitionRecipient>&){++callbacks;},
        [&callbacks](const std::string&,unsigned,const AxoneArborRecognitionResult&){++callbacks;return std::string();}};
    while(!input.atEnd()){
        ASSERT_LT(count,384u);const auto row=readObject();
        ASSERT_EQ(row["kind"].toString(),"axone_P8_historical_native_request_row");
        const auto panel=row["panel_id"].toString();ASSERT_FALSE(panel.isEmpty());panels.insert(panel);
        const auto request=row["request"].toObject();const auto decoded=DecodeAxoneArborEvaluation(request,sinks);
        ASSERT_EQ(decoded.frequency,20000u);ASSERT_GE(decoded.recipients.size(),1u);ASSERT_LE(decoded.recipients.size(),16u);
        for(const auto* trials:{&decoded.targets,&decoded.trials,&decoded.calibrationFoils})
            for(const auto& trial:*trials){ASSERT_EQ(trial.isi.size(),4u);ASSERT_EQ(trial.sourceTicks.size(),4u);}
        const auto phase=QString::fromStdString(AxoneArborEvaluationPhaseName(decoded.phase));
        ASSERT_EQ(phase,row["phase"].toString());
        ASSERT_TRUE(identities.emplace(panel,phase,int(decoded.firstOrdinal)).second);
        writeObject({{"kind","axone_P8_historical_native_decoded_row"},{"panel_id",panel},
            {"source_evaluation_record",row["source_evaluation_record"]},{"cold_index",row["cold_index"]},
            {"decoded",Decoded(decoded)}});++count;
    }
    ASSERT_EQ(count,384u);ASSERT_EQ(panels.size(),80u);ASSERT_EQ(callbacks,0u);
    writeObject({{"kind","axone_P8_historical_native_decoded_completion"},{"span_ms",span},
        {"panels",80},{"requests",384},{"callbacks_invoked",0},{"models_executed",false},
        {"actual_model_freeze_attested",false},{"scientific_P8_admitted",false}});
    ASSERT_TRUE(output.flush());output.close();
}

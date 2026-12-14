#include <gtest/gtest.h>
#include "TimeLearner/NativeCompositeTrainingRecord.h"
#include "TimeLearner/NativeCompositePrimaryBlob.h"
#include "../Support/PhysicalArchiveComparison.h"
#include <vector>

namespace {
using namespace NMSDK::TimeLearner;
NativeCompositeRawTrial RawStorageFixture()
{
    NativeCompositeRawTrial raw;
    auto& spec=raw.actual;
    spec.runId="raw-storage";spec.trialId="raw-storage/0";spec.sampleId="sample";
    spec.patternHash="pattern";spec.modelRevision=std::string(64,'a');
    spec.begin=0.;spec.end=3.;spec.maximumSampleGap=.001;spec.maximumSamples=8192;
    spec.baseline={0.};spec.expectedStimulusIds={"stimulus"};
    spec.windows.push_back({"input",0,0.,3.,"stimulus"});
    raw.prepared.effectiveModelRevision=spec.modelRevision;
    raw.samples.reserve(8192);
    for(int i=0;i<8192;++i) {
        NativeProbeSample sample;sample.time=i*.00025;sample.stimulus=i==10?1.:0.;
        sample.potentials={i*.000001};sample.effectiveModelRevision=spec.modelRevision;
        if(i==10)sample.newStimuli.push_back({"stimulus",sample.time});
        raw.samples.push_back(std::move(sample));
    }
    return raw;
}
}

TEST(NativeRawRecordStorage,ClosedHistoryCopiesShareOnlyImmutableSamplePayload)
{
    const auto raw=RawStorageFixture();const auto bytes=EncodeCompositeRawPrimary(raw);
    NativeCompositeMeasurementRecord record;record.rawTrials.push_back(raw);
    const std::vector<NativeCompositeMeasurementRecord> history(256,record);
    for(const auto& item:history)EXPECT_TRUE(item.rawTrials.front().samples.SharesStorageWith(raw.samples));
    EXPECT_LT(raw.samples.StorageBytes(),raw.samples.size()*64u);
    EXPECT_EQ(EncodeCompositeRawPrimary(history.front().rawTrials.front()),bytes);
    EXPECT_EQ(EncodeCompositeRawPrimary(history.back().rawTrials.front()),bytes);
}

TEST(NativeRawRecordStorage,MutableCopyDetachesPotentialEventsAndRevision)
{
    const auto original=RawStorageFixture();const auto bytes=EncodeCompositeRawPrimary(original);
    auto copy=original;
    copy.samples[10].potentials[0]=42.;copy.samples[10].newStimuli[0].id="changed";
    copy.samples[11].effectiveModelRevision=std::string(64,'b');
    EXPECT_FALSE(copy.samples.SharesStorageWith(original.samples));
    EXPECT_EQ(original.samples[10].newStimuli[0].id,"stimulus");
    EXPECT_DOUBLE_EQ(original.samples[10].potentials[0],.00001);
    EXPECT_EQ(original.samples[11].effectiveModelRevision,original.actual.modelRevision);
    EXPECT_EQ(EncodeCompositeRawPrimary(original),bytes);
    EXPECT_THROW(EncodeCompositeRawPrimary(copy),std::invalid_argument);
}

TEST(NativeRawRecordStorage,DiagnosticWidthRevisionAndEventChangesAreRetained)
{
    NativeCompositeSamples samples;
    NativeProbeSample a;a.time=1.;a.stimulus=.1;a.potentials={1.};a.effectiveModelRevision="first";
    samples.push_back(a);
    auto b=a;b.time=2.;b.potentials={2.,3.};b.effectiveModelRevision="second";
    b.newStimuli={{"two",2.},{"three",2.}};samples.push_back(b);
    auto c=a;c.time=3.;c.potentials.clear();samples.push_back(c);
    EXPECT_EQ(samples.Value(0).potentials,a.potentials);
    EXPECT_EQ(samples.Value(1).potentials,b.potentials);
    EXPECT_EQ(samples.Value(1).effectiveModelRevision,"second");
    EXPECT_TRUE(samples.Value(2).potentials.empty());
    EXPECT_EQ(samples.Value(2).effectiveModelRevision,"first");
    std::vector<std::pair<std::size_t,std::string>> events;
    samples.ForEachStimulus([&](std::size_t i,const auto& e){events.emplace_back(i,e.id);});
    EXPECT_EQ(events,(std::vector<std::pair<std::size_t,std::string>>{{1,"two"},{1,"three"}}));
    const auto before=samples;samples.AddStimulus(0,{"one",1.});
    EXPECT_TRUE(before.Value(0).newStimuli.empty());
    EXPECT_EQ(samples.Value(0).newStimuli.front().id,"one");
}

TEST(NativeCompositePrimaryBlob,LegacyAndCompressedPreserveExactPrimaryBytes)
{
    const auto raw=RawStorageFixture();const auto bytes=EncodeCompositeRawPrimary(raw);
    for(bool compressed:{false,true}) {
        const auto blob=EncodeNativeCompositePrimaryBlob(bytes,compressed);
        EXPECT_EQ(NativeCompositePrimaryBlobBytes(blob),std::size_t(bytes.size()));
        EXPECT_EQ(DecodeNativeCompositePrimaryBlob(blob,bytes.size()),bytes);
        EXPECT_THROW(DecodeNativeCompositePrimaryBlob(blob,bytes.size()-1),std::invalid_argument);
        EXPECT_EQ(blob.contains("encoding"),compressed);
        if(compressed)EXPECT_LT(blob["encoded_bytes"].toDouble(),double(bytes.size()));
    }
}

TEST(NativeCompositePrimaryBlob,IndependentPythonZlibVectorAndMalformedStreams)
{
    const QByteArray expected="time,stimulus,soma0\n0,1,0.25\n";
    const QByteArray packed=QByteArray::fromBase64("eAErycxN1SkuycwtzSkt1inOz0004DLQMdQx0DMy5QIAnzMJAA==");
    const QJsonObject original{{"bytes",double(expected.size())},{"encoding",CompositePrimaryZlibEncoding},
        {"encoded_bytes",double(packed.size())},{"base64",QString::fromLatin1(packed.toBase64())}};
    EXPECT_EQ(DecodeNativeCompositePrimaryBlob(original,expected.size()),expected);
    for(int edit=0;edit<8;++edit) {
        auto blob=original;
        if(edit==0)blob["bytes"]=double(expected.size()-1);
        if(edit==1)blob["bytes"]=double(expected.size()+1);
        if(edit==2)blob["encoding"]="unknown-v9";
        if(edit==3)blob["extra"]=1;
        if(edit>=4 && edit<=6) {
            auto changed=packed;
            if(edit==4)changed.chop(1);
            if(edit==5)changed+='x';
            if(edit==6)changed+=packed;
            blob["encoded_bytes"]=double(changed.size());blob["base64"]=QString::fromLatin1(changed.toBase64());
        }
        if(edit==7)blob["base64"]=blob["base64"].toString()+"\n";
        EXPECT_THROW(DecodeNativeCompositePrimaryBlob(blob,1024),std::invalid_argument)<<edit;
    }
}

TEST(NativeCompositePrimaryBlob,FalseTinyOutputLengthCannotExpandTheAllocation)
{
    const auto original=EncodeNativeCompositePrimaryBlob(QByteArray(1024*1024,'x'),true);
    auto blob=original;blob["bytes"]=16;
    EXPECT_THROW(DecodeNativeCompositePrimaryBlob(blob,16),std::invalid_argument);
    EXPECT_THROW(DecodeNativeCompositePrimaryBlob(original,16),std::invalid_argument);
}

TEST(NativeCompositePrimaryBlob,TransportComparisonRequiresOriginalDigestAndPlaintextHash)
{
    const QByteArray raw="independent original CSV bytes\n";
    const auto sha=QString::fromLatin1(QCryptographicHash::hash(raw,QCryptographicHash::Sha256).toHex());
    const auto archive=[&](QJsonObject blob) {
        QJsonObject value{{"kind","timelearner_composite_measurement_archive"},{"schema_version",2},
            {"source_origin",QString(64,QLatin1Char('a'))},{"owner_family_binding",QString(64,QLatin1Char('b'))},
            {"primary_blobs",QJsonObject{{sha,blob}}},{"retained_record_metadata","exact"}};
        value["artifact_document_sha256"]=NmsdkTools::CanonicalModelDataSha256(value);return value;
    };
    const auto legacy=archive(EncodeNativeCompositePrimaryBlob(raw));
    const auto compressed=archive(EncodeNativeCompositePrimaryBlob(raw,true));
    EXPECT_EQ(NmsdkTests::CompositePrimaryComparisonView(legacy),NmsdkTests::CompositePrimaryComparisonView(compressed));
    const auto rehashedWrong=archive(EncodeNativeCompositePrimaryBlob("different CSV bytes\n",true));
    EXPECT_THROW(NmsdkTests::CompositePrimaryComparisonView(rehashedWrong),std::invalid_argument);
    auto mutated=compressed;mutated["retained_record_metadata"]="changed";
    EXPECT_THROW(NmsdkTests::CompositePrimaryComparisonView(mutated),std::invalid_argument);
    mutated.remove("artifact_document_sha256");mutated["artifact_document_sha256"]=NmsdkTools::CanonicalModelDataSha256(mutated);
    EXPECT_NE(NmsdkTests::CompositePrimaryComparisonView(compressed),NmsdkTests::CompositePrimaryComparisonView(mutated));
    const auto ledger=[&](const QJsonObject& input) {
        QJsonObject value{{"kind","timelearner_candidate_window_recovery_ledger"},{"schema_version",1},
            {"source_origin",input["source_origin"]},{"owner_family_binding",input["owner_family_binding"]},
            {"measurement_archive_document_id",input["artifact_document_sha256"]},{"producer_log_intact",true},
            {"independent_delivery_completeness_verified",false},{"deliveries",QJsonArray{QJsonObject{{"retained_evidence","original"}}}}};
        value["sha256"]=NmsdkTools::CanonicalModelDataSha256(value);return value;
    };
    const auto plainLedger=ledger(legacy),compressedLedger=ledger(compressed);
    EXPECT_NE(plainLedger,compressedLedger);
    EXPECT_EQ(NmsdkTests::RecoveryLedgerComparisonView(plainLedger,legacy),
        NmsdkTests::RecoveryLedgerComparisonView(compressedLedger,compressed));
    EXPECT_THROW(NmsdkTests::RecoveryLedgerComparisonView(plainLedger,compressed),std::invalid_argument);
    auto changed=compressedLedger;changed["deliveries"]=QJsonArray{QJsonObject{{"retained_evidence","changed"}}};
    EXPECT_THROW(NmsdkTests::RecoveryLedgerComparisonView(changed,compressed),std::invalid_argument);
    changed.remove("sha256");changed["sha256"]=NmsdkTools::CanonicalModelDataSha256(changed);
    EXPECT_NE(NmsdkTests::RecoveryLedgerComparisonView(compressedLedger,compressed),
        NmsdkTests::RecoveryLedgerComparisonView(changed,compressed));
    changed=compressedLedger;changed["source_origin"]=QString(64,QLatin1Char('c'));changed.remove("sha256");
    changed["sha256"]=NmsdkTools::CanonicalModelDataSha256(changed);
    EXPECT_THROW(NmsdkTests::RecoveryLedgerComparisonView(changed,compressed),std::invalid_argument);
}

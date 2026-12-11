#include <gtest/gtest.h>
#include "TimeLearner/NativeCompositeTrainingRecord.h"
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

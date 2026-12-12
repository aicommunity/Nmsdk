#pragma once
#include "TimeLearnerJobSupport.h"
#include "TimeLearner/NativeRecognitionTrial.h"
#include <cstring>

namespace NmsdkWorker {
// Validation side channel for explicit attempts. The cursor reads original
// binary64 values from either the legacy vector or the checked binary stream.
// No JSON numeric conversion, second simulation, or retained sample matrix.
class RecognitionSampleDigest {
    QCryptographicHash digest{QCryptographicHash::Sha256};
    QByteArray buffer;
    std::uint64_t trials=0,samples=0;
    void Flush() {if(!buffer.isEmpty()){digest.addData(buffer);buffer.clear();}}
    void Put(std::uint64_t value) {
        for(int i=0;i<8;++i)buffer.append(char((value>>(8*i))&255));
        if(buffer.size()>=4096)Flush();
    }
    void Number(double value) {std::uint64_t bits;std::memcpy(&bits,&value,8);Put(bits);}
    void Text(const std::string& value) {
        Put(value.size());Flush();digest.addData(value.data(),int(value.size()));
    }
    void Values(const std::vector<double>& values) {
        Put(values.size());for(double value:values)Number(value);
    }
public:
    void Add(const NMSDK::TimeLearner::NativeRecognitionTrialObservation& observation) {
        using namespace NMSDK::TimeLearner;
        Put(++trials);Text(observation.request.runId);Text(observation.request.trialId);
        const auto count=NativeRecognitionSampleCount(observation);
        Put(count);Put(observation.request.recordThresholdPotential?1:0);
        NativeRecognitionSampleCursor cursor(observation);
        while(const auto* sample=cursor.Next()) {
            Number(sample->time);Number(sample->stimulus);Values(sample->somaPotentials);
            Number(sample->ltOutput);
            if(observation.request.recordThresholdPotential)Number(sample->thresholdPotential);
            Values(sample->stimulusHistory);Values(sample->spikeHistory);++samples;
        }
    }
    QJsonObject Document() {
        Flush();return Signed({{"kind","nmsdk_recognition_capture_digest"},{"schema_version",1},
            {"encoding","recognition-trials-counted-utf8-binary64-le-v1"},
            {"trials",double(trials)},{"samples",double(samples)},
            {"captured_before_text_export",true},
            {"sha256_samples",QString::fromLatin1(digest.result().toHex())}});
    }
};
}

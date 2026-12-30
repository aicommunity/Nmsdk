#pragma once

#include "Fig5Stimulus.h"
#include "../../Rdk/Deploy/Include/rdk_cpp_initdll.h"

namespace NMSDK::portal {

// Call on the model owner thread. Inspect the active parameters after
// reset, before advancing time or advertising a paused worker as ready.
inline bool checkFig5Model(FixedFig5Stimulus stimulus, QString& error)
{
    if (!stimulus.valid(error)) return false;
    const auto model = RDK::GetModelLock(0);
    if (!model) {
        error = QStringLiteral("Missing Fig5 model");
        return false;
    }
    const auto verify = [&](const char* name, const char* type, const char* parameter, double expected) {
        const auto component = model->GetComponentL(name, true);
        if (!component || component->GetCompClassName() != type) {
            error = QStringLiteral("Missing or unexpected Fig5 component: ") + QString::fromLatin1(name);
            return false;
        }
        const auto property = component->FindProperty(parameter);
        const auto field = dynamic_cast<RDK::UVBaseDataProperty<double>*>(property.Get());
        if (!field || field->GetType() != ::ptPubParameter || field->IsConnected() ||
            field->UsesExternalDataSource() || field->GetData() != expected) {
            error = QStringLiteral("Unexpected Fig5 parameter: %1.%2")
                        .arg(QString::fromLatin1(name), QString::fromLatin1(parameter));
            return false;
        }
        return true;
    };
    return verify("PGenerator", "NPGenerator", "Delay", 0.1) &&
           verify("PGenerator", "NPGenerator", "PulseLength", 0.001) &&
           verify("PGenerator", "NPGenerator", "Frequency", 5.0) &&
           verify("PGenerator", "NPGenerator", "Amplitude", stimulus.amplitude) &&
           verify("CSNM", "NArticleNeuron", "PulseAmplitude", 1.0) &&
           verify("IaF", "NArticleNeuron", "PulseAmplitude", 1.0);
}

} // namespace NMSDK::portal

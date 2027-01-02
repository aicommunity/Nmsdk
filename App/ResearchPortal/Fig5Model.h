#pragma once

#include "Fig5Stimulus.h"
#include <QCryptographicHash>
#include <memory>
#include "../../Rdk/Deploy/Include/rdk_cpp_initdll.h"

namespace NMSDK::portal {

// Compare the active model and its parameter tree on the two owner threads.
// Exclude layout of the Watch tabs and transient state. A worker always resets.
inline QString fig5ModelDigest()
{
    QCryptographicHash hash(QCryptographicHash::Sha256);
    const auto append = [&](const char* text) {
        if (!text) return false;
        const auto release = [](const char* data) { MEngine_FreeBufString(0,data); };
        const std::unique_ptr<const char,decltype(release)> held(text,release);
        if (!*text) return false;
        hash.addData(QByteArray(text));
        return true;
    };
    if (!append(MModel_SaveComponent(0,""))) return {};
    hash.addData(QByteArray(1,'\0'));
    if (!append(MModel_SaveComponentParameters(0,""))) return {};
    return QString::fromLatin1(hash.result().toHex());
}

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

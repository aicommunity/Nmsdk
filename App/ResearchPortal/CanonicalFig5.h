#pragma once

#include "Fig5Model.h"
#include "../../Rdk/Core/Utilities/USupport.h"
#include <typeinfo>
#include <vector>

namespace NMSDK::portal {
namespace canonical_fig5 {

// RDK serializes typeid(T).name() into the XML. Pin the reviewed, initialized
// model for each toolchain separately. CanonicalFig5Test starts with the five
// verified files from Bin and checks this binding against the linked RDK.
inline QByteArray reference()
{
#if defined(Q_OS_WIN) && defined(_MSC_VER)
    return "7d5182453142fb791a069d36fde8f9e72120859a86363bfe808390e9810e07b0";
#elif defined(Q_OS_LINUX)
    return "76b2caae16bf849fa9c0016200b09ec10cd83f928ee66d221adf050f724a32a0";
#else
    return {};
#endif
}

// Take ownership immediately. A second serialization may lease another
// engine buffer. The only parameter substitution is in our own byte array.
inline QByteArray normalized(const char* buffer, double amplitude)
{
    if (!buffer) return {};
    const auto release = [](const char* data) { MEngine_FreeBufString(0,data); };
    const std::unique_ptr<const char,decltype(release)> held(buffer,release);
    QByteArray xml(buffer);
    xml.replace("\r\n","\n");
    // Match UXMLStdSerialize's spelling, including exact round-trip precision
    // for fractions. Never replace a similar number in a different property.
    std::string number;
    RDK::ntoa(amplitude,40,number);
    const auto tag = QByteArray("<Amplitude Type=\"") + typeid(double).name() +
                     "\" PType=\"257\" IoType=\"17\">";
    const auto value = QByteArray::fromStdString(number);
    const auto generator = xml.indexOf("<PGenerator Class=\"NPGenerator\">");
    const auto field = xml.indexOf(tag + value + "</Amplitude>");
    if (generator < 0 || field < generator || xml.count("<Amplitude ") != 1 ||
        xml.indexOf("</PGenerator>",generator) <= field) return {};
    xml.replace(field + tag.size(),value.size(),"1");
    return xml;
}

// A direct RDK data pointer need not appear in the serialized Links list.
// Check the effective sources as well, without evaluating any input.
inline bool bindings()
{
    const auto model = RDK::GetModelLock(0);
    if (!model || model->GetNumComponents() != 4) return false;
    const auto generator = model->GetComponentL("PGenerator",true);
    const auto iaf = model->GetComponentL("IaF",true);
    const auto csnm = model->GetComponentL("CSNM",true);
    const auto recorder = model->GetComponentL("Recorder",true);
    if (!generator || !iaf || !csnm || !recorder ||
        recorder->GetCompClassName() != "UStatisticDoubleMatrix") return false;
    const auto pulse = generator->FindProperty("Output");
    const auto first = iaf->FindProperty("Output");
    const auto second = csnm->FindProperty("Output");
    if (!pulse || !first || !second) return false;
    const auto check = [](const RDK::UContainer* node, const char* port,
                          const std::vector<const RDK::UIProperty*>& expected) {
        bool found = expected.empty();
        for (const auto& entry : node->GetPropertiesList()) {
            const auto* input = dynamic_cast<const RDK::UIPropertyInput*>(entry.second.Property.Get());
            if (!input) continue;
            if (input->UsesExternalDataSource()) return false;
            if (entry.first == port) {
                if (!input->IsConnected() || !input->CanInspectDataSources() ||
                    input->GetDataSources() != expected) return false;
                found = true;
            } else if (input->IsConnected()) return false;
        }
        return found;
    };
    return check(model.Get(),"",{}) && check(generator.Get(),"",{}) &&
           check(iaf.Get(),"Input",{pulse.Get()}) && check(csnm.Get(),"Input",{pulse.Get()}) &&
           check(recorder.Get(),"InputMatrixData",{pulse.Get(),first.Get(),second.Get()});
}
} // namespace canonical_fig5

// Model owner thread, channel 0, with editing stopped. The caller separately
// validates the project clock and reset policy. No files or console are used.
inline bool canonicalFig5(FixedFig5Stimulus stimulus, QString& error)
{
    error.clear();
    if (!checkFig5Model(stimulus,error)) return false;
    const auto model = canonical_fig5::normalized(MModel_SaveComponent(0,""),stimulus.amplitude);
    const auto parameters = canonical_fig5::normalized(MModel_SaveComponentParameters(0,""),stimulus.amplitude);
    if (model.isEmpty() || parameters.isEmpty()) {
        error = QStringLiteral("Cannot verify Fig5 PGenerator.Amplitude in both model and parameters");
        return false;
    }
    const auto actual = QCryptographicHash::hash(model + '\0' + parameters,QCryptographicHash::Sha256).toHex();
    if (actual != canonical_fig5::reference()) {
        error = QStringLiteral("Unrecognized Fig5 model SHA-256: ") + QString::fromLatin1(actual);
        return false;
    }
    if (!canonical_fig5::bindings()) {
        error = QStringLiteral("Unexpected live Fig5 data sources");
        return false;
    }
    return true;
}

} // namespace NMSDK::portal

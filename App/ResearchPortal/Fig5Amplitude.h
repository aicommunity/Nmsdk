#pragma once

#include "../../Rdk/Deploy/Include/rdk_cpp_initdll.h"
#include <QtGlobal>
#include <cmath>
#include <cstdint>
#include <optional>

namespace NMSDK::portal {

// Model owner thread, verified channel 0. Resolve the property on every
// access. A stimulus is not a persistent edit of the open project.
namespace fig5_detail {
inline std::optional<double> amplitude(std::optional<double> requested)
{
    const auto model = RDK::GetModelLock(0);
    if (!model || !model->IsInit()) return {};
    const auto node = model->GetComponentL("PGenerator", true);
    if (!node || !node->IsInit() || node->GetCompClassName() != "NPGenerator") return {};
    const auto property = node->FindProperty("Amplitude");
    auto* field = dynamic_cast<RDK::UVBaseDataProperty<double>*>(property.Get());
    if (!field || field->GetType() != ::ptPubParameter || field->IsConnected() ||
        field->UsesExternalDataSource()) return {};
    if (requested) {
        if (!std::isfinite(*requested) || *requested < 0. || *requested > 1.) return {};
        field->SetData(*requested);
    }
    return field->GetData();
}
} // namespace fig5_detail

inline std::optional<double> readFig5Amplitude()
{
    return fig5_detail::amplitude(std::nullopt);
}

inline bool writeFig5Amplitude(double value)
{
    return fig5_detail::amplitude(value) == value;
}

// A new worker has no earlier operations. A long-lived Designer can pass
// the failure sequences observed before reset. Never hold both locks.
inline bool fig5ClockAt(quint64 tick, std::uint64_t envErrors = 0, std::uint64_t modelErrors = 0)
{
    if (tick > 3200) return false;
    const auto valid = [tick](const auto& module, std::uint64_t errors) {
        return module && module->IsInit() && !module->HasOperationFailureSince(errors) &&
               module->GetTime().GetTime() == tick * 125 &&
               std::abs(module->GetTime().GetDoubleTime() - tick / 8000.) <= 1e-12;
    };
    if (!valid(RDK::GetEnvironmentLock(0), envErrors)) return false;
    const auto model = RDK::GetModelLock(0);
    return valid(model, modelErrors) && model->GetTimeStep() == 8000;
}

} // namespace NMSDK::portal

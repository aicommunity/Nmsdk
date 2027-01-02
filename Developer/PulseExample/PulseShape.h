#pragma once

#include <cmath>
#include <cstdint>

namespace NMSDK {
struct PulseShape {
    int start;
    int width;
    int period;
    double amplitude;

    const char* error() const {
        if (start < 0) return "StartTick must be non-negative";
        if (period <= 0) return "PeriodTicks must be positive";
        if (width <= 0 || width > period) return "WidthTicks must be in [1,PeriodTicks]";
        if (!std::isfinite(amplitude) || amplitude < 0. || amplitude > 1.)
            return "Amplitude must be finite and in [0,1]";
        return nullptr;
    }

    bool sample(std::uint64_t tick, double& output) const {
        output = 0.;
        if (error()) return false;
        const auto first = static_cast<std::uint64_t>(start);
        if (tick >= first && (tick - first) % static_cast<unsigned>(period) < static_cast<unsigned>(width))
            output = amplitude;
        return true;
    }
};
} // namespace NMSDK

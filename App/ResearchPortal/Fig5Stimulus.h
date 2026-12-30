#pragma once

#include <QString>
#include <cmath>

namespace NMSDK::portal {

// Fixed Fig5 only. Use integer sample indices, with the first sample at
// tick zero. The requested amplitude must come from the selected input,
// never from the trace or the publication used for comparison.
struct FixedFig5Stimulus {
    double amplitude;

    // The two Article2022 receivers use PulseAmplitude=1. A number may be
    // representable in project XML yet not be a valid input for this model.
    [[nodiscard]] bool valid(QString& error) const
    {
        if (std::isfinite(amplitude) && amplitude >= 0.0 && amplitude <= 1.0) return true;
        error = QStringLiteral("Fig5 PGenerator.Amplitude must be in [0, 1]");
        return false;
    }

    [[nodiscard]] bool check(quint64 tick, double observed, QString& error) const
    {
        if (!valid(error)) return false;
        if (tick >= 3200) {
            error = QStringLiteral("Invalid Fig5 tick");
            return false;
        }
        // At 8 kHz the 100 ms delay is 800 ticks, the 5 Hz period is
        // 1600 ticks and each 1 ms rectangular pulse lasts eight ticks.
        const bool active = tick >= 800 && (tick - 800) % 1600 < 8;
        const double expected = active ? amplitude : 0.0;
        if (observed == expected) return true;
        error = QStringLiteral("PGenerator.Output at tick %1: expected %2, observed %3")
                    .arg(tick).arg(expected, 0, 'g', 17).arg(observed, 0, 'g', 17);
        return false;
    }
};

// Only the five byte-checked original Fig5 inputs are currently accepted
// by the dispatcher. A Designer variant needs its own verified amplitude.
inline constexpr FixedFig5Stimulus publishedFig5{1.0};

} // namespace NMSDK::portal

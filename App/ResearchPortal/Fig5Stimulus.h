#pragma once

#include "ExperimentRecord.h"

#include <QString>
#include <cmath>
#include <optional>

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

// Default for the five original Fig5 inputs only. Designer variants carry their own amplitude.
inline constexpr FixedFig5Stimulus publishedFig5{1.0};

inline bool fig5AmplitudeControl(const Control& target)
{
    return target.object == "PGenerator" && target.parameter == "Amplitude" && target.unit == "1";
}

// Live delivery and offline verification must agree on the source, clock,
// initial condition and permitted target, even on runs with no edits.
inline bool validFig5Conditions(const ExperimentRecord& record, double amplitude, QString& error)
{
    error.clear();
    if (validateRecord(record) != RecordError::None || record.channels.size() != 1 || record.initial.seed) {
        error = QStringLiteral("Expected a single-channel Fig5 experiment without a random seed");
        return false;
    }
    const auto& channel = record.channels.front();
    const auto& in = record.initial;
    const bool standardInput = (in.experiment == "neuron:variant:Fig5" ||
                                in.experiment == "project:variant:Fig5Segments") &&
                               amplitude == publishedFig5.amplitude;
    const bool variant = in.experiment == "project:variant:Fig5" &&
                         in.source.value("amplitude").toDouble(-1) == amplitude;
    if ((!standardInput && !variant) || channel.frequencyHz != 8000 || channel.targetTicks != 3200 ||
        !FixedFig5Stimulus{amplitude}.valid(error)) {
        if (error.isEmpty()) error = QStringLiteral("Fig5 input or clock differs from the request");
        return false;
    }
    const auto& controls = channel.controls;
    if (record.run.mode == ExperimentMode::Fixed ? !controls.empty()
        : controls.size() != 1 || !fig5AmplitudeControl(controls.front())) {
        error = QStringLiteral("Only interactive Fig5 accepts PGenerator.Amplitude in unit 1");
        return false;
    }
    return true;
}

// NPulseGenerator samples Amplitude only on a rising edge. A change at
// completedTicks == N precedes sample N, including all changes at that boundary.
class Fig5PulseTrace {
public:
    [[nodiscard]] static std::optional<Fig5PulseTrace> from(
        double initial, const ExperimentRecord& record, QString& error)
    {
        if (!validFig5Conditions(record, initial, error)) return std::nullopt;
        Fig5PulseTrace trace(initial);
        if (record.result) trace.limit_ = record.result->channels.front().completedTicks;
        double previous = initial;
        for (const auto& e : record.changes) {
            if (e.previous != previous) {
                error = QStringLiteral("PGenerator.Amplitude at tick %1, order %2: expected previous %3, observed %4")
                            .arg(e.completedTicks).arg(e.order).arg(previous, 0, 'g', 17).arg(e.previous, 0, 'g', 17);
                return std::nullopt;
            }
            if (!FixedFig5Stimulus{e.accepted}.valid(error)) {
                error.prepend(QStringLiteral("At tick %1, order %2: ").arg(e.completedTicks).arg(e.order));
                return std::nullopt;
            }
            previous = e.accepted;
            if (e.completedTicks <= 800) trace.first_ = previous;
            if (e.completedTicks <= 2400) trace.second_ = previous;
        }
        return trace;
    }

    [[nodiscard]] bool check(quint64 tick, double observed, QString& error) const
    {
        error.clear();
        if (tick >= limit_) {
            error = QStringLiteral("PGenerator.Output at tick %1 is outside the completed run").arg(tick);
            return false;
        }
        return FixedFig5Stimulus{tick < 2400 ? first_ : second_}.check(tick, observed, error);
    }

private:
    explicit Fig5PulseTrace(double initial) : first_(initial), second_(initial) {}
    double first_, second_;
    quint64 limit_ = 3200;
};

} // namespace NMSDK::portal

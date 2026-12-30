#pragma once

#include "ExperimentRecord.h"

namespace NMSDK::portal {

struct Fig5Difference {
    std::optional<quint64> tick, order;
    QString signal, expected, observed;
    [[nodiscard]] QString message() const;
};

// The caller authenticates the archived files and accepted schedule, and
// checks the actual snapshot and engine digests. The replay request is fresh:
// its own run ID, replayOf pointing at the completed original, no changes/result.
[[nodiscard]] bool checkFig5ReplayInputs(const ExperimentRecord& original,
                                         const ExperimentRecord& replay,
                                         Fig5Difference& difference);

// Compare completed runs in model order: boundary changes before the nine
// little-endian binary64 values at each tick. The first difference wins.
[[nodiscard]] bool compareFig5Replay(const ExperimentRecord& original,
                                     const QByteArray& originalTrace,
                                     const ExperimentRecord& replay,
                                     const QByteArray& replayTrace,
                                     Fig5Difference& difference);

} // namespace NMSDK::portal

#pragma once

#include "Fig5Journal.h"
#include <QJsonArray>
#include <vector>

namespace NMSDK::portal {

// Submission order, including commands for future ticks. Encoding alone
// cannot validate the source or mode. Validate before persisting a schedule.
using Fig5Schedule = std::vector<Fig5Command>;
[[nodiscard]] QJsonArray encodeSchedule(const Fig5Schedule& schedule);
[[nodiscard]] bool decodeSchedule(const ExperimentRecord& initial, const QJsonArray& rows,
                                  Fig5Schedule& schedule, QString& error);

// Model owner thread, between steps. Repeating the entire list is a no-op.
[[nodiscard]] bool updateSchedule(Fig5Journal& journal, Fig5Schedule& accepted,
                                  const Fig5Schedule& incoming, QString& error);
[[nodiscard]] bool matchSchedule(const ExperimentRecord& record, const Fig5Schedule& accepted,
                                 QString& error);

// Unlike a live schedule, a replay plan is derived in application order
// from an authenticated original. On failure neither output is changed.
// The optional canonical schedule.json is [] for a fixed replay.
[[nodiscard]] bool replaySchedule(const ExperimentRecord& original, const ExperimentRecord& replay,
                                  Fig5Schedule& schedule, QString& error, QByteArray* canonical = nullptr);
// Verify the exact saved plan and the receipts of a terminal replay,
// including the confirmed prefix on cancellation or failure.
[[nodiscard]] bool matchReplaySchedule(const ExperimentRecord& original, const ExperimentRecord& record,
                                       const QByteArray& scheduleJson, QString& error);

} // namespace NMSDK::portal

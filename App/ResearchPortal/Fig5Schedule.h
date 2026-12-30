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

} // namespace NMSDK::portal

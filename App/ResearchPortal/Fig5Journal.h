#pragma once

#include "ExperimentRecord.h"
#include <cstddef>
#include <functional>
#include <map>

namespace NMSDK::portal {

struct Fig5Command {
    Id commandId, runId, channelId;
    Actor actor;
    Control target;
    quint64 tick;
    double value;
};

enum class Fig5Decision { Queued, Duplicate, Conflict, Late, Forbidden, Invalid, Full, Stopped };

enum class Fig5Delivery { Unknown, Pending, Applied, Unconfirmed, NotExecuted };

// Owned by the model thread. Submission schedules an action. Only a
// successful readback immediately before the step creates an AppliedChange.
class Fig5Journal {
public:
    using Read = std::function<std::optional<double>()>;
    using Write = std::function<bool(double)>;
    // The callback advances the model exactly once and verifies both clocks.
    using Step = std::function<bool()>;
    static constexpr std::size_t capacity = 128;

    [[nodiscard]] static std::optional<Fig5Journal> begin(
        const ExperimentRecord& initial, double initialAmplitude, QString& error);
    // Load only confirmed changes from the completed original. The replay
    // request itself is empty and never accepts additional commands.
    [[nodiscard]] static std::optional<Fig5Journal> beginReplay(
        const ExperimentRecord& original, const ExperimentRecord& replay,
        double initialAmplitude, QString& error);
    [[nodiscard]] Fig5Decision submit(const Fig5Command& command);
    [[nodiscard]] bool advance(quint64 completedTicks, const Read& read, const Write& write,
                               const Step& step, QString& error);
    void cancel();
    [[nodiscard]] Fig5Delivery delivery(Id commandId) const;
    [[nodiscard]] std::size_t commandCount() const { return received_.size(); }
    [[nodiscard]] const Fig5Command* submitted(std::size_t order) const;
    [[nodiscard]] Id unconfirmed() const { return unconfirmed_; }
    [[nodiscard]] quint64 completedTicks() const { return next_; }
    [[nodiscard]] bool closed() const { return failed_ || cancelled_ || next_ == record_.channels.front().targetTicks; }
    [[nodiscard]] const ExperimentRecord& record() const { return record_; }
    [[nodiscard]] const AppliedChange* receipt(Id commandId) const;
    [[nodiscard]] bool failed() const { return failed_; }

    Fig5Journal(const Fig5Journal&) = delete;
    Fig5Journal& operator=(const Fig5Journal&) = delete;
    Fig5Journal(Fig5Journal&&) = default;
    Fig5Journal& operator=(Fig5Journal&&) = default;

private:
    struct Entry {
        Fig5Command command;
        std::optional<std::size_t> applied;
    };
    explicit Fig5Journal(const ExperimentRecord& initial, double amplitude);
    [[nodiscard]] Fig5Decision enqueue(const Fig5Command& command);
    ExperimentRecord record_;
    double expected_;
    quint64 next_ = 0;
    Id unconfirmed_ = 0;
    bool busy_ = false, failed_ = false, cancelled_ = false;
    std::map<Id, Entry> commands_;
    std::vector<Id> received_;
    // Equivalent multimap keys retain submission order. A command ID is
    // an identity, not a way of ordering edits at the same model time.
    std::multimap<quint64, Id> pending_;
};

} // namespace NMSDK::portal

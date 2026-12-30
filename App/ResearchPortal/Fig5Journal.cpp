#include "Fig5Journal.h"
#include "Fig5Schedule.h"
#include "Fig5Stimulus.h"
#include <QScopedValueRollback>

namespace NMSDK::portal {
namespace {
bool sameCommand(const Fig5Command& a, const Fig5Command& b)
{
    return a.runId == b.runId && a.channelId == b.channelId && a.actor == b.actor &&
           a.tick == b.tick && a.value == b.value && fig5AmplitudeControl(b.target);
}
} // namespace

Fig5Journal::Fig5Journal(const ExperimentRecord& initial, double amplitude)
    : record_(initial), expected_(amplitude)
{
    record_.changes.reserve(capacity);
    received_.reserve(capacity);
}

std::optional<Fig5Journal> Fig5Journal::begin(
    const ExperimentRecord& initial, double initialAmplitude, QString& error)
{
    if (!validFig5Conditions(initial, initialAmplitude, error)) return std::nullopt;
    if (initial.result || !initial.changes.empty() || initial.run.replayOf) {
        error = QStringLiteral("Expected an unstarted Fig5 experiment");
        return std::nullopt;
    }
    return Fig5Journal(initial, initialAmplitude);
}

std::optional<Fig5Journal> Fig5Journal::beginReplay(
    const ExperimentRecord& original, const ExperimentRecord& replay,
    double initialAmplitude, QString& error)
{
    Fig5Schedule commands;
    if (!replaySchedule(original, replay, commands, error) ||
        !validFig5Conditions(replay, initialAmplitude, error)) return std::nullopt;
    std::optional<Fig5Journal> journal = Fig5Journal(replay, initialAmplitude);
    for (const auto& c : commands) {
        if (journal->enqueue(c) != Fig5Decision::Queued) {
            error = QStringLiteral("Cannot replay Fig5 command %1").arg(c.commandId);
            return std::nullopt;
        }
    }
    return journal;
}

Fig5Decision Fig5Journal::submit(const Fig5Command& c)
{
    if (record_.run.replayOf) return Fig5Decision::Forbidden;
    return enqueue(c);
}

Fig5Decision Fig5Journal::enqueue(const Fig5Command& c)
{
    using Decision = Fig5Decision;
    if (const auto it = commands_.find(c.commandId); it != commands_.end())
        return sameCommand(it->second.command, c) ? Decision::Duplicate : Decision::Conflict;
    if (busy_ || closed()) return Decision::Stopped;
    const bool actorAllowed = record_.run.replayOf ? c.actor == Actor::Replay
        : c.actor == Actor::Browser || c.actor == Actor::Window;
    if (record_.run.mode != ExperimentMode::Interactive || !actorAllowed || !fig5AmplitudeControl(c.target))
        return Decision::Forbidden;
    if (!c.commandId || c.runId != record_.run.runId || c.channelId != record_.channels.front().channelId ||
        c.tick >= record_.channels.front().targetTicks || !std::isfinite(c.value) || c.value < 0 || c.value > 1)
        return Decision::Invalid;
    if (c.tick < next_) return Decision::Late;
    if (commands_.size() == capacity) return Decision::Full;
    auto inserted = commands_.emplace(c.commandId, Entry{c, std::nullopt});
    try {
        pending_.emplace(c.tick, c.commandId);
    } catch (...) {
        commands_.erase(inserted.first);
        throw;
    }
    received_.push_back(c.commandId);
    return Decision::Queued;
}

const Fig5Command* Fig5Journal::submitted(std::size_t order) const
{
    return order < received_.size() ? &commands_.at(received_[order]).command : nullptr;
}

const AppliedChange* Fig5Journal::receipt(Id id) const
{
    const auto it = commands_.find(id);
    return it != commands_.end() && it->second.applied ? &record_.changes[*it->second.applied] : nullptr;
}

void Fig5Journal::cancel()
{
    // Cancel between steps only. A change during a callback makes the
    // outcome ambiguous and must never be reported as a clean cancellation.
    if (busy_) failed_ = true;
    else if (!closed()) cancelled_ = true;
}

Fig5Delivery Fig5Journal::delivery(Id id) const
{
    const auto it = commands_.find(id);
    if (it == commands_.end()) return Fig5Delivery::Unknown;
    if (it->second.applied) return Fig5Delivery::Applied;
    if (unconfirmed_ == id) return Fig5Delivery::Unconfirmed;
    return closed() ? Fig5Delivery::NotExecuted : Fig5Delivery::Pending;
}

bool Fig5Journal::advance(quint64 completed, const Read& read, const Write& write,
                          const Step& step, QString& error)
{
    // Do not advance the solver on failure. An ambiguous write must be
    // diagnosed by the owner, never retried automatically on a later tick.
    const auto stop = [&](const char* reason) {
        failed_ = true;
        error = QStringLiteral("PGenerator.Amplitude at tick %1: %2")
                    .arg(completed).arg(QString::fromLatin1(reason));
        return false;
    };
    error.clear();
    if (closed()) {
        error = QStringLiteral("Fig5 journal already closed");
        return false;
    }
    if (busy_ || completed != next_) return stop("repeated or missing boundary");
    QScopedValueRollback<bool> lock(busy_, true);
    try {
        auto actual = read();
        if (failed_ || !actual || *actual != expected_) return stop("unexpected value before step");
        quint64 order = 0;
        while (!pending_.empty() && pending_.begin()->first == completed) {
            auto& item = commands_.at(pending_.begin()->second);
            const auto& c = item.command;
            unconfirmed_ = c.commandId;
            if (!write(c.value) || failed_) return stop("write failed");
            actual = read();
            if (failed_ || !actual || *actual != c.value) return stop("readback differs from request");
            record_.changes.push_back({c.commandId, c.runId, c.channelId, c.actor, c.target, expected_, *actual,
                                       completed, order++, completed / 8000.0});
            item.applied = record_.changes.size() - 1;
            unconfirmed_ = 0;
            expected_ = *actual;
            pending_.erase(pending_.begin());
        }
        // A confirmed write is a real event even if the subsequent model
        // step fails. Count only successful model steps, never requests.
        if (!step() || failed_) return stop("model step not confirmed");
        ++next_;
        return true;
    } catch (...) {
        return stop("exception while applying the boundary");
    }
}
} // namespace NMSDK::portal

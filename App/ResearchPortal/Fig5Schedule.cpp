#include "Fig5Schedule.h"
#include "Fig5Compare.h"
#include "Fig5Stimulus.h"

#include <QJsonDocument>
#include <QJsonObject>
#include <algorithm>

namespace NMSDK::portal {
namespace {
bool fail(QString& error, const QString& reason)
{
    error = reason;
    return false;
}

double initialAmplitude(const ExperimentRecord& record)
{
    if (record.initial.experiment == "neuron:variant:Fig5") return publishedFig5.amplitude;
    return record.initial.source.value("amplitude").toDouble(-1.);
}

ExperimentRecord request(const ExperimentRecord& record)
{
    return {record.run, record.channels, {}, record.initial, {}};
}

// The schedule may have come directly from C++ instead of the JSON reader.
bool validate(const ExperimentRecord& initial, const Fig5Schedule& commands, QString& error)
{
    if (initial.run.mode != ExperimentMode::Interactive || commands.size() > Fig5Journal::capacity)
        return fail(error, "Expected a bounded interactive Fig5 schedule");
    auto trial = Fig5Journal::begin(initial, initialAmplitude(initial), error);
    if (!trial) return false;
    for (const auto& c : commands) {
        const auto decision = trial->submit(c);
        if (decision == Fig5Decision::Queued) continue;
        const auto reason = decision == Fig5Decision::Forbidden ? QStringLiteral("Forbidden Fig5 target or actor")
            : decision == Fig5Decision::Duplicate || decision == Fig5Decision::Conflict
                ? QStringLiteral("Repeated Fig5 command") : QStringLiteral("Invalid Fig5 command");
        return fail(error, QStringLiteral("%1 %2 at tick %3").arg(reason).arg(c.commandId).arg(c.tick));
    }
    return true;
}

// Compare the numeric value directly. Qt JSON equality can be fuzzy.
bool same(const Fig5Command& a, const Fig5Command& b)
{
    return a.commandId == b.commandId && a.runId == b.runId && a.channelId == b.channelId &&
           a.actor == b.actor && a.tick == b.tick && a.value == b.value &&
           a.target.object == b.target.object && a.target.parameter == b.target.parameter &&
           a.target.unit == b.target.unit;
}

bool decimal(const QJsonValue& value, quint64& number)
{
    const auto text = value.toString();
    bool ok = false;
    number = text.toULongLong(&ok);
    return ok && text == QString::number(number);
}

QJsonObject row(const Fig5Command& c, const QString& actor)
{
    const QJsonObject target{{"object", c.target.object}, {"parameter", c.target.parameter},
                             {"unit", c.target.unit}};
    return {{"commandId", QString::number(c.commandId)}, {"runId", QString::number(c.runId)},
            {"channelId", QString::number(c.channelId)}, {"actor", actor}, {"target", target},
            {"tick", QString::number(c.tick)}, {"value", c.value}};
}
} // namespace

QJsonArray encodeSchedule(const Fig5Schedule& schedule)
{
    QJsonArray rows;
    for (const auto& c : schedule) {
        if (c.actor != Actor::Browser && c.actor != Actor::Window) return {QJsonValue::Null};
        rows.append(row(c, c.actor == Actor::Window ? "window" : "browser"));
    }
    return rows;
}

bool decodeSchedule(const ExperimentRecord& initial, const QJsonArray& rows,
                    Fig5Schedule& schedule, QString& error)
{
    if (rows.size() > int(Fig5Journal::capacity)) return fail(error, "Too many Fig5 commands");
    Fig5Schedule parsed;
    parsed.reserve(rows.size());
    for (const auto& value : rows) {
        const auto row = value.toObject();
        const auto actor = row.value("actor").toString();
        const auto target = row.value("target").toObject();
        Fig5Command c{};
        if (row.size() != 7 || target.size() != 3 || (actor != "window" && actor != "browser") ||
            !decimal(row.value("commandId"), c.commandId) || !decimal(row.value("runId"), c.runId) ||
            !decimal(row.value("channelId"), c.channelId) || !decimal(row.value("tick"), c.tick) ||
            !row.value("value").isDouble()) return fail(error, "Malformed Fig5 command");
        c.actor = actor == "window" ? Actor::Window : Actor::Browser;
        c.target = {target.value("object").toString(), target.value("parameter").toString(),
                    target.value("unit").toString()};
        c.value = row.value("value").toDouble();
        parsed.push_back(c);
    }
    if (!validate(initial, parsed, error)) return false;
    schedule.swap(parsed);
    return true;
}

bool updateSchedule(Fig5Journal& journal, Fig5Schedule& accepted,
                    const Fig5Schedule& incoming, QString& error)
{
    if (journal.record().run.replayOf) return fail(error, "Fig5 replay schedule is read-only");
    if (journal.closed()) return fail(error, "Fig5 journal already closed");
    const auto count = journal.commandCount();
    if (accepted.size() != count || incoming.size() < count)
        return fail(error, "Incomplete Fig5 schedule");
    for (std::size_t i = 0; i < count; ++i) {
        const auto* original = journal.submitted(i);
        if (!original || !same(*original, accepted[i]) || !same(*original, incoming[i]))
            return fail(error, "Changed Fig5 command or submission order");
    }
    if (!validate(request(journal.record()), incoming, error)) return false;
    if (count == incoming.size()) return true;
    for (auto i = count; i < incoming.size(); ++i)
        if (incoming[i].tick < journal.completedTicks()) return fail(error, "Late Fig5 command");

    // Validate the entire tail before reserving even the first new ID.
    auto next = incoming;
    for (auto i = count; i < next.size(); ++i)
        if (journal.submit(next[i]) != Fig5Decision::Queued)
            return fail(error, "Cannot extend Fig5 schedule during a step");
    accepted.swap(next);
    return true;
}

bool replaySchedule(const ExperimentRecord& original, const ExperimentRecord& replay,
                    Fig5Schedule& schedule, QString& error, QByteArray* canonical)
{
    if (original.run.replayOf || original.changes.size() > Fig5Journal::capacity)
        return fail(error, "Expected a bounded original Fig5 experiment");
    Fig5Difference difference;
    if (!checkFig5ReplayInputs(original, replay, difference)) return fail(error, difference.message());

    Fig5Schedule plan;
    plan.reserve(original.changes.size());
    QJsonArray rows;
    for (const auto& event : original.changes) {
        // The general record format tolerates clock rounding. The Fig5
        // journal and its schedule must agree at the exact model boundary.
        if (event.modelTimeSeconds != event.completedTicks / original.channels.front().frequencyHz)
            return fail(error, QStringLiteral("Inexact Fig5 time at tick %1").arg(event.completedTicks));
        plan.push_back({event.commandId, replay.run.runId, event.channelId, Actor::Replay,
                        event.target, event.completedTicks, event.accepted});
        if (canonical) rows.append(row(plan.back(), QStringLiteral("replay")));
    }
    if (canonical) *canonical = QJsonDocument(rows).toJson(QJsonDocument::Compact);
    schedule.swap(plan);
    error.clear();
    return true;
}

namespace {
bool matchEvents(const ExperimentRecord& record, const Fig5Schedule& ordered, QString& error)
{
    if (record.changes.size() > ordered.size() || validateRecord(record) != RecordError::None)
        return fail(error, "Invalid Fig5 event record");
    const auto ticks = record.result ? record.result->channels.front().completedTicks
                                     : record.channels.front().targetTicks;
    const bool failed = record.result && record.result->outcome == Outcome::Failed;
    double previous = initialAmplitude(record);
    quint64 order = 0;
    for (std::size_t i = 0; i < ordered.size(); ++i) {
        const auto& c = ordered[i];
        if (i == record.changes.size()) {
            if (c.tick < ticks) {
                if (record.run.replayOf)
                    return fail(error, QStringLiteral("PGenerator.Amplitude at tick %1, commandId=%2: missing")
                                       .arg(c.tick).arg(c.commandId));
                return fail(error, "Missing applied Fig5 command");
            }
            break;
        }
        // A failed step may have performed a prefix of writes at its own
        // boundary. A clean cancellation cannot have started that boundary.
        if (c.tick > ticks || (c.tick == ticks && !failed))
            return fail(error, "Fig5 change after the confirmed steps");
        if (i && ordered[i-1].tick == c.tick) ++order;
        else order = 0;
        const auto& e = record.changes[i];
        const Fig5Command actual{e.commandId, e.runId, e.channelId, e.actor, e.target, e.completedTicks, e.accepted};
        if (!same(c, actual) || e.order != order || e.previous != previous ||
            e.modelTimeSeconds != c.tick / record.channels.front().frequencyHz) {
            if (record.run.replayOf)
                return fail(error, QStringLiteral("PGenerator.Amplitude at tick %1, commandId=%2: mismatch")
                                   .arg(c.tick).arg(c.commandId));
            return fail(error, QStringLiteral("Mismatched Fig5 command %1 at tick %2").arg(c.commandId).arg(c.tick));
        }
        previous = c.value;
    }
    return true;
}
} // namespace

bool matchSchedule(const ExperimentRecord& record, const Fig5Schedule& accepted, QString& error)
{
    if (!validate(request(record), accepted, error)) return false;
    auto ordered = accepted;
    std::stable_sort(ordered.begin(), ordered.end(), [](const auto& a, const auto& b) { return a.tick < b.tick; });
    return matchEvents(record, ordered, error);
}

bool matchReplaySchedule(const ExperimentRecord& original, const ExperimentRecord& record,
                         const QByteArray& scheduleJson, QString& error)
{
    if (!record.result) return fail(error, "Missing Fig5 replay outcome");
    Fig5Schedule plan;
    QByteArray canonical;
    if (!replaySchedule(original, request(record), plan, error, &canonical)) return false;
    if (scheduleJson != canonical) return fail(error, "Fig5 replay schedule differs from the original");
    if (!matchEvents(record, plan, error)) return false;
    if (record.result->outcome == Outcome::Cancelled &&
        record.result->channels.front().completedTicks == record.channels.front().targetTicks)
        return fail(error, "Cannot cancel an already completed Fig5 replay");
    return true;
}

} // namespace NMSDK::portal

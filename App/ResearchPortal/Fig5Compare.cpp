#include "Fig5Compare.h"
#include "DesignerSource.h"
#include "Fig5Stimulus.h"

#include <QtEndian>
#include <cmath>
#include <cstring>

namespace NMSDK::portal {

QString Fig5Difference::message() const
{
    if (signal.isEmpty()) return {};
    QString text = signal;
    if (tick) text += QStringLiteral(" at tick %1").arg(*tick);
    if (order) text += QStringLiteral(", order %1").arg(*order);
    return text + QStringLiteral(": expected %1, observed %2").arg(expected, observed);
}

namespace {
constexpr int ticks = 3200, columns = 9, width = 8;
constexpr const char* names[columns] = {"t0", "t1", "CSNM.Output[0]", "CSNM.Output[1]",
    "CSNM.Output[2]", "IaF.Output[0]", "IaF.Output[1]", "IaF.Output[2]", "PGenerator.Output"};

bool reject(Fig5Difference& d, const QString& field, const QString& expected, const QString& observed,
            std::optional<quint64> tick = {}, std::optional<quint64> order = {})
{
    d = {tick, order, field, expected, observed};
    return false;
}

QString number(double value)
{
    if (value == 0. && std::signbit(value)) return QStringLiteral("-0");
    return QString::number(value, 'g', 17);
}

double amplitude(const ExperimentRecord& record)
{
    return record.initial.source.isEmpty() ? publishedFig5.amplitude
                                           : record.initial.source.value("amplitude").toDouble(-1.);
}

bool inputs(const ExperimentRecord& original, const ExperimentRecord& request,
            Fig5Difference& d, std::optional<Fig5PulseTrace>& pulse)
{
    d = {};
    if (original.run.replayOf)
        return reject(d, "original.replayOf", "primary run", "replay");
    if (!original.result || original.result->outcome != Outcome::Completed)
        return reject(d, "original.result", "completed", "absent or incomplete");
    QString error;
    pulse = Fig5PulseTrace::from(amplitude(original), original, error);
    if (!pulse) return reject(d, "original", "valid Fig5 experiment", error);
    if (request.result || !request.changes.empty())
        return reject(d, "replay", "unstarted request", "changes or result present");
    const auto& a = original.run;
    const auto& b = request.run;
    if (b.replayOf != a.runId)
        return reject(d, "run.replayOf", QString::number(a.runId),
                      b.replayOf ? QString::number(*b.replayOf) : QStringLiteral("missing"));
    if (!b.runId || b.runId == a.runId)
        return reject(d, "run.runId", "new run ID", QString::number(b.runId));
    if (a.project.projectId != b.project.projectId)
        return reject(d, "projectId", QString::number(a.project.projectId), QString::number(b.project.projectId));
    if (a.project.revision != b.project.revision)
        return reject(d, "revision", QString::number(a.project.revision), QString::number(b.project.revision));
    if (a.execution != b.execution)
        return reject(d, "execution", a.execution == Execution::Application ? "application" : "background",
                      b.execution == Execution::Application ? "application" : "background");
    if (a.mode != b.mode)
        return reject(d, "mode", a.mode == ExperimentMode::Fixed ? "fixed" : "interactive", "different mode");

    // Machine, process, owner and initiating UI may change. The archived
    // project (including unsaved edits), computation and bindings must not.
    const auto& x = original.initial;
    const auto& y = request.initial;
    if (x.experiment != y.experiment) return reject(d, "experiment", x.experiment, y.experiment);
    if (x.publication != y.publication) return reject(d, "publication", x.publication, y.publication);
    if (x.lesson != y.lesson) return reject(d, "lesson", x.lesson, y.lesson);
    if (x.skill != y.skill) return reject(d, "skill", x.skill, y.skill);
    if (x.snapshotSha256 != y.snapshotSha256) return reject(d, "snapshotSha256", x.snapshotSha256, y.snapshotSha256);
    if (x.engineSha256 != y.engineSha256) return reject(d, "engineSha256", x.engineSha256, y.engineSha256);
    if (y.seed) return reject(d, "seed", "absent", QString::number(*y.seed));
    if (amplitude(original) != amplitude(request))
        return reject(d, "source.amplitude", number(amplitude(original)), number(amplitude(request)));
    if (!designer::sameSource(x.source, y.source))
        return reject(d, "source", "archived Designer source", "different source");
    if (request.channels.size() != 1)
        return reject(d, "channels", "one Fig5 channel", "absent or ambiguous");
    const auto& channel = request.channels.front();
    const auto id = original.channels.front().channelId;
    if (channel.channelId != id)
        return reject(d, "channelId", QString::number(id), QString::number(channel.channelId));
    if (channel.frequencyHz != 8000.) return reject(d, "frequencyHz", "8000", number(channel.frequencyHz));
    if (channel.targetTicks != ticks) return reject(d, "targetTicks", "3200", QString::number(channel.targetTicks));
    // For the same mode there is exactly one allowed set of controls.
    if (!validFig5Conditions(request, amplitude(request), error))
        return reject(d, "replay", "valid Fig5 request", error);
    return true;
}

bool change(const AppliedChange& a, const AppliedChange& b, Id replayId, Fig5Difference& d)
{
    const auto mismatch = [&](const QString& field, const QString& expected, const QString& observed) {
        return reject(d, "PGenerator.Amplitude", field + "=" + expected, field + "=" + observed,
                      a.completedTicks, a.order);
    };
    if (a.order != b.order) return mismatch("order", QString::number(a.order), QString::number(b.order));
    if (a.commandId != b.commandId)
        return mismatch("commandId", QString::number(a.commandId), QString::number(b.commandId));
    if (b.runId != replayId) return mismatch("runId", QString::number(replayId), QString::number(b.runId));
    if (a.channelId != b.channelId)
        return mismatch("channelId", QString::number(a.channelId), QString::number(b.channelId));
    if (b.actor != Actor::Replay) return mismatch("actor", "replay", "not replay");
    if (a.target.object != b.target.object) return mismatch("object", a.target.object, b.target.object);
    if (a.target.parameter != b.target.parameter) return mismatch("parameter", a.target.parameter, b.target.parameter);
    if (a.target.unit != b.target.unit) return mismatch("unit", a.target.unit, b.target.unit);
    if (a.previous != b.previous) return mismatch("previous", number(a.previous), number(b.previous));
    if (a.accepted != b.accepted) return mismatch("accepted", number(a.accepted), number(b.accepted));
    if (a.modelTimeSeconds != b.modelTimeSeconds)
        return mismatch("modelTimeSeconds", number(a.modelTimeSeconds), number(b.modelTimeSeconds));
    return true;
}

double value(quint64 bits)
{
    double decoded;
    static_assert(sizeof(decoded) == width);
    std::memcpy(&decoded, &bits, width);
    return decoded;
}
} // namespace

bool checkFig5ReplayInputs(const ExperimentRecord& original, const ExperimentRecord& replay,
                           Fig5Difference& difference)
{
    std::optional<Fig5PulseTrace> pulse;
    return inputs(original, replay, difference, pulse);
}

bool compareFig5Replay(const ExperimentRecord& original, const QByteArray& originalTrace,
                       const ExperimentRecord& replay, const QByteArray& replayTrace, Fig5Difference& d)
{
    std::optional<Fig5PulseTrace> pulse;
    const ExperimentRecord request{replay.run, replay.channels, {}, replay.initial, {}};
    if (!inputs(original, request, d, pulse)) return false;
    if (!replay.result || replay.result->outcome != Outcome::Completed)
        return reject(d, "replay.result", "completed", "absent or incomplete");

    // Do not validate the entire replay journal up front: a malformed late
    // event must not hide an earlier sample mismatch or lose its tick.
    std::size_t n = 0;
    QString error;
    for (int tick = 0; tick < ticks; ++tick) {
        for (;;) {
            const auto* a = n < original.changes.size() ? &original.changes[n] : nullptr;
            const auto* b = n < replay.changes.size() ? &replay.changes[n] : nullptr;
            const bool due = a && a->completedTicks == quint64(tick);
            if (b && b->completedTicks < quint64(tick))
                return reject(d, "PGenerator.Amplitude", "ordered journal", "out of order", b->completedTicks, b->order);
            if (!due && (!b || b->completedTicks != quint64(tick))) break;
            if (!due)
                return reject(d, "PGenerator.Amplitude", "no change", "commandId=" + QString::number(b->commandId),
                              tick, b->order);
            if (!b || b->completedTicks != quint64(tick))
                return reject(d, "PGenerator.Amplitude", "commandId=" + QString::number(a->commandId),
                              "missing", tick, a->order);
            if (!change(*a, *b, replay.run.runId, d)) return false;
            ++n;
        }
        for (int col = 0; col < columns; ++col) {
            const int pos = (tick * columns + col) * width;
            if (originalTrace.size() < pos + width || replayTrace.size() < pos + width)
                return reject(d, names[col], "complete binary64 value",
                              originalTrace.size() < pos + width ? "short original" : "short replay", tick);
            const auto a = qFromLittleEndian<quint64>(originalTrace.constData() + pos);
            const auto b = qFromLittleEndian<quint64>(replayTrace.constData() + pos);
            const double sample = value(a);
            if (!std::isfinite(sample)) return reject(d, names[col], "finite original", number(sample), tick);
            if (a != b) return reject(d, names[col], number(sample), number(value(b)), tick);
            if (col < 2 && std::abs(sample - (tick + col) / 8000.) > 1e-12)
                return reject(d, names[col], number((tick + col) / 8000.), number(sample), tick);
            if (col == 8 && !pulse->check(tick, sample, error))
                return reject(d, names[col], "pulse from the journal", error, tick);
        }
    }
    if (n != replay.changes.size())
        return reject(d, "PGenerator.Amplitude", "end of journal", "extra change",
                      replay.changes[n].completedTicks, replay.changes[n].order);
    if (originalTrace.size() != ticks * columns * width || replayTrace.size() != ticks * columns * width)
        return reject(d, names[0], "end of trace", "extra data", ticks);
    if (validateRecord(replay) != RecordError::None)
        return reject(d, "replay.result", "valid completed record", "invalid record");
    return true;
}

} // namespace NMSDK::portal

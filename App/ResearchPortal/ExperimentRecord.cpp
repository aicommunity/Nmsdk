#include "ExperimentRecord.h"
#include "DesignerSource.h"
#include "Fig5Segments.h"

#include <QJsonArray>
#include <QJsonDocument>
#include <QJsonObject>
#include <QRegularExpression>
#include <algorithm>
#include <cmath>
#include <map>
#include <set>
#include <utility>

namespace NMSDK::portal {
namespace {
using Error = RecordError;
const QString format = QStringLiteral("NeuroModeler.Experiment/1");

QString name(Interface origin)
{
    switch (origin) {
    case Interface::Browser: return QStringLiteral("browser");
    case Interface::Window: return QStringLiteral("window");
    }
    return {};
}

QString name(Execution location)
{
    switch (location) {
    case Execution::Application: return QStringLiteral("application");
    case Execution::Background: return QStringLiteral("background");
    }
    return {};
}

QString name(ExperimentMode mode)
{
    switch (mode) {
    case ExperimentMode::Fixed: return QStringLiteral("fixed");
    case ExperimentMode::Interactive: return QStringLiteral("interactive");
    }
    return {};
}

QString name(Actor actor)
{
    switch (actor) {
    case Actor::Window: return QStringLiteral("window");
    case Actor::Browser: return QStringLiteral("browser");
    case Actor::Replay: return QStringLiteral("replay");
    }
    return {};
}

QString name(Outcome outcome)
{
    switch (outcome) {
    case Outcome::Completed: return QStringLiteral("completed");
    case Outcome::Cancelled: return QStringLiteral("cancelled");
    case Outcome::Failed: return QStringLiteral("failed");
    }
    return {};
}

bool validDigest(const QString& digest)
{
    static const QRegularExpression pattern(QStringLiteral("\\A[0-9a-f]{64}\\z"));
    return pattern.match(digest).hasMatch();
}

bool validReferences(const InitialConditions& in)
{
    static const QRegularExpression experiment(QStringLiteral("\\A(neuron|structural|project):variant:[A-Za-z0-9_.-]+\\z"));
    static const QRegularExpression paper(QStringLiteral("\\A(neuron|structural):publication:[A-Za-z0-9_.-]+\\z"));
    static const QRegularExpression lesson(QStringLiteral("\\Alesson:[A-Za-z0-9_.-]+\\z"));
    static const QRegularExpression skill(QStringLiteral("\\Askill:[A-Za-z0-9_.-]+\\z"));
    return experiment.match(in.experiment).hasMatch() &&
           (in.publication.isEmpty() || paper.match(in.publication).hasMatch()) &&
           (in.lesson.isEmpty() || lesson.match(in.lesson).hasMatch()) &&
           (in.skill.isEmpty() || (!in.lesson.isEmpty() && skill.match(in.skill).hasMatch()));
}

QJsonObject encodeControl(const Control& c)
{
    return {{"object", c.object}, {"parameter", c.parameter}, {"unit", c.unit}};
}

// Helpers throw only an error category. The public reader commits after all checks.
void require(const QJsonValue& value)
{
    if (value.isNull() || value.isUndefined())
        throw Error::Incomplete;
}

QJsonObject object(const QJsonValue& value)
{
    require(value);
    if (!value.isObject()) throw Error::Invalid;
    return value.toObject();
}

QJsonArray array(const QJsonValue& value)
{
    require(value);
    if (!value.isArray()) throw Error::Invalid;
    return value.toArray();
}

QString text(const QJsonValue& value)
{
    require(value);
    if (!value.isString()) throw Error::Invalid;
    return value.toString();
}

quint64 integer(const QJsonValue& value)
{
    const QString digits = text(value);
    bool ok = false;
    const auto n = digits.toULongLong(&ok, 10);
    if (!ok || digits != QString::number(n)) throw Error::Invalid;
    return n;
}

double number(const QJsonValue& value)
{
    require(value);
    if (!value.isDouble()) throw Error::Invalid;
    return value.toDouble();
}

template<typename T>
T choice(const QJsonValue& value, std::initializer_list<T> choices)
{
    const auto token = text(value);
    for (auto option : choices)
        if (token == name(option)) return option;
    throw Error::Invalid;
}

Control decodeControl(const QJsonValue& value)
{
    const auto c = object(value);
    return {text(c["object"]), text(c["parameter"]), text(c["unit"])};
}

using Key = std::pair<QString, QString>;
struct ChannelState {
    std::map<Key, QString> units;
    const ControlledChannel* source = nullptr;
    const AppliedChange* last = nullptr;
    std::map<Key, double> accepted;
};
} // namespace

RecordError validateRecord(const ExperimentRecord& record)
{
    const Run& run = record.run;
    if (!run.runId || !run.ownerId || !run.project.projectId ||
        !run.instance.machineId || !run.instance.instanceId ||
        name(run.execution).isEmpty() || name(run.initiatedBy).isEmpty() ||
        name(run.mode).isEmpty() ||
        (run.replayOf && (!*run.replayOf || *run.replayOf == run.runId)))
        return Error::Invalid;
    const auto& in = record.initial;
    if (record.channels.empty() || in.snapshotSha256.isEmpty() || in.engineSha256.isEmpty() ||
        in.experiment.isEmpty()) return Error::Incomplete;
    if (!validDigest(in.snapshotSha256) || !validDigest(in.engineSha256) || !validReferences(in))
        return Error::Invalid;

    if (in.experiment == "project:variant:Fig5") {
        if (!designer::validSource(in.source) || !in.publication.isEmpty() ||
            run.project.projectId != designer::sourceId(in.source,"project") ||
            run.project.revision != designer::sourceId(in.source,"revision") ||
            record.channels.size() != 1 ||
            record.channels.front().channelId != designer::sourceId(in.source,"channel"))
            return Error::Invalid;
    } else if (in.experiment == "project:variant:Fig5Segments") {
        if (!validFig5Segments(record)) return Error::Invalid;
    } else if (!in.source.isEmpty()) return Error::Invalid;

    std::map<Id, ChannelState> channels;
    for (const auto& channel : record.channels) {
        if (!channel.channelId || !channel.targetTicks || !std::isfinite(channel.frequencyHz) ||
            channel.frequencyHz <= 0 || !std::isfinite(channel.targetTicks / channel.frequencyHz))
            return Error::Invalid;
        auto [it, inserted] = channels.try_emplace(channel.channelId);
        if (!inserted) return Error::Duplicate;
        it->second.source = &channel;
        for (const Control& c : channel.controls) {
            if (c.object.trimmed().isEmpty() || c.parameter.trimmed().isEmpty() || c.unit.trimmed().isEmpty())
                return Error::Invalid;
            if (!it->second.units.emplace(Key{c.object, c.parameter}, c.unit).second)
                return Error::Duplicate;
        }
    }

    std::set<Id> commands;
    for (const auto& e : record.changes) {
        if (!e.commandId || name(e.actor).isEmpty() || !std::isfinite(e.previous) ||
            !std::isfinite(e.accepted) || !std::isfinite(e.modelTimeSeconds) || e.modelTimeSeconds < 0)
            return Error::Invalid;
        if (!commands.insert(e.commandId).second) return Error::Duplicate;
        if (run.replayOf ? e.actor != Actor::Replay
                         : e.actor == Actor::Replay || run.mode != ExperimentMode::Interactive)
            return Error::ForbiddenChange;
        const auto channel = channels.find(e.channelId);
        if (e.runId != run.runId || channel == channels.end()) return Error::WrongTarget;
        auto& state = channel->second;
        const Key key{e.target.object, e.target.parameter};
        const auto control = state.units.find(key);
        if (control == state.units.end()) return Error::ForbiddenChange;
        if (control->second != e.target.unit) return Error::WrongUnit;

        // Time is elapsed simulation time, never the request arrival time on a wall clock.
        const auto& source = *state.source;
        const double expected = e.completedTicks / source.frequencyHz;
        const double tolerance = (std::min)(0.25 / source.frequencyHz,
                                             1e-10 * (std::max)(1.0, expected));
        if (e.completedTicks >= source.targetTicks || std::abs(e.modelTimeSeconds - expected) > tolerance)
            return Error::InvalidOrder;

        const auto* last = state.last;
        if (last && last->completedTicks == e.completedTicks) {
            if (e.order <= last->order || e.order - last->order != 1 ||
                e.modelTimeSeconds != last->modelTimeSeconds)
                return Error::InvalidOrder;
            const auto prior = state.accepted.find(key);
            if (prior != state.accepted.end() && prior->second != e.previous)
                return Error::InvalidOrder;
        } else {
            if (e.order != 0 || (last && (e.completedTicks < last->completedTicks ||
                                         e.modelTimeSeconds <= last->modelTimeSeconds)))
                return Error::InvalidOrder;
            state.accepted.clear();
        }
        state.accepted[key] = e.accepted;
        state.last = &e;
    }
    if (record.result) {
        const auto& end = *record.result;
        if (end.runId != run.runId) return Error::WrongTarget;
        if (name(end.outcome).isEmpty()) return Error::Invalid;
        if (end.channels.size() != channels.size() ||
            (end.outcome == Outcome::Completed && end.artifactSha256.isEmpty()) ||
            (end.outcome == Outcome::Failed && end.diagnostic.trimmed().isEmpty()))
            return Error::Incomplete;
        if (!end.artifactSha256.isEmpty() && !validDigest(end.artifactSha256)) return Error::Invalid;
        std::set<Id> seen;
        for (const auto& summary : end.channels) {
            if (!seen.insert(summary.channelId).second) return Error::Duplicate;
            auto channel = channels.find(summary.channelId);
            if (channel == channels.end()) return Error::WrongTarget;
            const auto& state = channel->second;
            if (summary.completedTicks > state.source->targetTicks ||
                (state.last && summary.completedTicks < state.last->completedTicks))
                return Error::InvalidOrder;
            if (end.outcome == Outcome::Completed && summary.completedTicks != state.source->targetTicks)
                return Error::Incomplete;
        }
    }
    return Error::None;
}

RecordError writeRecord(const ExperimentRecord& record, QByteArray& json)
{
    if (auto error = validateRecord(record); error != Error::None) return error;
    const auto& r = record.run;
    QJsonObject run{{"runId", QString::number(r.runId)}, {"ownerId", QString::number(r.ownerId)},
                    {"projectId", QString::number(r.project.projectId)}, {"revision", QString::number(r.project.revision)},
                    {"machineId", QString::number(r.instance.machineId)}, {"instanceId", QString::number(r.instance.instanceId)},
                    {"initiatedBy", name(r.initiatedBy)}, {"execution", name(r.execution)}, {"mode", name(r.mode)}};
    if (r.replayOf) run["replayOf"] = QString::number(*r.replayOf);

    const auto& in = record.initial;
    QJsonObject initial{{"experiment", in.experiment}, {"snapshotSha256", in.snapshotSha256},
                        {"engineSha256", in.engineSha256}};
    if (!in.publication.isEmpty()) initial["publication"] = in.publication;
    if (!in.lesson.isEmpty()) initial["lesson"] = in.lesson;
    if (!in.skill.isEmpty()) initial["skill"] = in.skill;
    if (!in.source.isEmpty()) initial["source"] = in.source;
    if (in.seed) initial["seed"] = QString::number(*in.seed);
    QJsonArray channels, changes;
    for (const auto& c : record.channels) {
        QJsonArray controls;
        for (const auto& target : c.controls) controls.append(encodeControl(target));
        channels.append(QJsonObject{{"channelId", QString::number(c.channelId)},
                                    {"targetTicks", QString::number(c.targetTicks)},
                                    {"frequencyHz", c.frequencyHz}, {"controls", controls}});
    }
    for (const auto& e : record.changes)
        changes.append(QJsonObject{{"commandId", QString::number(e.commandId)},
                                   {"runId", QString::number(e.runId)},
                                   {"channelId", QString::number(e.channelId)}, {"actor", name(e.actor)},
                                   {"target", encodeControl(e.target)}, {"previous", e.previous},
                                   {"accepted", e.accepted}, {"completedTicks", QString::number(e.completedTicks)},
                                   {"order", QString::number(e.order)}, {"modelTimeSeconds", e.modelTimeSeconds}});

    QJsonObject root{{"format", format}, {"run", run}, {"channels", channels}, {"initial", initial},
                     {"changeCount", QString::number(changes.size())}, {"changes", changes}};
    if (record.result) {
        const auto& end = *record.result;
        QJsonArray totals;
        for (const auto& c : end.channels)
            totals.append(QJsonObject{{"channelId", QString::number(c.channelId)},
                                      {"completedTicks", QString::number(c.completedTicks)}});
        QJsonObject result{{"runId", QString::number(end.runId)}, {"outcome", name(end.outcome)},
                           {"channels", totals}};
        if (!end.artifactSha256.isEmpty()) result["artifactSha256"] = end.artifactSha256;
        if (!end.diagnostic.isEmpty()) result["diagnostic"] = end.diagnostic;
        root["result"] = result;
    }
    json = QJsonDocument(root).toJson(QJsonDocument::Compact);
    return Error::None;
}

RecordError readRecord(const QByteArray& json, ExperimentRecord& record)
{
    const auto document = QJsonDocument::fromJson(json);
    if (!document.isObject()) return Error::Invalid;
    const auto root = document.object();
    try {
        if (text(root["format"]) != format) return Error::UnknownVersion;
        const auto run = object(root["run"]);
        ExperimentRecord out;
        auto& r = out.run;
        r.runId = integer(run["runId"]);
        r.ownerId = integer(run["ownerId"]);
        r.project = {integer(run["projectId"]), integer(run["revision"])};
        r.instance = {integer(run["machineId"]), integer(run["instanceId"])};
        r.initiatedBy = choice(run["initiatedBy"], {Interface::Browser, Interface::Window});
        r.execution = choice(run["execution"], {Execution::Application, Execution::Background});
        r.mode = choice(run["mode"], {ExperimentMode::Fixed, ExperimentMode::Interactive});
        if (run.contains("replayOf")) r.replayOf = integer(run["replayOf"]);

        const auto initial = object(root["initial"]);
        auto& in = out.initial;
        in.experiment = text(initial["experiment"]);
        in.snapshotSha256 = text(initial["snapshotSha256"]);
        in.engineSha256 = text(initial["engineSha256"]);
        if (initial.contains("source")) {
            in.source = object(initial["source"]);
            if (in.source.isEmpty()) return Error::Invalid;
        }
        if (initial.contains("publication")) in.publication = text(initial["publication"]);
        if (initial.contains("lesson")) in.lesson = text(initial["lesson"]);
        if (initial.contains("skill")) in.skill = text(initial["skill"]);
        if (initial.contains("seed")) in.seed = integer(initial["seed"]);

        for (const auto& value : array(root["channels"])) {
            const auto channel = object(value);
            ControlledChannel c{integer(channel["channelId"]), number(channel["frequencyHz"]), {}};
            c.targetTicks = integer(channel["targetTicks"]);
            for (const auto& control : array(channel["controls"]))
                c.controls.push_back(decodeControl(control));
            out.channels.push_back(std::move(c));
        }

        const auto changes = array(root["changes"]);
        if (integer(root["changeCount"]) != static_cast<quint64>(changes.size())) return Error::Incomplete;
        for (const auto& value : changes) {
            const auto e = object(value);
            out.changes.push_back({integer(e["commandId"]), integer(e["runId"]), integer(e["channelId"]),
                                   choice(e["actor"], {Actor::Browser, Actor::Window, Actor::Replay}),
                                   decodeControl(e["target"]), number(e["previous"]), number(e["accepted"]),
                                   integer(e["completedTicks"]), integer(e["order"]), number(e["modelTimeSeconds"])});
        }
        if (root.contains("result")) {
            const auto result = object(root["result"]);
            RunResult end;
            end.runId = integer(result["runId"]);
            end.outcome = choice(result["outcome"], {Outcome::Completed, Outcome::Cancelled, Outcome::Failed});
            for (const auto& value : array(result["channels"])) {
                const auto c = object(value);
                end.channels.push_back({integer(c["channelId"]), integer(c["completedTicks"])});
            }
            if (result.contains("artifactSha256")) end.artifactSha256 = text(result["artifactSha256"]);
            if (result.contains("diagnostic")) end.diagnostic = text(result["diagnostic"]);
            out.result = std::move(end);
        }
        if (auto error = validateRecord(out); error != Error::None) return error;
        record = std::move(out);
        return Error::None;
    } catch (RecordError error) {
        return error;
    }
}

} // namespace NMSDK::portal

#include "Fig5Schedule.h"
#include "DesignerSource.h"

#include <QJsonDocument>
#include <QUuid>
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <limits>
#include <utility>

using namespace NMSDK::portal;

namespace {
#define CHECK(expr) do { if (!(expr)) { std::fprintf(stderr, "%s:%d: %s\n", __FILE__, __LINE__, #expr); std::exit(1); } } while (false)

constexpr Id run = 9007199254740993ULL;
constexpr Id channel = run + 1;
constexpr Id maximum = (std::numeric_limits<Id>::max)();
const Control amplitude{"PGenerator", "Amplitude", "1"};
const Fig5Command first{maximum, run, channel, Actor::Window, amplitude, 0, 0.25};
const Fig5Command second{94, run, channel, Actor::Browser, amplitude, 1, 0.75};
const Fig5Command third{91, run, channel, Actor::Window, amplitude, 1, 0.5};
const Fig5Command same{92, run, channel, Actor::Browser, amplitude, 2, 0.5};
const Fig5Command last{90, run, channel, Actor::Browser, amplitude, 3199, 0.};
const Fig5Schedule all{last, second, first, same, third};

ExperimentRecord sample()
{
    ExperimentRecord r;
    r.run = {run, 12, {13, 1}, {14, 15}, Interface::Window, Execution::Background,
             ExperimentMode::Interactive, {}};
    r.initial.experiment = "neuron:variant:Fig5";
    r.initial.snapshotSha256 = QString(64, 'a');
    r.initial.engineSha256 = QString(64, 'b');
    r.channels = {{channel, 8000, {amplitude}, 3200}};
    return r;
}

QByteArray bytes(const Fig5Schedule& schedule)
{
    return QJsonDocument(encodeSchedule(schedule)).toJson(QJsonDocument::Compact);
}

void reject(const QJsonArray& rows, const ExperimentRecord& initial = sample())
{
    QString error;
    Fig5Schedule out{last};
    CHECK(!decodeSchedule(initial, rows, out, error) && !error.isEmpty());
    CHECK(bytes(out) == bytes({last}));
}

void encoding()
{
    QString error;
    Fig5Schedule parsed;
    const auto rows = QJsonDocument::fromJson(bytes(all)).array();
    const auto row = rows.at(2).toObject();
    CHECK(row.value("commandId") == "18446744073709551615" && row.value("runId") == "9007199254740993");
    CHECK(row.value("actor") == "window" && row.value("tick") == "0" && row.value("value").isDouble());
    CHECK(decodeSchedule(sample(), rows, parsed, error) && bytes(parsed) == bytes(all) && error.isEmpty());
    CHECK(decodeSchedule(sample(), {}, parsed, error) && parsed.empty());
    reject({QJsonValue::Null});
    reject({row, row});
    auto other = row;
    other["value"] = 0.75;
    reject({row, other});
    for (const auto& key : row.keys()) {
        other = row;
        other.remove(key);
        reject({other});
    }
    const auto invalid = [&](const QString& name, const QJsonValue& value) {
        auto changed = row;
        changed.insert(name, value);
        reject({changed});
    };
    invalid("extra", false);
    auto target = row.value("target").toObject();
    target.insert("extra", true);
    invalid("target", target);
    target.remove("unit");
    invalid("target", target);
    invalid("actor", "replay");
    invalid("commandId", "18446744073709551616");
    invalid("runId", QString::number(run + 1));
    invalid("channelId", 1);
    for (const auto& tick : QJsonArray{"00", "+0", " 0", "0 ", "3200", "-1", 0, false})
        invalid("tick", tick);
    for (const auto& level : QJsonArray{"0.25", true, QJsonValue::Null, -0.5, 1.01})
        invalid("value", level);
    auto fixed = sample();
    fixed.run.mode = ExperimentMode::Fixed;
    fixed.channels[0].controls.clear();
    reject({}, fixed);
    CHECK(!matchSchedule(fixed, {}, error));
    auto j = Fig5Journal::begin(fixed, 1., error);
    CHECK(j && !updateSchedule(*j, parsed, {}, error));
    auto wrong = sample();
    wrong.initial.experiment = "neuron:variant:Other";
    reject({}, wrong);
    wrong = sample();
    wrong.initial.seed = 1;
    reject({}, wrong);
    wrong = sample();
    wrong.run.replayOf = 9;
    reject({}, wrong);
}

void updates()
{
    QString error;
    auto j = Fig5Journal::begin(sample(), 1., error);
    Fig5Schedule accepted;
    const Fig5Schedule prefix{last, second, first};
    CHECK(j && updateSchedule(*j, accepted, prefix, error));
    CHECK(j->commandCount() == 3 && !j->submitted(3) && j->submitted(0) &&
          j->submitted(0)->commandId == last.commandId);
    double level = 1.;
    const auto advance = [&](quint64 tick) {
        return j->advance(tick, [&] { return std::optional<double>{level}; },
                          [&](double value) { level = value; return true; }, [] { return true; }, error);
    };
    CHECK(advance(0) && level == 0.25);
    CHECK(updateSchedule(*j, accepted, prefix, error)); // Old commands may refer to completed ticks.
    const auto refuse = [&](Fig5Schedule incoming) {
        CHECK(!updateSchedule(*j, accepted, incoming, error) && !error.isEmpty());
        CHECK(bytes(accepted) == bytes(prefix) && j->commandCount() == prefix.size() && !j->failed());
        CHECK(j->completedTicks() == 1 && j->receipt(first.commandId) && !j->receipt(second.commandId));
        CHECK(j->delivery(same.commandId) == Fig5Delivery::Unknown);
    };
    refuse({last});
    refuse({second, last, first});
    auto changed = all;
    changed[1].value = std::nextafter(second.value, 1.);
    refuse(changed);
    changed = all;
    changed.back().tick = 0;
    refuse(changed); // A valid first new command must not leak on a late second one.
    changed = all;
    changed.push_back(third);
    refuse(changed);
    changed = all;
    changed.back().target.parameter = "Frequency";
    refuse(changed);
    auto forged = prefix;
    std::swap(forged[0], forged[1]);
    CHECK(!updateSchedule(*j, forged, forged, error)); // Both copies disagree with the actual journal.
    CHECK(updateSchedule(*j, accepted, all, error) && bytes(accepted) == bytes(all));
    CHECK(advance(1) && level == 0.5 && j->receipt(second.commandId) && j->receipt(third.commandId) &&
          j->receipt(second.commandId)->order == 0 && j->receipt(third.commandId)->order == 1);
    CHECK(advance(2) && j->receipt(same.commandId) && j->receipt(same.commandId)->previous == 0.5);
    j->cancel();
    CHECK(!updateSchedule(*j, accepted, all, error) && j->delivery(last.commandId) == Fig5Delivery::NotExecuted);

    auto full = Fig5Journal::begin(sample(), 1., error);
    Fig5Schedule many, empty;
    for (Id i = 1; i <= Fig5Journal::capacity + 1; ++i) {
        many.push_back(first);
        many.back().commandId = i;
    }
    reject(encodeSchedule(many));
    CHECK(full && !updateSchedule(*full, empty, many, error) && !full->commandCount() && empty.empty());
    many.pop_back();
    CHECK(updateSchedule(*full, empty, many, error) && full->commandCount() == Fig5Journal::capacity);
}

ExperimentRecord record(std::size_t count)
{
    auto r = sample();
    double level = 1.;
    for (const auto& c : {first, second, third, same, last}) {
        if (r.changes.size() == count) break;
        r.changes.push_back({c.commandId, run, channel, c.actor, c.target, level, c.value,
                             c.tick, c.commandId == third.commandId ? 1ULL : 0ULL, c.tick / 8000.});
        level = c.value;
    }
    return r;
}

ExperimentRecord ended(Outcome outcome, quint64 ticks, std::size_t count)
{
    auto r = record(count);
    r.result = RunResult{run, outcome, {{channel, ticks}}, QString(64, 'c'),
                         outcome == Outcome::Failed ? QStringLiteral("failed step") : QString()};
    return r;
}

void outcomes()
{
    QString error;
    CHECK(matchSchedule(record(5), all, error) && error.isEmpty());
    CHECK(!matchSchedule(record(4), all, error));
    CHECK(matchSchedule(ended(Outcome::Completed, 3200, 5), all, error));
    auto missing = ended(Outcome::Completed, 3200, 5);
    missing.changes.erase(missing.changes.begin() + 3);
    CHECK(validateRecord(missing) == RecordError::None && !matchSchedule(missing, all, error));
    for (std::size_t n = 0; n <= 5; ++n) {
        CHECK(matchSchedule(ended(Outcome::Cancelled, 1, n), all, error) == (n == 1));
        CHECK(matchSchedule(ended(Outcome::Failed, 1, n), all, error) == (n >= 1 && n <= 3));
        CHECK(matchSchedule(ended(Outcome::Cancelled, 0, n), all, error) == (n == 0));
        CHECK(matchSchedule(ended(Outcome::Failed, 0, n), all, error) == (n <= 1));
    }
    auto skip = ended(Outcome::Failed, 1, 3);
    skip.changes.erase(skip.changes.begin() + 1);
    skip.changes[1].order = 0;
    skip.changes[1].previous = 0.25;
    CHECK(validateRecord(skip) == RecordError::None && !matchSchedule(skip, all, error));
    auto changed = record(5);
    changed.changes[3].modelTimeSeconds = std::nextafter(2. / 8000., 1.);
    CHECK(validateRecord(changed) == RecordError::None && !matchSchedule(changed, all, error));
    changed = record(5);
    changed.changes[1].previous = 1.;
    CHECK(!matchSchedule(changed, all, error));
    changed = record(5);
    changed.changes[0].actor = Actor::Browser;
    CHECK(!matchSchedule(changed, all, error));
    auto reversed = all;
    std::swap(reversed[1], reversed[4]);
    CHECK(!matchSchedule(record(5), reversed, error));
}

void uncheckedCommands()
{
    // Not even a cancelled, empty trace can make a malformed future command valid.
    QString error;
    const auto cancelled = ended(Outcome::Cancelled, 0, 0);
    const auto invalid = [&](const Fig5Command& c) {
        CHECK(!matchSchedule(cancelled, {c}, error) && !error.isEmpty());
        reject(encodeSchedule({c}));
    };
    auto c = last; c.actor = Actor::Replay; invalid(c);
    c = last; c.target.unit = "V"; invalid(c);
    c = last; c.channelId++; invalid(c);
    c = last; c.runId++; invalid(c);
    c = last; c.commandId = 0; invalid(c);
    c = last; c.tick = 3200; invalid(c);
    c = last; c.value = std::numeric_limits<double>::quiet_NaN(); invalid(c);
    c = last; c.value = std::nextafter(1., 2.); invalid(c);
    CHECK(!matchSchedule(cancelled, {last, last}, error));
}

void variant()
{
    QString error;
    auto r = sample();
    const auto uuid = [] { return QUuid::createUuid().toString(QUuid::WithoutBraces); };
    r.initial.experiment = "project:variant:Fig5";
    r.initial.source = {{"id", "3"}, {"pid", "5"}, {"project", uuid()}, {"revision", uuid()},
                        {"channel", uuid()}, {"command", uuid()}, {"modelSha256", QString(64, 'c')},
                        {"dirty", true}, {"amplitude", 0.75}};
    r.run.project = {designer::sourceId(r.initial.source, "project"), designer::sourceId(r.initial.source, "revision")};
    auto c = first;
    c.channelId = r.channels.front().channelId = designer::sourceId(r.initial.source, "channel");
    Fig5Schedule out;
    CHECK(decodeSchedule(r, encodeSchedule({c}), out, error));
    r.changes = {{c.commandId, run, c.channelId, c.actor, c.target, 0.75, c.value, 0, 0, 0.}};
    CHECK(matchSchedule(r, out, error));
    r.changes.front().previous = 1.;
    CHECK(!matchSchedule(r, out, error));
}
} // namespace

int main()
{
    encoding();
    updates();
    outcomes();
    uncheckedCommands();
    variant();
    std::puts("Fig5ScheduleTest passed");
}

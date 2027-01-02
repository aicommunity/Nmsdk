#include "Fig5Journal.h"
#include "DesignerSource.h"
#include "Fig5Stimulus.h"

#include <QCryptographicHash>
#include <QUuid>
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <limits>
#include <stdexcept>
#include <utility>

using namespace NMSDK::portal;

namespace {
#define CHECK(expr) do { if (!(expr)) { std::fprintf(stderr, "%s:%d: %s\n", __FILE__, __LINE__, #expr); std::exit(1); } } while (false)

using Decision = Fig5Decision;
constexpr Id run = 9007199254740993ULL;
constexpr Id channel = run + 1;
const Control amplitude{"PGenerator", "Amplitude", "1"};
constexpr double infinity = std::numeric_limits<double>::infinity();
constexpr double invalidNumber = std::numeric_limits<double>::quiet_NaN();

ExperimentRecord sample(ExperimentMode mode = ExperimentMode::Interactive)
{
    ExperimentRecord r;
    r.run = {run, 12, {13, 1}, {14, 15}, Interface::Window, Execution::Application, mode, {}};
    r.initial.experiment = "neuron:variant:Fig5";
    r.initial.snapshotSha256 = QString(64, 'a');
    r.initial.engineSha256 = QString(64, 'b');
    r.channels = {{channel, 8000, {}, 3200}};
    if (mode == ExperimentMode::Interactive) r.channels.front().controls.push_back(amplitude);
    return r;
}

Fig5Command command(Id id, quint64 tick, double value, Actor actor = Actor::Window)
{
    return {id, run, channel, actor, amplitude, tick, value};
}

Fig5Journal start(const ExperimentRecord& r = sample())
{
    QString error;
    auto j = Fig5Journal::begin(r, 1., error);
    CHECK(j && !j->failed() && j->record().changes.empty() && !j->record().result);
    CHECK(validateRecord(j->record()) == RecordError::None);
    return std::move(*j);
}

void reject(const ExperimentRecord& r, double initial = 1.)
{
    QString error;
    CHECK(!Fig5Journal::begin(r, initial, error) && !error.isEmpty());
}

void reject(Fig5Journal& j, const Fig5Command& c)
{
    const auto decision = j.submit(c);
    CHECK(decision != Decision::Queued && decision != Decision::Duplicate);
    CHECK(!j.failed() && !j.receipt(c.commandId) && j.record().changes.empty());
}

struct Model {
    double level = 1.;
    bool step(Fig5Journal& j, quint64 tick)
    {
        QString error;
        return j.advance(tick, [&] { return std::optional<double>{level}; },
                            [&](double v) { level = v; return true; }, [] { return true; }, error);
    }
};

void verify(const Fig5Journal& j, std::size_t index, const Fig5Command& c, double old, quint64 order)
{
    CHECK(index < j.record().changes.size());
    const auto* receipt = j.receipt(c.commandId);
    CHECK(receipt);
    for (const AppliedChange* change : {receipt, &j.record().changes[index]}) {
        CHECK(change->commandId == c.commandId && change->runId == c.runId && change->channelId == c.channelId);
        CHECK(change->actor == c.actor && change->previous == old && change->accepted == c.value);
        CHECK(change->target.object == "PGenerator" && change->target.parameter == "Amplitude" &&
              change->target.unit == "1");
        CHECK(change->completedTicks == c.tick && change->order == order);
        CHECK(std::abs(change->modelTimeSeconds - c.tick / 8000.) < 1e-14);
    }
    CHECK(validateRecord(j.record()) == RecordError::None);
}

void inputs()
{
    for (double initial : {0., 0.5, std::nextafter(1., 0.), 1.1, invalidNumber, infinity})
        reject(sample(), initial);
    auto r = sample();
    r.initial.experiment = "neuron:variant:Fig6";
    reject(r);
    r = sample();
    r.initial.engineSha256.clear();
    reject(r);
    r = sample();
    r.channels.clear();
    reject(r);
    r = sample();
    r.channels.push_back({2, 8000, {amplitude}, 3200});
    reject(r);
    r = sample();
    r.channels[0].frequencyHz = 4000;
    reject(r);
    r = sample();
    r.channels[0].targetTicks = 3199;
    reject(r);
    r = sample();
    r.channels[0].controls.clear();
    reject(r);
    r = sample();
    r.channels[0].controls.push_back({"CSNM", "Gain", "1"});
    reject(r);
    r = sample();
    r.run.mode = ExperimentMode::Fixed;
    reject(r);
    r = sample();
    r.changes.push_back({7, run, channel, Actor::Window, amplitude, 1., 0.5, 0, 0, 0.});
    reject(r);
    r = sample();
    r.result = RunResult{run, Outcome::Completed, {{channel, 3200}}, QString(64, 'c'), {}};
    reject(r);
    r = sample();
    r.run.replayOf = 99;
    reject(r);
    r = sample();
    r.initial.seed = 8;
    reject(r);

    auto j = start();
    const auto good = command(7, 0, 0.5);
    for (const Control& bad : {Control{"Other", "Amplitude", "1"}, Control{"PGenerator", "Segments", "1"},
                               Control{"PGenerator", "Amplitude", "mV"}}) {
        r = sample();
        r.channels[0].controls[0] = bad;
        reject(r);
        auto c = good;
        c.target = bad;
        reject(j, c);
    }
    auto c = good;
    c.runId++;
    reject(j, c);
    c = good;
    c.channelId++;
    reject(j, c);
    reject(j, command(0, 0, 0.5));
    reject(j, command(7, 0, 0.5, Actor::Replay));
    reject(j, command(7, 0, 0.5, static_cast<Actor>(99)));
    reject(j, command(7, 3200, 0.5));
    reject(j, command(7, (std::numeric_limits<quint64>::max)(), 0.5));
    for (double value : {-0.01, std::nextafter(1., 2.), infinity, -infinity, invalidNumber})
        reject(j, command(7, 0, value));
    CHECK(j.submit(good) == Decision::Queued); // Refusals did not reserve the ID.
}

void timeline()
{
    auto j = start();
    Model model;
    const auto first = command((std::numeric_limits<Id>::max)(), 800, 0.25, Actor::Browser);
    const auto second = command(23, 800, 0.75);
    const auto same = command(12, 801, 0.75);
    const auto last = command(10, 3199, 0.);
    // Future boundaries may arrive first. At one boundary the command ID must
    // not override submission order. A retry must retain its original place.
    for (const auto& c : {last, first, same, second}) {
        CHECK(j.submit(c) == Decision::Queued);
        CHECK(!j.receipt(c.commandId));
    }
    const auto retries = [&] {
        CHECK(j.submit(first) == Decision::Duplicate);
        CHECK(j.submit(command(first.commandId, 800, 0.25, Actor::Window)) == Decision::Conflict);
        CHECK(j.submit(command(first.commandId, 801, 0.25, Actor::Browser)) == Decision::Conflict);
        CHECK(j.submit(command(first.commandId, 800, 0.5, Actor::Browser)) == Decision::Conflict);
    };
    retries();
    for (quint64 tick = 0; tick < 800; ++tick) CHECK(model.step(j, tick));
    CHECK(j.record().changes.empty() && model.level == 1. && !j.receipt(first.commandId));
    CHECK(j.submit(command(18, 799, 0.)) == Decision::Late);
    CHECK(!j.receipt(18));
    CHECK(model.step(j, 800) && j.record().changes.size() == 2 && model.level == 0.75);
    retries();
    verify(j, 0, first, 1., 0);
    verify(j, 1, second, 0.25, 1);
    CHECK(!j.receipt(same.commandId));
    CHECK(model.step(j, 801) && j.record().changes.size() == 3);
    verify(j, 2, same, 0.75, 0);
    for (quint64 tick = 802; tick < 3199; ++tick) CHECK(model.step(j, tick));
    CHECK(!j.receipt(last.commandId) && model.level == 0.75);
    CHECK(model.step(j, 3199) && model.level == 0. && j.record().changes.size() == 4);
    verify(j, 3, last, 0.75, 0);
    verify(j, 0, first, 1., 0);
    QByteArray bytes;
    ExperimentRecord restored;
    CHECK(writeRecord(j.record(), bytes) == RecordError::None);
    CHECK(readRecord(bytes, restored) == RecordError::None && restored.changes.size() == 4);
    CHECK(restored.changes[0].commandId == first.commandId && restored.changes[1].order == 1);
    CHECK(j.closed() && j.completedTicks() == 3200 && !model.step(j, 3200) && !j.failed());
    CHECK(j.submit(command(355, 1, 0.)) == Decision::Stopped);
    retries();
}

void independent()
{
    auto a = start();
    auto r = sample();
    ++r.run.runId;
    r.run.initiatedBy = Interface::Browser;
    r.run.execution = Execution::Background;
    auto b = start(r);
    Model left, right;
    const auto c = command(42, 0, 0.);
    auto d = command(42, 0, 0.5, Actor::Browser);
    d.runId = r.run.runId;
    reject(b, c);
    CHECK(a.submit(c) == Decision::Queued && b.submit(d) == Decision::Queued);
    CHECK(left.step(a, 0) && left.level == 0. && right.level == 1. && !b.receipt(42));
    CHECK(!left.step(a, 0) && a.failed()); // No second visit to the same boundary.
    CHECK(!b.failed() && right.step(b, 0) && right.level == 0.5);
    verify(a, 0, c, 1., 0);
    verify(b, 0, d, 1., 0);
    CHECK(!right.step(b, 2) && b.failed()); // Missing boundary 1.

    for (auto mode : {ExperimentMode::Fixed, ExperimentMode::Interactive}) {
        auto j = start(sample(mode));
        if (mode == ExperimentMode::Fixed) reject(j, c);
        Model model;
        CHECK(model.step(j, 0) && model.level == 1.);
        model.level = std::nextafter(1., 0.);
        CHECK(!model.step(j, 1) && j.failed() && j.record().changes.empty());
    }
}

void automaticReplay()
{
    const auto request = [](ExperimentRecord r) {
        r.run.replayOf = run;
        r.run.runId = run + 7;
        return r;
    };
    const RunResult complete{run, Outcome::Completed, {{channel, 3200}}, QString(64, 'c'), {}};
    QString error;
    for (const auto mode : {ExperimentMode::Fixed, ExperimentMode::Interactive}) {
        auto original = sample(mode);
        const auto replay = request(original);
        original.result = complete;
        auto otherEngine = replay;
        otherEngine.run.execution = Execution::Background;
        CHECK(!Fig5Journal::beginReplay(original, otherEngine, 1., error) && !error.isEmpty());
        auto j = Fig5Journal::beginReplay(original, replay, 1., error);
        CHECK(j && error.isEmpty() && !j->commandCount());
        auto added = command(59, 0, 0.125);
        added.runId = replay.run.runId;
        CHECK(j->submit(added) == Decision::Forbidden);
        for (quint64 tick = 0; tick < 3200; ++tick)
            CHECK(j->advance(tick, [] { return 1.; }, {}, [] { return true; }, error));
        CHECK(j->closed() && !j->failed() && j->record().changes.empty());
    }

    // The submission order and the ID order both differ from the order
    // of application. An unchanged value and a post-pulse write still count.
    auto live = start();
    for (const auto& c : {command(7, 3199, 0.), command(93, 800, .25, Actor::Browser),
                          command(21, 801, .5), command(11, 800, .75), command(4, 802, .5)})
        CHECK(live.submit(c) == Decision::Queued);
    Model model;
    for (quint64 tick = 0; tick < 3200; ++tick) CHECK(model.step(live, tick));
    auto original = live.record();
    original.result = complete;
    const auto replay = request(sample());
    CHECK(!Fig5Journal::beginReplay(original, replay, .5, error) && !error.isEmpty());
    auto j = Fig5Journal::beginReplay(original, replay, 1., error);
    CHECK(j && j->record().changes.empty() && j->commandCount() == 5 && !j->record().result);
    for (std::size_t i = 0; i < original.changes.size(); ++i) {
        const auto* c = j->submitted(i);
        CHECK(c && c->commandId == original.changes[i].commandId && c->actor == Actor::Replay);
        CHECK(j->delivery(c->commandId) == Fig5Delivery::Pending && j->submit(*c) == Decision::Forbidden);
    }
    double level = 1.;
    std::size_t writes = 0;
    for (quint64 tick = 0; tick < 3200; ++tick) {
        const auto write = [&](double value) {
            CHECK(writes < original.changes.size());
            const auto& e = original.changes[writes++];
            CHECK(e.completedTicks == tick && e.previous == level && e.accepted == value);
            CHECK(!j->receipt(e.commandId));
            level = value;
            return true;
        };
        CHECK(j->advance(tick, [&] { return level; }, write, [&] {
            CHECK(j->record().changes.size() == writes);
            return true;
        }, error));
    }
    CHECK(writes == 5 && j->closed() && !j->failed() && j->completedTicks() == 3200);
    for (std::size_t i = 0; i < writes; ++i) {
        const auto& e = original.changes[i];
        auto c = command(e.commandId, e.completedTicks, e.accepted, Actor::Replay);
        c.runId = replay.run.runId;
        verify(*j, i, c, e.previous, e.order);
    }
    const auto pulse = Fig5PulseTrace::from(1., j->record(), error);
    CHECK(pulse);
    for (quint64 t = 0; t < 3200; ++t)
        CHECK(pulse->check(t, t >= 800 && t < 808 ? .75 : t >= 2400 && t < 2408 ? .5 : 0., error));

    // Loading an archived event is never a substitute for readback.
    auto failed = Fig5Journal::beginReplay(original, replay, 1., error);
    CHECK(failed);
    model.level = 1.;
    for (quint64 t = 0; t < 800; ++t) CHECK(model.step(*failed, t));
    CHECK(!failed->advance(800, [] { return 1.; }, [](double) { return true; },
                           [] { CHECK(false); return false; }, error));
    CHECK(failed->failed() && failed->unconfirmed() == 93 && failed->record().changes.empty() &&
          failed->delivery(11) == Fig5Delivery::NotExecuted && failed->completedTicks() == 800);
}

void capacity()
{
    static_assert(Fig5Journal::capacity == 128);
    auto j = start();
    const auto at = [](Id i) { return command(1000 + i, 0, i % 2 ? 1. : 0.); };
    for (Id i = 0; i < Fig5Journal::capacity; ++i) CHECK(j.submit(at(i)) == Decision::Queued);
    const auto overflow = command(2000, 1, 0.5);
    CHECK(j.submit(overflow) == Decision::Full && !j.receipt(overflow.commandId));
    CHECK(j.submit(at(0)) == Decision::Duplicate && j.record().changes.empty());
    Model model;
    CHECK(model.step(j, 0) && j.record().changes.size() == Fig5Journal::capacity);
    for (Id i = 0; i < Fig5Journal::capacity; ++i) {
        const auto* receipt = j.receipt(1000 + i);
        CHECK(receipt && receipt->order == i && receipt->accepted == at(i).value);
    }
    QByteArray encoded;
    ExperimentRecord restored;
    CHECK(writeRecord(j.record(), encoded) == RecordError::None && encoded.size() < 65536);
    CHECK(readRecord(encoded, restored) == RecordError::None && restored.changes.size() == Fig5Journal::capacity);
    CHECK(j.submit(at(0)) == Decision::Duplicate);
    CHECK(j.submit(overflow) == Decision::Full); // The bound covers the whole run.
    CHECK(model.step(j, 1) && model.level == 1. && validateRecord(j.record()) == RecordError::None);
}

void designerInputs()
{
    // Same descriptor as RunFilesTest::designerInputs. The snapshot digest
    // identifies the input manifest. The model digest belongs to the source.
    const auto uuid = [] { return QUuid::createUuid().toString(QUuid::WithoutBraces); };
    const auto modelHash = QString::fromLatin1(
        QCryptographicHash::hash(QByteArrayLiteral("model"), QCryptographicHash::Sha256).toHex());
    for (double initial : {0., 0.5, 0.7, std::nextafter(1., 0.), 1.}) {
        const QJsonObject captured{{"id", "9007199254740993"}, {"pid", "98"}, {"channel", uuid()},
            {"project", uuid()}, {"revision", uuid()}, {"command", uuid()}, {"dirty", true},
            {"amplitude", initial}, {"modelSha256", modelHash}};
        auto r = sample();
        r.initial.experiment = "project:variant:Fig5";
        r.initial.source = captured;
        r.run.project = {designer::sourceId(captured, "project"), designer::sourceId(captured, "revision")};
        r.channels[0].channelId = designer::sourceId(captured, "channel");
        QString error;
        CHECK(Fig5PulseTrace::from(initial, r, error));
        CHECK(!Fig5PulseTrace::from(initial == 1. ? 0.5 : 1., r, error));
        auto j = Fig5Journal::begin(r, initial, error);
        CHECK(j && j->record().initial.publication.isEmpty());
        auto c = command(42, 0, 0.25, Actor::Browser);
        c.channelId = r.channels[0].channelId;
        Model model{initial};
        CHECK(j->submit(c) == Decision::Queued && model.step(*j, 0));
        verify(*j, 0, c, initial, 0);
        CHECK(designer::sameSource(j->record().initial.source, captured));
        CHECK(j->record().initial.snapshotSha256 == r.initial.snapshotSha256);
        reject(r, initial == 1. ? std::nextafter(1., 0.) : 1.);
        auto bad = r;
        bad.initial.experiment = "neuron:variant:Fig5";
        reject(bad, initial);
        bad = r;
        bad.initial.publication = "neuron:publication:2022";
        reject(bad, initial);
        for (const auto* key : {"project", "revision", "channel"}) {
            bad = r;
            bad.initial.source.insert(key, uuid());
            reject(bad, initial);
        }
        bad = r;
        bad.initial.source.insert("modelSha256", "invalid");
        reject(bad, initial);
        r.run.mode = ExperimentMode::Fixed;
        r.run.execution = Execution::Background;
        r.channels.front().controls.clear();
        auto fixed = Fig5Journal::begin(r, initial, error);
        CHECK(fixed);
        reject(*fixed, c);
        model.level = initial;
        CHECK(model.step(*fixed, 0) && model.level == initial);
    }
}

void failures()
{
    const auto first = command(12, 0, 0.25);
    const auto second = command(9, 0, 0.5, Actor::Browser);
    const auto third = command(3, 0, 0.75);
    auto changed = start();
    CHECK(changed.submit(first) == Decision::Queued);
    Model modified{0.75};
    CHECK(!modified.step(changed, 0) && changed.failed() && modified.level == 0.75);
    CHECK(!changed.receipt(first.commandId) && changed.record().changes.empty());

    // The failed write may have reached the device. Never manufacture a
    // second receipt, replay it, or discard the first confirmed event.
    enum class Fault { NoWrite, WriteThrows, NoRead, ReadThrows, Mismatch, NotFinite };
    for (auto fault : {Fault::NoWrite, Fault::WriteThrows, Fault::NoRead,
                       Fault::ReadThrows, Fault::Mismatch, Fault::NotFinite}) {
        auto j = start();
        for (auto c : {first, second, third}) CHECK(j.submit(c) == Decision::Queued);
        double actual = 1.;
        int writes = 0;
        const auto read = [&]() -> std::optional<double> {
            if (writes != 2) return actual;
            CHECK(!j.receipt(second.commandId));
            if (fault == Fault::NoRead) return std::nullopt;
            if (fault == Fault::ReadThrows) throw std::runtime_error("readback");
            if (fault == Fault::Mismatch) return std::nextafter(actual, 0.);
            return invalidNumber;
        };
        const auto write = [&](double value) {
            actual = value;
            if (++writes == 2) {
                if (fault == Fault::NoWrite) return false;
                if (fault == Fault::WriteThrows) throw std::runtime_error("write");
            }
            return true;
        };
        QString error;
        const auto noStep = [] { CHECK(false); return false; };
        CHECK(!j.advance(0, read, write, noStep, error) && j.failed() && !error.isEmpty());
        CHECK(j.record().changes.size() == 1 && writes == 2);
        CHECK(!j.receipt(second.commandId) && !j.receipt(third.commandId));
        CHECK(j.submit(first) == Decision::Duplicate);
        CHECK(j.submit(command(20, 1, 0.)) == Decision::Stopped);
        CHECK(!j.advance(0, read, write, noStep, error) && writes == 2);
        CHECK(j.closed() && j.completedTicks() == 0);
        CHECK(j.delivery(first.commandId) == Fig5Delivery::Applied);
        CHECK(j.delivery(second.commandId) == Fig5Delivery::Unconfirmed);
        CHECK(j.delivery(third.commandId) == Fig5Delivery::NotExecuted);
        CHECK(j.submit(second) == Decision::Duplicate && writes == 2);
        verify(j, 0, first, 1., 0);
    }
    for (bool throws : {false, true}) {
        auto j = start();
        CHECK(j.submit(first) == Decision::Queued);
        const auto read = [throws]() -> std::optional<double> {
            if (throws) throw std::runtime_error("initial read");
            return std::nullopt;
        };
        QString error;
        int writes = 0;
        CHECK(!j.advance(0, read, [&](double) { ++writes; return true; }, [] { return false; }, error));
        CHECK(j.failed() && writes == 0 && !j.receipt(first.commandId) && j.record().changes.empty());
    }
}

void closeRun()
{
    const auto now = command(11, 0, 0.5);
    const auto later = command(12, 1, 0.75);
    for (int fault : {0, 1, 2, 3}) {
        auto j = start();
        Model model;
        QString error;
        CHECK(j.delivery(11) == Fig5Delivery::Unknown);
        CHECK(j.submit(now) == Decision::Queued && j.submit(later) == Decision::Queued);
        CHECK(j.delivery(11) == Fig5Delivery::Pending);
        int steps = 0;
        const auto step = [&] {
            ++steps;
            CHECK(j.completedTicks() == 0 && j.delivery(11) == Fig5Delivery::Applied);
            CHECK(model.level == 0.5);
            if (fault == 2) throw std::runtime_error("solver failed");
            if (fault == 3) j.cancel();
            return fault != 1;
        };
        CHECK(j.advance(0, [&] { return model.level; }, [&](double value) { model.level = value; return true; },
                        step, error) == (fault == 0));
        CHECK(error.isEmpty() == (fault == 0) && steps == 1);
        CHECK(j.failed() == (fault != 0) && j.completedTicks() == (fault ? 0 : 1));
        if (!fault) j.cancel();
        CHECK(j.closed() && !model.step(j, 1) && j.failed() == (fault != 0));
        CHECK(j.delivery(11) == Fig5Delivery::Applied && j.delivery(12) == Fig5Delivery::NotExecuted);
        CHECK(j.submit(later) == Decision::Duplicate && j.submit(command(13, 1, 0.)) == Decision::Stopped);
        CHECK(j.record().changes.size() == 1 && model.level == 0.5);
    }
}

void nestedStep()
{
    auto j = start();
    const auto c = command(12, 0, 0.5);
    CHECK(j.submit(c) == Decision::Queued);
    QString error;
    Model model;
    bool entered = false;
    const auto write = [&](double v) {
        entered = true;
        CHECK(j.submit(command(11, 0, 1.)) == Decision::Stopped);
        CHECK(!model.step(j, 0));
        model.level = v;
        return true;
    };
    CHECK(!j.advance(0, [&] { return std::optional<double>{model.level}; }, write, [] { return true; }, error));
    CHECK(entered && j.failed() && j.record().changes.empty() && !j.receipt(c.commandId));
}
} // namespace

int main()
{
    inputs();
    designerInputs();
    timeline();
    independent();
    automaticReplay();
    capacity();
    failures();
    closeRun();
    nestedStep();
    std::printf("Fig5JournalTest passed: 9 groups (Qt %s)\n", qVersion());
    return 0;
}

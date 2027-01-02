#include "Fig5Compare.h"
#include "DesignerSource.h"
#include <QtEndian>
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <limits>

namespace {
using namespace NMSDK::portal;
#define CHECK(expr) do { if (!(expr)) { std::fprintf(stderr, "%s:%d: %s\n", __FILE__, __LINE__, #expr); std::exit(1); } } while (false)

constexpr Id big = 9007199254740993ULL;
constexpr int rowBytes = 9 * 8;

ExperimentRecord example(bool interactive, bool designerRun)
{
    ExperimentRecord r;
    r.run = {big, 12, {13, 0}, {14, 15}, Interface::Window,
             designerRun ? Execution::Application : Execution::Background,
             interactive ? ExperimentMode::Interactive : ExperimentMode::Fixed, {}};
    r.initial.experiment = "neuron:variant:Fig5";
    r.initial.publication = "neuron:publication:2022";
    r.initial.snapshotSha256 = QString(64, 'a');
    r.initial.engineSha256 = QString(64, 'b');
    Id channel = 16;
    if (designerRun) {
        r.initial.experiment = "project:variant:Fig5";
        r.initial.publication.clear();
        const auto uuid = [] { return QUuid::createUuid().toString(QUuid::WithoutBraces); };
        auto& source = r.initial.source;
        source = {{"id","15"},{"pid","33"},{"command",uuid()},{"project",uuid()},{"revision",uuid()},
                  {"channel",uuid()},{"amplitude",0.5},{"dirty",true},{"modelSha256",QString(64,'c')}};
        r.run.project = {designer::sourceId(source,"project"), designer::sourceId(source,"revision")};
        channel = designer::sourceId(source,"channel");
    }
    r.channels = {{channel, 8000, {}, 3200}};
    if (interactive) {
        const Control target{"PGenerator", "Amplitude", "1"};
        r.channels.front().controls.push_back(target);
        const auto event = [&](Id id, Actor actor, quint64 tick, quint64 order, double previous, double value) {
            r.changes.push_back({id, big, channel, actor, target, previous, value, tick, order, tick/8000.});
        };
        event(94, Actor::Window, 800, 0, designerRun ? 0.5 : 1., 0.25);
        event(91, Actor::Browser, 800, 1, 0.25, 0.75);
        event(92, Actor::Browser, 801, 0, 0.75, 0.5);
        event(big, Actor::Window, 802, 0, 0.5, 0.5);
    }
    r.result = RunResult{big, Outcome::Completed, {{channel, 3200}}, QString(64, 'd'), {}};
    CHECK(validateRecord(r) == RecordError::None);
    return r;
}

ExperimentRecord repeat(ExperimentRecord r)
{
    r.run.replayOf = r.run.runId;
    r.run.runId = big + 1;
    r.run.instance = {88, 89};
    r.run.initiatedBy = Interface::Browser;
    for (auto& e : r.changes) {
        e.actor = Actor::Replay;
        e.runId = r.run.runId;
    }
    r.result->runId = r.run.runId;
    r.result->artifactSha256 = QString(64, 'f');
    CHECK(validateRecord(r) == RecordError::None);
    return r;
}

void put(QByteArray& data, int tick, int col, double value)
{
    quint64 bits;
    std::memcpy(&bits, &value, sizeof(bits));
    qToLittleEndian(bits, data.data() + tick * rowBytes + col * 8);
}

QByteArray trace(double first, double second)
{
    QByteArray data(3200 * rowBytes, '\0');
    for (int i = 0; i < 3200; ++i) {
        put(data, i, 0, i / 8000.);
        put(data, i, 1, (i + 1) / 8000.);
        for (int col = 2; col <= 7; ++col)
            put(data, i, col, col == 3 || col == 6 ? 1. : double(col) + i / 3200.);
        if (i >= 800 && i < 808) put(data, i, 8, first);
        if (i >= 2400 && i < 2408) put(data, i, 8, second);
    }
    return data;
}

void inputs()
{
    Fig5Difference d;
    for (bool interactive : {false,true}) for (bool app : {false,true}) {
        const auto original = example(interactive, app);
        auto request = repeat(original);
        CHECK(!checkFig5ReplayInputs(original, request, d));
        request.result.reset();
        request.changes.clear();
        CHECK(checkFig5ReplayInputs(original, request, d) && d.message().isEmpty());
        const auto bad = [&](const auto& modify, const QString& field) {
            auto altered = request;
            modify(altered);
            CHECK(!checkFig5ReplayInputs(original, altered, d));
            CHECK(!d.tick && !d.order && d.signal == field && !d.message().isEmpty());
        };
        bad([app](auto& r) { r.run.execution = app ? Execution::Background : Execution::Application; }, "execution");
        bad([](auto& r) { r.run.replayOf.reset(); }, "run.replayOf");
        bad([](auto& r) { r.run.replayOf = big - 1; }, "run.replayOf");
        bad([](auto& r) { r.run.runId = big; }, "run.runId");
        bad([](auto& r) { r.initial.snapshotSha256.clear(); }, "snapshotSha256");
        bad([](auto& r) { r.initial.engineSha256 = QString(64,'e'); }, "engineSha256");
        bad([](auto& r) { r.initial.seed = 0; }, "seed");
        bad([](auto& r) { r.initial.lesson = "lesson:fig5"; }, "lesson");
        bad([](auto& r) { ++r.run.project.revision; }, "revision");
        bad([](auto& r) { ++r.channels[0].channelId; }, "channelId");
        bad([](auto& r) { r.channels[0].frequencyHz = 4000; }, "frequencyHz");
        bad([](auto& r) { r.channels[0].targetTicks = 3199; }, "targetTicks");
        if (interactive) {
            bad([](auto& r) { r.channels[0].controls[0].unit = "mV"; }, "replay");
            bad([](auto& r) { r.run.mode = ExperimentMode::Fixed; }, "mode");
        }
        if (app) {
            bad([](auto& r) { r.initial.source.insert("dirty", false); }, "source");
            bad([](auto& r) { r.initial.source.insert("amplitude", std::nextafter(.5, 1.)); }, "source.amplitude");
        }
        const auto level = app ? .5 : 1.;
        const auto data = interactive ? trace(.75,.5) : trace(level,level);
        CHECK(compareFig5Replay(original, data, repeat(original), data, d));
        CHECK(d.message().isEmpty() && !d.tick && !d.order);
        CHECK(!compareFig5Replay(original, data, request, data, d));
        auto aborted = repeat(original);
        aborted.result->outcome = Outcome::Cancelled;
        CHECK(!compareFig5Replay(original, data, aborted, data, d));
        CHECK(!checkFig5ReplayInputs(aborted, request, d));
    }
}

void journal()
{
    const auto original = example(true, false);
    const auto data = trace(.75, .5);
    Fig5Difference d;
    const auto bad = [&](const auto& modify, quint64 tick, quint64 order, const QString& field) {
        auto r = repeat(original);
        modify(r.changes);
        CHECK(!compareFig5Replay(original, data, r, data, d));
        CHECK(d.tick == tick && d.order == order && d.signal == "PGenerator.Amplitude");
        CHECK(d.message().contains(field) && d.message().contains("expected") && d.message().contains("observed"));
    };
    // Samples do not distinguish any of these substitutions.
    bad([](auto& v) { v.pop_back(); }, 802, 0, QString::number(big));
    bad([](auto& v) { --v.back().commandId; }, 802, 0, "commandId");
    bad([](auto& v) { v[2].previous = .25; }, 801, 0, "previous");
    bad([](auto& v) { v[1].actor = Actor::Browser; }, 800, 1, "actor");
    bad([](auto& v) { ++v[1].order; }, 800, 1, "order");
    bad([](auto& v) { ++v[1].runId; }, 800, 1, "runId");
    bad([](auto& v) { ++v[1].channelId; }, 800, 1, "channelId");
    bad([](auto& v) { v[1].target.object = "CSNM"; }, 800, 1, "object");
    bad([](auto& v) { v[1].target.parameter = "Gain"; }, 800, 1, "parameter");
    bad([](auto& v) { v[1].target.unit = "V"; }, 800, 1, "unit");
    bad([](auto& v) { v[2].modelTimeSeconds = std::nextafter(801/8000., 1.); }, 801, 0, "modelTimeSeconds");
    bad([](auto& v) { v[0].accepted = .125; v[1].previous = .125; }, 800, 0, "accepted");
    bad([](auto& v) { ++v.back().completedTicks; v.back().modelTimeSeconds = 803/8000.; }, 802, 0, "missing");
    bad([](auto& v) { auto e = v.back(); e.commandId = 99; ++e.order; v.push_back(e); }, 802, 1, "commandId");
}

void samples()
{
    const auto original = example(true, false);
    auto replay = repeat(original);
    const auto data = trace(.75, .5);
    Fig5Difference d;
    const auto mismatch = [&](const QByteArray& a, const QByteArray& b, quint64 tick, const QString& signal) {
        CHECK(!compareFig5Replay(original, a, replay, b, d));
        CHECK(d.tick == tick && d.signal == signal && !d.order && !d.expected.isEmpty() && !d.observed.isEmpty());
    };
    const char* names[] = {"t0","t1","CSNM.Output[0]","CSNM.Output[1]","CSNM.Output[2]",
                           "IaF.Output[0]","IaF.Output[1]","IaF.Output[2]","PGenerator.Output"};
    for (int col = 0; col < 9; ++col) {
        auto wrong = data;
        put(wrong, 3199, col, -3.);
        mismatch(data, wrong, 3199, names[col]);
    }
    auto wrong = data;
    put(wrong, 0, 0, -0.);
    mismatch(data, wrong, 0, "t0");
    CHECK(d.expected != d.observed);
    wrong = data;
    put(wrong, 0, 2, std::nextafter(2., 3.));
    mismatch(data, wrong, 0, "CSNM.Output[0]");
    put(wrong, 0, 2, std::numeric_limits<double>::quiet_NaN());
    mismatch(wrong, wrong, 0, "CSNM.Output[0]");
    mismatch({}, {}, 0, "t0");
    const auto shortData = data.left(3199 * rowBytes);
    mismatch(shortData, shortData, 3199, "t0");
    mismatch(data, data.left(data.size()-1), 3199, "PGenerator.Output");
    mismatch(data + 'x', data + 'x', 3200, "t0");

    // An earlier sample beats a later missing event. At the same tick
    // the boundary change precedes the sample.
    replay.changes.pop_back();
    wrong = data;
    put(wrong, 802, 0, 0.);
    CHECK(!compareFig5Replay(original, data, replay, wrong, d));
    CHECK(d.tick == 802 && d.order == 0 && d.signal == "PGenerator.Amplitude");
    put(wrong, 801, 7, .125);
    put(wrong, 801, 4, .25);
    mismatch(data, wrong, 801, "CSNM.Output[2]");
}
} // namespace

int main()
{
    inputs();
    journal();
    samples();
    return 0;
}

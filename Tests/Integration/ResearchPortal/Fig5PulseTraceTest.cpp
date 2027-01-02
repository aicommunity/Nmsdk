#include "Fig5Stimulus.h"

#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <limits>

using namespace NMSDK::portal;

namespace {
#define CHECK(expr) do { if (!(expr)) { std::fprintf(stderr, "%s:%d: %s\n", __FILE__, __LINE__, #expr); std::exit(1); } } while (false)

ExperimentRecord sample()
{
    ExperimentRecord r;
    r.run = {11, 12, {13, 0}, {14, 15}, Interface::Window, Execution::Application,
             ExperimentMode::Interactive, {}};
    r.initial.experiment = "neuron:variant:Fig5";
    r.initial.snapshotSha256 = QString(64, 'a');
    r.initial.engineSha256 = QString(64, 'b');
    r.channels = {{16, 8000, {{"PGenerator", "Amplitude", "1"}}, 3200}};
    return r;
}

void change(ExperimentRecord& r, quint64 tick, double previous, double accepted, quint64 order = 0)
{
    const auto& channel = r.channels.front();
    r.changes.push_back({100 + r.changes.size(), r.run.runId, channel.channelId, Actor::Browser,
                         channel.controls.front(), previous, accepted, tick, order, tick / 8000.0});
}

// The expected eight samples for each edge are specified by the test case,
// independently of the journal processing and the fixed generator checker.
void verify(const ExperimentRecord& record, double initial, double first, double second)
{
    QString error;
    const auto trace = Fig5PulseTrace::from(initial, record, error);
    CHECK(trace && error.isEmpty());
    for (quint64 tick = 0; tick < 3200; ++tick) {
        const double value = tick >= 800 && tick <= 807 ? first :
                             tick >= 2400 && tick <= 2407 ? second : 0.;
        CHECK(trace->check(tick, value, error) && error.isEmpty());
        const double wrong = value == 0 ? 0.125 : std::nextafter(value, 0.);
        CHECK(!trace->check(tick, wrong, error));
        CHECK(error.startsWith(QStringLiteral("PGenerator.Output at tick %1: expected ").arg(tick)) &&
              error.contains("observed"));
    }
    CHECK(!trace->check(800, std::numeric_limits<double>::quiet_NaN(), error));
    CHECK(!trace->check(3200, 0, error) && !error.isEmpty());
}

void reject(const ExperimentRecord& record, double initial = 1.)
{
    QString error;
    CHECK(!Fig5PulseTrace::from(initial, record, error) && !error.isEmpty());
}
} // namespace

int main()
{
    auto r = sample();
    verify(r, 1, 1, 1);
    reject(r, 0);
    r.initial.experiment = "neuron:variant:Fig6";
    reject(r);
    r = sample();
    r.initial.seed = 1;
    reject(r);
    r = sample();
    r.run.mode = ExperimentMode::Fixed;
    r.channels.front().controls.clear();
    verify(r, 1, 1, 1);
    r = sample();
    change(r, 800, 1, 0.25);
    change(r, 800, 0.25, 0.75, 1);
    change(r, 801, 0.75, 0.5);
    change(r, 802, 0.5, 0.5);
    verify(r, 1, 0.75, 0.5);
    change(r, 2400, 0.5, 0.125);
    change(r, 2407, 0.125, 1);
    change(r, 3199, 1, 0);
    r.run.execution = Execution::Background;
    verify(r, 1, 0.75, 0.125);

    reject(r, 0.75); // First previous differs from the initial value.
    auto bad = r;
    bad.changes[2].previous = 0.25;
    reject(bad); // A gap across two boundaries.
    bad = r;
    bad.changes.back().previous = 0.125;
    reject(bad); // Even changes past the last pulse must form a continuous journal.
    bad = r;
    bad.changes[1].order = 2;
    reject(bad);
    bad = r;
    bad.changes.back().commandId = bad.changes.front().commandId;
    reject(bad);
    bad = r;
    bad.changes[2].modelTimeSeconds = 0.1;
    reject(bad);
    for (double invalid : {-0.01, 1.01, std::numeric_limits<double>::infinity(),
                           std::numeric_limits<double>::quiet_NaN()}) {
        reject(sample(), invalid);
        bad = r;
        bad.changes.back().accepted = invalid;
        reject(bad);
    }

    r = sample();
    change(r, 0, 1, 0.25);
    verify(r, 1, 0.25, 0.25);
    change(r, 799, 0.25, 0);
    change(r, 2399, 0, 1);
    verify(r, 1, 0, 1);
    r.run.replayOf = 21;
    for (auto& e : r.changes) e.actor = Actor::Replay;
    verify(r, 1, 0, 1);
    r.result = RunResult{11, Outcome::Cancelled, {{16, 2401}}, {}, {}};
    QString error;
    const auto stopped = Fig5PulseTrace::from(1., r, error);
    CHECK(stopped && stopped->check(2400, 1., error));
    CHECK(!stopped->check(2401, 1., error) && !error.isEmpty());

    const auto invalidChannel = [](ControlledChannel channel) {
        auto record = sample();
        record.channels.front() = channel;
        CHECK(validateRecord(record) == RecordError::None);
        reject(record);
    };
    const Control amplitude{"PGenerator", "Amplitude", "1"};
    invalidChannel({16, 4000, {amplitude}, 3200});
    invalidChannel({16, 8000, {amplitude}, 3199});
    invalidChannel({16, 8000, {}, 3200});
    invalidChannel({16, 8000, {{"Other", "Amplitude", "1"}}, 3200});
    invalidChannel({16, 8000, {{"PGenerator", "Frequency", "1"}}, 3200});
    invalidChannel({16, 8000, {{"PGenerator", "Amplitude", "V"}}, 3200});
    invalidChannel({16, 8000, {amplitude, {"Other", "Amplitude", "1"}}, 3200});
    r = sample();
    r.channels.push_back({17, 8000, {amplitude}, 3200});
    reject(r);
    reject({});
    std::printf("Fig5PulseTraceTest passed: 7 schedules (Qt %s)\n", qVersion());
}

#include "ExperimentRecord.h"

#include <QJsonArray>
#include <QJsonDocument>
#include <QJsonObject>
#include <algorithm>
#include <cstdio>
#include <cstdlib>
#include <limits>

using namespace NMSDK::portal;
using Error = RecordError;
constexpr Id big = 9007199254740993ULL;
constexpr Id maximum = (std::numeric_limits<Id>::max)();

#define CHECK(expr) do { if (!(expr)) { std::fprintf(stderr, "%s:%d: %s\n", __FILE__, __LINE__, #expr); std::exit(1); } } while (false)

ExperimentRecord sample()
{
    const Control amplitude{"Fig5.Generator", "Amplitude", "1"};
    ExperimentRecord r;
    r.run = {big, maximum, {big + 1, 0}, {big + 2, big + 3},
             Interface::Browser, Execution::Application, ExperimentMode::Interactive, {}};
    r.initial = {"neuron:variant:Fig5", "neuron:publication:2022", "lesson:fig5", "skill:measure",
                 QString(64, 'a'), QString(64, 'b'), {}};
    r.channels = {{big + 4, 8000, {amplitude}, 3200}, {big + 5, 4000, {amplitude}, 1600}};
    r.changes = {
        {maximum, big, big + 4, Actor::Window, amplitude, 1, 0.5, 1600, 0, 0.2},
        {big + 6, big, big + 5, Actor::Browser, amplitude, 1, 0, 0, 0, 0.0},
        {big + 7, big, big + 4, Actor::Browser, amplitude, 0.5, 0, 1600, 1, 0.2}
    };
    return r;
}

QByteArray encoded(const ExperimentRecord& r)
{
    QByteArray json;
    CHECK(writeRecord(r, json) == Error::None);
    return json;
}

void rejects(const QByteArray& json, Error error)
{
    ExperimentRecord out;
    out.run.runId = 83;
    CHECK(readRecord(json, out) == error);
    CHECK(out.run.runId == 83 && out.channels.empty() && out.changes.empty());
}

void rejects(const ExperimentRecord& record, Error error)
{
    QByteArray out("unchanged");
    CHECK(writeRecord(record, out) == error);
    CHECK(out == "unchanged");
}

void roundTrip()
{
    auto input = sample();
    input.channels[0].targetTicks = maximum;
    input.changes.push_back({big + 8, big, big + 4, Actor::Window, input.channels[0].controls[0],
                             0, -0.75, maximum - 1, 0, (maximum - 1) / 8000.0});
    const auto json = encoded(input);
    CHECK(json.contains("\"completedTicks\":\"18446744073709551614\""));
    CHECK(json.contains("\"runId\":\"9007199254740993\""));
    ExperimentRecord out;
    CHECK(readRecord(json, out) == Error::None);
    CHECK(out.run.runId == big && out.run.ownerId == maximum && out.run.project.revision == 0);
    CHECK(out.changes.at(0).commandId == maximum && out.changes.at(3).completedTicks == maximum - 1);
    CHECK(out.changes.at(1).modelTimeSeconds == 0 && out.changes.at(1).accepted == 0);
    CHECK(encoded(out) == json);
    std::reverse(input.channels.begin(), input.channels.end());
    CHECK(validateRecord(input) == Error::None);
    input.run.execution = Execution::Background;
    input.run.initiatedBy = Interface::Window;
    CHECK(readRecord(encoded(input), out) == Error::None);
    CHECK(out.run.execution == Execution::Background && out.run.initiatedBy == Interface::Window);
}

void schema()
{
    const auto original = QJsonDocument::fromJson(encoded(sample())).object();
    auto root = original;
    auto expect = [&](Error error) { rejects(QJsonDocument(root).toJson(), error); };
    rejects("{", Error::Invalid);
    rejects("[]", Error::Invalid);
    root["format"] = "NeuroModeler.Experiment/2";
    expect(Error::UnknownVersion);
    root.remove("format");
    expect(Error::Incomplete);
    root = original;
    auto run = root["run"].toObject();
    run.remove("revision");
    root["run"] = run;
    expect(Error::Incomplete);
    for (const auto& value : QJsonArray{"01", "-1", "+1", " 1", "1e2", "18446744073709551616", 1, false}) {
        run["revision"] = value;
        root["run"] = run;
        expect(Error::Invalid);
    }
    run["revision"] = "0";
    run["mode"] = "unknown";
    root["run"] = run;
    expect(Error::Invalid);
    root = original;
    auto changes = root["changes"].toArray();
    auto event = changes.at(0).toObject();
    event["accepted"] = QJsonValue::Null;
    changes[0] = event;
    root["changes"] = changes;
    expect(Error::Incomplete);
    event["accepted"] = "0";
    changes[0] = event;
    root["changes"] = changes;
    expect(Error::Invalid);
    root["changes"] = QJsonArray{};
    expect(Error::Incomplete);
    root["changes"] = false;
    expect(Error::Invalid);
    auto bad = sample();
    bad.changes[0].accepted = std::numeric_limits<double>::quiet_NaN();
    rejects(bad, Error::Invalid);
    bad = sample();
    bad.channels[0].frequencyHz = std::numeric_limits<double>::infinity();
    rejects(bad, Error::Invalid);
}

void addresses()
{
    auto r = sample();
    r.run.instance.instanceId = 0;
    rejects(r, Error::Invalid);
    r = sample();
    r.channels[1].channelId = r.channels[0].channelId;
    rejects(r, Error::Duplicate);
    r = sample();
    r.channels[0].controls.push_back(r.channels[0].controls[0]);
    rejects(r, Error::Duplicate);
    r = sample();
    auto& e = r.changes[0];
    e.runId = 12;
    rejects(r, Error::WrongTarget);
    e.runId = big;
    e.channelId = 999;
    rejects(r, Error::WrongTarget);
    e.channelId = big + 4;
    e.target.unit = "mV";
    rejects(r, Error::WrongUnit);
    e.target.parameter = "Segments";
    rejects(r, Error::ForbiddenChange);
    e.target = r.channels[0].controls[0];
    e.commandId = r.changes[1].commandId;
    rejects(r, Error::Duplicate);
}

void timeline()
{
    auto r = sample();
    auto& e = r.changes.back();
    e.order = 0;
    rejects(r, Error::InvalidOrder);
    e.order = 2;
    rejects(r, Error::InvalidOrder);
    e.order = 1;
    e.previous = 1;
    rejects(r, Error::InvalidOrder);
    e.previous = 0.5;
    e.modelTimeSeconds = 0.201;
    rejects(r, Error::InvalidOrder);
    e.order = 0;
    e.completedTicks = 1599;
    rejects(r, Error::InvalidOrder);
    e.completedTicks = 1601;
    e.modelTimeSeconds = 0.2;
    rejects(r, Error::InvalidOrder);
    e.modelTimeSeconds = -1;
    rejects(r, Error::Invalid);
    e.modelTimeSeconds = 0.200125;
    CHECK(validateRecord(r) == Error::None);
}

void replay()
{
    auto r = sample();
    r.run.mode = ExperimentMode::Fixed;
    rejects(r, Error::ForbiddenChange);
    r.changes.clear();
    ExperimentRecord out;
    CHECK(readRecord(encoded(r), out) == Error::None);
    r = sample();
    r.run.replayOf = big;
    rejects(r, Error::Invalid);
    r.run.runId = big + 100;
    rejects(r, Error::ForbiddenChange);
    for (auto& e : r.changes) {
        e.runId = r.run.runId;
        e.actor = Actor::Replay;
    }
    CHECK(readRecord(encoded(r), out) == Error::None);
    CHECK(out.run.replayOf == big && out.run.runId != big);
    r.run.replayOf.reset();
    rejects(r, Error::ForbiddenChange);
}

void conditions()
{
    auto input = sample();
    ExperimentRecord out;
    CHECK(readRecord(encoded(input), out) == Error::None && !out.initial.seed && !out.result);
    input.initial.seed = 0;
    CHECK(readRecord(encoded(input), out) == Error::None && out.initial.seed == 0);
    CHECK(out.initial.skill == input.initial.skill && out.initial.publication == input.initial.publication);
    input.initial.experiment = "neuron:publication:2022";
    rejects(input, Error::Invalid);
    input = sample();
    input.initial.lesson.clear();
    rejects(input, Error::Invalid);
    input.initial.skill.clear();
    input.initial.publication.clear();
    CHECK(validateRecord(input) == Error::None);
    input.initial.engineSha256.clear();
    rejects(input, Error::Incomplete);
    input = sample();
    input.initial.snapshotSha256 = QString(64, 'x');
    rejects(input, Error::Invalid);
    input = sample();
    input.channels[0].targetTicks = 1600;
    rejects(input, Error::InvalidOrder);
    input = sample();
    input.changes.front().modelTimeSeconds = 0.000125;
    rejects(input, Error::InvalidOrder);
    auto json = QJsonDocument::fromJson(encoded(sample())).object();
    json.remove("initial");
    rejects(QJsonDocument(json).toJson(), Error::Incomplete);
}

void outcome()
{
    auto input = sample();
    input.result = RunResult{big, Outcome::Completed, {{big + 4, 3200}, {big + 5, 1600}},
                             QString(64, 'c'), {}};
    ExperimentRecord out;
    CHECK(readRecord(encoded(input), out) == Error::None && out.result);
    CHECK(out.result->artifactSha256 == input.result->artifactSha256 && encoded(out) == encoded(input));
    auto& end = *input.result;
    end.runId = 99;
    rejects(input, Error::WrongTarget);
    end.runId = big;
    end.channels[0].completedTicks = 3199;
    rejects(input, Error::Incomplete);
    end.artifactSha256.clear();
    end.outcome = Outcome::Cancelled;
    CHECK(readRecord(encoded(input), out) == Error::None && out.result->outcome == Outcome::Cancelled);
    end.channels[0].completedTicks = 1599;
    rejects(input, Error::InvalidOrder);
    end.channels[0].completedTicks = 1600;
    end.outcome = Outcome::Failed;
    rejects(input, Error::Incomplete);
    end.diagnostic = "Output unavailable";
    CHECK(readRecord(encoded(input), out) == Error::None && out.result->diagnostic == end.diagnostic);
    end.channels[1].channelId = big + 4;
    rejects(input, Error::Duplicate);
    end.channels.pop_back();
    rejects(input, Error::Incomplete);
}

int main(int argc, char** argv)
{
    if (argc != 2) return 2;
    const QByteArray mode(argv[1]);
    if (mode == "RoundTrip") roundTrip();
    else if (mode == "Schema") schema();
    else if (mode == "Addresses") addresses();
    else if (mode == "Timeline") timeline();
    else if (mode == "Replay") replay();
    else if (mode == "Conditions") conditions();
    else if (mode == "Outcome") outcome();
    else return 2;
    std::printf("%s passed (Qt %s)\n", argv[1], qVersion());
    return 0;
}

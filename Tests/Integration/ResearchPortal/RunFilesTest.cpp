#include "RunFiles.h"
#include "DesignerSource.h"

#include <QCoreApplication>
#include <QDir>
#include <QFile>
#include <QFileInfo>
#include <QJsonDocument>
#include <QLockFile>
#include <QTemporaryDir>
#include <QUuid>
#include <QtEndian>
#include <cmath>
#include <cstdio>
#include <cstring>
#include <limits>
#include <stdexcept>

namespace {
using namespace NMSDK::portal;

constexpr Id firstRun = 9007199254740993ULL;
constexpr int rows = 3200, columns = 9, rowBytes = columns * 8, blockBytes = 64 * rowBytes;
static_assert(sizeof(double) == 8 && std::numeric_limits<double>::is_iec559);

void check(bool ok, const char* expression, int line, const QString& error = {})
{
    if (!ok) {
        std::fprintf(stderr, "RunFilesTest.cpp:%d: %s (%s)\n", line, expression, error.toUtf8().constData());
        throw std::runtime_error("RunFiles check failed");
    }
}
#define CHECK(expr) check(bool(expr), #expr, __LINE__)
#define OK(expr) do { error.clear(); const bool ok = (expr); check(ok, #expr, __LINE__, error); } while (false)
#define REJECT(expr) do { error.clear(); const bool ok = (expr); check(!ok && !error.isEmpty(), "reject " #expr, __LINE__, error); } while (false)

QByteArray bytes(const QString& path)
{
    QFile file(path);
    CHECK(file.open(QIODevice::ReadOnly));
    const auto content = file.readAll();
    CHECK(file.error() == QFileDevice::NoError);
    return content;
}

// All mutation paths are below the test's own QTemporaryDir.
void replace(const QString& path, const QByteArray& data)
{
    QFile file(path);
    CHECK(file.open(QIODevice::WriteOnly | QIODevice::Truncate));
    CHECK(file.write(data) == data.size() && file.flush());
}

struct Job {
    QString dir;
    ExperimentRecord record;

    Job(const QTemporaryDir& workspace, const QString& source, Id id, const QJsonObject& captured = {},
        bool interactive = false)
        : dir(workspace.filePath(QString::number(id)))
    {
        record.run = {id, 12, {34, 0}, {56, id + 100}, Interface::Browser,
                      Execution::Background, ExperimentMode::Fixed, {}};
        record.initial.experiment = "neuron:variant:Fig5";
        record.channels = {{firstRun + 300, 8000, {}, rows}};
        if (interactive) {
            record.run.mode = ExperimentMode::Interactive;
            record.channels.front().controls = {{"PGenerator", "Amplitude", "1"}};
        }
        if (!captured.isEmpty()) {
            record.initial.experiment = "project:variant:Fig5";
            record.initial.source = captured;
            record.run.project = {designer::sourceId(captured,"project"),designer::sourceId(captured,"revision")};
            record.channels[0].channelId = designer::sourceId(captured,"channel");
        }
        QString error;
        OK(createJob(dir, source, QCoreApplication::applicationFilePath(), record, error));
        OK(makeWorkingCopy(dir, record, "work", error));
        ExperimentRecord reread;
        OK(readJob(dir, reread, error));
        CHECK(reread.run.runId == id && reread.initial.snapshotSha256 == record.initial.snapshotSha256);
    }

    void verify(Outcome outcome, const QByteArray& trace) const
    {
        QString error;
        RunResult end;
        QByteArray data;
        OK(loadResult(dir, record, end, data, error));
        CHECK(end.outcome == outcome && end.runId == record.run.runId && data == trace);
        CHECK(end.channels.size() == 1 && end.channels.front().channelId == record.channels.front().channelId);
        CHECK(end.channels.front().completedTicks == quint64(trace.size() / rowBytes));
        CHECK(end.artifactSha256 == fileDigest(dir + "/output/manifest.json"));
        if (outcome == Outcome::Failed) CHECK(!end.diagnostic.trimmed().isEmpty());
    }

    QString rejectResult() const
    {
        QString error;
        RunResult end;
        end.runId = 999;
        QByteArray data("unchanged");
        REJECT(loadResult(dir, record, end, data, error));
        CHECK(end.runId == 999 && data == "unchanged");
        return error;
    }
};

QByteArray encoded(double value)
{
    quint64 bits;
    std::memcpy(&bits, &value, sizeof(bits));
    bits = qToLittleEndian(bits);
    return QByteArray(reinterpret_cast<const char*>(&bits), sizeof(bits));
}

// An independently specified shape and clock, with distinct synthetic signals.
QByteArray sampleTrace(QJsonArray* reference = nullptr, double amplitude = 1.0,
                       int first = 800, int second = 2400)
{
    QByteArray data;
    data.reserve(rows * rowBytes);
    for (int tick = 0; tick < rows; ++tick) {
        QJsonArray row;
        const bool pulse = (tick >= first && tick < first + 8) || (tick >= second && tick < second + 8);
        for (int c = 0; c < columns; ++c) {
            const double value = c < 2 ? (tick + c) / 8000.0 :
                                 c == 8 ? (pulse ? amplitude : 0.0) : (c - 2) * 32.0 + tick * 0.125;
            data.append(encoded(value));
            if (reference) row.append(value);
        }
        if (reference) reference->append(row);
    }
    return data;
}

void inputs(const QTemporaryDir& workspace, const QString& source)
{
    QString error;
    const Job job(workspace, source, firstRun);
    const auto& dir = job.dir;
    const auto validation = "validation-" + QUuid::createUuid().toString(QUuid::WithoutBraces);
    OK(makeWorkingCopy(dir, job.record, validation, error));
    REJECT(makeWorkingCopy(dir, job.record, "work", error));
    REJECT(makeWorkingCopy(dir, job.record, "another", error));
    ExperimentRecord loaded;
    OK(loadJob(dir, loaded, error));
    CHECK(loaded.initial.engineSha256 == fileDigest(QCoreApplication::applicationFilePath()));
    CHECK(loaded.initial.snapshotSha256 == fileDigest(dir + "/inputs.json"));
    const auto original = bytes(source + "/Model_00.xml");
    CHECK(bytes(dir + "/" + validation + "/Model_00.xml") == original);

    // Normalized XML is still recognizable. The byte-exact input manifest must differ.
    auto alternate = original;
    if (alternate.contains("\r\n")) alternate.replace("\r\n", "\n");
    else alternate.replace("\n", "\r\n");
    CHECK(alternate != original);
    const auto copy=workspace.filePath("Fig5");
    OK(copyOriginalFig5(source,copy,error));
    CHECK(verifyOriginalFig5(copy));
    // Desktop compatibility is not a relaxation of the server input contract.
    const auto ini=bytes(copy+"/project.ini");
    const auto shared=workspace.filePath("shared.xml");
    OK(atomicWrite(shared,bytes(copy+"/Parameters_00.xml"),error));
    for (const auto& reference : {QByteArray("../shared.xml"),QByteArray("./Parameters_00.xml"),
                                  shared.toUtf8()}) {
        auto changed=ini;
        changed.replace("Parameters_00.xml",reference);
        CHECK(changed!=ini);
        replace(copy+"/project.ini",changed);
        CHECK(!verifyOriginalFig5(copy));
        REJECT(copyOriginalFig5(copy,workspace.filePath("bad-reference"),error));
        CHECK(error=="invalid_source" && !QFileInfo::exists(workspace.filePath("bad-reference")));
        replace(copy+"/project.ini",ini);
        for (const auto* folder : {"work","snapshot"}) {
            const auto path=dir+"/"+folder+"/project.ini";
            const auto originalIni=bytes(path);
            replace(path,changed);
            REJECT(readJob(dir,loaded,error));
            replace(path,originalIni);
            OK(readJob(dir,loaded,error));
        }
    }
    CHECK(verifyOriginalFig5(copy));
    REJECT(copyOriginalFig5(source,copy,error));
    CHECK(error=="storage_failed");
    const auto model=copy+"/Model_00.xml";
    CHECK(bytes(model)==original);
    replace(model,alternate);
    CHECK(verifyOriginalFig5(copy));
    replace(model,alternate+"x");
    CHECK(!verifyOriginalFig5(copy));
    REJECT(copyOriginalFig5(copy,workspace.filePath("rejected"),error));
    CHECK(error=="invalid_source" && !QFileInfo::exists(workspace.filePath("rejected")));
    replace(model,original);
    OK(atomicWrite(copy+"/unexpected.ini","extra",error));
    CHECK(!verifyOriginalFig5(copy));
    CHECK(bytes(source+"/Model_00.xml")==original);
    for (const auto* folder : {"work", "snapshot"}) {
        const auto path = dir + "/" + folder + "/Model_00.xml";
        CHECK(bytes(path) == original);
        replace(path, alternate);
        REJECT(readJob(dir, loaded, error));
        replace(path, original + "x");
        REJECT(readJob(dir, loaded, error));
        replace(path, original);
        OK(readJob(dir, loaded, error));
    }
    CHECK(bytes(source + "/Model_00.xml") == original);
    const auto inputsPath = dir + "/inputs.json";
    const auto manifest = bytes(inputsPath);
    auto inventory = readObject(inputsPath);
    auto files = inventory["files"].toArray();
    CHECK(!files.isEmpty());
    auto first = files.at(0).toObject();
    first["sha256"] = QString(64, '0');
    files[0] = first;
    inventory["files"] = files;
    replace(inputsPath, compact(inventory));
    REJECT(loadJob(dir, loaded, error));
    replace(inputsPath, manifest);
    OK(readJob(dir, loaded, error));

    const QString request = dir + "/request.json";
    const auto originalRequest = bytes(request);
    for (const auto* key : {"snapshotSha256", "engineSha256"}) {
        auto root = readObject(request);
        auto initial = root["initial"].toObject();
        initial[key] = QString(64, '0');
        root["initial"] = initial;
        replace(request, compact(root));
        REJECT(readJob(dir, loaded, error));
        replace(request, originalRequest);
        OK(readJob(dir, loaded, error));
    }

    for (const auto* action : {"pause", "run", "cancel"}) {
        OK(saveControl(dir, job.record, action, "cmd", error));
        CHECK(requestedAction(dir, job.record, error) == action);
    }
    auto foreign = job.record;
    ++foreign.run.instance.instanceId;
    CHECK(requestedAction(dir, foreign, error).isEmpty());
    OK(saveProgress(dir, job.record, 0, "paused", error));
    OK(saveProgress(dir, job.record, 0, "paused", error)); // A paused worker can renew its status.
    CHECK(readObject(dir + "/progress.json")["ticks"].toInt(-1) == 0);
    OK(saveProgress(dir, job.record, 1600, "running", error));
    const auto progress = readObject(dir + "/progress.json");
    CHECK(progress["seconds"].toDouble() == 0.2 && progress["runId"].toString() == QString::number(firstRun));
    REJECT(saveProgress(dir, job.record, rows + 1, "running", error));
    REJECT(saveProgress(dir, job.record, rows, "done", error));
    CHECK(readObject(dir + "/progress.json") == progress);
}

void receipts(const QTemporaryDir& workspace, const QString& source)
{
    QString error;
    const Job job(workspace, source, firstRun), foreign(workspace, source, firstRun + 1);
    QJsonArray reference;
    const auto trace = sampleTrace(&reference);
    const auto receipt = job.dir + "/receipt.json";
    const auto manifest = job.dir + "/output/manifest.json";
    const auto samples = job.dir + "/output/trace.bin";
    OK(saveResult(job.dir, job.record, Outcome::Completed, trace, {}, error));
    job.verify(Outcome::Completed, trace);
    const auto original = bytes(receipt);
    const auto index = bytes(manifest);
    REJECT(saveResult(job.dir, job.record, Outcome::Cancelled, {}, {}, error));
    CHECK(bytes(receipt) == original && bytes(manifest) == index && bytes(samples) == trace);

    OK(saveResult(foreign.dir, foreign.record, Outcome::Completed, trace, {}, error));
    replace(receipt, bytes(foreign.dir + "/receipt.json"));
    replace(manifest, bytes(foreign.dir + "/output/manifest.json"));
    job.rejectResult();
    replace(manifest, index);
    auto doc = QJsonDocument::fromJson(original).object();
    auto result = doc["result"].toObject();
    result["channels"] = QJsonArray{};
    doc["result"] = result;
    replace(receipt, compact(doc));
    job.rejectResult();
    replace(receipt, original);

    replace(samples, trace.left(trace.size() - blockBytes));
    job.rejectResult();
    auto changed = trace;
    changed.replace((rows - 1) * rowBytes + 5 * 8, 8, encoded(42.0)); // IaF.Output[0], not the input.
    replace(samples, changed); // Still finite, same shape and timestamps, wrong bytes.
    job.rejectResult();
    replace(samples, trace);
    auto corrupt = readObject(manifest);
    corrupt["timeUnit"] = "ms";
    replace(manifest, compact(corrupt));
    doc = QJsonDocument::fromJson(original).object();
    result = doc["result"].toObject();
    result["artifactSha256"] = fileDigest(manifest);
    doc["result"] = result;
    replace(receipt, compact(doc));
    job.rejectResult(); // Matching digest alone does not establish a correct manifest.
    replace(manifest, index);
    replace(receipt, original);
    job.verify(Outcome::Completed, trace);

    QJsonObject data;
    bool matches = false;
    const FixedFig5Stimulus expected{1.0};
    OK(browserResult(trace, reference, data, matches, error, expected));
    CHECK(matches && data["kind"].toString() == "run" && data["samples"].toArray() == reference);
    OK(browserResult(changed, reference, data, matches, error, expected));
    CHECK(!matches);
    REJECT(browserResult(trace.left(blockBytes), reference, data, matches, error, expected));
    auto row = reference.at(0).toArray();
    row[0] = QJsonValue::Null; // A missing archive time must not silently equal zero.
    reference[0] = row;
    REJECT(browserResult(trace, reference, data, matches, error, expected));
}

void checkStimulusError(const QString& error, int tick)
{
    check(error.contains(QStringLiteral("PGenerator.Output at tick %1:").arg(tick)) &&
          error.contains("expected") && error.contains("observed"),
          "first incorrect stimulus sample", __LINE__, error);
}

QByteArray withInput(QByteArray trace, int tick, double value)
{
    CHECK(tick >= 0 && (tick + 1) * rowBytes <= trace.size());
    trace.replace(tick * rowBytes + 8 * 8, 8, encoded(value));
    return trace;
}

// Model an internally consistent but scientifically wrong result. The request,
// trace length and both hashes remain valid, so the reader must check the signal.
void replaceWithConsistentHashes(const Job& job, const QByteArray& trace)
{
    const auto path = job.dir + "/output/manifest.json";
    const auto receipt = job.dir + "/receipt.json";
    auto manifest = readObject(path);
    CHECK(manifest["bytes"].toInt(-1) == trace.size());
    replace(job.dir + "/output/trace.bin", trace);
    manifest["traceSha256"] = digest(trace);
    replace(path, compact(manifest));

    ExperimentRecord record;
    CHECK(readRecord(bytes(receipt), record) == RecordError::None && record.result);
    record.result->artifactSha256 = fileDigest(path);
    QByteArray updated;
    CHECK(writeRecord(record, updated) == RecordError::None);
    replace(receipt, updated);
}

void stimulus(const QTemporaryDir& workspace, const QString& source)
{
    QString error;
    QJsonArray reference;
    const auto original = sampleTrace(&reference);
    for (double invalid : {-1.0, -1e-15, std::nextafter(1.0, 2.0),
                           std::numeric_limits<double>::quiet_NaN(), std::numeric_limits<double>::infinity()}) {
        QJsonObject data;
        bool matches = false;
        REJECT(browserResult(original, reference, data, matches, error, FixedFig5Stimulus{invalid}));
        CHECK(error.contains("PGenerator.Amplitude") && data.isEmpty() && !matches);
    }
    for (double amplitude : {0.0, 0.25, 0.5, 1.0}) {
        const FixedFig5Stimulus expected{amplitude};
        const auto trace = sampleTrace(nullptr, amplitude);
        QJsonObject data;
        bool matches = amplitude != 1.0;
        OK(browserResult(trace, reference, data, matches, error, expected));
        CHECK(matches == (amplitude == 1.0));
        const auto samples = data["samples"].toArray();
        CHECK(samples.size() == rows && data["columns"].toArray().at(8).toString() == "PGenerator.Output");
        for (int tick : {799, 800, 807, 808, 2399, 2400, 2407, 2408}) {
            const bool pulse = tick == 800 || tick == 807 || tick == 2400 || tick == 2407;
            const auto actual = samples.at(tick).toArray().at(8);
            CHECK(actual.isDouble() && actual.toDouble() == (pulse ? amplitude : 0.0));
        }

        const auto reject = [&](const QByteArray& bad, int tick) {
            REJECT(browserResult(bad, reference, data, matches, error, expected));
            checkStimulusError(error, tick);
        };
        if (amplitude != 1.0) reject(original, 800);
        // With zero amplitude an omitted or shifted zero pulse is identical.
        if (amplitude != 0.0) {
            reject(sampleTrace(nullptr, amplitude, rows), 800);          // missing first pulse
            reject(sampleTrace(nullptr, amplitude, 801), 800);           // one tick late
            reject(sampleTrace(nullptr, amplitude, 800, 2399), 2399);    // second pulse early
            reject(withInput(trace, 2407, 0.0), 2407);                    // short second pulse
        }
        reject(withInput(trace, 1000, -0.5), 1000);                     // extra stimulus
        const double wrong = amplitude == 0.0 ? 1e-15 : std::nextafter(amplitude, 2.0);
        reject(withInput(trace, 2400, wrong), 2400);
        reject(withInput(trace, rows - 1, 1e-15), rows - 1);            // no tolerance outside pulses
        reject(withInput(trace, 800, std::numeric_limits<double>::quiet_NaN()), 800);
    }

    // The pilot request binds amplitude 1. Interrupt just before and inside
    // both pulses. No reader should demand samples beyond the completed prefix.
    Id id = firstRun;
    for (int count : {800, 801, 2400, 2404, 2408, rows}) {
        const Job job(workspace, source, ++id);
        const auto outcome = count == rows ? Outcome::Completed :
                             count == 2404 ? Outcome::Failed : Outcome::Cancelled;
        const auto diagnostic = outcome == Outcome::Failed ? QStringLiteral("Model stopped") : QString{};
        const auto prefix = original.left(count * rowBytes);
        const int tick = count - 1;
        const auto bad = withInput(prefix, tick, 0.5);
        REJECT(saveResult(job.dir, job.record, outcome, bad, diagnostic, error));
        checkStimulusError(error, tick);
        for (const auto* file : {"/receipt.json", "/output/trace.bin", "/output/manifest.json"})
            CHECK(!QFileInfo::exists(job.dir + file));
        OK(saveResult(job.dir, job.record, outcome, prefix, diagnostic, error));
        job.verify(outcome, prefix);
        replaceWithConsistentHashes(job, bad);
        checkStimulusError(job.rejectResult(), tick);
        replaceWithConsistentHashes(job, prefix);
        job.verify(outcome, prefix);
    }
}

void designerInputs(const QTemporaryDir& workspace, const QString& source)
{
    const auto uuid = [] { return QUuid::createUuid().toString(QUuid::WithoutBraces); };
    QString error;
    Id id = firstRun;
    for (double amplitude : {0.0,0.5,0.7,std::nextafter(1.,0.),1.0}) {
        const QJsonObject captured{{"id","9007199254740993"},{"pid","98"},{"channel",uuid()},
            {"project",uuid()},{"revision",uuid()},{"command",uuid()},{"dirty",true},
            {"amplitude",amplitude},{"modelSha256",digest("model")}};
        const Job job(workspace, source, ++id, captured);
        ExperimentRecord reread;
        OK(readJob(job.dir, reread, error));
        CHECK(designer::sameSource(reread.initial.source,captured));
        CHECK(stimulusFor(reread).amplitude == amplitude && reread.initial.publication.isEmpty());
        const auto inputs = readObject(job.dir + "/inputs.json");
        CHECK(inputs.value("version") == 2 && inputs.value("files").toArray().size() == 5);
        CHECK(designer::sameSource(inputs.value("source").toObject(),captured));
        CHECK(fileDigest(job.dir + "/inputs.json") == reread.initial.snapshotSha256);
        for (const auto* name : {"Model_00.xml", "Parameters_00.xml"}) {
            const auto original = bytes(source + "/" + name);
            auto correct = original;
            CHECK(correct.count(">1</Amplitude>") == 1);
            correct.replace(">1</Amplitude>",">" + QByteArray::number(amplitude,'g',17) + "</Amplitude>");
            for (const auto* folder : {"snapshot","work"}) {
                const auto path = job.dir + "/" + folder + "/" + name;
                CHECK(bytes(path) == correct);
                replace(path,amplitude == 1.0 ? original + "x" : original);
                REJECT(readJob(job.dir,reread,error));
                replace(path,correct);
                OK(readJob(job.dir,reread,error));
            }
        }
        for (const auto* key : {"id","pid","project","revision","channel","command","dirty",
                                "amplitude","modelSha256"}) {
            auto bad = reread;
            bad.initial.source.remove(key);
            CHECK(validateRecord(bad)!=RecordError::None);
        }
        auto bad = reread;
        bad.initial.publication = "neuron:publication:2022";
        CHECK(validateRecord(bad)!=RecordError::None);
        bad = reread;
        bad.initial.experiment = "neuron:variant:Fig5";
        CHECK(validateRecord(bad)!=RecordError::None);
        bad = reread;
        bad.initial.source.insert("revision",uuid());
        CHECK(validateRecord(bad)!=RecordError::None);
        bad = reread;
        bad.initial.source.insert("amplitude",1.01);
        CHECK(validateRecord(bad)!=RecordError::None);
        bad = reread;
        bad.initial.source.insert("modelSha256","invalid");
        CHECK(validateRecord(bad)!=RecordError::None);
        bad = reread;
        bad.initial.source.insert("modelSha256",digest("other"));
        QByteArray alternate;
        CHECK(writeRecord(bad,alternate)==RecordError::None);
        const auto requestPath = job.dir + "/request.json";
        const auto accepted = bytes(requestPath);
        replace(requestPath,alternate);
        REJECT(readJob(job.dir,reread,error));
        replace(requestPath,accepted);
        OK(readJob(job.dir,reread,error));
        const auto trace = sampleTrace(nullptr,amplitude);
        const auto wrong = sampleTrace(nullptr,amplitude == 1.0 ? 0.5 : 1.0);
        REJECT(saveResult(job.dir, reread, Outcome::Completed, wrong, {}, error));
        OK(saveResult(job.dir, reread, Outcome::Completed, trace, {}, error));
        job.verify(Outcome::Completed,trace);
        replaceWithConsistentHashes(job,wrong);
        checkStimulusError(job.rejectResult(),800);
    }
}

void failures(const QTemporaryDir& workspace, const QString& source)
{
    QString error;
    const auto trace = sampleTrace();
    const auto prefix = trace.left(blockBytes);
    const Job early(workspace, source, firstRun);
    REJECT(saveResult(early.dir, early.record, Outcome::Completed, trace.left(trace.size() - blockBytes), {}, error));
    REJECT(saveResult(early.dir, early.record, Outcome::Cancelled, prefix.left(blockBytes - 1), {}, error));
    auto invalid = prefix;
    invalid.replace(8, 8, encoded(1.0));
    REJECT(saveResult(early.dir, early.record, Outcome::Cancelled, invalid, {}, error));
    invalid = prefix;
    invalid.replace(16, 8, encoded(std::numeric_limits<double>::quiet_NaN()));
    REJECT(saveResult(early.dir, early.record, Outcome::Cancelled, invalid, {}, error));
    REJECT(saveResult(early.dir, early.record, Outcome::Failed, prefix, {}, error));
    CHECK(!QFileInfo::exists(early.dir + "/receipt.json"));
    OK(saveResult(early.dir, early.record, Outcome::Failed, prefix, "Model stopped", error));
    early.verify(Outcome::Failed, prefix);

    Id id = firstRun;
    for (const auto& partial : {QByteArray{}, prefix}) {
        const Job cancelled(workspace, source, ++id);
        OK(saveResult(cancelled.dir, cancelled.record, Outcome::Cancelled, partial, {}, error));
        cancelled.verify(Outcome::Cancelled, partial);
        CHECK(QFile::remove(cancelled.dir + "/output/trace.bin"));
        cancelled.rejectResult();
    }

    // Occupied destinations also work on Windows and under elevated test runners.
    for (const auto* blocked : {"/output/trace.bin", "/output/manifest.json", "/receipt.json"}) {
        const Job job(workspace, source, ++id);
        CHECK(QDir().mkdir(job.dir + blocked));
        REJECT(saveResult(job.dir, job.record, Outcome::Completed, trace, {}, error));
        CHECK(QFileInfo(job.dir + blocked).isDir());
        CHECK(!QFileInfo(job.dir + "/receipt.json").isFile());
        job.rejectResult();
    }

    // Simulate process loss after publishing the manifest but before the receipt.
    const Job incomplete(workspace, source, ++id);
    OK(saveResult(incomplete.dir, incomplete.record, Outcome::Completed, trace, {}, error));
    const auto receiptPath = incomplete.dir + "/receipt.json";
    const auto saved = bytes(receiptPath);
    CHECK(QFile::remove(receiptPath));
    CHECK(QFileInfo(incomplete.dir + "/output/manifest.json").isFile());
    incomplete.rejectResult();
    // saveResult checks for an occupied receipt before touching the trace. Exercise
    // the final write separately with the earlier two files already committed.
    CHECK(QDir().mkdir(receiptPath));
    REJECT(atomicWrite(receiptPath, saved, error));
    CHECK(bytes(incomplete.dir + "/output/trace.bin") == trace);
    incomplete.rejectResult();
}

void interactive(const QTemporaryDir& workspace, const QString& source)
{
    QString error;
    const auto exe = QCoreApplication::applicationFilePath();
    const auto amp = Control{"PGenerator", "Amplitude", "1"};
    const auto channel = firstRun + 300;
    for (const int fault : {0, 1, 2, 3}) {
        const auto id = firstRun + 1000 + fault;
        const auto dir = workspace.filePath(QString::number(id));
        ExperimentRecord job;
        job.run = {id, 12, {13, 1}, {14, 15}, Interface::Browser, Execution::Background,
                   ExperimentMode::Interactive, {}};
        job.initial.experiment = "neuron:variant:Fig5";
        job.channels = {{channel, 8000, {amp}, rows}};
        OK(createJob(dir, source, exe, job, error));
        OK(makeWorkingCopy(dir, job, "work", error));
        OK(readJob(dir, job, error));
        auto journal = Fig5Journal::begin(job, 1., error);
        CHECK(journal);
        Fig5Schedule commands{{94, id, channel, Actor::Window, amp, 800, .25},
                              {91, id, channel, Actor::Browser, amp, 800, .75},
                              {92, id, channel, Actor::Window, amp, 801, .5},
                              {93, id, channel, Actor::Browser, amp, 802, .5}};
        Fig5Schedule actual, accepted;
        const auto command = QUuid::createUuid().toString(QUuid::WithoutBraces);
        REJECT(saveControl(dir, job, "pause", command, error));
        OK(saveControl(dir, job, "pause", command, error, &commands));
        CHECK(requestedAction(dir, job, error).isEmpty());
        CHECK(requestedAction(dir, job, error, &actual) == "pause");
        OK(updateSchedule(*journal, accepted, actual, error));
        OK(saveProgress(dir, job, 0, "paused", error, &*journal));
        const auto progress = readObject(dir + "/progress.json");
        CHECK(progress["scheduled"].toInt(-1) == 4 && progress["applied"].toInt(-1) == 0);
        const auto control = dir + "/control.json";
        auto bad = readObject(control);
        bad["requestSha256"] = QString(64, '0');
        replace(control, compact(bad));
        CHECK(requestedAction(dir, job, error, &actual).isEmpty());
        CHECK(actual.size() == 4 && actual.front().commandId == 94);
        OK(saveControl(dir, job, "run", command, error, &commands));

        double level = 1.;
        for (quint64 tick = 0; tick < rows; ++tick) {
            if (tick == 800 && fault == 1) { journal->cancel(); break; }
            const auto write = [&](double value) { level = value; return !(fault == 2 && value == .75); };
            const auto step = [&] { return !(fault == 3 && tick == 800); };
            if (!journal->advance(tick, [&] { return level; }, write, step, error)) {
                CHECK(fault >= 2 && tick == 800 && journal->failed());
                break;
            }
        }
        auto trace = sampleTrace(nullptr, .5);
        for (int i = 800; i <= 807; ++i) trace.replace(i * rowBytes + 64, 8, encoded(.75));
        if (fault) trace.truncate(800 * rowBytes);
        const auto outcome = !fault ? Outcome::Completed : fault == 1 ? Outcome::Cancelled : Outcome::Failed;
        const auto message = journal->failed() ? QStringLiteral("failed at 800") : QString{};
        REJECT(saveResult(dir, job, outcome, trace, message, error));
        if (!fault) REJECT(saveResult(dir, job, Outcome::Cancelled, trace, {}, error, &*journal));
        OK(saveResult(dir, job, outcome, trace, message, error, &*journal));
        RunResult end;
        QByteArray reread;
        ExperimentRecord verified;
        REJECT(loadResult(dir, job, end, reread, error));
        Id unconfirmed = 123;
        OK(loadResult(dir, job, end, reread, error, &commands, &verified, &unconfirmed));
        CHECK(unconfirmed == (fault == 2 ? 91u : 0u));
        const auto receiptPath = dir + "/receipt.json";
        const auto original = bytes(receiptPath);
        auto changed = verified;
        changed.result->diagnostic = QStringLiteral("different diagnostic");
        QByteArray edited;
        CHECK(writeRecord(changed, edited) == RecordError::None);
        replace(receiptPath, edited);
        REJECT(loadResult(dir, job, end, reread, error, &commands, nullptr, &unconfirmed));
        CHECK(unconfirmed == (fault == 2 ? 91u : 0u));
        if (!fault) {
            changed = verified;
            changed.result->outcome = Outcome::Cancelled;
            CHECK(writeRecord(changed, edited) == RecordError::None);
            replace(receiptPath, edited);
            REJECT(loadResult(dir, job, end, reread, error, &commands));
            CHECK(error.contains("already completed"));
        }
        replace(receiptPath, original);
        CHECK(end.outcome == outcome && reread == trace && verified.result);
        CHECK(verified.changes.size() == (fault == 0 ? 4u : static_cast<unsigned>(fault - 1)));
        CHECK(end.channels.front().completedTicks == journal->completedTicks());
        auto manifest = readObject(dir + "/output/manifest.json");
        CHECK(manifest.value("unconfirmed").toString() == (fault == 2 ? "91" : ""));
        auto shortList = commands;
        shortList.pop_back();
        REJECT(loadResult(dir, job, end, reread, error, &shortList));
        if (fault) continue;
        // Forget the invisible fourth event, recompute both nested hashes,
        // and preserve the original schedule and every sample.
        verified.changes.pop_back();
        const auto result = verified.result;
        verified.result.reset();
        QByteArray bytes;
        CHECK(writeRecord(verified, bytes) == RecordError::None);
        manifest.insert("journalSha256", digest(bytes));
        replace(dir + "/output/manifest.json", compact(manifest));
        verified.result = result;
        verified.result->artifactSha256 = digest(compact(manifest));
        CHECK(writeRecord(verified, bytes) == RecordError::None);
        replace(dir + "/receipt.json", bytes);
        REJECT(loadResult(dir, job, end, reread, error, &commands));
        CHECK(error.contains("Missing applied"));
        CHECK(reread == trace && end.outcome == Outcome::Completed);
    }
}
// Exercise the dispatcher and console sides independently on one approved
// primary. No client command may add or remove a replay event.
void queuedReplays(const QTemporaryDir& workspace, const Job& primary, QJsonObject approval,
                   const QByteArray& trace, Id& next)
{
    const auto engine = primary.record.initial.engineSha256;
    const auto uuid = [] { return QUuid::createUuid().toString(QUuid::WithoutBraces); };
    const bool interactive = primary.record.run.mode == ExperimentMode::Interactive;
    const auto originalReceipt = bytes(primary.dir + "/receipt.json");
    QString error;
    enum class Stop { BeforeStart, Partial, Completed, Failed };
    for (const auto stop : {Stop::BeforeStart, Stop::Partial, Stop::Completed, Stop::Failed}) {
        if (!interactive && stop == Stop::Failed) continue;
        const auto id = QString::number(++next);
        const auto dir = workspace.filePath(id);
        approval.insert("version",2);
        approval.insert("runId",id);
        approval.insert("instanceId",QString::number(next + 500));
        const auto pin = digest(compact(approval));
        BackgroundReplay queued, console;
        BackgroundReplayResult result;
        REJECT(createReplay(dir,approval,queued,error));
        REJECT(createQueuedReplay(dir,approval,digest("wrong binary"),queued,error));
        CHECK(!QFileInfo::exists(dir));
        OK(createQueuedReplay(dir,approval,engine,queued,error));
        CHECK(!QFileInfo::exists(dir+"/control.json") && !QFileInfo::exists(dir+"/started"));
        REJECT(createQueuedReplay(dir,approval,engine,queued,error));
        REJECT(loadQueuedReplay(dir,approval,digest("other"),console,error));
        OK(loadQueuedReplay(dir,approval,engine,console,error));
        REJECT(readReplay(dir,approval,console,error));
        REJECT(readPreparedReplay(dir,pin,console,error));
        if (stop == Stop::BeforeStart) {
            {
                QLockFile lock(dir+"/worker.lock");
                CHECK(lock.tryLock(0));
                REJECT(cancelQueuedReplay(dir,approval,engine,error));
            }
            OK(cancelQueuedReplay(dir,approval,engine,error));
            CHECK(!QFileInfo::exists(dir+"/started") && !QFileInfo::exists(dir+"/progress.json"));
            REJECT(cancelQueuedReplay(dir,approval,engine,error));
            OK(loadQueuedReplayResult(dir,approval,engine,result,error));
            CHECK(result.record.result->outcome == Outcome::Cancelled && result.record.changes.empty() &&
                  result.trace.isEmpty() && !result.matches && result.firstDifference.message().isEmpty());
            REJECT(readPreparedReplay(dir,pin,console,error));
            CHECK(bytes(primary.dir+"/receipt.json") == originalReceipt);
            continue;
        }

        const auto& job = queued.job;
        REJECT(saveReplayControl(dir,job,"stimulate",uuid(),error));
        REJECT(saveReplayControl(dir,job,"pause","invalid",error));
        REJECT(saveReplayControl(dir,primary.record,"pause",uuid(),error));
        const auto command = uuid();
        OK(saveReplayControl(dir,job,"pause",command,error));
        const auto file = dir+"/control.json";
        const auto control = readObject(file);
        CHECK(control.size()==7 && control.value("version")==3 && control.value("runId")==id &&
              control.value("command")==command && control.value("requestSha256")==fileDigest(dir+"/request.json"));
        REJECT(readPreparedReplay(dir,digest("wrong approval"),console,error));
        for (const auto* key : {"requestSha256","command","action","runId","instanceId","channelId","schedule"}) {
            auto bad = control;
            bad.insert(key,"0");
            replace(file,compact(bad));
            REJECT(readPreparedReplay(dir,pin,console,error));
        }
        replace(file,compact(control)+" ");
        REJECT(readPreparedReplay(dir,pin,console,error));
        replace(file,compact(control));
        OK(readPreparedReplay(dir,pin,console,error));
        CHECK(replayAction(dir,console,error) == "pause");
        replace(dir+"/started",QByteArray::number(QCoreApplication::applicationPid())+'\n');
        REJECT(cancelQueuedReplay(dir,approval,engine,error));
        REJECT(readPreparedReplay(dir,pin,console,error));
        double level = stimulusFor(job).amplitude;
        auto journal = Fig5Journal::beginReplay(console.original,console.job,level,error);
        CHECK(journal);
        OK(saveReplayProgress(dir,console,0,"paused",*journal,error));
        REJECT(saveReplayProgress(dir,console,1,"running",*journal,error));
        const auto progress = dir+"/progress.json";
        OK(validReplayProgress(queued,readObject(progress),error));
        OK(saveReplayControl(dir,job,"run",uuid(),error));
        CHECK(replayAction(dir,console,error) == "run");
        const bool uncertain = stop == Stop::Failed;
        const int steps = uncertain ? 800 : stop == Stop::Partial ? 802 : rows;
        const auto step = [&](int tick) {
            return journal->advance(tick,[&]{return level;},[&](double value){
                level=value;
                return !uncertain || value!=.75;
            },[]{return true;},error);
        };
        for (int tick=0; tick<steps; ++tick) OK(step(tick));
        OK(saveReplayProgress(dir,console,steps,"running",*journal,error));
        const auto current = readObject(progress);
        BackgroundReplay restarted;
        OK(loadQueuedReplay(dir,approval,engine,restarted,error));
        OK(validReplayProgress(restarted,current,error));
        if (interactive) {
            CHECK(current.value("scheduled")==4 && current.value("applied")==int(journal->record().changes.size()));
            for (const auto* key : {"applied","scheduled","journalSha256","scheduleSha256"}) {
                auto bad = current;
                bad.insert(key,current.value(key).isDouble() ? QJsonValue(1) : QJsonValue(digest("foreign")));
                REJECT(validReplayProgress(restarted,bad,error));
            }
        } else CHECK(!current.contains("scheduled") && !current.contains("applied"));
        auto foreign = current;
        foreign.insert("channelId","2");
        REJECT(validReplayProgress(restarted,foreign,error));
        Outcome outcome = Outcome::Completed;
        if (uncertain) {
            CHECK(!step(steps) && journal->failed() && journal->unconfirmed()==91);
            outcome = Outcome::Failed;
        } else if (stop == Stop::Partial) {
            OK(saveReplayControl(dir,job,"pause",uuid(),error));
            OK(saveReplayProgress(dir,console,steps,"paused",*journal,error));
            OK(saveReplayControl(dir,job,"cancel",uuid(),error));
            CHECK(replayAction(dir,console,error)=="cancel");
            journal->cancel();
            outcome = Outcome::Cancelled;
        }
        const auto partial = trace.left(steps*rowBytes);
        const auto diagnostic = uncertain ? QStringLiteral("unconfirmed write") : QString{};
        OK(saveReplayResult(dir,console,outcome,partial,diagnostic,*journal,result,error));
        CHECK(QFile::remove(progress) && QFile::remove(file));
        // A restart can miss every progress sample. The receipt is sufficient.
        REJECT(loadReplayResult(dir,approval,result,error));
        REJECT(loadQueuedReplayResult(dir,approval,digest("other"),result,error));
        OK(loadQueuedReplayResult(dir,approval,engine,result,error));
        CHECK(result.record.result->outcome == outcome && result.trace == partial &&
              result.matches == (stop == Stop::Completed) && result.firstDifference.message().isEmpty() &&
              result.unconfirmed == (uncertain ? 91 : 0));
        CHECK(result.record.changes.size() == (!interactive ? 0u : uncertain ? 1u : steps==802 ? 3u : 4u));
        CHECK(bytes(primary.dir+"/receipt.json") == originalReceipt);
        REJECT(saveReplayControl(dir,job,"run",uuid(),error));
        REJECT(cancelQueuedReplay(dir,approval,engine,error));
    }
}

void replayFiles(const QTemporaryDir& workspace, const QString& source)
{
    const auto uuid = [] { return QUuid::createUuid().toString(QUuid::WithoutBraces); };
    const QJsonObject captured{{"id","9007199254740993"},{"pid","98"},{"channel",uuid()},
        {"project",uuid()},{"revision",uuid()},{"command",uuid()},{"dirty",true},
        {"amplitude",.5},{"modelSha256",digest("model")}};
    const auto execute = [](Fig5Journal& journal, double level, bool failSecond = false) {
        QString error;
        const auto write = [&](double value) { level = value; return !failSecond || value != .75; };
        for (quint64 tick = 0; tick < rows; ++tick) {
            if (!journal.advance(tick, [&] { return level; }, write, [] { return true; }, error)) {
                CHECK(failSecond && tick == 800 && journal.failed() && journal.unconfirmed() == 91);
                return;
            }
        }
        CHECK(!failSecond && journal.closed() && !journal.failed());
    };
    const auto pin = [](const Job& job, Id next) {
        return QJsonObject{{"version",1},{"runId",QString::number(next)},
            {"replayOf",QString::number(job.record.run.runId)},{"instanceId",QString::number(next+500)},
            {"initiatedBy","window"},{"requestSha256",fileDigest(job.dir+"/request.json")},
            {"receiptSha256",fileDigest(job.dir+"/receipt.json")}};
    };
    QString error;
    Id id = firstRun;
    enum class Case { Fixed, ChangedSignal, Interactive, Empty, Failed };
    for (const auto kind : {Case::Fixed, Case::ChangedSignal, Case::Interactive, Case::Empty, Case::Failed}) {
        const bool changed = kind == Case::ChangedSignal;
        const bool failing = kind == Case::Failed;
        const bool scheduled = kind == Case::Interactive || failing;
        const bool interactiveMode = scheduled || kind == Case::Empty;
        const bool variant = changed || kind == Case::Interactive;
        const auto initial = variant ? .5 : 1.;
        const auto input = workspace.filePath("local-" + QString::number(++id));
        OK(copyOriginalFig5(source, input, error));
        const Job job(workspace, input, id, variant ? captured : QJsonObject{}, interactiveMode);
        const auto channel = job.record.channels.front().channelId;
        const Control control{"PGenerator","Amplitude","1"};
        // The last tick was requested first. Neither submission order nor
        // numeric command order is the order of application.
        Fig5Schedule accepted;
        if (scheduled)
            accepted = {{93,id,channel,Actor::Browser,control,802,.5},
                        {94,id,channel,Actor::Window,control,800,.25},
                        {91,id,channel,Actor::Browser,control,800,.75},
                        {92,id,channel,Actor::Window,control,801,.5}};
        auto trace = sampleTrace(nullptr, scheduled ? .5 : initial);
        if (scheduled)
            for (int i = 800; i <= 807; ++i) trace.replace(i * rowBytes + 64, 8, encoded(.75));
        if (interactiveMode) {
            auto journal = Fig5Journal::begin(job.record, initial, error);
            CHECK(journal);
            for (const auto& event : accepted) CHECK(journal->submit(event) == Fig5Decision::Queued);
            execute(*journal, initial);
            OK(saveResult(job.dir, job.record, Outcome::Completed, trace, {}, error, &*journal));
        } else OK(saveResult(job.dir, job.record, Outcome::Completed, trace, {}, error));
        CHECK(QDir().rename(input, input + "-offline"));
        CHECK(QDir().rename(job.dir + "/work", job.dir + "/spent"));

        const auto dir = workspace.filePath(QString::number(++id));
        auto approval = pin(job, id);
        if (interactiveMode) approval.insert("schedule", encodeSchedule(accepted));
        BackgroundReplay replay;
        const auto refused = [&](QJsonObject bad) {
            REJECT(createReplay(dir, bad, replay, error));
            CHECK(!QFileInfo::exists(dir));
        };
        for (const auto* key : {"requestSha256", "receiptSha256", "runId", "replayOf", "instanceId",
                                 "version", "initiatedBy"}) {
            auto bad = approval;
            bad.remove(key);
            refused(bad);
        }
        for (const auto* key : {"requestSha256", "receiptSha256", "unexpected"}) {
            auto bad = approval;
            bad.insert(key, digest("another"));
            refused(bad);
        }
        auto bad = approval;
        bad.insert("instanceId", QString::number(job.record.run.instance.instanceId));
        refused(bad);
        bad = approval;
        bad.insert("replayOf", approval.value("runId"));
        refused(bad);
        bad = approval;
        if (interactiveMode) bad.remove("schedule");
        else bad.insert("schedule", QJsonArray{});
        refused(bad);
        if (scheduled) {
            auto foreign = accepted;
            foreign.front().actor = Actor::Window;
            bad = approval;
            bad.insert("schedule", encodeSchedule(foreign));
            refused(bad);
            CHECK(error.contains("PGenerator.Amplitude at tick 802, commandId=93"));
            foreign.erase(foreign.begin());
            bad.insert("schedule", encodeSchedule(foreign));
            refused(bad);
            CHECK(error.contains("PGenerator.Amplitude at tick 802, commandId=93"));
        }

        OK(createReplay(dir, approval, replay, error));
        REJECT(createReplay(dir, approval, replay, error));
        CHECK(bytes(dir+"/approval.json") == compact(approval));
        CHECK(bytes(dir+"/inputs.json") == bytes(job.dir+"/inputs.json"));
        CHECK(bytes(dir+"/work/Model_00.xml") == bytes(job.dir+"/snapshot/Model_00.xml"));
        CHECK(!QFileInfo::exists(dir+"/control.json") && !QFileInfo::exists(dir+"/receipt.json"));
        CHECK(replay.job.run.replayOf == job.record.run.runId && replay.job.run.runId == id &&
              replay.job.run.initiatedBy == Interface::Window && replay.job.run.execution == Execution::Background &&
              replay.job.initial.engineSha256 == job.record.initial.engineSha256 &&
              replay.job.initial.snapshotSha256 == job.record.initial.snapshotSha256 &&
              designer::sameSource(replay.job.initial.source, job.record.initial.source));
        ExperimentRecord ordinary;
        REJECT(loadJob(dir, ordinary, error));
        REJECT(saveControl(dir, replay.job, "run", uuid(), error));
        CHECK(requestedAction(dir, replay.job, error).isEmpty() && !error.isEmpty());
        REJECT(saveProgress(dir, replay.job, 0, "running", error));
        for (const auto* name : {"/approval.json", "/request.json", "/inputs.json",
                                 "/snapshot/Parameters_00.xml", "/work/Model_00.xml"}) {
            const auto path = dir + name;
            const auto saved = bytes(path);
            replace(path, saved+" ");
            REJECT(readReplay(dir, approval, replay, error));
            replace(path, saved);
        }
        bad = approval;
        bad.insert("initiatedBy", "browser");
        REJECT(readReplay(dir, bad, replay, error));
        replace(dir+"/control.json", "{}");
        REJECT(readReplay(dir, approval, replay, error));
        CHECK(QFile::remove(dir+"/control.json"));
        OK(readReplay(dir, approval, replay, error));
        replace(dir+"/started", QByteArray::number(QCoreApplication::applicationPid())+'\n');
        REJECT(readReplay(dir, approval, replay, error));
        auto journal = Fig5Journal::beginReplay(replay.original, replay.job, initial, error);
        CHECK(journal && journal->commandCount() == accepted.size());
        execute(*journal, initial, failing);
        if (failing) trace.truncate(800*rowBytes);
        if (changed) trace.replace(23*rowBytes + 2*8, 8, encoded(.75));
        // Working state may change during execution. Frozen inputs must not.
        replace(dir+"/work/Parameters_00.xml", "worker scratch");
        const auto output = failing ? Outcome::Failed : Outcome::Completed;
        const auto diagnostic = failing ? QStringLiteral("unconfirmed write") : QString{};
        BackgroundReplayResult result;
        replace(dir+"/approval.json", compact(bad));
        REJECT(saveReplayResult(dir, replay, output, trace, diagnostic, *journal, result, error));
        CHECK(!QFileInfo::exists(dir+"/receipt.json"));
        replace(dir+"/approval.json", compact(approval));
        OK(saveReplayResult(dir, replay, output, trace, diagnostic, *journal, result, error));
        CHECK(result.record.result && result.record.result->outcome == output && result.trace == trace);
        CHECK(result.matches == (!changed && !failing));
        CHECK(result.firstDifference.message().isEmpty() == !changed);
        if (changed) CHECK(result.firstDifference.tick == 23 && result.firstDifference.signal == "CSNM.Output[0]");
        const auto manifest = readObject(dir+"/output/manifest.json");
        CHECK(manifest.value("version").toInt() == 3 && manifest.value("matches") == result.matches &&
              manifest.value("firstDifference") == result.firstDifference.message());
        if (failing) CHECK(manifest.value("unconfirmed") == "91" && result.record.changes.size() == 1);
        const auto plan = QJsonDocument::fromJson(bytes(dir+"/output/schedule.json"));
        CHECK(plan.isArray() && plan.array().size() == int(accepted.size()));
        if (scheduled) {
            CHECK(plan.array().first().toObject().value("commandId") == "94");
            CHECK(plan.array().last().toObject().value("commandId") == "93");
            for (const auto& event : plan.array()) CHECK(event.toObject().value("actor") == "replay");
        }
        REJECT(saveReplayResult(dir, replay, output, trace, diagnostic, *journal, result, error));
        BackgroundReplayResult reopened;
        REJECT(loadReplayResult(dir, bad, reopened, error));
        OK(loadReplayResult(dir, approval, reopened, error));
        CHECK(reopened.trace == result.trace && reopened.matches == result.matches &&
              reopened.firstDifference.message() == result.firstDifference.message());
        if (changed) {
            // Make the result look like a perfect match, even updating
            // the manifest and receipt. The issued binding must disagree.
            const auto savedReceipt = bytes(dir+"/receipt.json");
            auto forged = manifest;
            forged.insert("traceSha256", digest(replay.originalTrace));
            forged.insert("matches", true);
            forged.insert("firstDifference", "");
            auto altered = readObject(dir+"/receipt.json");
            auto end = altered.value("result").toObject();
            end.insert("artifactSha256", digest(compact(forged)));
            altered.insert("result", end);
            replace(dir+"/output/trace.bin", replay.originalTrace);
            replace(dir+"/output/manifest.json", compact(forged));
            replace(dir+"/receipt.json", compact(altered));
            REJECT(loadReplayResult(dir, approval, reopened, error));
            CHECK(error.contains("issued result") && !reopened.matches);
            replace(dir+"/output/trace.bin", trace);
            replace(dir+"/output/manifest.json", compact(manifest));
            replace(dir+"/receipt.json", savedReceipt);
        }
        for (const auto& path : {dir+"/output/manifest.json", dir+"/output/trace.bin",
                                 dir+"/output/schedule.json", dir+"/receipt.json", dir+"/binding.json",
                                 job.dir+"/receipt.json", job.dir+"/snapshot/Model_00.xml"}) {
            const auto saved = bytes(path);
            replace(path, saved+" ");
            REJECT(loadReplayResult(dir, approval, reopened, error));
            CHECK(reopened.trace == trace);
            replace(path, saved);
        }
        OK(loadReplayResult(dir, approval, reopened, error));
        if (kind == Case::Fixed || kind == Case::Interactive)
            queuedReplays(workspace,job,approval,trace,id);
    }
    // Both originals have valid, self-consistent inputs, receipts and pins.
    // Neither is a completed experiment from this executable.
    for (const bool otherEngine : {false, true}) {
        Job primary(workspace, source, ++id);
        if (otherEngine) {
            primary.dir = workspace.filePath(QString::number(++id));
            primary.record.run.runId = id;
            OK(createJob(primary.dir, source, source + "/README.md", primary.record, error));
            OK(saveResult(primary.dir, primary.record, Outcome::Completed, sampleTrace(), {}, error));
        } else {
            OK(saveResult(primary.dir, primary.record, Outcome::Cancelled, {}, {}, error));
        }
        const auto next = ++id;
        const auto destination = workspace.filePath(QString::number(next));
        BackgroundReplay rejected;
        REJECT(createReplay(destination, pin(primary, next), rejected, error));
        CHECK(!QFileInfo::exists(destination));
    }
}
} // namespace

int main(int argc, char** argv)
{
    QCoreApplication app(argc, argv);
    const auto args = app.arguments();
    if (args.size() != 3) return 2;
    try {
        QTemporaryDir workspace;
        CHECK(workspace.isValid());
        const auto source = QDir(args.at(1)).absolutePath();
        if (args.at(2) == "Inputs") inputs(workspace, source);
        else if (args.at(2) == "Receipts") receipts(workspace, source);
        else if (args.at(2) == "Stimulus") stimulus(workspace, source);
        else if (args.at(2) == "Designer") designerInputs(workspace, source);
        else if (args.at(2) == "Failures") failures(workspace, source);
        else if (args.at(2) == "Interactive") interactive(workspace, source);
        else if (args.at(2) == "Replay") replayFiles(workspace, source);
        else return 2;
    } catch (const std::exception& e) {
        std::fprintf(stderr, "%s\n", e.what());
        return 1;
    }
    std::printf("%s OK (Qt %s)\n", args.at(2).toUtf8().constData(), qVersion());
    return 0;
}

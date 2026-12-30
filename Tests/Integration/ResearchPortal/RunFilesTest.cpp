#include "RunFiles.h"

#include <QCoreApplication>
#include <QDir>
#include <QFile>
#include <QFileInfo>
#include <QJsonDocument>
#include <QTemporaryDir>
#include <QUuid>
#include <QtEndian>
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

    Job(const QTemporaryDir& workspace, const QString& source, Id id)
        : dir(workspace.filePath(QString::number(id)))
    {
        record.run = {id, 12, {34, 0}, {56, id + 100}, Interface::Browser,
                      Execution::Background, ExperimentMode::Fixed, {}};
        record.initial.experiment = "neuron:variant:Fig5";
        record.channels = {{firstRun + 300, 8000, {}, rows}};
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

    void rejectResult() const
    {
        QString error;
        RunResult end;
        end.runId = 999;
        QByteArray data("unchanged");
        REJECT(loadResult(dir, record, end, data, error));
        CHECK(end.runId == 999 && data == "unchanged");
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
QByteArray sampleTrace(QJsonArray* reference = nullptr)
{
    QByteArray data;
    data.reserve(rows * rowBytes);
    for (int tick = 0; tick < rows; ++tick) {
        QJsonArray row;
        for (int c = 0; c < columns; ++c) {
            const double value = c < 2 ? (tick + c) / 8000.0 : (c - 2) * 32.0 + tick * 0.125;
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
    changed.replace(trace.size() - 8, 8, encoded(42.0));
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
    OK(browserResult(trace, reference, data, matches, error));
    CHECK(matches && data["kind"].toString() == "run" && data["samples"].toArray() == reference);
    OK(browserResult(changed, reference, data, matches, error));
    CHECK(!matches);
    REJECT(browserResult(trace.left(blockBytes), reference, data, matches, error));
    auto row = reference.at(0).toArray();
    row[0] = QJsonValue::Null; // A missing archive time must not silently equal zero.
    reference[0] = row;
    REJECT(browserResult(trace, reference, data, matches, error));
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
        else if (args.at(2) == "Failures") failures(workspace, source);
        else return 2;
    } catch (const std::exception& e) {
        std::fprintf(stderr, "%s\n", e.what());
        return 1;
    }
    std::printf("%s OK (Qt %s)\n", args.at(2).toUtf8().constData(), qVersion());
    return 0;
}

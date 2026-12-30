#include "PortalWorker.h"

#include "ExperimentRecord.h"
#include "RunFiles.h"
#include "rdk_cpp_initdll.h"
#include "../ResearchPortal/Fig5Model.h"
#include "Application/UAppCore.h"
#include "Application/UEngineControl.h"
#include "Application/UServerTransportTcp.h"
#include "Application/UProjectDeployer.h"
#include "../../Libraries/Nmsdk-PulseLib/Core/NeuronExperimentSession.h"

#include <QCoreApplication>
#include <QDebug>
#include <QDir>
#include <QElapsedTimer>
#include <QFile>
#include <QLockFile>
#include <QThread>
#include <QtEndian>
#include <algorithm>
#include <array>
#include <cmath>
#include <cstring>
#include <limits>
#include <stdexcept>

namespace NMSDK::portal {
namespace {
constexpr quint64 target = 3200;
constexpr quint64 block = 64;
constexpr double frequency = 8000.;
constexpr std::array<const char*, 9> fields = {
    "t0", "t1", "CSNM.Output[0]", "CSNM.Output[1]", "CSNM.Output[2]",
    "IaF.Output[0]", "IaF.Output[1]", "IaF.Output[2]", "PGenerator.Output"
};
using Columns = std::array<std::size_t, fields.size()>;

Columns selectColumns(const lab::NeuronExperimentResult& result)
{
    Columns columns{};
    const auto& names = result.names;
    for (std::size_t i = 0; i < fields.size(); ++i) {
        const auto found = std::find(names.begin(), names.end(), fields[i]);
        if (found == names.end() || std::find(found + 1, names.end(), fields[i]) != names.end())
            throw std::runtime_error(std::string("Missing or repeated Fig5 column: ") + fields[i]);
        columns[i] = static_cast<std::size_t>(found - names.begin());
    }
    return columns;
}

void appendRow(QByteArray& trace, const lab::NeuronExperimentResult& result,
               const Columns& columns, quint64 tick, FixedFig5Stimulus stimulus)
{
    static_assert(sizeof(double) == 8 && std::numeric_limits<double>::is_iec559);
    if (result.ticks != static_cast<long long>(tick + 1) || result.row.size() != result.names.size())
        throw std::runtime_error("Unexpected Fig5 tick or row width");
    std::array<quint64, fields.size()> row{};
    for (std::size_t i = 0; i < fields.size(); ++i) {
        const double value = result.row.at(columns[i]);
        if (i == fields.size() - 1) {
            QString error;
            if (!stimulus.check(tick,value,error)) throw std::runtime_error(error.toStdString());
        }
        if (!std::isfinite(value))
            throw std::runtime_error("Non-finite Fig5 sample");
        if (i < 2 && std::abs(value - static_cast<double>(tick + i) / frequency) > 1e-12)
            throw std::runtime_error("Unexpected Fig5 model time");
        quint64 bits;
        std::memcpy(&bits, &value, sizeof(bits));
        row[i] = qToLittleEndian(bits);
    }
    // Commit a whole sample only after all nine actual values have passed the checks.
    trace.append(reinterpret_cast<const char*>(row.data()), static_cast<int>(row.size() * sizeof(quint64)));
}

// RDK can catch an exception in a component and still return success to its caller.
// The worker owns a fresh model and environment for this job only.
void checkCalculation()
{
    {
        const auto environment = RDK::GetEnvironmentLock(0);
        if (!environment || !environment->IsInit())
            throw std::runtime_error("Missing or uninitialized Fig5 environment");
        if (environment->HasOperationFailureSince(0))
            throw std::runtime_error(environment->LastOperationFailure().Reason);
    }
    const auto model = RDK::GetModelLock(0);
    if (!model || !model->IsInit())
        throw std::runtime_error("Missing or uninitialized Fig5 model");
    if (model->HasOperationFailureSince(0))
        throw std::runtime_error(model->LastOperationFailure().Reason);
}

Outcome calculate(const QString& dir, const ExperimentRecord& job, QByteArray& trace)
{
    using Core = RDK::UAppCore<RDK::UApplication, RDK::UEngineControl, RDK::UProject,
        RDK::UServerControl, RDK::UTestManager, RDK::URpcDispatcher, RDK::URpcDecoderInternal,
        RDK::URpcDecoderCommon, RDK::UServerTransportTcp, RDK::UProjectDeployer>;
    const auto project = QDir(dir).filePath("work/project.ini");
    const auto executable = QCoreApplication::applicationFilePath().toLocal8Bit();
    if (QString::fromLocal8Bit(project.toLocal8Bit()) != project || !QDir::setCurrent(dir))
        throw std::runtime_error("Cannot use job directory with this console");

    Core core;
    core.application.SetWorkDirectory((dir + '/').toLocal8Bit().constData());
    // The verified snapshot has no console startup file. Use the same defaults on every run.
    if (core.Init(executable.constData(), "snapshot/PortalWorker.ini", (dir + "/EventsLog/").toLocal8Bit().constData(),
                  "PortalWorker", 0, nullptr) != 0 || !core.application.IsInit())
        throw std::runtime_error("Cannot initialize the console");
    core.startProjectName = project.toLocal8Bit().constData();
    core.autoexecLastProjectFlag = core.autoStartProjectFlag = core.serverAutostartFlag = 0;
    if (core.PostInit() != 0 || !core.application.GetProjectOpenFlag() ||
        core.application.GetProjectConfig().NumChannels != 1)
        throw std::runtime_error("Cannot open a single-channel Fig5 project");

    const auto stimulus = stimulusFor(job);
    if (!job.initial.source.isEmpty() &&
        fig5ModelDigest() != job.initial.source.value("modelSha256").toString())
        throw std::runtime_error("Fig5 model differs from the selected Designer revision");

    lab::NeuronExperimentSession session(lab::NeuronExperimentDefinition{});
    session.reset();
    checkCalculation();
    if (session.hz != frequency)
        throw std::runtime_error("Fig5 requires 8000 Hz");
    QString error;
    if (!checkFig5Model(stimulus,error)) throw std::runtime_error(error.toStdString());
    Columns columns{};
    quint64 ticks = 0;
    QString lastState;
    QElapsedTimer sinceProgress;
    while (true) {
        // A request received after the final tick cannot change a completed experiment.
        const auto action = ticks == target ? QStringLiteral("run") : requestedAction(dir, job, error);
        if (action.isEmpty())
            throw std::runtime_error(error.isEmpty() ? "Invalid job control" : error.toUtf8().constData());
        if (action == "cancel" && lastState == "paused") return Outcome::Cancelled;
        const auto state = action == "pause" ? QStringLiteral("paused") : QStringLiteral("running");
        // A paused worker remains available even though its model clock is stationary.
        if (state != lastState || (state == "paused" && sinceProgress.elapsed() >= 2000)) {
            if (!saveProgress(dir, job, ticks, state, error))
                throw std::runtime_error(error.toUtf8().constData());
            lastState = state;
            sinceProgress.start();
        }
        if (ticks == target) return Outcome::Completed;
        if (action == "cancel") return Outcome::Cancelled;
        if (action == "pause") {
            QThread::msleep(30);
            continue;
        }

        const auto stop = std::min(target, ticks + block);
        while (ticks < stop) {
            session.step();
            checkCalculation();
            if (ticks == 0) columns = selectColumns(session.result);
            appendRow(trace, session.result, columns, ticks, stimulus);
            ++ticks;
        }
        lastState.clear(); // Publish the next boundary even when the state has not changed.
    }
}
} // namespace

int runPortalWorker(const QString& directory)
{
    const QDir root(directory);
    if (!root.isAbsolute() || !root.exists()) return 2;
    QLockFile lock(root.filePath("worker.lock"));
    lock.setStaleLockTime(0);
    if (!lock.tryLock(0)) {
        qCritical() << "Cannot acquire portal worker lock.";
        return 64;
    }

    ExperimentRecord job;
    QString error;
    if (!readJob(directory, job, error)) {
        qCritical().noquote() << error;
        return 64;
    }
    if (QFile::exists(root.filePath("receipt.json"))) {
        qCritical() << "This job already has a terminal receipt.";
        return 64;
    }

    QFile marker(root.filePath("started"));
    const auto pid = QByteArray::number(QCoreApplication::applicationPid()) + '\n';
    if (!marker.open(QIODevice::WriteOnly | QIODevice::NewOnly) ||
        marker.write(pid) != pid.size() || !marker.flush()) {
        qCritical() << "Cannot claim portal job:" << marker.errorString();
        return 64;
    }
    marker.close();

    QByteArray trace;
    Outcome outcome = Outcome::Failed;
    QString diagnostic;
    try {
        outcome = calculate(directory, job, trace);
    } catch (const std::exception& ex) {
        diagnostic = QString::fromUtf8(ex.what());
        if (diagnostic.trimmed().isEmpty()) diagnostic = QStringLiteral("Fig5 calculation failed");
    } catch (...) {
        diagnostic = QStringLiteral("Unexpected Fig5 worker failure");
    }

    if (!saveResult(directory, job, outcome, trace, diagnostic, error)) {
        qCritical().noquote() << "Cannot commit portal result:" << error;
        return 65;
    }
    if (outcome == Outcome::Failed) {
        qCritical().noquote() << diagnostic;
        return 66;
    }
    return 0;
}

} // namespace NMSDK::portal

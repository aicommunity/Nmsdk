#include "PortalWorker.h"

#include "ExperimentRecord.h"
#include "RunFiles.h"
#include "rdk_cpp_initdll.h"
#include "../ResearchPortal/CanonicalFig5.h"
#include "../ResearchPortal/Fig5Amplitude.h"
#include "../ResearchPortal/Fig5Segments.h"
#include "Application/UAppCore.h"
#include "Application/UEngineControl.h"
#include "Application/UServerTransportTcp.h"
#include "Application/UProjectDeployer.h"
#include "Engine/UController.h"
#include "Engine/UStorage.h"
#include "../../Libraries/Nmsdk-PulseLib/Core/NeuronExperimentSession.h"

#include <QCoreApplication>
#include <QDebug>
#include <QDir>
#include <QElapsedTimer>
#include <QFile>
#include <QFileInfo>
#include <QJsonDocument>
#include <QLockFile>
#include <QThread>
#include <QtEndian>
#include <algorithm>
#include <array>
#include <cmath>
#include <cstring>
#include <exception>
#include <limits>
#include <optional>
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
using Core = RDK::UAppCore<RDK::UApplication, RDK::UEngineControl, RDK::UProject,
    RDK::UServerControl, RDK::UTestManager, RDK::URpcDispatcher, RDK::URpcDecoderInternal,
    RDK::URpcDecoderCommon, RDK::UServerTransportTcp, RDK::UProjectDeployer>;

QJsonObject registeredClasses()
{
    const auto storage = RDK::GetStorageLock(0);
    if (!storage) throw std::runtime_error("Missing component registry");
    QJsonObject classes;
    for (const char* name : {"NPGenerator", "NArticleNeuron", "UStatisticDoubleMatrix"})
        classes.insert(QString::fromLatin1(name),storage->CheckClass(std::string(name)));
    return classes;
}

// The existing canonical digest also covers all default parameters supplied
// by the linked library. Reverse just CSNM.Ns on owned serialization buffers.
void checkSegments(int ns)
{
    auto model = canonical_fig5::normalized(MModel_SaveComponent(0,""),1.);
    auto parameters = canonical_fig5::normalized(MModel_SaveComponentParameters(0,""),1.);
    if (!replaceFig5SomaCount(model,ns,1) || !replaceFig5SomaCount(parameters,ns,1))
        throw std::runtime_error("Unexpected CSNM.Ns in the loaded Fig5 model or parameters");
    if (digest(model + '\0' + parameters).toLatin1() != canonical_fig5::reference())
        throw std::runtime_error("Loaded Fig5Segments model differs from the approved version");

    const auto active = RDK::GetModelLock(0);
    if (!active) throw std::runtime_error("Missing Fig5Segments model");
    const auto verify = [&](const char* name, int soma, int mode) {
        const auto node = active->GetComponentL(name,true);
        if (!node || !node->IsInit() || node->GetCompClassName() != "NArticleNeuron") return false;
        const auto parameter = [&](const char* key, int expected) {
            const auto field = node->FindProperty(key);
            const auto* value = dynamic_cast<RDK::UVBaseDataProperty<int>*>(field.Get());
            return value && value->GetType() == ::ptPubParameter && !value->IsConnected() &&
                   !value->UsesExternalDataSource() && value->GetData() == expected;
        };
        const auto* valid = node->AccessPropertyData<bool>("ConfigurationValid");
        const auto* channels = node->AccessPropertyData<RDK::MDMatrix<double>>("Channels");
        return valid && *valid && parameter("Ns",soma) && parameter("Nd",0) &&
               parameter("Nsyn",1) && parameter("Mode",mode) && channels &&
               channels->GetRows() == 1 && channels->GetCols() == 2*soma;
    };
    if (!verify("CSNM",ns,3) || !verify("IaF",1,2))
        throw std::runtime_error("Invalid NArticleNeuron configuration after Fig5Segments reset");
}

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
               const Columns& columns, quint64 tick, const Fig5PulseTrace& stimulus)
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

// A model clock can advance even if the container skipped its children.
// The worker owns these four controllers from reset to the end of this run.
class StepObserver final : public RDK::UController {
    RDK::UModuleLifecycleObservation life_;
    quint64 completed_ = 0;
    bool AUpdate() override { ++completed_; return true; }
public:
    bool observe(RDK::UContainer* node)
    {
        if (!node || !node->IsInit()) return false;
        life_ = node->ObserveLifecycle();
        return Link(node) && IsEnabled(true);
    }

    bool valid(quint64 ticks) const
    {
        return Component && life_.IsCurrent() && Component->IsInit() && completed_ == ticks;
    }

    ~StepObserver() override
    {
        // The base destructor unlinks from the component if still present.
        if (Component && !life_.IsAlive()) Component = nullptr;
    }
};

Outcome calculate(const QString& dir, const ExperimentRecord& job, QByteArray& trace,
                  Fig5Journal* journal, const BackgroundReplay* queued)
{
    const bool segments = job.initial.experiment == "project:variant:Fig5Segments";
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
    if (segments) {
        const auto classes = registeredClasses();
        for (auto it = classes.constBegin(); it != classes.constEnd(); ++it)
            if (!it.value().toBool())
                throw std::runtime_error("Missing Fig5 component: " + it.key().toStdString());
    }
    core.startProjectName = project.toLocal8Bit().constData();
    core.autoexecLastProjectFlag = core.autoStartProjectFlag = core.serverAutostartFlag = 0;
    if (core.PostInit() != 0 || !core.application.GetProjectOpenFlag() ||
        core.application.GetProjectConfig().NumChannels != 1)
        throw std::runtime_error("Cannot open a single-channel Fig5 project");
    if (journal || segments) {
        const auto active = QString::fromLocal8Bit(
            (core.application.GetProjectPath() + core.application.GetProjectFileName()).c_str());
        if (core.application.GetNumChannels() != 1 || Core_GetSelectedChannelIndex() != 0 ||
            core.application.GetProjectConfig().ProjectAutoSaveFlag || QFileInfo(active) != QFileInfo(project))
            throw std::runtime_error("Expected a private Fig5 project on channel zero with autosave disabled");
    }

    const auto stimulus = stimulusFor(job);
    if (!segments && !job.initial.source.isEmpty() &&
        fig5ModelDigest() != job.initial.source.value("modelSha256").toString())
        throw std::runtime_error("Fig5 model differs from the selected Designer revision");

    QString error;
    if (journal && !canonicalFig5(stimulus, error))
        throw std::runtime_error(error.toStdString());
    lab::NeuronExperimentSession session(lab::NeuronExperimentDefinition{});
    session.reset();
    checkCalculation();
    if (session.hz != frequency)
        throw std::runtime_error("Fig5 requires 8000 Hz");
    if (!checkFig5Model(stimulus,error)) throw std::runtime_error(error.toStdString());
    if (segments) checkSegments(job.initial.source.value("ns").toInt());
    std::array<StepObserver, 4> components;
    if (journal || segments) {
        if (!fig5ClockAt(0) || !canonical_fig5::bindings())
            throw std::runtime_error("Unexpected Fig5 clock or connections after reset");
        const auto model = RDK::GetModelLock(0);
        constexpr std::array<const char*, 4> names = {"PGenerator", "CSNM", "IaF", "Recorder"};
        for (std::size_t i = 0; i < names.size(); ++i)
            if (!model || !components[i].observe(model->GetComponentL(names[i], true).Get()))
                throw std::runtime_error(std::string("Cannot observe Fig5 component: ") + names[i]);
    }
    auto pulse = Fig5PulseTrace::from(stimulus.amplitude, job, error);
    if (!pulse) throw std::runtime_error(error.toStdString());
    Fig5Schedule accepted;
    Columns columns{};
    quint64 ticks = 0;
    QString lastState;
    QElapsedTimer sinceProgress;
    while (true) {
        // A request received after the final tick cannot change a completed experiment.
        Fig5Schedule incoming;
        // A queue replay can pause or stop. Its verified stimulus plan
        // cannot be extended. A stand-alone replay never reads live controls.
        const auto action = (ticks == target || (job.run.replayOf && !queued)) ? QStringLiteral("run")
            : queued ? replayAction(dir,*queued,error)
                     : requestedAction(dir,job,error,journal ? &incoming : nullptr);
        if (action.isEmpty())
            throw std::runtime_error(error.isEmpty() ? "Invalid job control" : error.toUtf8().constData());
        bool extended = false;
        if (journal && !job.run.replayOf && ticks < target) {
            // Only a previously published pause admits new commands. An
            // extension may arrive with resume, never with a new pause request.
            extended = incoming.size() > accepted.size();
            if (extended && action == "cancel")
                throw std::runtime_error("Cannot add Fig5 commands while cancelling");
            if (extended && lastState != "paused")
                throw std::runtime_error("New Fig5 commands require a confirmed pause");
            if (!updateSchedule(*journal, accepted, incoming, error))
                throw std::runtime_error(error.toStdString());
        }
        if (action == "cancel" && lastState == "paused") return Outcome::Cancelled;
        const auto state = action == "pause" ? QStringLiteral("paused") : QStringLiteral("running");
        // A paused worker remains available even though its model clock is stationary.
        if ((!job.run.replayOf || queued) &&
            (state != lastState || extended || (state == "paused" && sinceProgress.elapsed() >= 2000))) {
            const bool saved = queued ? saveReplayProgress(dir,*queued,ticks,state,*journal,error)
                                      : saveProgress(dir,job,ticks,state,error,journal);
            if (!saved)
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
            const auto prior = journal ? journal->record().changes.size() : 0;
            const auto step = [&] {
                if (journal && journal->record().changes.size() != prior) {
                    // A change during a pulse takes effect at the next rising
                    // edge. Validate the output using all confirmed writes.
                    pulse = Fig5PulseTrace::from(stimulus.amplitude, journal->record(), error);
                    if (!pulse) throw std::runtime_error(error.toStdString());
                }
                session.step();
                checkCalculation();
                if (journal || segments) {
                    const auto expected = journal && !journal->record().changes.empty()
                        ? journal->record().changes.back().accepted : stimulus.amplitude;
                    if (!fig5ClockAt(ticks + 1) || readFig5Amplitude() != expected)
                        throw std::runtime_error("Unexpected Fig5 clock or amplitude after step");
                    for (const auto& component : components)
                        if (!component.valid(ticks + 1))
                            throw std::runtime_error("Fig5 component did not advance exactly once");
                }
                if (ticks == 0) columns = selectColumns(session.result);
                appendRow(trace, session.result, columns, ticks, *pulse);
            };
            if (journal) {
                if (!fig5ClockAt(ticks)) throw std::runtime_error("Discontinuous Fig5 clock before step");
                std::exception_ptr failure;
                const auto advance = [&] {
                    try { step(); return true; }
                    catch (...) { failure = std::current_exception(); return false; }
                };
                if (!journal->advance(ticks, readFig5Amplitude, writeFig5Amplitude, advance, error)) {
                    if (failure) std::rethrow_exception(failure);
                    throw std::runtime_error(error.toStdString());
                }
            } else {
                step();
            }
            ++ticks;
        }
        lastState.clear(); // Publish the next boundary even when the state has not changed.
    }
}

int execute(const QString& directory, const QJsonObject* approval, const QString& approvalSha = {})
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
    BackgroundReplay replay;
    std::optional<Fig5Journal> journal;
    QString error;
    const bool queued = !approvalSha.isEmpty();
    if (approval || queued) {
        const bool ready = queued ? readPreparedReplay(directory,approvalSha,replay,error)
                                  : readReplay(directory,*approval,replay,error);
        if (!ready) {
            qCritical().noquote() << error;
            return 64;
        }
        job = replay.job;
        journal = Fig5Journal::beginReplay(replay.original, job, stimulusFor(job).amplitude, error);
        if (!journal) {
            qCritical().noquote() << error;
            return 64;
        }
    } else if (!readJob(directory, job, error)) {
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
    // Keep confirmed boundary events even if the following sample fails.
    Outcome outcome = Outcome::Failed;
    QString diagnostic;
    try {
        if (!job.run.replayOf && job.run.mode == ExperimentMode::Interactive) {
            journal = Fig5Journal::begin(job, stimulusFor(job).amplitude, error);
            if (!journal) throw std::runtime_error(error.toStdString());
        }
        outcome = calculate(directory, job, trace, journal ? &*journal : nullptr, queued ? &replay : nullptr);
        if (journal && outcome == Outcome::Cancelled) journal->cancel();
    } catch (const std::exception& ex) {
        diagnostic = QString::fromUtf8(ex.what());
        if (diagnostic.trimmed().isEmpty()) diagnostic = QStringLiteral("Fig5 calculation failed");
    } catch (...) {
        diagnostic = QStringLiteral("Unexpected Fig5 worker failure");
    }

    if (job.run.replayOf) {
        BackgroundReplayResult result;
        if (!saveReplayResult(directory, replay, outcome, trace, diagnostic, *journal, result, error) ||
            !(queued ? loadQueuedReplayResult(directory,replay.approval,job.initial.engineSha256,result,error)
                     : loadReplayResult(directory,replay.approval,result,error))) {
            qCritical().noquote() << "Cannot verify the replay result:" << error;
            return 65;
        }
        if (outcome == Outcome::Completed && !result.matches) {
            qCritical().noquote() << result.firstDifference.message();
            return 67;
        }
    } else if (!saveResult(directory, job, outcome, trace, diagnostic, error, journal ? &*journal : nullptr)) {
        qCritical().noquote() << "Cannot commit portal result:" << error;
        return 65;
    }
    if (outcome == Outcome::Failed) {
        qCritical().noquote() << diagnostic;
        return 66;
    }
    return 0;
}

} // namespace

int portalCapabilities(const QString& directory)
{
    const QDir root(directory);
    const QFileInfo location(directory);
    if (!root.isAbsolute() || root.isRoot() || !root.exists() ||
        location.isSymbolicLink() || location.isJunction() || location.isShortcut() ||
        !root.isEmpty(QDir::AllEntries | QDir::Hidden | QDir::System | QDir::NoDotAndDotDot) ||
        QString::fromLocal8Bit(directory.toLocal8Bit()) != directory || !QDir::setCurrent(directory))
        return 2;
    QLockFile lock(root.filePath("capabilities.lock"));
    if (!lock.tryLock(0)) return 64;
    try {
        const auto executable = QCoreApplication::applicationFilePath();
        const auto engine = fileDigest(executable);
        if (engine.isEmpty()) return 64;
        Core core;
        core.application.SetWorkDirectory((directory + '/').toLocal8Bit().constData());
        if (core.Init(executable.toLocal8Bit().constData(),"Capabilities.ini",
                      root.filePath("EventsLog/").toLocal8Bit().constData(),"Capabilities",0,nullptr) ||
            !core.application.IsInit()) return 64;
        core.startProjectName.clear();
        core.autoexecLastProjectFlag = core.autoStartProjectFlag = core.serverAutostartFlag = 0;
        if (core.PostInit() || core.application.GetProjectOpenFlag()) return 64;
        const auto bytes = compact({{"version",1},{"engineSha256",engine},{"classes",registeredClasses()}});
        QFile output(root.filePath("capabilities.json"));
        if (!output.open(QIODevice::WriteOnly | QIODevice::NewOnly) ||
            output.write(bytes) != bytes.size() || !output.flush()) return 65;
        return 0;
    } catch (const std::exception& e) {
        qCritical() << e.what();
        return 64;
    } catch (...) {
        return 64;
    }
}

int runPortalWorker(const QString& directory)
{
    return execute(directory, nullptr);
}

int queuedReplayWorker(const QString& directory, const QString& approvalSha256)
{
    if (approvalSha256.size() != 64) return 2;
    return execute(directory,nullptr,approvalSha256);
}

int replayPortalWorker(const QString& approvalFile)
{
    const QFileInfo file(approvalFile);
    if (!file.isAbsolute()) return 2;
    const auto bytes = readLimited(approvalFile, 65536);
    const auto approval = QJsonDocument::fromJson(bytes).object();
    const auto key = approval.value("runId").toString();
    bool valid = false;
    const auto id = key.toULongLong(&valid);
    if (!valid || !id || key != QString::number(id) || compact(approval) != bytes) {
        qCritical() << "Expected a canonical Fig5 replay approval with a new run ID.";
        return 64;
    }
    const auto directory = file.dir().filePath(key);
    BackgroundReplay prepared;
    QString error;
    if (!createReplay(directory, approval, prepared, error)) {
        qCritical().noquote() << error;
        return 64;
    }
    return execute(directory, &approval);
}

} // namespace NMSDK::portal

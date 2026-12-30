#include "rdk_cpp_initdll.h"
#include "Application/UAppCore.h"
#include "Application/UEngineControl.h"
#include "Application/UServerTransportTcp.h"
#include "Application/UProjectDeployer.h"
#include "Engine/ProjectRevision.h"
#include "Engine/TProjectLoadDiagnostics.h"
#include "../../../App/NeuroModeler/Fig5Recording.h"
#include "../../../App/ResearchPortal/CanonicalFig5.h"
#include "../../../App/ResearchPortal/Fig5Journal.h"
#include "../../../App/ResearchPortal/RunFiles.h"

#include <QCoreApplication>
#include <QDir>
#include <QDirIterator>
#include <QFileInfo>
#include <QMap>
#include <QTemporaryDir>
#include <array>
#include <cmath>
#include <cstdio>
#include <optional>
#include <stdexcept>

namespace {
using namespace NMSDK::portal;
using Core = RDK::UAppCore<RDK::UApplication, RDK::UEngineControl, RDK::UProject,
    RDK::UServerControl, RDK::UTestManager, RDK::URpcDispatcher, RDK::URpcDecoderInternal,
    RDK::URpcDecoderCommon, RDK::UServerTransportTcp, RDK::UProjectDeployer>;

void check(bool valid, const QString& why)
{
    if (!valid) throw std::runtime_error(why.toUtf8().constData());
}

std::string encoded(const QString& path)
{
    const auto bytes = path.toLocal8Bit();
    check(QString::fromLocal8Bit(bytes) == path, "Unrepresentable RDK path");
    return bytes.toStdString();
}

QMap<QString, QString> files(const QString& path)
{
    const QDir root(path);
    QMap<QString, QString> result;
    QDirIterator entries(path, QDir::AllEntries | QDir::Hidden | QDir::System | QDir::NoDotAndDotDot,
                         QDirIterator::Subdirectories);
    while (entries.hasNext()) {
        const auto file = entries.next();
        const auto info = entries.fileInfo();
        check(!info.isSymLink() && !info.isJunction(), "Unexpected linked entry in Fig5");
        const auto hash = info.isDir() ? QStringLiteral("directory") : fileDigest(file);
        check(!hash.isEmpty(), "Cannot fingerprint " + file);
        result.insert(root.relativeFilePath(file), hash);
    }
    return result;
}

// Resolve on every call under the model lock. No pointer outlives the lock,
// and a stimulus does not go through the project's persistent editing commands.
std::optional<double> amplitude(std::optional<double> requested)
{
    const auto model = RDK::GetModelLock(0);
    if (!model || !model->IsInit()) return {};
    const auto node = model->GetComponentL("PGenerator", true);
    if (!node || !node->IsInit() || node->GetCompClassName() != "NPGenerator") return {};
    const auto property = node->FindProperty("Amplitude");
    auto* field = dynamic_cast<RDK::UVBaseDataProperty<double>*>(property.Get());
    if (!field || field->GetType() != ::ptPubParameter || field->IsConnected() ||
        field->UsesExternalDataSource()) return {};
    if (requested) {
        if (!std::isfinite(*requested) || *requested < 0 || *requested > 1) return {};
        field->SetData(*requested);
    }
    return field->GetData();
}

std::optional<double> readAmplitude() { return amplitude(std::nullopt); }
bool writeAmplitude(double value) { return amplitude(value) == value; }

bool clockAt(quint64 tick)
{
    const auto valid = [tick](const auto& part) {
        return part && part->IsInit() && !part->HasOperationFailureSince(0) &&
               part->GetTime().GetTime() == tick * 125 &&
               std::abs(part->GetTime().GetDoubleTime() - tick / 8000.) <= 1e-12;
    };
    if (!valid(RDK::GetEnvironmentLock(0))) return false;
    const auto model = RDK::GetModelLock(0);
    return valid(model) && model->GetTimeStep() == 8000;
}

double step(RDK::UApplication& app, quint64 tick)
{
    if (app.GetEngineControl()->StepModelChannels(0) != RDK::UEngineControl::ModelStepResult::Advanced ||
        !clockAt(tick + 1)) check(false, QStringLiteral("Native step failed at tick %1").arg(tick));
    const auto model = RDK::GetModelLock(0);
    check(model.Get() != nullptr, "Missing model after step");
    const auto node = model->GetComponentL("PGenerator", true);
    check(node && node->GetCompClassName() == "NPGenerator", "Missing generator after step");
    const auto* signal = node->AccessPropertyData<RDK::MDMatrix<double>>("Output");
    check(signal && signal->GetRows() == 1 && signal->GetCols() == 1 && signal->GetSize() == 1,
          "Invalid PGenerator.Output");
    return (*signal)(0, 0);
}

void calculate(RDK::UApplication& app, const ExperimentRecord& initial, const Fig5Recording& recording)
{
    QString error;
    check(clockAt(0) && writeAmplitude(1.) && readAmplitude() == 1., "Initial amplitude or clock");
    auto journal = Fig5Journal::begin(initial, 1., error);
    check(journal.has_value(), error);
    struct Change { Id id; Actor actor; quint64 tick, order; double previous, accepted; };
    // The two command IDs at tick 800 deliberately oppose the submission order.
    constexpr std::array<Change, 4> expected{{
        {94, Actor::Window,  800, 0, 1.,   0.25},
        {91, Actor::Browser, 800, 1, 0.25, 0.75},
        {92, Actor::Window,  801, 0, 0.75, 0.5},
        {93, Actor::Browser, 802, 0, 0.5,  0.5}
    }};
    const auto& channel = initial.channels.front();
    for (const auto& e : expected) {
        const Fig5Command cmd{e.id, initial.run.runId, channel.channelId, e.actor,
                              channel.controls.front(), e.tick, e.accepted};
        check(journal->submit(cmd) == Fig5Decision::Queued && !journal->receipt(e.id),
              "Unexpected receipt before the native write");
    }

    std::array<double, 3200> samples{};
    std::size_t written = 0;
    for (quint64 tick = 0; tick < samples.size(); ++tick) {
        const auto apply = [&](double value) {
            if (written >= expected.size()) return false;
            const auto& e = expected[written];
            if (tick != e.tick || value != e.accepted || readAmplitude() != e.previous ||
                !writeAmplitude(value)) return false;
            ++written; // Includes the explicit 0.5 -> 0.5 call.
            return true;
        };
        check(recording.current(), "Recorder isolation lost");
        const auto advance = [&] {
            samples[tick] = step(app, tick);
            return true;
        };
        if (!journal->advance(tick, readAmplitude, apply, advance, error)) check(false, error);
        if (journal->record().changes.size() != written ||
            (written < expected.size() && expected[written].tick <= tick) ||
            readAmplitude() != (tick < 800 ? 1. : tick == 800 ? 0.75 : 0.5))
            check(false, QStringLiteral("Unapplied change at tick %1").arg(tick));
        const double wanted = tick >= 800 && tick <= 807 ? 0.75 :
                              tick >= 2400 && tick <= 2407 ? 0.5 : 0.;
        if (samples[tick] != wanted)
            check(false, QStringLiteral("PGenerator.Output at tick %1: expected %2, observed %3")
                         .arg(tick).arg(wanted, 0, 'g', 17).arg(samples[tick], 0, 'g', 17));
    }
    check(!journal->failed() && journal->closed() && journal->completedTicks() == samples.size() &&
          written == expected.size(), "Incomplete native journal");
    for (const auto& e : expected) {
        const auto* event = journal->receipt(e.id);
        check(event && event->commandId == e.id && event->actor == e.actor &&
              event->completedTicks == e.tick && event->order == e.order &&
              event->modelTimeSeconds == e.tick / 8000. &&
              event->previous == e.previous && event->accepted == e.accepted, "Incorrect native receipt");
        std::printf("tick=%llu order=%llu PGenerator.Amplitude=%g -> %g\n",
                    static_cast<unsigned long long>(e.tick), static_cast<unsigned long long>(e.order),
                    event->previous, event->accepted);
    }
    const auto trace = Fig5PulseTrace::from(1., journal->record(), error);
    check(trace.has_value(), error);
    for (quint64 tick = 0; tick < samples.size(); ++tick)
        if (!trace->check(tick, samples[tick], error)) check(false, error);
    QByteArray json, values;
    check(writeRecord(journal->record(), json) == RecordError::None, "Cannot serialize native journal");
    for (double value : samples) values.append(value == 0. ? '0' : value == 0.75 ? 'A' : 'B');
    std::printf("Fig5JournalRecord %s\nFig5Samples %s\n", json.constData(), values.constData());
}

void exercise(const QString& input, const QTemporaryDir& workspace)
{
    // Use a private fixed request solely to obtain the verified bytes and
    // their manifest. The distinct interactive experiment stays in memory.
    const auto exe = QCoreApplication::applicationFilePath();
    const auto frozen = workspace.filePath("1");
    ExperimentRecord approved;
    approved.run = {1, 2, {5, 1}, {3, 4}, Interface::Window, Execution::Background, ExperimentMode::Fixed, {}};
    approved.initial.experiment = "neuron:variant:Fig5";
    approved.channels = {{1, 8000., {}, 3200}};
    QString error;
    if (!createJob(frozen, input, exe, approved, error) ||
        !makeWorkingCopy(frozen, approved, "work", error) || !readJob(frozen, approved, error)) check(false, error);
    auto initial = approved;
    initial.run.runId = 6;
    initial.run.execution = Execution::Application;
    initial.run.mode = ExperimentMode::Interactive;
    initial.channels.front().controls = {{"PGenerator", "Amplitude", "1"}};

    Core core;
    auto& app = core.application;
    app.SetWorkDirectory(encoded(workspace.path() + '/'));
    check(core.Init(encoded(exe), encoded(workspace.filePath("Fixture.ini")),
                    encoded(workspace.filePath("EventsLog/")), "Fig5NativePulse", 0, nullptr) == 0 &&
          app.IsInit(), "Cannot initialize RDK");
    core.startProjectName.clear();
    core.autoexecLastProjectFlag = core.autoStartProjectFlag = core.serverAutostartFlag = 0;
    check(core.PostInit() == 0 && !app.GetProjectOpenFlag(), "Unexpected project at startup");
    const auto project = frozen + "/work";
    RDK::TProjectLoadDiagnostics report;
    check(app.OpenProject(encoded(project + "/project.ini"), &report) && app.GetProjectOpenFlag() &&
          report.isValid && report.channelsLoaded == 1 && report.errors.empty() && report.missingFiles.empty() &&
          app.GetNumChannels() == 1 && Core_GetSelectedChannelIndex() == 0 &&
          !app.GetProjectConfig().ProjectAutoSaveFlag, "Cannot open the private Fig5");
    const auto active = QString::fromLocal8Bit((app.GetProjectPath() + app.GetProjectFileName()).c_str());
    check(QFileInfo(active) == QFileInfo(project + "/project.ini"), "Wrong active Fig5 project");
    if (!canonicalFig5({1.}, error)) check(false, error);
    const auto signature = fig5ModelDigest();
    const auto opening = RDK::ProjectRevision::opening();
    const auto edits = RDK::ProjectRevision::edits();
    const auto logs = files(project + "/StatisticLog");
    Fig5Recording recording;
    if (!recording.begin(app, error)) check(false, error);
    app.ResetChannel(0);
    calculate(app, initial, recording);
    check(writeAmplitude(1.) && readAmplitude() == 1., "Cannot restore the initial amplitude");
    if (!recording.finish(error)) check(false, error);
    check(!signature.isEmpty() && signature == fig5ModelDigest() && opening == RDK::ProjectRevision::opening() &&
          edits == RDK::ProjectRevision::edits(), "Changed project signature or revision");
    check(app.CloseProject() && !app.GetProjectOpenFlag(), "Cannot close Fig5");
    check(files(project + "/StatisticLog") == logs && !QFileInfo::exists(project + "/History.xml"),
          "Unexpected persisted recording or save");
    if (!loadJob(frozen, approved, error)) check(false, error);
    for (const auto* name : {"project.ini", "README.md", "Interface.xml", "Model_00.xml", "Parameters_00.xml"})
        check(fileDigest(project + "/" + name) == fileDigest(frozen + "/snapshot/" + name),
              "Changed project input " + QString::fromLatin1(name));
}
} // namespace

int main(int argc, char** argv)
{
    QCoreApplication app(argc, argv);
    const auto args = app.arguments();
    if (args.size() != 2 || !QDir::isAbsolutePath(args[1])) return 2;
    const auto previous = QDir::currentPath();
    QTemporaryDir workspace;
    if (!workspace.isValid() || !QDir::setCurrent(workspace.path())) return 2;
    try {
        const auto original = files(args[1]);
        exercise(args[1], workspace);
        check(files(args[1]) == original, "Fig5 source directory changed");
        check(QDir::setCurrent(previous), "Cannot restore working directory");
        std::printf("Fig5NativePulseTest passed: 4 writes, 3200 ticks (Qt %s)\n", qVersion());
        return 0;
    } catch (const std::exception& e) {
        std::fprintf(stderr, "%s\n", e.what());
    } catch (...) {
        std::fprintf(stderr, "Unexpected RDK exception\n");
    }
    QDir::setCurrent(previous);
    return 1;
}

#include "rdk_cpp_initdll.h"
#include "Application/UAppCore.h"
#include "Application/UEngineControl.h"
#include "Application/UServerTransportTcp.h"
#include "Application/UProjectDeployer.h"
#include "Application/ProjectDisk.h"
#include "Application/ProjectFileSet.h"
#include "Application/ProjectSettingsOutput.h"
#include "Application/VerifiedSave.h"
#include "../../../App/ResearchPortal/Fig5Model.h"
#include "Engine/ProjectRevision.h"
#include "Engine/TProjectLoadDiagnostics.h"
#include "Engine/UGlogMirrorSink.h"
#include "../../../Libraries/Nmsdk-PulseLib/Core/NeuronExperimentSession.h"

#include <QCoreApplication>
#include <QDebug>
#include <QDir>
#include <QDirIterator>
#include <QElapsedTimer>
#include <QFile>
#include <QFileInfo>
#include <QMap>
#include <QSettings>
#include <QTemporaryDir>
#include <QThread>
#include <QCryptographicHash>
#include <QtEndian>
#include <cstring>
#include <algorithm>
#include <array>
#include <cmath>
#include <map>
#include <set>
#include <stdexcept>

namespace {
using Core = RDK::UAppCore<RDK::UApplication, RDK::UEngineControl, RDK::UProject,
    RDK::UServerControl, RDK::UTestManager, RDK::URpcDispatcher, RDK::URpcDecoderInternal,
    RDK::URpcDecoderCommon, RDK::UServerTransportTcp, RDK::UProjectDeployer>;
using Tree = QMap<QString, QByteArray>;
const QString attachment = QStringLiteral("notes/raw/input.bin");

void check(bool ok, const QString& message)
{
    if (!ok) throw std::runtime_error(message.toUtf8().constData());
}

std::string encoded(const QString& path)
{
    const auto bytes = path.toLocal8Bit();
    check(QString::fromLocal8Bit(bytes) == path, "Path cannot be represented by RDK: " + path);
    return bytes.toStdString();
}

void writeNew(const QString& path, const QByteArray& data)
{
    QFile file(path);
    check(QDir().mkpath(QFileInfo(path).absolutePath()) && file.open(QIODevice::NewOnly | QIODevice::WriteOnly)
          && file.write(data) == data.size() && file.flush(), "Cannot write fixture: " + path);
}

Tree tree(const QString& root)
{
    Tree result;
    const QDir base(root);
    check(base.exists(), "Directory missing: " + root);
    QDirIterator entries(root, QDir::AllEntries | QDir::NoDotAndDotDot | QDir::Hidden | QDir::System,
                         QDirIterator::Subdirectories);
    while (entries.hasNext()) {
        const auto path = entries.next();
        const auto relative = base.relativeFilePath(path);
        check(!entries.fileInfo().isSymLink(), "Unexpected linked entry: " + path);
        if (entries.fileInfo().isDir()) {
            result.insert(relative + '/', QByteArray());
        } else {
            QFile file(path);
            check(file.open(QIODevice::ReadOnly), "Cannot read: " + path);
            result.insert(relative, file.readAll());
            check(file.error() == QFile::NoError, "Read failed: " + path);
        }
    }
    return result;
}

void unchanged(const QString& root, const Tree& before)
{
    const auto after = tree(root);
    for (auto it = before.cbegin(); it != before.cend(); ++it)
        check(after.contains(it.key()) && after.value(it.key()) == it.value(),
              "Removed or changed: " + root + '/' + it.key());
    check(after.size() == before.size(), "Unexpected entries in " + root);
}

void openFig5(RDK::UApplication& app, const QString& path)
{
    RDK::TProjectLoadDiagnostics report;
    check(app.OpenProject(encoded(path), &report) && app.GetProjectOpenFlag() && report.isValid
          && report.errors.empty() && report.missingFiles.empty() && report.channelsLoaded == 1
          && app.GetNumChannels() == 1 && !app.GetProjectConfig().ProjectAutoSaveFlag,
          "Fig5 did not open cleanly with autosave disabled: " + path);
    const auto active = QString::fromLocal8Bit((app.GetProjectPath() + app.GetProjectFileName()).c_str());
    check(QFileInfo(active) == QFileInfo(path), "Wrong active project: " + active);
}

void checkDiagram(double expectedAmplitude)
{
    const auto model = RDK::GetModelLock<RDK::UNet>(0);
    check(model && model->GetNumComponents() == 4, "Expected four components in Fig5");
    std::map<std::string, std::array<double, 3>> positions;
    for (int i = 0; i < model->GetNumComponents(); ++i) {
        const auto node = model->GetComponentByIndex(i);
        check(node.Get() != nullptr, "Missing component");
        const auto& xyz = node->GetCoord();
        positions[node->GetName()] = {xyz(0), xyz(1), xyz(2)};
        if (node->GetName() == "PGenerator") {
            const auto* amplitude = node->AccessPropertyData<double>("Amplitude");
            check(amplitude && *amplitude == expectedAmplitude, "Unexpected PGenerator.Amplitude");
        }
    }
    const decltype(positions) expected{{"PGenerator", {4,7,0}}, {"IaF", {18,4,1}},
                                        {"CSNM", {18,10,1}}, {"Recorder", {32,7,2}}};
    check(positions == expected, "Fig5 component names or positions changed");

    RDK::UStringLinksList links;
    model->GetLinks(links, model.Get());
    std::multiset<std::string> actual;
    for (int i = 0; i < links.size(); ++i) {
        const auto& link = links.GetData()[i];
        for (const auto& dest : link.Connector)
            actual.insert(link.Item.Id + "." + link.Item.Name + "->" + dest.Id + "." + dest.Name);
    }
    check(actual == std::multiset<std::string>{
        "PGenerator.Output->IaF.Input", "PGenerator.Output->CSNM.Input",
        "PGenerator.Output->Recorder.InputMatrixData", "IaF.Output->Recorder.InputMatrixData",
        "CSNM.Output->Recorder.InputMatrixData"}, "Fig5 connections changed");
}

std::string interfaceXml(const RDK::UApplication& app)
{
    std::string xml;
    check(app.GetInterfaceXml().Save(xml, false)
          && xml.find("UGEngineControllWidget.UWatch.tab_1") != std::string::npos
          && xml.find("UGEngineControllWidget.UWatch.tab_2") != std::string::npos,
          "Missing original Watch tabs");
    return xml;
}

void checkSavedAmplitude(const QString& path, const char* root, double expected = 0.5)
{
    // On reopen the parameter file can override the model. Check each independently.
    RDK::USerStorageXML xml;
    check(xml.LoadFromFile(encoded(path), root) && xml.SelectNode(0)
          && xml.SelectNode("Components") && xml.SelectNode("PGenerator")
          && xml.SelectNode("Parameters") && xml.ReadFloat("Amplitude", -1.) == expected,
          "Unsaved generator amplitude in " + path);
}

void checkPulses(double amplitude = 0.5)
{
    NMSDK::lab::NeuronExperimentSession session(NMSDK::lab::NeuronExperimentDefinition{});
    session.reset();
    check(session.hz == 8000., "Wrong Fig5 clock");
    QString diagnostic;
    check(NMSDK::portal::checkFig5Model({amplitude}, diagnostic), diagnostic);
    const auto& data = session.result;
    std::size_t column = 0;
    // Independent of the dispatcher's XML substitution and trace writer.
    // These are the six responses from a saved and reopened native project.
    const std::array<std::string,6> signalsToRead{
        "CSNM.Output[0]", "CSNM.Output[1]", "CSNM.Output[2]",
        "IaF.Output[0]", "IaF.Output[1]", "IaF.Output[2]"};
    std::array<std::size_t,6> indices{};
    QByteArray responses;
    for (int tick = 0; tick < 3200; ++tick) {
        session.step();
        if (tick == 0) {
            const auto& names = data.names;
            check(std::count(names.begin(), names.end(), "PGenerator.Output") == 1,
                  "Missing or ambiguous generator output");
            column = std::find(names.begin(), names.end(), "PGenerator.Output") - names.begin();
            for (std::size_t i = 0; i < indices.size(); ++i) {
                const auto& signal = signalsToRead[i];
                check(std::count(names.begin(),names.end(),signal)==1, "Missing or ambiguous neuron output");
                indices[i] = std::find(names.begin(),names.end(),signal) - names.begin();
            }
        }
        check(data.ticks == tick + 1 && data.row.size() == data.names.size()
              && std::abs(data.row.at(0) - tick / 8000.) < 1e-12
              && std::abs(data.row.at(1) - (tick + 1) / 8000.) < 1e-12,
              "Incorrect model time at tick " + QString::number(tick));
        for (const auto index : indices) {
            const auto value = data.row.at(index);
            check(std::isfinite(value),"Non-finite neuron output");
            quint64 bits = 0;
            static_assert(sizeof(value) == sizeof(bits));
            std::memcpy(&bits,&value,sizeof(bits));
            bits = qToLittleEndian(bits);
            responses.append(reinterpret_cast<const char*>(&bits),sizeof(bits));
        }
        // Fig5 uses a 100 ms delay, a 200 ms period and a 1 ms pulse width.
        const bool pulse = (tick >= 800 && tick < 808) || (tick >= 2400 && tick < 2408);
        check(data.row.at(column) == (pulse ? amplitude : 0.0),
              "Incorrect saved stimulus at tick " + QString::number(tick));
        QString error;
        const bool accepted=NMSDK::portal::FixedFig5Stimulus{amplitude}.check(tick,data.row.at(column),error);
        check(accepted, error);
        if (pulse && amplitude != 1.0)
            check(!NMSDK::portal::publishedFig5.check(tick,data.row.at(column),error),
                  "A modified stimulus was accepted as the original Fig5 input");
    }
    {
        const auto env = RDK::GetEnvironmentLock(0);
        check(env && !env->HasOperationFailureSince(0), "Fig5 environment reported an operation failure");
    }
    const auto model = RDK::GetModelLock(0);
    check(model && !model->HasOperationFailureSince(0), "Fig5 model reported an operation failure");
    if (amplitude == 0.5) {
        const auto fingerprint = QCryptographicHash::hash(responses,QCryptographicHash::Sha256).toHex();
        qInfo().noquote() << "Fig5 native half-amplitude responses" << fingerprint;
        check(fingerprint == "bf274e41f31163cf9c2dae42a43330c70ad7c168dd2456a53758c53c76d3feaf",
              "Unexpected native Fig5 responses at half amplitude");
    }
}

void initialize(Core& core, const QTemporaryDir& work)
{
    auto& app = core.application;
    app.SetWorkDirectory(encoded(work.path() + '/'));
    check(core.Init(encoded(QCoreApplication::applicationFilePath()), encoded(work.filePath("CopyTest.ini")),
                    encoded(work.filePath("EventsLog/")), "CopyTest", 0, nullptr) == 0 && app.IsInit(),
          "Cannot initialize RDK");
    core.startProjectName.clear();
    core.autoexecLastProjectFlag = core.autoStartProjectFlag = core.serverAutostartFlag = 0;
    check(core.PostInit() == 0 && !app.GetProjectOpenFlag(), "Unexpected startup project");
}

// Reopen the private copy so that rollback has to restore an existing history.
// The console has no live Designer controller. Only copy regenerates Interface.xml.
void verifiedWrites(RDK::UApplication& app, const QString& projects, const QString& source)
{
    namespace files = RDK::project_files;
    namespace fs = std::filesystem;
    const auto copy = projects + "/verified";
    const auto nested = projects + "/nested";
    openFig5(app, source + "/project.ini");
    checkDiagram(0.5);
    auto config = app.GetProjectConfig();
    config.MTUpdateInterfaceInterval = 79;
    config.ProjectDescription = "Verified Fig5\n";
    check(app.SetProjectConfig(config) &&
          MModel_SetComponentPropertyValue(0, "PGenerator", "Amplitude", "0.25") == RDK_SUCCESS,
          "Cannot prepare pending changes for review");
    RDK::UGlogMirrorSink::Instance().Disable();
    const auto liveXml = [&] {
        std::string bytes;
        check(app.GetProjectXml().Save(bytes, false) && !bytes.empty(), "Missing project XML");
        return bytes;
    };
    const auto project = liveXml(), layout = interfaceXml(app), path = app.GetProjectPath();
    const auto opening = RDK::ProjectRevision::opening(), edits = RDK::ProjectRevision::edits();
    const auto pending = [&] {
        check(app.GetProjectOpenFlag() && app.GetProjectPath() == path &&
              app.GetProjectFileName() == "project.ini" && app.GetProjectConfig() == config &&
              Core_GetSelectedChannelIndex() == 0 && liveXml() == project && interfaceXml(app) == layout &&
              RDK::ProjectRevision::opening() == opening && RDK::ProjectRevision::edits() == edits,
              "Unaccepted project XML or revision leaked into the active session");
        checkDiagram(0.25);
    };
    const auto before = tree(projects), original = tree(source);
    enum class Review { Reject, Throw, Unexpected, Accept };
    const auto attempt = [&](bool copying, Review review) {
        const auto folder = copying ? copy : source;
        int calls = 0;
        bool inspected = false, enteredNested = false;
        const files::SaveReview verify = [&](const RDK::TProjectConfig& actual,
                                            const std::vector<fs::path>& paths) {
            ++calls;
            pending();
            const auto root = fs::canonical(encoded(folder));
            check(actual.MTUpdateInterfaceInterval == 79 && actual.ProjectDescription == config.ProjectDescription &&
                  !paths.empty() && paths.front() == root / "project.ini" &&
                  fs::is_regular_file(root / ".rdk-save.pending"), "Review outside the transaction");
            std::set<std::string> expected{"project.ini", "README.md", "Model_00.xml", "Parameters_00.xml", "History.xml"};
            if (copying) expected.insert("Interface.xml");
            for (const auto& file : paths)
                check(file.is_absolute() && file.parent_path() == root && fs::is_regular_file(file) &&
                      expected.erase(file.filename().string()) == 1, "Unexpected or repeated document in review");
            check(expected.empty(), "Missing reviewed document");
            checkSavedAmplitude(folder + "/Model_00.xml", "Save", 0.25);
            checkSavedAmplitude(folder + "/Parameters_00.xml", "SaveProperties", 0.25);
            RDK::USerStorageXML xml, history;
            check(xml.LoadFromFile(encoded(folder + "/project.ini"), "Project") && xml.SelectNode("General") &&
                  xml.ReadInteger("MTUpdateInterfaceInterval", -1) == 79 &&
                  history.LoadFromFile(encoded(folder + "/History.xml"), "History") &&
                  history.GetNodeAttribute("Size") == "2" && history.GetNumNodes() == 2,
                  "Review did not see the complete new generation");
            const files::SaveReview inner = [&](const auto&, const auto&) { enteredNested = true; return true; };
            check(!files::saveVerified(app, inner) &&
                  !files::copyVerified(app, encoded(nested + "/project.ini"), inner),
                  "Nested verified save accepted");
            inspected = true;
            if (review == Review::Throw) throw std::runtime_error("Simulated verification exception");
            if (review == Review::Unexpected) throw Review::Unexpected;
            return review == Review::Accept;
        };
        const bool ok = copying ? files::copyVerified(app, encoded(copy + "/project.ini"), verify)
                                : files::saveVerified(app, verify);
        check(calls == 1 && inspected && !enteredNested && !QFileInfo::exists(nested) &&
              !files::SettingsOutput::active, "Review skipped, interrupted, repeated or reentered");
        check(ok == (review == Review::Accept) && files::lastSaveStatus(app) == (ok ? "saved" : "failed"),
              "Verified operation reported the wrong outcome");
        if (!ok) {
            pending();
            check(!QFileInfo::exists(copy), "Rejected independent copy still present");
            unchanged(projects, before);
        }
    };
    for (bool copying : {false,true}) {
        attempt(copying, Review::Reject);
        attempt(copying, Review::Throw);
        attempt(copying, Review::Unexpected);
    }
    attempt(true, Review::Accept);
    pending();
    unchanged(source, original);
    const auto independent = tree(copy);
    check(independent.value(attachment) == original.value(attachment), "Copy lost its binary attachment");
    attempt(false, Review::Accept);
    unchanged(copy, independent);
    check(liveXml() != project && interfaceXml(app) == layout, "Accepted XML did not replace the old project");
    for (const auto& folder : {source,copy}) {
        checkSavedAmplitude(folder + "/Model_00.xml", "Save", 0.25);
        checkSavedAmplitude(folder + "/Parameters_00.xml", "SaveProperties", 0.25);
        check(tree(folder).value("README.md") == QByteArray::fromStdString(config.ProjectDescription) &&
              !QFileInfo::exists(folder + "/.rdk-save.pending"), "Retry did not commit cleanly");
    }
    check(app.CloseProject(), "Cannot close verified project");
}

void exercise(const QString& input, const QString& group, const QTemporaryDir& work)
{
    const QString projects = work.filePath("projects");
    const QString source = projects + "/Fig5";
    const QString output = projects + "/copy";
    const QString target = output + "/project.ini";
    writeNew(source + '/' + attachment, QByteArray::fromHex("000d0a807fff00"));
    for (const auto* name : {"project.ini", "README.md", "Interface.xml", "Model_00.xml", "Parameters_00.xml"})
        check(QFile::copy(input + '/' + name, source + '/' + name), "Cannot copy " + QString::fromLatin1(name));

    Core core;
    initialize(core, work);
    auto& app = core.application;
    const auto refuse = [&](const QString& name) {
        const auto before = tree(projects);
        check(!app.SaveProjectAs(encoded(name)), "Unexpected success: " + name);
        unchanged(projects, before);
    };
    if (group == "Refusals") refuse(target);

    openFig5(app, source + "/project.ini");
    checkDiagram(1.);
    const auto watch = interfaceXml(app);
    const auto originalPath = app.GetProjectPath();
    const auto originalName = app.GetProjectFileName();
    const auto originalChannel = Core_GetSelectedChannelIndex();
    check(originalChannel == 0, "Invalid selected Fig5 channel");
    auto config = app.GetProjectConfig();
    check(!config.ProjectDescription.empty(), "Original description missing");
    config.ProjectDescription += "\nCopy test: edited description\n";
    if (group == "Copy") {
        config.GuiUpdateMode = 1;
        config.MTUpdateInterfaceInterval = 83;
        config.ProjectMode = 0;
        config.EventsLogFlag = false;
        config.ProjectAutoSaveStatesFlag = true;
        config.ChannelsConfig.at(0).ChannelName = "editable";
    }
    check(app.SetProjectConfig(config), "Cannot edit description");
    check(MModel_SetComponentPropertyValue(0, "PGenerator", "Amplitude", "0.5") == RDK_SUCCESS,
          "Cannot edit the Fig5 stimulus");

    // Diagnostics stay in the temporary work directory. Do not mask changes to any
    // file under the source, including the project log directory created on open.
    RDK::UGlogMirrorSink::Instance().Disable();
    const auto before = tree(source);
    const auto checkSource = [&] {
        check(app.GetProjectOpenFlag() && app.GetProjectPath() == originalPath
              && app.GetProjectFileName() == originalName && Core_GetSelectedChannelIndex() == originalChannel
              && app.GetProjectConfig().ProjectDescription == config.ProjectDescription
              && !app.GetProjectConfig().ProjectAutoSaveFlag, "Active project changed");
        checkDiagram(0.5);
        check(interfaceXml(app) == watch, "Original Watch layout changed in memory");
        unchanged(source, before);
    };
    checkSource();

    if (group == "Refusals") {
        writeNew(projects + "/occupied/keep.bin", "keep");
        for (const auto& name : {source + "/project.ini", source + "/other.ini",
                                 source + "/child/project.ini", projects + "/occupied/project.ini"}) {
            refuse(name);
            checkSource();
        }
    }
    if (group == "Copy") check(QDir().mkdir(output), "Cannot prepare empty destination");
    check(app.SaveProjectAs(encoded(target)), "SaveProjectAs rejected a valid destination");
    checkSource();
    const auto copy = tree(output);
    for (const auto* name : {"project.ini", "Interface.xml", "Model_00.xml", "Parameters_00.xml"})
        check(!copy.value(name).isEmpty(), "Missing saved file: " + QString::fromLatin1(name));
    if (group == "Copy") {
        RDK::UProject reopened;
        RDK::USerStorageXML xml, states;
        check(xml.LoadFromFile(encoded(target), "Project") && reopened.ReadFromXml(xml),
              "Cannot read project metadata independently");
        const auto& saved = reopened.GetConfig();
        check(saved.GuiUpdateMode == 1 && saved.MTUpdateInterfaceInterval == 83 && saved.ProjectMode == 0
              && !saved.EventsLogFlag && saved.ChannelsConfig.at(0).ChannelName == "editable",
              "Project or channel metadata discarded");
        check(saved.ProjectAutoSaveStatesFlag && saved.ChannelsConfig.at(0).StatesFileName == "States_00.xml"
              && states.LoadFromFile(encoded(output + "/States_00.xml"), "SaveProperties"),
              "Optional state not saved");
    }
    checkSavedAmplitude(output + "/Model_00.xml", "Save");
    checkSavedAmplitude(output + "/Parameters_00.xml", "SaveProperties");
    check(copy.value(attachment) == before.value(attachment), "Nested binary attachment changed");
    check(copy.value("README.md") == QByteArray::fromStdString(config.ProjectDescription),
          "Saved description differs from editor contents");
    if (group == "Refusals") {
        refuse(target);
        checkSource();
    }
    check(app.CloseProject() && !app.GetProjectOpenFlag(), "Cannot close original Fig5");
    unchanged(source, before);
    if (group == "Refusals") {
        verifiedWrites(app, projects, output);
        unchanged(source, before);
    }
    if (group != "Reopen") return;

    // Break references to either original location before loading the saved copy.
    const auto moved = projects + "/relocated";
    check(QDir().rename(source, projects + "/detached") && QDir().rename(output, moved),
          "Cannot relocate the isolated fixtures");
    openFig5(app, moved + "/project.ini");
    checkDiagram(0.5);
    check(interfaceXml(app) == watch, "Saved Watch layout differs");
    check(app.GetProjectConfig().ProjectDescription == config.ProjectDescription, "Description not reloaded");
    checkPulses();
    // A project edit can be valid for serialization and invalid for this
    // experiment. Reject it before advancing time, preserving the edit.
    for (const int amplitude : {-1, 2, 0, 1}) {
        const auto setting = std::to_string(amplitude);
        check(MModel_SetComponentPropertyValue(0, "PGenerator", "Amplitude", setting.c_str()) == RDK_SUCCESS,
              "Cannot prepare a fixed stimulus variant");
        checkDiagram(amplitude);
        if (amplitude < 0 || amplitude > 1) {
            const auto time = MModel_GetDoubleTime(0);
            QString error;
            check(!NMSDK::portal::checkFig5Model({double(amplitude)},error) &&
                  error.contains("PGenerator.Amplitude"), "Out-of-range Fig5 input accepted");
            check(!NMSDK::portal::checkFig5Model(NMSDK::portal::publishedFig5,error) &&
                  error.contains("PGenerator.Amplitude"), "Live amplitude differs from request");
            check(time == MModel_GetDoubleTime(0), "Rejected request advanced the model");
            checkDiagram(amplitude);
        } else {
            checkPulses(amplitude);
        }
        checkSavedAmplitude(moved + "/Model_00.xml", "Save");
        checkSavedAmplitude(moved + "/Parameters_00.xml", "SaveProperties");
    }
    check(app.CloseProject(), "Cannot close saved project");
    unchanged(projects + "/detached", before);
}

#include "ProjectDiskChecks.h"
} // namespace

int main(int argc, char** argv)
{
    QCoreApplication app(argc, argv);
    const auto args = app.arguments();
    if (args.size() != 3 || !QDir::isAbsolutePath(args[1])
        || (args[2] != "Copy" && args[2] != "Refusals" && args[2] != "Reopen"
            && args[2] != "DiskWriter" && args[2] != "DiskReader" && args[2] != "DiskReopen")) {
        qCritical() << "Use ProjectCopyTest ABSOLUTE_FIG5_DIRECTORY Copy|Refusals|Reopen"
                       " or Scripts/ResearchPortal/disk_integration.py";
        return 2;
    }
    try {
        QTemporaryDir work;
        const QString previous = QDir::currentPath();
        check(work.isValid() && QDir::setCurrent(work.path()), "Cannot create isolated workspace");
        try {
            if (args[2].startsWith("Disk")) diskExercise(args[1], args[2], work);
            else exercise(args[1], args[2], work);
        } catch (...) {
            QDir::setCurrent(previous);
            throw;
        }
        check(QDir::setCurrent(previous), "Cannot restore working directory");
        qInfo() << args[2] << "passed";
        return 0;
    } catch (const std::exception& e) {
        qCritical() << args[2] << e.what();
    } catch (...) {
        qCritical() << args[2] << "unexpected RDK exception";
    }
    return 1;
}

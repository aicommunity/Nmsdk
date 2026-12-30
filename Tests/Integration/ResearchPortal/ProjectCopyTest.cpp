#include "rdk_cpp_initdll.h"
#include "Application/UAppCore.h"
#include "Application/UEngineControl.h"
#include "Application/UServerTransportTcp.h"
#include "Application/UProjectDeployer.h"
#include "Application/ProjectDisk.h"
#include "Application/ProjectFileSet.h"
#include "Application/ProjectSettingsOutput.h"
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
    const auto& data = session.result;
    std::size_t column = 0;
    for (int tick = 0; tick < 3200; ++tick) {
        session.step();
        if (tick == 0) {
            const auto& names = data.names;
            check(std::count(names.begin(), names.end(), "PGenerator.Output") == 1,
                  "Missing or ambiguous generator output");
            column = std::find(names.begin(), names.end(), "PGenerator.Output") - names.begin();
        }
        check(data.ticks == tick + 1 && data.row.size() == data.names.size()
              && std::abs(data.row.at(0) - tick / 8000.) < 1e-12
              && std::abs(data.row.at(1) - (tick + 1) / 8000.) < 1e-12,
              "Incorrect model time at tick " + QString::number(tick));
        // Fig5 uses a 100 ms delay, a 200 ms period and a 1 ms pulse width.
        const bool pulse = (tick >= 800 && tick < 808) || (tick >= 2400 && tick < 2408);
        check(data.row.at(column) == (pulse ? amplitude : 0.0),
              "Incorrect saved stimulus at tick " + QString::number(tick));
    }
    {
        const auto env = RDK::GetEnvironmentLock(0);
        check(env && !env->HasOperationFailureSince(0), "Fig5 environment reported an operation failure");
    }
    const auto model = RDK::GetModelLock(0);
    check(model && !model->HasOperationFailureSince(0), "Fig5 model reported an operation failure");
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

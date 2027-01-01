#pragma once

// Included in ProjectCopyTest.cpp to use its real RDK core and Fig5 checks.
// The coordinator owns all fixtures. Signal files are outside both projects.
namespace disk {
namespace files = RDK::project_files;

void waitFor(const QString& path)
{
    QElapsedTimer timer;
    timer.start();
    while (!QFileInfo::exists(path) && timer.elapsed() < 45000) QThread::msleep(25);
    check(QFileInfo::exists(path), "Timed out waiting for " + path);
}

void status(const RDK::UApplication& app, bool ok, const char* expected, const QString& operation)
{
    const auto actual = files::lastSaveStatus(app);
    check(ok == (std::string(expected) == "saved") && actual == expected,
          operation + ": expected " + expected + ", got " + QString::fromStdString(actual)
          + (ok ? " (true)" : " (false)"));
    check(!files::SettingsOutput::active, operation + ": settings output still active");
}

bool settings(RDK::UApplication& app, int value, bool fail = false)
{
    bool written = false;
    const bool saved = files::saveSettings(app, [&] {
        auto* output = files::SettingsOutput::active;
        check(output != nullptr, "Missing settings redirection");
        const auto target = app.GetProjectPath() + "settings.qt";
        const auto path = output->file(target);
        check(!path.empty() && path != target, "Settings writer reached a live file");
        QSettings stream(QString::fromLocal8Bit(path.c_str()), QSettings::IniFormat);
        stream.setValue("Disk/Revision", value);
        stream.sync();
        written = stream.status() == QSettings::NoError;
        if (fail || !written) files::SettingsOutput::fail();
    });
    if (fail || saved) check(written, "Settings callback did not write the staged file");
    return saved;
}

void writer(RDK::UApplication& app, const QString& root, const QString& source, const QString& parameters)
{
    // Hold only the directory of the shared file in the external-file case.
    // A real contender must see busy before the first byte has changed.
    {
        files::DirectoryLock held(encoded(QFileInfo(parameters).absolutePath()));
        writeNew(root + "/locked", "1");
        waitFor(root + "/busy");
    }
    const std::string readme = "Fig5 writer A\n";
    status(app, files::saveReadme(app, readme), "saved", "Save README");
    RDK::UGlogMirrorSink::Instance().Disable();
    check(app.GetProjectConfig().ProjectDescription == readme, "README stale in memory");
    status(app, settings(app, 31), "saved", "First settings write");
    const auto before = tree(root + "/projects");
    const auto savedConfig = app.GetProjectConfig();
    const auto revision = RDK::ProjectRevision::edits();
    const auto opening = RDK::ProjectRevision::opening();
    const auto layout = interfaceXml(app);
    check(!settings(app, 32, true) && files::lastSaveStatus(app) != "saved"
          && !files::SettingsOutput::active, "Failed settings callback acknowledged");
    check(app.GetProjectOpenFlag() && app.GetProjectConfig() == savedConfig && interfaceXml(app) == layout
          && Core_GetSelectedChannelIndex() == 0 && RDK::ProjectRevision::edits() == revision
          && RDK::ProjectRevision::opening() == opening, "Failed settings write changed the project");
    unchanged(root + "/projects", before);
    checkDiagram(1.);
    status(app, settings(app, 33), "saved", "Retry settings write");
    const auto amplitude = [&](double value) {
        checkSavedAmplitude(source + "/Model_00.xml", "Save", value);
        checkSavedAmplitude(parameters, "SaveProperties", value);
    };
    check(MModel_SetComponentPropertyValue(0, "PGenerator", "Amplitude", "0.25") == RDK_SUCCESS,
          "Cannot set writer's first stimulus");
    status(app, app.SaveProject(), "saved", "First full save");
    amplitude(0.25);
    auto config = app.GetProjectConfig();
    config.MTUpdateInterfaceInterval = 71;
    check(app.SetProjectConfig(config), "Cannot change writer configuration");
    RDK::UGlogMirrorSink::Instance().Disable();
    check(MModel_SetComponentPropertyValue(0, "PGenerator", "Amplitude", "0.5") == RDK_SUCCESS,
          "Cannot set writer's final stimulus");
    status(app, app.SaveProjectConfig(), "saved", "Save only configuration");
    amplitude(0.25);
    RDK::USerStorageXML xml;
    check(xml.LoadFromFile(encoded(source + "/project.ini"), "Project") && xml.SelectNode("General")
          && xml.ReadInteger("MTUpdateInterfaceInterval", -1) == 71, "Configuration was not saved");
    status(app, app.SaveProject(), "saved", "Full save after own partial save");
    amplitude(0.5);
    checkDiagram(0.5);
    check(app.GetProjectConfig().ProjectDescription == readme
          && tree(source).value("README.md") == QByteArray::fromStdString(readme),
          "Full save restored an old README");
}

void reader(RDK::UApplication& app, const QString& root)
{
    auto config = app.GetProjectConfig();
    config.ProjectAutoSaveFlag = true;
    config.ProjectDescription = "Fig5 unsaved reader B\n";
    config.MTUpdateInterfaceInterval = 83;
    check(app.SetProjectConfig(config) && app.GetProjectConfig().ProjectAutoSaveFlag
          && MModel_SetComponentPropertyValue(0, "PGenerator", "Amplitude", "0.75") == RDK_SUCCESS,
          "Cannot prepare pending changes");
    RDK::UGlogMirrorSink::Instance().Disable();
    const auto path = app.GetProjectPath(), name = app.GetProjectFileName();
    const auto opening = RDK::ProjectRevision::opening();
    const auto layout = interfaceXml(app);
    std::string original;
    check(app.GetProjectXml().Save(original, false) && !original.empty(), "Missing project XML");
    const auto projects = root + "/projects";
    const auto preserve = [&](const QString& label, auto operation) {
        const auto before = tree(projects);
        const auto revision = RDK::ProjectRevision::edits();
        operation();
        std::string xml;
        check(app.GetProjectOpenFlag() && app.GetProjectPath() == path && app.GetProjectFileName() == name
              && app.GetProjectConfig() == config && Core_GetSelectedChannelIndex() == 0
              && app.GetProjectXml().Save(xml, false) && xml == original && interfaceXml(app) == layout
              && RDK::ProjectRevision::opening() == opening && RDK::ProjectRevision::edits() == revision,
              label + ": changed reader state");
        checkDiagram(0.75);
        unchanged(projects, before);
    };
    const bool paired = QFileInfo::exists(root + "/paired");
    writeNew(root + "/ready", "1");
    if (paired) {
        waitFor(root + "/locked");
        preserve("Directory lock", [&] { status(app, app.SaveProject(), "busy", "Directory lock"); });
        writeNew(root + "/busy", "1");
    }
    waitFor(root + "/changed");
    const auto reject = [&](const QString& label, auto attempt) {
        preserve(label, [&] { status(app, attempt(), "disk_conflict", label); });
    };
    reject("Full save", [&] { return app.SaveProject(); });
    reject("Save configuration", [&] { return app.SaveProjectConfig(); });
    reject("Update project", [&] {
        auto proposal = config;
        proposal.ProjectAutoSaveFlag = false;
        proposal.ProjectDescription = "Stale project settings\n";
        return app.UpdateProject(proposal);
    });
    reject("Save README", [&] { return files::saveReadme(app, "stale README\n"); });
    reject("Save settings", [&] { return settings(app, 99); });
    reject("Close with autosave", [&] { return app.CloseProject(); });
    config.ProjectAutoSaveFlag = false;
    check(app.SetProjectConfig(config), "Cannot disable autosave for deliberate discard");
    RDK::UGlogMirrorSink::Instance().Disable();
    if (paired) {
        preserve("Independent copy", [&] {
            check(app.SaveProjectAs(encoded(root + "/independent/project.ini")),
                  "Cannot save the pending version as an independent project");
        });
        reject("Retry after copy", [&] { return app.SaveProject(); });
    }
}
} // namespace disk

void diskExercise(const QString& root, const QString& role, const QTemporaryDir& work)
{
    check(root == qEnvironmentVariable("NMSDK_DISK_TEST_ROOT") && QFileInfo::exists(root + "/fixture.flag"),
          "Disk checks require a private coordinator fixture");
    const auto projects = root + "/projects";
    const bool external = QFileInfo::exists(projects + "/shared");
    const auto source = role == "DiskReopen" ? root + "/independent"
                      : role == "DiskWriter" && external ? projects + "/other/Fig5" : projects + "/Fig5";
    const auto parameters = (external ? projects + "/shared" : source) + "/Parameters_00.xml";
    Core core;
    initialize(core, work);
    auto& app = core.application;
    const bool legacy=external && QFileInfo::exists(root+"/legacy");
    const bool relative=external && QFileInfo::exists(root+"/relative");
    const auto expected=legacy ? QDir(root).relativeFilePath(parameters)
                       : relative ? QDir(source).relativeFilePath(parameters)
                       : external ? parameters : QStringLiteral("Parameters_00.xml");
    // Constrain the alternate candidate too. Both locations are inside the private fixture.
    if (relative) check(QDir().mkdir(root+"/ipc/"+role) && QDir::setCurrent(root+"/ipc/"+role),"Private cwd");
    if (legacy) check(QDir::setCurrent(root),"Legacy cwd");
    openFig5(app, source + "/project.ini");
    if (legacy || relative) check(QDir::setCurrent(work.path()),"Restore cwd before saving");
    RDK::UGlogMirrorSink::Instance().Disable();
    const auto& channel = app.GetProjectConfig().ChannelsConfig.at(0);
    check(channel.ParametersFileName == encoded(expected),
          "Project did not retain the expected parameter path");
    if (role == "DiskReopen") {
        checkDiagram(0.75);
        checkSavedAmplitude(source + "/Model_00.xml", "Save", 0.75);
        checkSavedAmplitude(parameters, "SaveProperties", 0.75);
        check(app.GetProjectConfig().ProjectDescription == "Fig5 unsaved reader B\n"
              && app.GetProjectConfig().MTUpdateInterfaceInterval == 83, "Reader metadata not recovered");
        interfaceXml(app);
        checkPulses(0.75);
    } else {
        checkDiagram(1.);
        if (role == "DiskWriter") disk::writer(app, root, source, parameters);
        else disk::reader(app, root);
    }
    check(app.CloseProject() && !app.GetProjectOpenFlag(), "Cannot close private project");
}

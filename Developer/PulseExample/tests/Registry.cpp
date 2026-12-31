#include "rdk_cpp_initdll.h"
#include "Application/UAppCore.h"
#include "Application/UEngineControl.h"
#include "Application/UServerTransportTcp.h"
#include "Application/UProjectDeployer.h"
#include "Engine/UStorage.h"
#include "../NCoursePulse.h"
#ifdef NMSDK_COURSE_PALETTE_TEST
#include "UClassesListWidget.h"
#include <QApplication>
#include <QLineEdit>
#include <QListWidget>
#include <QSettings>
#include <QTabWidget>
#else
#include <QCoreApplication>
#endif
#include <QDir>
#include <QFile>
#include <QTemporaryDir>
#include <algorithm>
#include <iostream>
#include <stdexcept>
#include <vector>

namespace {
using namespace RDK;

void check(bool accepted, const char* message) {
    if (!accepted) throw std::runtime_error(message);
}

void exercise() {
    auto storage = GetStorageLock();
    check(bool(storage), "storage unavailable");
    std::vector<std::string> names;
    storage->GetClassNameList(names);
    check(std::count(names.begin(), names.end(), "NCoursePulse") == 1, "expected a single registration");
    const auto library = storage->FindCollection("NCoursePulse");
    check(library && library->GetName() == "DeveloperLibrary", "library name");
    auto pulse = dynamic_pointer_cast<NMSDK::NCoursePulse>(storage->TakeObject("NCoursePulse"));
    check(pulse && pulse->Default(), "cannot create source");
    check(pulse->AccessPropertyData<int>("StartTick") && pulse->AccessPropertyData<int>("WidthTicks") &&
          pulse->AccessPropertyData<int>("PeriodTicks") && pulse->AccessPropertyData<double>("Amplitude"),
          "missing parameter");
    auto model = dynamic_pointer_cast<UContainer>(storage->TakeObject("Model"));
    check(model && model->Default(), "cannot create empty model");
    pulse->SetName("Stimulus");
    check(model->AddComponent(pulse) != ForbiddenId && model->GetNumComponents() == 1 &&
          model->GetComponentByIndex(0)->GetName() == "Stimulus", "cannot add source to model");
    pulse->StartTick = 2;
    pulse->WidthTicks = 3;
    pulse->PeriodTicks = 8;
    pulse->Amplitude = .75;
    check(pulse->Build(), "build");
    pulse->Init();
    check(pulse->IsInit(), "component was not initialized");
    for (int pass = 0; pass < 2; ++pass) {
        check(pulse->Reset(), "reset");
        check(pulse->Output->GetSize() == 1 && pulse->Output(0, 0) == 0., "initial output");
        // First pass stops on a nonzero sample, then restarts from zero.
        for (int tick = 0; tick < (pass == 0 ? 4 : 15); ++tick) {
            check(pulse->Calculate(), "calculate");
            const bool high = (tick >= 2 && tick < 5) || (tick >= 10 && tick < 13);
            if (pulse->Output(0, 0) != (high ? .75 : 0.)) {
                std::cerr << "pass " << pass << " tick " << tick << " output " << pulse->Output(0, 0) << '\n';
                throw std::runtime_error("pulse edges or reset");
            }
        }
    }
    pulse->PeriodTicks = 2;
    check(!pulse->Build() && !pulse->Reset(), "width exceeds period");
    check(pulse->Output(0, 0) == 0., "rejected state must be silent");
    pulse->PeriodTicks = 8;
    pulse->StartTick = 0;
    check(pulse->Build() && pulse->Reset() && pulse->Calculate() &&
          pulse->Output(0, 0) == .75, "valid correction must start at zero");
}
#ifdef NMSDK_COURSE_PALETTE_TEST
void palette(UApplication& application) {
    UClassesListWidget list(nullptr, &application);
    auto* tabs = list.findChild<QTabWidget*>("tabWidget");
    auto* search = list.findChild<QLineEdit*>("lineEditSearch");
    auto* names = list.findChild<QListWidget*>("listWidgetStorageByName");
    check(tabs && search && names, "class selector widgets");
    tabs->setCurrentIndex(0);
    list.resize(440, 300);
    list.show();
    search->setText("NCoursePulse");
    QApplication::processEvents();
    check(names->isVisible() && names->count() == 1, "class search");
    names->setCurrentRow(0);
    check(list.selctedClass() == "NCoursePulse", "selected class");
    std::cout << "Designer class selection: NCoursePulse\n";
    if (QCoreApplication::arguments().size() == 2)
        check(list.grab().save(QCoreApplication::arguments().at(1)), "cannot save image");
}
#endif
} // namespace

int main(int argc, char** argv) try {
    QTemporaryDir run;
    check(run.isValid(), "temporary directory");
#ifdef NMSDK_COURSE_PALETTE_TEST
    QSettings::setDefaultFormat(QSettings::IniFormat);
    QSettings::setPath(QSettings::IniFormat, QSettings::UserScope, run.filePath("user"));
    QSettings::setPath(QSettings::IniFormat, QSettings::SystemScope, run.filePath("system"));
    QApplication app(argc, argv);
    app.setProperty("uiTestIni", run.filePath("settings.ini"));
    check(app.platformName() == "offscreen", "requires QT_QPA_PLATFORM=offscreen");
#else
    QCoreApplication app(argc, argv);
#endif
    const QDir work(run.filePath("local/runtime/Release"));
    check(QDir().mkpath(work.path()) && QDir().mkpath(run.filePath("projects")), "workspace");
    struct RestoreDirectory {
        QString path;
        ~RestoreDirectory() { QDir::setCurrent(path); }
    } restore{QDir::currentPath()};
    check(QDir::setCurrent(work.path()), "current directory");
    for (const auto* folder : {"ClDesc", "WatchPresets", "Libraries", "Log"})
        check(QDir().mkpath(work.filePath(folder)), "local folders");
    QFile config(work.filePath("Course.ini"));
    const QByteArray settings = "[General]\nProgramName=Course\nConfigsMainPath=../../../projects/\n"
        "LibrariesPath=Libraries/\nClDescPath=ClDesc/\nWatchPresetsPath=WatchPresets/\n"
        "AutoexecLastProjectFlag=0\nAutoStartProjectFlag=0\n[Server]\nAutostartServer=0\n";
    check(config.open(QIODevice::NewOnly | QIODevice::WriteOnly) &&
          config.write(settings) == settings.size() && config.flush(), "local profile");
    config.close();
    using namespace RDK;
    UAppCore<UApplication, UEngineControl, UProject, UServerControl, UTestManager,
             URpcDispatcher, URpcDecoderInternal, URpcDecoderCommon, UServerTransportTcp,
             UProjectDeployer> core;
    core.application.SetWorkDirectory((work.path() + "/").toLocal8Bit().constData());
    check(core.Init(work.filePath("Course").toLocal8Bit().constData(),
                    config.fileName().toLocal8Bit().constData(), work.filePath("Log/").toLocal8Bit().constData(),
                    "Course", 0, nullptr) == 0 && core.application.IsInit(), "init");
    core.startProjectName.clear();
    core.autoexecLastProjectFlag = core.autoStartProjectFlag = core.serverAutostartFlag = 0;
    check(core.PostInit() == 0 && !core.application.GetProjectOpenFlag(), "unwanted startup project");
    exercise();
#ifdef NMSDK_COURSE_PALETTE_TEST
    palette(core.application);
#endif
    std::cout << "DeveloperLibrary / NCoursePulse: registration, insertion, properties, reset, invalid width and recovery passed\n";
    return 0;
} catch (const std::exception& e) {
    std::cerr << e.what() << '\n';
    return 1;
}

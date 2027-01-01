#include "rdk_cpp_initdll.h"
#include "Application/UAppCore.h"
#include "Application/UEngineControl.h"
#include "Application/UServerTransportTcp.h"
#include "Application/UProjectDeployer.h"
#include "Engine/UStorage.h"
#include "../GUI/DesignerPracticeChecks.h"
#include "ExamplePlots.h"
#include "UGuiModelSnapshot.h"
#include <QSettings>
#include <QTemporaryDir>
#include <cstdio>

namespace {
using Core=RDK::UAppCore<RDK::UApplication,RDK::UEngineControl,RDK::UProject,
    RDK::UServerControl,RDK::UTestManager,RDK::URpcDispatcher,RDK::URpcDecoderInternal,
    RDK::URpcDecoderCommon,RDK::UServerTransportTcp,RDK::UProjectDeployer>;
using designer_practice::check;

std::string native(const QString& path) {
    const auto bytes = path.toLocal8Bit();
    check(QString::fromLocal8Bit(bytes) == path, "temporary path unsupported");
    return bytes.toStdString();
}

void run(const QTemporaryDir& profile, const QString& mode) {
    const QDir work(profile.filePath("local/runtime/Release"));
    const QString storage=profile.filePath("local/Configs");
    check(QDir().mkpath(work.path()) && QDir().mkpath(storage),"test paths");
    struct Restore { QString path; ~Restore() { QDir::setCurrent(path); } } restore{QDir::currentPath()};
    check(QDir::setCurrent(work.path()),"test working directory");
    for (const auto* name : {"ClDesc","WatchPresets","Libraries","Log"})
        check(QDir().mkpath(work.filePath(name)),"working paths");
    QFile config(work.filePath("Course.ini"));
    const QByteArray settings="[General]\nProgramName=Course\n"
        "ConfigsMainPath=../../Configs/\nLibrariesPath=Libraries/\nClDescPath=ClDesc/\n"
        "WatchPresetsPath=WatchPresets/\nAutoexecLastProjectFlag=0\nAutoStartProjectFlag=0\n"
        "[Server]\nAutostartServer=0\n";
    check(config.open(QIODevice::NewOnly|QIODevice::WriteOnly) &&
          config.write(settings)==settings.size(),"test profile");
    config.close();

    Core core;
    auto& app=core.application;
    app.SetWorkDirectory(native(work.path()+"/"));
    check(core.Init(native(work.filePath("DesignerPracticeTest")),native(config.fileName()),
                    native(work.filePath("Log/")),"Test",0,nullptr)==0 && app.IsInit(),"init");
    check(core.startProjectName.empty() && !core.autoexecLastProjectFlag &&
          !core.autoStartProjectFlag && !core.serverAutostartFlag,"unwanted automatic action");
    check(core.PostInit()==0 && !app.GetProjectOpenFlag(),"initial project");
    const auto folder=QString::fromLocal8Bit(app.GetDefaultConfigsDirectory().c_str());
    check(QDir(folder).canonicalPath().startsWith(profile.path()+"/"),"not a private profile");
    QJsonArray rows;
    {
        UGEngineControlWidget host(nullptr,&app);
        NMSDK::portal::DesignerPractice practice;
        practice.install(host);
        host.show();
        host.activateWindow();
        QApplication::processEvents();
        if(mode=="watch-cable" || mode=="watch-pca" || mode=="watch-fig5" || mode=="watch-fig5-input" ||
           mode=="watch-fig5-cost" || mode=="watch-fig5-pause")
            rows=example_plots::run(host,storage,mode);
        else
            rows=designer_practice::run(host,practice,mode);
        if(app.GetProjectOpenFlag()) check(app.CloseProject(),"cannot close test project");
        check(practice.courseEvidence().isEmpty(),"closed model still advertised");
        host.hide();
    }
    const QJsonObject result{{"test",mode},{"evidence",rows}};
    std::puts(QJsonDocument(result).toJson(QJsonDocument::Compact).constData());
}
} // namespace

int main(int argc, char** argv) try {
    check(argc==2 && qputenv("QT_QPA_PLATFORM","offscreen"),"one test name required");
    qunsetenv("RDK_LOG_JSON_PATH");
    QTemporaryDir profile;
    check(profile.isValid(),"test directory");
    QSettings::setDefaultFormat(QSettings::IniFormat);
    QSettings::setPath(QSettings::IniFormat,QSettings::UserScope,profile.filePath("user"));
    QSettings::setPath(QSettings::IniFormat,QSettings::SystemScope,profile.filePath("system"));
    QCoreApplication::setAttribute(Qt::AA_DontUseNativeDialogs);
    QApplication ui(argc,argv);
    // Match the Designer's queued cross-thread snapshot delivery on Qt 5.
    qRegisterMetaType<NMSDK::UGuiSnapshotPtr>("NMSDK::UGuiSnapshotPtr");
    ui.setOrganizationName("Isolated");
    ui.setApplicationName("DesignerPracticeTest");
    ui.setQuitOnLastWindowClosed(false);
    ui.setProperty("uiTestIni",profile.filePath("settings.ini"));
    check(ui.platformName()=="offscreen","offscreen required");
    run(profile,ui.arguments().at(1));
    return 0;
} catch(const std::exception& e) {
    std::fprintf(stderr,"DesignerPracticeTest failed: %s\n",e.what());
    return 1;
}

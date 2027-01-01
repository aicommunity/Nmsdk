#include <QApplication>
#include "UiDensity.h"
#include <QCoreApplication>
#include "../LauncherProfile.h"
#include <QCommandLineParser>
#include <QMessageBox>
#include <QTimer>
#include <QString>
#include <QDebug>
#include <QDir>
#include <QPushButton>
#include <QDialogButtonBox>
#include <QProgressDialog>
#include <QtGlobal>
#include <algorithm>
#include <utility>
#include <vector>
#include <atomic>
#include <clocale>
#include <cstdio>
#include <locale>
#include "../../../Rdk/Deploy/Include/rdk_cpp_initdll.h"

#include "ScenarioLauncher.h"
#include "UContextHelp.h"
#include "UHelpWindow.h"
#include <QUrl>
#ifdef NMSDK_GUI_PRESENCE
#include "DesktopPresence.h"
#include "DesignerCommands.h"
#include "DesignerPractice.h"
#include "LabCommands.h"
#include "NativeQueueDialog.h"
#endif
#include "../../Libraries/Nmsdk-PulseLib/GUI/Qt/StructuralTraining/StructuralTrainingMainWindow.h"
#include "../../Libraries/Nmsdk-PulseLib/GUI/Qt/NeuronLab/NeuronLabMainWindow.h"
#include "UGEngineControlWidget.h"
#include "UGuiShellController.h"
#include "../../Libraries/Nmsdk-PulseLib/GUI/Qt/StructuralTraining/StructuralTrainingWorkspace.h"
#include "UEngineControlStripWidget.h"
#ifdef RDK_USE_LLM
#include "NmsdkRegisterLlm.h"
#endif
#include "UStyleManager.h"
#include "../../../Rdk/Core/Utilities/UIniFile.h"
#include "../../../Rdk/Core/Application/Qt/UProjectDeployerQt.h"
#include "../../../Rdk/GUI/Qt/UGuiModelSnapshot.h"
#include "../../../Rdk/GUI/Qt/Plot/WatchDebug.h"
#ifdef NMSDK_GUI_PRESENCE
#include "PortalOpening.h"
#endif

#ifdef NMSDK_EDUCATION_TEST
#include "../../Scripts/Education/Capture.h"
#include "../../Scripts/Develop2/WatchSmoke.h"
#endif
namespace nmsdk { const char* build_version() noexcept; }
namespace {
class DesignerScenario final : public scenarios::IScenario {
public:
    std::unique_ptr<UGEngineControlWidget> host;
    UGuiShellController* shell=nullptr;
    std::function<void(const QString&)> open;
    bool initial=true;
    QVector<QPointer<QWidget>> auxiliaries;
    QMainWindow* mainWindow() override {return host.get();}
    bool activate(const scenarios::ScenarioContext& ctx) override {
        if(initial){initial=false;open(ctx.config);}
        else {
            shell->applyStartupVisibility(false,false);
            for(auto& widget:auxiliaries)if(widget)widget->show();
            auxiliaries.clear();
        }
        RDK::UIVisualControllerStorage::UpdateInterface(true);
        return true;
    }
    void suspend() override {
        for(auto* top:QApplication::topLevelWidgets())
            if(top->isVisible() && top!=host.get() && !(top->windowType()==Qt::Popup || top->windowType()==Qt::ToolTip)){
                auxiliaries.append(top);top->hide();
            }
        host->hide();
    }
    bool canExit() override {return !host || host->confirmProjectChange();}
};
#ifdef NMSDK_GUI_PRESENCE
QString projectLabel(const RDK::UApplication& app)
{
    // Work on path components only. Reading presence must never access the project files.
    const auto leaf=[](const std::string& path){
        QString text=QString::fromLocal8Bit(path.c_str());
        text.replace('\\','/');
        const QString name=QDir::cleanPath(text).section('/',-1).section(':',-1);
        return name=="." || name==".." ? QString() : name;
    };
    auto label=leaf(app.GetProjectFileName());
    if(label.compare("project.ini",Qt::CaseInsensitive)==0){
        const auto folder=leaf(app.GetProjectPath());
        if(!folder.isEmpty())label=folder;
    }
    for(auto& ch:label)
        if(ch.category()==QChar::Other_Control || ch.category()==QChar::Other_Format)ch=' ';
    if(label.size()>100)label.truncate(label.at(99).isHighSurrogate()?99:100);
    return label;
}
#endif
}
QProgressDialog* d(NULL);
std::atomic<bool> g_cancelRequested(false);

void progress_bar_callback(int complete_percent, const std::string &text)
{
 if(d)
 {
  if(g_cancelRequested.load())
  {
   d->setLabelText("Отмена инициализации...");
   // Обрабатываем все события для обеспечения отзывчивости окна
   QApplication::processEvents(QEventLoop::AllEvents, 0);
   return;
  }
  d->setValue(complete_percent);
  if(!text.empty())
   d->setLabelText(text.c_str());

  // Обрабатываем события для обеспечения отзывчивости окна во время блокирующих операций
  // Используем AllEvents без таймаута для немедленной обработки всех событий включая клики
  // Это критично для того, чтобы окно прогресса могло получать сообщения даже во время
  // длительных блокирующих операций инициализации
  QApplication::processEvents(QEventLoop::AllEvents, 0);

  // Проверяем отмену после обработки событий
  if(g_cancelRequested.load())
  {
   d->setLabelText("Отмена инициализации...");
   return;
  }
 }
}

// Функция для диагностики загрузки плагинов Qt
void diagnoseQtPlugins()
{
    qDebug() << "=== Qt Plugin Diagnostics ===";

    // Получаем путь к плагинам
    QStringList pluginPaths = QCoreApplication::libraryPaths();
    qDebug() << "Qt library paths:";
    for (const QString& path : pluginPaths) {
        qDebug() << "  -" << path;
    }

    // Проверяем qt.conf
    QString appDir = QCoreApplication::applicationDirPath();
    QString qtConfPath = appDir + "/qt.conf";
    QFileInfo qtConfInfo(qtConfPath);
    if (qtConfInfo.exists()) {
        qDebug() << "qt.conf found at:" << qtConfPath;
        QFile qtConfFile(qtConfPath);
        if (qtConfFile.open(QIODevice::ReadOnly | QIODevice::Text)) {
            QString content = QString::fromUtf8(qtConfFile.readAll());
            qDebug() << "qt.conf content:\n" << content;
            qtConfFile.close();
        }
    } else {
        qWarning() << "qt.conf NOT found at:" << qtConfPath;
    }

    qDebug() << "Qt platform:" << QGuiApplication::platformName();
#ifdef Q_OS_WIN
    // Проверяем наличие критически важных плагинов
    QString pluginsDir = appDir + "/plugins";
    QStringList criticalPlugins = {
        "platforms/qwindows.dll",
        "styles/qwindowsvistastyle.dll"
    };

    qDebug() << "Checking critical plugins in:" << pluginsDir;
    for (const QString& plugin : criticalPlugins) {
        QString pluginPath = pluginsDir + "/" + plugin;
        QFileInfo pluginInfo(pluginPath);
        if (pluginInfo.exists()) {
            qDebug() << "  ✓ Found:" << plugin;
        } else {
            qWarning() << "  ✗ Missing:" << plugin << "at" << pluginPath;
        }
    }

#endif

    // Проверяем версию Qt
    QString qtVersion = QLibraryInfo::version().toString();
    qDebug() << "Qt version:" << qtVersion;
    qDebug() << "Qt location:" << QLibraryInfo::location(QLibraryInfo::PrefixPath);

#ifdef Q_OS_WIN
    // Проверяем наличие debug плагинов (не должны быть в production)
    QDir pluginsDirObj(pluginsDir);
    if (pluginsDirObj.exists()) {
        QStringList debugPlugins;
        QDirIterator it(pluginsDir, QStringList() << "*d.dll", QDir::Files, QDirIterator::Subdirectories);
        while (it.hasNext()) {
            debugPlugins << it.next();
        }
        if (!debugPlugins.isEmpty()) {
            qWarning() << "WARNING: Found" << debugPlugins.size() << "debug plugin(s):";
            for (const QString& debugPlugin : debugPlugins) {
                qWarning() << "  -" << debugPlugin;
            }
            qWarning() << "Debug plugins should not be present in production builds!";
        } else {
            qDebug() << "  ✓ No debug plugins found (correct)";
        }
    }

#endif
    qDebug() << "=== End Plugin Diagnostics ===";
}

int main(int argc, char *argv[])
{
    if(std::setlocale(LC_ALL, "C.UTF-8") == nullptr)
        std::setlocale(LC_ALL, "POSIX");

#if QT_VERSION < QT_VERSION_CHECK(6, 0, 0)
    // GNOME "Large Text" / fractional scaling: let Qt follow desktop DPI before QApplication.
    QCoreApplication::setAttribute(Qt::AA_EnableHighDpiScaling);
    QCoreApplication::setAttribute(Qt::AA_UseHighDpiPixmaps);
#if QT_VERSION >= QT_VERSION_CHECK(5, 14, 0)
    if(!qEnvironmentVariableIsSet("QT_SCALE_FACTOR_ROUNDING_POLICY"))
        QGuiApplication::setHighDpiScaleFactorRoundingPolicy(Qt::HighDpiScaleFactorRoundingPolicy::PassThrough);
#endif
#endif

    // Создаем QApplication
    QApplication a(argc, argv);
#ifdef NMSDK_GUI_PRESENCE
    // Dedicated offscreen integration profiles must never update a real desktop's settings.
    if (qEnvironmentVariableIsSet("NMSDK_PORTAL_TEST_HOME")) {
        const auto dir = QDir::fromNativeSeparators(qEnvironmentVariable("NMSDK_PORTAL_TEST_HOME"));
        if (a.platformName() != "offscreen" || !QDir::isAbsolutePath(dir) || QDir(dir).isRoot() ||
            dir.startsWith("//") || !QFileInfo(dir).isDir() || QFileInfo(dir).isSymLink() ||
            QFileInfo(dir).isJunction()) return 2;
        QSettings::setDefaultFormat(QSettings::IniFormat);
        QSettings::setPath(QSettings::IniFormat,QSettings::UserScope,dir + "/user");
        QSettings::setPath(QSettings::IniFormat,QSettings::SystemScope,dir + "/system");
        const auto file = dir + "/ui-test.ini";
        a.setProperty("uiTestIni",file);
        QSettings settings(file,QSettings::IniFormat);
        settings.setValue("Portal/Offscreen",true);
        settings.sync();
        if (settings.status() != QSettings::NoError) return 2;
    }
    NMSDK::portal::PortalOpening opening;
    if (!opening.prepare(a)) {
        qCritical() << "Invalid or unavailable isolated Designer opening";
        return 2;
    }
#endif
    a.setQuitOnLastWindowClosed(false);
    // Qt may call setlocale(LC_ALL, "") during QApplication init; keep numeric C
    // so strtod/printf and property paths always use '.' as decimal separator.
    std::setlocale(LC_NUMERIC, "C");

    // Регистрируем типы для использования в Qt signals/slots с queued connections
    qRegisterMetaType<NMSDK::UGuiSnapshotPtr>("NMSDK::UGuiSnapshotPtr");

    // Выполняем диагностику плагинов после создания QApplication
    // (QApplication наследуется от QCoreApplication, поэтому можем использовать его методы)
    diagnoseQtPlugins();

    UStyleManager* styleManager = UStyleManager::instance();
    NMSDK::Gui::UiDensityController::instance();
    const auto defaultTheme=NMSDK::Gui::preferences().value("Startup/Theme","Modern Light").toString();
    if (!styleManager->switchTheme(defaultTheme, &a))
        styleManager->applySystemUiFonts(&a);

    QCommandLineParser parser;
    QString description = QStringLiteral("NeuroModeler automation arguments");
    const auto args = QCoreApplication::arguments();
    if (args.contains("--help") || args.contains("--help-all") || args.contains("-h") || args.contains("-?")) {
        const QFileInfo page(QDir(UHelpWindow::manualRoot(nullptr)),
                             scenarios::local("ru/gui-start.html", "en/gui-start.html"));
        if (page.isFile() && page.isReadable())
            description += "\n" + QUrl::fromLocalFile(page.absoluteFilePath()).toString(QUrl::FullyEncoded);
    }
    parser.setApplicationDescription(description);
    parser.addHelpOption();
    const QCommandLineOption configOption(QStringList() << "c" << "config",
                                          "Path to project ini to open.",
                                          "path");
    const QCommandLineOption startCalcOption(QStringList() << "s" << "start-calc",
                                             "Start calculations immediately after launch.");
    const QCommandLineOption calcTimeOption(QStringList() << "t" << "calc-time",
                                            "Calculation time interval in seconds.",
                                            "seconds");
    const QCommandLineOption exitAfterOption(QStringList() << "x" << "exit-after-calc",
                                             "Exit application after calculations finish.");
    const QCommandLineOption watchDebugOption(QStringList() << "watch-debug",
                                              "Log Watch Track/reader/axis window diagnostics to stderr.");
    parser.addOption(configOption);
    parser.addOption(startCalcOption);
    parser.addOption(calcTimeOption);
    parser.addOption(exitAfterOption);
    parser.addOption(watchDebugOption);
    parser.addOption(QCommandLineOption("scenario","Workspace to open (designer, structural-training or neuron-lab).","id"));
    parser.addOption(QCommandLineOption("select-scenario","Show the workspace chooser."));
#ifdef NMSDK_GUI_PRESENCE
    QCommandLineOption portalOpen("portal-open","Open a dispatcher-prepared Fig5 copy.","uuid");
    portalOpen.setFlags(QCommandLineOption::HiddenFromHelp);
    parser.addOption(portalOpen);
#endif
    parser.process(a);
    a.setApplicationVersion(QString::fromLatin1(nmsdk::build_version()));

    auto buildForwardArgs = []() {
        QStringList original = QCoreApplication::arguments();
        std::vector<std::string> storage;
        storage.reserve(original.size());
        std::vector<char*> pointers;

        auto push_arg = [&](const QString& value) {
            storage.emplace_back(value.toLocal8Bit().constData());
            pointers.push_back(storage.back().data());
        };

        if(!original.isEmpty())
            push_arg(original.front());

        auto optionNeedsValue = [](const QString& option) {
            return option == "--config" || option == "-c" ||
                   option == "--calc-time" || option == "-t";
        };

        for(int i=1; i<original.size(); ++i)
        {
            const QString token = original[i];
#ifdef NMSDK_GUI_PRESENCE
            if(token=="--portal-open"){++i;continue;}
#endif
            if(token=="--scenario"){++i;continue;}
            if(token=="--select-scenario" || token.startsWith("--scenario=") ||
               token.startsWith("--config=") || token.startsWith("--calc-time="))continue;
            if(token == "--config" || token == "-c" ||
               token == "--start-calc" || token == "-s" ||
               token == "--calc-time" || token == "-t" ||
               token == "--exit-after-calc" || token == "-x" ||
               token == "--watch-debug")
            {
                if(optionNeedsValue(token) && i + 1 < original.size())
                    ++i;
                continue;
            }
            push_arg(token);
        }

        return std::pair<std::vector<std::string>, std::vector<char*>>{std::move(storage), std::move(pointers)};
    };

    auto [forwardStorage, forwardPointers] = buildForwardArgs();
    int forwardedArgc = static_cast<int>(forwardPointers.size());
    char** forwardedArgv = forwardPointers.data();

    const QString cliConfigPath = parser.value(configOption).trimmed();
    const bool cliStartCalc = parser.isSet(startCalcOption);
    const bool cliExitAfterCalc = parser.isSet(exitAfterOption);
    const bool cliWatchDebug = parser.isSet(watchDebugOption);
    double cliCalcTimeSec = 0.0;
    if(parser.isSet(calcTimeOption))
    {
        bool ok=false;
        const double parsed = parser.value(calcTimeOption).toDouble(&ok);
        if(ok && parsed > 0.0)
            cliCalcTimeSec = parsed;
    }

    d=new QProgressDialog;
    d->setWindowFlag(Qt::WindowStaysOnTopHint);
    d->setLabelText("Launching application");
    d->setCancelButtonText("Отмена");
    d->setWindowModality(Qt::NonModal); // NonModal чтобы окно могло получать события
    d->setAutoClose(false); // Не закрывать автоматически
    d->setAutoReset(false); // Не сбрасывать автоматически
    d->setMinimumDuration(0); // Показывать окно сразу, без задержки
    d->setMaximum(100);
    d->setValue(10);

    // Устанавливаем минимальные размеры явно, чтобы избежать черного прямоугольника
    d->setMinimumSize(400, 100);
    d->resize(400, 100);

    // Применяем стили к окну прогресса явно
    if(styleManager)
    {
        d->setStyleSheet(styleManager->getStyleSheet());
    }

    // Обработка отмены через кнопку Cancel (подключаем ДО show())
    // d is file-scope; MSVC rejects capturing it in [d] (C3495). Globals need no capture.
    QObject::connect(d, &QProgressDialog::canceled, []() {
        g_cancelRequested.store(true);
        if(d)
        {
            // Мгновенно изменяем текст кнопки Cancel на "Cancelling..." для обратной связи
            QPushButton* cancelButton = nullptr;
            // Пробуем найти через buttonBox (стандартный способ для QProgressDialog)
            QDialogButtonBox* buttonBox = d->findChild<QDialogButtonBox*>();
            if(buttonBox)
            {
                cancelButton = buttonBox->button(QDialogButtonBox::Cancel);
            }
            // Если не нашли через buttonBox, ищем все кнопки и выбираем ту, у которой текст "Отмена"
            if(!cancelButton)
            {
                QList<QPushButton*> buttons = d->findChildren<QPushButton*>();
                for(QPushButton* btn : buttons)
                {
                    if(btn->text() == "Отмена" || btn->text() == "Cancel")
                    {
                        cancelButton = btn;
                        break;
                    }
                }
            }
            if(cancelButton)
            {
                cancelButton->setText("Cancelling...");
                // Немедленно обрабатываем события для обновления UI
                QApplication::processEvents(QEventLoop::AllEvents, 0);
            }
            d->setLabelText("Отмена инициализации...");
        }
    });

    // Показываем окно
    d->show();
    d->raise(); // Поднимаем окно наверх
    d->activateWindow(); // Активируем окно для получения фокуса

    // Принудительно обрабатываем события несколько раз для полной отрисовки окна
    // Это критично для избежания черного прямоугольника при первом показе
    for(int i = 0; i < 5; ++i)
    {
        QApplication::processEvents(QEventLoop::AllEvents, 0);
        d->repaint();
        d->update();
        QApplication::processEvents(QEventLoop::AllEvents, 0);
    }

    std::string default_user_name;
    QString name = qgetenv("USER");
    if (name.isEmpty())
        name = qgetenv("USERNAME");
    default_user_name = name.toLocal8Bit().constData();

    RDK::UAppCore<RDK::UApplication, UEngineControlQt, RDK::UProject, RDK::UServerControl, RDK::UTestManager, RDK::URpcDispatcher, RDK::URpcDecoderInternal, RDK::URpcDecoderCommon, UServerTransportTcpQt, RDK::UProjectDeployerQt> AppCore(progress_bar_callback);

    // Сброс флага отмены перед инициализацией
    g_cancelRequested.store(false);

    // Создаем таймер для периодической обработки событий во время длительных блокирующих операций инициализации
    // Это критично для обеспечения отзывчивости окна прогресса, особенно во время InitRTlibs, BuildStorage, LoadClassesDescription
    // Таймер обрабатывает события даже после отмены, чтобы UI мог обновиться (например, текст кнопки "Cancelling...")
    QTimer* eventTimer = new QTimer(&a);
    QObject::connect(eventTimer, &QTimer::timeout, []() {
        // Обрабатываем события пока окно прогресса существует
        // Это позволяет окну получать сообщения даже во время длительных блокирующих операций
        if(d) {
            QApplication::processEvents(QEventLoop::AllEvents, 0);
        }
    });
    eventTimer->start(50); // Обрабатывать события каждые 50 мс для обеспечения отзывчивости

    QString startupIni = "NeuroModeler.ini";
    QString startupLog = QApplication::applicationDirPath()+"/EventsLog/";
#ifdef NMSDK_GUI_PRESENCE
    if (opening.enabled()) {
        opening.isolate(AppCore.application,AppCore.serverControl);
        startupIni = opening.profile()+"/NeuroModeler.ini";
        startupLog = opening.profile()+"/EventsLog/";
    }
#endif
    if (!NMSDK::launcher::apply(AppCore.application,startupIni,startupLog)) {
        qCritical() << "Invalid or inaccessible personal application profile.";
        return 2;
    }
     int init_res=AppCore.Init(QApplication::applicationFilePath().toLocal8Bit().constData(), startupIni.toLocal8Bit().constData(),
                  startupLog.toLocal8Bit().constData(), default_user_name,
                  forwardedArgc, forwardedArgv);

     // Останавливаем таймер после завершения инициализации (включая случай отмены)
     eventTimer->stop();
     delete eventTimer;

     // Проверка отмены после инициализации
     if(g_cancelRequested.load())
     {
         if(d)
         {
             d->hide();
             delete d;
             d = NULL;
         }
         return 1; // Код отмены
     }

     if(init_res != 0)
      return init_res;

    // Before a project opens, the diagram stores its cache under ConfigsMainPath.
    // The launcher and the dispatcher use absolute startup INIs. Keep this
    // writable fallback in their respective profiles, away from packaged assets.
    if (QDir::isAbsolutePath(startupIni)) {
        const auto work = QString::fromLocal8Bit(AppCore.application.GetWorkDirectory().c_str());
        if (!QDir::isAbsolutePath(work)) {
            qCritical() << "Missing personal Designer working directory.";
            return 2;
        }
        const auto configs = QDir(work).absoluteFilePath("Configs/");
        AppCore.application.SetConfigsMainPath(configs.toLocal8Bit().constData());
    }

#ifdef NMSDK_GUI_PRESENCE
    if (opening.enabled()) {
        if (!AppCore.application.IsInit() || AppCore.application.IsTestMode() ||
            AppCore.application.GetProjectOpenFlag() || !AppCore.application.GetLastProjectsList().empty() ||
            !AppCore.startProjectName.empty() || AppCore.autoexecLastProjectFlag ||
            AppCore.autoStartProjectFlag || AppCore.exitAfterCalcFlag || AppCore.calcTimeIntervalSec != 0. ||
            AppCore.hideAdminForm || AppCore.startMinimized || AppCore.serverAutostartFlag ||
            AppCore.serverAddress != "127.0.0.1" || AppCore.serverPort != 0) {
            qCritical() << "Unexpected startup configuration for isolated Designer";
            return 2;
        }
    }
#endif
    if(!cliConfigPath.isEmpty())
    {
        AppCore.startProjectName = cliConfigPath.toLocal8Bit().constData();
        AppCore.autoexecLastProjectFlag = 0;
    }
    // The automatic start inside PostInit can finish a whole fast batch
    // before configureAutomation has installed the per-channel limit.
    if(parser.isSet("select-scenario") || parser.value("scenario")=="structural-training" || parser.value("scenario")=="neuron-lab"){
        AppCore.autoStartProjectFlag=0;
        AppCore.exitAfterCalcFlag=0;
        AppCore.hideAdminForm=0;
        AppCore.startMinimized=0;
    }
    const bool startAfterOpen = cliStartCalc || AppCore.autoStartProjectFlag;
    AppCore.autoStartProjectFlag = 0;
    if(cliCalcTimeSec > 0.0)
        AppCore.calcTimeIntervalSec = cliCalcTimeSec;
    if(cliExitAfterCalc)
        AppCore.exitAfterCalcFlag = 1;
    if(cliWatchDebug)
    {
        NMSDK::WatchDebug::setEnabled(true);
        std::fprintf(stderr, "[WatchDebug] enabled via --watch-debug\n");
        std::fflush(stderr);
    }

    auto& application=AppCore.application;
    QString initialProject=QString::fromLocal8Bit(AppCore.startProjectName.c_str());
    if(initialProject.isEmpty() && AppCore.autoexecLastProjectFlag && !application.GetLastProjectsList().empty())
        initialProject=QString::fromLocal8Bit(application.GetLastProjectsList().front().c_str());
    AppCore.startProjectName.clear();
    AppCore.autoexecLastProjectFlag=0;
    if(int code=AppCore.PostInit())return code;
    d->hide();delete d;d=nullptr;
#ifdef NMSDK_GUI_PRESENCE
    // The local client and the IPC handler share a single revision history.
    NMSDK::portal::DesignerCommands designerCommands;
    NMSDK::portal::DesignerPractice designerPractice;
    NMSDK::portal::LabCommands labCommands;
    NMSDK::portal::DesktopPresence presence;
    QPointer<NMSDK::lab::NeuronLabMainWindow> labHost;
    QPointer<NMSDK::structural::ui::StructuralTrainingMainWindow> trainingHost;
#endif
    scenarios::ScenarioController controller;
    using scenarios::local;
    controller.installStartupHelp=[&application](QDialog& dialog){
        new UContextHelp(&dialog,&application,"index.html",scenarios::local("ru","en"));
    };
    QPointer<UGEngineControlWidget> designerHost;
    // Other scenarios can close while the designer is hidden. Keep the
    // event loop alive if saving that project's files fails.
    controller.requestExit=[&]{
        if(designerHost && designerHost->shellController())
            designerHost->shellController()->requestApplicationExit();
        else if(controller.canExit())
            qApp->quit();
    };
    bool startup=true;
    controller.registry.add({"designer",local("Общий (Проектирование)","General (Design)"),
       local("Собирайте модели из компонентов, настраивайте связи и параметры. Запускайте расчёты и наблюдайте сигналы на графиках.",
             "Build models from components, edit connections and parameters, run simulations and inspect signals."),
       scenarios::designerArt,"Design"},[&]{
        auto designer=std::make_unique<DesignerScenario>();
        designer->host=std::make_unique<UGEngineControlWidget>(nullptr,&application);
        auto& w=*designer->host;
        designerHost=&w;
        auto* shell = new UGuiShellController(&w, &w);
        w.setShellController(shell);
        auto* strip = new UEngineControlStripWidget(shell, &AppCore.application);
        shell->setStrip(strip);
        strip->bindHost(&w);
        shell->installWindowMenuActions();
#ifdef NMSDK_GUI_PRESENCE
        designerPractice.install(w);
        designerCommands.install(w,presence,[&]{return projectLabel(application);},[&]{
            return designerHost && !controller.isSwitching() &&
                   controller.activeWindow()==designerHost.data();
        });
        NMSDK::portal::installNativeQueue(w,presence,[&] {
            if (!designerHost || controller.isSwitching() || controller.activeWindow()!=designerHost.data())
                return QJsonObject{{"ok",false},{"error","designer_unavailable"}};
            return designerCommands.handle(*designerHost,projectLabel(application),
                                          {{"action","inspect"},{"id",presence.id()}});
        });
#endif
        w.setProperty("workspaceCaption"," · Design");
        NMSDK::structural::ui::routeTrainingComponents(w,[&controller](const UComponentGuiContext& component){
            controller.start("structural-training",{},false,true,component);
        });
        NMSDK::lab::installLabCopyAction(w,application,[&controller](QString path){controller.start("neuron-lab",path,false,false);});
        shell->loadSettings(QString::fromStdString(AppCore.guiShellPreset));

#ifdef RDK_USE_LLM
        // Default: ShowLlmAssistantMenu=0 → skip LLM entirely (no index/provider cost on startup).
        // Enable via NeuroModeler.ini General/ShowLlmAssistantMenu=1 or NMSDK_LLM_ENABLE=1.
        if(NmsdkLlmRuntimeEnabled(AppCore.showLlmAssistantMenu))
        {
            // Non-blocking: core init runs on a worker thread; UI registers when ready.
            NmsdkRegisterLlm(&w, &AppCore.application, AppCore.showLlmAssistantMenu);
        }
#endif


#ifdef NMSDK_GUI_PRESENCE
        shell->confirmExit=[&]{
            return designerCommands.confirmExit([&controller]{return controller.canExit();});
        };
        controller.allowSwitch=[&]{return !designerCommands.applicationActive();};
#else
        shell->confirmExit=[&controller]{return controller.canExit();};
#endif
        designer->shell=shell;
        designer->open=[&,shell](const QString& file){
            shell->applyStartupVisibility(startup && AppCore.hideAdminForm!=0,startup && AppCore.startMinimized!=0);
#ifdef NMSDK_GUI_PRESENCE
            if (opening.enabled() && startup) {
                opening.open(application,file);
                return;
            }
#endif
            if(application.GetProjectOpenFlag()){
                RDK::UIVisualControllerStorage::AfterLoadProject();
            }else{
                const QString path=file.isEmpty()?initialProject:file;
                if(!path.isEmpty())application.OpenProject(path.toLocal8Bit().constData());
            }
        };
        return designer;
    });
    controller.registry.add(NMSDK::structural::ui::trainingScenario(),[&]{
        auto training=std::make_unique<NMSDK::structural::ui::StructuralTrainingMainWindow>(application);
#ifdef NMSDK_GUI_PRESENCE
        trainingHost=training.get();
#endif
        return training;
    });
    controller.registry.add(NMSDK::lab::labScenario(),[&]{
        auto window=std::make_unique<NMSDK::lab::NeuronLabMainWindow>();
#ifdef NMSDK_GUI_PRESENCE
        labHost=window.get();
#endif
        return window;
    });
    auto scenario=parser.value("scenario");
    bool choose=parser.isSet("select-scenario");
    const bool automation=cliStartCalc || cliExitAfterCalc || parser.isSet(calcTimeOption) ||
        application.IsTestMode() || startAfterOpen || AppCore.exitAfterCalcFlag || AppCore.hideAdminForm || AppCore.startMinimized;
    if((!scenario.isEmpty() && (!controller.registry.factories.count(scenario) || choose)) ||
       (automation && (choose || (!scenario.isEmpty() && scenario!="designer")))){
        qCritical()<<"Invalid scenario or conflicting automation options";return 2;
    }
    if(!choose && scenario.isEmpty() && (automation || !cliConfigPath.isEmpty()))scenario="designer";
#ifdef NMSDK_EDUCATION_TEST
    scenario="designer";choose=false;
#endif
    if(!controller.start(scenario,cliConfigPath,choose,!automation && cliConfigPath.isEmpty())) {
#ifdef NMSDK_GUI_PRESENCE
        if (opening.enabled()) return 2;
#endif
        return 0;
    }
    startup=false;
    auto configureAutomation = [&]()
    {
        if(AppCore.calcTimeIntervalSec > 0.0 && AppCore.application.GetProjectOpenFlag())
        {
            const auto& config = AppCore.application.GetProjectConfig();
            const int channel_count = std::max(1, config.NumChannels);
            for(int channel = 0; channel < channel_count; ++channel)
            {
                auto env = RDK::GetEnvironmentLock(channel);
                if(env)
                    env->SetMaxCalcTime(AppCore.calcTimeIntervalSec);
            }
        }
        if(AppCore.exitAfterCalcFlag)
        {
            QTimer* monitor = new QTimer(QApplication::instance());
            QObject::connect(monitor, &QTimer::timeout, [&]()
            {
#ifdef NMSDK_GUI_PRESENCE
                if(designerCommands.applicationActive())return;
#endif
                if(!AppCore.application.GetProjectOpenFlag())
                    return;
                const auto& cfg = AppCore.application.GetProjectConfig();
                const int channel_count = std::max(1, cfg.NumChannels);
                for(int channel = 0; channel < channel_count; ++channel)
                {
                    auto env = RDK::GetEnvironmentLock(channel);
                    if(env && !env->IsCalcFinished())
                        return;
                }
                QApplication::quit();
            });
            monitor->start(500);
        }
    };

    configureAutomation();
    if(startAfterOpen && AppCore.application.GetProjectOpenFlag())
        AppCore.application.StartChannel(-1);

    RDK::UIVisualControllerStorage::UpdateInterface(true);

#ifdef NMSDK_EDUCATION_TEST
    auto& w=*designerHost;
    if (qEnvironmentVariableIsSet("NMSDK_TEST_WATCH"))
        Develop2Test::watchSmoke(w);
    else
        EducationTest::capture(AppCore.application, w);
#endif
#ifdef NMSDK_GUI_PRESENCE
    if (opening.enabled() && (!designerHost || controller.activeWindow()!=designerHost.data() ||
                              !opening.ready(application,*designerHost))) {
        qCritical() << "Isolated Fig5 did not open in a stopped, visible Designer";
        return 2;
    }
    const auto readDesktop=[&]{
        auto state=controller.windowSnapshot();
        // Keep the worker attached to its owning workspace while the user
        // visits another scenario. A failed activation has no public row.
        if(labHost){
            const auto windows=state.value("windows").toArray();
            for(const auto& item:windows){
                if(item.toObject().value("scenario")=="neuron-lab"){
                    state["lab"]=labHost->portalState();
                    break;
                }
            }
        }
        const bool open=application.GetProjectOpenFlag();
        state["project"]=QJsonObject{{"open",open},{"label",open?projectLabel(application):QStringLiteral("")},
                                     {"channels",open?application.GetNumChannels():0}};
        return state;
    };
    auto lastStable=readDesktop();
    const bool registered = presence.start([&]() -> QJsonObject {
        // A modal dialog can run a nested event loop between suspend() and activate().
        if(controller.isSwitching()){
            auto state=lastStable;
            state["switching"]=true;
            return state;
        }
        lastStable=readDesktop();
        return lastStable;
    },[&](const QJsonObject& command) -> QJsonObject {
        if (NMSDK::portal::laboratory::validCommand(command)) {
            return labCommands.handle(command,[&]() -> QJsonObject {
                if (command.value("action")=="trainingEvidence") {
                    if (!trainingHost || controller.isSwitching() || controller.activeWindow()!=trainingHost.data() ||
                        !trainingHost->isVisible() || trainingHost->isMinimized())
                        return {{"ok",false},{"error","lab_unavailable"}};
                    if (QApplication::activeModalWidget() || QApplication::activePopupWidget())
                        return {{"ok",false},{"error","editor_busy"}};
                    return {{"ok",true},{"evidence",trainingHost->courseEvidence()}};
                }
                if (!labHost || controller.isSwitching())
                    return {{"ok",false},{"error","lab_unavailable"}};
                const bool readingPractice=command.value("action")=="labEvidence";
                if (readingPractice || NMSDK::portal::laboratory::changesRun(command.value("action"))) {
                    if (controller.activeWindow()!=labHost.data() || !labHost->isVisible() || labHost->isMinimized())
                        return {{"ok",false},{"error","lab_unavailable"}};
                    if (QApplication::activeModalWidget() || QApplication::activePopupWidget())
                        return {{"ok",false},{"error","editor_busy"}};
                }
                if (readingPractice) return {{"ok",true},{"evidence",labHost->courseEvidence()}};
                return labHost->portalCommand(command);
            });
        }
        if(!designerHost || (command.value("action")!="receipt" &&
            (controller.isSwitching() || controller.activeWindow()!=designerHost.data())))
            return {{"ok",false},{"error","designer_unavailable"}};
        if (command.value("action")=="designerEvidence") {
            if (!designerHost->isVisible() || designerHost->isMinimized())
                return {{"ok",false},{"error","designer_unavailable"}};
            if (QApplication::activeModalWidget() || QApplication::activePopupWidget())
                return {{"ok",false},{"error","editor_busy"}};
            return {{"ok",true},{"operation","designerEvidence"},{"nonce",command.value("nonce")},
                    {"evidence",designerPractice.courseEvidence()}};
        }
        return designerCommands.handle(*designerHost,projectLabel(application),command);
    },[&]{ return opening.token(application); });
    if (opening.enabled() && !registered) {
        qCritical() << "Cannot register isolated Designer";
        return 2;
    }
#endif
    const int result=a.exec();
#ifdef NMSDK_GUI_PRESENCE
    presence.stop();
    designerCommands.shutdown();
#endif
    if(application.GetProjectOpenFlag() && !application.CloseProject())
    {
        qCritical() << "Failed to close the project on exit. Check the project log for autosave errors.";
        return result != 0 ? result : 1;
    }
    return result;
}

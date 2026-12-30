#pragma once

#include "DesignerFig5.h"
#include "UGEngineControlWidget.h"
#include "../ResearchPortal/CanonicalFig5.h"
#include "../ResearchPortal/DesktopPresence.protocol.h"
#include "../ResearchPortal/RunFiles.h"
#include "../../Rdk/Core/Application/Qt/UServerTransportTcpQt.h"
#include "../../Rdk/Core/Engine/ProjectRevision.h"
#include "../../Rdk/Core/Utilities/UIniFile.h"
#include <QApplication>
#include <QDir>
#include <QFile>
#include <QSettings>
#include <memory>

namespace NMSDK::portal {

// Both PostInit and the TCP widget constructor call SetServerBinding.
// The Qt implementation briefly listens even when auto-start is off.
// In a dispatcher-created process defer this until the user applies
// settings explicitly. The regular desktop keeps its original transport.
class OpeningTransport final : public UServerTransportTcpQt {
public:
    bool starting = true;
    void SetServerBinding(std::string& address,int port) override
    {
        if (starting || address.empty()) return;
        deferred_ = false;
        UServerTransportTcpQt::SetServerBinding(address,port);
    }
    std::string GetServerBindingInterfaceAddress() override
    {
        return deferred_ ? "127.0.0.1" : UServerTransportTcpQt::GetServerBindingInterfaceAddress();
    }
    int GetServerBindingPort() const override
    {
        return deferred_ ? 0 : UServerTransportTcpQt::GetServerBindingPort();
    }
    bool ServerIsActive() override { return !deferred_ && UServerTransportTcpQt::ServerIsActive(); }
    void ServerStart() override { if (!deferred_) UServerTransportTcpQt::ServerStart(); }
private:
    bool deferred_ = true;
};

class PortalOpening final {
public:
    bool enabled() const { return !token_.isEmpty(); }
    QString profile() const { return profile_; }

    // Validate before reading GUI preferences. Do not let Qt automation,
    // a scenario selector or unparsed positional arguments reach the engine.
    bool prepare(QApplication& app)
    {
        const auto args = app.arguments().mid(1);
        bool requested = false;
        for (const auto& arg : args)
            if (arg == "--portal-open" || arg.startsWith("--portal-open=")) requested = true;
        if (!requested) return true;
        if (args.size() != 6) return false;
        QJsonObject options;
        for (int i=0; i<6; i+=2) options.insert(args[i],args[i+1]);
        if (!designer::validUuid(options.value("--portal-open")) ||
            options.value("--scenario") != "designer") return false;

        const auto root = QDir::currentPath();
        project_ = QDir(root).filePath("Fig5");
        file_ = project_ + "/project.ini";
        const auto path = QDir::fromNativeSeparators(options.value("--config").toString());
        if (QDir(root).isRoot() || root.startsWith("//") || !QDir::isAbsolutePath(path) ||
            !samePath(path,file_) || QString::fromLocal8Bit(file_.toLocal8Bit()) != file_ ||
            !verifyOriginalFig5(project_)) return false;

        // A fresh profile is required even if another instance once used the
        // same working directory. AppCore also looks up a relative .user.ini.
        if (!QDir(root).mkdir("Profile")) return false;
        profile_ = QDir(root).filePath("Profile");
        if (!QDir::setCurrent(profile_) || !writeIni()) return false;
        QSettings::setDefaultFormat(QSettings::IniFormat);
        QSettings::setPath(QSettings::IniFormat,QSettings::UserScope,profile_ + "/user");
        QSettings::setPath(QSettings::IniFormat,QSettings::SystemScope,profile_ + "/system");
        const auto ini = profile_ + "/ui.ini";
        app.setProperty("uiTestIni",ini);
        QSettings settings(ini,QSettings::IniFormat);
        settings.setValue("Ui/v1/IgnoreLegacy",true);
        settings.sync();
        if (settings.status() != QSettings::NoError) return false;
        qunsetenv("RDK_LOG_JSON_PATH");
        qputenv("NMSDK_LLM_ENABLE","0");
        token_ = options.value("--portal-open").toString();
        return true;
    }

    void isolate(RDK::UApplication& app, RDK::UServerControl& server)
    {
        app.SetWorkDirectory((profile_ + "/").toLocal8Bit().constData());
        transport_ = std::make_unique<OpeningTransport>();
        transport_->SetApplication(&app);
        server.SetServerTransport(transport_.get());
        server.SetAutoStartFlag(false);
    }

    void open(RDK::UApplication& app, const QString& path)
    {
        if (app.GetProjectOpenFlag() || !samePath(QDir::fromNativeSeparators(path),file_) ||
            !verifyOriginalFig5(project_)) return;
        RDK::TProjectLoadDiagnostics diagnostics;
        if (!app.OpenProject(file_.toLocal8Bit().constData(),&diagnostics) || !diagnostics.isValid ||
            diagnostics.channelsTotal != 1 || diagnostics.channelsLoaded != 1 ||
            !diagnostics.missingFiles.empty() || !diagnostics.failedChannels.empty()) return;
        opening_ = RDK::ProjectRevision::opening();
    }

    // No disk access or serialization on the periodic discovery path. A
    // close and reopen of the very same file is a different opening.
    QString token(const RDK::UApplication& app) const
    {
        if (!opening_ || opening_ != RDK::ProjectRevision::opening() || !app.GetProjectOpenFlag())
            return {};
        const auto dir = QDir::fromNativeSeparators(QString::fromLocal8Bit(app.GetProjectPath().c_str()));
        const auto name = QString::fromLocal8Bit(app.GetProjectFileName().c_str());
        return samePath(QDir::cleanPath(dir),project_) && name == "project.ini" ? token_ : QString();
    }

    bool ready(RDK::UApplication& app, UGEngineControlWidget& host)
    {
        if (token(app).isEmpty() || !host.isVisible() || host.isMinimized() ||
            host.calculationScheduled() || !MCore_IsChannelInit(0) ||
            !designerFig5(app,publishedFig5) || app.CheckCalcState(0)!=RDK::UEngineControl::csStopped)
            return false;
        auto* worker = app.GetEngineControl()->GetEngineThread(0);
        if (!worker || worker->IsCalcStarted() || !worker->WaitForCalculationComplete(0)) return false;
        {
            const auto env = RDK::GetEnvironmentLock(0);
            if (!env || !env->IsInit() || env->GetTime().GetTime() != 0) return false;
        }
        QString error;
        if (!canonicalFig5(publishedFig5,error)) return false;
        app.GetServerControl()->SetAutoStartFlag(false);
        if (!transport_ || transport_->ServerIsActive() || transport_->GetServerBindingPort()!=0 ||
            transport_->GetServerBindingInterfaceAddress()!="127.0.0.1") return false;
        transport_->starting = false;
        return true;
    }

private:
    static bool samePath(const QString& a, const QString& b)
    {
#ifdef Q_OS_WIN
        return a.compare(b,Qt::CaseInsensitive)==0;
#else
        return a == b;
#endif
    }

    bool writeIni() const
    {
        const QDir binary(QCoreApplication::applicationDirPath());
        RDK::UIniFile<char> installed;
        if (!installed.LoadFromFile(binary.filePath("NeuroModeler.ini").toLocal8Bit().constData()))
            return false;
        // Import resource locations, never startup actions, user overrides,
        // database credentials, logging targets or server settings.
        QByteArray text = "[General]\nAutoexecLastProjectFlag=0\nAutoStartProjectFlag=0\n"
                          "ExitAfterCalcFlag=0\nHideAdminForm=0\nStartMinimized=0\n";
        for (const auto* key : {"LibrariesPath","ClDescPath","ConfigsMainPath","WatchPresetsPath"}) {
            const std::string raw = installed("General",key,"");
            if (raw.empty() || raw.find_first_of("\r\n\0",0,3) != std::string::npos) return false;
            const auto path = QDir::fromNativeSeparators(QString::fromLocal8Bit(raw.c_str()));
            const auto absolute = QDir::cleanPath(binary.absoluteFilePath(path));
            if (absolute.startsWith("//") || absolute.contains('\n') || absolute.contains('\r')) return false;
            text += QByteArray(key) + '=' + absolute.toLocal8Bit() + "/\n";
        }
        text += "[Server]\nAutostartServer=0\nBindAddress=127.0.0.1\nBindPort=0\n"
                "[Log]\nLogCreationMode=3\nDebugMode=0\nCoutLogMode=1\n";
        QFile ini(profile_ + "/NeuroModeler.ini");
        return ini.open(QIODevice::WriteOnly | QIODevice::NewOnly) &&
               ini.write(text)==text.size() && ini.flush();
    }

    QString token_, project_, file_, profile_;
    std::uint64_t opening_ = 0;
    std::unique_ptr<OpeningTransport> transport_;
};

} // namespace NMSDK::portal

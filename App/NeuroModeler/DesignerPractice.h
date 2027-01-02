#pragma once

#include "UGEngineControlWidget.h"
#include "rdk_cpp_initdll.h"
#include "Application/UEngineControl.h"
#include "Engine/ProjectRevision.h"
#include <QCryptographicHash>
#include <QDateTime>
#include <QDir>
#include <QFile>
#include <QFileInfo>
#include <QJsonArray>
#include <QJsonDocument>
#include <QJsonObject>
#include <QPointer>
#include <QUuid>

namespace NMSDK::portal {

// Local, synchronous observations of the three explicit Designer actions.
// An open file, a browser command or automatic saving alone proves nothing.
class DesignerPractice final : public QObject {
    using Host = UGEngineControlWidget;
    using Action = Host::ProjectFileAction;
    enum class Phase { Empty, Creating, Created, Saving, Saved, Loading, Reopened };
    struct State {
        Phase phase = Phase::Empty;
        QString file;
        std::uint64_t opening = 0, edits = 0;
        QJsonArray events;
        QByteArray fingerprint;
        QJsonObject evidence;
    };
    QPointer<Host> host_;
    State state_;

    static QString hash(const QJsonArray& data) {
        return QString::fromLatin1(QCryptographicHash::hash(
            QJsonDocument(data).toJson(QJsonDocument::Compact), QCryptographicHash::Sha256).toHex());
    }

    static QString eventId() {
        return QUuid::createUuid().toString(QUuid::WithoutBraces);
    }

    static QString address(const RDK::UApplication& app) {
        const auto path = QString::fromLocal8Bit((app.GetProjectPath() + app.GetProjectFileName()).c_str());
        const QFileInfo ini(path);
        if (!ini.isFile() || ini.isSymLink() || ini.fileName() != "project.ini") return {};
        return ini.canonicalFilePath();
    }

    // Only the three files of a simple, one-channel model. Paths and file
    // contents stay in this process and are never fields of a course row.
    static QByteArray fingerprint(const RDK::UApplication& app, const QString& file) {
        const auto& channel = app.GetProjectConfig().ChannelsConfig[0];
        QCryptographicHash digest(QCryptographicHash::Sha256);
        const auto parent = QFileInfo(file).dir();
        for (const auto& name : {std::string("project.ini"), channel.ModelFileName, channel.ParametersFileName}) {
            const QString leaf = QString::fromLocal8Bit(name.c_str());
            if (leaf.isEmpty() || QDir::fromNativeSeparators(leaf) != QFileInfo(leaf).fileName()) return {};
            QFile input(parent.filePath(leaf));
            const QFileInfo info(input);
            if (!info.isFile() || info.isSymLink() || !input.open(QIODevice::ReadOnly)) return {};
            const qint64 size = input.size();
            if (size < 1 || size > 2 * 1024 * 1024) return {};
            const auto bytes = input.read(size + 1);
            if (bytes.size() != size || !input.atEnd() || input.error() != QFileDevice::NoError) return {};
            digest.addData(QCryptographicHash::hash(bytes, QCryptographicHash::Sha256));
        }
        return digest.result();
    }

    template<class T>
    static bool value(const RDK::UContainer& component, const char* name, T expected) {
        const auto property = component.FindProperty(name);
        const auto field = dynamic_cast<RDK::UVBaseDataProperty<T>*>(property.Get());
        return field && field->GetType() == ::ptPubParameter && !field->IsConnected() &&
               !field->UsesExternalDataSource() && field->GetData() == expected;
    }

    static bool diagram(const RDK::UApplication& app) {
        const auto& channel = app.GetProjectConfig().ChannelsConfig[0];
        if (channel.GlobalTimeStep != 8000 || channel.DefaultTimeStep != 8000 ||
            channel.UseIndTimeStepFlag) return false;
        {
            const auto engine = RDK::GetEngineLock(0);
            if (!engine || engine->Model_GetDefaultTimeStep() != 8000) return false;
        }
        const auto model = RDK::GetModelLock<RDK::UNet>(0);
        if (!model || model->GetNumComponents() != 3 || model->GetTimeStep() != 8000) return false;
        const auto source = model->GetComponentL("PGenerator", true);
        if (!source || source->GetCompClassName() != "NPGenerator" || !source->GetActivity() ||
            source->GetTimeStep() != 8000 || !value(*source, "Delay", .1) ||
            !value(*source, "PulseLength", .001) || !value(*source, "Frequency", 5.) ||
            !value(*source, "FrequencyDeviation", 0.) || !value(*source, "Amplitude", 1.)) return false;
        const auto neuron = [&](const char* name, int mode, double gain) {
            const auto node = model->GetComponentL(name, true);
            return node && node->GetCompClassName() == "NArticleNeuron" && node->GetActivity() &&
                   node->GetTimeStep() == 8000 && value(*node, "Ns", 1) && value(*node, "Nd", 0) &&
                   value(*node, "Nsyn", 1) && value(*node, "Mode", mode) && value(*node, "Gain", gain);
        };
        if (!neuron("CSNM", 3, .3) || !neuron("IaF", 2, 1.)) return false;
        RDK::UStringLinksList links;
        auto net = RDK::dynamic_pointer_cast<RDK::UNet>(RDK::UEPtr<RDK::UContainer>(model.Get()));
        net->GetLinks(links, net);
        int csnm = 0, iaf = 0;
        for (int i = 0; i < links.size(); ++i) {
            const auto& link = links.GetData()[i];
            if (link.Item.Id != "PGenerator" || link.Item.Name != "Output" || link.Item.Index != -1) return false;
            for (const auto& target : link.Connector) {
                if (target.Name != "Input" || target.Index != -1) return false;
                if (target.Id == "CSNM") ++csnm;
                else if (target.Id == "IaF") ++iaf;
                else return false;
            }
        }
        return csnm == 1 && iaf == 1;
    }

    RDK::UApplication* stopped() const {
        if (!host_ || !host_->isVisible() || host_->isMinimized() || host_->calculationScheduled() ||
            host_->hasPendingEditor()) return nullptr;
        auto* app = host_->engineApplication();
        if (!app || !app->GetProjectOpenFlag() || app->GetNumChannels() != 1 ||
            app->GetProjectConfig().ChannelsConfig.size() != 1) return nullptr;
        auto* thread = app->GetEngineControl()->GetEngineThread(0);
        return thread && !thread->IsCalcStarted() && thread->WaitForCalculationComplete(0) &&
            app->CheckCalcState(0) == RDK::UEngineControl::csStopped ? app : nullptr;
    }

    bool current(const RDK::UApplication& app) const {
        return state_.opening == RDK::ProjectRevision::opening() &&
               state_.edits == RDK::ProjectRevision::edits() && state_.file == address(app) &&
               diagram(app) && !host_->hasUnsavedModelChanges() &&
               state_.fingerprint == fingerprint(app, state_.file);
    }

    bool observe(Action action) {
        namespace rev = RDK::ProjectRevision;
        if (action == Action::CreateBegin) {
            state_ = {};
            state_.phase = Phase::Creating;
            return true;
        }
        if (state_.phase == Phase::Empty || state_.phase == Phase::Reopened) return false;
        auto* app = stopped();
        if (!app) return false;
        const auto path = address(*app);
        if (path.isEmpty()) return false;
        if (action == Action::SimpleCreated && state_.phase == Phase::Creating) {
            const auto model = RDK::GetModelLock(0);
            if (!model || model->GetNumComponents() != 0) return false;
            state_.file = path;
            state_.opening = rev::opening();
            state_.events = {eventId()};
            state_.phase = Phase::Created;
            return true;
        }
        if (path != state_.file) return false;
        if (action == Action::ConfigLoaded && state_.phase == Phase::Loading) {
            if (rev::opening() == state_.opening || !diagram(*app) || host_->hasUnsavedModelChanges() ||
                state_.fingerprint != fingerprint(*app, path)) return false;
            state_.opening = rev::opening();
            state_.edits = rev::edits();
            state_.events.append(eventId());
            const auto run = hash({"course-evidence/1", "designer", state_.events});
            const auto proof = hash({"course-practice/1", "window", "03", "reopen-diagram", run,
                                     QJsonArray{QString::fromLatin1(state_.fingerprint.toHex())}});
            state_.evidence = {{"topic", "03"}, {"skill", "desktop"}, {"action", "reopen-diagram"},
                               {"interface", "window"}, {"runKey", run}, {"proofKey", proof},
                               {"completedAt", double(QDateTime::currentMSecsSinceEpoch())}};
            state_.phase = Phase::Reopened;
            return true;
        }
        if (rev::opening() != state_.opening) return false;
        if (action == Action::SaveBegin &&
            (state_.phase == Phase::Created || state_.phase == Phase::Saving || state_.phase == Phase::Saved)) {
            state_.phase = Phase::Saving;
            return true;
        }
        if (action == Action::ConfigSaved && state_.phase == Phase::Saving) {
            state_.phase = Phase::Created;
            if (!diagram(*app) || host_->hasUnsavedModelChanges()) return true; // allow correction
            state_.fingerprint = fingerprint(*app, path);
            if (state_.fingerprint.isEmpty()) return false;
            state_.edits = rev::edits();
            state_.events = {state_.events.at(0), eventId()};
            state_.phase = Phase::Saved;
            return true;
        }
        if (action == Action::LoadBegin && state_.phase == Phase::Saved && current(*app)) {
            state_.phase = Phase::Loading;
            return true;
        }
        return false;
    }

public:
    void install(Host& host) {
        if (host_) QObject::disconnect(host_, nullptr, this, nullptr);
        host_ = &host;
        state_ = {};
        QObject::connect(&host, &Host::projectFileAction, this, [this](Action action) {
            try {
                if (!observe(action)) state_ = {};
            } catch (...) {
                state_ = {}; // an optional observation must not interrupt a project action
            }
        });
    }

    QJsonArray courseEvidence() const {
        if (state_.phase != Phase::Reopened) return {};
        try {
            auto* app = stopped();
            if (app && current(*app)) return {state_.evidence};
        } catch (...) {}
        return {};
    }
};
} // namespace NMSDK::portal

#pragma once

#include "../../Rdk/Deploy/Include/rdk_application.h"
#include "../../Rdk/Core/Engine/ProjectRevision.h"
#include <QDir>
#include <QFileInfo>
#include <QTemporaryDir>
#include <memory>

namespace NMSDK::portal {

// Scoped to the stopped, verified, single-channel Fig5 in the GUI thread.
// The caller resets the model after begin() and before taking the first step.
// Redirect only the runtime data directory. Recorder parameters are part of
// the project signature and must not change, even while the run is paused.
class Fig5Recording final {
public:
    Fig5Recording() = default;
    Fig5Recording(const Fig5Recording&) = delete;
    Fig5Recording& operator=(const Fig5Recording&) = delete;
    ~Fig5Recording()
    {
        QString ignored;
        finish(ignored);
    }

    bool begin(RDK::UApplication& app, QString& error)
    {
        error.clear();
        if (directory_) return fail(error, QStringLiteral("Fig5 recording already active"));
        try {
            if (!app.GetProjectOpenFlag() || app.GetNumChannels()!=1)
                return fail(error, QStringLiteral("Expected one open Fig5 channel"));
            auto directory=std::make_unique<QTemporaryDir>(
                QDir::temp().filePath(QStringLiteral("NeuroModeler-Fig5-XXXXXX")));
            if (!directory->isValid()) return fail(error, QStringLiteral("Cannot isolate Fig5 recorder files"));
            const auto path=directory->path()+'/';
            const auto bytes=path.toLocal8Bit();
            if (QString::fromLocal8Bit(bytes)!=path || bytes.contains('\\'))
                return fail(error, QStringLiteral("Cannot represent temporary Fig5 path in RDK"));

            const auto engine=RDK::GetEngineLock(0);
            auto* env=engine ? engine->GetEnvironment() : nullptr;
            if (!env || !env->IsInit() || !engine->GetModel())
                return fail(error, QStringLiteral("Missing Fig5 recording environment"));
            const auto recorder=engine->GetModel()->GetComponentL("Recorder",true);
            if (!recorder || !recorder->IsInit() || recorder->GetCompClassName()!="UStatisticDoubleMatrix" ||
                !fixed(*recorder.Get(),"SavePath",std::string("StatisticLog")) ||
                !fixed(*recorder.Get(),"SubFolderAfterResetFlag",false) ||
                !fixed(*recorder.Get(),"ExcludeModelFileName",true))
                return fail(error, QStringLiteral("Unexpected Fig5 recorder configuration"));
            original_=env->GetCurrentDataDir();
            redirected_=bytes.toStdString();
            if (original_==redirected_)
                return fail(error, QStringLiteral("Fig5 recording directory is not isolated"));
            opening_=RDK::ProjectRevision::opening();
            environment_=env;
            environmentLife_=env->ObserveLifecycle();
            recorder_=recorder.Get();
            recorderLife_=recorder->ObserveLifecycle();
            directory_=std::move(directory);
            env->SetCurrentDataDir(redirected_);
            if (env->GetCurrentDataDir()==redirected_) return true;
        } catch (...) {
            // Roll back if the runtime setter failed after changing its value.
        }
        if (!finish(error)) return false;
        return fail(error, QStringLiteral("Cannot redirect Fig5 recorder output"));
    }

    // Called on the GUI thread before each step, including the first after
    // reset. Reset invalidates lifecycle revisions, but not object identity.
    bool current() const
    {
        if (!directory_ || !directory_->isValid() || original_==redirected_ ||
            opening_!=RDK::ProjectRevision::opening() || !environmentLife_.IsAlive() ||
            !recorderLife_.IsAlive()) return false;
        const QFileInfo root(directory_->path());
        if (!root.isDir() || root.isSymLink()) return false;
        const auto engine=RDK::GetEngineLock(0);
        auto* env=engine ? engine->GetEnvironment() : nullptr;
        if (!env || env!=environment_ || !env->IsInit() || !engine->GetModel() ||
            env->GetCurrentDataDir()!=redirected_) return false;
        const auto recorder=engine->GetModel()->GetComponentL("Recorder",true);
        return recorder && recorder.Get()==recorder_ && recorder->IsInit();
    }

    bool finish(QString& error) noexcept
    {
        if (!directory_) return true;
        try {
            const bool restored=restore();
            const bool removed=directory_->remove();
            directory_.reset();
            if (!restored) return fail(error, QStringLiteral("Cannot restore the original Fig5 recorder"));
            if (!removed) return fail(error, QStringLiteral("Cannot remove temporary Fig5 recorder files"));
            return true;
        } catch (...) {
            return fail(error, QStringLiteral("Fig5 recorder cleanup failed"));
        }
    }

private:
    template<class T>
    static bool fixed(RDK::UContainer& recorder, const char* key, const T& expected)
    {
        const auto property=recorder.FindProperty(key);
        auto* value=dynamic_cast<RDK::UVBaseDataProperty<T>*>(property.Get());
        return value && value->GetType()==::ptPubParameter && !value->IsConnected() &&
               !value->UsesExternalDataSource() && value->GetData()==expected;
    }

    bool restore()
    {
        // A reset invalidates IsCurrent(), not IsAlive(). Never dereference a
        // cached pointer or reset a replacement component at the same address.
        if (!environmentLife_.IsAlive() || opening_!=RDK::ProjectRevision::opening()) return false;
        const auto engine=RDK::GetEngineLock(0);
        auto* env=engine ? engine->GetEnvironment() : nullptr;
        if (!env || env!=environment_) return false;
        const bool isolated=env->GetCurrentDataDir()==redirected_;
        // A project move can assign a different directory to the same environment.
        // Report the conflict, but do not undo that change.
        if (isolated) env->SetCurrentDataDir(original_);
        if (!recorderLife_.IsAlive() || !engine->GetModel()) return false;
        const auto recorder=engine->GetModel()->GetComponentL("Recorder",true);
        if (!recorder || recorder.Get()!=recorder_) return false;
        if (!recorderLife_.IsCurrent()) {
            // AFSReset closes log streams and drops their cached file names.
            // Do not reset the model clock, neurons or watch data here.
            const auto before=recorder->OperationFailureSequence();
            if (!recorder->IsInit() || !recorder->Reset() || recorder->HasOperationFailureSince(before))
                return false;
        }
        return isolated && env->GetCurrentDataDir()==original_;
    }

    static bool fail(QString& error, const QString& reason) noexcept
    {
        error=reason;
        return false;
    }

    std::unique_ptr<QTemporaryDir> directory_;
    std::string original_, redirected_;
    std::uint64_t opening_=0;
    const RDK::UEnvironment* environment_=nullptr;
    const RDK::UContainer* recorder_=nullptr;
    RDK::UModuleLifecycleObservation environmentLife_, recorderLife_;
};

} // namespace NMSDK::portal

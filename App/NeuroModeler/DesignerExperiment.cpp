#include "DesignerExperiment.h"

#include "UGEngineControlWidget.h"
#include "DesignerFig5.h"
#include "Fig5Recording.h"
#include "Fig5Sample.h"
#include "../ResearchPortal/CanonicalFig5.h"
#include "../../Rdk/Core/Engine/ProjectRevision.h"

#include <QCoreApplication>
#include <QElapsedTimer>
#include <QPointer>
#include <QScopedValueRollback>
#include <QThread>
#include <QVariant>
#include <algorithm>
#include <array>
#include <cmath>

namespace NMSDK::portal {
namespace rev = RDK::ProjectRevision;

namespace {
// Model time advances even if UContainer skips its children. The regular
// per-component controller callback follows Calculate(), once for each
// executed component. It does not fire when an earlier node skips the rest.
class StepObserver final : public RDK::UController {
    RDK::UModuleLifecycleObservation life_;
    quint64 completed_ = 0;

    bool AUpdate() override
    {
        ++completed_;
        return true;
    }

public:
    bool observe(RDK::UContainer* node)
    {
        if (!node || !node->IsInit()) return false;
        life_=node->ObserveLifecycle();
        return Link(node) && IsEnabled(true);
    }

    bool valid(quint64 ticks) const
    {
        return Component && life_.IsCurrent() && Component->IsInit() && completed_==ticks;
    }

    bool owns(const RDK::UContainer* node) const
    {
        return node && Component==node && life_.IsCurrent();
    }

    void detach()
    {
        // UnLinkAllControllers normally clears Component on destruction.
        if (!life_.IsAlive()) Component=nullptr;
        UnLink();
    }
};
} // namespace

struct DesignerExperiment::State {
    // All Designer windows in a process share one native project. Reserve
    // it even during reset or release, which can run visual callbacks.
    static inline State* owner = nullptr;
    QPointer<UGEngineControlWidget> host;
    RDK::UApplication* app = nullptr;
    std::uint64_t opening = 0, edits = 0, modelErrors = 0, envErrors = 0;
    RDK::UModuleLifecycleObservation modelLife, envLife;
    Fig5Recording recording;
    std::array<StepObserver,4> observers;
    bool isolated = false, busy = false;
    Phase phase = Phase::Idle;
    FixedFig5Stimulus stimulus{0.};
    std::optional<Fig5Journal> journal;
    std::optional<Fig5PulseTrace> pulse;
    const RDK::UContainer* reviewedModel = nullptr;
    const RDK::UIProperty* reviewedField = nullptr;
    QByteArray signature, saved;
    QString reviewed, error;
    quint64 ticks = 0;
    QByteArray trace;

    bool ownsHost() const
    {
        if (!host || host->engineApplication()!=app || !app || !app->GetProjectOpenFlag() ||
            rev::opening()!=opening || app->GetNumChannels()!=1 ||
            host->calculationScheduled() || !MCore_IsChannelInit(0)) return false;
        auto* worker=app->GetEngineControl()->GetEngineThread(0);
        return worker && !worker->IsCalcStarted() && worker->WaitForCalculationComplete(0) &&
               app->CheckCalcState(0)==RDK::UEngineControl::csStopped;
    }

    bool usable() const { return rev::edits()==edits && ownsHost(); }

    bool clockAt(quint64 tick, double* start=nullptr) const
    {
        if (!usable() || !modelLife.IsCurrent() || !envLife.IsCurrent() ||
            !recording.current()) return false;
        const auto valid=[tick](const auto& module, std::uint64_t failures) {
            if (!module || !module->IsInit() || module->HasOperationFailureSince(failures)) return false;
            const auto& time=module->GetTime();
            return time.GetTime()==tick*125 && std::isfinite(time.GetDoubleTime()) &&
                   std::abs(time.GetDoubleTime()-double(tick)/8000.)<=1e-12;
        };
        {
            const auto env=RDK::GetEnvironmentLock(0);
            if (!valid(env,envErrors) || env->GetModelCalculationComponent().GetSize()!=0) return false;
        }
        const auto model=RDK::GetModelLock(0);
        if (!valid(model,modelErrors)) return false;
        for (const auto& observer:observers)
            if (!observer.valid(tick)) return false;
        if (start) *start=model->GetTime().GetDoubleTime();
        return true;
    }

    bool original() const
    {
        return designerFig5(*app,stimulus) && canonical_fig5::bindings() && fig5ModelDigest()==reviewed &&
               (!journal || (host->projectSignature()==signature &&
                host->property("savedProjectSignature").toByteArray()==saved &&
                rev::opening()==opening && rev::edits()==edits));
    }

    bool boundary() const
    {
        return clockAt(ticks) && original();
    }

    // Never carry a lock or dereference a cached property across a native
    // step. Even a failed step may have run component or visual callbacks.
    template<class Access>
    bool amplitude(Access access, bool restoring=false) const
    {
        // A controller may edit a different property while the temporary
        // level is active. Only cleanup may proceed past a revision change.
        if (!(restoring ? ownsHost() : usable()) || !modelLife.IsCurrent() || !envLife.IsCurrent())
            return false;
        const auto model=RDK::GetModelLock(0);
        if (!model || model.Get()!=reviewedModel || !model->IsInit()) return false;
        const auto node=model->GetComponentL("PGenerator",true);
        if (!observers.front().owns(node.Get()) || !node->IsInit() || node->GetCompClassName()!="NPGenerator")
            return false;
        const auto property=node->FindProperty("Amplitude");
        auto* field=dynamic_cast<RDK::UVBaseDataProperty<double>*>(property.Get());
        return field && property.Get()==reviewedField && field->GetType()==::ptPubParameter &&
               !field->IsConnected() && !field->UsesExternalDataSource() && access(*field);
    }

    struct BatchAmplitude {
        State& owner;
        bool& restored;
        double installed;
        std::optional<double> attempted;

        std::optional<double> read() const
        {
            std::optional<double> actual;
            owner.amplitude([&](auto& field){ actual=field.GetData(); return true; });
            return actual;
        }

        bool write(double requested)
        {
            return owner.amplitude([&](auto& field){
                if (field.GetData()!=installed) return false;
                attempted=requested;
                field.SetData(requested);
                if (field.GetData()!=requested) return false;
                installed=requested;
                attempted.reset();
                return true; // Fig5Journal reads back before committing the change.
            });
        }

        ~BatchAmplitude() noexcept
        {
            if (!owner.journal) return;
            restored=false;
            try {
                const double initial=owner.stimulus.amplitude;
                const bool ok=owner.amplitude([&](auto& field){
                    const double live=field.GetData();
                    if (live==initial) return true;
                    // SetData can throw before or after changing the value.
                    // Never overwrite an unrelated value or replacement field.
                    if (live!=installed && live!=attempted) return false;
                    field.SetData(initial);
                    return field.GetData()==initial;
                },true);
                restored=ok && owner.usable() && read()==initial && owner.original();
            } catch (...) {
                // Report the failed restoration before releasing the model.
            }
        }
    };

    bool finish(Phase final)
    {
        if (journal && !journal->closed()) journal->cancel();
        if (isolated) {
            {
                const auto model=RDK::GetModelLock(0);
                for (auto& observer:observers) observer.detach();
            }
            QString reason;
            if (!recording.finish(reason)) {
                if (!error.isEmpty()) error+='\n';
                error+=reason;
                final=Phase::Failed;
            }
            isolated=false;
        }
        phase=final;
        if (owner==this) owner=nullptr;
        return phase!=Phase::Failed;
    }

    bool fail(const QString& reason)
    {
        if (!reason.isEmpty()) error=reason;
        return finish(Phase::Failed);
    }

    bool begin(const ExperimentRecord* request, const ExperimentRecord* original)
    {
        if (!usable() || host->hasPendingEditor() || reviewed.isEmpty() ||
            !designerFig5(*app,stimulus) || fig5ModelDigest()!=reviewed)
            return fail("Designer project, parameters or clock changed");
        // A matching fingerprint alone only establishes that the reviewed
        // model is still open. Also compare it with the approved experiment.
        if (!canonicalFig5(stimulus,error)) return finish(Phase::Failed);
        if (original && !request) return fail("Missing replay request");
        if (request) {
            const auto& source=request->initial.source;
            signature=host->projectSignature();
            saved=host->property("savedProjectSignature").toByteArray();
            // A replay retains its original source. Ownership and the live
            // revision are checked separately in the host and in each batch.
            if (request->run.execution!=Execution::Application ||
                request->initial.experiment!="project:variant:Fig5" ||
                source.value("modelSha256")!=reviewed || signature.isEmpty() || !usable() ||
                (!original && (request->run.mode!=ExperimentMode::Interactive ||
                               source.value("id")!=QString::number(request->run.instance.instanceId) ||
                               source.value("pid")!=QString::number(QCoreApplication::applicationPid()) ||
                               source.value("dirty")!=(signature!=saved))))
                return fail("Request differs from the reviewed Designer model");
            journal=original ? Fig5Journal::beginReplay(*original,*request,stimulus.amplitude,error)
                             : Fig5Journal::begin(*request,stimulus.amplitude,error);
            if (!journal) return finish(Phase::Failed);
            pulse=Fig5PulseTrace::from(stimulus.amplitude,journal->record(),error);
            if (!pulse) return finish(Phase::Failed);
        }
        {
            const auto env=RDK::GetEnvironmentLock(0);
            if (!env) return fail("Missing environment");
            envErrors=env->OperationFailureSequence();
            envLife=env->ObserveLifecycle();
        }
        {
            const auto model=RDK::GetModelLock(0);
            if (!model) return fail("Missing model");
            modelErrors=model->OperationFailureSequence();
            modelLife=model->ObserveLifecycle();
        }
        trace.reserve(int(target*72));
        if (!recording.begin(*app,error)) return finish(Phase::Failed);
        isolated=true;
        app->ResetChannel(0);
        // A failed or skipped reset must not inherit the previous clock.
        if (!usable() || !envLife.IsAlive() || !modelLife.IsAlive() ||
            envLife.IsCurrent() || modelLife.IsCurrent()) return fail("Native reset was not observed");
        {
            const auto env=RDK::GetEnvironmentLock(0);
            if (!env) return fail("Missing environment after reset");
            envLife=env->ObserveLifecycle();
        }
        {
            const auto model=RDK::GetModelLock(0);
            if (!model) return fail("Missing model after reset");
            modelLife=model->ObserveLifecycle();
            constexpr std::array<const char*,4> names={"PGenerator","CSNM","IaF","Recorder"};
            for (std::size_t i=0; i<names.size(); ++i)
                if (!observers[i].observe(model->GetComponentL(names[i],true).Get()))
                    return fail("Cannot observe a Fig5 component");
            if (journal) {
                reviewedModel=model.Get();
                const auto generator=model->GetComponentL("PGenerator",true);
                if (!generator) return fail("Missing Fig5 generator");
                reviewedField=generator->FindProperty("Amplitude").Get();
                if (!reviewedField) return fail("Missing Fig5 amplitude");
            }
        }
        if (!boundary()) return fail("Unexpected Fig5 state after reset");
        phase=Phase::Paused;
        return true;
    }

    bool calculate(quint64 limit, BatchAmplitude& batch)
    {
        QElapsedTimer time;
        time.start();
        if (journal) {
            const auto& changes=journal->record().changes;
            const double last=changes.empty() ? stimulus.amplitude : changes.back().accepted;
            // Reinstall the live level only inside this synchronous batch.
            // This is not a new command, even when resuming within a pulse.
            if ((last!=stimulus.amplitude && !batch.write(last)) || batch.read()!=last) {
                error="Cannot restore the last accepted Fig5 amplitude";
                return false;
            }
        }
        const auto count=std::min({limit,target-ticks,quint64(64)});
        for (quint64 i=0; i<count; ++i) {
            double start=0.;
            if (!clockAt(ticks,&start)) {
                error="Discontinuous Fig5 clock before step";
                return false;
            }
            const auto prior=journal ? journal->record().changes.size() : 0;
            QString reason;
            const auto step=[&] {
                if (journal && journal->record().changes.size()!=prior) {
                    pulse=Fig5PulseTrace::from(stimulus.amplitude,journal->record(),reason);
                    if (!pulse) return false;
                }
                const auto status=app->GetEngineControl()->StepModelChannels(0);
                if (status!=RDK::UEngineControl::ModelStepResult::Advanced || !clockAt(ticks+1)) {
                    reason="Native Fig5 step failed or advanced by a different interval";
                    return false;
                }
                if (journal && batch.read()!=batch.installed) {
                    reason="PGenerator.Amplitude changed during a native Fig5 step";
                    return false;
                }
                return journal ? appendFig5Sample(trace,ticks,*pulse,reason,start)
                               : appendFig5Sample(trace,ticks,stimulus,reason,start);
            };
            const auto before=trace.size();
            const bool advanced=journal ? journal->advance(ticks,[&]{return batch.read();},
                [&](double value){return batch.write(value);},step,error) : step();
            if (!advanced) {
                trace.truncate(before);
                if (!reason.isEmpty()) {
                    if (!error.isEmpty()) error+='\n';
                    error+=reason;
                }
                return false;
            }
            ++ticks;
            if (time.elapsed()>=8) break;
        }
        return true;
    }

    bool stepBatch(quint64 limit)
    {
        bool advanced=false, restored=true;
        {
            BatchAmplitude batch{*this,restored,stimulus.amplitude,{}};
            try { advanced=calculate(limit,batch); }
            catch (...) { error="Exception in native Fig5 calculation"; }
        }
        if (!restored) {
            if (!error.isEmpty()) error+='\n';
            error+="Cannot confirm the original Designer amplitude and project after a batch";
            return finish(Phase::Failed);
        }
        if (!advanced) return finish(Phase::Failed);
        // Interactive restoration has already verified the full signature.
        if (journal ? !clockAt(ticks) : !boundary()) return fail("Fig5 changed during a batch");
        return ticks<target || finish(Phase::Completed);
    }

    template<class Action>
    bool transition(Action action)
    {
        if (busy || owner!=this || !host || host->thread()!=QThread::currentThread()) return false;
        QScopedValueRollback<bool> lock(busy,true);
        try {
            if (!boundary()) return fail("Fig5 project, settings or clock changed");
            return action();
        } catch (...) {
            return fail("Exception in native Fig5 calculation");
        }
    }

    ~State()
    {
        if (owner==this) finish(Phase::Cancelled);
    }
};

DesignerExperiment::DesignerExperiment() : state_(std::make_unique<State>()) {}
DesignerExperiment::~DesignerExperiment() = default;

bool DesignerExperiment::prepare(UGEngineControlWidget& host, FixedFig5Stimulus stimulus,
                                 const QString& reviewed, const ExperimentRecord* request,
                                 const ExperimentRecord* original)
{
    auto& s=*state_;
    if (host.thread()!=QThread::currentThread() || s.phase!=Phase::Idle || State::owner) return false;
    State::owner=&s;
    QScopedValueRollback<bool> lock(s.busy,true);
    try {
        s.host=&host;
        s.app=host.engineApplication();
        s.opening=rev::opening();
        s.edits=rev::edits();
        s.stimulus=stimulus;
        s.reviewed=reviewed;
        return s.begin(request,original);
    } catch (...) {
        return s.fail("Exception while preparing native Fig5");
    }
}

const Fig5Journal* DesignerExperiment::journal() const
{
    return state_->journal ? &*state_->journal : nullptr;
}

bool DesignerExperiment::schedule(const Fig5Command& command, QString& error)
{
    auto& s=*state_;
    error.clear();
    const bool accepted=s.journal && s.phase==Phase::Paused && s.transition([&]{
        const auto& record=s.journal->record();
        if (command.runId!=record.run.runId) error="run_changed";
        else if (command.channelId!=record.channels.front().channelId) error="channel_changed";
        else switch (s.journal->submit(command)) {
        case Fig5Decision::Queued:
        case Fig5Decision::Duplicate: return true;
        case Fig5Decision::Conflict: error="command_conflict"; break;
        case Fig5Decision::Late: error="schedule_late"; break;
        case Fig5Decision::Full: error="schedule_full"; break;
        case Fig5Decision::Forbidden: error="unsupported_model"; break;
        case Fig5Decision::Invalid:
            error=std::isfinite(command.value) && command.value>=0. && command.value<=1.
                ? "invalid_command" : "invalid_amplitude";
            break;
        case Fig5Decision::Stopped: error="invalid_transition"; break;
        }
        return false;
    });
    if (!accepted && error.isEmpty()) error=s.phase==Phase::Failed ? "calculation_failed" : "invalid_transition";
    return accepted;
}

bool DesignerExperiment::resume()
{
    auto& s=*state_;
    return s.phase==Phase::Paused && s.transition([&]{ s.phase=Phase::Running; return true; });
}

bool DesignerExperiment::advance(quint64 limit)
{
    auto& s=*state_;
    return limit && s.phase==Phase::Running && s.transition([&]{return s.stepBatch(limit);});
}

bool DesignerExperiment::pause()
{
    auto& s=*state_;
    return s.phase==Phase::Running && s.transition([&]{ s.phase=Phase::Paused; return true; });
}

bool DesignerExperiment::cancel()
{
    auto& s=*state_;
    return (s.phase==Phase::Running || s.phase==Phase::Paused) &&
           s.transition([&]{return s.finish(Phase::Cancelled);});
}

DesignerExperiment::Phase DesignerExperiment::phase() const { return state_->phase; }
quint64 DesignerExperiment::ticks() const { return state_->ticks; }
const QByteArray& DesignerExperiment::trace() const { return state_->trace; }
QString DesignerExperiment::error() const { return state_->error; }

} // namespace NMSDK::portal

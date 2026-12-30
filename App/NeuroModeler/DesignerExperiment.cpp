#include "DesignerExperiment.h"

#include "UGEngineControlWidget.h"
#include "DesignerFig5.h"
#include "Fig5Recording.h"
#include "Fig5Sample.h"
#include "../ResearchPortal/CanonicalFig5.h"
#include "../../Rdk/Core/Engine/ProjectRevision.h"

#include <QElapsedTimer>
#include <QPointer>
#include <QScopedValueRollback>
#include <QThread>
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
    QString reviewed, error;
    quint64 ticks = 0;
    QByteArray trace;

    bool usable() const
    {
        if (!host || host->engineApplication()!=app || !app || !app->GetProjectOpenFlag() ||
            rev::opening()!=opening || rev::edits()!=edits || app->GetNumChannels()!=1 ||
            host->calculationScheduled() || !MCore_IsChannelInit(0)) return false;
        auto* worker=app->GetEngineControl()->GetEngineThread(0);
        return worker && !worker->IsCalcStarted() && worker->WaitForCalculationComplete(0) &&
               app->CheckCalcState(0)==RDK::UEngineControl::csStopped;
    }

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

    bool boundary() const
    {
        return clockAt(ticks) && designerFig5(*app,stimulus) &&
               canonical_fig5::bindings() && fig5ModelDigest()==reviewed;
    }

    bool finish(Phase final)
    {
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

    bool begin()
    {
        if (!usable() || host->hasPendingEditor() || reviewed.isEmpty() ||
            !designerFig5(*app,stimulus) || fig5ModelDigest()!=reviewed)
            return fail("Designer project, parameters or clock changed");
        // A matching fingerprint alone only establishes that the reviewed
        // model is still open. Also compare it with the approved experiment.
        if (!canonicalFig5(stimulus,error)) return finish(Phase::Failed);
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
        }
        if (!boundary()) return fail("Unexpected Fig5 state after reset");
        phase=Phase::Paused;
        return true;
    }

    bool stepBatch(quint64 limit)
    {
        QElapsedTimer time;
        time.start();
        const auto count=std::min({limit,target-ticks,quint64(64)});
        for (quint64 i=0; i<count; ++i) {
            double start=0.;
            if (!clockAt(ticks,&start)) return fail("Discontinuous Fig5 clock before step");
            const auto status=app->GetEngineControl()->StepModelChannels(0);
            if (status!=RDK::UEngineControl::ModelStepResult::Advanced || !clockAt(ticks+1))
                return fail("Native Fig5 step failed or advanced by a different interval");
            if (!appendFig5Sample(trace,ticks,stimulus,error,start)) return finish(Phase::Failed);
            ++ticks;
            if (time.elapsed()>=8) break;
        }
        if (!boundary()) return fail("Fig5 changed during a batch");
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

bool DesignerExperiment::prepare(UGEngineControlWidget& host, FixedFig5Stimulus stimulus, const QString& reviewed)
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
        return s.begin();
    } catch (...) {
        return s.fail("Exception while preparing native Fig5");
    }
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

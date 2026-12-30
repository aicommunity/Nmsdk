#pragma once

#include "../ResearchPortal/Fig5Stimulus.h"
#include "../ResearchPortal/Fig5Journal.h"
#include <QByteArray>
#include <memory>

class UGEngineControlWidget;

namespace NMSDK::portal {

// One experiment on the existing Designer model. The GUI thread owns
// the session, schedules short batches and destroys it before project teardown.
// Each instance is single-use. A stale timer must never advance a later run.
class DesignerExperiment final {
public:
    enum class Phase { Idle, Paused, Running, Completed, Cancelled, Failed };
    static constexpr quint64 target = 3200;

    DesignerExperiment();
    ~DesignerExperiment();
    DesignerExperiment(const DesignerExperiment&) = delete;
    DesignerExperiment& operator=(const DesignerExperiment&) = delete;

    // Takes the fingerprint of the already reviewed, live model. Reset is
    // destructive to transient model state, so call only after confirmation.
    bool prepare(UGEngineControlWidget& host, FixedFig5Stimulus stimulus, const QString& reviewed,
                 const ExperimentRecord* request = nullptr, const ExperimentRecord* original = nullptr);
    const Fig5Journal* journal() const;
    bool schedule(const Fig5Command& command, QString& error);
    bool resume();
    bool advance(quint64 limit=64);
    bool pause();
    bool cancel();

    Phase phase() const;
    quint64 ticks() const;
    const QByteArray& trace() const;
    QString error() const;

private:
    struct State;
    std::unique_ptr<State> state_;
};

} // namespace NMSDK::portal

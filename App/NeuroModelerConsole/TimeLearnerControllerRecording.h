#pragma once
#include "TimeLearnerRecording.h"
#include "TimeLearner/NativeTrainingService.h"
#include <array>
#include <optional>

namespace NmsdkWorker {
// Read-only witness at the existing outer Calculate boundary. Does not read the
// full model, replay history, calculate children or alter controller scheduling.
class TrainingControllerCapture {
    std::shared_ptr<NativeJobRecording> recording;
    std::optional<std::array<std::uint64_t,10>> last;
    std::string reason;
public:
    explicit TrainingControllerCapture(std::shared_ptr<NativeJobRecording> recording):recording(std::move(recording)){}
    void Observe(const NMSDK::TimeLearner::NativeTrainingService& service,double timestamp) {
        if(!recording)return;
        const std::array<std::uint64_t,10> value={std::uint64_t(service.State()),std::uint64_t(service.Outcome()),
            service.SessionAttempt(),service.ModelEpoch(),service.IssuedReferenceProbes(),service.ObservedPackets().size(),
            service.CompositeNativeProbes(),service.CompositeGroups(),service.CompositeMeasurements().size(),service.TerminalJournal().size()};
        if(last && *last==value && reason==service.Reason())return;
        QJsonObject state{{"kind","controller_tick_boundary"},{"schema_version",1},
            {"state",NMSDK::TimeLearner::NativeTrainingStateName(service.State())},
            {"outcome",NMSDK::TimeLearner::TrainingStatusName(service.Outcome())},
            {"reason",QString::fromStdString(service.Reason())}};
        const char* names[]={"state_code","outcome_code","session_attempt","model_epoch","reference_probes", "observed_probes",
            "composite_native_probes","composite_groups","composite_measurements","terminal_journal_records"};
        for(std::size_t i=0;i<value.size();++i) {
            Require(value[i]<=9007199254740991ull,"controller_event_integer_range");state[names[i]]=double(value[i]);
        }
        recording->ControllerEvent(timestamp,state);last=value;reason=service.Reason();
    }
};
}

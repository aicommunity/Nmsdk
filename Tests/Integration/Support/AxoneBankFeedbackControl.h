#pragma once
#include "NPulseLTZoneCommon.h"
#include "TimeLearner/AxoneManagedTraining.h"
#include <stdexcept>

namespace NmsdkTests {
// Engineering control selected from retained TRAIN traces, before any new run.
// The original passive control has a 1 V threshold and a 4.602 mV LT maximum.
// This changes only the ACTOR's physical threshold before references/ownership.
inline void ApplyAxoneBankFeedbackControl(RDK::UEPtr<NMSDK::NPulseNeuron> receiver) {
    auto zone=receiver->GetComponentL<NMSDK::NPulseLTZoneCommon>("LTZone",true);
    if(!zone)throw std::runtime_error("bank_feedback_control_missing_zone");
    zone->Threshold=.0035;
    if(zone->Threshold.GetData()!=.0035)throw std::runtime_error("bank_feedback_control_threshold_rejected");
}
inline void ConfigureAxoneBankFeedbackTolerance(NMSDK::TimeLearner::AxoneManagedTrainingConfig& c) {
    c.tolerances.amplitudeAbsolute=1e-8;
    c.tolerances.amplitudeRelative=1e-4;
}
inline QJsonObject AxoneBankFeedbackControlDescription() {
    return {{"kind","axone_bank_feedback_engineering_control"},{"schema_version",1},
        {"frequency_hz",2000},{"end_tick",600},{"actor_threshold_v",.0035},
        {"peer_threshold_v",1.},{"amplitude_absolute_tolerance_v",1e-8},
        {"amplitude_relative_tolerance",1e-4},{"sync_tolerance_s",.001},
        {"physical_feedback_required",true},{"measured_amplitude_error_required",true},
        {"actual_receiving_bank_write_required",true},{"exact_training_required",false},
        {"execution_attestation",false},{"full_P8_accepted",false}};
}
}

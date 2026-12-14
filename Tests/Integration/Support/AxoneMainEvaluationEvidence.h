#pragma once
#include "AxoneMainPlanPrimitives.h"
#include <QJsonArray>

namespace NmsdkTests {
inline void ValidateAxoneMainEvaluationPointerStatus(const QJsonObject& s,bool native){
    if(native){
        const auto process=s["process_evidence"].toObject();
        MainPlanNeed(s["role"]==QJsonValue("native") && s["complete"]==QJsonValue(true) &&
            s["native_checks_passed"]==QJsonValue(true) && s["validity"]==QJsonValue("valid") &&
            s["process_closure"]==QJsonValue("bound_windows_job_closed") &&
            process["runtime_provenance"]==QJsonValue("loaded_files_captured") &&
            process["cooperative_capture"]==QJsonValue("completed"),"main_eval_closed_captured_training_process_required");
    }else MainPlanNeed(s["role"]==QJsonValue("analysis") && s["analysis_complete"]==QJsonValue(true),
        "main_eval_completed_training_audit_required");
}
}

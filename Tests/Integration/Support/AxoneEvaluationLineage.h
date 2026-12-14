#pragma once
#include "../../../Libraries/Nmsdk-PulseLib/Core/TimeLearner/AxoneArchiveLineage.h"
#include <stdexcept>

namespace NmsdkTests {
// Validate the exact export metadata BEFORE executing any calibration window.
inline QJsonObject AxoneEvaluationLineage(const QString& runId,const QString& trainingReport,
    const QJsonValue& trainingManifest,const QJsonValue& trainingAnalysis) {
    // QJsonObject silently omits Undefined values; both parents are required
    // here even though legacy archives may legitimately have no lineage.
    if(!trainingManifest.isString() || !trainingAnalysis.isString())
        throw std::runtime_error("invalid_axone_evaluation_lineage: required_parent_reference");
    const QJsonObject lineage{{"run_id",runId},{"training_report_sha256",trainingReport},
        {"parent_training_manifest_sha256",trainingManifest},{"parent_training_analysis_sha256",trainingAnalysis}};
    if (const auto invalid=NmsdkTools::InvalidAxoneArchiveLineageField(lineage))
        throw std::runtime_error("invalid_axone_evaluation_lineage: "+invalid->toStdString());
    return lineage;
}
}

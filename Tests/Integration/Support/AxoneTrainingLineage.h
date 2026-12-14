#pragma once
#include "../../../Libraries/Nmsdk-PulseLib/Core/TimeLearner/AxoneArchiveLineage.h"
#include <stdexcept>

namespace NmsdkTests {
// Metadata is validated before Train. The archive carries external references;
// the measured training outcome remains in the separately hashed report.
inline QJsonObject AxoneTrainingLineage(const QString& runId,const QString& reportHash,
    const QJsonValue& inputFingerprint) {
    if(!inputFingerprint.isString())
        throw std::runtime_error("invalid_axone_training_lineage: required_input_reference");
    const QJsonObject lineage{{"run_id",runId},{"training_report_sha256",reportHash},
        {"source_input_fingerprint_sha256",inputFingerprint}};
    if(const auto invalid=NmsdkTools::InvalidAxoneArchiveLineageField(lineage))
        throw std::runtime_error("invalid_axone_training_lineage: "+invalid->toStdString());
    return lineage;
}
}

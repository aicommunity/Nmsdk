#pragma once

#include "ExperimentRecord.h"

namespace NMSDK::portal {

// One fixed Designer run. The owner has checked the live model and its
// bindings. Pass the two RDK buffers as owned bytes without their final NUL.
class ApplicationFiles final {
public:
    ApplicationFiles(QByteArray model, QByteArray parameters);
    ApplicationFiles(const ApplicationFiles&) = delete;
    ApplicationFiles& operator=(const ApplicationFiles&) = delete;

    bool begin(const QJsonObject& source, Interface initiatedBy,
               const QString& projectDir, QString& error);
    QString runId() const;
    QString directory() const { return directory_; }
    bool finish(Outcome outcome, const QByteArray& trace, const QString& diagnostic,
                QString& error);
    QString artifactSha256() const { return artifact_; }

    // Read a published run even after the owning process has exited.
    // The request alone, or output without a receipt, is never a result.
    static bool verify(const QString& directory, ExperimentRecord& record,
                       QByteArray& trace, QString& error);
private:
    QByteArray model_, parameters_;
    ExperimentRecord request_;
    QString directory_, project_, artifact_;
};

} // namespace NMSDK::portal

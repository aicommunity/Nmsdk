#pragma once

#include "Fig5Schedule.h"

namespace NMSDK::portal {

// One Designer run. The owner has checked the live model and its
// bindings. Pass the two RDK buffers as owned bytes without their final NUL.
class ApplicationFiles final {
public:
    ApplicationFiles(QByteArray model, QByteArray parameters);
    ApplicationFiles(const ApplicationFiles&) = delete;
    ApplicationFiles& operator=(const ApplicationFiles&) = delete;

    bool begin(const QJsonObject& source, Interface initiatedBy,
               const QString& projectDir, QString& error, ExperimentMode mode = ExperimentMode::Fixed);
    const ExperimentRecord& initial() const { return request_; }
    QString runId() const;
    QString directory() const { return directory_; }
    bool finish(Outcome outcome, const QByteArray& trace, const QString& diagnostic,
                QString& error, const Fig5Journal* journal = nullptr);
    // Only for a rejected interactive setup, before a journal or reset exists.
    bool preparationFailed(QString& error);
    QString artifactSha256() const { return artifact_; }

    // Read a published run even after the owning process has exited.
    // Interactive runs require the caller's independent list of accepted
    // commands (even when empty). Do not reconstruct it from the output.
    static bool verify(const QString& directory, ExperimentRecord& record,
                       QByteArray& trace, QString& error, const Fig5Schedule* expected = nullptr,
                       Id* unconfirmed = nullptr);
private:
    QByteArray model_, parameters_;
    ExperimentRecord request_;
    QString directory_, project_, artifact_;
};

} // namespace NMSDK::portal

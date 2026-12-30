#pragma once

#include "Fig5Compare.h"
#include "Fig5Schedule.h"

namespace NMSDK::portal {

struct ApplicationReplayResult {
    ExperimentRecord record;
    QByteArray trace;
    bool matches = false;
    Fig5Difference firstDifference;
    Id unconfirmed = 0;
};

// One Designer run. The owner has checked the live model and its
// bindings. Pass the two RDK buffers as owned bytes without their final NUL.
class ApplicationFiles final {
public:
    ApplicationFiles(QByteArray model, QByteArray parameters);
    ApplicationFiles(const ApplicationFiles&) = delete;
    ApplicationFiles& operator=(const ApplicationFiles&) = delete;

    bool begin(const QJsonObject& source, Interface initiatedBy,
               const QString& projectDir, QString& error, ExperimentMode mode = ExperimentMode::Fixed);
    // Review by numeric ID only. Return a pin for the complete original
    // receipt. beginReplay rechecks it and both live XML buffers before reset.
    static bool inspectOriginal(const QString& originalRunId, ExperimentRecord& record,
                                QString& receiptSha256, QString& error);
    bool beginReplay(const QString& originalRunId, const QString& originalReceiptSha256,
                     const QString& instanceId, Interface initiatedBy,
                     const QString& projectDir, QString& error, const QString& startCommand = {});
    const ExperimentRecord& initial() const { return request_; }
    const ExperimentRecord* original() const { return original_ ? &*original_ : nullptr; }
    // Original UI order and authors. Empty outside an interactive replay.
    const QJsonArray& originalStimuli() const { return originalStimuli_; }
    const ApplicationReplayResult* replayResult() const { return replayResult_ ? &*replayResult_ : nullptr; }
    QString runId() const;
    QString directory() const { return directory_; }
    // On the paused model thread, after submit and before acknowledging
    // the command. A storage failure must stop the session.
    bool saveSchedule(const Fig5Journal& journal, const QString& uuid, QString& error);
    bool finish(Outcome outcome, const QByteArray& trace, const QString& diagnostic,
                QString& error, const Fig5Journal* journal = nullptr);
    // Only for rejected interactive or replay setup before the first step.
    bool preparationFailed(QString& error);
    QString artifactSha256() const { return artifact_; }
    QString receiptSha256() const { return receiptSha_; }

    // Read a published run even after the owning process has exited.
    // Interactive runs require the caller's independent list of accepted
    // commands (even when empty). Do not reconstruct it from the output.
    static bool verify(const QString& directory, ExperimentRecord& record,
                       QByteArray& trace, QString& error, const Fig5Schedule* expected = nullptr,
                       Id* unconfirmed = nullptr);
    // Completed original runs with independent approvals and receipt binding.
    // Pass the digest of the actual executable selected for the replay.
    static bool verifyArchive(const QString& directory, const QString& engineSha256,
                              ExperimentRecord& record, QByteArray& trace,
                              Fig5Schedule& approved, QString& error);
    // True means a verified receipt, including cancellations, failed or
    // numerically different runs. Only result.matches confirms equality.
    static bool verifyReplay(const QString& directory, const QString& engineSha256,
                             ApplicationReplayResult& result, QString& error);
private:
    bool finishReplay(Outcome outcome, const QByteArray& trace, const QString& diagnostic,
                      QString& error, const Fig5Journal& journal);
    QByteArray model_, parameters_;
    ExperimentRecord request_;
    std::optional<ExperimentRecord> original_;
    std::optional<ApplicationReplayResult> replayResult_;
    QString directory_, project_, artifact_, receiptSha_;
    QByteArray approval_;
    QJsonArray commands_, originalStimuli_;
    bool approvalFailed_ = false;
};

} // namespace NMSDK::portal

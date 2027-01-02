#pragma once

#include "ExperimentRecord.h"
#include "Fig5Compare.h"
#include "Fig5Stimulus.h"
#include "Fig5Schedule.h"
#include <QJsonArray>
#include <QJsonObject>

namespace NMSDK::portal {

inline FixedFig5Stimulus stimulusFor(const ExperimentRecord& job)
{
    if (job.initial.experiment == "neuron:variant:Fig5" && job.initial.source.isEmpty())
        return publishedFig5;
    return {job.initial.source.value("amplitude").toDouble(-1.0)};
}

// Local workspace protocol. Only the dispatcher issues requests and control changes.
// The console owns the output and receipt after start. Both verify the immutable input.
QString dispatcherName(const QString& workspace);
bool verifyOriginalFig5(const QString& folder);
QJsonObject portableFig5(const QString& folder);
QJsonObject selectedFig5Files(QJsonObject original, int ns, bool nested = false);
QJsonObject readFig5Snapshot(const QString& folder, int ns, bool nested = false);
bool copyOriginalFig5(const QString& source, const QString& destination, QString& error);
QString digest(const QByteArray& bytes);
QString fileDigest(const QString& path);
bool atomicWrite(const QString& path, const QByteArray& bytes, QString& error);
QByteArray readLimited(const QString& path, qint64 limit);
QJsonObject readObject(const QString& path, qint64 limit = 65536);
QByteArray compact(const QJsonObject& value);
bool createJob(const QString& dir, const QString& source, const QString& engine,
               ExperimentRecord& job, QString& error, const QJsonObject& received = {});
bool loadJob(const QString& dir, ExperimentRecord& job, QString& error);
bool makeWorkingCopy(const QString& dir, const ExperimentRecord& job,
                     const QString& name, QString& error);
bool readJob(const QString& dir, ExperimentRecord& job, QString& error);
bool saveControl(const QString& dir, const ExperimentRecord& job, const QString& action,
                 const QString& command, QString& error, const Fig5Schedule* schedule = nullptr);
QString requestedAction(const QString& dir, const ExperimentRecord& job, QString& error,
                        Fig5Schedule* schedule = nullptr);
bool saveProgress(const QString& dir, const ExperimentRecord& job, quint64 ticks,
                  const QString& state, QString& error, const Fig5Journal* journal = nullptr);
bool saveResult(const QString& dir, const ExperimentRecord& job, Outcome outcome,
                const QByteArray& trace, const QString& diagnostic, QString& error,
                const Fig5Journal* journal = nullptr);
bool loadResult(const QString& dir, const ExperimentRecord& job, RunResult& result,
                QByteArray& trace, QString& error, const Fig5Schedule* expected = nullptr,
                ExperimentRecord* verified = nullptr, Id* unconfirmed = nullptr);

// Local, single-use console replay. The caller supplies independent pins for
// the original request, receipt and (if interactive) accepted command list.
// The sibling directory is named by the new run ID. No live controls apply.
struct BackgroundReplay {
    ExperimentRecord original, job;
    QByteArray originalTrace;
    QJsonObject approval;
};

struct BackgroundReplayResult {
    ExperimentRecord record;
    QByteArray trace;
    bool matches = false;
    Fig5Difference firstDifference;
    Id unconfirmed = 0;
};

[[nodiscard]] bool createReplay(const QString& dir, const QJsonObject& approval,
                                BackgroundReplay& replay, QString& error);
// Recheck under the worker lock, before claiming the exclusive started marker.
[[nodiscard]] bool readReplay(const QString& dir, const QJsonObject& approval,
                              BackgroundReplay& replay, QString& error);
// Successful storage and numerical agreement are separate outcomes.
[[nodiscard]] bool saveReplayResult(const QString& dir, const BackgroundReplay& replay,
                                    Outcome outcome, const QByteArray& trace, const QString& diagnostic,
                                    const Fig5Journal& journal, BackgroundReplayResult& result, QString& error);
[[nodiscard]] bool loadReplayResult(const QString& dir, const QJsonObject& approval,
                                    BackgroundReplayResult& result, QString& error);

// Dispatcher-owned replays have version 2 approvals and their own immutable
// plan. The dispatcher supplies the digest of its configured console, not
// the digest of its own process. None of these calls consult a live GUI.
[[nodiscard]] bool createQueuedReplay(const QString& dir, const QJsonObject& approval,
                                      const QString& engineSha256, BackgroundReplay& replay, QString& error);
[[nodiscard]] bool loadQueuedReplay(const QString& dir, const QJsonObject& approval,
                                    const QString& engineSha256, BackgroundReplay& replay, QString& error);
[[nodiscard]] bool cancelQueuedReplay(const QString& dir, const QJsonObject& approval,
                                      const QString& engineSha256, QString& error);
[[nodiscard]] bool loadQueuedReplayResult(const QString& dir, const QJsonObject& approval,
                                          const QString& engineSha256, BackgroundReplayResult& result, QString& error);
[[nodiscard]] bool saveReplayControl(const QString& dir, const ExperimentRecord& job, const QString& action,
                                     const QString& command, QString& error);
[[nodiscard]] bool validReplayProgress(const BackgroundReplay& replay, const QJsonObject& progress, QString& error);

// Console side. Claim the started marker only after verifying the approval,
// the executing binary, the work copy and a complete initial control file.
[[nodiscard]] bool readPreparedReplay(const QString& dir, const QString& approvalSha256,
                                      BackgroundReplay& replay, QString& error);
QString replayAction(const QString& dir, const BackgroundReplay& replay, QString& error);
[[nodiscard]] bool saveReplayProgress(const QString& dir, const BackgroundReplay& replay, quint64 ticks,
                                      const QString& state, const Fig5Journal& journal, QString& error);

bool browserResult(const QByteArray& trace, const QJsonArray& reference,
                   QJsonObject& data, bool& matchesArchive, QString& error, FixedFig5Stimulus stimulus,
                   const ExperimentRecord* interactive = nullptr);

} // namespace NMSDK::portal

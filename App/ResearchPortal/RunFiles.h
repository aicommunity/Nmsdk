#pragma once

#include "ExperimentRecord.h"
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
bool copyOriginalFig5(const QString& source, const QString& destination, QString& error);
QString digest(const QByteArray& bytes);
QString fileDigest(const QString& path);
bool atomicWrite(const QString& path, const QByteArray& bytes, QString& error);
QByteArray readLimited(const QString& path, qint64 limit);
QJsonObject readObject(const QString& path, qint64 limit = 65536);
QByteArray compact(const QJsonObject& value);
bool createJob(const QString& dir, const QString& source, const QString& engine,
               ExperimentRecord& job, QString& error);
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
bool browserResult(const QByteArray& trace, const QJsonArray& reference,
                   QJsonObject& data, bool& matchesArchive, QString& error, FixedFig5Stimulus stimulus,
                   const ExperimentRecord* interactive = nullptr);

} // namespace NMSDK::portal

#pragma once

#include <QByteArray>
#include <QJsonObject>
#include <QString>
#include <QtGlobal>
#include <optional>
#include <vector>

namespace NMSDK::portal {

// Portal identities are persistent and independent of RDK handles and list indices.
using Id = quint64;
struct ProjectVersion {
    Id projectId = 0;
    quint64 revision = 0;
};
struct Instance {
    Id machineId = 0;
    Id instanceId = 0;
};

enum class Interface { Window, Browser };
enum class Execution { Application, Background };
enum class ExperimentMode { Fixed, Interactive };
struct Run {
    Id runId = 0;
    Id ownerId = 0;
    ProjectVersion project;
    Instance instance;
    Interface initiatedBy = Interface::Window;
    Execution execution = Execution::Application;
    ExperimentMode mode = ExperimentMode::Fixed;
    std::optional<Id> replayOf;
};

struct Control {
    QString object;
    QString parameter;
    QString unit;
};
struct ControlledChannel {
    Id channelId = 0;
    double frequencyHz = 0;
    std::vector<Control> controls;
    quint64 targetTicks = 0;
};

enum class Actor { Window, Browser, Replay };
struct AppliedChange {
    Id commandId = 0;
    Id runId = 0;
    Id channelId = 0;
    Actor actor = Actor::Window;
    Control target;
    double previous = 0;
    double accepted = 0;
    quint64 completedTicks = 0; // At the boundary immediately before the next tick.
    quint64 order = 0;          // Zero-based within the channel and boundary.
    double modelTimeSeconds = 0;
};

struct InitialConditions {
    QString experiment; // Stable variant ID. An ad hoc run can use a project variant.
    QString publication;
    QString lesson;
    QString skill;
    QString snapshotSha256; // The project, settings and all inputs, including unsaved edits.
    QString engineSha256;
    std::optional<quint64> seed;
    QJsonObject source; // Only for a verified Designer variant.
};

enum class Outcome { Completed, Cancelled, Failed };
struct ChannelEnd {
    Id channelId = 0;
    quint64 completedTicks = 0;
};
struct RunResult {
    Id runId = 0;
    Outcome outcome = Outcome::Completed;
    std::vector<ChannelEnd> channels;
    QString artifactSha256;
    QString diagnostic;
};

struct ExperimentRecord {
    Run run;
    std::vector<ControlledChannel> channels;
    std::vector<AppliedChange> changes;
    InitialConditions initial;
    std::optional<RunResult> result;
};

enum class RecordError {
    None, UnknownVersion, Incomplete, Invalid, WrongTarget,
    WrongUnit, Duplicate, InvalidOrder, ForbiddenChange
};

// An error leaves the output untouched. The format version is separate from project.revision.
[[nodiscard]] RecordError validateRecord(const ExperimentRecord& record);
[[nodiscard]] RecordError writeRecord(const ExperimentRecord& record, QByteArray& json);
[[nodiscard]] RecordError readRecord(const QByteArray& json, ExperimentRecord& record);

} // namespace NMSDK::portal

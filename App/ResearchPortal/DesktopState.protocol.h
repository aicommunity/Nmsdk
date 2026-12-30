#pragma once

#include "DesktopPresence.protocol.h"

namespace NMSDK::portal {

inline constexpr int desktopLimit = 128;

inline bool validLabWorker(const QJsonObject& run, const QJsonValue& worker, const QString& parentPid)
{
    const auto phase = run.value("phase").toString();
    const auto pid = worker.toString();
    const int ticks = run.value("ticks").toInt(-1);
    if (!worker.isString() || ticks<0 || run.value("hz").toInt(-1)<=0) return false;
    if (phase=="running" || phase=="pausing" || phase=="paused")
        return designer::validId(pid) && pid!=parentPid;
    if (!pid.isEmpty()) return false;
    if (phase=="starting") return ticks==0;
    if (phase=="completed") return ticks>0;
    return phase=="stopping" || phase=="cancelled" || phase=="failed";
}

// A lab document has its own identity, unrelated to the shared RDK project.
// Only catalogue keys may appear as labels. No path, draft or worker output.
inline bool validLabState(const QJsonObject& lab, const QString& parentPid)
{
    const auto view = lab.value("view").toString();
    const auto project = lab.value("project");
    const auto label = lab.value("label").toString();
    const auto value = lab.value("run");
    if (lab.size()!=4 || !lab.value("label").isString() || label.size()>64 ||
        !lab.contains("run") || !project.isString()) return false;
    for (const auto c : label) {
        const auto n = c.unicode();
        if (!((n>='a' && n<='z') || (n>='A' && n<='Z') || (n>='0' && n<='9') ||
              n=='_' || n=='-')) return false;
    }
    if (view=="catalog") return project=="" && label.isEmpty() && value.isNull();
    if (!designer::validUuid(project)) return false;
    if (view=="record") return label.isEmpty() && value.isNull();
    if (view!="project") return false;
    if (value.isNull()) return true;

    const auto run = value.toObject();
    const int point = run.value("point").toInt(-1);
    const int count = run.value("points").toInt(-1);
    if (run.size()!=7 || !designer::validUuid(run.value("id")) || run.value("id")==project ||
        point<0 || count<point || (point==0 && count!=0)) return false;
    return validLabWorker(run,run.value("pid"),parentPid);
}

inline bool validDesktopState(const QJsonObject& state, const QString& parentPid = {}, bool listed = false)
{
    static const QSet<QString> modes = {"designer","neuron-lab","structural-training"};
    const auto active = state.value("active").toString();
    const auto windows = state.value("windows").toArray();
    const auto project = state.value("project").toObject();
    const int fields = 4 + (state.contains("lab") ? 1 : 0) + (listed ? 3 : 0);
    if (state.size()!=fields || !modes.contains(active) || !state.value("switching").isBool()
        || windows.isEmpty() || windows.size() > modes.size() || project.size() != 3 ||
        !project.value("open").isBool() || !designer::validLabel(project.value("label"))) return false;
    QSet<QString> seen;
    for (const auto& value : windows) {
        const auto w = value.toObject();
        const auto key = w.value("scenario").toString();
        if (w.size() != 3 || !modes.contains(key) || seen.contains(key)
            || !w.value("visible").isBool() || !w.value("minimized").isBool()) return false;
        seen.insert(key);
    }
    // A previous client may report the window without its lab extension.
    if (state.contains("lab") && (!seen.contains("neuron-lab") ||
        !validLabState(state.value("lab").toObject(),parentPid))) return false;
    const auto label = project.value("label").toString();
    const auto channels = project.value("channels").toInt(-1);
    return seen.contains(active) && channels >= 0 &&
           (project.value("open").toBool() || (label.isEmpty() && channels == 0));
}

inline bool validDesktopList(const QJsonObject& message)
{
    if (message.size()!=2) return false;
    if (message.value("ok")==false)
        return message.value("error")=="instance_directory_unavailable";
    if (message.value("ok")!=true || !message.value("instances").isArray()) return false;
    const auto instances = message.value("instances").toArray();
    if (instances.size()>desktopLimit) return false;
    QSet<QString> seen;
    for (const auto& value : instances) {
        // Do not take() from a shared Qt 5 JSON object. The caller still
        // needs every original field when it serializes the validated reply.
        const auto row = value.toObject();
        const auto id = row.value("id").toString();
        const auto pid = row.value("pid").toString();
        const auto connection = row.value("connection").toString();
        if (!designer::validId(id) || seen.contains(id) || !designer::validId(pid) ||
            !(connection=="online" || connection=="checking" || connection=="disconnected") ||
            !validDesktopState(row,pid,true)) return false;
        seen.insert(id);
    }
    return true;
}

} // namespace NMSDK::portal

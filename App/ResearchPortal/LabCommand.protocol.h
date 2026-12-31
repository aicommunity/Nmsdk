#pragma once

#include "DesktopState.protocol.h"

namespace NMSDK::portal::laboratory {

inline bool changesRun(const QJsonValue& action)
{
    return action=="labStep" || action=="labResume" || action=="labPause" || action=="labCancel";
}

// The PID belongs to the GUI. A worker PID can be reused and is never an address.
inline bool validCommand(const QJsonObject& request)
{
    const auto action = request.value("action");
    if (!designer::validId(request.value("id").toString()) ||
        !designer::validId(request.value("pid").toString())) return false;
    if (action=="labEvidence" || action=="trainingEvidence")
        return request.size()==4 && designer::validUuid(request.value("nonce"));
    if (!designer::validUuid(request.value("project")) || !designer::validUuid(request.value("runId")) ||
        request.value("project")==request.value("runId")) return false;
    if (action=="labStatus") return request.size()==5;
    if (!designer::validUuid(request.value("control")) || !designer::validUuid(request.value("command")))
        return false;
    if (action=="labReceipt") return request.size()==8 && changesRun(request.value("operation"));
    return request.size()==7 && changesRun(action);
}

inline bool validReply(const QJsonObject& request, const QJsonObject& reply, const QString& pid)
{
    const auto action = request.value("action");
    const auto process = reply.value("pid").toString();
    if (!validCommand(request) || reply.value("version")!=1 || !reply.value("ok").isBool() ||
        reply.value("id")!=request.value("id") || !designer::matchesPid(request,process) ||
        (!pid.isEmpty() && pid!=process)) return false;
    if (action=="labEvidence" || action=="trainingEvidence") {
        if (reply.value("ok")==false) {
            const auto code=reply.value("error");
            return reply.size()==5 && (code=="lab_unavailable" || code=="unavailable" || code=="editor_busy");
        }
        return reply.size()==7 && reply.value("operation")==action &&
               reply.value("nonce")==request.value("nonce") && designer::validPractice(reply.value("evidence"),action);
    }
    const bool receipt = action=="labReceipt";
    const bool reading = action=="labStatus";
    if (reply.value("ok")==false) {
        static const QSet<QString> errors{
            "lab_unavailable","project_changed","run_changed","revision_conflict","invalid_transition",
            "editor_busy","unsupported_model","unavailable"
        };
        const auto error = reply.value("error");
        return reply.size()==5 && (errors.contains(error.toString()) || (receipt && error=="receipt_missing") ||
                                   (!reading && error=="command_conflict"));
    }
    const auto operation = receipt ? request.value("operation") : action;
    const auto actor = reply.value("actor");
    const auto cmd = reply.value("command");
    const auto phase = reply.value("phase");
    if (reply.size()!=15 || reply.value("operation")!=operation || !reply.value("replayed").isBool() ||
        reply.value("project")!=request.value("project") || reply.value("runId")!=request.value("runId") ||
        !designer::validUuid(reply.value("control")) ||
        !validLabWorker(reply,reply.value("childPid"),process)) return false;
    if (reading)
        return reply.value("replayed")==false && ((actor=="desktop" && cmd=="") ||
                (actor=="portal" && designer::validUuid(cmd)));

    // A receipt reflects acceptance at the GUI. Later status reads may
    // show a different phase, count, controller or even a different run.
    if (actor!="portal" || cmd!=request.value("command") || reply.value("control")==request.value("control") ||
        (receipt && reply.value("replayed")!=true)) return false;
    if (operation=="labCancel") return phase=="stopping";
    if (operation=="labPause") return phase=="pausing" || phase=="paused";
    return phase=="running";
}

} // namespace NMSDK::portal::laboratory

// Shared multiplexing on both local IPC hops. HTTP keeps the two APIs separate.
namespace NMSDK::portal::desktop {

inline bool validCommand(const QJsonObject& request)
{
    return laboratory::validCommand(request) || designer::validCommand(request);
}

inline bool mutates(const QJsonObject& request)
{
    return laboratory::changesRun(request.value("action")) || designer::mutates(request);
}

inline bool validReply(const QJsonObject& request, const QJsonObject& reply, const QString& pid)
{
    if (laboratory::validCommand(request)) return laboratory::validReply(request,reply,pid);
    return designer::validReply(request,reply,pid);
}

} // namespace NMSDK::portal::desktop

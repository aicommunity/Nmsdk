#pragma once

// Shared by the GUI, the dispatcher and the HTTP bridge. No GUI dependencies.
#include <QJsonArray>
#include <QDateTime>
#include <QJsonObject>
#include <QSet>
#include <QUuid>
#include <cmath>

namespace NMSDK::portal::designer {

inline bool validId(const QString& text)
{
    const auto id = text.toULongLong();
    return id != 0 && text == QString::number(id);
}

inline bool validUuid(const QJsonValue& value)
{
    const auto text = value.toString();
    const QUuid uuid(text);
    return !uuid.isNull() && text == uuid.toString(QUuid::WithoutBraces);
}

inline bool validNumber(const QJsonValue& value)
{
    return value.isDouble() && std::isfinite(value.toDouble());
}

inline bool validLabel(const QJsonValue& value)
{
    const auto label = value.toString();
    if (!value.isString() || label.size() > 100 || label == "." || label == ".." ||
        label.contains('/') || label.contains('\\') || label.contains(':')) return false;
    for (const auto ch : label)
        if (ch.category() == QChar::Other_Control || ch.category() == QChar::Other_Format) return false;
    return true;
}

inline bool saveOperation(const QJsonValue& operation)
{
    return operation == "save" || operation == "copy";
}

inline bool applicationControl(const QJsonValue& action)
{
    return action=="applicationResume" || action=="applicationPause" || action=="applicationCancel" ||
           action=="applicationStimulate";
}

inline bool applicationCommand(const QJsonValue& action)
{
    return action=="application" || action=="applicationStart" || applicationControl(action);
}

inline bool mutates(const QJsonObject& request)
{
    const auto action = request.value("action");
    // Looking up a receipt never resubmits the operation it refers to.
    return action == "edit" || saveOperation(action) || action=="applicationStart" ||
           applicationControl(action);
}

inline bool matchesPid(const QJsonObject& request, const QString& pid)
{
    // Only inspect and edit use the original, instance-only address.
    return !request.contains("pid") || request.value("pid") == pid;
}

inline bool validCaptureFields(const QJsonObject& request)
{
    return validId(request.value("id").toString()) && validId(request.value("pid").toString()) &&
           validUuid(request.value("command")) && validUuid(request.value("project")) &&
           validUuid(request.value("revision")) && validUuid(request.value("channel")) &&
           validNumber(request.value("amplitude"));
}

// Version 1 submissions omit mode. A live schedule must start at a
// confirmed pause, including when the initial state comes from Designer.
inline bool validSubmissionMode(const QJsonObject& request, int fixedSize)
{
    if (!request.contains("mode")) return request.size() == fixedSize;
    return request.size() == fixedSize + 1 && request.value("mode") == "interactive" &&
           request.value("paused") == true;
}

inline bool validSubmission(const QJsonObject& request)
{
    return validSubmissionMode(request, 10) && request.value("action") == "submit" &&
           request.value("experiment") == "project:variant:Fig5" && request.value("paused").isBool() &&
           validCaptureFields(request);
}

// Only the dispatcher converts an accepted queue request into a read of
// the selected GUI. Queue policy and the worker's start mode stay outside it.
inline QJsonObject captureRequest(const QJsonObject& submission)
{
    if (!validSubmission(submission)) return {};
    auto request = submission;
    request.remove("experiment");
    request.remove("paused");
    request.remove("mode");
    request.insert("action","capture");
    return request;
}

inline bool validStimulus(const QJsonObject& event)
{
    const int tick=event.value("tick").toInt(-1);
    const auto value=event.value("amplitude");
    return tick>=0 && tick<3200 && validNumber(value) && value.toDouble()>=0. && value.toDouble()<=1.;
}

inline bool validDigest(const QString& text)
{
    if (text.size() != 64) return false;
    for (const auto ch : text)
        if (!(ch >= '0' && ch <= '9') && !(ch >= 'a' && ch <= 'f')) return false;
    return true;
}

// An explicit local read. The nonce correlates the reply with this request.
// It is neither authentication of the operator nor a signature on the records.
inline bool validPractice(const QJsonValue& value, const QJsonValue& source)
{
    if (!value.isArray()) return false;
    const auto rows=value.toArray();
    if (source!="designerEvidence" && source!="labEvidence" && source!="trainingEvidence") return false;
    if (rows.size()>(source=="labEvidence"?32:1)) return false;
    const double limit=double(QDateTime::currentMSecsSinceEpoch())+300000.;
    double previous=0;
    QSet<QString> proofs, actions;
    for (const auto& item:rows) {
        const auto row=item.toObject();
        const auto topic=row.value("topic").toString();
        const auto action=row.value("action").toString();
        const auto run=row.value("runKey").toString();
        const auto proof=row.value("proofKey").toString();
        const auto ms=row.value("completedAt");
        if (row.size()!=7 || row.value("skill")!="desktop" || row.value("interface")!="window" ||
            !(source=="designerEvidence" ? (topic=="03" && action=="reopen-diagram") :
              source=="trainingEvidence" ? (topic=="05" && action=="iris-stage") :
              (topic=="01" && action=="first-step") || (topic=="02" && action=="compare-tempo") ||
              (topic=="04" && action=="amplitude") || (topic=="06" && action=="readback") ||
              (topic=="07" && action=="resume-series")) ||
            !designer::validDigest(run) || !designer::validDigest(proof) ||
            run==QString(64,'0') || proof==QString(64,'0') || run==proof ||
            proofs.contains(proof) || actions.contains(topic+run) ||
            !designer::validNumber(ms) || ms.toDouble()!=std::floor(ms.toDouble()) ||
            ms.toDouble()<=0 || ms.toDouble()>limit || ms.toDouble()<previous) return false;
        previous=ms.toDouble();
        proofs.insert(proof);
        actions.insert(topic+run);
    }
    return true;
}

inline bool validReplayReference(const QJsonObject& object)
{
    return validId(object.value("replayOf").toString()) &&
           validDigest(object.value("originalReceiptSha256").toString());
}

inline bool validCommand(const QJsonObject& request)
{
    const auto action = request.value("action");
    if (action == "capture") return request.size() == 8 && validCaptureFields(request);
    if (!validId(request.value("id").toString())) return false;
    if (action == "inspect") return request.size() == 2;
    if (action == "designerEvidence")
        return request.size()==4 && validId(request.value("pid").toString()) && validUuid(request.value("nonce"));
    if (action=="application")
        return request.size()==3 && validId(request.value("pid").toString());
    if (action=="applicationStart") {
        const bool replay=request.contains("replayOf");
        const bool interactive=request.contains("mode");
        return request.size()==9+(interactive?1:0)+(replay?2:0) &&
               validCaptureFields(request) && request.value("reset")==true &&
               (!interactive || request.value("mode")=="interactive") &&
               (!replay || validReplayReference(request));
    }
    if (!validUuid(request.value("command")) || !validUuid(request.value("project")) ||
        !validUuid(request.value("revision"))) return false;
    if (action == "edit")
        return request.size() == 9 && validUuid(request.value("channel")) &&
               request.value("component") == "PGenerator" && request.value("property") == "Amplitude" &&
               validNumber(request.value("value"));
    if (!validId(request.value("pid").toString())) return false;
    if (applicationControl(action))
        return validUuid(request.value("channel")) && validId(request.value("runId").toString()) &&
               validUuid(request.value("control")) && (action=="applicationStimulate"
                  ? request.size()==11 && validStimulus(request) : request.size()==9);
    if (action == "receipt")
        return request.size() == 7 && saveOperation(request.value("operation"));
    return request.size() == 6 && saveOperation(action);
}

inline bool verifiedSource(const QJsonObject& source)
{
    const auto amplitude=source.value("amplitude").toDouble();
    return source.size()==9 && validCaptureFields(source) && source.value("dirty").isBool() &&
           validDigest(source.value("modelSha256").toString()) && amplitude>=0. && amplitude<=1.;
}

// The array retains submission order. A failure during a step can leave
// a verified prefix at that exact tick, followed by one uncertain write.
// Its 1-based position in the array is the numerical journal command ID.
inline bool applicationSchedule(const QJsonObject& run, int ticks)
{
    if (!run.contains("mode")) return true;
    if (run.value("mode")!="interactive" || !run.value("stimuli").isArray()) return false;
    const auto stimuli=run.value("stimuli").toArray();
    const int applied=run.value("applied").toInt(-1);
    const int uncertain=run.value("unconfirmed").toInt(-1);
    const bool failed=run.value("phase")=="failed";
    if (stimuli.size()>128 || applied<0 || applied>stimuli.size() ||
        uncertain<0 || uncertain>stimuli.size() || (!failed && uncertain)) return false;
    QSet<QString> ids{run.value("source").toObject().value("command").toString()};
    int before=0, boundary=0, pendingIndex=-1;
    for (int i=0; i<stimuli.size(); ++i) {
        const auto item=stimuli.at(i).toObject();
        const auto uuid=item.value("command").toString();
        if (item.size()!=4 || !validStimulus(item) || !validUuid(uuid) || ids.contains(uuid) ||
            (item.value("actor")!="browser" && item.value("actor")!="window")) return false;
        ids.insert(uuid);
        if (item.value("command")==run.value("command") &&
            (run.contains("replayOf") || i+1!=stimuli.size() || item.value("actor")!=run.value("actor"))) return false;
        const auto tick=item.value("tick").toInt();
        if (tick<ticks) ++before;
        if (tick==ticks) {
            if (i+1==uncertain) pendingIndex=boundary;
            ++boundary;
        }
    }
    return before<=applied && applied<=before+(failed?boundary:0) &&
           (!uncertain || pendingIndex==applied-before);
}

// Only a completed experiment can be selected as a replay source. Its
// receipt covers the whole experiment, not just the output manifest.
inline bool applicationComparison(const QJsonObject& run)
{
    const auto phase=run.value("phase");
    const bool replay=run.contains("replayOf");
    const bool completed=phase=="completed";
    const int size=10+(run.contains("mode")?4:0)+(replay?4:0)+(completed?1:0);
    if (run.size()!=size || (completed && !validDigest(run.value("receiptSha256").toString())))
        return false;
    if (!replay) return true;
    if (!validReplayReference(run) || run.value("replayOf")==run.value("runId") ||
        (completed && run.value("receiptSha256")==run.value("originalReceiptSha256")) ||
        !run.value("firstDifference").isString()) return false;
    const auto comparison=run.value("comparison");
    const auto difference=run.value("firstDifference").toString();
    if (difference.size()>512) return false;
    if (completed && comparison=="different") {
        if (difference.trimmed().isEmpty()) return false;
        for (const auto ch : difference)
            if (ch.category()==QChar::Other_Control || ch.category()==QChar::Other_Format) return false;
        return true;
    }
    if (!difference.isEmpty()) return false;
    if (completed) return comparison=="match";
    return (phase=="running" || phase=="paused") ? comparison=="pending" : comparison=="unavailable";
}

// Only the process owner emits this state. Validate it on both IPC hops.
// A command receipt describes its own boundary, even after the clock moved.
inline bool applicationReply(const QJsonObject& request,const QJsonObject& reply)
{
    const auto action=request.value("action");
    const bool reading=action=="application";
    if (reply.size()!=(reading?5:6) || (!reading && !reply.value("replayed").isBool())) return false;
    if (reading && reply.value("run").isNull()) return true;
    const auto run=reply.value("run").toObject();
    const auto source=run.value("source").toObject();
    const auto phase=run.value("phase");
    const auto ticks=run.value("ticks").toInt(-1);
    const auto error=run.value("error");
    const auto artifact=run.value("artifactSha256");
    const auto origin=[](const QJsonValue& v){return v=="browser" || v=="window";};
    if (!applicationComparison(run) || !applicationSchedule(run,ticks) ||
        !verifiedSource(source) || source.value("id")!=reply.value("id") ||
        source.value("pid")!=reply.value("pid") || !validId(run.value("runId").toString()) ||
        !validUuid(run.value("control")) || !validUuid(run.value("command")) ||
        !origin(run.value("actor")) || !origin(run.value("initiatedBy")) ||
        ticks<0 || ticks>3200 || !error.isString() || !artifact.isString()) return false;
    if (phase=="running" || phase=="paused") {
        if (ticks>=3200 || error!="" || artifact!="") return false;
    } else if (phase=="completed" || phase=="cancelled") {
        if ((phase=="completed")!=(ticks==3200) || error!="" || !validDigest(artifact.toString()))
            return false;
    } else if (phase=="failed") {
        if (error=="storage_failed") {
            if (artifact!="") return false;
        } else if (error!="calculation_failed" || !validDigest(artifact.toString())) return false;
    } else return false;
    if (reading) return true;
    if (run.value("actor")!="browser" || run.value("command")!=request.value("command")) return false;
    for (const auto* key:{"project","revision","channel"})
        if (source.value(key)!=request.value(key)) return false;
    if (action=="applicationStart")
        return phase=="paused" && !ticks && run.value("initiatedBy")=="browser" &&
               run.value("mode")==request.value("mode") &&
               run.value("replayOf")==request.value("replayOf") &&
               run.value("originalReceiptSha256")==request.value("originalReceiptSha256") &&
               (run.contains("replayOf") || run.value("stimuli").toArray().isEmpty()) &&
               source.value("command")==request.value("command") &&
               source.value("amplitude").toDouble()==request.value("amplitude").toDouble();
    if (request.value("runId")!=run.value("runId") || run.value("control")==request.value("control"))
        return false;
    if (action=="applicationStimulate") {
        if (run.contains("replayOf")) return false;
        const auto list=run.value("stimuli").toArray();
        if (list.isEmpty() || phase!="paused" || request.value("tick").toInt()<ticks) return false;
        const auto last=list.last().toObject();
        return last.value("command")==request.value("command") && last.value("actor")=="browser" &&
               last.value("tick")==request.value("tick") &&
               last.value("amplitude").toDouble()==request.value("amplitude").toDouble();
    }
    return action=="applicationResume" ? phase=="running" :
           action=="applicationPause" ? phase=="paused" : phase=="cancelled";
}

// Validate the PID from discovery where available and bind both IPC hops
// to the same original browser request, including negative acknowledgements.
inline bool validReply(const QJsonObject& request, const QJsonObject& reply, const QString& pid = {})
{
    const auto process = reply.value("pid").toString();
    if (!validCommand(request) || !validId(process) || (!pid.isEmpty() && pid != process) ||
        !matchesPid(request,process) ||
        reply.value("id") != request.value("id") || reply.value("version").toInt() != 1 ||
        !reply.value("ok").isBool()) return false;
    const auto action = request.value("action");
    if (action=="designerEvidence") {
        if (reply.value("ok")==false) {
            const auto code=reply.value("error");
            return reply.size()==5 && (code=="designer_unavailable" || code=="unavailable" || code=="editor_busy");
        }
        return reply.size()==7 && reply.value("operation")==action &&
               reply.value("nonce")==request.value("nonce") && validPractice(reply.value("evidence"),action);
    }
    const bool capture = action == "capture";
    const bool disk = saveOperation(action) || action == "receipt";
    if (!reply.value("ok").toBool()) {
        static const QSet<QString> errors{
            "revision_conflict","project_changed","channel_changed","editor_busy","calculation_active",
            "no_project","designer_unavailable","property_unavailable","command_conflict",
            "verification_failed","unavailable","too_many_channels"
        };
        static const QSet<QString> diskErrors{
            "disk_conflict","busy","save_failed","receipt_missing","copy_unavailable"
        };
        const auto error = reply.value("error").toString();
        static const QSet<QString> runErrors{
            "run_changed","storage_failed","calculation_failed","invalid_transition",
            "unsupported_model","invalid_amplitude","interactive_only","schedule_late","schedule_full",
            "replay_unavailable","replay_changed","replay_read_only"
        };
        return reply.size() == 5 && (errors.contains(error) || (disk && diskErrors.contains(error)) ||
                (applicationCommand(action) && runErrors.contains(error)) ||
                (capture && (error == "unsupported_model" || error == "invalid_amplitude")));
    }

    if (applicationCommand(action)) return applicationReply(request,reply);
    if (capture) {
        const auto amplitude = reply.value("amplitude");
        return reply.size() == 11 && reply.value("command") == request.value("command") &&
               reply.value("project") == request.value("project") &&
               reply.value("revision") == request.value("revision") &&
               reply.value("channel") == request.value("channel") && validNumber(amplitude) &&
               amplitude.toDouble() == request.value("amplitude").toDouble() &&
               reply.value("dirty").isBool() && validDigest(reply.value("modelSha256").toString());
    }

    const bool edit = action == "edit";
    if ((edit || disk) && (reply.value("command") != request.value("command") ||
                           reply.value("project") != request.value("project") ||
                           !reply.value("replayed").isBool())) return false;
    if (disk) {
        const bool lookup = request.value("action") == "receipt";
        const auto operation = request.value(lookup ? "operation" : "action");
        const auto destination = operation == "save" ? QStringLiteral("original") :
                                 QStringLiteral("NM-") + request.value("command").toString();
        if (reply.size() != 13 || reply.value("operation") != operation ||
            reply.value("revision") != request.value("revision") ||
            reply.value("destination") != destination || !validDigest(reply.value("sha256").toString()) ||
            reply.value("files").toInt() <= 0 || (lookup && !reply.value("replayed").toBool())) return false;
    } else {
        if (reply.size() != (edit ? 12 : 9) || !validUuid(reply.value("project")) ||
            !validUuid(reply.value("revision")) || !validLabel(reply.value("label")) ||
            !reply.value("dirty").isBool()) return false;
        if (edit && (!validNumber(reply.value("applied")) ||
                     reply.value("applied") != request.value("value"))) return false;
    }

    const auto channels = reply.value("channels").toArray();
    if (!reply.value("channels").isArray() || channels.size() > 128 || (disk && channels.isEmpty())) return false;
    QSet<QString> seen;
    bool matched = false;
    for (const auto& value : channels) {
        const auto row = value.toObject();
        const auto channel = row.value("channel");
        const auto amplitude = row.value("amplitude");
        if (row.size() != 3 || !validUuid(channel) || seen.contains(channel.toString()) ||
            row.value("index").toInt(-1) != seen.size() ||
            (!amplitude.isNull() && !validNumber(amplitude))) return false;
        seen.insert(channel.toString());
        if (edit && channel == request.value("channel"))
            matched = amplitude == reply.value("applied");
    }
    return !edit || matched;
}

} // namespace NMSDK::portal::designer

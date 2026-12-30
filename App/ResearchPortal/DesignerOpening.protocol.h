#pragma once

#include "DesktopPresence.protocol.h"

namespace NMSDK::portal::opening {

inline bool request(const QJsonObject& value)
{
    const auto action=value.value("action");
    return (action=="openFig5" || action=="openStatus") && value.size()==2 &&
           designer::validUuid(value.value("command"));
}

inline bool refusal(const QString& error)
{
    return error=="gui_disabled" || error=="invalid_source" || error=="open_failed" ||
           error=="open_missing" || error=="storage_failed" || error=="open_limit" ||
           error=="open_unavailable";
}

inline bool validReply(const QJsonObject& command, const QJsonObject& value)
{
    if (value.value("ok")==false)
        return value.size()==2 && refusal(value.value("error").toString()) &&
               (value.value("error")!="open_missing" || command.value("action")=="openStatus");
    if (value.value("ok")!=true || value.value("command")!=command.value("command")) return false;
    const auto phase=value.value("phase");
    if (phase=="ready")
        return value.size()==5 && designer::validId(value.value("id").toString()) &&
               designer::validId(value.value("pid").toString());
    return value.size()==3 && (phase=="starting" || phase=="unconfirmed");
}

} // namespace NMSDK::portal::opening

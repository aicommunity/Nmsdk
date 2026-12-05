#pragma once
#include <QSysInfo>
#include <QString>
#include <stdexcept>

namespace NmsdkTests {
inline bool AxoneMainEvaluationHostAllowed(const QString& actualHost){
    return actualHost==QStringLiteral("AQUA3060") || actualHost==QStringLiteral("MINIPC") ||
        actualHost==QStringLiteral("RYZEN7-5825U");
}
inline QString AxoneMainEvaluationOperatingSystemHost(){
    // QSysInfo queries the OS host; COMPUTERNAME in the worker environment is
    // not an admission credential and is never substituted for the real node.
    return QSysInfo::machineHostName().toUpper();
}
inline void RequireAxoneMainEvaluationHost(){
    if(!AxoneMainEvaluationHostAllowed(AxoneMainEvaluationOperatingSystemHost()))
        throw std::runtime_error("main_eval_undeclared_execution_host");
}
}

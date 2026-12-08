#pragma once
#include "AxoneRobustnessWindowPlan.h"

namespace NmsdkTests::AxoneAccountedReference {
using namespace NmsdkTests::AxoneRobustnessPlan;
inline bool Is(const QJsonObject& value){return value["kind"]==QJsonValue("axone_accounted_frozen_parent_catalog_reference");}
inline void Shape(const QJsonObject& value){
    Need(value.size()==9 && Is(value) && Integer(value["schema_version"])==1 && Integer(value["parent_count"])==310 &&
        Integer(value["complete_numeric_parent_count"])==300 && Integer(value["partial_numeric_parent_count"])==10 &&
        value["p6_full_numeric_completion"]==QJsonValue(false) && value["original_runtime_uncertainty_preserved"]==QJsonValue(true) &&
        QRegularExpression("^[0-9a-f]{40}$").match(value["reader_producer_root"].toString()).hasMatch(),"P7_accounted_reference");
    const auto p=value["pointer"].toObject();const auto path=p["archive_relative"].toString();
    Need(p.size()==4 && path.startsWith("Seals/") && path.endsWith("/pointer.archive.json") &&
        !path.contains('\\') && !path.contains(':') && !path.contains("//") && !path.split('/').contains("..") &&
        !path.split('/').contains(".") && Integer(p["bytes"],1048576)>0 && Hash(p["sha256"]) && Hash(p["manifest_sha256"]),
        "P7_accounted_reference_pointer");
}
}

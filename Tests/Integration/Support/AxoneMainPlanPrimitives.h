#pragma once
#include <QJsonObject>
#include <cmath>
#include <stdexcept>

namespace NmsdkTests {
inline void MainPlanNeed(bool value,const char* reason){if(!value)throw std::runtime_error(reason);}
inline unsigned MainPlanUnsigned(const QJsonValue& value,unsigned minimum,unsigned maximum,const char* reason){
    const double number=value.toDouble(-1.);
    MainPlanNeed(value.isDouble() && std::isfinite(number) && number==std::floor(number) &&
        number>=minimum && number<=maximum,reason);return unsigned(number);
}
inline bool MainPlanSha256(const QString& value){
    if(value.size()!=64)return false;for(const QChar c:value)
        if(!((c>='0' && c<='9') || (c>='a' && c<='f')))return false;return true;
}
}

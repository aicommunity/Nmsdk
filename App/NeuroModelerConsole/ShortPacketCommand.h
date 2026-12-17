#pragma once
#include "TimeLearner/PacketFit.h"

namespace ShortPacketCommand {
using namespace NMSDK::TimeLearner::ShortPacket;
using NMSDK::TimeLearner::PacketFit::train;
inline int execute(const QString& value) {
    try {
        const auto parts=value.split(',');
        QJsonObject result;
        if(parts.first()=="calibrate") {
            check(parts.size()==19,"expected early, late and 16 silent foil peaks");
            auto number=[&](int i) {
                bool ok=false;
                double x=parts[i].toDouble(&ok);
                check(ok,"invalid voltage");
                return x;
            };
            std::array<double,16> foils{};
            for(int i=0;i<16;++i) foils[i]=number(i+3);
            result["threshold"]=calibratedThreshold(number(1),number(2),foils);
        } else {
            check(parts.size()==5,"expected method and four ticks");
            Packet ticks{};
            for(int i=0;i<4;++i) {
                bool ok=false;
                ticks[i]=parts[i+1].toInt(&ok);
                check(ok && ticks[i]>=20 && ticks[i]<=520,"invalid tick");
            }
            result=train(parts[0],ticks);
        }
        std::puts(QJsonDocument(result).toJson(QJsonDocument::Compact).constData());
        return 0;
    } catch(const std::exception& e) {
        std::fprintf(stderr,"short packet: %s\n",e.what());
        return 2;
    }
}
}

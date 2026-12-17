#pragma once
#include "NNeuronAxoneTimeLearner.h"
#include "NNeuronTimeLearnerBranch.h"
#include <QJsonArray>
#include <QJsonDocument>
#include <QJsonObject>
#include <cstdio>

namespace ShortPacketCommand {
using namespace NMSDK::TimeLearner::ShortPacket;

inline QJsonObject train(const QString& method, Packet t, std::vector<Projection>* history=nullptr) {
    QJsonArray ticks,isi;
    int previous=0;
    for(int tick:t) {
        ticks.append(tick);
        isi.append((tick-previous)/20000.);
        previous=tick;
    }
    if(method=="stem") {
        auto fit=NMSDK::NNeuronAxoneTimeLearner::TrainShortPacket(t);
        QJsonArray delays;
        for(int tick:fit.delays) delays.append(tick);
        QJsonObject input{{"expected_source_ticks",ticks},{"isi_s",isi}};
        QJsonObject request{{"center",ticks},{"input",input},{"source","stem"},
                            {"preflight",true},{"gain",fit.gain},{"turn_on",fit.turnOn},
                            {"delays",delays},{"threshold",fit.threshold}};
        return {{"request",request}};
    }
    check(method=="branch","expected branch or stem");
    auto fit=NMSDK::NNeuronTimeLearnerBranch::TrainShortPacket(t,history);
    QJsonObject request{{"ticks",ticks},{"site",fit.site},{"length",fit.length},
                        {"resistance",fit.resistance},{"middle_scale",fit.middle},
                        {"distal_scale",fit.distal},{"threshold",fit.threshold}};
    if(fit.contacts==1) request["middle_contacts"]=1;
    if(fit.extension) request["tip"]=fit.extension;
    else request["shared_resistance"]=fit.sharedResistance;
    return {{"request",request},{"isolated_offset_ticks",fit.isolatedOffset},
            {"isolated_amplitude_error",fit.amplitudeError},
            {"isolated_timing_ok",std::abs(fit.isolatedOffset)<=2}};
}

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

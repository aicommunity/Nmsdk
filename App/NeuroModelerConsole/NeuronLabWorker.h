#pragma once
#include "../../Libraries/Nmsdk-PulseLib/Core/NeuronExperimentSession.h"
#include <QJsonArray>
#include <QJsonDocument>
#include <QJsonObject>
#include <QFile>
#include <QDir>
#include <QElapsedTimer>
#include <QtEndian>
#include <iostream>

namespace labworker {
// Explicit opt-in. The controller creates a private project and empty output
// directory per run. A complete block becomes visible only after LAB DATA.
inline int run(RDK::UApplication& app){
    try{
        const auto dest=qEnvironmentVariable("NMSDK_LAB_OUTPUT");
        if(dest.isEmpty() || !QDir(dest).exists() || app.GetProjectConfig().NumChannels!=1)
            throw std::runtime_error("Specify an empty NMSDK_LAB_OUTPUT and a single channel");
        QFile trace(dest+"/trace.bin"),meta(dest+"/trace.json");
        if(!trace.open(QIODevice::WriteOnly|QIODevice::NewOnly) ||
           !meta.open(QIODevice::WriteOnly|QIODevice::NewOnly))throw std::runtime_error("Cannot create new recording");
        NMSDK::lab::NeuronExperimentDefinition spec;
        for(auto name:qEnvironmentVariable("NMSDK_LAB_KEYS").split('|'))
            if(!name.isEmpty())spec.requested.insert(name.toLocal8Bit().toStdString());
        NMSDK::lab::NeuronExperimentSession session(spec);
        session.reset();
        auto& result=session.result;
        std::cout<<"\nLAB READY"<<std::endl;
        std::string command;
        while(std::getline(std::cin,command)){
            if(command=="stop")return 0;
            if(command=="save"){
                if(!app.SaveProject())throw std::runtime_error("Save failed");
                std::cout<<"\nLAB SAVED"<<std::endl;
                return 0;
            }
            auto parts=QString::fromStdString(command).split(' ');
            int steps=parts.value(0).toInt();
            double until=parts.value(1).toDouble();
            int edge=parts.value(2,"-1").toInt();
            if(steps<=0 || steps>10000000)throw std::runtime_error("Invalid step count");
            bool hit=false;
            QElapsedTimer timer;timer.start();
            for(int i=0;i<steps;++i){
                double prior=(edge>=2 && size_t(edge)<result.row.size())?result.row[edge]:0.;
                session.step();
                if(result.ticks==1){
                    if(qEnvironmentVariableIsSet("NMSDK_LAB_GRAPH")){
                        using namespace RDK;
                        QByteArray xml=MModel_SaveComponent(0,"",ptPubParameter|ptPubSysParameter);
                        QFile graph(dest+"/assembled.xml");
                        if(xml.isEmpty()||!graph.open(QIODevice::WriteOnly|QIODevice::NewOnly)||graph.write(xml)!=xml.size())
                            throw std::runtime_error("Cannot record assembled project");
                        graph.close();
                    }
                    QJsonArray cols;
                    for(auto& col:result.names)cols.append(QString::fromLocal8Bit(col.c_str()));
                    QJsonObject nodes;
                    for(auto& item:session.plan.components)
                        nodes[QString::fromLocal8Bit(item.first.c_str())]=QString::fromLocal8Bit(item.second.c_str());
                    auto bytes=QJsonDocument(QJsonObject{{"version",1},{"columns",cols},{"hz",session.hz},
                        {"components",nodes},{"build",QCoreApplication::applicationVersion()}}).toJson();
                    if(meta.write(bytes)!=bytes.size() || !meta.flush())throw std::runtime_error("Cannot write header");
                    meta.close();
                }
                auto bytes=qint64(result.row.size()*sizeof(double));
                if(QSysInfo::ByteOrder!=QSysInfo::LittleEndian)throw std::runtime_error("Requires little endian");
                if(trace.write(reinterpret_cast<const char*>(result.row.data()),bytes)!=bytes)
                    throw std::runtime_error("Cannot write trace");
                hit=edge>=2 && size_t(edge)<result.row.size() && prior<=0 && result.row[edge]>0;
                if(hit || (until>0 && result.row[1]>=until-1e-12))break;
            }
            if(!trace.flush())throw std::runtime_error("Cannot flush trace");
            std::cout<<"\nLAB DATA "<<result.ticks<<" "<<hit<<" "<<timer.nsecsElapsed()<<std::endl;
        }
        return 0;
    } catch(const std::exception& e){std::cerr<<"LAB ERROR "<<e.what()<<std::endl;return 63;}
}
}

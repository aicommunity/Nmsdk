#pragma once
namespace labbench {
inline int run(){
    using namespace RDK;
    using namespace NMSDK::lab;
    try{
        NeuronExperimentSession session({});
        const bool capture=qEnvironmentVariableIsSet("LAB_REGISTER");
        const int steps=qEnvironmentVariableIntValue("LAB_STEPS");
        QFile trace(qEnvironmentVariable("LAB_BENCH")+"/stream.bin");
        if(capture&&!trace.open(QIODevice::WriteOnly|QIODevice::NewOnly))return 60;
        session.reset();
        QElapsedTimer timer;timer.start();
        for(int i=0;i<steps;++i){
            if(capture){
                session.step();
                auto bytes=qint64(8*session.result.row.size());
                if(trace.write(reinterpret_cast<const char*>(session.result.row.data()),bytes)!=bytes)return 61;
            }else if(MEnv_Calculate(0,nullptr)!=RDK_SUCCESS)return 62;
        }
        if(capture)trace.flush();
        auto elapsed=timer.nsecsElapsed();
        std::cout<<"\nBENCH "<<steps<<" "<<elapsed<<" "<<MModel_GetDoubleTime(0)<<" "<<session.result.row.size()<<std::endl;
        return 0;
    }catch(std::exception& e){std::cerr<<e.what();return 63;}
}
}

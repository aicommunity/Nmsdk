// Independent Article2022 test driver. No PulseLib channel methods.
#include "../../../Libraries/Nmsdk-PulseLib/Core/Article2022.h"
#include <fstream>
#include <string>

int main(int argc,char** argv){
    if(argc!=6)return 2;
    const int hz=std::stoi(argv[1]),cap=std::stoi(argv[2]);
    if(hz<4000||hz>512000||hz%1000||(cap!=1&&cap!=100))return 3;
    NMSDK::Article2022::Parameters p;
#include "n03_parameters.inc"
    p.IntegrationMethod=std::stoi(argv[3]);
    p.LocateEvents=std::stoi(argv[4])!=0;
    NMSDK::Article2022::Neuron neuron;
    if(!neuron.reset(p))return 4;
    std::ofstream f(argv[5],std::ios::binary);
    for(int k=0;k<10*hz;++k){
        double input=k>=5*hz && k<7*hz && (k-5*hz)%(3*hz/10)<hz/1000;
        if(!neuron.step(1./hz,&input,1)||neuron.eventCount>1)return 5;
        const double row[]={neuron.level(),neuron.first,neuron.channel(0)+neuron.channel(2)};
        f.write(reinterpret_cast<const char*>(row),sizeof(row));
    }
    f.close();
    return f?0:6;
}

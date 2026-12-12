#pragma once
#include <fstream>
#include <iomanip>
#include <typeinfo>
#include "../../../Libraries/Nmsdk-PulseLib/Core/NPulseChannelCommon.h"
#include "../../../Libraries/Nmsdk-PulseLib/Core/NPulseSynapse.h"
#include "../../../Libraries/Nmsdk-PulseLib/Core/NPulseLTZone.h"

namespace education {
using namespace RDK;
inline void snapshot(std::ostream &o, UContainer &item, const std::string &key,
                     const std::string &stage, int depth=0) {
    if(depth>32) return;
    auto output=[&](const std::string &name, const auto &v) {
        o<<stage<<'\t'<<key<<'\t'<<typeid(item).name()<<'\t'<<name<<'\t'<<v<<'\n';
    };
    output("children",item.GetNumComponents());
    output("ready",item.IsReady());
    output("init",item.IsInit());
    output("static",item.GetStaticFlag());
    if(auto *ch=dynamic_cast<NMSDK::NPulseChannelCommon*>(&item)) {
        output("connected",ch->SynapticInputs->size());
        int k=0;
        for(auto &m:ch->SynapticInputs.GetData()) {
            if(m.GetSize()) output("g"+std::to_string(++k),m(0,0));
        }
    }
    for(auto name:{"NumSomaMembraneParts","NumDendriteMembraneParts","NumExcitatorySynapses",
        "UseAverageSynapsis","UseAveragePotential","NumChannelsInGroup","UseSpikeStabilizer",
        "TimeConstant","FBResistance","RestingResistance","Resistance","Capacity","Gain",
        "SecretionTC","DissociationTC","InhibitionCoeff","UsePresynapticInhibition","FeedbackGain",
        "Feedback","Threshold","ThresholdOff","PulseAmplitude","Activity","UsePulseSignal","EL",
        "VReset","VResetEnable","TauM","Cm","SynapticInputCoeff","PreOutput","Input","Potential",
        "NeuralPotential","ConfigurationValid","MembraneTau","Ns","Nd","Nsyn","SynapseResistance",
        "MembraneCapacity","MembraneResistance","GeneratorTimeConstant","IaFCm","IaFTauM",
        "Output","SumSynapticInput","SumChannelInput","Vm","Rm","OutputPotential","TimeStep"}) {
        if(item.FindProperty(name)) {
            std::string text;
            item.GetPropertyValue(name,text);
            for(char &c:text) if(c=='\r'||c=='\n'||c=='\t') c=' ';
            output(name,text);
        }
    }
    for(int i=0;i<item.GetNumComponents();++i) {
        auto child=item.GetComponentByIndex(i);
        if(child)snapshot(o,*child,key+"."+child->GetName(),stage,depth+1);
    }
}

inline int probe(const char *file,int hz) {
    if(hz<1 || hz>32000) return 11;
    std::ofstream out(file);
    if(!out) return 12;
    out<<std::setprecision(17)<<"stage\tcomponent\tclass\tproperty\tvalue\n";
    {
        auto model=GetModelLock(0);
        auto storage=model->GetStorage();
        for(auto name:{"NPulseNeuronIaF","NSPNeuronBio","NSPNeuronBio2","NPNeuron","NSPNeuron",
            "NPNeuron1x4","NPNeuron4x1","NPNeuron4x4","NSPNeuronGen","NSPNeuronGenPreinh",
            "NNewSynSPNeuron","NNewSynLPNeuron","NPulseNeuronCable","NPulseNeuronCableMulti",
            "NIntegrateAndFireNeuron","NArticleNeuron","NArticleNeuron2015","NArticleNeuron2022Table"}) {
            auto object=storage->TakeObject(name);
            auto container=dynamic_pointer_cast<UContainer>(object);
            if(!container) { if(object)storage->ReturnObject(object); continue; }
            snapshot(out,*container,name,"TakeObject");
            object->Build();
            snapshot(out,*container,name,"Build");
            storage->ReturnObject(object);
        }
        snapshot(out,*model,"Model","loaded");
    }
    MEnv_Reset(0,0);
    snapshot(out,*GetModelLock(0),"Model","reset");
    for(int i=0;i<=hz/10+2;++i) {
        MEnv_Calculate(0,0);
        if(!i || i>=hz/10-1)
            snapshot(out,*GetModelLock(0),"Model","tick"+std::to_string(i));
    }
    return out.good()?0:13;
}
}

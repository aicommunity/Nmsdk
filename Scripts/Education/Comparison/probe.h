#pragma once
#include <fstream>
#include <memory>
#include <sstream>
#include <iomanip>
#include <typeinfo>
#include <limits>
#include <algorithm>
#include "../../../Libraries/Nmsdk-PulseLib/Core/NPulseChannelCable.h"
#include "../../../Libraries/Nmsdk-PulseLib/Core/NPac.h"
#include "../../../Libraries/Nmsdk-PulseLib/Core/NPulseGeneratorMulti.h"
#include "../../../Libraries/Nmsdk-PulseLib/Core/NPulseNeuron.h"
#include "../../../Libraries/Nmsdk-PulseLib/Core/NPulseChannelCommon.h"
#include "../../../Libraries/Nmsdk-PulseLib/Core/NPulseSynapse.h"
#include "../../../Libraries/Nmsdk-PulseLib/Core/NPulseSynChannel.h"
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

inline bool checkOrder(const char *file) {
    using namespace NMSDK;
    std::ofstream out(file);
    auto model=GetModelLock(0);
    auto storage=model->GetStorage();
    out<<"neuron\tstage\tmode\tchildren\tmembranes\n";
    for(int i=0;i<model->GetNumComponents();++i) {
        auto src=model->GetComponentByIndex(i);
        auto neuron=dynamic_pointer_cast<NPulseNeuron>(src);
        if(!neuron) continue;
        auto record=[&](NPulseNeuron &n,const char *stage) {
            out<<src->GetName()<<'\t'<<stage<<'\t'<<n.StructureBuildMode.GetData()<<'\t';
            for(int j=0;j<n.GetNumComponents();++j)
                out<<(j?" ":"")<<n.GetComponentByIndex(j)->GetName();
            out<<'\t';
            for(size_t j=0;j<n.GetNumMembranes();++j) {
                auto p=n.GetMembrane(j);
                out<<(j?" ":"")<<(p?p->GetName():"?");
            }
            out<<'\n';
        };
        record(*neuron,"Reset");
        auto object=storage->TakeObject(src->GetClass(),static_pointer_cast<UComponent>(src));
        auto copy=dynamic_pointer_cast<NPulseNeuron>(object);
        if(!copy || !copy->Build()) return false;
        record(*copy,"CopyBuild");
        storage->ReturnObject(object);
    }
    return out.flush().good();
}

// Isolated sequential runs only. Read the selected output properties after
// each calculation. The stock matrix recorder is in manual mode throughout.
inline int trace(const char *file,int count) {
    if(const char *dest=std::getenv("NMSDK_EDUCATION_ORDER"))
        if(!checkOrder(dest)) return 52;
    std::ofstream out(file);
    if(!out) return 15;
    out<<std::setprecision(17)<<"tick\tclock";
    std::vector<UCItem> sources;
    {
        auto model=GetModelLock(0);
        for(int i=0;i<model->GetNumComponents();++i) {
            auto child=model->GetComponentByIndex(i);
            if(!child || child->GetName()!="Recorder") continue;
            auto *recorder=dynamic_cast<UConnector*>(&*child);
            if(!recorder) return 16;
            recorder->GetCItem("InputMatrixData",sources);
        }
        if(sources.empty()) return 16;
        if(std::getenv("NMSDK_EDUCATION_CABLE_STATE")) {
            const auto countSources=sources.size();
            for(size_t i=0;i<countSources;++i) {
                auto source=sources[i];
                if(source.Name!="Output" || !dynamic_cast<NMSDK::NPulseChannelCable*>(&*source.Item)) continue;
                for(const char *key:{"TimeStep","D","dx","dt","ModelMaxLength","Cm","Rm","Ri","TauM","EL","ModelMaxTime",
                                     "SumSynapticInput","SumChannelInput"}) {
                    source.Name=key;
                    sources.push_back(source);
                }
            }
        }
        for(auto &src:sources) {
            if(!src.Item || !src.Item->FindProperty(src.Name)) return 17;
            std::string name;
            src.Item->GetFullName(name);
            out<<'\t'<<name.substr(name.find('.')+1)<<'.'<<src.Name;
        }
    }
    out<<'\n';
    for(int tick=0;tick<count;++tick) {
        MEnv_Calculate(0,0);
        auto model=GetModelLock(0);
        out<<tick<<'\t'<<model->GetTime().GetDoubleTime();
        for(auto &src:sources) {
            std::string text;
            src.Item->GetPropertyValue(src.Name,text);
            for(char &c:text) if(c=='\r'||c=='\n'||c=='\t') c=' ';
            out<<'\t'<<text;
        }
        out<<'\n';
    }
    out.flush();
    return out.good()?0:18;
}

// Observe public parameters of the registered prototype without changing it.
// Construct, build and reset only a separate instance of the selected class.
inline void parameters(std::ostream &out,UContainer &item,const std::string &key,
                       const char *stage,int depth=0) {
    auto field=[&](const std::string &name,std::string value) {
        for(char &c:value) if(c=='\r'||c=='\n'||c=='\t') c=' ';
        out<<stage<<'\t'<<key<<'\t'<<typeid(item).name()<<'\t'<<name<<'\t'<<value<<'\n';
    };
    field("children",std::to_string(item.GetNumComponents()));
    field("ready",item.IsReady()?"1":"0");
    for(const auto &pair:item.GetPropertiesList()) {
        auto type=pair.second.GetPropertyType();
        bool parameter=(type & ptParameter) && (pair.second.GetPropertyGroup() & pgPublic);
        if(!parameter && pair.first!="TimeStep") continue;
        std::string text;
        item.GetPropertyValue(pair.first,text);
        field(pair.first,text);
    }
    for(int i=0;i<item.GetNumComponents();++i) {
        auto child=item.GetComponentByIndex(i);
        if(child && depth<32)
            parameters(out,*child,key+"."+child->GetName(),stage,depth+1);
    }
}

// Compare with new objects of the exact implementation types. These are
// independent controls, not callbacks in UploadClass or a reset of a prototype.
inline bool defaults(std::ostream &out,UContainer &sample,const std::string &key,int depth=0) {
    std::unique_ptr<UContainer> fresh(sample.New());
    if(!fresh || typeid(*fresh)!=typeid(sample) || depth>32) return false;
    parameters(out,*fresh,key,"constructor",32);
    fresh->SetName(sample.GetName());
    if(!fresh->Default()) return false;
    parameters(out,*fresh,key,"Default",32);
    for(int i=0;i<sample.GetNumComponents();++i) {
        auto child=sample.GetComponentByIndex(i);
        if(!child || !defaults(out,*child,key+"."+child->GetName(),depth+1)) return false;
    }
    return out.good();
}

inline int lifecycle(std::ostream &out,const std::string &dir,const std::string &key) {
    auto record=[&](const std::string &stage) {
        auto model=GetModelLock(0);
        for(int i=0;i<model->GetNumComponents();++i) {
            auto child=model->GetComponentByIndex(i);
            if(!child || child->GetName()!="Cell") continue;
            parameters(out,*child,key,stage.c_str());
            out<<stage<<"\tModel\tclock\ttime_s\t"<<model->GetTime().GetDoubleTime()<<'\n';
            out.flush();
            return out.good();
        }
        return false;
    };
    if(!record("opened")) return 30;
    auto read=[&](const char *name) {
        std::ifstream input(dir+"/"+name,std::ios::binary);
        std::ostringstream data;
        data<<input.rdbuf();
        return data.str();
    };
    std::string xml=read("Model_00.xml"),params=read("Parameters_00.xml");
    for(int i=0;i<=3;++i) {
        const std::string prefix=i?"cycle"+std::to_string(i)+"_":"";
        if(xml.empty() || MModel_LoadComponent(0,"",xml.c_str())!=RDK_SUCCESS ||
           !record(prefix+"ModelXML")) return 31;
        if(params.empty() || MModel_LoadComponentParameters(0,"",params.c_str())!=RDK_SUCCESS ||
           !record(prefix+"Parameters")) return 32;
        if(!GetModelLock(0)->Build() || !record(prefix+"Build")) return 33;
        if(MEnv_Reset(0,nullptr)!=RDK_SUCCESS || !record(prefix+"Reset")) return 34;
        if(MEnv_Calculate(0,nullptr)!=RDK_SUCCESS || !record(prefix+"FirstStep")) return 35;
        if(i==3) break;
        const char *saved=MModel_SaveComponent(0,"",ptPubParameter);
        if(!saved) return 36;
        xml=saved;
        Engine_FreeBufString(saved);
        if(xml.empty()) return 36;
        saved=MModel_SaveComponentParameters(0,"",ptPubParameter);
        if(!saved) return 37;
        params=saved;
        Engine_FreeBufString(saved);
        if(params.empty()) return 37;
        std::ofstream m(dir+"/"+prefix+"saved.xml",std::ios::binary);
        std::ofstream p(dir+"/"+prefix+"parameters.xml",std::ios::binary);
        if(!(m<<xml).flush() || !(p<<params).flush()) return 38;
    }
    return 0;
}

// Read event counts independently of the pulse level. A real time zero
// must be distinguishable from an empty matrix during initialization.
inline int eventHistory(std::ostream &out) {
    using namespace NMSDK;
    std::ofstream details;
    if(const char *file=std::getenv("NMSDK_EDUCATION_ZONE")) {
        details.open(file);
        if(!details) return 45;
        details<<"stage\tkey\tvalue\n";
    }
    auto collect=[&](const std::string &stage) {
        auto model=GetModelLock(0);
        auto series=[&](auto &src) {
            const auto &events=src.OutputPulseTimes.GetData();
            out<<stage<<'\t'<<src.GetName()<<'\t'<<model->GetTime().GetDoubleTime()<<'\t'
               <<src.Output(0,0)<<'\t'<<events.GetCols();
            for(int j=0;j<events.GetCols();++j) out<<' '<<events(0,j);
            out<<'\n';
        };
        int n=0;
        for(int i=0;i<model->GetNumComponents();++i) {
            auto child=model->GetComponentByIndex(i);
            if(auto *multi=dynamic_cast<NPulseGeneratorMulti*>(&*child)) {
                if(multi->Delays.GetCols()!=2) return false;
                series(*multi);
            }
            else if(auto *single=dynamic_cast<NPulseGenerator*>(&*child)) series(*single);
            else if(auto *zone=dynamic_cast<NPulseLTZoneCommon*>(&*child)) {
                series(*zone);
                if(details.is_open() && zone->GetName()=="Relay") {
                    for(auto name:{"TimeStep","Threshold","PulseLength","PulseFlag","PulseCounter",
                                   "PrePotential","OutputPotential","AvgInterval"}) {
                        std::string text;
                        zone->GetPropertyValue(name,text);
                        details<<stage<<'\t'<<name<<'\t'<<text<<'\n';
                    }
                }
            }
            else return false;
            ++n;
        }
        out.flush();
        return out.good() && n==5;
    };
    if(!collect("opened")) return 41;
    for(int rep=0;rep<2;++rep) {
        auto p=std::to_string(rep)+"_";
        if(MEnv_Reset(0,nullptr)!=RDK_SUCCESS || !collect(p+"reset")) return 42;
        for(int i=0;i<45;++i) {
            if(MEnv_Calculate(0,nullptr)!=RDK_SUCCESS || !collect(p+std::to_string(i))) return 43;
        }
    }
    {
        auto model=GetModelLock(0);
        for(int i=0;i<model->GetNumComponents();++i) {
            auto child=model->GetComponentByIndex(i);
            if(auto *multi=dynamic_cast<NPulseGeneratorMulti*>(&*child)) multi->Frequency=0;
            if(auto *single=dynamic_cast<NPulseGenerator*>(&*child)) single->Frequency=0;
        }
    }
    if(MEnv_Calculate(0,nullptr)!=RDK_SUCCESS || !collect("disabled")) return 44;
    if(const char *file=std::getenv("NMSDK_EDUCATION_RESIZE")) {
        std::ofstream sizes(file);
        sizes<<"operation\tcount\tdelays\tready_after_change\tevents_at_zero\n";
        for(int count:{3,1,2}) {
            {
                auto model=GetModelLock(0);
                auto multi=dynamic_pointer_cast<NPulseGeneratorMulti>(model->GetComponent("Multi"));
                if(!multi) return 46;
                multi->Frequency=100.;
                if(count==1) multi->PulseCount=count;
                else {
                    MDMatrix<double> delays;
                    delays.Assign(1,count,0.);
                    multi->Delays=delays;
                }
                sizes<<(count==1?"PulseCount":"Delays")<<'\t'<<multi->PulseCount.GetData()
                     <<'\t'<<multi->Delays.GetCols()<<'\t'<<multi->IsReady()<<'\t';
                if(multi->IsReady() || multi->PulseCount.GetData()!=count ||
                   multi->Delays.GetCols()!=count || !multi->Build()) return 47;
            }
            if(MEnv_Reset(0,nullptr)!=RDK_SUCCESS || MEnv_Calculate(0,nullptr)!=RDK_SUCCESS) return 48;
            auto model=GetModelLock(0);
            auto multi=dynamic_pointer_cast<NPulseGeneratorMulti>(model->GetComponent("Multi"));
            if(!multi || multi->OutputPulseTimes.GetCols()!=count) return 49;
            sizes<<multi->OutputPulseTimes.GetCols()<<'\n';
            for(int i=0;i<count;++i) if(multi->OutputPulseTimes(0,i)!=0.) return 50;
        }
        if(!sizes.flush()) return 51;
    }
    return 0;
}

inline int cableOrder(std::ostream &out) {
    class Sample : public NMSDK::NPulseChannelCable {
    public:
        using NPulseChannelCable::ABuild;
        using NPulseChannelCable::TauM;
    };
    out<<"mode\torder\tD_m\tresistance\ttau_s\tdt_s\tmatch\n";
    for(bool mode:{false,true}) {
        std::string order="0123";
        do {
            Sample x;
            if(!x.Default()) return 81;
            x.TimeStep=2000;
            x.CalcMode=!mode;
            if(!x.ABuild()) return 82;
            constexpr double diameter=2.e-5,rm=1.e7,cm=2.5e-10;
            const double resistance=rm/(std::acos(-1.)*diameter);
            for(char code:order) {
                switch(code) {
                    case '0': x.CalcMode=mode; break;
                    case '1': if(mode) x.D=diameter; else x.CableMembraneResistance=resistance; break;
                    case '2': x.Rm=rm; break;
                    case '3': x.Cm=cm; break;
                }
            }
            const bool built=x.ABuild();
            auto close=[](double a,double b) { return std::abs(a-b)<=1.e-13*std::abs(b); };
            bool match=built && close(x.D.GetData(),diameter) && close(x.CableMembraneResistance.GetData(),resistance) &&
                       close(x.TauM.GetData(),resistance*cm);
            out<<mode<<'\t'<<order<<'\t'<<x.D.GetData()<<'\t'<<x.CableMembraneResistance.GetData()
               <<'\t'<<x.TauM.GetData()<<'\t'<<x.dt.GetData()<<'\t'<<match<<'\n';
        } while(std::next_permutation(order.begin(),order.end()));
    }
    return out.good()?0:84;
}

// Check the actual accumulation component before and after a valid tick.
inline int pacParameters(std::ostream &out) {
    class Sample : public NMSDK::NPac {
    public:
        using NPac::ABuild;
        using NPac::ACalculate;
        using NPac::AReset;
        using NPac::PreOutput;
    };
    out<<"case\tbuild\tstep\tstate_unchanged\toutput_unchanged\tvalid\n";
    for(const std::string name:{"normal","decay","opposite","rise_zero","fall_zero","negative","zero_amp",
                               "no_row","no_column","unused_tc","nan","infinite","late_update"}) {
        Sample obj;
        if(!obj.Default()) return 71;
        obj.TimeStep=1000;
        obj.Inputs->resize(2);
        obj.Inputs[0].Assign(1,1,1.);
        obj.Inputs[1].Assign(1,1,0.);
        if(!obj.ABuild() || !obj.AReset() || !obj.ACalculate()) return 72;
        const double initial=obj.Output(0,0);
        const auto state=obj.PreOutput.GetData();
        if(std::abs(initial-.6)>1.e-12) {
            out<<"initial="<<initial<<" rate="<<obj.TimeStep.GetData()<<" gain="<<obj.Gain[0][0]
               <<" input="<<obj.Inputs[0](0,0)<<" state="<<state[0][0]<<" rise="<<obj.SecretionTC[0][0]<<'\n';
            return 73;
        }
        if(name=="rise_zero" || name=="unused_tc") obj.SecretionTC[1][0]=0.;
        if(name=="fall_zero" || name=="unused_tc") obj.DissociationTC[1][0]=0.;
        if(name=="unused_tc") obj.TCMode=0;
        if(name=="decay") obj.Inputs[0](0,0)=0.;
        if(name=="opposite") {
            obj.Mode=1;
            obj.Inputs[1](0,0)=1.;
            obj.Gain[1][0]=-30.;
        }
        if(name=="negative") obj.DissociationTC[1][0]=-.01;
        if(name=="zero_amp") obj.PulseAmplitude[1][0]=0.;
        if(name=="no_row") obj.Gain->resize(1);
        if(name=="no_column") obj.SecretionTC[1].clear();
        if(name=="infinite") obj.Gain[1][0]=std::numeric_limits<double>::infinity();
        if(name=="nan") obj.PulseAmplitude[1][0]=std::numeric_limits<double>::quiet_NaN();
        bool build=obj.ABuild();
        if(name=="late_update") obj.DissociationTC[1][0]=0.;
        bool step=obj.ACalculate();
        bool same=(state==obj.PreOutput.GetData());
        bool unchanged=(initial==obj.Output(0,0));
        bool allowed=name=="normal" || name=="unused_tc" || name=="decay" || name=="opposite";
        const double expected=name=="normal"?1.188:name=="decay"?.5988:name=="opposite"?0.:30.;
        bool ok=build==(allowed || name=="late_update") && step==allowed && (allowed ?
            std::abs(obj.Output(0,0)-expected)<1.e-12 : same && unchanged);
        out<<name<<'\t'<<build<<'\t'<<step<<'\t'<<same<<'\t'<<unchanged<<'\t'<<ok<<'\n';
        if(!ok) return 74;
    }
    return out.good()?0:75;
}

// Exercise real model reset boundaries with the same graph and no XML reload.
inline int resetOutputs(std::ostream &out,int hz) {
    auto record=[&](int run,int tick) {
        auto model=GetModelLock(0);
        auto capture=[&](UContainer &node,const std::string &name) {
            for(const auto key:{"Amplitude","PreOutput","Output","OutputPotential","SumChannelInput"}) {
                if(!node.FindProperty(key)) continue;
                std::string data;
                node.GetPropertyValue(key,data);
                for(auto &c:data) if(c=='\r' || c=='\n' || c=='\t') c=' ';
                out<<run<<'\t'<<tick<<'\t'<<name<<'\t'<<key<<'\t'<<data<<'\n';
            }
        };
        for(auto name:{"Sequential","Midpoint"}) {
            auto neuron=model->GetComponent(name);
            if(!neuron) return false;
            const auto prefix=std::string(name)+".";
            for(auto source:{"NegGenerator","PosGenerator","LTZone"}) {
                auto src=neuron->GetComponent(source);
                if(!src) return false;
                capture(*src,prefix+source);
            }
            auto dendrite=neuron->GetComponent("Dendrite1_1");
            if(!dendrite) return false;
            for(auto part:{"ExcSynapse1","InhSynapse1","ExcChannel","InhChannel"}) {
                auto obj=dendrite->GetComponent(part);
                if(!obj) return false;
                capture(*obj,prefix+"Dendrite1_1."+part);
            }
        }
        return out.good();
    };
    out<<"run\ttick\tcomponent\tkey\tvalue\n";
    for(int repeat=0;repeat<3;++repeat) {
        if(MEnv_Reset(0,nullptr)!=RDK_SUCCESS || !record(repeat,0)) return 60;
        for(int tick=1;tick<=hz/200;++tick) {
            if(MEnv_Calculate(0,nullptr)!=RDK_SUCCESS || !record(repeat,tick)) return 61;
        }
    }
    return 0;
}

#include "synapse_timing.inc"
#include "channel_timing.inc"

inline int probe(const char *file,int hz) {
    if(hz<1 || hz>32000) return 11;
    std::ofstream out(file);
    if(!out) return 12;
    out<<std::setprecision(17);
    if(std::getenv("NMSDK_EDUCATION_CABLE")) return cableOrder(out);
    if(std::getenv("NMSDK_EDUCATION_PAC")) return pacParameters(out);
    if(auto mode=std::getenv("NMSDK_EDUCATION_SYNCHANNEL")) return channelTiming(out,mode);
    if(auto mode=std::getenv("NMSDK_EDUCATION_TIMING")) return synapseTiming(out,mode);
    if(std::getenv("NMSDK_EDUCATION_REST")) return resetOutputs(out,hz);
    if(std::getenv("NMSDK_EDUCATION_EVENTS")) {
        out<<"stage\tcomponent\tclock_s\tlevel\tcount_and_times_s\n";
        return eventHistory(out);
    }
    out<<"stage\tcomponent\tclass\tproperty\tvalue\n";
    if(const char *dir=std::getenv("NMSDK_EDUCATION_LIFECYCLE")) {
        const char *key=std::getenv("NMSDK_EDUCATION_CLASS");
        return key?lifecycle(out,dir,key):29;
    }
    {
        auto model=GetModelLock(0);
        auto storage=model->GetStorage();
        if(const char *selected=std::getenv("NMSDK_EDUCATION_CLASS")) {
            std::vector<std::string> names;
            storage->GetClassNameList(names);
            if(std::string(selected)=="list") {
                for(const auto &name:names) out<<"registered\t"<<name<<"\t\t\t\n";
                return 0;
            }
            if(!storage->CheckClass(selected)) return 19;
            auto factory=dynamic_pointer_cast<UVirtualMethodFactory>(storage->GetComponentFactory(selected));
            if(factory) {
                auto source=factory->GetComponent();
                if(source && std::getenv("NMSDK_EDUCATION_DEFAULTS") && !defaults(out,*source,selected)) return 25;
                if(source) parameters(out,*source,selected,"prototype");
            }
            auto object=storage->TakeObject(selected);
            auto container=dynamic_pointer_cast<UContainer>(object);
            if(!container) { if(object) storage->ReturnObject(object); return 20; }
            parameters(out,*container,selected,"TakeObject");
            if(std::getenv("NMSDK_EDUCATION_LENGTH3")) {
                std::string count;
                container->GetPropertyValue("NumSomaMembraneParts",count);
                if(count!="1" && count!="4") return 23;
                container->SetPropertyValue("NumDendriteMembranePartsVec",count=="1"?"3":"3 3 3 3");
            }
            bool built=container->Build();
            parameters(out,*container,selected,"Build");
            bool reset=built && container->Reset();
            if(built) parameters(out,*container,selected,"Reset");
            if(const char *dest=std::getenv("NMSDK_EDUCATION_EXPORT")) {
                auto cell=dynamic_pointer_cast<UNet>(object);
                USerStorageXML xml;
                if(!reset || !cell || !xml.Create("Save") ||
                   !cell->SaveComponent(&xml,true,ptPubParameter) || !xml.SaveToFile(dest)) return 24;
            }
            storage->ReturnObject(object);
            out.flush();
            return !out.good()?13:!built?21:!reset?22:0;
        }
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

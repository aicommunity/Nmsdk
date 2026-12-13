// Data adapter for the unedited calculation bodies from PulseLib 8a8a5208.
// Deliberately limited to the four cells of NeuronTimeConstnantsTest.
#include <cassert>
#include <fstream>
#include <iomanip>
#include <iostream>
#include <list>
#include <string>
#include <ctime>
#include <cstdlib>
#include <memory>
#include <vector>
#include <algorithm>
using namespace std;
using real=double;
template<class T> struct P {
    T v{};
    operator T() const {return v;}
    T operator()() const {return v;}
    T* operator->(){return &v;}
    P& operator=(T x){v=x;return *this;}
};
struct Data {
    vector<double> Double{0.};
    int GetSize()const{return int(Double.size());}
};
struct Node;
struct Link {Node* Item;};
struct Node {
    virtual ~Node()=default;
    int NumInputs=0;
    vector<Node*> inputs;
    Data POutputData[4];
    shared_ptr<Node> Owner,MainOwner;
    double TimeStep=2000;
    int tick=0;
    double GetDoubleTime()const{return tick/TimeStep;}
    int GetNumAConnectors(int)const{return 0;}
    void connect(Node* p){inputs.push_back(p);++NumInputs;}
    Link GetCItem(int n){return {inputs.at(n)};}
    size_t GetInputDataSize(int n){return inputs.at(n)?1:0;}
    Data* GetInputData(int n){return inputs.at(n)->POutputData;}
    void SetOutputDataSize(int n,size_t count,bool){POutputData[n].Double.resize(count);}
    void FillOutputData(){for(auto &d:POutputData)fill(d.Double.begin(),d.Double.end(),0.);}
    void FillOutputData(int n){auto &d=POutputData[n];fill(d.Double.begin(),d.Double.end(),0.);}
    double& out(){return POutputData[0].Double[0];}
};
namespace RDK {using UTime=int;}
struct NSource:Node {
    bool AReset(){FillOutputData();return true;}
    bool ACalculate(){return true;}
};
struct NPulseGenerator:NSource {
    using NSource::FillOutputData;
    void FillOutputData(int n,const double* value){POutputData[n].Double[0]=*value;}
    P<RDK::UTime> PulseCounter;
    P<double> Frequency{1},RandomFrequency,FrequencyDeviation{0},Amplitude{1},PulseLength{.001};
    P<list<double>> AvgFrequencyCounter;
    double AvgInterval=5;
    bool AReset()
#include "NPulseGenerator_AReset.inc"
    bool ACalculate()
#include "NPulseGenerator_ACalculate.inc"
};
struct NPulseNeuron:Node {P<double> NumActivePosInputs,NumActiveNegInputs,NumActiveOutputs;};
struct NReceptor:Node {};
struct NConstGenerator:Node {};
struct NPulseMembrane:Node {
    P<double> Feedback,FeedbackGain{2};
    bool AReset()
#include "NPulseMembrane_AReset.inc"
    bool ACalculate()
#include "NPulseMembrane_ACalculate.inc"
};
struct NPulseChannel:Node {
    bool ABuild(){return true;}
    bool AReset()
#include "NPulseChannel_AReset.inc"
};
struct NPulseSynChannel:NPulseChannel {
    P<vector<double>> PreOutput;
    P<double> Type,Capacity,Resistance{1e7},FBResistance{1e8},InhibitionCoeff{0},PulseAmplitude{1};
    P<double> SecretionTC{.001},DissociationTC{.01};
    double OutputConstData=0,VSecretionTC=0,VDissociationTC=0;
    bool SetSynapseResistance(real value)
#include "NPulseSynChannel_SetSynapseResistance.inc"
    bool ABuild()
#include "NPulseSynChannel_ABuild.inc"
    bool AReset()
#include "NPulseSynChannel_AReset.inc"
    bool ACalculate()
#include "NPulseSynChannel_ACalculate.inc"
};
struct NPulseLTZone:Node {
    P<double> NeuralPotential,PrePotential,PulseCounter,Threshold{1e-5},TimeConstant{.005},PulseAmplitude{1};
    P<list<double>> AvgFrequencyCounter;
    double AvgInterval=1;
    bool PulseFlag=false;
    bool AReset()
#include "NPulseLTZone_AReset.inc"
    bool ACalculate()
#include "NPulseLTZone_ACalculate.inc"
};
struct Section {
    shared_ptr<NPulseMembrane> m=make_shared<NPulseMembrane>();
    NPulseSynChannel ch[2];
    void init(double c,bool signedStart){
        m->AReset();
        for(int i=0;i<2;++i){
            auto& x=ch[i];x.Owner=m;x.Type=i?1:-1;x.Capacity=c;
            if(!x.SetSynapseResistance(1e8)||!x.ABuild()||!x.AReset())abort();
            assert(x.out()==0);
            if(signedStart)x.out()=x.Type.v;
        }
    }
    void step(bool early=false){
        if(early)m->ACalculate();
        for(auto& x:ch)x.ACalculate();
        if(!early)m->ACalculate();
    }
};
int main(int argc,char** argv){
    if(argc==2 && string(argv[1])=="generator"){
        NPulseGenerator g;
        g.AReset();
        for(;g.tick<4000;++g.tick){g.ACalculate();cout<<g.out()<<'\n';}
        return 0;
    }
    const bool n03=argc>=2 && string(argv[1])=="n03";
    if(argc!=6 && !(n03 && argc==7))return 2;
    if(n03){
        // Diagnostic controls only. Bit 0 delivers the current dendrite,
        // bit 1 delivers the current feedback to the LT channels.
        const int order=argc==7?stoi(argv[6]):0;
        if(order<0 || order>3)return 3;
        int hz=stoi(argv[2]);
        if(hz<4000||hz>2048000||hz%1000)return 3;
        NPulseLTZone zone;
        Section lt,body;
        Node pulse;
        NConstGenerator minus,plus;
        minus.out()=-1;plus.out()=1;
        zone.TimeStep=hz;
        for(auto* section:{&lt,&body})
            for(auto& c:section->ch)c.TimeStep=hz;
        zone.AReset();lt.init(1e-7,false);lt.m->FeedbackGain=stod(argv[4]);
        lt.m->connect(&zone);
        body.init(stod(argv[3]),false);
        for(int i=0;i<2;++i){
            zone.connect(&lt.ch[i]);
            lt.ch[i].connect(&body.ch[i]);
        }
        body.ch[0].connect(&minus);body.ch[1].connect(&plus);
        body.ch[0].connect(&pulse);
        ofstream f(argv[5],ios::binary);
        for(int k=0;k<10*hz;++k){
            pulse.out()=k>=5*hz && k<7*hz && (k-5*hz)%(3*hz/10)<hz/1000;
            zone.ACalculate();
            if(order&1)body.step();
            lt.step((order&2)!=0);
            if(!(order&1))body.step();
            double row[]={zone.out(),zone.PrePotential.v,body.ch[0].out()+body.ch[1].out()};
            f.write(reinterpret_cast<const char*>(row),sizeof(row));
            ++zone.tick;
        }
        f.close();
        return f?0:5;
    }
    int count=stoi(argv[1]),port=stoi(argv[4]);
    double cap=stod(argv[2]);
    bool signedStart=stoi(argv[3])!=0,early=stoi(argv[5])!=0;
    if((count!=1&&count!=3)||(port!=1&&port!=2))return 3;
    Section lt,body[3]; NPulseLTZone zone; NConstGenerator minus,plus; Node pulse;
    minus.out()=-1;plus.out()=1;
    zone.AReset();lt.init(1e-7,signedStart);lt.m->connect(&zone);
    for(auto& c:lt.ch)zone.connect(&c);
    for(int j=0;j<count;++j){
        body[j].init(cap,signedStart);
        body[j].ch[0].connect(&minus);body[j].ch[1].connect(&plus);
        for(int i=0;i<2;++i)lt.ch[i].connect(&body[j].ch[i]);
    }
    if(port==2)body[0].ch[0].connect(nullptr);
    body[0].ch[0].connect(&pulse);
    cout<<setprecision(17);
    while(cin>>pulse.out()){
        zone.ACalculate();lt.step(early);
        for(int j=0;j<count;++j)body[j].step();
        auto& first=body[0].ch[0];
        cout<<zone.tick<<'\t'<<pulse.out()<<'\t'<<first.PreOutput.v.at(0)<<'\t'<<first.out()
            <<'\t'<<lt.ch[0].out()<<'\t'<<lt.ch[1].out()<<'\t'<<zone.NeuralPotential.v
            <<'\t'<<zone.PrePotential.v<<'\t'<<zone.out()<<'\t'<<zone.POutputData[1].Double[0]
            <<'\t'<<lt.m->Feedback.v<<'\n';
        ++zone.tick;
    }
    return zone.tick==4000?0:4;
}

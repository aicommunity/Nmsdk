"""Replay actual input selection and historical parent defaults on controlled children."""
from history import Path,lab,git,write,sp
import hashlib

stub=r'''
#include <iostream>
#include <string>
#include <vector>
#include <cassert>
using namespace std;
template<class T> using UEPtr=T*;
auto sntoa(int i){return to_string(i);}
struct UContainer {virtual ~UContainer()=default;};
struct NPulseChannel:UContainer {double Capacity,Resistance,RestingResistance;};
struct NPulseSynapse:UContainer {double TypicalPulseDuration=.001,DissociationTC,SecretionTC,Resistance;};
struct NPulseMembraneCommon:UContainer {string name;string GetName(){return name;}};
struct NPulseMembrane:NPulseMembraneCommon {
 int NumExcitatorySynapses=1,NumInhibitorySynapses=1;
 NPulseSynapse e,i;
 UContainer* GetComponent(string n,bool){
  if(n=="ExcSynapse1")return &e;
  if(n=="InhSynapse1")return &i;
  return nullptr;
 }
};
struct Value {double x=0; double GetData(){return x;}};
struct Level {
 bool IsConnected(){return true;}
 Level* operator->(){return this;}
 int GetCols(){return 1;}
 Level& operator*(){return *this;}
 double x;
 double operator()(int,int){return x;}
};
struct NPulseNeuron {
 Value UseElementDefaults,MembraneCapacity,SynapseDissociationTC,SynapseSecretionTC,SynapseTypicalPulseDuration,
 ExcMembraneResistance,InhMembraneResistance,ExcSynapseResistance,InhSynapseResistance;
 vector<NPulseMembraneCommon*> Membranes;
 void ApplyElementDefaults();
};
'''
body=r'''
int main(){
 for(int enabled:{0,1})for(double parent:{0.,.0004,.0015,.002})for(int TimeStep:{1000,2000,4000,8000})
 for(bool UsePulseSignal:{false,true}){
  NPulseMembrane m,lt;
  m.i.TypicalPulseDuration=lt.i.TypicalPulseDuration=.002;
  lt.name="LTMembrane";
  NPulseNeuron n;
  n.UseElementDefaults.x=enabled;
  n.Membranes={nullptr,&m,&lt};
  n.SynapseTypicalPulseDuration.x=parent;
  n.ApplyElementDefaults();
  assert(lt.e.TypicalPulseDuration==.001 && lt.i.TypicalPulseDuration==.002);
  for(auto syn:{&m.e,&m.i,&lt.e,&lt.i}){
   double TypicalPulseDuration=syn->TypicalPulseDuration,PulseAmplitude=1;
   int PulseCounter=0,width=0;
   for(int t=0;t<32;t++){
    bool InputPulseSignal=t==0;
    Level Input; Input.x=t<TimeStep/1000;
    INPUT_BLOCK
    if(input){assert(t==width);width++;}
   }
   cout<<enabled<<" "<<parent<<" "<<TimeStep<<" "<<UsePulseSignal<<" "
       <<(syn==&m.e?"exc":syn==&m.i?"inh":syn==&lt.e?"lt_exc":"lt_inh")
       <<" "<<TypicalPulseDuration<<" "<<width<<"\n";
  }
 }
}
'''
def run():
    rows=[]
    for label,sha in zip('base parallel current selected'.split(),
                         ['0d5f11094','5834f28125','50e3814','cdbd9a2322']):
        repo=lab/'Nmsdk-PulseLib.git' if label=='parallel' else 'Libraries/Nmsdk-PulseLib'
        def read(name):return git(repo,'show',sha+':Core/NPulse'+name+'.cpp')
        n,s=read('Neuron'),read('Synapse')
        key='void NPulseNeuron::ApplyElementDefaults(void)'
        if key in n:
            start=n.index(key)
            method=n[start:n.index('\n}',start)+2]
        else:
            assert 'SynapseTypicalPulseDuration' not in n
            method=key+'{}'
        start=s.index('double input=0;',s.index('bool NPulseSynapse::ACalculate2'))
        block=s[start:s.index('if(is_spike && MainOwner',start)]
        source=(stub+method+body.replace('INPUT_BLOCK',block)).encode()
        folder=lab/'duration-history'/label
        folder.mkdir(parents=True,exist_ok=True)
        (folder/'test.cpp').write_bytes(source)
        sp.run(['cl','/nologo','/EHsc','/utf-8','/std:c++17','test.cpp'],cwd=folder,check=True)
        def replay():return sp.check_output([folder/'test.exe'],timeout=10)
        data=replay()
        assert replay()==data and len(data.splitlines())==256
        for line in data.decode().splitlines():
            enabled,p,hz,event,child,duration,width=line.split()
            default=.002 if child.endswith('inh') else .001
            expected=float(p) if label=='parallel' and int(enabled) and float(p) and not child.startswith('lt') else default
            assert float(duration)==expected
            assert int(width)==(int(expected*int(hz)) if int(event) else int(hz)//1000)
            rows.append([label,sha,enabled,p,hz,event,child,duration,width,int(hz)//1000,
                         int(width)==int(hz)//1000,float(duration)==default,hashlib.sha256(source).hexdigest()])
    write('Duration-History','version revision enabled parent hz event child applied samples target matches_rect pass harness_sha256',rows)

if __name__=='__main__':run()

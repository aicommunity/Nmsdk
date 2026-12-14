"""Replay PulseLib ABuild/AReset with observable child identity and Init calls."""
from history import Path,lab,git,write,sp
import hashlib

stub=r'''
#include <iostream>
#include <map>
#include <vector>
#include <memory>
#include <string>
#include <cassert>
using namespace std;
template<class T>using UEPtr=shared_ptr<T>;
template<class T,int N>struct MVector {MVector(double,double,double){}};
#define LogMessageEx(...) ((void)0)
#define membraneChannelCoord(...) 0
#define membraneSynapseCoord(...) 0
#define membraneInhRowY0(...) 0
string sntoa(int i){return to_string(i);}
struct Child{
 string name;
 bool active=true,init=false;
 int calls=0,Type=0;
 double setting=0;
 string GetCompClassName(){return "component";}
 string GetName(){return name;}
 template<class T>void SetCoord(T){}
 void RebuildInternalLinks(){}
 void SetActivity(bool b){active=b;}
 bool GetActivity(){return active;}
 bool IsInit(){return init;}
 void Init(){++calls;init=true;}
};
using UContainer=Child;
using NPulseSynapseCommon=Child;
using NPulseChannelCommon=Child;
struct NPulseMembraneCommon:Child{
 bool ABuild(){return true;}
 bool AReset(){return true;}
};
struct NPulseMembrane:NPulseMembraneCommon{
 bool Storage=true;
 string type="component";
 struct ClassName{
  string value="component";
  string* operator->(){return &value;}
  const string& GetData(){return value;}
 } ExcChannelClassName,InhChannelClassName,SynapseClassName;
 const string& GetEffectiveExcSynapseClassName(){return type;}
 const string& GetEffectiveInhSynapseClassName(){return type;}
 vector<int> ExcitatorySynapses,InhibitorySynapses;
 int NumExcitatorySynapses=1,NumInhibitorySynapses=1;
 map<string,shared_ptr<Child>> children;
 template<class T=Child>auto GetComponentL(string n,bool){
  return children.count(n)?children.at(n):shared_ptr<Child>();
 }
 auto GetComponent(string n,bool b){return GetComponentL(n,b);}
 template<class T,class C>auto AddMissingComponent(string n,C){
  auto& c=children[n];
  if(!c){c=make_shared<Child>();c->name=n;}
  return c;
 }
 void DelComponent(shared_ptr<Child> c,bool){children.erase(c->name);}
 int GetNumComponents(){return int(children.size());}
 auto GetComponentByIndex(int i){return next(children.begin(),i)->second;}
 bool CreateLink(string,string,string,string){return true;}
 bool ABuild();bool AReset();
};
'''
tail=r'''
int main(){
 for(string side:{"Exc","Inh"})for(string target:{"Synapse1","Channel"})
 for(string op:{"grow","reuse","reset","shrink_grow"})
 for(int state=0;state<3;state++)for(int owner=0;owner<4;owner++){
  if(target=="Channel" && op=="shrink_grow")continue;
  if((op=="grow"||op=="shrink_grow") && state!=0)continue;
  NPulseMembrane m;
  m.active=owner&1;m.init=owner&2;
  string name=side+target;
  for(string s:{"Exc","Inh"})for(string kind:{"Synapse1","Channel"}){
   auto p=m.AddMissingComponent<Child>(s+kind,&m.type);
   p->init=true;p->setting=7.25;
  }
  auto before=m.children;
  auto old=before.at(name);
  if(op=="grow")m.children.erase(name);
  else if(op=="shrink_grow"){
   auto& count=side=="Exc"?m.NumExcitatorySynapses:m.NumInhibitorySynapses;
   m.ExcitatorySynapses.resize(1);m.InhibitorySynapses.resize(1);
   count=0;assert(m.ABuild());assert(!m.children.count(name));
   count=1;
  }else{
   old->active=state!=1;old->init=state==2;
  }
  for(int i=0;i<2;i++){
   if(op=="reset")assert(m.AReset());
   else assert(m.ABuild());
  }
  assert(m.children.size()==4);
  for(auto [key,p]:before)if(key!=name){
   assert(m.children.at(key)==p && p->setting==7.25 && p->calls==0 && p->active && p->init);
  }
  auto child=m.children.at(name);
  bool reused=op=="reuse"||op=="reset";
  assert((child==old)==reused && child->setting==(reused?7.25:0));
  bool want=owner==3 && state==0;
  bool ok=child->active==(state!=1) && child->calls==int(want) && child->init==(state==2||want);
  cout<<side<<" "<<target<<" "<<op<<" "<<state<<" "<<owner<<" "<<child->active<<" "<<child->init<<" "<<child->calls<<" "<<ok<<"\n";
 }
}
'''
def run():
    rows=[]
    for label,sha in zip('base parallel current selected previous native'.split(),
                         ['0d5f11094','746ea9ffe5','50e3814','cdbd9a2322','e2757148a6^','e2757148a6']):
        repo=lab/'Nmsdk-PulseLib.git' if label in ('parallel','previous','native') else 'Libraries/Nmsdk-PulseLib'
        text=git(repo,'show',sha+':Core/NPulseMembrane.cpp')
        a=text.index('static void initMembraneChildren' if label=='selected' else 'bool NPulseMembrane::ABuild(void)')
        b=text.index('\n}',text.index('bool NPulseMembrane::AReset(void)',a))+2
        src=(stub+text[a:b]+tail).encode()
        folder=lab/'membrane-children'/sha
        folder.mkdir(parents=True,exist_ok=True)
        (folder/'test.cpp').write_bytes(src)
        sp.run(['cl','/nologo','/EHsc','/utf-8','/std:c++17','test.cpp'],cwd=folder,check=True)
        def replay():return sp.check_output([folder/'test.exe'],timeout=10)
        data=replay()
        assert replay()==data and len(data.splitlines())==120
        if label=='previous':prior=(src,data)
        if label=='native':assert prior==(src,data)
        for line in data.decode().splitlines():
            side,target,op,state,owner,active,init,calls,ok=line.split()
            assert label!='selected' or ok=='1'
            rows.append([label,sha,side,target,op,state,owner,active,init,calls,ok=='1',hashlib.sha256(src).hexdigest()])
    write('Membrane-Children','version revision side target operation child_state owner_state active initialized calls pass harness_sha256',rows)

if __name__=='__main__':run()

"""Replay the three wiring call sites against ready, dirty and failed Build responses."""
from history import Path,lab,git,write,sp
import hashlib,re

stub=r'''
#include <iostream>
#include <memory>
#include <cassert>
using namespace std;
template<class T>using UEPtr=shared_ptr<T>;
#define LogMessageEx(...) ((void)0)
struct NPulseMembrane{
 bool Ready,exc,index,fail;
 int builds=0;
 struct Count{
  bool* ready;
  int n,writes=0;
  operator int(){return n;}
  void operator=(int x){n=x;++writes;*ready=false;}
 } NumExcitatorySynapses{&Ready,1};
 bool GetComponent(const char*,bool){return exc;}
 int GetNumChannels(){return index?2:0;}
 bool Build(){
  if(Ready)return true;
  ++builds;
  if(fail)return false;
  Ready=exc=index=true;
  return true;
 }
 HELPER
};
bool wire(shared_ptr<NPulseMembrane> membr,int role){
 auto ltmembr=membr;
 BLOCKS
 return true;
}
int main(){
 for(int role=0;role<3;role++)for(int state=0;state<16;state++)for(int n:{0,1,4}){
  auto p=make_shared<NPulseMembrane>();
  p->Ready=state&1;p->exc=state&2;p->index=state&4;p->fail=state&8;
  p->NumExcitatorySynapses.n=n;
  bool needs=!(p->Ready && p->exc && p->index);
  bool expected=!(needs && p->fail);
  bool result=wire(p,role);
  if(result && expected)result=wire(p,role);
  bool ok=result==expected && p->builds==int(needs) && p->NumExcitatorySynapses.writes==0
    && p->NumExcitatorySynapses.n==n && (!result || (p->Ready && p->exc && p->index));
  cout<<role<<" "<<state<<" "<<n<<" "<<p->builds<<" "<<p->NumExcitatorySynapses.writes<<" "<<result<<" "<<ok<<"\n";
 }
}
'''
def run():
    rows=[]
    for label,sha in zip('base parallel current selected previous'.split(),
                         ['0d5f11094','e2757148a6','50e3814','407c2d6b57','bf8fe51984']):
        repo=lab/'Nmsdk-PulseLib.git' if label in ('parallel','previous') else 'Libraries/Nmsdk-PulseLib'
        n=git(repo,'show',sha+':Core/NPulseNeuron.cpp')
        helper=''
        if label=='selected':
            h=git(repo,'show',sha+':Core/NPulseMembraneCommon.h')
            a=h.index('bool BuildForWiring()')
            helper=h[a:h.index('\n}',a)+2]
        starts=list(re.finditer(r'membr->SetCoord[^\n]+\n',n))
        assert len(starts)==3
        blocks=''
        for i,m in enumerate(starts):
            end=n.index('ltchannel1=' if i==0 else 'if(!membr->GetActivity()',m.end())
            blocks+='if(role=='+str(i)+'){\n'+n[m.end():end]+'\n}\n'
        src=stub.replace('HELPER',helper).replace('BLOCKS',blocks).encode()
        folder=lab/'membrane-wiring'/sha
        folder.mkdir(parents=True,exist_ok=True)
        (folder/'test.cpp').write_bytes(src)
        sp.run(['cl','/nologo','/EHsc','/utf-8','/std:c++17','test.cpp'],cwd=folder,check=True)
        def replay():return sp.check_output([folder/'test.exe'],timeout=10)
        data=replay()
        assert replay()==data and len(data.splitlines())==144
        for line in data.decode().splitlines():
            role,state,n,builds,writes,result,ok=map(int,line.split())
            assert label!='selected' or ok
            rows.append([label,sha,['lt','soma','dendrite'][role],state,n,builds,writes,result,bool(ok),hashlib.sha256(src).hexdigest()])
    write('Membrane-Wiring','version revision role state count builds writes result pass harness_sha256',rows)

if __name__=='__main__':run()

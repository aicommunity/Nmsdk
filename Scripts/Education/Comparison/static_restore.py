"""Checked replay of UNet object selection after XML class lookup."""
from history import Path,lab,git,write,sp
import hashlib
import xml.etree.ElementTree as ET

stub=r'''
#include <map>
#include <vector>
#include <memory>
#include <string>
#include <iostream>
#include <iomanip>
#include <cassert>
using namespace std;
template<class T>using UEPtr=shared_ptr<T>;
using NameT=string;
#define LogMessageEx(...) ((void)0)
struct XML{double value;void SelectUp(){}};
struct UContainer{
 string label;
 virtual ~UContainer()=default;
 string GetName(){return label;}
 map<UEPtr<UContainer>,NameT> StaticComponents;
 UEPtr<UContainer> FindStaticComponent(const NameT&,const NameT&)const;
};
struct UNet:UContainer{
 double data=-1;
 int writes=0;
 bool LoadComponent(XML* x,bool,void* =nullptr){data=x->value;++writes;return true;}
 string GetFullName(string& s){return label;}
};
struct Pool{
 int taken=0;
 UEPtr<UContainer> TakeObject(int){++taken;return make_shared<UNet>();}
 void ReturnObject(UEPtr<UNet>){}
};
struct Diagnostics{vector<string> errors;};
struct Parent:UNet{
 UEPtr<UContainer> added;
 int AddComponent(UEPtr<UContainer> x){added=x;return 0;}
 void restore(string name,string nodename,XML* serstorage,Pool* storage){
  int id=1,ForbiddenId=-1;
  Diagnostics d,*diag=&d;
  void* diagnostics=diag;
  do{
   BLOCK
  }while(false);
  assert(d.errors.empty());
 }
};
'''
tail=r'''
int main(){
 cout<<setprecision(17);
 string name,nodename;
 int reverse;
 XML x;
 while(cin>>name>>nodename>>reverse>>x.value){
  Parent p;
  Pool pool;
  auto a=make_shared<UNet>(),b=make_shared<UNet>(),c=make_shared<UNet>();
  a->label="A";b->label="B";c->label="A";
  if(reverse)p.StaticComponents[c]="Other";
  p.StaticComponents[a]="Syn";p.StaticComponents[b]="Syn";
  if(!reverse)p.StaticComponents[c]="Other";
  for(int cycle=1;cycle<=3;cycle++){
   p.added.reset();
   p.restore(name,nodename,&x,&pool);
   auto child=dynamic_pointer_cast<UNet>(p.added);
   cout<<cycle<<" "<<pool.taken<<" "<<a->data<<" "<<b->data<<" "<<c->data<<" "
       <<a->writes<<" "<<b->writes<<" "<<c->writes<<" "<<(child?child->data:-1)<<"\n";
   x.value*=.5;
  }
 }
}
'''
def run():
    # Reconcile the earlier real console XML runs with the selected loader.
    import csv
    path=Path('Docs/Audit/Neuron-Models-Comparison/Parameters/Embedded-Reload.csv')
    with path.open(encoding='utf-8-sig') as f:
        xml=list(csv.DictReader(f))
    assert len(xml)==6
    for rev,target,expected in [('7d8d551f80','29a574885d','5'),('62a2738226','f78abae3af','1')]:
        def loader(version):
            s=git('Rdk','show',version+':Core/Engine/UNet.cpp')
            a=s.index('bool UNet::LoadComponent(')
            return s[a:s.index('\n}',a)]
        assert loader(rev)==loader(target)
        subset=[r for r in xml if r['revision']==rev]
        assert [r['cycle'] for r in subset]==['1','2','3']
        for r in subset:
            assert r['component']=='NSimpleAfferentNeuron.LTZone.PGenerator'
            assert r['model_saved_s']==r['parameters_saved_s']==r['parameters_read_s']=='1'
            assert r['model_read_s']==expected
    cases=[]
    for cls,node in [('Syn','A'),('Syn','B'),('Other','A'),('Other','B'),('Syn','C'),('Third','A')]:
        for reverse in (0,1):
            for value in ('0','1','1e-9','-0.055'):
                item=ET.fromstring(f'<{node} Class="{cls}" Value="{value}"/>')
                cases.append((item.get('Class'),item.tag,reverse,item.get('Value')))
    inputs=''.join('%s %s %d %s\n'%c for c in cases).encode()
    rows=[]
    for label,sha in zip('base parallel current selected'.split(),
                         ['f0d6078d0a','272cb92390','29a574885d','f78abae3af']):
        repo=lab/'Rdk.git' if label=='parallel' else 'Rdk'
        def read(cls):return git(repo,'show',sha+':Core/Engine/'+cls+'.cpp')
        u,n=read('UContainer'),read('UNet')
        start=u.index('UEPtr<UContainer> UContainer::FindStaticComponent(')
        find=u[start:u.index('\n}',start)+2]
        start=n.index('bool UNet::LoadComponent(')
        start=n.index('auto embedded=FindStaticComponent' if label=='selected' else 'UEPtr<UNet> newcont=dynamic_pointer_cast<UNet>(storage->TakeObject(id))',start)
        end=n.index('catch(',start)
        block=n[start:n.rindex('}',start,end)]
        assert 'newcont->LoadComponent' in block
        src=(stub.replace('BLOCK',block)+find+tail).encode()
        folder=lab/'static-restore'/sha
        folder.mkdir(parents=True,exist_ok=True)
        (folder/'test.cpp').write_bytes(src)
        sp.run(['cl','/nologo','/EHsc','/utf-8','/std:c++17','test.cpp'],cwd=folder,check=True)
        def replay():return sp.check_output([folder/'test.exe'],input=inputs,timeout=10)
        output=replay()
        assert replay()==output
        for (cls,node,reverse,value,cycle),line in zip(
                [(*case,i) for case in cases for i in range(1,4)],output.splitlines(),strict=True):
            i,taken,a,b,c,wa,wb,wc,dyn=map(float,line.split())
            assert i==cycle
            matches=[(cls,node)==pair for pair in [('Syn','A'),('Syn','B'),('Other','A')]]
            expected=float(value)*.5**(cycle-1)
            ok=([a,b,c]==[expected if k else -1 for k in matches] and
                [wa,wb,wc]==[cycle if k else 0 for k in matches] and
                dyn==(-1 if any(matches) else expected) and taken==(0 if any(matches) else cycle))
            assert ok==(label=='selected' or not any(matches))
            rows.append([label,sha,cls,node,reverse,value,cycle,int(taken),a,b,c,int(wa),int(wb),int(wc),dyn,ok,hashlib.sha256(src).hexdigest()])
    write('Static-Restore','version revision cls node reverse initial cycle taken syn_a syn_b other_a writes_a writes_b writes_other dynamic pass harness_sha256',rows)

if __name__=='__main__':run()

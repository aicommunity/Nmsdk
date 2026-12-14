"""Replay actual neuron ordering methods with explicit and automatic graphs."""
from history import Path,lab,git,write,sp
import os,csv
from itertools import product

stub=r'''
#include <vector>
#include <string>
#include <iostream>
#include <algorithm>
#include <cstdlib>
#include <cassert>
#include <memory>
using namespace std;
string sntoa(int n){return to_string(n);}
struct Node{
 string name;
 virtual ~Node()=default;
 string GetName(){return name;}
};
struct NPulseMembraneCommon:Node{};
template<class T>struct Ptr{
 T* p;
 T* Get()const{return p;}
 T* operator->()const{return p;}
 operator bool()const{return p!=nullptr;}
};
template<class T>Ptr<T> dynamic_pointer_cast(Node* n){return {dynamic_cast<T*>(n)};}
struct NPulseNeuronCommon{
 vector<Node*> nodes;
 vector<NPulseMembraneCommon*> Membranes;
 int GetNumComponents(){return int(nodes.size());}
 Node* GetComponentByIndex(int i){return nodes.at(i);}
 Node* GetComponent(string name,bool){
  for(auto p:nodes)if(p->name==name)return p;
  return nullptr;
 }
 void RefreshMembraneIndex();
};
struct NPulseNeuron:NPulseNeuronCommon{
 int StructureBuildMode,NumSomaMembraneParts,NumDendriteMembraneParts;
 vector<int> NumDendriteMembranePartsVec;
 string lt;
 string* LTMembraneClassName=&lt;
 vector<Ptr<NPulseMembraneCommon>> Soma;
 Node* GetLTZone(){return GetComponent("Zone",true);}
 void SetComponentPosition(string name,int pos){
  auto p=GetComponent(name,true);
  assert(p && pos>=0 && pos<GetNumComponents());
  nodes.erase(find(nodes.begin(),nodes.end(),p));
  nodes.insert(nodes.begin()+pos,p);
 }
 void UpdateComputationOrder();
};
'''
tail=r'''
int main(){
 int mode,ns,nd,lt,order,replace;
 while(cin>>mode>>ns>>nd>>lt>>order>>replace){
  NPulseNeuron n;
  n.StructureBuildMode=mode;
  n.NumSomaMembraneParts=ns;n.NumDendriteMembraneParts=nd;
  if(lt)n.lt="LT";
  vector<unique_ptr<Node>> owned;
  auto make=[&](string name,bool membrane){
   Node* p=membrane?new NPulseMembraneCommon:new Node;
   owned.emplace_back(p);
   p->name=name;
   return p;
  };
  vector<Node*> graph;
  for(int i=1;i<=ns;++i){
   int length=(mode==2 && i%2==0)?0:nd;
   n.NumDendriteMembranePartsVec.push_back(length);
   for(int j=length;j>0;--j)graph.push_back(make("Dendrite"+to_string(i)+"_"+to_string(j),true));
  }
  vector<NPulseMembraneCommon*> soma;
  for(int i=1;i<=ns;++i){
   auto p=make("Soma"+to_string(i),true);
   graph.push_back(p);
   soma.push_back(dynamic_cast<NPulseMembraneCommon*>(p));
  }
  if(lt)graph.push_back(make("LTMembrane",true));
  graph.push_back(make("Zone",false));
  graph.push_back(make("Monitor",false));
  n.nodes=graph;
  if(order==1)reverse(n.nodes.begin(),n.nodes.end());
  if(order==2)rotate(n.nodes.begin(),n.nodes.begin()+1,n.nodes.end());
  auto expected=mode?graph:n.nodes;
  for(auto p:n.nodes)if(auto m=dynamic_cast<NPulseMembraneCommon*>(p))
   n.Membranes.push_back(replace?dynamic_cast<NPulseMembraneCommon*>(make(p->name,true)):m);
  for(auto p:soma)if(mode || replace)
   n.Soma.push_back({mode?p:dynamic_cast<NPulseMembraneCommon*>(make(p->name,true))});
  for(int iter=0;iter<2;iter++){
   n.UpdateComputationOrder();
   vector<NPulseMembraneCommon*> indexed;
   for(auto p:n.nodes)if(auto m=dynamic_cast<NPulseMembraneCommon*>(p))indexed.push_back(m);
   bool s=n.Soma.size()==soma.size();
   for(size_t i=0;s && i<soma.size();++i)s=n.Soma[i].Get()==soma[i];
   cout<<(expected==n.nodes)<<" "<<(indexed==n.Membranes)<<" "<<s<<"\n";
  }
 }
}
'''
def extract(s,key):
    a=s.index('void '+key+'(void)')
    return s[a:s.index('\n}',a)+2]+'\n'

def run():
    # Reconcile the five historical console runs without assuming that
    # artificially stale pointers occur at the same rate in stored models.
    path=Path('Docs/Audit/Neuron-Models-Comparison/Results/Order')
    def reader(name):
        with (path/(name+'.csv')).open(encoding='utf-8-sig') as f:
            return list(csv.DictReader(f))
    topology=reader('Topology')
    response=reader('Comparison')
    assert len(topology)==150 and len(response)==75
    for v,expected in [('Base',(9,6,6)),('Start',(9,6,6)),('Keep',(15,12,6)),
                       ('Index',(15,15,6)),('Final',(15,15,15))]:
        scores=[0,0,0]
        series=[r for r in response if r['version']==v]
        assert len(set((r['Hz'],r['case']) for r in series))==len(series)==15
        for r in series:
            t=[a for a in topology if (a['version'],a['Hz'],a['case'])==(v,r['Hz'],r['case'])]
            assert len(t)==2 and {a['stage'] for a in t}=={'Reset','CopyBuild'}
            scores[0]+=all(a['expected']==a['actual'] for a in t)
            scores[1]+=all(a['index_correct']=='True' for a in t)
            scores[2]+=float(r['max_soma_sum_error_au'])==0
        assert tuple(scores)==expected,(v,scores)
    def method_at(sha):
        return extract(git('Libraries/Nmsdk-PulseLib','show',sha+':Core/NPulseNeuron.cpp'),
                       'NPulseNeuron::UpdateComputationOrder')
    assert method_at('b5783c3e74')==method_at('407c2d6b57')
    assert method_at('92e54cbb47')==method_at('50e3814')
    cases=list(product(range(3),(1,2,4,6),(0,1,3),range(2),range(3),range(2)))
    inputs=''.join(' '.join(map(str,c))+'\n' for c in cases).encode()
    rows=[]
    alternatives=['aaa8b9e159','5423fc3207','a81073c4af']
    for sha in ['0d5f11094','50e3814','407c2d6b57',*alternatives,*[k+'^' for k in alternatives]]:
        repo=lab/'Nmsdk-PulseLib.git' if sha.rstrip('^') in alternatives else 'Libraries/Nmsdk-PulseLib'
        def read(name):return git(repo,'show',sha+':Core/NPulseNeuron'+name+'.cpp')
        method=extract(read(''),'NPulseNeuron::UpdateComputationOrder')
        if 'RefreshMembraneIndex' in method:
            method=extract(read('Common'),'NPulseNeuronCommon::RefreshMembraneIndex')+method
        src=(stub+method+tail).encode()
        folder=lab/'order-history'/sha.replace('^','-parent')
        folder.mkdir(parents=True,exist_ok=True)
        (folder/'test.cpp').write_bytes(src)
        sp.run(['cl','/nologo','/EHsc','/utf-8','/std:c++17','test.cpp'],cwd=folder,check=True)
        for disabled in [0,1]:
            env=dict(os.environ,NMSDK_DIAG_DISABLE_NEURON_REORDER=str(disabled))
            def replay():return sp.check_output([folder/'test.exe'],input=inputs,env=env,timeout=10)
            data=replay()
            assert replay()==data
            for (case,i),line in zip(product(cases,[1,2]),data.splitlines(),strict=True):
                flags=list(map(int,line.split()))
                assert len(flags)==3 and (sha!='407c2d6b57' or all(flags))
                rows.append([sha,disabled,*case,i,*flags,all(flags)])
    write('Order-History','revision disabled mode ns nd lt order replaced iteration order_ok index_ok soma_ok pass',rows)

if __name__=='__main__':run()

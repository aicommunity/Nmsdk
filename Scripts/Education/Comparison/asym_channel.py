"""Replay measured instance settings through the four channel integrators."""
from history import Path,lab,git,write,sp
import csv,math,hashlib

def read(name):
    with (Path('Docs/Audit/Branch-History')/(name+'.csv')).open(encoding='utf-8-sig') as f:
        return list(csv.DictReader(f))

stub=r'''
#include <iostream>
#include <iomanip>
#include <cmath>
using namespace std;
struct Value {double x;double GetData(){return x;}};
int main(){
 int Type,TimeStep;
 Value Resistance,RestingResistance,FBResistance,Capacity;
 struct Membrane{double Feedback;} m;
 auto membrane=&m;
 double G,TimeConstant;
 cout<<setprecision(17);
 while(cin>>Type>>TimeStep>>Resistance.x>>RestingResistance.x>>FBResistance.x>>Capacity.x>>G>>m.Feedback){
  double y=0,*out=&y;
  const double channel_input=Type-m.Feedback;
  for(int i=0;i<TimeStep/4000;i++){
   STEP
  }
  cout<<TimeConstant<<" "<<y<<"\n";
 }
}
'''
def run():
    data={}
    for r in read('Asym-Children'):
        if r['phase']=='instance':
            data.setdefault((r['name'],int(r['variant'])),{})[r['property']]=float(r['value'])
    assert len(data)==36
    registrations={r['class']:r for r in read('Asym-Registrations') if r['sha'].startswith('780ffc7fee')}
    cases=[]
    for (name,mode),d in sorted(data.items()):
        reg=registrations[name]
        for side,sign in [('Exc',1),('Inh',-1)]:
            prefix='Soma1.'+side
            rm,rest,fb,c=[d[prefix+'Channel.'+k] for k in ['Resistance','RestingResistance','FBResistance','Capacity']]
            rs=d[prefix+'Synapse1.Resistance']
            assert rm==rest
            if mode>=2:
                assert (rm,c,rs)==tuple(float(reg[k]) for k in [side+'MembraneResistance','MembraneCapacity',side+'SynapseResistance'])
            for hz in [8000,16000,32000]:
                for gate in [0,1]:
                    for feedback in [0,.001]:
                        params=[sign,hz,rm,rest,fb,c,gate/rs,feedback]
                        cases.append(([name,mode,side,hz,gate,feedback],params))
    inputs=''.join(' '.join(map(str,p))+'\n' for k,p in cases).encode()
    rows=[]
    for sha in ['0d5f11094','780ffc7fee','50e3814','cdbd9a2322']:
        repo=lab/'Nmsdk-PulseLib.git' if sha=='780ffc7fee' else 'Libraries/Nmsdk-PulseLib'
        src=git(repo,'show',sha+':Core/NPulseChannel.cpp')
        a=src.index('double Ti(0.0),sum_u(0.0);')
        step=src[a:src.index('return true;',a)]
        folder=lab/'asym-channel'/sha
        folder.mkdir(parents=True,exist_ok=True)
        (folder/'test.cpp').write_bytes(stub.replace('STEP',step).encode())
        sp.run(['cl','/nologo','/EHsc','/utf-8','/std:c++17','test.cpp'],cwd=folder,check=True)
        def replay():return sp.check_output([folder/'test.exe'],input=inputs,timeout=10)
        output=replay()
        assert replay()==output
        if not rows:baseline=output
        assert baseline==output
        results={}
        for (key,p),line in zip(cases,output.splitlines(),strict=True):
            sign,hz,rm,rest,fb,c,g,f=p
            r=fb if f else rm
            tau=c/(g+1/r)
            coef=1+g*r
            limit=(sign-f)/coef
            exact=limit*(1-math.exp(-.00025*coef/tau))
            euler=limit*(1-(1-coef/(tau*hz))**(hz//4000))
            t,y=map(float,line.split())
            ok=math.isclose(t,tau,rel_tol=1e-14) and abs(y-euler)<1e-14
            assert ok
            results[tuple(key)]=(t,y)
            rows.append([sha,*key,t,t/coef,y,exact,abs(y-exact),ok,hashlib.sha256(step.encode()).hexdigest()])
        for (name,mode,*k),v in results.items():
            assert v==results[name,mode^1,*k]
    write('Asym-Channel-Replay','revision model mode side hz gate feedback Ti_s effective_tau_s value exact abs_error pass step_sha256',rows)

if __name__=='__main__':run()

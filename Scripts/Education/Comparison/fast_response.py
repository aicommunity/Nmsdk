"""Factorial replay of kFast child measurements with matched channel and synapse steps."""
from asym_channel import read,Path,lab,git,write,sp,hashlib,math
from collections import defaultdict

stub=r'''
#include <iostream>
#include <iomanip>
#include <cmath>
using namespace std;
struct Value{
 double x;
 double GetData(){return x;}
 void operator=(double v){x=v;}
};
int main(){
 int Type,TimeStep;
 Value Resistance{1e7},RestingResistance{1e7},FBResistance{1e7},Capacity,PulseAmplitude{1};
 struct Membrane{double Feedback=0;} m;
 auto membrane=&m;
 double TimeConstant,d;
 cout<<setprecision(17);
 while(cin>>Type>>TimeStep>>Capacity.x>>d){
  double y=0,*out=&y;
  Value PreOutput{0};
  double VSecretionTC=.001*TimeStep,VDissociationTC=d*TimeStep;
  int ms=TimeStep/1000;
  for(int i=0;i<8*ms;i++){
   double input=(i<ms || (i>=4*ms && i<5*ms))?1:0;
   SYN
   double G=PreOutput.x/8.6e7;
   double channel_input=Type;
   STEP
   if((i+1)%ms==0)cout<<PreOutput.x<<" "<<y<<" ";
  }
  cout<<"\n";
 }
}
'''
def run():
    data=defaultdict(dict)
    for r in read('Fast-Children'):
        if r['phase']=='instance':
            data[r['name'],int(r['variant'])][r['child']]=float(r['applied'])
    assert len(data)==32
    cases=[]
    for (name,mode),d in sorted(data.items()):
        for side,sign in [('Exc',1),('Inh',-1)]:
            for hz in [8000,16000,32000]:
                for variant in (['measured','capacity_only','decay_only'] if mode==2 else ['measured']):
                    cap=d[side+'Channel']
                    decay=d[side+'Synapse1']
                    if variant=='capacity_only':decay=data[name,1][side+'Synapse1']
                    if variant=='decay_only':cap=data[name,1][side+'Channel']
                    cases.append(((name,mode,side,hz,variant),(sign,hz,cap,decay)))
    inputs=''.join(' '.join(map(str,p))+'\n' for k,p in cases).encode()
    rows=[]
    for sha in ['0d5f11094','f50c5341b9','8c04814f74','50e3814','cdbd9a2322']:
        repo=lab/'Nmsdk-PulseLib.git' if sha in ('f50c5341b9','8c04814f74') else 'Libraries/Nmsdk-PulseLib'
        def extract(name,start,end):
            s=git(repo,'show',sha+':Core/NPulse'+name+'.cpp')
            a=s.index(start)
            return s[a:s.index(end,a)]
        syn=extract('Synapse','double pulseAmplitudeVal = PulseAmplitude.GetData();','double preOutputNewVal')
        step=extract('Channel','double Ti(0.0),sum_u(0.0);','return true;')
        source=stub.replace('SYN',syn).replace('STEP',step).encode()
        folder=lab/'fast-response'/sha
        folder.mkdir(parents=True,exist_ok=True)
        (folder/'test.cpp').write_bytes(source)
        sp.run(['cl','/nologo','/EHsc','/utf-8','/std:c++17','test.cpp'],cwd=folder,check=True)
        def replay():return sp.check_output([folder/'test.exe'],input=inputs,timeout=10)
        output=replay()
        assert replay()==output
        if not rows:baseline=output
        assert baseline==output
        results={}
        for (key,p),line in zip(cases,output.splitlines(),strict=True):
            sign,hz,cap,decay=p
            ms=hz//1000
            values=list(map(float,line.split()))
            assert len(values)==16
            results[key]=values
            x=y=0
            for i in range(8*ms):
                on=i<ms or 4*ms<=i<5*ms
                x+=(int(on)-x)/(hz*(.001 if on else decay))
                g=x/8.6e7
                y+=(sign-(1+g*1e7)*y)*(g+1e-7)/(cap*hz)
                if (i+1)%ms==0:
                    j=i//ms
                    a,b=values[2*j:2*j+2]
                    assert max(abs(a-x),abs(b-y))<1e-13
            rows.append([sha,*key,cap,decay,*values,True,hashlib.sha256(source).hexdigest()])
        for (name,mode,side,hz,var),v in results.items():
            if var=='measured':
                assert v==results[name,mode^1,side,hz,var]
            else:
                assert v[::2]==results[name,1 if var=='capacity_only' else 2,side,hz,'measured'][::2]
    cols=' '.join(f'x{i} y{i}' for i in range(1,9))
    write('Fast-Response','revision model mode side hz variant capacity_F decay_s '+cols+' pass harness_sha256',rows)

if __name__=='__main__':run()

"""Replay continuous zone initialization and output writes using checked storage."""
from history import Path,lab,git,write,sp
import hashlib

stub=r'''
#include <cmath>
#include <vector>
#include <iostream>
#include <cassert>
#include <stdexcept>
using namespace std;
struct Value{
 double v=0;
 double GetData(){return v;}
 void operator=(double x){v=x;}
};
struct Matrix{
 vector<double> Double;
 void Assign(int r,int c,double x){Double.assign(r*c,x);}
 void Resize(int r,int c){Double.resize(r*c);}
 void ToZero(){for(auto& x:Double)x=0;}
 double& operator()(int i,int j){return Double.at(j);}
};
struct MMatrixSize {int r,c;MMatrixSize(int a,int b):r(a),c(b){}};
struct Ports {
 struct Port{double* Data;int GetCols(){return 1;}} ports[2];
 Ports* operator->(){return this;}
 int size(){return 2;}
 Port* operator[](int i){return ports+i;}
};
struct NLTZone{
 Ports Inputs;
 Value Threshold,ThresholdOff,Potential,NeuralPotential,PrePotential;
 int CachedNumAConnectors=0,NumChannelsInGroup=0,NumOutputs=0,NumInputs=2;
 bool UseAveragePotential=false,PulseFlag=false;
 double TimeConstant,PulseAmplitude,PulseLength,AvgInterval,PulseCounter;
 Matrix Output,OutputPotential,OutputFrequency,OutputPulseTimes,inputs[2];
 vector<Matrix> POutputData;
 vector<int> counter;
 vector<int>* AvgFrequencyCounter=&counter;
 template<class T>int GetNumAConnectors(T){return 0;}
 void SetNumOutputs(int n){NumOutputs=n;POutputData.resize(n);}
 void SetOutputDataSize(int i,MMatrixSize s){POutputData.at(i).Resize(s.r,s.c);}
 void FillOutputData(double){for(auto& m:POutputData)m.ToZero();}
 vector<int> GetInputDataSize(int){return {1,1};}
 Matrix* GetInputData(int i){return inputs+i;}
 bool ADefault();bool AReset();
};
struct NPulseLTZoneCommon:NLTZone{bool ADefault();bool AReset();};
struct NContinuesLTZone:NPulseLTZoneCommon{
 bool ADefault();bool ABuild();bool AReset();bool ACalculate();bool ACalculate2();
};
'''
test=r'''
int main(){
 for(double threshold:{0.,.4,.9})for(double first:{-1.,0.,.2,1.,2.})for(bool repeat:{false,true}){
  NContinuesLTZone z;
  assert(z.ADefault());
  z.Threshold=threshold;
  assert(z.ABuild());
  Matrix& out=OLD?z.POutputData.at(0):z.Output;
  Matrix& pot=OLD?z.POutputData.at(1):z.OutputPotential;
  int steps=0;
  bool valid=true;
  try{
   for(int run=0;run<=int(repeat);run++){
    assert(z.AReset());
    assert(!z.PulseFlag);
    for(auto p:{&out,&pot})for(double v:p->Double)assert(v==0);
    double held=0;bool flag=false;
    for(double x:{first,1.,.2,-.1,2.}){
     z.inputs[0].Assign(1,1,x);
     z.inputs[1].Assign(1,1,0);
     for(int i=0;i<2;i++)z.Inputs[i]->Data=z.inputs[i].Double.data();
     z.NeuralPotential=x;
     assert(z.CALC());
     double y=tanh(x);
     if(y>=threshold){held=y;flag=true;}
     else if(y<=0){held=0;flag=false;}
     assert(abs(out.Double.at(0)-held)<1e-14 && abs(pot.Double.at(0)-y)<1e-14 && flag==z.PulseFlag);
     ++steps;
    }
   }
  }catch(const out_of_range&){valid=false;}
  cout<<threshold<<" "<<first<<" "<<repeat<<" "<<out.Double.size()<<" "<<pot.Double.size()<<" "<<steps<<" "<<valid<<"\n";
 }
}
'''
def extract(s,cls,method):
    start=s.index('bool '+cls+'::'+method+'(void)')
    return s[start:s.index('\n}',start)+2]+'\n'

def run():
    rows=[]
    for label,sha in zip('base parallel current selected parent transition'.split(),
                         ['0d5f11094','3b0b124e','50e3814','cdbd9a2322','b23ed9f4^','b23ed9f4']):
        old=label=='parallel'
        repo=lab/'Nmsdk-PulseLib.git' if old or label in ('parent','transition') else 'Libraries/Nmsdk-PulseLib'
        def read(name):return git(repo,'show',sha+':Core/NPulseLTZone'+name+'.cpp')
        common,zone=read('Common'),read('')
        src=stub
        if old or label=='parent':
            src=src.replace('NContinuesLTZone:NPulseLTZoneCommon','NContinuesLTZone:NLTZone')
        for cls in ['NLTZone','NPulseLTZoneCommon','NContinuesLTZone']:
            for method in ['ADefault','AReset']:
                src+=extract(zone if cls=='NContinuesLTZone' else common,cls,method)
        src+=extract(zone,'NContinuesLTZone','ABuild')
        calc='ACalculate' if old or label=='parent' else 'ACalculate2'
        # Ownerless zone. Omit only the trailing owner statistics update.
        step=extract(zone,'NContinuesLTZone',calc)
        start=step.index('if(MainOwner)')
        assert 'NumActiveOutputs' in step[start:]
        src+=step[:start]+'return true;\n}\n'
        src+=test.replace('OLD',str(int(old))).replace('CALC',calc)
        folder=lab/'continuous-history'/label
        folder.mkdir(parents=True,exist_ok=True)
        (folder/'test.cpp').write_bytes(src.encode())
        sp.run(['cl','/nologo','/EHsc','/utf-8','/std:c++17','test.cpp'],cwd=folder,check=True)
        def replay():return sp.check_output([folder/'test.exe'],timeout=10)
        data=replay()
        assert replay()==data and len(data.splitlines())==30
        for line in data.decode().splitlines():
            threshold,first,repeat,out,pot,steps,valid=line.split()
            assert (out,pot,steps,valid)==(('1','1',str(5+5*int(repeat)),'1') if label in ('parallel','selected','parent') else ('1','0','0','0'))
            rows.append([label,sha,threshold,first,repeat,out,pot,steps,valid=='1',hashlib.sha256(src.encode()).hexdigest()])
    write('Continuous-History','version revision threshold first repeat output_cells potential_cells steps pass harness_sha256',rows)

if __name__=='__main__':run()

"""Compare archived NPulseSynapse setters and conductance code. Run in a VS developer shell."""
from pathlib import Path
import csv,re,subprocess,sys

out=Path('Docs/Audit/Branch-History')
db=Path('.lab/history/Nmsdk-PulseLib.git')
live=Path('Libraries/Nmsdk-PulseLib')
lab=Path(sys.argv[1]).resolve()
lab.mkdir(parents=True,exist_ok=True)
path='Core/NPulseSynapse.cpp'


def git(repo,*args):
    return subprocess.check_output(['git','--no-optional-locks','--no-lazy-fetch','-C',str(repo),*args])


def write(name,head,rows):
    with (out/(name+'.csv')).open('w',newline='',encoding='utf8') as f:
        csv.writer(f,lineterminator='\n').writerows([head.split(),*rows])


def body(src,pattern):
    return re.search(pattern+r'.*?^\s*}',src,re.S|re.M)[0]


def extract(repo,ref):
    src=git(repo,'show',ref+':'+path).decode('latin1')
    header=git(repo,'show',ref+':Core/NPulseSynapse.h').decode('latin1')
    methods=[]
    for name in ['SetResistance','SetUsePresynapticInhibition','SetInhibitionCoeff']:
        methods.append(re.search(r'bool NPulseSynapse::'+name+r'\(.*?^}',src,re.M|re.S)[0].replace('NPulseSynapse::',''))
    calc=src[src.index('bool NPulseSynapse::ACalculate2'):]
    part=calc[calc.index('if(UsePresynapticInhibition)'):].split('return true;')[0]
    if 'PresynapticInhibitionConductance' in part:
        methods.append(body(header,'inline double PresynapticInhibitionConductance'))
    code='\n'.join(methods)+'\ndouble calc(double preOutputNewVal,int input){double inhibitionCoeffVal=InhibitionCoeff.GetData();\n'+part+'return result;}'
    return re.sub('//[^\n]*','',code).encode('ascii').decode()


prelude=r"""
#include <algorithm>
#include <cmath>
#include <cstdio>
struct Property {
 double value;
 double GetData() const {return value;}
 operator double() const {return value;}
};
template<int Id> struct Probe;
"""
fields=r"""
 Property Resistance{2e7},InhibitionCoeff{1},UsePresynapticInhibition{0},UseClippedInhibition{0};
 double OutputConstData=0,result=0;
 double& Output(int,int){return result;}
"""
test=r"""
template<int Id> void run(){
 for(int enabled:{0,1}) for(double k:{0.,.5,1.,2.,3.}) for(double p:{.125,.25,.5,.75,1.})
 for(int active:{0,1}) for(int clip=0;clip<=(Id==5 ? 1 : 0);++clip){
  int order[]={0,1,2};
  do {
   Probe<Id> q;
   q.UseClippedInhibition.value=clip;
   for(int op:order){
    if(op==0){q.SetResistance(1e8);q.Resistance.value=1e8;}
    if(op==1){q.SetUsePresynapticInhibition(enabled);q.UsePresynapticInhibition.value=enabled;}
    if(op==2){q.SetInhibitionCoeff(k);q.InhibitionCoeff.value=k;}
   }
   double cache=q.OutputConstData*1e8;
   double value=q.calc(p,active)*1e8;
   std::printf("%d,%d,%.3f,%.3f,%d,%d,%d%d%d,%.17g,%.17g\n",Id,enabled,k,p,active,clip,
      order[0],order[1],order[2],cache,value);
  }while(std::next_permutation(order,order+3));
 }
}
"""
refs=[(db,s) for s in ('7350f11a^','7350f11a','6181588486^1','6181588486','5adbd00115')]+[(live,'68858d4a70')]
code=prelude
versions=[]
for i,(repo,key) in enumerate(refs):
    sha=git(repo,'rev-parse',key).decode().strip()
    versions.append(sha)
    code+=f'template<> struct Probe<{i}> {{\n'+fields+extract(repo,sha)+'\n};\n'
code+=test+'int main(){'+''.join(f'run<{i}>();' for i in range(len(refs)))+'}\n'
(lab/'probe.cpp').write_text(code,encoding='ascii')
subprocess.run(['cl','/nologo','/std:c++17','/EHsc','probe.cpp'],cwd=lab,check=True)
raw=subprocess.check_output([lab/'probe.exe'],cwd=lab).decode().splitlines()
rows=[]
for line in raw:
    idx,on,k,p,active,clip,order,cache,value=line.split(',')
    coeff,rho=float(k),float(p)
    expected=rho
    if int(on) and coeff>0:
        gate=1-coeff*rho
        if gate<0:
            gate=.05*min(1.,2/coeff) if int(idx)>=3 and int(active) and not int(clip) else 0.
        expected=4*coeff*gate*rho
    rows.append([versions[int(idx)],on,k,p,active,clip,order,cache,value,expected,abs(float(value)-expected)<1e-12])
assert len(rows)==4200
assert all(r[-1] for r in rows if r[0] in (versions[1],*versions[3:]))
assert any(not r[-1] for r in rows if r[0]==versions[0])
write('Synapse-Order','commit enabled k rho active clip order cache_R conductance_R expected_R match',rows)
for v in versions:
    print(v[:10],sum(not r[-1] for r in rows if r[0]==v))

decisions={
    'c4ab1d2beb':'diagnostic_profile',
    '70b8581d39':'both_time_constants',
    'd43383ab4e':'reset_time_step',
    'dbc825836c':'reset_time_step',
    '5adbd00115':'reset_time_step',
    '6181588486':'both_time_constants_and_inhibition',
    '6f8342a5d7':'secretion',
    'f50c5341b9':'dissociation',
    'd09de2a729':'line_endings',
    'c4d5d5fff6':'weak_owners'
}
with (out/'Parent-Comparison.csv').open(encoding='utf-8-sig') as f:
    links=[r for r in csv.DictReader(f) if r['repository']=='Nmsdk-PulseLib' and r['path']==path]
review=[]
for r in links:
    key=r['commit'][:10]
    parent=git(db,'rev-parse',r['commit']+'^'+r['parent_index']).decode().strip()
    assert parent==r['parent']
    old,new=[git(db,'rev-parse',sha+':'+path).decode().strip() for sha in [parent,r['commit']]]
    assert (old,new)==(r['parent_blob'],r['result_blob'])
    action='inherited' if old==new else decisions[key]
    if action=='line_endings':
        assert git(db,'cat-file','blob',old).splitlines()==git(db,'cat-file','blob',new).splitlines()
    review.append([r['commit'],r['parent_index'],parent,r['witness_ref'],old,new,action])
assert len(review)==14 and len({r[0] for r in review})==10
write('Synapse-Parents','commit parent_index parent witness before after decision',review)

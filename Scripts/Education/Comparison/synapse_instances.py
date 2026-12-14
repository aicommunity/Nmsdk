"""Replay instance settings at the entry to NPulseSynapse::ACalculate2."""
import csv
import hashlib
import os
from pathlib import Path
import re
import subprocess as sp
import sys

base = Path(sys.argv[1]).resolve()
base.mkdir()
live = Path('Libraries/Nmsdk-PulseLib')
store = Path('.lab/history/Nmsdk-PulseLib.git')
dest = Path('Docs/Audit/Branch-History')
prefix = r'''
#include <algorithm>
#include <cstdio>
#include <cstdlib>
#include <string_view>
struct Field {
    double v;
    double GetData() const { return v; }
    operator double() const { return v; }
    void operator=(double x) {v=x;}
};
struct Probe {
    Field Resistance{2.e7}, InhibitionCoeff{1}, UsePresynapticInhibition{0};
    Field SecretionTC{.001}, DissociationTC{.005};
    double OutputConstData=0;
'''
exercise = r'''
    }
};
int main(){
    for(int enabled:{0,1}) for(double k:{0.,.5,1.,2.,3.}){
        int order[]={0,1,2};
        do {
            Probe cells[2];
            for(int i=0;i<2;++i){
                auto& q=cells[i];
                const double r=i?8.6e7:2e7;
                q.SecretionTC=i?.003:.001;
                q.DissociationTC=i?.007:.005;
                for(int op:order){
                    if(op==0){if(!q.SetResistance(r))return 1; q.Resistance=r;}
                    if(op==1){if(!q.SetUsePresynapticInhibition(enabled))return 2; q.UsePresynapticInhibition=enabled;}
                    if(op==2){if(!q.SetInhibitionCoeff(k))return 3; q.InhibitionCoeff=k;}
                }
            }
            for(int step=0;step<2;++step) for(int i=0;i<2;++i){
                auto& q=cells[i];
                if(step){
                    q.SecretionTC=i?.004:.006;
                    q.DissociationTC=i?.008:.009;
                    const double r=i?4.e7:3.e7;
                    if(!q.SetResistance(r)) return 4;
                    q.Resistance=r;
                }
                double cache=q.OutputConstData*q.Resistance.v;
                q.enter();
                std::printf("%d,%.1f,%d%d%d,%d,%d,%.17g,%.17g,%.17g,%.17g\n",
                    enabled,k,order[0],order[1],order[2],i,step,cache,
                    q.Resistance.v,q.SecretionTC.v,q.DissociationTC.v);
            }
        }while(std::next_permutation(order,order+3));
    }
}
'''
rows=[]
for version in ('75dfada3ec','7350f11a6c','871097806f','c4ab1d2beb','0d5f11094','50e3814','cdbd9a2322'):
    repo=live if version in ('0d5f11094','50e3814','cdbd9a2322') else store
    d=base/version
    d.mkdir()
    raw=sp.check_output(['git','-C',repo,'show',version+':Core/NPulseSynapse.cpp'])
    src=re.sub(r'//[^\n]*','',raw.decode('latin1'))
    code=prefix
    for name in ('SetResistance','SetUsePresynapticInhibition','SetInhibitionCoeff'):
        body=re.search(r'bool NPulseSynapse::'+name+r'\(.*?^}',src,re.M|re.S)[0]
        code+=body.replace('NPulseSynapse::','')+'\n'
    entry=src.split('bool NPulseSynapse::ACalculate2(void)',1)[1].split('{',1)[1].split('double input=0;',1)
    assert len(entry)==2
    code+='void enter(){\n'+entry[0]+exercise
    (d/'probe.cpp').write_bytes(code.encode('ascii'))
    sp.run(['cl','/nologo','/std:c++17','/EHsc','probe.cpp'],cwd=d,check=True)
    for profile in ('default','secretion2','dissociation2','resistance100'):
        env=dict(os.environ)
        env.pop('NMSDK_DIAG_PROFILE',None)
        if profile!='default':
            env['NMSDK_DIAG_PROFILE']=profile
        first,second=[sp.check_output([d/'probe.exe'],cwd=d,env=env) for _ in range(2)]
        assert first==second and len(first.splitlines())==240
        for line in first.decode().splitlines():
            on,k,order,cell,step,cache,r,s,t=line.split(',')
            i=int(cell)
            target=4*float(k) if int(on) and float(k)>0 else 1.
            expected=(((2e7,.001,.005),(8.6e7,.003,.007)),((3e7,.006,.009),(4e7,.004,.008)))[int(step)][i]
            keep=(float(r),float(s),float(t))==expected
            valid=abs(float(cache)-target)<1e-12
            assert keep==(version!='c4ab1d2beb' or profile=='default')
            assert valid or version=='75dfada3ec'
            rows.append([version,profile,on,k,order,cell,step,cache,target,r,s,t,valid,keep,
                         hashlib.sha256(code.encode()).hexdigest()])
with (dest/'Synapse-Instances.csv').open('w',encoding='utf8',newline='') as f:
    writer=csv.writer(f,lineterminator='\n')
    writer.writerow('version profile enabled k order cell step cache_R expected_R R secretion_s decay_s cache_ok properties_ok probe_sha256'.split())
    writer.writerows(rows)
print(len(rows),sum(not r[-3] for r in rows),sum(not r[-2] for r in rows))

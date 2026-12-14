"""Trace historical low-threshold zone setters using actual UNet properties."""
from pathlib import Path
import csv
import hashlib
import os
import re
import subprocess as sp
import sys

base=Path(sys.argv[1]).resolve()
base.mkdir()
docs=Path('Docs/Audit/Branch-History')
live=Path('Libraries/Nmsdk-PulseLib')
store=Path('.lab/history/Nmsdk-PulseLib.git')
code=r'''
#include <rdk.h>
#include <cstdio>
using namespace RDK;
template<int N> struct Cell;
'''
versions=('0d5f11094','8802d5de','50e3814','cdbd9a2322','ac5b51ae')
digests=[]
for i,rev in enumerate(versions):
    repo=store if rev in ('8802d5de','ac5b51ae') else live
    src=sp.check_output(['git','-C',repo,'show',rev+':Core/NPulseLTZone.cpp']).decode('latin1')
    methods=''
    for name in ('SetTimeConstant','SetUseSpikeStabilizer'):
        body=re.search(r'bool NPulseLTZone::'+name+r'\(.*?^}',src,re.M|re.S)[0]
        body=re.sub(r'//[^\n]*','',body.replace('NPulseLTZone::',''))
        methods+=body.replace('{','{ ++'+('flags' if name.endswith('Stabilizer') else 'times')+';',1)+'\n'
    digests.append(hashlib.sha256(methods.encode()).hexdigest())
    code+=f'template<> struct Cell<{i}> : public UNet '+r'''{
        int flags=0,times=0;
        UProperty<double,Cell,ptPubParameter> TimeConstant{"TimeConstant",this,&Cell::SetTimeConstant};
        UProperty<bool,Cell,ptPubParameter> UseSpikeStabilizer{"UseSpikeStabilizer",this,&Cell::SetUseSpikeStabilizer};
        Cell* New() override {return new Cell();}
        bool ADefault() override {return true;}
        bool ABuild() override {return true;}
        bool AReset() override {return true;}
        bool ACalculate() override {return true;}
    '''+methods+'};\n'
code+=r'''
template<int N> void trial(){
    for(int old:{0,1}) for(int next:{0,1}) for(int order:{0,1,2}) for(double t:{.002,.005,.01}){
        if(order==2 && t!=.005) continue;
        Cell<N> c;
        c.UseSpikeStabilizer.SetDataDirect(old!=0);
        c.TimeConstant.SetDataDirect(.003);
        c.flags=c.times=0;
        if(order==0)c.TimeConstant=t;
        c.UseSpikeStabilizer=(next!=0);
        if(order==1)c.TimeConstant=t;
        std::printf("%d,%d,%d,%d,%.17g,%d,%d,%d,%.17g\n",N,old,next,order,t,
            c.flags,c.times,int(c.UseSpikeStabilizer.GetData()),c.TimeConstant.GetData());
    }
}
int main(){trial<0>();trial<1>();trial<2>();trial<3>();trial<4>();}
'''
(base/'probe.cpp').write_bytes(code.encode())
includes = next(line.split(' = ',1)[1] for line in Path('.lab/b/build.ninja').read_text(encoding='utf8').splitlines()
                if line.startswith('  INCLUDES = ') and 'rdk.static.qt_autogen' in line)
opts = '/nologo /EHsc /std:c++20 /utf-8 /bigobj /MD /DNOMINMAX /DRDK_USE_GLOG /DGLOG_USE_GLOG_EXPORT /DGLOG_USE_GFLAGS /DGFLAGS_IS_A_DLL=1 /DGLOG_NO_ABBREVIATED_SEVERITIES /DRDK_QT /DRDK_LIB_TYPE= /DRDK_CALL= /DQT_NO_DEBUG '
opts += includes + ' /I"'+str(Path('Rdk/Core/Math').resolve())+'"'
ninja = Path('.lab/b/build.ninja').read_text(encoding='utf8').splitlines()
libraries = min((l for l in ninja if l.startswith('  LINK_LIBRARIES = ') and 'rdk.static.qt.lib' in l),key=len)
deps = [p for p in libraries.split('rdk.static.qt.lib',1)[1].split() if not p.startswith('lib\\')]
opts += ' ' + ' '.join(deps)
runtime = [str(Path(p).parent.parent / 'bin') for p in deps if Path(p).is_absolute()]
os.environ['PATH'] = os.pathsep.join(dict.fromkeys(runtime)) + os.pathsep + os.environ['PATH']
opts+=' "'+str(Path('.lab/b/lib/Release/rdk.static.qt.lib').resolve())+'" probe.cpp "'+str(Path('Rdk/Deploy/Include/RdkDummyLibraries.cpp').resolve())+'" /Fe:probe.exe'
(base/'compile.rsp').write_text(opts,encoding='utf8')
with (base/'build.log').open('wb') as log:
    sp.run(['cl','@compile.rsp'],cwd=base,stdout=log,stderr=sp.STDOUT,check=True)
runs=[sp.check_output([base/'probe.exe'],cwd=base) for _ in range(2)]
assert runs[0]==runs[1]
(base/'out.csv').write_bytes(runs[0])
rows=[]
for line in runs[0].decode().splitlines():
    idx,old,new,order,t,flags,times,actual,value=line.split(',')
    i=int(idx)
    assert int(flags)==int(old!=new) and new==actual
    assert int(times)==int(order!='2')+int(i==1 and old!=new)
    target=.003 if order=='2' else float(t)
    if old=='0' and new=='1' and order!='1':
        target=.00144
    match=float(value)==target
    assert match==(i==3 or not (old=='1' and new=='0' and order!='1'))
    rows.append([versions[i],old,new,order,t if order!='2' else '',flags,times,value,target,match,digests[i]])
assert len(rows)==140
with (docs/'Zone-Order.csv').open(encoding='utf-8-sig') as f:
    xml=list(csv.DictReader(f))
assert len(xml)==12
for x in xml:
    order='2' if x['flag_order']=='only' else '0'
    row,=[r for r in rows if r[:4]==[versions[3],x['model_flag'],x['parameters_flag'],order]
          and (order=='2' or float(r[4])==float(x['parameters_s']))]
    assert float(x['model_s'])==.003
    assert float(row[7])==float(x['saved_s']) and abs(float(row[7])-float(x['inferred_s']))<1e-14
with (docs/'Zone-Setters.csv').open('w',encoding='utf8',newline='') as f:
    writer=csv.writer(f,lineterminator='\n')
    writer.writerow('version initial_flag requested_flag order requested_s flag_calls time_calls actual_s expected_s pass methods_sha256'.split())
    writer.writerows(rows)
for rev in versions:
    print(rev,sum(r[9] for r in rows if r[0]==rev))

"""Check the applied integration time in a subthreshold LT zone on unmodified console builds."""
import sys,shutil,csv,hashlib
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from projects import samples,read,save
from run import execute

base=Path(sys.argv[1]).resolve()
exe=Path(sys.argv[2]).resolve()
zone='Model/Components/NSlow/Components/LTZone/Parameters'
flag='UseSpikeStabilizer'
tc='TimeConstant'
root=Path('Docs/Audit')
out=root/'Branch-History'
cases=[(i,j,order) for i in [0,1] for j in [0,1] for order in ['first','last','only']]
if sys.argv[3]=='run':
    base.mkdir(parents=True)
    for i,j,order in cases:
        d=base/f'{i}-{j}-{order}'
        shutil.copytree(samples/'ModelComparison/SlowComparison',d)
        for file in ('Model_00.xml','Parameters_00.xml'):
            p=d/file
            tree=read(p)
            params=tree.find(zone)
            f=params.find(flag)
            params.remove(f)
            f.text=str(i if file.startswith('Model') else j)
            t=params.find(tc)
            if file.startswith('Model'):
                t.text='0.003'
                params.insert(0,f)
            else:
                t.text='0.005'
                if order=='only':
                    params.remove(t)
                if order=='first':
                    params.insert(0,f)
                else:
                    params.append(f)
            save(p,tree)
        execute(exe,d,['-s','-t','0.2','-S','-x'],d/'console.log')
        print(d.name,flush=True)
    sys.exit()
if sys.argv[3]=='reload':
    for i,j,order in cases:
        src=base/f'{i}-{j}-{order}'
        d=src/'reload'
        d.mkdir()
        for name in ('Model_00.xml','Parameters_00.xml','Interface.xml','project.ini','README.md'):
            shutil.copyfile(src/name,d/name)
        execute(exe,d,['-s','-t','0.2','-x'],d/'console.log')
        print(src.name,flush=True)
    sys.exit()
assert sys.argv[3]=='compare'
def write(name,fields,rows):
    with (out/('Zone-'+name+'.csv')).open('w',newline='',encoding='utf8') as f:
        csv.writer(f,lineterminator='\n').writerows([fields.split(),*rows])

a=np.loadtxt(root/'Neuron-Models-Comparison/Results/SlowComparison/Trace.csv.gz',delimiter=',',skiprows=1)
rows=[]
for i,j,order in cases:
    d=base/f'{i}-{j}-{order}'
    params=[read(d/name).find(zone) for name in ('Model_00.xml','Parameters_00.xml')]
    assert all(int(p.findtext(flag))==j for p in params)
    request=.003 if order=='only' else .005
    effective=.00144 if (i,j)==(0,1) else request
    assert all(float(p.findtext(tc))==effective for p in params)
    for name in ['PGenerator.Output','NSlow.LTZone.Output','Slow.Output','NSlow.LTZone.OutputPotential']:
        files=[x/'StatisticLog'/(name+'.txt') for x in (d,d/'reload')]
        y=np.loadtxt(files[0])
        assert len(y)==1600 and np.array_equal(y,np.loadtxt(files[1]))
        if name.startswith('PG'):assert np.array_equal(y[:,2],a[:1600,1])
        if name.startswith('Slow'):assert np.array_equal(y[:,2],a[:1600,7])
        if name.endswith('Zone.Output'):assert not y[:,2].any()
    # Independent estimate from the observed response to the first nonzero input.
    measured=a[800,5]/(8000*y[800,2])
    assert abs(measured-effective)<1e-14
    z=0.
    replay=[]
    for v in a[:1600,5]:
        z+=(v-z)/(effective*8000)
        replay.append(z)
    err=max(abs(y[:,2]-replay))
    assert err<1e-13
    rows.append([i,j,order,.003,'' if order=='only' else .005,measured,effective,err,
                 max(y[:,2]),hashlib.sha256(files[0].read_bytes()).hexdigest()])
write('Order','model_flag parameters_flag flag_order model_s parameters_s inferred_s saved_s replay_max_au peak_au sha256',rows)

import subprocess
def git(repo,*args):
    return subprocess.check_output(['git','--no-optional-locks','--no-lazy-fetch','-C',str(repo),*args])

archive=Path('.lab/history/Nmsdk-PulseLib.git')
decisions={'a753603c':'empty_history','1de63d05':'empty_history','a78437fc':'all_events',
           'f974a152':'all_events','603710bb':'generator_owner','d09de2a7':'line_endings',
           '7baca5e4':'pointer_interface','c4d5d5ff':'owner_lock','38f7138f':'diagnostics',
           '0ffe0784':'io_access','22432741':'connector_name','80955367':'connector_name'}
rows=[]
with (out/'Parent-Comparison.csv').open(encoding='utf-8-sig') as f:
    for r in csv.DictReader(f):
        if r['repository']!='Nmsdk-PulseLib' or r['path'] not in ['Core/NPulseLTZone.cpp','Core/NPulseLTZoneCommon.cpp']:continue
        sha=r['commit']
        parent=git(archive,'rev-parse',sha+'^'+r['parent_index']).decode().strip()
        assert parent==r['parent']
        old,new=[git(archive,'rev-parse',rev+':'+r['path']).decode().strip() for rev in (parent,sha)]
        assert (old,new)==(r['parent_blob'],r['result_blob'])
        decision='inherited' if old==new else decisions[sha[:8]]
        if decision=='line_endings':
            assert git(archive,'cat-file','blob',old).splitlines()==git(archive,'cat-file','blob',new).splitlines()
        rows.append([r['path'],sha,parent,r['witness_ref'],old,new,decision])
write('Parents','path commit parent witness before after decision',rows)
print('parents',len(rows))

import re
tracked=set(git('Bin','ls-files','-z').decode('utf8').split(chr(0)))
index={s.lower():s for s in tracked}
rows=[]
for path in sorted(tracked):
    if not re.search(r'(^|/)model_\d+\.xml$',path,re.I):continue
    companion=index.get(re.sub(r'model_(\d+\.xml)$',r'parameters_\1',path.lower()))
    if not companion:continue
    def zones(file):
        tree=read(Path('Bin')/file)
        return {tree.getroottree().getpath(n).split("/",2)[2]:n.text for n in tree.iter(flag)}
    try:
        x,y=zones(path),zones(companion)
    except (ValueError,UnicodeError) as e:
        rows.append([path,companion,0,0,0,0,0,0,type(e).__name__])
        continue
    keys=x.keys()&y.keys()
    pairs=[(x[k],y[k]) for k in keys]
    assert all(v in ('0','1') for pair in pairs for v in pair)
    rows.append([path,companion,len(keys),len(x.keys()^y.keys()),pairs.count(('0','1')),pairs.count(('1','0')),pairs.count(('0','0')),pairs.count(('1','1')),'ok'])
write('Projects','model parameters shared unpaired off_to_on on_to_off both_off both_on status',rows)
print('projects',len(rows),[sum(r[k] for r in rows) for k in range(2,8)],sum(r[-1]!='ok' for r in rows))

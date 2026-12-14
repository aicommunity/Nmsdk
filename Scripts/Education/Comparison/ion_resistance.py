"""Isolate resistance selection with the same initial conditions and synapse."""
from pathlib import Path
import sys,shutil,csv,hashlib,subprocess
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from projects import samples,read,save
from run import execute
from slow_probe import attach,extra

base=Path(sys.argv[2]).resolve()
out=Path('Docs/Audit/Branch-History')
classes=['NPulseChannelZeroStart','NPulseChannelMidpoint']
extended='--rest' in sys.argv
if extended:classes.append('NPulseChannelRestMidpoint')
cases=[(cls,r) for cls in classes for r in (5,10,20)]
if sys.argv[1]=='run':
    exe=Path(sys.argv[3]).resolve(strict=True)
    base.mkdir(parents=True)
    for cls,r in cases:
        for rep in (1,2):
            d=base/f'{cls}-{r}'/str(rep)
            shutil.copytree(samples/'ModelComparison/SlowComparison',d)
            attach(d)
            for name in ('Model_00.xml','Parameters_00.xml'):
                p=d/name
                tree=read(p)
                n=tree.find('Model/Components/NSlow')
                for kind in ('Exc','Inh'):
                    n.find('Parameters/'+kind+'GeneratorClassName').text='NPulseRestSource'
                for kind in ('NegGenerator','PosGenerator'):
                    n.find('Components/'+kind).set('Class','NPulseRestSource')
                for part in ('Soma1','Soma2'):
                    s=n.find('Components/'+part)
                    s.find('Parameters/SynapseClassName').text='NPulseSynapseMidpoint'
                    for kind in ('Exc','Inh'):
                        s.find('Parameters/'+kind+'ChannelClassName').text=cls
                        s.find('Components/'+kind+'Synapse1').set('Class','NPulseSynapseMidpoint')
                        c=s.find('Components/'+kind+'Channel')
                        c.set('Class',cls)
                        c.find('Parameters/RestingResistance').text=str(r*1000000)
                        assert float(c.findtext('Parameters/Resistance'))==1e7
                save(p,tree)
            if extended and cls==classes[2] and rep==2:
                for cycle in range(3):
                    execute(exe,d,['-s','-t','0.001','-S','-x'],d/f'save{cycle}.log')
                    for name in ('Model_00.xml','Parameters_00.xml'):
                        tree=read(d/name)
                        parts=tree.find('Model/Components/NSlow/Components')
                        for part in ('Soma1','Soma2'):
                            for kind in ('Exc','Inh'):
                                channel=parts.find(part+'/Components/'+kind+'Channel')
                                if name=='Model_00.xml':assert channel.get('Class')==cls
                                assert float(channel.findtext('Parameters/RestingResistance'))==r*1e6
                    (d/'StatisticLog').rename(d/f'initial{cycle}')
            execute(exe,d,['-s','-t','0.2','-x'],d/'console.log')
            print(cls,r,rep,flush=True)
    sys.exit()
assert sys.argv[1]=='compare'
def table(name,head,rows):
    with (out/('Ion-'+name+'.csv')).open('w',newline='',encoding='utf8') as f:
        csv.writer(f,lineterminator='\n').writerows([head.split(),*rows])


def response(u,cls,r):
    x=y=rho=0.
    series=[]
    for level in u:
        half=np.exp(-.5/(8 if level else 40))
        mid=level+(rho-level)*half
        rho=level+(mid-level)*half
        g=mid/2e7
        def step(old,target,g):
            if cls==classes[0]:
                resistance=r*1e6 if old*target<1 else 1e7
                return old+(target-old*(1+g*resistance))/((1e-8/(g+1/resistance))*8000)
            resistance=r*1e6 if extended and cls==classes[2] and old*target<1 else 1e7
            factor=1+g*resistance
            return old+(old-target/factor)*np.expm1(-factor*(g+1/resistance)/(8000*1e-8))
        x=step(x,-1,g)
        y=step(y,1,0.)
        series.append([x,y,-y,y])
    return np.array(series)


rows=[]
data={}
for cls,r in cases:
    folder=base/f'{cls}-{r}'
    def load(name):
        p,q=[folder/str(i)/'StatisticLog'/(name+'.txt') for i in [1,2]]
        assert p.read_bytes()==q.read_bytes()
        a=np.loadtxt(p)
        assert np.array_equal(a[:,0],np.arange(1600))
        return a[:,2]
    u=load('PGenerator.Output')
    assert np.array_equal(u,(np.arange(1600)>=800)&((np.arange(1600)-800)%320<8))
    assert not load('NSlow.LTZone.Output').any()
    channels=np.column_stack([load('.'.join(k)) for k in extra[1:]])
    z=load('NSlow.LTZone.OutputPotential')
    ref=load('Slow.Output')
    if data:assert np.array_equal(ref,data[classes[0],5][:,-1])
    v=channels.sum(axis=1)/2
    err=np.max(abs(response(u,cls,r)-channels))
    print(cls,r,err,max(v))
    assert err<1e-12
    data[cls,r]=np.column_stack((channels,v,z,ref))
    rows.append([cls,r,channels[0,0],channels[799,0],max(v),max(z),err,
                 hashlib.sha256(data[cls,r].astype('<f8').tobytes()).hexdigest()])
for r in (5,20):
    assert np.array_equal(data[classes[1],r],data[classes[1],10])
    assert not np.array_equal(data[classes[0],r],data[classes[0],10])
if extended:
    prior=np.loadtxt(out/'Ion-Traces.csv.gz',delimiter=',',skiprows=1)
    assert np.array_equal(prior[:,2:],np.column_stack(list(data.values())[:6]))
    assert np.array_equal(data[classes[2],10],data[classes[1],10])
    for r in (5,10,20):
        assert abs(data[classes[2],r][799,0]-(np.exp(-10./r)-1))<1e-13
    out=out/'RestMidpoint'
    out.mkdir(exist_ok=True)
table('Resistance','channel resting_MOhm first_exc pre_input_exc peak_body peak_generator replay_max sha256_f64le',rows)
import gzip
with (out/'Ion-Traces.csv.gz').open('wb') as f,gzip.GzipFile(fileobj=f,mode='wb',mtime=0) as stream:
    names=[f'{cls}_{r}_{x}' for cls,r in cases for x in ('exc1','inh1','exc2','inh2','body','generator','reference')]
    np.savetxt(stream,np.column_stack(((np.arange(1600)+1)/8000,u,*data.values())),delimiter=',',
               header='end_s,input,'+','.join(names),comments='')
if extended:sys.exit()

def git(repo,*args):
    return subprocess.check_output(['git','--no-optional-locks','--no-lazy-fetch','-C',str(repo),*args])


changes={'ccbbb28c':'owner_lock','c8f19a68':'shared_owner','603710bb':'shared_cast',
         'd09de2a7':'line_endings','7baca5e4':'pointer_interface','c4d5d5ff':'weak_owner',
         '38f7138f':'diagnostics','81ba72ee':'io_access','22432741':'port_names','80955367':'port_names'}
db=Path('.lab/history/Nmsdk-PulseLib.git')
rows=[]
with (out/'Parent-Comparison.csv').open(encoding='utf-8-sig') as f:
    for row in csv.DictReader(f):
        path=row['path']
        if row['repository']!='Nmsdk-PulseLib' or not path.startswith('Core/NPulseChannel'):continue
        sha=row['commit']
        parent=git(db,'rev-parse',sha+'^'+row['parent_index']).decode().strip()
        assert parent==row['parent']
        old,new=[git(db,'rev-parse',rev+':'+path).decode().strip() for rev in (parent,sha)]
        assert (old,new)==(row['parent_blob'],row['result_blob'])
        change='inherited' if old==new else changes[sha[:8]]
        if change=='line_endings':
            assert git(db,'cat-file','blob',old).splitlines()==git(db,'cat-file','blob',new).splitlines()
        rows.append([path,sha,parent,row['witness_ref'],old,new,change])
assert len(rows)==20
table('Parents','path commit parent witness before after decision',rows)

rows=[]
with (out/'Zone-Projects.csv').open(encoding='utf-8-sig') as f:
    for pair in csv.DictReader(f):
        model=read(Path('Bin')/pair['model'])
        params=read(Path('Bin')/pair['parameters'])
        def index(tree):
            return {tree.getroottree().getpath(n).split('/',2)[2]:n for n in tree.iter()
                    if n.find('Parameters/RestingResistance') is not None}
        m,p=index(model),index(params)
        for key in sorted(m.keys()|p.keys()):
            def props(nodes):
                if key not in nodes:return ['','']
                return [nodes[key].findtext('Parameters/'+field,'') for field in ('Resistance','RestingResistance')]
            values=props(m)+props(p)
            cls=(m[key] if key in m else p[key]).get('Class','')
            rows.append([pair['model'],key,cls,*values])
import io,collections
with (out/'Ion-Projects.csv.gz').open('wb') as f,gzip.GzipFile(fileobj=f,mode='wb',mtime=0) as stream:
    with io.TextIOWrapper(stream,encoding='utf8',newline='') as text:
        csv.writer(text,lineterminator='\n').writerows([['model','path','class','model_R','model_rest','parameters_R','parameters_rest'],*rows])
counts=collections.Counter()
for model,key,cls,r,s,u,v in rows:
    def parse(x):return float(x.replace(',','.')) if x else None
    r,s,u,v=map(parse,(r,s,u,v))
    if (r!=s or u!=v):
        counts[model,cls,r,s,u,v]+=1
table('Unequal','model class model_R model_rest parameters_R parameters_rest count',
      [(*key,n) for key,n in sorted(counts.items())])
print(len(rows),sum(counts.values()),len({key[0] for key in counts}))

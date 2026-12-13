"""Compare measured motor and Renshaw onsets against the same MATLAB records."""
from replay_cell import spec,protocol,table,np,Path,sys,json,cells
from collections import defaultdict
import subprocess,csv,gzip,hashlib
from recurrent_frame import checksum

base,previous,exe=map(lambda x:Path(x).resolve(strict=True),sys.argv[1:4])
prefix='Results/2015/'
folder=protocol.parents[1]/prefix
ref=defaultdict(list)
with gzip.open(folder/'Motor-Three-Events.csv.gz','rt') as f:
    for r in csv.DictReader(f):
        ref[int(r['closed']),r['cell'],r['method'],int(r['Hz'])].append(float(r['time_s']))
edges=(150+20*np.arange(93))/1000
sim=Path(sys.argv[4])
for k in (0,1):
    for idx,uid in enumerate(cells):
        a,b=[sim/f'port{2+idx+2*k}-{i}.csv' for i in [1,2]]
        assert a.read_bytes()==b.read_bytes()
        t,v=np.loadtxt(a,delimiter=',').T
        assert np.array_equal(t[np.diff(v,prepend=0)>0],ref[k,uid,'MATLAB',0])
        ref[k,uid,'off',0]=t[np.diff(v,prepend=0)<0]
results=[];events=[];checks=[];durations=[]
def evaluate(hz,k,method,mode,uid,x,z):
    y=np.array(ref[k,uid,'MATLAB',0])
    x=np.array(x)
    assert np.all(np.diff(x)>0) and len(x)>1 and x[0]>=.15
    if mode=='control':
        orig=np.array(ref[k,uid,method,hz])
        assert len(orig)==len(x) and max(abs(orig-x))<1e-12
    z=np.asarray(z)
    off=ref[k,uid,'off',0]
    assert len(z)<=len(x)<=len(z)+1 and np.all(z>x[:len(z)]) and np.all(z[:len(x)-1]<x[1:])
    ok=len(z)==len(off) and len(x)==len(y)
    delta_off=max(abs(z-off))*1000 if ok else ''
    width=z-x[:len(z)]
    target=off-y[:len(off)]
    durations.append([hz,k,method,mode,uid,len(off),len(z),np.mean(target)*1000,np.mean(width)*1000,
                      delta_off,max(abs(width-target))*1000 if ok else ''])
    def cycles(t):return np.diff(np.searchsorted(t,edges))
    delta=cycles(x)-cycles(y)
    n=min(len(x),len(y))
    err=1000*abs(x[:n]-y[:n])
    bad=np.flatnonzero(err>.25)
    j=int(bad[0]) if len(bad) else n
    results.append([hz,k,method,mode,uid,len(y),len(x),err[0],j,
                    j+1 if j<max(len(x),len(y)) else '',sum(delta!=0),sum(delta[:13]!=0),
                    max(err) if len(x)==len(y) else '',np.sqrt(np.mean(err**2)) if len(x)==len(y) else '',
                    max(abs(cycles(x).cumsum()-cycles(y).cumsum())),int(j==len(x)==len(y))])
    events.extend([hz,k,method,mode,uid,i,t,z[i-1] if i<=len(z) else ""] for i,t in enumerate(x,1))

for hz in (8000,16000,32000):
    for k in (0,1):
        for mode in (['control','forward','both','mean'] if k else ['control','forward','mean']):
            key=f'{hz}-{k}-{mode}'
            with np.load(base/(key+'.npz')) as z:raw=dict(z)
            s1,s2=[json.loads((base/f'{key}-{i}/stamp.json').read_text()) for i in [1,2]]
            assert s1==s2 and s1[4]==checksum(raw)
            checks.append([hz,k,mode,*s1[:5],len(s1[5])])
            for uid in cells:
                zone='N'+uid+'.LTZone.'
                a,b=raw[zone+'SwitchOffset'].T
                assert np.array_equal(np.diff(raw[zone+'Output'][:,0],prepend=0),
                                      (a>=0).astype(int)-(b>=0).astype(int))
                assert max(a.max(),b.max())<=1/hz
                evaluate(hz,k,'PulseLib',mode,uid,np.flatnonzero(a>=0)/hz+a[a>=0],np.flatnonzero(b>=0)/hz+b[b>=0])

def solve(hz):
    settings={}
    ticks=[t+i for t in range(15*hz//100,2*hz,hz//50) for i in [0,hz//1000]]
    lines=[]
    for k in [0,1]:
        b=json.loads((previous/f'{min(hz,32000)}-{k}-1/verified.json').read_text())[0]
        assert b['motor_ksi']==.4 and b['return_ksi']==.2*k
        params=[int(v) if type(v)==bool else v for uid in cells for v in spec(b,uid)]
        for idx,name in enumerate(['control','forward','both','cuts','kernel']):
            if (not k and idx==2) or (hz>32000 and idx!=4):continue
            key=f'{k}-{idx}'
            settings[key]=(k,name)
            lines.append(' '.join(map(str,[key,hz,2*hz,len(ticks),idx,*params,*ticks])))
    data=('\n'.join(lines)+'\n').encode()
    (base/f'kernel-{hz}.in').write_bytes(data)
    for rep in [1,2]:
        answer=subprocess.check_output([str(exe)],input=data)
        if rep==1:first=answer
        assert first==answer
        (base/f'kernel-{hz}-{rep}.txt').write_bytes(answer)
    recorded=defaultdict(list)
    finished=[]
    for line in answer.decode().splitlines():
        key,site,level,time=line.split()
        if site=='summary':finished.append(key)
        else:recorded[key,cells[int(site)],level].append(float(time))
    assert finished==list(settings)
    for key,(k,mode) in settings.items():
        for uid in cells:
            evaluate(hz,k,'NArticleNeuron',mode,uid,recorded[key,uid,'1'],recorded[key,uid,'0'])
for hz in (8000,16000,32000,64000,128000):solve(hz)
assert len(results)==104
table(prefix+'Motor-Timing','Hz closed method mode cell sim_count count first_error_ms prefix_025 first_bad different92 different13 max_ms rms_ms max_cumulative_difference pass_all',results)
table(prefix+'Motor-Timing-Repeat','Hz closed mode exe model params trace signals changed',checks)
table(prefix+'Motor-Timing-Widths','Hz closed method mode cell sim_ends ends sim_width_ms width_ms max_off_ms max_width_error_ms',durations)
data='Hz,closed,method,mode,cell,index,on_s,off_s\n'+''.join(','.join(map(str,r))+'\n' for r in events)
(folder/'Motor-Timing-Events.csv.gz').write_bytes(gzip.compress(data.encode(),mtime=0))
print(len(events),hashlib.sha256(exe.read_bytes()).hexdigest())

"""Cross N05 input and return coefficients with a common clock, Fig. 10."""
from replay_cell import spec,protocol,table,np,Path,sys,json,cells
from ceur_windows import rows
from collections import defaultdict
import subprocess,hashlib,gzip,csv

plan=json.loads(protocol.read_text(encoding='utf8'))['batches']
prefix='Results/2015/'
folder=protocol.parents[1]/prefix
base=Path(sys.argv[1])
exe=Path(sys.argv[2]).resolve(strict=True)
reuse='--reuse' in sys.argv
base.mkdir(exist_ok=reuse)
assert list(cells)==['Motor','Renshaw']
rates=(8000,16000,32000)
def request(hz):
    ticks=[t+i for t in range(15*hz//100,2*hz,hz//50) for i in [0,hz//1000]]
    lines=[]
    for i in range(2,11):
        for j in range(21):
            source=next(b for b in plan if b['group']==f'Y2021T200K{int(j>0)}' and b['hz']==[8000])
            b=dict(source,motor_ksi=i/10,return_ksi=j/10)
            params=[int(v) if type(v)==bool else v for uid in cells for v in spec(b,uid)]
            lines.append(' '.join(map(str,[f'{i}-{j}',hz,2*hz,len(ticks),0,*params,*ticks])))
    return ('\n'.join(lines)+'\n').encode()

for hz in rates:
    path=base/f'{hz}.in'
    data=request(hz)
    if not reuse:path.write_bytes(data)
    assert path.read_bytes()==data
    for rep in [1,2]:
        path=base/f'{hz}-{rep}.txt'
        if not reuse:path.write_bytes(subprocess.check_output([str(exe)],input=data))
        reply=path.read_bytes()
        if rep==1:first=reply
        assert first==reply
        print(hz,rep,len(reply),flush=True)

def positions(port):
    return np.array([float(r['x_px']) for r in rows(prefix+'Source-Positions.csv') if r['trace']==port])
x=positions('input')
def windows(t,edges):
    return np.lib.stride_tricks.sliding_window_view(np.diff(np.searchsorted(t,edges)),13)
target=windows(positions('motor'),x)[0]
assert np.array_equal(target,np.arange(13)%2==0)
assert np.min(abs(x[:,None]-positions('motor')))>2
y=positions('motor_open')
ambiguous=np.argwhere(abs(x[:,None]-y)<=2)
assert ambiguous.tolist()==[[2,3],[13,19]]
patterns=[]
for mask in range(4):
    a=x.copy();b=y.copy()
    for bit,(p,q) in enumerate(ambiguous):
        if mask&(1<<bit):
            a[p]+=1;b[q]-=1
    patterns.append(windows(b,a)[0])
assert len(set(map(tuple,patterns)))==4 and patterns[0].sum()==18
prior=defaultdict(list)
with gzip.open(folder/'Motor-Xi-Events.csv.gz','rt') as f:
    for r in csv.DictReader(f):
        prior[int(r['Hz']),round(float(r['xi'])*10),int(r['feedback'])*10].append(
            (r['cell'],r['level'],r['time_s']))
records=[];events=[];common=defaultdict(list)
for hz in rates:
    signals=defaultdict(list)
    finished=[]
    for line in (base/f'{hz}-1.txt').read_text().splitlines():
        key,site,value,t=line.split()
        i,j=map(int,key.split('-'))
        if site=='summary':
            finished.append((i,j))
            continue
        signals[i,j].append((site,value,t))
        events.append([hz,i/10,j/10,site,value,t])
    assert len(set(finished))==len(finished)==189
    for i,j in sorted(signals):
        if j in (0,10):assert signals[i,j]==prior[hz,i,j]
        def spikes(cell):
            return np.array([float(t) for c,v,t in signals[i,j] if c==cell and v=='1'])
        motor=spikes('0')
        assert len(motor) and np.all(np.diff(motor)>0)
        w=windows(motor,(150+20*np.arange(93))/1000)
        assert w.shape==(80,13)
        if j==0:
            initial=motor[0]
            off=w
            continue
        assert motor[0]==initial
        mismatch=(w!=target).sum(axis=1)
        opened=(off!=patterns[0]).sum(axis=1)
        relaxed=(off[:,None,:]!=np.array(patterns)).sum(axis=2).min(axis=1)
        totals=(w.sum(axis=1)==7)&(off.sum(axis=1)==18)
        same=mismatch==0
        both=same&(opened==0)
        possible=same&(relaxed==0)
        common[i,j].append(np.array([totals,same,both,possible]))
        records.append([hz,i/10,j/10,len(motor),len(spikes('1')),min(mismatch),min(opened+mismatch),
                        min(relaxed+mismatch),sum(totals),sum(same),sum(both),sum(possible)])
assert len(records)==540
table(prefix+'Motor-Pair','Hz input_xi return_xi motor renshaw closed_min joint_min relaxed_min totals closed joint relaxed',records)
stable=[]
for (i,j),v in common.items():
    assert len(v)==3
    shared=np.logical_and.reduce(v)
    stable.append([i/10,j/10,*shared.sum(axis=1),*[' '.join(map(str,np.flatnonzero(q)+1)) for q in shared]])
table(prefix+'Motor-Pair-Stable','input_xi return_xi totals closed joint relaxed totals_starts closed_starts joint_starts relaxed_starts',stable)
data='Hz,input_xi,return_xi,cell,level,time_s\n'+''.join(','.join(map(str,r))+'\n' for r in events)
(folder/'Motor-Pair-Events.csv.gz').write_bytes(gzip.compress(data.encode(),mtime=0))
print(len(events),hashlib.sha256(exe.read_bytes()).hexdigest())

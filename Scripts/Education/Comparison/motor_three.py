"""Confirm the N05 diagnostic point in the two UNet pairs and Simulink."""
from recurrent_frame import prepare,protocol,capture,check_input,exe,checksum,late,table,root
import sys,json,csv,gzip
from pathlib import Path
import numpy as np

base=Path(sys.argv[2]).resolve()
batches=json.loads(protocol.read_text(encoding='utf8'))['batches']
rates=[8000,16000,32000]
def config(hz,k):
    src=next(b for b in batches if b['group']==f'Y2021T200K{k}' and b['hz']==[8000])
    return dict(src,group=f'Xi{k}',motor_ksi=.4,return_ksi=.2*k,stop_s=2.,hz=[hz])
if sys.argv[1]=='run':
    if b'NMSDK_EDUCATION_STEPS' not in exe.read_bytes():
        raise ValueError('Set NM_CONSOLE to the research console with trace support')
    base.mkdir(exist_ok=False)
    for hz in rates:
        for k in (0,1):
            b=config(hz,k)
            for i in [1,2]:
                d=base/f'{hz}-{k}-{i}'
                prepare(d,b,hz)
                raw=capture(exe,d,2*hz,in_memory=True)
                assert check_input(raw,b,hz)==93
                digest=checksum(raw)
                if i==1:
                    first=digest
                    np.savez_compressed(base/f'{hz}-{k}.npz',**raw)
                assert digest==first
                (d/'verified.json').write_text(json.dumps([b,digest]))
                print(hz,k,i,flush=True)
    sys.exit()

assert sys.argv[1]=='compare'
sim=Path(sys.argv[3])
prefix='Results/2015/'
folder=root/prefix
assert (sim/'settings1.txt').read_bytes()==(sim/'settings2.txt').read_bytes()
def port(n):
    p,q=[sim/f'port{n}-{i}.csv' for i in [1,2]]
    assert p.read_bytes()==q.read_bytes()
    t,x=np.loadtxt(p,delimiter=',').T
    assert t[0]==0 and t[-1]==2 and np.all(np.diff(t)>=0) and set(x)=={0.,1.}
    return t[np.diff(x,prepend=0)>0],t[np.diff(x,prepend=0)<0]
edges,fall=port(1)
assert len(edges)==93 and max(abs(edges-(150+20*np.arange(93))/1000))<1e-10
assert max(abs(fall-edges-.001))<1e-10
with gzip.open(folder/'Motor-Pair-Events.csv.gz','rt') as f:
    previous=[r for r in csv.DictReader(f) if r['input_xi']=='0.4' and r['level']=='1']
records=[];events=[]
for k in (0,1):
    for index,uid in enumerate(['Motor','Renshaw']):
        m=port(2+2*k+index)[0]
        events.extend([k,uid,'MATLAB',0,j,t] for j,t in enumerate(m,1))
        for hz in rates:
            raw=dict(np.load(base/f'{hz}-{k}.npz'))
            b=config(hz,k)
            for i in [1,2]:
                d=base/f'{hz}-{k}-{i}'
                assert json.loads((d/'verified.json').read_text())==[b,checksum(raw)]
            assert check_input(raw,b,hz)==93
            q=dict(late.inertia.traces(raw,b,hz))[uid]
            start=q['end_s']-1/hz
            flag=q['ref_event']>0
            ref=(start+q['ref_offset_s'])[flag]
            old=[float(r['time_s']) for r in previous if r['cell']==str(index)
                 and int(r['Hz'])==hz and float(r['return_xi'])==k*.2]
            assert len(old)==len(ref) and max(abs(ref-old))<1e-12
            for method,y in [('PulseLib',(start+q['on_s'])[q['on_s']>=0]),('NArticleNeuron',ref)]:
                events.extend([k,uid,method,hz,j,t] for j,t in enumerate(y,1))
                n=min(len(y),len(m))
                error=1000*abs(y[:n]-m[:n])
                bad=np.flatnonzero(error>.25)
                j=bad[0] if len(bad) else n
                def pattern(v):
                    return np.diff(np.searchsorted(v,edges))
                a,z=pattern(m),pattern(y)
                vector=lambda v:' '.join(map(str,v[:13]))
                records.append([k,uid,method,hz,len(m),len(y),error[0],j,
                                j+1 if j<max(len(y),len(m)) else '',sum(a!=z),sum(a[:13]!=z[:13]),
                                vector(a),vector(z)])
table(prefix+'Motor-Three','closed cell method Hz sim_count cpp_count first_error_ms prefix_025 first_bad different92 different13 sim13 cpp13',records)
data='closed,cell,method,Hz,index,time_s\n'+''.join(','.join(map(str,r))+'\n' for r in events)
(folder/'Motor-Three-Events.csv.gz').write_bytes(gzip.compress(data.encode(),mtime=0))

"""Sensitivity of the N05 motor neuron to the input synapse coefficient."""
from replay_cell import spec,protocol,table,np,Path,sys,json,cells
from ceur_windows import rows
import subprocess,hashlib,gzip,csv

plan=json.loads(protocol.read_text(encoding='utf8'))['batches']
def batch(y,k):
    return next(b for b in plan if b['group']==f'Y{y}T200K{k}' and b['hz']==[8000])
for k in (0,1):
    a,b=[batch(y,k) for y in (2015,2021)]
    assert {q for q in a if a[q]!=b[q]}==({'group','motor_ksi','version','folder'} | (set() if k else {'mode'}))
    assert (a['motor_ksi'],b['motor_ksi'])==(1,.2)
assert list(cells)==['Motor','Renshaw']
prefix='Results/2015/'
base=Path(sys.argv[1])
exe=Path(sys.argv[2]).resolve(strict=True)
base.mkdir(exist_ok=False)
targets={port:np.array([int(r['count']) for r in rows(prefix+'Cycle-Raster.csv')
    if r['source']=='Source-Positions' and r['figure']=='10' and r['signal']==port])
    for port in ['motor','motor_open']}
assert [sum(q) for q in targets.values()]==[7,18]
with gzip.open(protocol.parents[1]/prefix/'Frame/Spikes.csv.gz','rt') as fp:
    baseline=[r for r in csv.DictReader(fp) if r['implementation']=='NArticleNeuron'
              and r['cell']=='Motor' and float(r['on_s'])<2]
records=[]
events=[]
for hz in (8000,16000,32000):
    ticks=[t+i for t in range(15*hz//100,2*hz,hz//50) for i in [0,hz//1000]]
    requests=[]
    for i in range(2,11):
        for k in (0,1):
            b=dict(batch(2021,k),motor_ksi=i/10)
            params=[int(v) if type(v)==bool else v for uid in cells for v in spec(b,uid)]
            requests.append(' '.join(map(str,[f'{i}-{k}',hz,2*hz,len(ticks),0,*params,*ticks])))
    data=('\n'.join(requests)+'\n').encode()
    (base/f'{hz}.in').write_bytes(data)
    for rep in [1,2]:
        answer=subprocess.check_output([str(exe)],input=data)
        (base/f'{hz}-{rep}.txt').write_bytes(answer)
        if rep==1:first=answer
        assert first==answer
        print(hz,rep,flush=True)
    lines=[x.split() for x in answer.decode().splitlines()]
    for i in range(2,11):
        matches=[];totals=[]
        for k in (0,1):
            subset=[x[1:] for x in lines if x[0]==f'{i}-{k}']
            assert subset[-1][0]=='summary'
            for site,level,t in subset[:-1]:
                events.append([hz,i/10,k,site,level,t])
            def spikes(site):
                return np.array([float(t) for s,v,t in subset[:-1] if s==site and v=='1'])
            motor=spikes('0')
            ren=spikes('1')
            assert len(motor)>1 and len(ren)>1
            if hz!=16000 and i in (2,10):
                group=f'Y{2021 if i==2 else 2015}T200K{k}'
                old=[float(r['on_s']) for r in baseline if int(r['Hz'])==hz and r['group']==group]
                assert len(motor)==len(old) and max(abs(motor-old))<1e-14
            if k==0:start=motor[0]
            assert start==motor[0]
            edges=np.array(ticks[::2])/hz
            count=np.diff(np.searchsorted(motor,edges))
            windows=np.lib.stride_tricks.sliding_window_view(count,13)
            target=targets['motor' if k else 'motor_open']
            differences=np.sum(windows!=target,axis=1)
            totals.append(windows.sum(axis=1)==sum(target))
            matches.append(differences==0)
            records.append([hz,i/10,k,len(motor),len(ren),1000*(start-edges[0]),
                1/np.mean(np.diff(motor)),len(windows),min(windows.sum(axis=1)),max(windows.sum(axis=1)),
                min(differences),sum(matches[-1])])
        for idx,r in enumerate(records[-2:]):r.extend([sum(matches[0]&matches[1]),sum(totals[idx]),sum(totals[0]&totals[1])])
assert len(records)==54
table(prefix+'Motor-Xi','Hz xi feedback motor renshaw latency_ms frequency_Hz windows min_count max_count min_different matches joint total_matches joint_totals',records)
header='Hz,xi,feedback,cell,level,time_s\n'
raw=header+''.join(','.join(map(str,r))+'\n' for r in events)
(protocol.parents[1]/prefix/'Motor-Xi-Events.csv.gz').write_bytes(gzip.compress(raw.encode(),mtime=0))
print(len(events),hashlib.sha256(exe.read_bytes()).hexdigest())

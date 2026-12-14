"""Validate a schedule through the real UNet pair, then compare with Simulink."""
from native_profile import (configure,drive,sample,decode,check_input,checksum,digest,
                            read,cells,exe,table,Path,np,json,sys)
from recurrent_frame import root
import subprocess,csv,gzip
from collections import defaultdict

base,program,previous,sim=map(lambda x:Path(x).resolve(),sys.argv[1:5])
prefix='Results/2015/'
folder=root/prefix
assert b'NMSDK_EDUCATION_STEPS' in exe.read_bytes()
runs=[];events=[]
for hz in (8000,16000,32000):
    b=json.loads((previous/f'{hz}-1-1/verified.json').read_text())[0]
    assert (b['motor_ksi'],b['return_ksi'],b['stop_s'])==(.4,.2,2.)
    n=2*hz
    for rep in (1,2):
        payload=subprocess.check_output([str(program),str(hz),str(n),'--motor-xi'])
        a=np.loadtxt(payload.splitlines())
        ticks=a[:,0].astype(int)
        assert np.all(np.diff(ticks)>0) and np.array_equal(a[:,0],ticks)
        assert a.shape[1]==8 and ticks[0]>=0 and ticks[-1]<n
        signals={}
        for uid,j in zip(cells,(1,4)):
            x=np.full((n,3),-1.)
            x[ticks,1:]=a[:,j+1:j+3]
            x[:,0]=np.cumsum((x[:,1]>=0).astype(int)-(x[:,2]>=0).astype(int))
            assert np.isin(x[:,0],[0.,1.]).all() and np.array_equal(x[ticks,0],a[:,j])
            decode(x,hz)
            signals[uid]=x
        wave=signals['Renshaw']
        d=base/str(hz)/str(rep)
        if (d/'states.npz').exists():
            assert payload==(d/'seed.txt').read_bytes()
            with np.load(d/'states.npz') as data:q=dict(data)
        else:
            if d.exists():raise FileExistsError(d)
            q=drive(d,b,hz,wave,mean_return=True,mean_forward=True,configure=lambda c:configure(c,'full'),steps=n)
            (d/'seed.txt').write_bytes(payload)
            np.savez_compressed(d/'states.npz',**q)
        assert check_input(q,b,hz)==93
        assert np.array_equal(np.column_stack([q['ReturnLevel.Output'],q['ReturnTimes.Output']]),wave)
        for uid in cells:
            actual=sample(q,uid)
            diff=np.flatnonzero((actual!=signals[uid]).any(axis=1))
            assert len(diff)==0,(uid,hz,len(diff),diff[:4])
            on,off=decode(actual,hz)
            print(hz,rep,uid,len(on),len(off),flush=True)
            if rep==1:
                for i,t in enumerate(on):events.append([hz,uid,i+1,t,off[i] if i<len(off) else ''])
        assert not any(line.startswith(b'E') for line in (d/'console.log').read_bytes().splitlines())
        for name in ['Model_00.xml','Parameters_00.xml']:
            doc=read(d/name)
            for cls,num in [('NPulseChannelProfile',3),('NPulseSynapseProfile',4),('NPulseChannelCascade',6),
                            ('NPulseLTZoneProfile',2)]:
                assert len(doc.findall(f'.//*[@Class="{cls}"]'))==num
        stamp=[hz,rep,n,digest(exe),digest(program),digest(d/'seed.txt'),checksum(q),digest(d/'trace.tsv'),
               checksum({'return':wave}),checksum({'return':sample(q,'Renshaw')})]
        if rep==2:assert stamp[2:]==runs[-1][2:]
        runs.append(stamp)

prior=defaultdict(list)
with gzip.open(folder/'Motor-Timing-Events.csv.gz','rt') as f:
    for r in csv.DictReader(f):
        if r['closed']=='1' and r['mode']=='kernel':
            prior[int(r['Hz']),r['cell']].append((float(r['on_s']),float(r['off_s'])))
def matlab(port):
    p,q=[sim/f'port{port}-{rep}.csv' for rep in [1,2]]
    assert p.read_bytes()==q.read_bytes()
    t,x=np.loadtxt(p,delimiter=',').T
    return np.column_stack([t[np.diff(x,prepend=0)==s] for s in (1,-1)])
edges=matlab(1)[:,0]
assert len(edges)==93 and max(abs(edges-(150+20*np.arange(93))/1000))<1e-10
records=[]
for hz in (8000,16000,32000):
    for uid,port in zip(cells,(4,5)):
        data={'PulseLib':np.array([r[3:] for r in events if r[:2]==[hz,uid]]),
              'Simulink':matlab(port),'Article2022':np.array(prior[hz,uid])}
        for left,right in [('PulseLib','Simulink'),('Article2022','Simulink'),('PulseLib','Article2022')]:
            x,y=data[left],data[right]
            assert x.shape==y.shape
            error=abs(x-y)*1000
            delta=np.diff(np.searchsorted(x[:,0],edges))-np.diff(np.searchsorted(y[:,0],edges))
            records.append([hz,uid,left,right,len(x),*error.max(axis=0),
                            *np.sqrt(np.mean(error**2,axis=0)),np.max(abs(np.diff(x-y,axis=1)))*1000,
                            int((error>.25).sum()),int((delta!=0).sum())])
table(prefix+'Motor-Closure','Hz cell left right impulses max_on_ms max_off_ms rms_on_ms rms_off_ms width_error_ms outside_025 different92',records)
table(prefix+'Motor-Closure-Repeat','Hz repeat steps exe predictor seed arrays trace input_return measured_return',runs)
table(prefix+'Motor-Closure-Events','Hz cell index on_s off_s',events)

# Freeze the verified Renshaw waveform. Only its arrival time changes.
controls=[]
for hz in (8000,16000,32000):
    b=json.loads((previous/f'{hz}-1-1/verified.json').read_text())[0]
    with np.load(base/str(hz)/'1/states.npz') as data:prior=dict(data)
    back=sample(prior,'Renshaw')
    delayed=np.vstack([[0.,-1.,-1.],back[:-1]])
    assert np.array_equal(back[-1],[0.,-1.,-1.])
    for rep in [1,2]:
        d=base/str(hz)/f'delay{rep}'
        if (d/'states.npz').exists():
            with np.load(d/'states.npz') as data:q=dict(data)
        else:
            if d.exists():raise FileExistsError(d)
            q=drive(d,b,hz,delayed,mean_return=True,mean_forward=True,configure=lambda c:configure(c,'full'),steps=2*hz)
            np.savez_compressed(d/'states.npz',**q)
        assert np.array_equal(np.column_stack([q['ReturnLevel.Output'],q['ReturnTimes.Output']]),delayed)
        assert check_input(q,b,hz)==93
        assert all(np.array_equal(q[key],prior[key]) for key in prior if not key.startswith(('NMotor.','NRenshaw.','Return')))
        if rep==1:stamp=checksum(q)
        assert stamp==checksum(q)
        print(hz,rep,'delay',flush=True)
    for uid in cells:
        x=sample(prior,uid)
        y=sample(q,uid)
        on,off=decode(y,hz)
        target=decode(x,hz)
        for tag,r,t in zip(['rise','fall'],target,[on,off]):
            n=min(len(r),len(t))
            delta=abs(t[:n]-r[:n])*1000
            changed=np.flatnonzero(delta>1e-9)
            controls.append([hz,uid,tag,len(r),len(t),changed[0]+1 if len(changed) else '',
                             delta.max() if len(r)==len(t) else '',sum(delta>.25),stamp])
table(prefix+'Motor-Closure-Delay','Hz cell edge original delayed first_changed max_ms indexed_outside_025 arrays_sha256',controls)

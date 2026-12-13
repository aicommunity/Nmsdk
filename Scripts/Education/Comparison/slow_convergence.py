"""Run from Nmsdk root. Modes cpp and compare share one private output folder."""
import csv
import gzip
import hashlib
from pathlib import Path
import shutil
import sys
import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from projects import samples
from run import execute
from slow_probe import attach,extra

rates=(2000,4000,8000,16000,32000)
base=Path(sys.argv[2]).resolve()
out=Path('Docs/Audit/Neuron-Models-Comparison/Results/SlowComparison/Convergence')
if sys.argv[1]=='cpp':
    exe=Path(sys.argv[3]).resolve(strict=True)
    base.mkdir(parents=True)
    (base/'console.sha256').write_text(hashlib.sha256(exe.read_bytes()).hexdigest())
    for hz in rates:
        for i in range(1,5):
            d=base/str(hz)/str(i)
            shutil.copytree(samples/'ModelComparison/SlowComparison',d)
            p=d/'project.ini'
            raw=p.read_bytes()
            assert raw.count(b'>8000<')==2
            raw=raw.replace(b'>8000<',f'>{hz}<'.encode())
            if hz>8000:
                tag=b'<MaxCalculationModelTime>'
                assert raw.count(tag)==1
                raw=raw.replace(tag,b'<FractionalModelTime>1</FractionalModelTime>\n\t\t\t'+tag)
            p.write_bytes(raw)
            if i>2:
                attach(d)
            execute(exe,d,['-s','-t','0.4','-x'],d/'console.log')
            f,=d.rglob('PGenerator.Output.txt')
            u=np.loadtxt(f)
            assert len(u)==hz*2//5 and np.array_equal(np.flatnonzero(np.diff(u[:,2])>0)+1,
                                                      hz//10+np.arange(8)*(hz//25)),(hz,i)
            print(hz,i,flush=True)
    sys.exit()
assert sys.argv[1]=='compare'
out.mkdir(parents=True,exist_ok=True)
m=np.loadtxt(base/'32000/control1.csv',delimiter=',')
assert np.array_equal(m,np.loadtxt(base/'32000/control2.csv',delimiter=','))
assert m.shape==(12801,4) and np.max(abs(m[:,0]-np.arange(12801)/32000))<1e-12
rows=[]
hashes=[]
previous={}


def discrete(hz,u,stage,rest=True):
    # Each stage replaces exactly one aspect of the preceding calculation.
    x,y,r,z=-1.,1.,0.,0.
    result=[]
    dt=1/hz
    for i,pulse in enumerate(u):
        tau=.001 if pulse else .005
        old=r
        r=(pulse+(r-pulse)*np.exp(-dt/tau) if stage>=2 else r+(pulse-r)/(tau*hz))
        k=(pulse+(old-pulse)*np.exp(-dt/(2*tau)) if stage>=3 else r)/2
        q=float(i>0 or (rest and stage>=1))
        before=(x+y)/2
        if stage>=4:
            target=-q/(1+k)
            x=target+(x-target)*np.exp(-dt*(1+k)**2/.1)
        else:
            x+=(-q-(1+k)*x)*(1+k)/(.1*hz)
        y+=(q-y)/(.1*hz)
        v=(x+y)/2
        if stage>=5:
            mid=(v+before)/2
            z=mid+(z-mid)*np.exp(-dt/.005)
        else:
            z+=(v-z)/(.005*hz)
        result.append((v,z))
    return np.array(result)


def filter_drive(x,hz,method):
    z=before=0.
    r=1/(.005*hz)
    a=-np.expm1(-r)
    result=[]
    for after in x:
        if method=='linear':
            z=z+(before-z)*a+(after-before)*(1-a/r)
        elif method=='hold':
            z+=(after-z)*a
        else:
            z+=(after-z)*r
        result.append(z)
        before=after
    return np.array(result)


for hz in rates:
    folder=base/str(hz)
    n=hz*2//5
    def read_trace(key,first):
        trials=[]
        for rep in range(first,5):
            p,=(folder/str(rep)).rglob(key+'.txt')
            a=np.loadtxt(p)
            assert len(a)==n and np.array_equal(a[:,0],np.arange(n))
            assert np.max(abs(a[:,1]-a[:,0]/hz))<1e-12
            hashes.append([hz,rep,key,hashlib.sha256(p.read_bytes()).hexdigest()])
            trials.append(a[:,2:])
        assert all(np.array_equal(a,trials[0]) for a in trials)
        return trials[0]
    u=read_trace('PGenerator.Output',1)[:,0]
    assert np.array_equal(u,(np.arange(n)>=hz//10)&((np.arange(n)-hz//10)%(hz//25)<hz//1000))
    assert not read_trace('NSlow.LTZone.Output',1).any()
    native=read_trace('NSlow.LTZone.OutputPotential',1)[:,0]
    ref=read_trace('Slow.Output',1)
    assert not ref[:,1].any()
    gen,a,b,c,d=[read_trace('.'.join(pair),3)[:,0] for pair in extra]
    v=(a+b+c+d)/2
    t,rho,body,relay=m[32000//hz::32000//hz].T
    assert np.max(abs(t-(1+np.arange(n))/hz))<1e-12
    data={'PulseLib':np.column_stack((v,native)),'NArticleNeuron':np.column_stack((ref[:,0],gen))}
    for stage,name in enumerate(('replay','startup','exact_rho','mid_rho','exact_channel','mid_generator')):
        data[name]=discrete(hz,u,stage)
    assert np.max(abs(data['replay']-data['PulseLib']))<1e-13
    if hz==8000:
        prior=np.loadtxt(out.parent/'Trace.csv.gz',delimiter=',',skiprows=1)
        assert np.array_equal(prior[:,5:9],np.column_stack((v,native,ref[:,0],gen)))
    target=base/('midpoint' if hz==8000 else f'midpoint-{hz}')
    def measured(folder):
        def probe(name):
            paths=[folder/str(i)/'StatisticLog'/(name+'.txt') for i in (1,2)]
            assert paths[0].read_bytes()==paths[1].read_bytes()
            for i,p in enumerate(paths,1):
                hashes.append([hz,folder.name+'-'+str(i),name,hashlib.sha256(p.read_bytes()).hexdigest()])
            arr=np.loadtxt(paths[0])
            assert len(arr)==n and np.array_equal(arr[:,0],np.arange(n))
            assert np.max(abs(arr[:,1]+1/hz-t))<1e-12
            return arr[:,2:]
        assert np.array_equal(probe('PGenerator.Output')[:,0],u)
        assert np.array_equal(probe('Slow.Output'),ref)
        assert np.array_equal(probe('Slow.GeneratorTrace')[:,0],gen)
        assert not probe('NSlow.LTZone.Output').any()
        channels=[probe('.'.join(item))[:,0] for item in extra[1:]]
        return np.column_stack((sum(channels)/2,probe('NSlow.LTZone.OutputPotential')[:,0]))
    pair=measured(target)
    assert np.max(abs(pair-discrete(hz,u,3,False)))<1e-13
    data['PulseLibMidSynapse']=pair
    x=pair[:,0]
    assert np.max(abs(filter_drive(x,hz,'euler')-pair[:,1]))<1e-13
    held=filter_drive(x,hz,'hold')
    linear=filter_drive(x,hz,'linear')
    data['PythonHold']=np.column_stack((x,held))
    data['PythonLinear']=np.column_stack((x,linear))
    actual=measured(base/('linear' if hz==8000 else f'linear-{hz}'))
    assert np.array_equal(actual[:,0],x) and np.max(abs(actual[:,1]-linear))<1e-13
    data['PulseLibMidSynapseLT']=actual
    if hz==8000:
        with (out/'Midpoint.csv.gz').open('wb') as f,gzip.GzipFile(fileobj=f,mode='wb',mtime=0) as stream:
            np.savetxt(stream,np.column_stack((t,pair)),header='end_s,body,generator',comments='',delimiter=',')
    with (out/f'Filter-{hz}.csv.gz').open('wb') as f,gzip.GzipFile(fileobj=f,mode='wb',mtime=0) as stream:
        values=np.column_stack((t,pair,held,linear,actual[:,1]))
        header='end_s,body,generator,python_hold,python_linear,native_linear'
        np.savetxt(stream,values,header=header,comments='',delimiter=',')
    for name,pair in data.items():
        for signal,x,y in zip(('body','generator'),pair.T,(body,relay)):
            err=x-y
            mx=np.max(abs(err))
            key=(name,signal)
            order=np.log2(previous[key]/mx) if key in previous else ''
            previous[key]=mx
            rows.append([hz,1000/hz,name,signal,mx,np.mean(err**2)**.5,max(x)-max(y),
                         t[np.argmax(x)],t[np.argmax(y)],order,mx<=.0005])
    with (out/f'{hz}.csv.gz').open('wb') as f,gzip.GzipFile(fileobj=f,mode='wb',mtime=0) as stream:
        np.savetxt(stream,np.column_stack((t,u,rho,body,relay,v,native,ref[:,0],gen,a,b,c,d)),
                   delimiter=',',header='end_s,input,sim_rho,sim_body,sim_gen,native_body,native_gen,ref_body,ref_gen,exc1,inh1,exc2,inh2',comments='')

for file,columns,items in [
    ('Errors','Hz step_ms implementation signal max_abs_au rms_au peak_delta_au peak_s sim_peak_s order max_abs_within_0p0005',rows),
    ('Repeat','Hz run signal sha256',hashes)]:
    with (out/(file+'.csv')).open('w',newline='') as f:
        csv.writer(f,lineterminator='\n').writerows([columns.split(),*items])

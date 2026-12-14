"""Long N05 treatments for CEUR 2015 Fig. 10. Run C++ configurations sequentially."""
from copy import deepcopy
from campaign import read, setp, root, np, sys, json, Path, exe, table
from inertia import capture, checksum, digest
import recurrent as late
import recurrent2015 as early
import time

protocol=root/'Experiments/Figure10.json'
label='Results/2015/Frame'
out=root/label
specs={2015:early.spec,2021:late.protocol}

def design():
    sources={y:json.loads(p.read_text(encoding='utf-8')) for y,p in specs.items()}
    plan=dict(publication=sources[2015]['publication'],figure=10,
        initial=sources[2015]['initial'],method='PulseLib S4 and NArticleNeuron RK4. Two separate UNet pairs. Level coupling. NPulseGeneratorGrid.',
        input='Rising edge 0.15 s, amplitude 1, duration 0.001 s. The last allowed input edge is strictly earlier than stop_s.',
        origin={'20':'50 Hz in caption','34.5':'original raster, 69 samples of 0.5 ms','35':'control using 70 samples of 0.5 ms'},
        measurement='From actual first input to stop_s exclusive. Equal event counts, 0.25 ms first latency, 1% inverse mean interspike interval. Also compare all events separately and counts within source frame. No alignment of output spikes.',
        signals='Recorded grid input, native and reference pulse levels, offsets, membrane and generator states, synaptic and ionic signals. Potentials dimensionless.',
        versions={y:{key:q[key] for key in ['source','revision','derivation']} for y,q in sources.items()},batches=[])
    for hz in [8000,32000]:
        for p,mode in [(34.5,'T345'),(35,'T350'),(20,'50')]:
            for y,q in sources.items():
                for src in q['batches']:
                    if src['period_ms']!=(20 if p==20 else 35):continue
                    b=deepcopy(src)
                    k=b['return_ksi']
                    tag='old' if y==2015 else 'new'
                    b.update(group=f'Y{y}T{int(10*p)}K{k}',version=y,stop_s=14.5,period_ms=p,
                             frequency=1000/p,hz=[hz],repeat=2,origin=plan['origin'][str(p)],
                             folder=tag+('long' if p==20 else 'half'),
                             mode='B_'+mode+('_open' if y==2021 and k==0 else '')+'_long')
                    for c in b['cases']:c['stimulus']['frequency']=1000/p
                    plan['batches'].append(b)
    assert len(plan['batches'])==30
    protocol.write_bytes((json.dumps(plan,indent=2,ensure_ascii=False)+'\n').encode())

def prepare(folder,b,hz):
    late.legacy.prepare(folder,b,hz)
    tree=read(folder/'Model_00.xml')
    late.midpoint.configure(tree,b,hz,4)
    gen=tree.find('Model/Components/PGenerator')
    gen.set('Class','NPulseGeneratorGrid')
    setp(gen,Delay=b['cases'][0]['stimulus']['start'])
    late.midpoint.store_pair(tree,folder)

def check_input(data,b,hz):
    x=data['PGenerator.Output'][:,0]
    assert set(np.unique(x))=={0.,1.}
    rise=np.flatnonzero(np.diff(x,prepend=0)>0)
    fall=np.flatnonzero(np.diff(x,prepend=0)<0)
    period=round(hz*b['period_ms']/1000)
    expected=np.arange(round(.15*hz),len(x),period)
    assert np.array_equal(rise,expected),(b['group'],hz,len(rise),rise[:3],expected[:3])
    assert np.array_equal(fall,rise+hz//1000)
    return len(rise)

def run(base):
    out.mkdir(exist_ok=True,parents=True)
    records=[]
    sha=digest(exe)
    for b in json.loads(protocol.read_text(encoding='utf-8'))['batches']:
        hz,=b['hz']
        group=b['group']
        dest=base/group
        for rep in [1,2]:
            start=time.monotonic()
            d=dest/f'{hz}-{rep}'
            marker=d/'done.json'
            archive=dest/f'{hz}.npz'
            if marker.exists():
                info=json.loads(marker.read_text())
                assert info['batch']==b and info['sha256']==sha
                assert archive.exists() and digest(d/'trace.tsv')==info['trace']
            else:
                if d.exists():raise FileExistsError(d)
                prepare(d,b,hz)
                raw=capture(exe,d,round(hz*b['stop_s']),in_memory=True)
                pulses=check_input(raw,b,hz)
                info=dict(batch=b,sha256=sha,trace=digest(d/'trace.tsv'),data=checksum(raw),inputs=pulses,
                          model=digest(d/'Model_00.xml'),params=digest(d/'Parameters_00.xml'))
                if rep==1:
                    np.savez_compressed(archive,**raw)
                    with np.load(archive) as stored:assert checksum(stored)==info['data']
                del raw
                marker.write_text(json.dumps(info))
            if rep==1:first=info
            else:assert first==info,(first,info)
            records.append([group,hz,rep,info['inputs'],info['data'],info['trace'],info['model'],info['params'],sha])
            print(group,hz,rep,info['inputs'],round(time.monotonic()-start,2),flush=True)
        table(label+'/Repeat','group Hz repeat inputs numeric_sha256 trace_sha256 model_sha256 parameters_sha256 console_sha256',records)

if __name__=='__main__':
    if sys.argv[1]=='design':design()
    else:run(Path(sys.argv[1]).resolve())

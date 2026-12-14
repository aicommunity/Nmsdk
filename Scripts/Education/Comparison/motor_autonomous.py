"""Determine N05 return from UNet alone, starting with ordinary direct links."""
from native_profile import configure,drive,sample,decode,check_input,checksum,digest,cells,exe,table,Path,np,json,sys
from native_edges import prepare_case,capture,read,late,protocol
import csv

base=Path(sys.argv[1]).resolve()
assert b'NMSDK_EDUCATION_STEPS' in exe.read_bytes()
binary=digest(exe)
src=next(x for x in json.loads(protocol.read_text(encoding='utf8'))['batches']
         if x['group']=='Y2021T200K1' and x['hz']==[8000])
folder=protocol.parents[1]/'Results/2015'
results=[];events=[]
full='--full' in sys.argv
stop=2. if full else .42
name='Results/2015/Motor-Autonomous'+('-Full' if full else '')
for hz in (8000,16000,32000):
    n=round(hz*stop)
    plan=dict(src,hz=[hz],stop_s=stop,motor_ksi=.4,return_ksi=.2)
    wave=None
    def step(tag,wave):
        d=base/str(hz)/tag
        marker=d/'done.json'
        if marker.exists():
            with np.load(d/'states.npz') as data:q=dict(data)
        else:
            if d.exists():raise FileExistsError(d)
            if wave is None:
                prepare_case(d,plan,hz,'mean')
                tree=read(d/'Model_00.xml')
                configure(tree.find('Model/Components'),'full')
                late.midpoint.store_pair(tree,d)
                q=capture(exe,d,n,in_memory=True)
            else:
                q=drive(d,plan,hz,wave,mean_return=True,mean_forward=True,
                        configure=lambda c:configure(c,'full'),steps=n)
            np.savez_compressed(d/'states.npz',**q)
        assert check_input(q,plan,hz)==(93 if full else 14)
        assert not any(line.startswith(b'E') for line in (d/'console.log').read_bytes().splitlines())
        for uid in cells:decode(sample(q,uid),hz)
        result=sample(q,'Renshaw')
        if wave is not None:
            assert np.array_equal(wave,np.column_stack([q['ReturnLevel.Output'],q['ReturnTimes.Output']]))
            changed=np.flatnonzero((result!=wave).any(axis=1))
        else:changed=[]
        row=[hz,tag,len(changed) if wave is not None else '',int(changed[0]) if len(changed) else '',
             checksum({'return':wave}) if wave is not None else '',checksum({'return':result}),
             checksum(q),digest(d/'trace.tsv'),binary,digest(d/'Model_00.xml'),digest(d/'Parameters_00.xml')]
        if marker.exists():assert row==json.loads(marker.read_text())
        else:marker.write_text(json.dumps(row))
        results.append(row)
        print(hz,tag,*row[2:4],flush=True)
        return result,q
    wave,q=step('direct',None)
    seen=set()
    for i in range(1,81):
        stamp=results[-1][5]
        if stamp in seen:raise RuntimeError('return cycle')
        seen.add(stamp)
        wave,q=step(str(i),wave)
        if results[-1][2]==0:break
    else:raise RuntimeError('no convergence')
    wave,q=step('repeat',wave)
    assert results[-1][2:9]==results[-2][2:9]
    for uid in cells:
        on,off=decode(sample(q,uid),hz)
        for j,t in enumerate(on):events.append([hz,uid,j+1,t,off[j] if j<len(off) else ''])
# Only now read the independent results for comparison.
with (folder/'Motor-Closure-Events.csv').open(encoding='utf-8-sig') as f:
    control=[[int(r['Hz']),r['cell'],int(r['index']),float(r['on_s']),float(r['off_s']) if float(r['off_s'])<stop else '']
             for r in csv.DictReader(f) if float(r['on_s'])<stop]
assert events==control
table(name,'Hz step changes first_index input_return output_return arrays trace exe model parameters',results)
table(name+'-Events','Hz cell index on_s off_s',events)

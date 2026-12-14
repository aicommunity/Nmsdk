"""Sensitivity only. Keep the N02 cells and change one pulse width at a time."""
from inertia import prepare, run, protocol, root, Path, json, np, sys, table, read, setp, midpoint

out=root/'Results/2015/Width'
spec=root/'Experiments/Figure7-Width.json'

def setup():
    base=json.loads(protocol.read_text())
    source=next(b for b in base['batches'] if b['group']=='SizeD3')
    base['batches']=[]
    base['origin']='N02 Inertia.json SizeD3, isolated distal input. Width is a sensitivity variable. Only 1 ms is the original stimulus.'
    for ticks in [8,4,5,6,7,9,10,11,12]:
        b=json.loads(json.dumps(source))
        b.update(group=f'Width{ticks}',hz=[8000,16000],mode='width')
        for c in b['cases']:
            c['stimulus']['width']=ticks/8000
        base['batches'].append(b)
    spec.write_text(json.dumps(base,indent=2)+'\n')

def build(d,b,hz):
    prepare(d,b,hz)
    tree=read(d/'Model_00.xml')
    setp(tree.find('Model/Components/PGenerator'),PulseLength=b['cases'][0]['stimulus']['width'],
         Delay=.5-.1/hz)
    midpoint.store_pair(tree,d)
    p=d/'project.ini'
    tag=b'<MaxCalculationModelTime>'
    data=p.read_bytes()
    assert data.count(tag)==1 and b'FractionalModelTime' not in data
    p.write_bytes(data.replace(tag,b'<FractionalModelTime>1</FractionalModelTime>'+tag))

def check(raw,b,hz):
    from inertia import traces
    u=raw['PGenerator.Output'][:,0]
    start=hz//2
    n=round(b['cases'][0]['stimulus']['width']*hz)
    assert np.array_equal(u.nonzero()[0],np.arange(start,start+n)),(start,n,u.nonzero())
    assert max(u)==min(u[u!=0])==1
    yield from traces(raw,b,hz)

if __name__=='__main__':
    setup()
    run(Path(sys.argv[1]),spec,out,build,check)

def report():
    target=json.loads((root/'Experiments/size-2015.json').read_text())['figure7b_counts']
    results=[]
    for b in json.loads(spec.read_text())['batches']:
        group=b['group']
        for hz in b['hz']:
            for c,count in zip(b['cases'],target,strict=True):
                uid=c['id']
                width=1000*c['stimulus']['width']
                with np.load(out/f'{group}-{uid}-{hz}.npz') as x:
                    t=x['end_s']-1/hz-.5
                    if width==1 and hz==8000:
                        with np.load(root/f'Results/Inertia/SizeD3-{uid}-8000.npz') as old:
                            assert set(x)==set(old) and all(np.array_equal(x[k],old[k]) for k in old)
                    a=x['on_s']>=0
                    r=x['ref_event']>0
                    native=1000*(t[a]+x['on_s'][a])
                    ref=1000*(t[r]+x['ref_offset_s'][r])
                    assert min(native[0],ref[0])>0 and max(native[-1],ref[-1])<250
                    results.append([width,hz,uid,count,len(native),len(ref),native[0],ref[0],
                                    native[-1],ref[-1],np.max(abs(native-ref)) if len(native)==len(ref) else '',
                                    ';'.join(map(str,native)),';'.join(map(str,ref))])
    table('Results/2015/Width/Comparison',
          'width_ms Hz cell figure7b native_count ref_count native_first_ms ref_first_ms '
          'native_last_ms ref_last_ms max_edge_error_ms native_ms ref_ms',results)

if __name__=='__main__':
    report()

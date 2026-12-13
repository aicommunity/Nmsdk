"""Factor the six distinct numerical settings of the registered Bio and Bio2 cells."""
from itertools import product
from bio2_matrix import rates, folder, output, raw, experiment
from campaign import assemble, exe, root, np, sys, Path, table, hashlib, csv, read, setp, execute
from buffered import capture
from project_controls import flatten, batch, deepcopy
from midpoint import store_pair

protocol=experiment['factorial']
fields=protocol['columns']
grid=[''.join(x) for x in product('01',repeat=len(fields))]
controls={'B000000':'000000','B111111':'111111'}
families=protocol['profiles']


def paths(field):
    if field=='FeedbackGain':return ['Soma1.'+field]
    if field=='ThresholdOff':return ['LTZone.'+field]
    return ['Soma1.'+side+'Channel.'+field for side in ('Exc','Inh')]


def settings():
    with (root/'Experiments'/protocol['source']).open(encoding='utf-8-sig') as f:
        rows=list(csv.DictReader(f))
    a,b=[{r['path']:r['value'] for r in rows if r['family']==name and r['profile']=='C0'} for name in families]
    assert set(a)==set(b)
    changed={k for k in a if a[k]!=b[k] and not k.endswith(('Class','ClassName'))}
    assert changed=={p for field in fields for p in paths(field)}
    for field in fields:
        for src in [a,b]:
            assert len({src[p] for p in paths(field)})==1
    return a,b


def configure(d,hz):
    case=next(c for c in batch['cases'] if c['id']=='CSNM')
    assemble(d,'BioFactory',hz,[case],series='C0',reference=False)
    doc=read(d/'Model_00.xml')
    data=settings()
    comp=doc.find('Model/Components')
    base=comp.find('NCSNM')
    comp.remove(base)
    links=doc.find('Model/Links')
    patterns=list(links)
    for edge in patterns:links.remove(edge)
    pulse=next(e for e in patterns if e.findtext('Item')=='PGenerator')
    links.append(pulse)
    target=next(t for t in pulse.findall('Connector') if t.text.startswith('NCSNM.'))
    pulse.remove(target)
    for i,tag in enumerate(['A'+bits for bits in grid]+list(controls)):
        cell=deepcopy(base)
        cell.tag=tag
        setp(cell,Coord=f'18 {4+i*8} 1')
        if tag in controls:
            for key,cls in data[1].items():
                if key.split('.')[-1]!='Class':continue
                node=cell
                for part in key.split('.')[:-1]:node=node.find('Components/'+part)
                node.set('Class',cls)
        for field,bit in zip(fields,tag[1:]):
            for p in paths(field):
                node=cell
                for part in p.split('.')[:-1]:node=node.find('Components/'+part)
                setp(node,**{field:float(data[int(bit)][p])})
        comp.insert(len(comp)-1,cell)
        syn=deepcopy(target)
        syn.text=tag+syn.text[5:]
        pulse.append(syn)
        for e in patterns:
            if e is pulse:continue
            item=deepcopy(e)
            for x in item:
                if x.text.startswith('NCSNM.'):x.text=tag+x.text[5:]
            links.append(item)
    links.set('Size',str(len(links)))
    comp.set('Size',str(len(comp)))
    store_pair(doc,d)
    p=d/'project.ini'
    tag=b'<MaxCalculationModelTime>'
    buf=p.read_bytes()
    assert buf.count(tag)==1 and b'FractionalModelTime' not in buf
    p.write_bytes(buf.replace(tag,b'<FractionalModelTime>1</FractionalModelTime>'+tag))


def readback(d,hz):
    execute(exe,d,['-s','-t','0.001','-S','-x'],d/'save.log')
    ab=settings()
    for filename in ['Model_00.xml','Parameters_00.xml']:
        comp=read(d/filename).find('Model/Components')
        for tag in ['A'+b for b in grid]+list(controls):
            cell=flatten(comp.find(tag))
            expected=ab[int(tag[0]=='B')].copy()
            expected.pop('Driven')
            for field,bit in zip(fields,tag[1:]):
                for p in paths(field):expected[p]=ab[int(bit)][p]
            assert cell==expected,(tag,set(cell.items())^set(expected.items()))


def measure(hz,data):
    stim=data['PGenerator.Output'].ravel()
    expected=np.zeros(round(protocol['duration_s']*hz))
    for k in [hz//10,3*hz//10]:expected[k:k+hz//1000]=1.
    assert np.array_equal(stim,expected)
    t=(np.arange(len(stim))+1-hz//10)*1000/hz
    traces={'input':stim}
    for tag in ['A'+bits for bits in grid]+list(controls):
        zone=tag+'.LTZone.'
        traces[tag]=np.column_stack([data[zone+'OutputPotential'],data[zone+'Output']])
    for tag,bits in controls.items():
        assert np.array_equal(traces[tag],traces['A'+bits]),tag
    if hz<=8000:
        for name,bits in zip(families,['000000','111111']):
            with np.load(root/f'Results/ProjectControls/{name}-{hz}.npz') as prev:
                assert np.array_equal(prev['pulse'][:,2],stim)
                assert np.array_equal(prev['C0'],traces['A'+bits]),(hz,bits)
    return t,traces


def main(base):
    output.mkdir(exist_ok=True,parents=True)
    records=[]
    version=hashlib.sha256(exe.read_bytes()).hexdigest()
    a,b=settings()
    for hz in rates:
        for trial in [1,2]:
            d=base/str(hz)/str(trial)
            marker=d/'verified'
            if marker.exists():
                assert marker.read_text()==version
                x=raw(d)
            else:
                configure(d,hz)
                x=capture(exe,d,round(protocol['duration_s']*hz),in_memory=True)
                readback(d,hz)
            t,traces=measure(hz,x)
            if trial==1:first=traces
            else:
                for k,v in traces.items():assert v.tobytes()==first[k].tobytes()
            if not marker.exists():marker.write_text(version)
            print(hz,trial,flush=True)
        np.savez_compressed(output/f'Factory-{hz}.npz',**traces)
        for tag,v in traces.items():
            if tag=='input':continue
            high=v[:,1]>0
            on=t[high & ~np.r_[False,high[:-1]]]
            events=on[on>0]
            levels=[[a,b][int(bit)][paths(field)[0]] for field,bit in zip(fields,tag[1:])]
            win=(t>=5)&(t<=100)
            records.append([hz,tag,*levels,sum(on<=0),len(events),sum(high[t>0])*1000/hz,
                events[0] if len(events) else None,v[win,0].max(),';'.join(map(str,events)),
                hashlib.sha256(v.tobytes()).hexdigest(),version])
    table(folder+'/Factory','Hz tag '+' '.join(fields)+' pre count high_ms first_ms peak_au events_ms both_sha256 console_sha256',records)


if __name__=='__main__':
    main(Path(sys.argv[1]).resolve())

"""Observe each soma channel and the reference generator on the FF grid."""
from inertia import prepare, traces, run, root, Path, sys, read, midpoint, xml
import numpy as np
import json

grid=root/'Results/N02-frequency/Grid64'
dest=grid/'Body'

def keys(c):
    return [f"N{c['id']}.Soma{i}.{sign}Channel" for i in range(1,c['Ns']+1) for sign in ('Exc','Inh')]

def setup(d,b,hz):
    prepare(d,b,hz)
    tree=read(d/'Model_00.xml')
    links=tree.find('Model/Links')
    for c in b['cases']:
        for name,prop in [(c['id'],'GeneratorTrace')]+[(k,'Output') for k in keys(c)]:
            row=xml.SubElement(links,'elem',Type='ULink')
            xml.SubElement(row,'Item',Type='ULinkSide',Name=prop,Index='-1').text=name
            xml.SubElement(row,'Connector',Type='ULinkSide',Name='InputMatrixData',Index='-1').text='Recorder'
    midpoint.store_pair(tree,d)

def checked(raw,b,hz):
    for c,(uid,data) in zip(b['cases'],traces(raw,b,hz),strict=True):
        assert c['id']==uid
        prior=grid if hz==64000 else root/'Model-History/Timing'
        with np.load(prior/f"{b['group']}-{uid}-{hz}.npz") as baseline:
            assert set(data)==set(baseline)
            for k,v in data.items(): assert np.array_equal(v,baseline[k]),(uid,k)
        yield uid,dict(channels=np.column_stack([raw[k+'.Output'][:,0] for k in keys(c)]),
                       ref_filter=raw[uid+'.GeneratorTrace'][:,0])

if __name__=='__main__':
    spec=grid/'Grid.json'
    target=dest
    if sys.argv[2:]==['fine']:
        target=dest/'Fine'
        target.mkdir(parents=True,exist_ok=True)
        s=json.loads(spec.read_text())
        b,=[x for x in s['batches'] if x['group']=='FF50']
        b.update(hz=[128000,256000],cases=[c for c in b['cases'] if c['id']=='L2P4'])
        s.update(batches=[b])
        spec=target/'Grid.json'
        spec.write_text(json.dumps(s,indent=2)+chr(10),encoding='utf8')
    run(Path(sys.argv[1]).resolve(),spec,target,setup,checked)

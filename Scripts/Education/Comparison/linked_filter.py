"""One-factor control. Change only the low-threshold zone of the two UNet pairs."""
from linked_grid import (root, inertia, oscillation, json, np, Path, read, base, out, table, anchors,
                         signal, checksum, check, metrics, events, relay_events, sys)
from native import setp

def prepare(d,b,hz):
    oscillation.prepare(d,b,hz)
    doc=inertia.read(d/'Model_00.xml')
    for cell in b['cases']:
        obj=doc.find('Model/Components/N'+cell['id'])
        setp(obj,LTZoneClassName='NPulseLTZoneProfile')
        obj.find('Components/LTZone').set('Class','NPulseLTZoneProfile')
    oscillation.midpoint.store_pair(doc,d)

def run(work):
    spec=json.loads((out/'Pairs.json').read_text())
    spec['batches'][0]['hz']=[32000,128000]
    spec.update(control='Only replace NPulseLTZoneMidpoint with NPulseLTZoneProfile in PulseLib. Sampled links unchanged.')
    path=out/'Filter.json'
    path.write_text(json.dumps(spec,indent=2)+'\n')
    inertia.run(work,path,out/'Filter',prepare,oscillation.traces)

def compare():
    records=[]
    for r in anchors():
        if r['group']!='Pairs':continue
        c=r['case']
        t,y=signal(r,3)
        y/=int(r['Ns'])
        mat=events(*signal(r,1))
        for hz in [32000,128000]:
            name=f'Pairs-{c}-{hz}.npz'
            for folder,label in [(oscillation.out,'midpoint'),(out/'Filter','profile')]:
                with np.load(folder/name) as d:
                    checks=[x['numeric_sha256'] for x in read((folder.relative_to(root)/'Repeat').as_posix())
                            if x['cell']==c and x['Hz']==str(hz)]
                    check(checks==[checksum(d)]*2,(folder,name))
                    if label=='midpoint':prior={k:d[k] for k in d if k.startswith('ref_') or k=='input'}
                    else:check(all(np.array_equal(v,d[k]) for k,v in prior.items()),name)
                    a=relay_events(d,hz)[0]
                    grid=np.r_[0,d['end_s']]
                    v=d['body_au']
                    gap=1000*max(abs(mat-a)) if len(a)==len(mat) else None
                    records.append([c,hz,label,len(mat),len(a),gap,*metrics(t,y,grid,np.r_[0,v])])
            with np.load(out/f'Edges-{hz}.npz') as data:
                from native_forced import decode
                a=decode(data[c],hz)[0]
                check(len(a)==len(mat),c)
                records.append([c,hz,'profile_edges',len(mat),len(a),1000*max(abs(mat-a)),
                                *metrics(t,y,grid,np.r_[0,data[c+'Body']])])
    return records

if __name__=='__main__':
    if len(sys.argv)==2:run(Path(sys.argv[1]).resolve())
    table(base+'Filter','cell Hz native matlab_count native_count event_ms maximum_au at_ms first_over_ms rms_cpp_au peak_delta_au peak_left_ms peak_right_ms max_left_grid_au max_right_grid_au',compare())

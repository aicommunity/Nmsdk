"""Compare registered Bio2 cells in the S4 matrix with archived Bio traces."""
from midpoint import (batches, assemble, read, configure, store_pair, capture, root, np,
                      Path, hashlib, json, table, sys)
from campaign import exe
import os, csv

folder='Results/Bio2'
output=root/folder
experiment=json.loads((root/'Experiments/Bio2.json').read_text(encoding='utf-8'))
rates=experiment['frequencies_Hz']
assert experiment['repeat']==2 and experiment['matrix']['stage']==4


def prepare(d,b,hz,bio2):
    assemble(d,b['group'],hz,b['cases'],'C2',bio2=bio2)
    tree=read(d/'Model_00.xml')
    configure(tree,b,hz,experiment['matrix']['stage'],align_delay=True)
    store_pair(tree,d)


def run(d,b,hz):
    prepare(d,b,hz,True)
    os.environ['NMSDK_EDUCATION_ORDER']=str(d/'order.tsv')
    return capture(exe,d,round(hz*b['stop_s']),in_memory=True)

def raw(d):
    with (d/'trace.tsv').open(encoding='ascii') as f:
        names=f.readline().strip().split('\t')
        first=f.readline().strip().split('\t')
    widths=np.cumsum([0]+[len(s.split()) for s in first])
    values=np.loadtxt(d/'trace.tsv',skiprows=1,ndmin=2)
    assert widths[-1]==values.shape[1] and len(names)==len(first)
    return {name:values[:,widths[i]:widths[i+1]] for i,name in enumerate(names)}


def collect(b,hz,d,x):
    records=[]
    with (d/'order.tsv').open() as f:
        order=list(csv.DictReader(f,delimiter='\t'))
    assert len(order)==2*len(b['cases'])
    for c in b['cases']:
        uid=c['id']
        name='N'+uid
        zone=name+'.LTZone.'
        expected=['Dendrite1_'+str(q) for q in range(c['Nd'],0,-1)]+['Soma'+str(i+1) for i in range(c['Ns'])]
        stages=[r for r in order if r['neuron']==name]
        assert [r['stage'] for r in stages]==['Reset','CopyBuild']
        assert all(r['mode']=='2' and r['membranes'].split()==expected for r in stages)
        assert stages[0]['children']==stages[1]['children']
        v=x[zone+'OutputPotential']
        level=x[zone+'Output']
        pulse=x['PGenerator.Output']
        offset=x[zone+'SwitchOffset'] if c['Mode']!=2 else np.full((len(level),2),-1.)
        data=np.column_stack([pulse,v,level,x[uid+'.Output'][:,:3],offset])
        assert data.shape==(round(b['stop_s']*hz),8) and np.isfinite(data).all()
        group=b['group']
        src=root/f'Results/Midpoint/S4/{group}-{uid}-{hz}.csv.gz'
        orig=np.loadtxt(src,delimiter=',',skiprows=1)
        assert np.array_equal(orig[:,0],(x['tick'].ravel()+1)/hz)
        assert np.array_equal(orig[:,2:],data),(group,uid,hz,np.max(abs(orig[:,2:]-data),axis=0))
        records.append([group,uid,hz,'IaF' if c['Mode']==2 else 'Bio2',stages[0]['membranes'],
                        len(data),hashlib.sha256(data.tobytes()).hexdigest(),src.name])
    return records


def matrix(base):
    output.mkdir(exist_ok=True,parents=True)
    records=[]
    binary=hashlib.sha256(exe.read_bytes()).hexdigest()
    for hz in rates:
        for b in batches:
            for trial in (1,2):
                d=base/str(hz)/b['group']/str(trial)
                marker=d/'verified'
                if marker.exists():
                    assert marker.read_text()==binary
                    x=raw(d)
                else:
                    x=run(d,b,hz)
                rows=collect(b,hz,d,x)
                if trial==1:first=rows
                else:assert first==rows
                if not marker.exists():marker.write_text(binary)
                records.extend([*r,trial,binary] for r in rows)
            print(hz,b['group'],flush=True)
    assert len(records)==360 and hashlib.sha256(exe.read_bytes()).hexdigest()==binary
    table(folder+'/Repeat','group case Hz family membranes samples data_sha256 source trial console_sha256',records)


if __name__=='__main__':
    matrix(Path(sys.argv[1]).resolve())

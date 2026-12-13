"""Replay both fronts of each measured afferent pulse into two independent UNet paths."""
from coupling import *
import coupling
import hashlib

dest=root/'Results/NEU12'
plan=root/'Experiments/NEU12.json'
def design(base):
    spec=json.loads(coupling.protocol.read_text())
    original=spec['batches'][0]
    spec.update(batches=[],stimulus='N03 Afferent1 port 1 in derived MATLAB experiment. Round each measured edge to nearest tick. No inhibitory pulses.',
        signals='N02 Multistate Membrane Cell from NEU12 controls. Compare port 1 relay, port 3 mean of both dendritic sections. Input from MATLAB, no plant model.')
    for level in [25,50,100]:
        b=deepcopy(original)
        mode=f'Aff_{level:03d}_fine'
        src=base/'aff2'/'015'
        with (src/'ports.csv').open(encoding='utf-8-sig') as f:
            key,=[r['key'] for r in csv.DictReader(f) if r['block'].endswith('/Afferent1') and r['port']=='1']
        f=src/(mode+'_0_1')/(key+'.csv')
        assert f.read_bytes()==(src/(mode+'_0_2')/f.name).read_bytes()
        t,y=np.loadtxt(f,delimiter=',').T
        edges=t[1:][np.diff(y)!=0]
        assert set(y)=={0.,1.} and y[0]==y[-1]==0 and len(edges)>0
        b.update(group='NEU12_'+str(level),mode=mode,stop_s=3.2,fronts_s=edges.tolist(),source_sha256=hashlib.sha256(f.read_bytes()).hexdigest(),
                 input_level=level/1000,step_s=[.2,1.2],hz=[8000,16000,32000])
        c=b['cases'][0]
        c.pop('second_s')
        c['stimulus']=dict(start=float(edges[0]),amplitude=1.,frequency=.05,width=.001)
        spec['batches'].append(b)
    plan.write_bytes((json.dumps(spec,indent=2)+'\n').encode())

def schedule(b,hz):
    edges=np.rint(np.array(b['fronts_s'])*hz).astype(int)
    assert np.all(np.diff(edges)>0)
    return edges

def setup(d,b,hz):
    prepare(d,b,hz)
    tree=read(d/'Model_00.xml')
    comp=tree.find('Model/Components')
    comp.remove(comp.find('PGenerator'))
    ini=d/'Afferent.ini'
    lines=['[0]\nValue={0}\n']
    for i,tick in enumerate(schedule(b,hz)):
        lines.append(f'[{(tick+.5)/hz:.17g}]\nValue={{{1-i%2}}}\n')
    lines.append('[4]\nValue={0}\n')
    ini.write_text(''.join(lines),encoding='ascii')
    gen=xml.Element('PGenerator',Class='NFileGenerator')
    params=xml.SubElement(gen,'Parameters')
    setp(gen,FileName=ini.resolve().as_posix(),Activity=True)
    params.find('FileName').set('Type','s')
    comp.insert(0,gen)
    setp(comp.find('Second'),Amplitude=0.)
    midpoint.store_pair(tree,d)

def collect(raw,b,hz):
    uid,d=next(inertia.traces(raw,b,hz))
    assert np.array_equal(np.flatnonzero(np.diff(d['input'],prepend=0)),schedule(b,hz))
    assert set(d['input'])=={0.,1.} and not np.any(raw['Second.Output'])
    d.update(ref_level=raw[uid+'.Signal'][:,0],ref_channels=raw[uid+'.Channels'],
             channels=np.column_stack([raw['NMulti.'+tag+'.'+kind+'Channel.Output'][:,0]
                     for kind in ('Exc','Inh') for tag in ('Dendrite1_2','Dendrite1_1','Soma1')]))
    for pre in ('','ref_'):
        d[pre+'distal_au']=.5*d[pre+'channels'][:,[0,1,3,4]].sum(axis=1)
    yield uid,d

if __name__=='__main__':
    design(Path(sys.argv[1]))
    target=dest/'Corrected' if '--corrected' in sys.argv else dest
    inertia.run(Path(sys.argv[2]).resolve(),plan,target,setup,collect)

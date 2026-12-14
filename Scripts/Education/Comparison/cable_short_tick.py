"""One-factor control for historical channels with no internal time step."""
from cable_historical import prepare,channels,read,Path,capture,table,root,target,samples,sys,np,hashlib
from native import setp,save
from collections import defaultdict
from unittest.mock import patch
import os,csv

def cases():
    result=defaultdict(list)
    with (root/target/'Historical.csv').open(encoding='utf-8-sig') as f:
        for r in csv.DictReader(f):
            if r['active']==r['valid_grid']=='True' and not float(r['new_range_au']):
                result[r['project']].append(r['path'])
    assert len(result)==4 and sum(map(len,result.values()))==6
    return result

def run(exe,work):
    work.mkdir()
    folder=root/target/'ShortTick'
    folder.mkdir(exist_ok=True)
    records=[]
    for name,keys in cases().items():
        src=samples/'CableModel'/name
        for key in keys:
            ident=name+'-'+key.split('.')[0]
            for state in [0,1]:
                for trial in [1,2]:
                    d=work/ident/str(state)/str(trial)
                    prepare(src,d,{key:None})
                    if state:
                        for f in ['Model_00.xml','Parameters_00.xml']:
                            doc=read(d/f)
                            setp(doc.find('Model/Components/'+key.replace('.','/Components/')),ContinuousCable=True)
                            save(d/f,doc)
                    with patch.dict(os.environ,NMSDK_EDUCATION_CABLE_STATE='1'):
                        a=capture(exe,d,600,in_memory=True)
                    digest=hashlib.sha256((d/'trace.tsv').read_bytes()).hexdigest()
                    if trial==1:
                        previous=digest
                        np.savez_compressed(folder/f'{ident}-{state}.npz',**a)
                    assert previous==digest
                    records.append([name,key,state,trial,digest,hashlib.sha256(exe.read_bytes()).hexdigest()])
    table(target+'/ShortTick/Runs','project path continuous trial trace_sha256 exe_sha256',records)

def check():
    rows=[]
    controls=[]
    for name,keys in cases().items():
        for key in keys:
            ident=name+'-'+key.split('.')[0]
            for state in [0,1]:
                with np.load(root/target/'ShortTick'/f'{ident}-{state}.npz') as raw:a=dict(raw)
                def col(k):return a[key+'.'+k][:,0]
                def p(k):
                    x=col(k)
                    assert np.all(x==x[0])
                    return x[0]
                dt=p('dt')
                tick=p('ModelMaxTime')
                assert tick==.0005 and p('TimeStep')==2000
                n=round(tick/dt) if state else int(tick/dt)
                assert n==state,(key,n)
                y=col('Output')
                if not state:
                    with np.load(root/target/'Historical'/(name+'-updated.npz')) as prior:
                        assert np.array_equal(y[:60],prior[key+'.Output'][:,0])
                    assert np.ptp(y)==0
                if state:
                    # Solve for the deviation from rest, retaining very small distal signals.
                    intervals=int(p('ModelMaxLength')/p('dx'))
                    s=np.pi*p('D')**2*dt/(4*p('Ri')*p('Cm')*p('dx')**2)
                    leak=dt/p('TauM')
                    assert 0<s<=.25 and 0<leak<=.5
                    u=np.zeros(intervals+1)
                    trace=[]
                    for current,b in zip(col('SumSynapticInput'),col('SumChannelInput')-p('EL')):
                        u[0]=b+current/p('Cm')
                        u[1:-1]=s*(u[:-2]+u[2:])+(1-2*s-leak)*u[1:-1]+leak*b
                        trace.append(u[-2])
                    peak=max(abs(np.asarray(trace)))
                    error=max(abs(np.array(trace)-(y-p('EL'))))
                    assert error<1e-11 and peak>0,(name,key,peak,error)
                    bound=''
                    if not np.ptp(y):
                        assert np.all(col('SumChannelInput')==p('EL'))
                        alpha=np.arccosh(1+leak/(2*s))
                        bound=max(abs(col('SumSynapticInput')))/p('Cm')*np.sinh(alpha)/np.sinh(intervals*alpha)
                        assert peak<=bound<abs(np.spacing(p('EL')))/2
                    controls.append([name,key,peak,error,bound,abs(np.spacing(p('EL')))])
                edges=np.flatnonzero(abs(y-p('EL'))>1e-12)
                rows.append([name,key,state,tick,dt,n,int(p('ModelMaxLength')/p('dx'))-1,
                             a['PGenerator.Output'].max(),max(abs(col('SumSynapticInput'))),np.ptp(y),
                             int(edges[0]) if edges.size else ''])
    table(target+'/ShortTick/Comparison','project path continuous interval_s dt_s steps distance_steps input_max synaptic_max range_au first_tick_above_1e-12',rows)
    assert len(controls)==6 and sum(bool(r[-2]) for r in controls)==1
    table(target+'/ShortTick/Deviations','project path shifted_peak_au error_au steady_upper_au spacing_au',controls)
    return rows

if __name__=='__main__':
    if sys.argv[1:]:run(*(Path(p).resolve() for p in sys.argv[1:]))
    for r in check():print(*r)

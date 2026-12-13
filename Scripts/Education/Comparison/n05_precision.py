"""Only RelTol changes in these N05 controls. Never overwrite baseline Simulink series."""
from frame_results import cut as interval,read_rows,original,signal,out,cells,assess,np,Path,sys,table,label
from matlab_results import digest,Run,discover,store,dest
import collections,csv,gzip

def analyze(base):
    pairs=[];settings=[];rows=[];inputs=[]
    cut=collections.defaultdict(list)
    with gzip.open(out/'Coupled/Cut-Spikes.csv.gz','rt') as stream:
        for r in csv.DictReader(stream):
            cut[r['group'],r['cell'],r['Hz']].append(float(r['on_s']))
    for sim in discover(base/'n05precision'):
        calibrated='T3' in sim.mode
        period=34.5 if 'T345' in sim.mode else 35 if 'T350' in sim.mode else 20
        old=Run(base/('newhalf' if calibrated else 'newlong')/'016',sim.mode,0)
        assert old.ports==sim.ports and sim.hz==0
        assert digest(sim.base.parent/'NeuroMatlab/NeuroModelerLibrary.mdl')==digest(old.base.parent/'NeuroMatlab/NeuroModelerLibrary.mdl')
        earlier=original(old.key)
        sim.key+='-tol9'
        for i,(before,after) in enumerate(zip(old.folders,sim.folders),1):
            assert digest(before/'masks.csv')==digest(after/'masks.csv')
            assert digest(before/'treatment.csv')==digest(after/'treatment.csv')
            a,=read_rows(before/'settings.csv');b,=read_rows(after/'settings.csv')
            assert (a['RelTol'],b['RelTol'])==('1e-7','1e-9')
            assert dict(a,RelTol='1e-9')==b and b['Solver']=='ode45'
            settings.append([sim.key,old.key,i,period,b['Version'],b['Solver'],b['RelTol'],b['Metadata'],digest(after/'masks.csv'),digest(after/'treatment.csv')])
        checks=sim.verify()
        assert len(checks)==6 and all(q[-1] for q in checks)
        pairs.extend(checks)
        for q in checks:
            f=sim.folders[0]/(q[1]+'.csv')
            store(f,dest/'Signals'/sim.key/(f.name+'.gz'))
        x=signal(*sim.read('Two-output Pulse Generator'))
        for edge,p,q in zip(('on','off'),x,earlier['Two-output Pulse Generator']):
            left=interval(p,.15,14.5);right=interval(q,.15,14.5)
            assert len(left)==len(right) and max(abs(left-right))<1e-9
            assert np.all(abs(p[len(left):]-14.5)<1e-11) and np.all(abs(q[len(right):]-14.5)<1e-11)
            inputs.append([sim.key,edge,len(p),len(q),len(left),max(abs(left-right)),p[-1],q[-1]])
        k=0 if 'open' in sim.mode else 2
        group=f'Y2021T{int(10*period)}K{k}'
        for uid,port in zip(cells,['Size3 Cell','Simple Cell']):
            t,v=sim.read(port)
            assert t[-1]==14.5
            z=signal(t,v)[0]
            levels=[('ode45-7',earlier[port][0])]
            for hz in ['32000','64000','128000']:
                q=np.array(cut[group,uid,hz])
                assert len(q)>0
                levels.append((hz,q))
            for method,seq in levels:
                rows.append([group,uid,method,*assess(z,seq,.15,14.5)])
    assert (len(settings),len(pairs),len(rows))==(8,24,32)
    table('MATLAB/Direct/Precision-Solver','series prior repeat period_ms version solver reltol metadata mask_sha256 treatment_sha256',settings)
    table('MATLAB/Direct/Precision-Repeat','series signal bytes first_sha256 second_sha256 identical',pairs)
    table(label+'/Coupled/Precision-Inputs','series edge tol9_raw tol7_raw in_window max_delta_s tol9_last_s tol7_last_s',inputs)
    table(label+'/Coupled/Precision','group cell method count1 count2 first1_ms first2_ms delta_first_ms frequency1_Hz frequency2_Hz error_pct paired_0p25ms max_indexed_ms rms_indexed_ms first_bad_index bad1_ms bad2_ms pass_events',rows)
    for r in rows:
        if r[2] in ('ode45-7','128000'):print(*r[:5],r[11],r[-1])

if __name__=='__main__':analyze(Path(sys.argv[1]))

"""Preserve repeated MATLAB traces and compare dendrite waveforms on common clocks."""
from n02_dendrite_fine import *
from itertools import combinations
import shutil

def rows(path):
    with path.open(encoding='utf-8-sig',newline='') as f:return list(csv.DictReader(f))

def archive(base):
    settings=[];signals=[]
    mat=folder/'MATLAB'
    mat.mkdir(exist_ok=True)
    for b in batches:
        mid=b['source']
        original=Run(base/'baseline1'/mid,'A',0)
        for directory,mode,rel,step in [('baseline1','A',1e-3,.001),('n02tol','A_tol',1e-7,.001),
                                         ('n02fine1','A_fine',1e-7,.00003125)]:
            run=Run(base/directory/mid,mode,0)
            assert run.ports==original.ports and run.model==original.model
            relpath,sha=(run.base/'source.txt').read_text(encoding='utf-8-sig').splitlines()[:2]
            assert digest(run.base.parent/'NeuroMatlab'/relpath)==digest(Path('.lab/NeuroMatlab')/relpath)==sha
            for i,path in enumerate(run.folders):
                assert digest(path/'masks.csv')==digest(original.folders[0]/'masks.csv')
                r,=rows(path/'settings.csv')
                meta=json.loads(r['Metadata'])
                assert r['Mode']==mode and meta['Solver']=='ode45' and float(r['RelTol'])==rel
                assert meta['MaxStepSize']==step and meta['Type']=='Variable-Step'
                settings.append([mid,mode,i+1,r['Version'],meta['Solver'],rel,step,sha,digest(path/'masks.csv'),digest(path/'run.mat')])
            shutil.copyfile(run.folders[0]/'masks.csv',mat/(mid+'-masks.csv'))
            for port in run.ports:
                name=port['block'].partition('/')[2].strip()
                if not ('Dend' in name or 'Pulse Generator' in name):continue
                key=port['key']
                a,c=[p/(key+'.csv') for p in run.folders]
                assert digest(a)==digest(c)
                data=a.read_bytes()
                signals.append([mid,mode,name,port['port'],key,len(data.splitlines()),digest(a),digest(c)])
                (mat/f'{mid}-{mode}-{key}.csv.gz').write_bytes(gzip.compress(data,mtime=0))
    table(target+'/Solver','source mode trial version solver reltol maxstep_s model_sha256 mask_sha256 run_sha256',settings)
    table(target+'/Signals','source mode block port key samples first_sha256 second_sha256',signals)

def trace(mid,mode):
    d={}
    for r in rows(folder/'Signals.csv'):
        if (r['source'],r['mode'])!=(mid,mode):continue
        path=folder/'MATLAB'/f"{mid}-{mode}-{r['key']}.csv.gz"
        raw=gzip.decompress(path.read_bytes())
        assert hashlib.sha256(raw).hexdigest()==r['first_sha256']==r['second_sha256']
        t,y=np.loadtxt(raw.splitlines(),delimiter=',').T
        assert np.isfinite(y).all() and len(t)==int(r['samples']) and np.all(np.diff(t)>=0)
        d[r['block'],int(r['port'])]=t,y
    return d

def calc():
    pairs=[];entries=[];inputs=[]
    for b in batches:
        mid=b['source'];group=b['group']
        with np.load(folder/(group+'.npz')) as raw:data=dict(raw)
        logs=[r for r in rows(folder/'Runs.csv') if r['group']==group]
        assert [r['trial'] for r in logs]==['1','2'] and {r['numeric_sha256'] for r in logs}=={checksum(data)}
        for mode in ['A','A_tol','A_fine']:
            mat=trace(mid,mode)
            for c in b['cases']:
                uid=c['id']
                for j,(edge,start) in enumerate(zip(c['stimulus']['edges'],c['stimulus']['start_s'])):
                    t,u=mat['Two-output Pulse Generator'+edge[:-1],int(edge[-1])]
                    on,=events(t,u)
                    off,=events(t[t>=on],-u[t>=on],-.5)
                    assert abs(on-start)<1.e-10 and abs(off-start-c['stimulus']['width'])<1.e-10
                    inputs.append([group,mode,uid,j+1,c['sites'][j],on,off])
                s,v=mat[c['cell'],3]
                assert s[0]==0 and s[-1]==b['stop_s'] and max(v)<c['properties']['ThresholdOn']
                for hz in [*b['hz'],rate]:
                    if hz==rate:
                        t=data['clock'][:,0]
                        y=sum(data['N'+uid+'.Soma1.'+side+'Channel.Output'][:,0] for side in ['Exc','Inh'])
                        z=data[uid+'.Output'][:,0]
                        stimulus=data['Mux'+uid+'.OutputMatrixData']
                    else:
                        x=np.loadtxt(out/f'{group}-{uid}-{hz}.csv.gz',delimiter=',',skiprows=1)
                        hashes=[r['sha256_numeric'] for r in rows(out/'Repeat.csv')
                                if r['series']==mid+'-A-0' and r['case']==uid and int(r['Hz'])==hz]
                        assert hashes==[hashlib.sha256(x.tobytes()).hexdigest()]*2
                        t,y,z=x[:,:3].T
                        stimulus=x[:,5:]
                    assert np.max(abs(t-(np.arange(len(t))+1)/hz))<1e-10
                    assert stimulus.shape==(len(t),c['Nsyn'])
                    for col,start in zip(stimulus.T,c['stimulus']['start_s']):
                        expected=np.zeros(len(t))
                        i=round(start*hz)
                        expected[i:i+hz//1000]=1
                        assert np.array_equal(col,expected)
                    curves={'MATLAB':np.interp(t,s,v),'PulseLib':y,'Article':z}
                    native={'MATLAB':(s,v),'PulseLib':(t,y),'Article':(t,z)}
                    check=[]
                    for a,k in combinations(curves,2):
                        x1,u1=native[a];x2,u2=native[k]
                        diff=abs(curves[a]-curves[k])
                        fail=np.flatnonzero(diff>.0005)
                        peak=abs(max(u1)-max(u2))
                        pairs.append([group,uid,mode,hz,a,k,peak,1000*(x2[u2.argmax()]-x1[u1.argmax()]),
                                      diff.max(),np.sqrt(np.mean(diff**2)),1000*t[diff.argmax()],
                                      1000*t[fail[0]] if len(fail) else None,len(fail)])
                        check.append([peak,diff.max()])
                    peaks,allpoints=np.max(check,axis=0)
                    entries.append([group,uid,mode,hz,peaks,allpoints,peaks<=.0005,allpoints<=.0005])
    table(target+'/Inputs','group mode cell channel site start_s stop_s',inputs)
    table(target+'/Pairs','group cell mode Hz left right peak_gap_au peak_delta_ms maximum_au rms_au worst_ms first_excess_ms excess_count',pairs)
    table(target+'/Summary','group cell mode Hz peak_gap_au maximum_au peak_pass curve_pass',entries)
    for mode in ['A','A_tol','A_fine']:
        for hz in [8000,32000,64000]:
            a=[r for r in entries if r[2:4]==[mode,hz]]
            print(mode,hz,sum(r[-2] for r in a),sum(r[-1] for r in a),max(r[-3] for r in a))

if __name__=='__main__':
    if len(sys.argv)>1:archive(Path(sys.argv[1]).resolve())
    calc()

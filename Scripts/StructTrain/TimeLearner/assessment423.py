"""D423 and A350. The predictors receive training and calibration files only."""
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import hashlib,json,subprocess,sys

def read(f):return json.loads(f.read_bytes())
def sha(f):return hashlib.sha256(f.read_bytes()).hexdigest()
def profile(base,tools):
    fixed=read(base/'D421/forecast.json')
    known=read(base/'D419/summary.json')
    c30=read(base/'C30/prediction.json')
    fixed['C30']=c30['D-fixed']
    names=['S25-N']+['C'+str(i) for i in range(16,31)]
    cases={k for k,q in fixed.items() if q.get('selected')==9 and q.get('refused')=='training gap'
           and q['trials']==1 and 'unsplit' in q}
    assert sorted(cases)==['C16','C18','C19','C26','C27','C30']
    def one(name):
        d=base/('S25/S25-N' if name=='S25-N' else name)
        files=[d/m/(m+'-train.json') for m in ['D-S','A-S']]
        x,y=map(read,files)
        for key in ['target','calibration']:assert x[key]==y[key]
        assert len(x['calibration'])==16 and all(j['train'] and not j['inputs'] and not j['model'] for j in (x,y))
        r=dict(target=x['target'],source=[sha(f) for f in files],conditional=name=='C28')
        raw=''.join(' '.join(map(str,row))+'\n' for row in [x['target'],*x['calibration']])
        def solve(prog):
            proc=subprocess.run([tools/prog],text=True,input=raw,capture_output=True,timeout=240)
            assert proc.returncode==0,(name,proc.stderr)
            return [line.split() for line in proc.stdout.splitlines()]
        def measure(row,start):
            q=dict(status=row[-1],training=float(row[start]))
            assert q['status'] in ['train','calibration','ok']
            assert (q['status']=='train')==(q['training']<=8e-10)
            if q['status']!='train':
                q['calibration']=float(row[start+1])
                assert (q['status']=='ok')==(q['calibration']>8e-10)
                if q['status']=='ok':q['threshold']=float(row[start+2])
            return q
        if name in cases:
            z,=solve('signed423')
            f=fixed[name]
            lo,hi,j=map(float,f['first']['training'].split())
            assert list(map(int,z[:3]))==[*reversed(f['unsplit']),j] and abs(hi-lo-float(z[3]))<1e-12
            a=dict(length=int(z[0]),site=int(z[1]),worst=int(j),before=hi-lo,det=float(z[4]))
            if z[-1] in ('bounds','singular','order'):
                a['status']=z[-1]
            else:
                a.update(estimates=list(map(float,z[5:7])),steps=list(map(int,z[7:9])),
                         gaps=list(map(float,z[9:17])),limiter=int(z[17]),**measure(z,18))
                assert min(a['gaps'])==a['training']==a['gaps'][a['limiter']]
                assert all(abs(v-e)<=.5 for v,e in zip(a['steps'],a['estimates'],strict=True))
            r['D']=a
        modes=solve('select350')
        for i,k in enumerate(['single','previous','all']):
            line=modes[i]
            assert int(line[0])==i and len(modes)==3
            r[k]=dict(limiter=int(line[1]),initial=float(line[2]),need=bool(int(line[3])),
                      collision=bool(int(line[4])),proposal=int(line[5]),step=list(map(int,line[6:8])),
                      predicted=float(line[8]),paths=list(map(int,line[9:13])),**measure(line,13))
        a=r['all']
        if name=='C30':
            prev=c30['A-coupled']
            assert list(map(int,prev['settings'].split()[1:5]))==a['paths']
            assert abs(float(prev['accepted'])-a['threshold'])<1e-12
        else:
            prev=known[name]['coupled']
            assert a['paths']==prev['paths'] and a['status']==prev['status']
            assert abs(a['training']-prev['training'])<1e-12
            if 'threshold' in prev:assert abs(a['threshold']-prev['threshold'])<1e-12
        return name,r
    with ThreadPoolExecutor(max_workers=4) as threads:
        return dict(threads.map(one,names))

if __name__=='__main__':
    print(json.dumps(profile(*map(Path,sys.argv[1:])),allow_nan=False,indent=2,sort_keys=True))

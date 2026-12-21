"""D419/A346. No control panels or control decisions are inputs."""
import json,sys,subprocess,hashlib
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
def read(f):return json.loads(f.read_bytes())
def sha(f):return hashlib.sha256(f.read_bytes()).hexdigest()
def run(base,exe):
    old=read(base/'C16R2/coverage.json')
    names=['S25-N']+['C'+str(i) for i in range(16,30)]
    assert set(names[:-2])==set(old)
    def one(name):
        p=base/('S25/S25-N' if name=='S25-N' else name)
        files=[p/s/(s+'-train.json') for s in ('D-full','A-S')]
        x,y=map(read,files)
        assert x['target']==y['target'] and x['calibration']==y['calibration'] and len(x['calibration'])==16
        assert all(not j['inputs'] and j['train'] and not j['model'] for j in [x,y])
        raw=''.join(' '.join(map(str,row))+'\n' for row in [x['target'],*x['calibration']])
        proc=subprocess.run([exe],text=True,input=raw,capture_output=True,timeout=240)
        assert proc.returncode==0,(name,proc.stderr)
        lines=proc.stdout.splitlines()
        assert len(lines)==5
        row=dict(target=x['target'],sources=[sha(f) for f in files])
        for method,line in zip(('A-S','sync','coupled','D-S','structural'),lines):
            mode,stage,proposals,*v=line.split()
            r=dict(stage=int(stage),proposals=int(proposals))
            if mode=='A':
                r['paths']=list(map(int,v[:4]))
                v=v[4:]
            if v[0]=='stop':
                r['status']=' '.join(v[1:])
                assert r['status'] in ['no joint transfer','translation outside domain','nonunique transfer'],line
            else:
                r.update(status=v[-1],training=float(v[0]))
                if len(v)>2:r['calibration']=float(v[1])
                if r['status']=='ok':
                    r['threshold']=float(v[2])
                    assert r['calibration']>0
                else: assert r['status'] in ('train','calibration')
            row[method]=r
        if name in old:
            a,d=old[name]['A'],old[name]['D']
        else:
            def prev(m):
                a=json.loads(read(p/m/'training.json')['model'])
                return dict(stage=a.get('selected_baseline',8),threshold=a['threshold'],
                            settings=a['request'].get('unit_links'))
            a,d=prev('A-coupled'),prev('D-staged')
        row['staged']=dict(stage=d['stage'],threshold=d.get('threshold'))
        assert ('threshold' in a)==('threshold' in row['coupled']),(name,a,row)
        if 'threshold' in a:
            assert abs(a['threshold']-row['coupled']['threshold'])<1e-12
            assert a['settings']==row['coupled']['paths']
        if d['stage']==9 and 'threshold' in d:
            assert abs(row['structural']['threshold']-d['threshold'])<1e-12 and row['structural']['stage']==9
        if row['sync']['status']=='ok':assert row['sync']['paths']==row['coupled']['paths']
        return name,row
    with ThreadPoolExecutor(max_workers=3) as pool:
        return dict(pool.map(one,names))
if __name__=='__main__':
    print(json.dumps(run(*map(Path,sys.argv[1:])),allow_nan=False,indent=2,sort_keys=True))

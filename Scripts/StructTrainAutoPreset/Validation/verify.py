"""Independent offline checks of shipped numerical data and the regression cases."""
from collect import out,table
from configs import dest,keys,validate
from metrics import identical, shape
import csv, json, zipfile, hashlib, sys, math
from pathlib import Path

def sha(b): return hashlib.sha256(b).hexdigest()
def versions(labels):
    baseline={}
    checks=[]
    for l in labels:
        folder=out/l
        runs=json.loads((folder/'results.json').read_text(encoding='utf8'))
        tests=json.loads((folder/'checks.json').read_text())
        fixed=l=='III'
        assert len(runs)==117 and all(r['repeat_equal'] for r in runs)
        assert not any('error' in t for t in tests.values())
        assert tests['legacy']['equal'] and tests['reloadA']['physical']
        assert tests['reloadC']['physical']==fixed and tests['toggle']['unit']==fixed
        assert tests['short']['recommended']==[] and tests['short']['shape']['D']==[1]*5
        assert len(tests['resize']['3']['D'])==4
        if fixed:
            assert (folder/'widget.csv').read_text().splitlines()==[
                '0,1,1,7,6','1,0,0,1,1','2,1,1,7,6','3,1,1,7,6','exit,0']
            assert tests['pattern']['equal4'] and tests['pattern']['3']['D']==[1]*5
            assert tests['toggle']['equal4'] and tests['reset']['equal3'] and tests['reset']['equal4']
            assert tests['cap']['recommended']==[3]*4+[1] and tests['cap']['flags']==[0]*4+[1]
            assert tests['equal']['recommended']==tests['width']['recommended']==[1]*5
            assert tests['reloadB']['equal'] and tests['reloadC']['equal']
            cases=(folder/'boundaries.csv').read_text(encoding='utf-8-sig').splitlines()
            assert len([s for s in cases if s.endswith(',pass')])==10 and not any('fail' in s for s in cases)
        with zipfile.ZipFile(folder/'observations.zip') as archive:
            index=json.loads(archive.read('index.json'))
            def raw(name): return archive.read(index['duplicates'].get(name,name))
            for name,digest in index['sha256'].items(): assert sha(raw(name))==digest,name
            def values(name):return [list(map(float,row)) for row in csv.reader(raw(name).decode().splitlines())]
            for r in runs:
                k,m,rep=r['key'],r['mode'],r['rep']
                job=f'{k}-{m}-{rep}/'
                meta=json.loads(raw(job+'result.json'))
                assert all(meta[attr]==r[attr] for attr in meta)
                for f,h in r['inputs'].items():
                    data=(dest/k/m/f).read_bytes()
                    assert h in (sha(data),sha(data.replace(b'\r\n',b'\n').replace(b'\n',b'\r\n')))
                graph=values(job+'graph.csv')
                start,finish,post=[[v[1:] for v in graph if v[0]==i] for i in range(3)]
                assert r['initial']==shape(start) and r['final']==shape(finish)
                if r['state']=='limit':
                    assert r['train_s']==100 and not post and 'check_s' not in r and m!='B'
                else:
                    assert post==finish and r['check_s']==.6665
                    assert (r['max_ms'] is None)==bool(r['no_peak'])
                    assert len(values(job+'wave.csv'))==2666
                if m=='B':
                    assert r['train_s']==r['iterations']==0 and start==finish
                if m=='C':
                    assert start==[x[1:] for x in values(f'{k}-B-{rep}/graph.csv') if x[0]==0]
                if rep==1:
                    stock=json.loads(raw(job[:-1]+'-stock/result.json'))
                    assert identical(stock['graph'],finish)
                    assert (stock['need']=='0')==(r['state']=='complete')
                else:
                    for part in ['graph.csv','iterations.csv','wave.csv','channels.csv']:
                        if job+part in index['sha256']:
                            assert raw(job+part)==raw(f'{k}-{m}-1/'+part),(l,job,part)
                if m=='A':
                    if l=='II':baseline[k]=(graph,raw(job+'wave.csv'),raw(job+'iterations.csv'))
                    elif fixed and baseline:assert baseline[k]==(graph,raw(job+'wave.csv'),raw(job+'iterations.csv'))
                rec=values(job+'recommend.csv') if m!='A' else []
                its=values(job+'iterations.csv') if m!='B' else []
                assert len(its)==r['iterations']
                for i in range(5):
                    s=[row for row in start if row[0]==i+1]
                    g=[row for row in finish if row[0]==i+1]
                    assert len(g)==g[-1][2] and len(g[-1][9::2])==g[-1][3]
                    ok=bool(rec and rec[i][15])
                    rc=rec[i][10:12] if ok else [1e7,1e-9]
                    planned=[rec[i][7],rec[i][9]] if ok else [1,1]
                    init=s[-1][2:4]==planned and all(identical([x[5:7]],[rc]) for x in s)
                    consistent=all(identical([x[5:7]],[rc]) for x in g)
                    seed_synapses=int(min([s[-1][3],g[-1][3]]+[a[3+7*i] for a in its]))
                    expected=[86e6]*seed_synapses+[1e9]*(int(g[-1][3])-seed_synapses)
                    step=(g[-1][9::2]==expected and all(w==1 for w in g[-1][10::2]))
                    if fixed or m=='A':assert init and consistent and step,(l,job,i,init,consistent,step)
                    if rep==1:
                        checks.append(dict(version=l,key=k,mode=m,input=i+1,seed_matches=int(init),
                            rc_all_segments=int(consistent),classical_step=int(step),count_R86M=g[-1][9::2].count(86e6),
                            count_R1G=g[-1][9::2].count(1e9),distinct_RC=len({tuple(x[5:7]) for x in g})))
        print(l,'117 runs, 39 native comparisons, verified raw files',len(index['sha256']))
    return checks

def manifest(write=False):
    f=out/'SHA256SUMS'
    if write:
        paths=sorted(p for folder in (out,dest,Path(__file__).parent.resolve().relative_to(Path.cwd()))
                     for p in folder.rglob('*') if p.is_file() and p!=f and '__pycache__' not in p.parts)
        f.write_text(''.join(f'{sha(p.read_bytes())}  {p.as_posix()}\n' for p in paths),encoding='utf8')
    for line in f.read_text(encoding='utf8').splitlines():
        h,path=line.split('  ',1)
        data=Path(path).read_bytes()
        if sha(data)!=h and Path(path).suffix not in ('.zip','.xlsx','.png'):
            lf=data.replace(b'\r\n',b'\n')
            assert h in (sha(lf),sha(lf.replace(b'\n',b'\r\n'))),path
        else:assert sha(data)==h,path
    print('Checksums OK')

if __name__=='__main__':
    validate()
    checks=versions(['I','II','III'])
    if '--create' in sys.argv:table(out/'physical_checks.csv',checks)
    manifest('--create' in sys.argv)

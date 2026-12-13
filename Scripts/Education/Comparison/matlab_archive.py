"""Audit every MATLAB time series against the files actually packed for delivery."""
from collections import defaultdict
from pathlib import Path
import hashlib,sys,csv,re,zipfile
from campaign import table,root

def index(parent,extra,generate=False):
    direct=root/'MATLAB/Direct'
    expected=defaultdict(dict)
    for p in sorted(direct.glob('*-Repeat.csv')):
        with p.open(encoding='utf-8-sig',newline='') as f:
            for r in csv.DictReader(f):
                k=r['series'];v=r['signal']
                assert v not in expected[k] and r['first_sha256']==r['second_sha256']
                expected[k][v]=(p.name,int(r['bytes']),r['first_sha256'])
    assert len(expected)==101 and sum(map(len,expected.values()))==5224
    summaries=[];seen=set()
    for part,batch in [('runs',''),('precision','n05precision'),('open35','n05tol11')]:
        path=(parent if not batch else extra)/('Simulink-'+part+'.zip')
        local=generate and bool(batch)
        if local:
            files=[p.relative_to(extra).as_posix() for p in (extra/batch).glob('*/*/*') if p.is_file()]
            def reader(name):return (extra/name).open('rb')
        else:
            archive=zipfile.ZipFile(path)
            files=archive.namelist()
            reader=archive.open
        try:
            runs={};signals=defaultdict(set)
            for name in files:
                if name.count('/')!=3:continue
                batch_name,model,trial,f=name.split('/')
                if f!='run.mat' and not re.fullmatch(r'b\d+p\d+\.csv',f):continue
                mode,hz,rep=trial.rsplit('_',2)
                key=f'{model}-{mode}-{hz}'+{'n05precision':'-tol9','n05tol11':'-tol11'}.get(batch_name,'')
                assert key in expected and rep in ['1','2'] and key not in seen
                if f=='run.mat':
                    assert (key,rep) not in runs
                    runs[key,rep]=name
                else:signals[key,rep].add(f[:-4])
            def digest(name):
                with reader(name) as stream:return hashlib.file_digest(stream,'sha256').hexdigest()
            for k in sorted({k for k,_ in runs}):
                assert set(expected[k])==signals[k,'1']==signals[k,'2']
                hashes=[];size=0
                for rep in ['1','2']:
                    file=runs[k,rep]
                    hashes.append(digest(file))
                    for signal,(csv_file,n,sha) in expected[k].items():
                        name=file[:-7]+signal+'.csv'
                        actual=(extra/name).stat().st_size if local else archive.getinfo(name).file_size
                        assert actual==n and digest(name)==sha,(name,k,rep)
                        size+=n
                summaries.append([k,path.name,csv_file,len(expected[k]),size,runs[k,'1'],hashes[0],runs[k,'2'],hashes[1]])
            assert set(runs)==set(signals)
            seen.update(k for k,_ in runs)
            print(part,len(runs),sum(map(len,signals.values())),flush=True)
        finally:
            if not local:archive.close()
    assert seen==set(expected)
    if generate:
        table('MATLAB/Direct/Archive-Index','series archive ledger pairs csv_bytes_total run1 run1_sha256 run2 run2_sha256',summaries)
    else:
        with (direct/'Archive-Index.csv').open(encoding='utf-8-sig',newline='') as f:
            assert list(csv.reader(f))[1:]==[list(map(str,row)) for row in summaries]
if __name__=='__main__':index(Path(sys.argv[1]),Path(sys.argv[2]),'--generate' in sys.argv)

"""Audit every MATLAB time series against the files actually packed for delivery."""
from collections import defaultdict
from pathlib import Path
import hashlib,sys,csv,re,zipfile
from campaign import table,root

def index(parent,extra,generate=False,resolution=None):
    direct=root/'MATLAB/Direct'
    expected=defaultdict(dict)
    for p in sorted(direct.glob('*-Repeat.csv')):
        if resolution is None and p.name=='Resolution-Repeat.csv':continue
        with p.open(encoding='utf-8-sig',newline='') as f:
            for r in csv.DictReader(f):
                k=r['series'];v=r['signal']
                assert v not in expected[k] and r['first_sha256']==r['second_sha256']
                expected[k][v]=(p.name,int(r['bytes']),r['first_sha256'])
    counts=(101,5224) if resolution is None else (113,5344)
    assert (len(expected),sum(map(len,expected.values())))==counts
    summaries=[];seen=set()
    groups=[('runs','',parent),('precision','n05precision',extra),('open35','n05tol11',extra)]
    if resolution is not None:groups.append(('resolution','n03resolution',resolution))
    for part,batch,folder in groups:
        path=folder/('Simulink-'+part+'.zip')
        local=generate and bool(batch) and resolution is None
        if local:
            files=[p.relative_to(folder).as_posix() for p in (folder/batch).glob('*/*/*') if p.is_file()]
            def reader(name):return (folder/name).open('rb')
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
                        actual=(folder/name).stat().st_size if local else archive.getinfo(name).file_size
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
        if resolution is None:
            current=direct/'Archive-Index.csv'
            if current.exists():
                with current.open(encoding='utf-8-sig',newline='') as f:
                    summaries.extend(r for r in csv.reader(f) if r[1]=='Simulink-resolution.zip')
        table('MATLAB/Direct/Archive-Index','series archive ledger pairs csv_bytes_total run1 run1_sha256 run2 run2_sha256',summaries)
    else:
        with (direct/'Archive-Index.csv').open(encoding='utf-8-sig',newline='') as f:
            rows=list(csv.reader(f))[1:]
            if resolution is None:rows=[r for r in rows if r[1]!='Simulink-resolution.zip']
            assert rows==[list(map(str,row)) for row in summaries]
if __name__=='__main__':
    args=[v for v in sys.argv[1:] if v!='--generate']
    assert len(args) in (2,3)
    index(Path(args[0]),Path(args[1]),'--generate' in sys.argv,Path(args[2]) if len(args)==3 else None)

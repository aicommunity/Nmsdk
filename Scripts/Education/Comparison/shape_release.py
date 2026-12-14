"""Recheck the public release against the stored parameter and raw signal baselines."""
from pathlib import Path
import csv,shutil,os,sys,hashlib
from matrix_shape import audit,table

def release(base,reference):
    base.mkdir(parents=True)
    src=Path('.lab/production/Bin')
    dst=base/'Bin'
    for name in ['ClDesc','RTlibs','Styles','Platform/Win']:
        shutil.copytree(src/name,dst/name,ignore=shutil.ignore_patterns('*.exe','*.pdb','EventsLog','*.log','*.dmp'))
    files=[]
    for name in ['NeuroModeler','NeuroModelerConsole']:
        target=dst/'Platform/Win'/(name+'.exe')
        shutil.copyfile(Path('.lab/b/runtime/Release')/target.name,target)
        files.append([target.name,hashlib.sha256(target.read_bytes()).hexdigest()])
    os.environ['NM_CONSOLE']=str(target)
    import recheck,compatibility
    assert compatibility.exe==recheck.exe==target
    def capture(name,header,rows):
        if name=='Configuration-Decisions':
            with (audit/(name+'.csv')).open(encoding='utf-8-sig',newline='') as f:
                old=list(csv.reader(f))
            assert old[0]==header.split() and len(old)==len(rows)+1
            by_project={}
            delta=[]
            for a,b in zip(old[1:],rows):
                assert a[:-2]==b[:-2]
                key=a[0]
                stats=by_project.setdefault(key,[0,0,0,0])
                stats[0]+=1
                stats[1]+=b[-1]=='equal'
                stats[2]+=b[-1]=='changed'
                if a[-2:]!=['' if b[-2] is None else str(b[-2]),b[-1]]:
                    stats[3]+=1
                    delta.append([*a[:2],*a[-2:],*b[-2:]])
            table('Profiles','file values equal_to_repair changed_from_repair difference_from_prior_run',[[k,*v] for k,v in by_project.items()])
            table('Deltas','file xpath prior prior_status current current_status',delta)
            with (audit/'Ini-Scalar-Delta.csv').open(encoding='utf-8-sig') as f:
                prior={(r['project'],r['xpath']):(r['prior_save'],r['prior_status'],r['final_save'],r['final_status'])
                       for r in csv.DictReader(f)}
            assert prior=={(r[0],r[1]):tuple(str(v) for v in r[2:]) for r in delta}
            print('profile differences from first audit',len(delta),'from Ini series',0,flush=True)
        if name=='Nonfinite-Profile':
            assert not rows
        if name=='Full-Profile':
            table('Projects',header,rows)
            assert all(str(r[1])=='0' for r in rows)
            with (audit/'Ini-Full-Profile.csv').open(encoding='utf-8-sig') as f:
                assert list(csv.reader(f))[1:]==[list(map(str,r)) for r in rows]
    recheck.write=capture
    recheck.check(base/'profiles')
    for group in compatibility.groups:
        shutil.copytree(reference/group/'8000-1',base/group/'8000-1')
    def signals(name,header,rows):
        assert name=='Results/Legacy' and len(rows)==36 and all(r[-1] for r in rows)
        table('Signals',header,rows)
    compatibility.table=signals
    compatibility.legacy(base)
    table('Release','file sha256',files)

if __name__=='__main__':release(*[Path(a).resolve() for a in sys.argv[1:]])

"""Recheck restored paths with the complete class registry. Run on a new set of private copies."""
from configcheck import *
from collections import Counter
import psutil
def verified_values(file,project,issues):
    tree=read(file).getroottree()
    values={}
    for e in tree.iter():
        if not e.text or e.get('Type') not in ('float','double','d','f'):continue
        path=tree.getpath(e)
        try:
            number=float(e.text.replace(',','.'))
            if not math.isfinite(number):raise ValueError()
        except ValueError:
            issues.append([project,file.name,path,e.text,False])
            continue
        values[path]=number
    return values

def check(base):
    old=list(csv.DictReader((out/'Configuration-Decisions.csv').open(encoding='utf-8-sig')))
    byname=defaultdict(list)
    for r in old:byname[Path(r['project'])].append(r)
    detail=[]; issues=[]
    for i,project in enumerate(projects):
        d=base/str(i)
        if not (d/'verified').exists() and not (d/'run.log').exists():
            d.mkdir(parents=True,exist_ok=True)
            selected=Path('Bin')/project
            for f in selected.iterdir():
                if f.is_file() and (f.name.lower()=='project.ini' or f.name.lower().startswith(('model','parameters','interface'))):
                    shutil.copyfile(f,d/f.name)
            ini=d/'project.ini'
            raw=ini.read_bytes().replace(b'<DebugModeFlag>1',b'<DebugModeFlag>0')
            if i==0:raw=raw.replace(b'<EnginesMode>0',b'<EnginesMode>1').replace(b'<CalculationMode>2',b'<CalculationMode>3')
            ini.write_bytes(raw)
            assert not re.search(rb'([A-Za-z]:[\\/]|[.][.][\\/])',raw)
            cmd=[str(exe),'-c',str(ini),'-s','-t','0.04' if not i else '0.001','-S','-x']
            with (d/'run.log').open('wb') as log:
                with sp.Popen(cmd,cwd=exe.parent,stdout=log,stderr=sp.STDOUT,creationflags=sp.CREATE_NO_WINDOW) as proc:
                    own=psutil.Process(proc.pid)
                    stamp=own.create_time()
                    try: code=proc.wait(timeout=45)
                    except sp.TimeoutExpired:
                        if proc.poll() is None and own.pid==proc.pid and own.is_running() and own.create_time()==stamp and Path(own.exe()).samefile(exe):
                            proc.terminate();proc.wait()
                        code=112
            if code==0:(d/'verified').write_text(str(project),encoding='utf8')
            (d/'exit').write_text(str(code))
        log=(d/'run.log').read_text(encoding='utf8',errors='replace')
        missing=sorted(set(re.findall('name not found: (\\w+)',log)))
        status=(d/'exit').read_text()
        stats=Counter()
        for path,items in byname.items():
            if path.parent!=project:continue
            f=d/path.name
            saved=verified_values(f,project,issues) if (d/'verified').exists() and f.exists() else {}
            for r in items:
                b=saved.get(r['xpath'])
                label='unavailable' if b is None else 'equal' if float(r['repaired'])==b else 'changed'
                stats[label]+=1
                r.update(full_profile=b,full_status=label)
        print(i,status,dict(stats),flush=True)
        invalid_grids=sorted(set(re.findall(r"^.*ABuild - ([^ ]+) - .*invalid or unrepresentable cable grid$",log,re.MULTILINE)))
        detail.append([project,status,' '.join(missing),stats['equal'],stats['changed'],stats['unavailable'],' '.join(invalid_grids)])
    tracked={(str(Path(r['project']).parent),Path(r['project']).name,r['xpath']) for r in old}
    for r in issues:r[-1]=(str(r[0]),r[1],r[2]) in tracked
    write('Nonfinite-Profile','project file xpath text tracked',issues)
    write('Full-Profile','project exit missing_classes equal changed unavailable invalid_cable_grids',detail)
    write('Configuration-Decisions',' '.join(old[0]),[list(r.values()) for r in old])
    write('Disputed-Values',' '.join(old[0]),[list(r.values()) for r in old if r['action']=='review'])
    print(Counter((r['action'],r['full_status']) for r in old))
if __name__=='__main__':check(Path(sys.argv[1]).resolve())

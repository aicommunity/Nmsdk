"""Reproduce the numeric failure in the original five Bin configurations, in copies."""
from nested_arrays import start,close,raw,initial,inventory,parse,arrays,value,write,rows
from configcheck import execute,exe,read,Path,sys,Counter,shutil,re
import hashlib
from recheck import verified_values

def project(dest,project,treatment,items):
    dest.mkdir(parents=True,exist_ok=False)
    for f in (Path('Bin')/project).iterdir():
        if f.is_file() and (f.name.lower()=='project.ini' or f.name.lower().startswith(('model','parameters','interface'))):
            name=f.relative_to('Bin').as_posix()
            data=raw(initial+':'+name)
            if name in items:
                old=arrays(parse(data))
                current=f.read_bytes()
                if treatment=='all':
                    data=current
                elif treatment=='time':
                    lines=data.splitlines(True);updated=current.splitlines(True)
                    assert len(lines)==len(updated)
                    for r in items[name]:
                        if r['field'] in ['SecretionTC','DissociationTC']:
                            i=old[r['xpath']][4]-1
                            lines[i]=updated[i]
                    data=b''.join(lines)
                check=arrays(parse(data))
                for r in items[name]:
                    restore=treatment=='all' or (treatment=='time' and r['field'] in ('SecretionTC','DissociationTC'))
                    assert value(check,r)==float(r['before' if restore else 'after'])
            if f.name.lower()=='project.ini':
                data=data.replace(b'<DebugModeFlag>1',b'<DebugModeFlag>0')
                assert not re.search(rb'([A-Za-z]:[\\/]|[.][.][\\/])',data)
            assert data
            (dest/f.name).write_bytes(data)

def run(base,release=False):
    items={k:v for k,v in inventory().items() if all(a['truncated']=='True' for a in v)}
    folders=sorted({Path(p).parent for p in items})
    assert len(folders)==5
    results=[];readings=[];saved=[];issues=[]
    executable=hashlib.sha256(exe.read_bytes()).hexdigest()
    for i,src in enumerate(folders):
        for treatment in (('all',) if release else ('original','time','all')):
            prev=None
            for cycle in range(1,4 if treatment=='all' else 2):
                key=[src.as_posix(),treatment,cycle]
                d=base/str(i)/treatment/str(cycle)
                if not d.exists():
                    if prev is None:project(d,src,treatment,items)
                    else:
                        d.mkdir(parents=True)
                        for f in prev.iterdir():
                            if f.is_file() and f.suffix.lower() in ('.ini','.xml'):shutil.copyfile(f,d/f.name)
                    execute(exe,d,['-s','-t','0.001','-S','-x'],d/'run.log')
                    (d/'verified').write_text(executable)
                assert (d/'verified').read_text()==executable
                log=(d/'run.log').read_text(encoding='utf-8',errors='replace')
                assert 'name not found:' not in log and 'waiting timed out' not in log
                prev=d
                stats=Counter()
                for path,fields in items.items():
                    if Path(path).parent!=src:continue
                    f=d/Path(path).name
                    data=read(f).getroottree()
                    invalid=[]
                    vals=verified_values(f,src,invalid)
                    for _,file,k,w,_ in invalid:issues.append([*key,file,k,w])
                    stats['nonfinite']+=len(invalid)
                    for e in data.iter('Voltage'):
                        node=data.getpath(e)
                        readings.append([*key,f.name,node,e.text,node in vals])
                    q=arrays(data)
                    for r in fields:
                        val=value(q,r)
                        kind='absent' if val is None else 'source' if val==float(r['before']) else 'truncated' if val==float(r['after']) else 'other'
                        stats[kind]+=1
                        saved.append([*key,f.name,r['xpath'],r['index'],r['before'],r['after'],val,kind])
                results.append([*key,executable,*[stats[k] for k in ['nonfinite','source','truncated','other','absent']]])
                print(i,treatment,cycle,dict(stats),flush=True)
    if release:
        assert len(results)==15 and len(saved)==1800 and not issues
        assert all(r[-1]=='source' for r in saved)
        write('Array-Release','project treatment cycle console_sha256 nonfinite source truncated other absent',results)
        return
    write('Array-Run','project treatment cycle console_sha256 nonfinite source truncated other absent',results)
    write('Array-Reload','project treatment cycle file xpath index original truncated saved result',saved)
    write('Array-Voltage','project treatment cycle file xpath saved finite',readings)
    write('Array-Invalid','project treatment cycle file xpath saved',issues)
    assert len(results)==25 and len(saved)==3000

if __name__=='__main__':
    start()
    try:run(Path(sys.argv[1]).resolve(),'--release' in sys.argv)
    finally:close()

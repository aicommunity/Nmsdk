"""Reopen all restored project copies, then record full XML value paths."""
from history import *
from native import execute,read
import math,sys,shutil
import lxml.etree as et
data=list(csv.DictReader((out.parent/'Numeric-Parameters-Integrity.csv').open(encoding='utf-8-sig')))
projects=sorted({Path(row['project']).parent for row in data})
exe=Path(os.environ.get('NM_CONSOLE','.lab/sandbox/Bin/Platform/Win/NeuroModelerConsole.exe')).resolve()
def run(base):
 for i,project in enumerate(projects):
    d=base/str(i)
    if (d/'verified').exists():continue
    print(i,project,flush=True)
    source=Path('Bin')/project
    d.mkdir(parents=True,exist_ok=True)
    for f in source.iterdir():
        if f.is_file() and (f.name.lower()=='project.ini' or f.name.lower().startswith(('model','parameters','interface'))):
            shutil.copyfile(f,d/f.name)
    ini=d/'project.ini'
    ini.write_bytes(ini.read_bytes().replace(b'<DebugModeFlag>1',b'<DebugModeFlag>0'))
    try:
        # Keep network, state files, other projects and original directories out of this run.
        assert not re.search(rb'([A-Za-z]:[\\/]|[.][.][\\/])',ini.read_bytes())
        execute(exe,d,['-s','-t','0.001','-S','-x'],d/'run.log')
        (d/'verified').write_text(str(project))
    except Exception as e:print('FAILED',project,e,flush=True)
def extract(p):
 tree=read(p).getroottree()
 return {tree.getpath(e):float(e.text.replace(',','.')) for e in tree.iter() if e.text and e.get('Type') in ('float','double','d','f')}
def report(base):
 rows=[];stats=Counter()
 for name in sorted({r['project'] for r in data}):
    p=Path(name)
    d=base/str(projects.index(p.parent))
    saved=extract(d/p.name) if (d/'verified').exists() and (d/p.name).exists() else {}
    current=extract(Path('Bin')/name)
    for r in data:
        if r['project']!=name:continue
        k=r['xpath'];field=k.split('/')[-1]
        a=current.get(k);b=saved.get(k)
        label='missing path' if b is None or a is None else 'equal' if a==b else 'changed'
        if r['action']=='restore':
            assert a==float(r['before']),(p,k,a)
            reason='truncated decimal, confirmed by original'
        elif field=='TimeConstant':reason='matches stabilizer constant 8802d5de; activation at historical save unknown'
        elif field=='Delay':reason='offset -0.1 s' if math.isclose(float(r['after'])-float(r['before']),-.1) else 'timing change'
        elif field in ('SecretionTC','DissociationTC'):reason='matches synapse preset; no evidence of truncation'
        else:reason='duration or frequency change; intent unknown'
        stats[(r['action'],label)]+=1
        rows.append([name,k,r['before'],r['after'],r['current'],a,b,label,r['action'],reason,'retain'])
 write('Configuration-Decisions','project xpath pre_bfb7 post_bfb7 before_repair repaired saved_after_run status action evidence decision',rows)
 print(stats)
 candidates=[]
 for f in git('Bin','diff','--name-only','bfb7f2ca1^','bfb7f2ca1').splitlines():
    if not f.endswith('Interface.xml'):continue
    for rev in ('8c428c2b4','bfb7f2ca1'):
        binary=sp.check_output(['git','-C','Bin','--no-lazy-fetch','show',rev+':'+f],stderr=sp.DEVNULL) if git('Bin','ls-tree',rev,'--',f) else b''
        if not binary:continue
        try:et.fromstring(binary,et.XMLParser(encoding='windows-1251',resolve_entities=False))
        except et.XMLSyntaxError as exc:
            line=exc.position[0]
            candidates.append((f,rev,line,binary.splitlines()[line-1].decode('cp1251','replace').strip()[:90],str(exc).split(', line')[0]))
 write('Legacy-Interface','file revision line fragment problem',candidates)
if __name__=='__main__':globals()[sys.argv[1]](Path(sys.argv[2]).resolve())

from pathlib import Path
import sys,json,subprocess,hashlib,tarfile,io,ctypes as C
from ctypes import wintypes as W
base=Path('C:/Projects/TimeLearnerWorker');source=base/'source-fixture-identity-root-win-a1';parent='818dd80aa9c0a311ab3fae314449600f7edbc29f'
sys.dont_write_bytecode=True;sys.path.insert(0,str(source))
from Scripts.StructTrain.TimeLearner.windows_process import _Windows
load=lambda p:json.loads(p.read_text(encoding='utf-8-sig'))
def git(p,*a):return subprocess.check_output(['git','-C',str(p),*a],creationflags=0x08000000)
assert git(source,'rev-parse','HEAD').decode().strip()==parent
out=base/'jobs/windows-domain-fixture-identity-a2';terminal=load(out/'terminal.json');process=load(out/'build-result.json')
assert not terminal['passed'] and terminal['gates_passed']==0 and terminal['runtimes_unchanged']
assert process['all_processes_closed'] and process['returncode']==0 and process['execution']=='descendants_remaining'
api=_Windows();k=C.WinDLL('kernel32',use_last_error=True);op=k.OpenJobObjectW;op.argtypes=(W.DWORD,W.BOOL,W.LPCWSTR);op.restype=W.HANDLE
h=op(4,False,process['job_name'])
if h:
 try:assert api.pids(h)==[]
 finally:api.close(h)
 state='empty'
else:assert C.get_last_error()==2;state='absent'
files={}
for f in out.rglob('*'):
 if f.is_file():files['attempt-a1/'+f.relative_to(out).as_posix()]=f.read_bytes()
for f in base.glob('windows-domain-fixture-identity-a2*'):
 if f.is_file():files['launch/'+(f.name+'.txt' if f.suffix in ['.py','.cmd'] else f.name)]=f.read_bytes()
assert (base/'runtime-fixture-identity-windows-a2/Test_PulseLib_StorageComponents.exe').is_file()
assert (base/'runtime-fixture-identity-windows-a2/NeuroModelerConsole.exe').is_file()
files['CMakeCache.txt']=(base/'build-fixture-identity-windows-a2/CMakeCache.txt').read_bytes()
files['closed-runtime-inventory.json']=(json.dumps({p.relative_to(base/'runtime-fixture-identity-windows-a2').as_posix():{'bytes':p.stat().st_size,'sha256':hashlib.sha256(p.read_bytes()).hexdigest()} for p in (base/'runtime-fixture-identity-windows-a2').rglob('*') if p.is_file()},indent=2)+'\n').encode()
verification={'kind':'windows_domain_build_remaining_descendant','root':parent,'terminal':terminal,'process':process,'kernel_job_state':state,'build_exit_code_zero':True,'remaining_descendant_identity':'unknown_not_captured','native_checks_started':0,'numerical_tests_started':False,'scientific_worker_admitted':False,'whole_plan_complete':False}
files['publication-verification.json']=(json.dumps(verification,indent=2)+'\n').encode();files['publisher-source.txt']=Path(__file__).read_bytes()
buffer=io.BytesIO()
with tarfile.open(fileobj=buffer,mode='w:xz',preset=3) as archive:
 for name,data in sorted(files.items()):
  info=tarfile.TarInfo(name);info.size=len(data);archive.addfile(info,io.BytesIO(data))
raw=buffer.getvalue();bundle={'kind':'compact_windows_failed_domain_preparation_evidence','archive_bytes':len(raw),'archive_sha256':hashlib.sha256(raw).hexdigest(),'members':{n:{'bytes':len(v),'sha256':hashlib.sha256(v).hexdigest()} for n,v in files.items()}}
prefix='Reports/StructTrain/TimeLearner/s02-windows-domain-fixture-identity-failed-a2'
payloads={prefix+'/primary.tar.xz':raw,prefix+'/bundle.json':(json.dumps(bundle,indent=2)+'\n').encode(),prefix+'/publication-verification.json':files['publication-verification.json']}
repo=base/'evidence/windows-domain-fixture-identity-failed-a2';assert not repo.exists();git(base,'init','--quiet',repo)
for p in (source/'.git/objects/pack').glob('*.pack'):
 with p.open('rb') as stream:subprocess.run(['git','-C',str(repo),'index-pack','--stdin','--promisor'],stdin=stream,stdout=subprocess.PIPE,check=True,creationflags=0x08000000)
(repo/'.git/shallow').write_text(parent+'\n')
def command(*a,data=None):return subprocess.check_output(['git','-C',str(repo),*a],input=data,creationflags=0x08000000).decode().strip()
def tree(previous,changes):
 entries={}
 if previous:
  for entry in git(repo,'ls-tree','-z',previous).split(b'\0'):
   if entry:
    header,name=entry.split(b'\t',1);mode,kind,oid=header.decode().split();entries[name.decode()]=(mode,kind,oid)
 groups={}
 for name,value in changes.items():
  first,sep,last=name.partition('/')
  if sep:groups.setdefault(first,{})[last]=value
  else:entries[first]=('100644','blob',command('hash-object','-w','--stdin',data=value))
 for name,sub in groups.items():
  old=entries.get(name);entries[name]=('040000','tree',tree(old[2] if old else None,sub))
 return command('mktree','-z','--missing',data=b''.join((mode+' '+kind+' '+oid+'\t'+name).encode()+b'\0' for name,(mode,kind,oid) in sorted(entries.items())))
commit=command('-c','user.name=Codex','-c','user.email=codex@openai.com','commit-tree',tree(command('rev-parse',parent+'^{tree}'),payloads),'-p',parent,data=b'Preserve Windows build exit zero with unaccepted descendant closure\n');command('update-ref','refs/heads/evidence',commit)
print(json.dumps({'commit':commit,'parent':parent,'repository':str(repo),'members':len(files),'bytes':len(raw),'sha256':bundle['archive_sha256']}))

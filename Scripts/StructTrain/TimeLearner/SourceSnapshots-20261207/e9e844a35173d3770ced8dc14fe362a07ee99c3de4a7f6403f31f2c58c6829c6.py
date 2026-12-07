from pathlib import Path
import sys,os,json,subprocess,hashlib,tarfile,io,ctypes as C
base=Path('C:/Projects/TimeLearnerWorker');source=base/'source-windows-execution-a1';parent='8314e98f7dbd93441d81de32e7c7174f0fafac24'
out=base/'jobs/windows-execution-controls-a5';sys.dont_write_bytecode=True;sys.path.insert(0,str(source))
from Scripts.StructTrain.TimeLearner.windows_process import _Windows
from ctypes import wintypes as W
def load(p):return json.loads(p.read_text(encoding='utf-8-sig'))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def command(*args):return subprocess.check_output(['git',*map(str,args)],creationflags=subprocess.CREATE_NO_WINDOW)
assert command('-C',source,'rev-parse','HEAD').decode().strip()==parent
assert load(out/'terminal.json')['controls_passed'] is True
tests=load(out/'test-result.json');assert tests=={'tests_run':16,'failures':0,'errors':0,'skipped':0,'successful':True}
assert load(out/'cpp-source-before.json')==load(out/'cpp-source-after.json')
api=_Windows();kernel=C.WinDLL('kernel32',use_last_error=True);open_job=kernel.OpenJobObjectW
open_job.argtypes=(W.DWORD,W.BOOL,W.LPCWSTR);open_job.restype=W.HANDLE
closures=[]
for p in sorted((out/'tests').glob('*/result.json')):
 result=load(p);assert result.get('all_processes_closed') is True
 handle=open_job(4,False,result['job_name'])
 if handle:
  try:assert api.pids(handle)==[]
  finally:api.close(handle)
  state='empty'
 else:assert C.get_last_error()==2;state='absent'
 closures.append({'case':p.parent.name,'job_name':result['job_name'],'kernel_state':state,'result':result})
assert len(closures)==13
files={}
for p in out.rglob('*'):
 if p.is_file():files['controls/'+p.relative_to(out).as_posix()]=p.read_bytes()
for p in base.glob('windows-execution-controls-a[12345]*'):
 if p.is_file():files['launch/'+(p.name+'.txt' if p.suffix in ('.py','.cmd') else p.name)]=p.read_bytes()
files['closed-jobs.json']=(json.dumps(closures,indent=2)+'\n').encode()
verification={'kind':'windows_execution_controls_passed','provider_root':parent,'cpp_source_root':'a1d722259a6fe89a91a289080aa546168be5966a','tests':tests,'closed_owned_jobs':13,'prior_failure_evidence':'1d704e42bd402bdf6b1d3ff3c59f9ed0ba904a13','observed_memory_allocation_rejected':(out/'tests/memory/stdout.log').read_text().strip()=='memory_limit_observed','raw_peak_job_memory_bytes':load(out/'tests/memory/limits-after.json')['peak_job_memory_bytes'],'memory_limit_bytes':128*1024**2,'same_allocation_succeeded_with_larger_limit':(out/'tests/larger-memory/stdout.log').read_text().strip()==str(512*1024**2),'cooperative_protocol_fixture_verified':load(out/'tests/cooperative/result.json')['cooperative_capture']=='completed','numerical_models_executed':False,'scientific_worker_admitted':False,'whole_plan_complete':False}
assert verification['same_allocation_succeeded_with_larger_limit'] is True
files['publication-verification.json']=(json.dumps(verification,indent=2)+'\n').encode();files['publisher-source.txt']=Path(__file__).read_bytes()
buffer=io.BytesIO()
with tarfile.open(fileobj=buffer,mode='w:xz',preset=3) as archive:
 for name,data in sorted(files.items()):
  info=tarfile.TarInfo(name);info.size=len(data);archive.addfile(info,io.BytesIO(data))
raw=buffer.getvalue();bundle={'kind':'compact_windows_process_control_evidence','archive_bytes':len(raw),'archive_sha256':hashlib.sha256(raw).hexdigest(),'members':{n:{'bytes':len(v),'sha256':hashlib.sha256(v).hexdigest()} for n,v in files.items()}}
prefix='Reports/StructTrain/TimeLearner/s02-windows-execution-controls-passed-a5'
payloads={prefix+'/primary.tar.xz':raw,prefix+'/bundle.json':(json.dumps(bundle,indent=2)+'\n').encode(),prefix+'/publication-verification.json':files['publication-verification.json']}
repo=base/'evidence/windows-execution-controls-passed-a5-final';assert not repo.exists();command('init','--quiet',repo)
for p in (source/'.git/objects/pack').glob('*.pack'):
 with p.open('rb') as f:subprocess.run(['git','-C',str(repo),'index-pack','--stdin','--promisor'],stdin=f,stdout=subprocess.PIPE,check=True,creationflags=subprocess.CREATE_NO_WINDOW)
(repo/'.git/shallow').write_text(parent+'\n')
def git(*a,data=None):return subprocess.check_output(['git','-C',str(repo),*a],input=data,creationflags=subprocess.CREATE_NO_WINDOW).decode().strip()
def tree(previous,changes):
 entries={}
 if previous:
  for entry in subprocess.check_output(['git','-C',str(repo),'ls-tree','-z',previous],creationflags=subprocess.CREATE_NO_WINDOW).split(b'\0'):
   if entry:
    header,name=entry.split(b'\t',1);mode,kind,oid=header.decode().split();entries[name.decode()]=(mode,kind,oid)
 groups={}
 for name,value in changes.items():
  first,sep,last=name.partition('/')
  if sep:groups.setdefault(first,{})[last]=value
  else:entries[first]=('100644','blob',git('hash-object','-w','--stdin',data=value))
 for name,sub in groups.items():
  old=entries.get(name);entries[name]=('040000','tree',tree(old[2] if old else None,sub))
 return git('mktree','-z','--missing',data=b''.join((mode+' '+kind+' '+oid+'\t'+name).encode()+b'\0' for name,(mode,kind,oid) in sorted(entries.items())))
commit=git('-c','user.name=Codex','-c','user.email=codex@openai.com','commit-tree',tree(git('rev-parse',parent+'^{tree}'),payloads),'-p',parent,data=b'Verify Windows execution controls after bounded lifecycle and provenance corrections\n');git('update-ref','refs/heads/evidence',commit)
print(json.dumps({'commit':commit,'parent':parent,'repository':str(repo),'members':len(files),'bytes':len(raw),'sha256':bundle['archive_sha256']}))

from pathlib import Path
import sys,json,subprocess,hashlib,tarfile,io,ctypes as C
from ctypes import wintypes as W
base=Path('C:/Projects/TimeLearnerWorker');source=base/'source-windows-execution-a1';sdk=base/'source-4b4f32262-a4';parent='8314e98f7dbd93441d81de32e7c7174f0fafac24'
sys.dont_write_bytecode=True;sys.path.insert(0,str(source))
from Scripts.StructTrain.TimeLearner.windows_process import _Windows
from Scripts.StructTrain.TimeLearner.native_gate import audit_junit
from Scripts.StructTrain.TimeLearner.runtime import source_closure
load=lambda p:json.loads(p.read_text(encoding='utf-8-sig'));sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
def git(p,*a):return subprocess.check_output(['git','-C',str(p),*a],creationflags=0x08000000)
assert git(source,'rev-parse','HEAD').decode().strip()==parent
api=_Windows();k=C.WinDLL('kernel32',use_last_error=True);open_job=k.OpenJobObjectW;open_job.argtypes=(W.DWORD,W.BOOL,W.LPCWSTR);open_job.restype=W.HANDLE
files={};closures=[];rows=[]
for name in ['windows-assigned-sdk-a1','windows-assigned-sdk-native-a2']:
 out=base/'jobs'/name;terminal=load(out/'terminal.json');assert terminal['passed'] is False
 for p in out.rglob('*'):
  if p.is_file():files[name+'/'+p.relative_to(out).as_posix()]=p.read_bytes()
 for path in ([out/'build-process/result.json'] if name.endswith('sdk-a1') else [out/'unit23/process/result.json',out/'physical21/process/result.json']):
  result=load(path);assert result['all_processes_closed'] is True
  handle=open_job(4,False,result['job_name'])
  if handle:
   try:assert api.pids(handle)==[]
   finally:api.close(handle)
   state='empty'
  else:assert C.get_last_error()==2;state='absent'
  closures.append({'path':str(path),'job_name':result['job_name'],'kernel_state':state})
 if name.endswith('sdk-a1'):
  result=load(out/'build-result.json');assert result['execution']=='descendants_remaining' and result['returncode']==0
  row={'name':name,'compilation_exit_zero':True,'build_execution_accepted':False,'result':result}
 else:
  inventories={}
  for group,count in [('unit23',23),('physical21',21)]:
   spec=load(out/(group+'-spec.json'));inventory=audit_junit(out/group/'native.xml',spec['expected_test_ids']);assert inventory['observed']==count and inventory['assertion_status']=='passed';inventories[group]=inventory
  assert load(out/'unit23/result.json')['validity']=='valid'
  result=load(out/'physical21/process/result.json');assert result['validity']=='invalid_or_incomplete' and result['reason']=='windows_module_path_unavailable'
  assert load(out/'physical21/result.json')['validity']=='incomplete_test_observation'
  assert source_closure(sdk)==load(out/'source-closure.json')
  runtime=base/'runtime-windows-assigned-sdk-a1';before=load(out/'runtime-before.json');after={str(p.relative_to(runtime)):{'bytes':p.stat().st_size,'sha256':sha(p)} for p in runtime.rglob('*') if p.is_file()}
  files['runtime-after.json']=(json.dumps(after,indent=2)+'\n').encode()
  changed=sorted(n for n in set(before)|set(after) if before.get(n)!=after.get(n))
  row={'name':name,'inventories':inventories,'runtime_changed_paths':changed,'physical_gate_accepted':False,'physical_result':result}
 rows.append(row)
for p in base.glob('windows-assigned-sdk-*'):
 if p.is_file():files['launch/'+(p.name+'.txt' if p.suffix in ['.py','.cmd'] else p.name)]=p.read_bytes()
files['fresh-owned-job-closures.json']=(json.dumps(closures,indent=2)+'\n').encode()
files['source-closure-after.json']=(json.dumps(source_closure(sdk),indent=2)+'\n').encode()
files['CMakeCache.txt']=(base/'build-a4/CMakeCache.txt').read_bytes()
verification={'kind':'optional_windows_sdk_runtime_gate_rejection','parent':parent,'PulseLib':'9e0640964945ad5903a4fff1c5091ebf71a69810','rows':rows,'owned_jobs_closed':3,'compilation_succeeded':True,'full_native_gate_accepted':False,'physical_assertions_observed_passed':21,'unit_gate_accepted_cases':23,'unknown_module_identity_preserved':True,'scientific_worker_admitted':False,'scientific_classification_evaluated':False,'whole_plan_complete':False}
files['publication-verification.json']=(json.dumps(verification,indent=2)+'\n').encode();files['publisher-source.txt']=Path(__file__).read_bytes()
buffer=io.BytesIO()
with tarfile.open(fileobj=buffer,mode='w:xz',preset=3) as archive:
 for name,data in sorted(files.items()):
  info=tarfile.TarInfo(name);info.size=len(data);archive.addfile(info,io.BytesIO(data))
raw=buffer.getvalue();bundle={'kind':'compact_windows_sdk_rejection_evidence','archive_bytes':len(raw),'archive_sha256':hashlib.sha256(raw).hexdigest(),'members':{n:{'bytes':len(v),'sha256':hashlib.sha256(v).hexdigest()} for n,v in files.items()}}
prefix='Reports/StructTrain/TimeLearner/s02-windows-assigned-sdk-failed-a1'
payloads={prefix+'/primary.tar.xz':raw,prefix+'/bundle.json':(json.dumps(bundle,indent=2)+'\n').encode(),prefix+'/publication-verification.json':files['publication-verification.json']}
repo=base/'evidence/windows-assigned-sdk-failed-a1';assert not repo.exists();git(base,'init','--quiet',repo)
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
commit=command('-c','user.name=Codex','-c','user.email=codex@openai.com','commit-tree',tree(command('rev-parse',parent+'^{tree}'),payloads),'-p',parent,data=b'Preserve Windows compilation cleanup and final DLL capture failures without accepting native gate\n');command('update-ref','refs/heads/evidence',commit)
print(json.dumps({'commit':commit,'parent':parent,'repository':str(repo),'members':len(files),'bytes':len(raw),'sha256':bundle['archive_sha256']}))

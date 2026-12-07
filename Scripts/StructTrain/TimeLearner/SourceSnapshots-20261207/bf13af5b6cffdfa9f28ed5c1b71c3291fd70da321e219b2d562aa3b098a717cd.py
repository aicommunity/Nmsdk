from pathlib import Path
import sys,json,subprocess,hashlib,tarfile,io,ctypes as C
from ctypes import wintypes as W
base=Path('C:/Projects/TimeLearnerWorker');source=base/'source-windows-module-diagnostics-a2';sdk=base/'source-4b4f32262-a4';parent='289c3bc44159f08b12e3972e7adae9d934c8fa22'
sys.dont_write_bytecode=True;sys.path.insert(0,str(source))
from Scripts.StructTrain.TimeLearner.windows_process import _Windows
from Scripts.StructTrain.TimeLearner.native_gate import audit_junit
from Scripts.StructTrain.TimeLearner.runtime import source_closure
load=lambda p:json.loads(p.read_text(encoding='utf-8-sig'))
def git(p,*a):return subprocess.check_output(['git','-C',str(p),*a],creationflags=0x08000000)
assert git(source,'rev-parse','HEAD').decode().strip()==parent
api=_Windows();k=C.WinDLL('kernel32',use_last_error=True);op=k.OpenJobObjectW;op.argtypes=(W.DWORD,W.BOOL,W.LPCWSTR);op.restype=W.HANDLE
files={};closures=[];rows=[]
for attempt in ['a1','a2']:
 out=base/'jobs'/('windows-module-diagnostics-'+attempt);terminal=load(out/'terminal.json');controls=load(out/'backend-controls.json');assert terminal['passed']==(attempt=='a2') and controls['tests_run']==(16 if attempt=='a1' else 17) and controls['passed']==(attempt=='a2') and controls['skipped']==0
 for p in out.rglob('*'):
  if p.is_file():files[attempt+'/'+p.relative_to(out).as_posix()]=p.read_bytes()
 names={load(p)['job_name'] for p in out.rglob('request.json') if 'job_name' in load(p)}
 for name in sorted(names):
  h=op(4,False,name)
  if h:
   try:assert api.pids(h)==[]
   finally:api.close(h)
   state='empty'
  else:assert C.get_last_error()==2;state='absent'
  closures.append({'attempt':attempt,'job_name':name,'kernel_state':state})
 row={'attempt':attempt,'terminal':terminal,'controls':controls}
 if attempt=='a1':assert not (out/'short-native').exists();row['native_not_started']=True
 else:
  spec=load(out/'short-native-spec.json');inventory=audit_junit(out/'short-native/native.xml',spec['expected_test_ids']);gate=load(out/'short-native/result.json');process=load(out/'short-native/process/result.json')
  assert inventory['observed']==1 and inventory['assertion_status']=='passed' and gate['validity']=='valid' and process['runtime_provenance']=='loaded_files_captured' and process['all_processes_closed'] is True
  assert source_closure(sdk)==load(out/'source-closure.json');row['inventory']=inventory;row['native_gate']=gate
 rows.append(row)
for p in base.glob('windows-module-diagnostics-*'):
 if p.is_file():files['launch/'+(p.name+'.txt' if p.suffix in ['.py','.cmd'] else p.name)]=p.read_bytes()
files['fresh-owned-job-closures.json']=(json.dumps(closures,indent=2)+'\n').encode()
verification={'kind':'windows_module_capture_diagnostics_and_short_sdk_control','parent':parent,'rows':rows,'owned_jobs_closed':len(closures),'earlier_failed_diagnostic_attempt_preserved':True,'short_actual_cpp_capture_passed':True,'original_long_capture_failure_reproduced':False,'full_native_gate_accepted':False,'scientific_worker_admitted':False,'whole_plan_complete':False}
files['publication-verification.json']=(json.dumps(verification,indent=2)+'\n').encode();files['publisher-source.txt']=Path(__file__).read_bytes()
buffer=io.BytesIO()
with tarfile.open(fileobj=buffer,mode='w:xz',preset=3) as archive:
 for name,data in sorted(files.items()):
  info=tarfile.TarInfo(name);info.size=len(data);archive.addfile(info,io.BytesIO(data))
raw=buffer.getvalue();bundle={'kind':'compact_windows_module_diagnostics_evidence','archive_bytes':len(raw),'archive_sha256':hashlib.sha256(raw).hexdigest(),'members':{n:{'bytes':len(v),'sha256':hashlib.sha256(v).hexdigest()} for n,v in files.items()}}
prefix='Reports/StructTrain/TimeLearner/s02-windows-module-diagnostics-a1'
payloads={prefix+'/primary.tar.xz':raw,prefix+'/bundle.json':(json.dumps(bundle,indent=2)+'\n').encode(),prefix+'/publication-verification.json':files['publication-verification.json']}
repo=base/'evidence/windows-module-diagnostics-a1';assert not repo.exists();git(base,'init','--quiet',repo)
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
commit=command('-c','user.name=Codex','-c','user.email=codex@openai.com','commit-tree',tree(command('rev-parse',parent+'^{tree}'),payloads),'-p',parent,data=b'Preserve failed diagnostic writer and corrected Windows short native capture\n');command('update-ref','refs/heads/evidence',commit)
print(json.dumps({'commit':commit,'parent':parent,'repository':str(repo),'members':len(files),'bytes':len(raw),'sha256':bundle['archive_sha256']}))

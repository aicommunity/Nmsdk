from pathlib import Path
import sys,json,subprocess,hashlib,tarfile,io,ctypes as C
from ctypes import wintypes as W
base=Path('C:/Projects/TimeLearnerWorker');source=base/'source-windows-module-diagnostics-a2';sdk=base/'source-4b4f32262-a4';parent='289c3bc44159f08b12e3972e7adae9d934c8fa22'
sys.dont_write_bytecode=True;sys.path.insert(0,str(source))
from Scripts.StructTrain.TimeLearner.windows_process import _Windows
from Scripts.StructTrain.TimeLearner.native_gate import audit_junit
from Scripts.StructTrain.TimeLearner.runtime import source_closure
load=lambda p:json.loads(p.read_text(encoding='utf-8-sig'));sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
def git(p,*a):return subprocess.check_output(['git','-C',str(p),*a],creationflags=0x08000000)
assert git(source,'rev-parse','HEAD').decode().strip()==parent
out=base/'jobs/windows-module-diagnostics-a3';terminal=load(out/'terminal.json');assert terminal['passed'] and terminal['gates_passed']==2 and not terminal['build_execution_accepted']
assert source_closure(sdk)==load(out/'source-closure.json')
assert load(out/'previous-runtime-before.json')==load(out/'previous-runtime-after.json')
before=load(out/'runtime-before.json');after=load(out/'runtime-after.json');stable=lambda rows:{n:r for n,r in rows.items() if not n.replace('\\','/').startswith('EventsLog/')};assert stable(before)==stable(after)
api=_Windows();k=C.WinDLL('kernel32',use_last_error=True);op=k.OpenJobObjectW;op.argtypes=(W.DWORD,W.BOOL,W.LPCWSTR);op.restype=W.HANDLE
rows=[];closures=[]
for group,count in [('unit23',23),('physical21',21)]:
 folder=out/group;definition=load(out/(group+'-spec.json'));inventory=audit_junit(folder/'native.xml',definition['expected_test_ids']);gate=load(folder/'result.json');process=load(folder/'process/result.json');maps=load(folder/'process/loaded-files.json');runtime=load(folder/'runtime.json')
 assert inventory['observed']==count and inventory['assertion_status']=='passed' and gate['validity']=='valid' and gate['assertion_status']=='passed'
 assert process['execution']=='completed' and process['returncode']==0 and process['runtime_provenance']=='loaded_files_captured' and process['all_processes_closed']
 assert all(sha(Path(record['path']))==record['sha256'] for record in maps) and runtime['executable'] in maps
 handle=op(4,False,process['job_name'])
 if handle:
  try:assert api.pids(handle)==[]
  finally:api.close(handle)
  state='empty'
 else:assert C.get_last_error()==2;state='absent'
 closures.append({'group':group,'job_name':process['job_name'],'kernel_state':state})
 rows.append({'group':group,'inventory':inventory,'runtime_fingerprint':runtime['runtime_fingerprint'],'loaded_files':len(maps),'module_observation_errors':load(folder/'process/module-observation-errors.json')})
files={}
for path in out.rglob('*'):
 if path.is_file():files['worker/'+path.relative_to(out).as_posix()]=path.read_bytes()
for path in base.glob('windows-module-diagnostics-a3*'):
 if path.is_file():files['launch/'+(path.name+'.txt' if path.suffix in ['.py','.cmd'] else path.name)]=path.read_bytes()
files['fresh-owned-job-closures.json']=(json.dumps(closures,indent=2)+'\n').encode()
files['source-closure-after.json']=(json.dumps(source_closure(sdk),indent=2)+'\n').encode()
verification={'kind':'windows_full_sdk_native_capture_acceptance','tool_root':parent,'compiled_root':'8314e98f7dbd93441d81de32e7c7174f0fafac24','rows':rows,'owned_jobs_closed':2,'compiled_runtime_native_controls_accepted':True,'build_execution_accepted':False,'runtime_binaries_and_configuration_unchanged':True,'EventLogs_preserved':True,'scientific_worker_admitted':False,'classification_evaluated':False,'whole_plan_complete':False}
files['publication-verification.json']=(json.dumps(verification,indent=2)+'\n').encode();files['publisher-source.txt']=Path(__file__).read_bytes()
buffer=io.BytesIO()
with tarfile.open(fileobj=buffer,mode='w:xz',preset=3) as archive:
 for name,data in sorted(files.items()):
  info=tarfile.TarInfo(name);info.size=len(data);archive.addfile(info,io.BytesIO(data))
raw=buffer.getvalue();bundle={'kind':'compact_windows_module_diagnostics_evidence','archive_bytes':len(raw),'archive_sha256':hashlib.sha256(raw).hexdigest(),'members':{n:{'bytes':len(v),'sha256':hashlib.sha256(v).hexdigest()} for n,v in files.items()}}
prefix='Reports/StructTrain/TimeLearner/s02-windows-sdk-capture-a3'
payloads={prefix+'/primary.tar.xz':raw,prefix+'/bundle.json':(json.dumps(bundle,indent=2)+'\n').encode(),prefix+'/publication-verification.json':files['publication-verification.json']}
repo=base/'evidence/windows-sdk-capture-a3';assert not repo.exists();git(base,'init','--quiet',repo)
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
commit=command('-c','user.name=Codex','-c','user.email=codex@openai.com','commit-tree',tree(command('rev-parse',parent+'^{tree}'),payloads),'-p',parent,data=b'Preserve complete Windows SDK native assertions and actual cooperative runtime capture\n');command('update-ref','refs/heads/evidence',commit)
print(json.dumps({'commit':commit,'parent':parent,'repository':str(repo),'members':len(files),'bytes':len(raw),'sha256':bundle['archive_sha256']}))

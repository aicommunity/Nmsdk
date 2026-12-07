from pathlib import Path
import os,sys,json,hashlib,subprocess,ctypes as C
from ctypes import wintypes as W
sys.dont_write_bytecode=True;sys.stdout.reconfigure(encoding='utf-8');os.environ['GIT_NO_LAZY_FETCH']='1'
BASE=Path('C:/Projects/TimeLearnerWorker');SOURCE=BASE/'source-fixture-identity-windows-a2';BUILD=BASE/'build-fixture-identity-windows-a2';RUNTIME=BASE/'runtime-windows-composite-service-a2';OLD=BASE/'jobs/windows-composite-service-build-a2';OUT=BASE/'jobs/windows-composite-service-build-a2-readonly-audit';ROOT='d433acf6ed250e7ed5da781970b3963a51c56a26'
assert OLD.is_dir() and not OUT.exists();OUT.mkdir();sys.path.insert(0,str(SOURCE))
from Scripts.StructTrain.TimeLearner.windows_process import _Windows
from Scripts.StructTrain.TimeLearner.runtime import source_closure
from Scripts.StructTrain.TimeLearner.portable_primary import create_native_bundle
load=lambda p:json.loads(p.read_text(encoding='utf-8-sig'))
def sha(p):
 h=hashlib.sha256()
 with p.open('rb') as f:
  for block in iter(lambda:f.read(1024**2),b''):h.update(block)
 return h.hexdigest()
def record(p):return {'bytes':p.stat().st_size,'sha256':sha(p)}
def inventory(p):return {f.relative_to(p).as_posix():record(f) for f in p.rglob('*') if f.is_file()}
def write(name,value):(OUT/name).write_text(json.dumps(value,indent=2)+'\n',encoding='utf-8')
def git(repo,*args,data=None):return subprocess.check_output(['git','-C',str(repo),*args],input=data,creationflags=0x08000000)
terminal=load(OLD/'terminal.json');result=load(OLD/'build-process/result.json');assert terminal['passed'] is terminal['build_execution_accepted'] is terminal['scientific_worker_admitted'] is False and terminal['protected_runtimes_unchanged'] is True and terminal['actual_native_tests_executed']==terminal['actual_model_runs']==0
assert result['returncode']==0 and result['execution']=='descendants_remaining' and result['all_processes_closed'] is True and result['descendants_at_main_exit']==[15228]
api=_Windows();k=C.WinDLL('kernel32',use_last_error=True);op=k.OpenJobObjectW;op.argtypes=(W.DWORD,W.BOOL,W.LPCWSTR);op.restype=W.HANDLE;C.set_last_error(0);handle=op(4,False,result['job_name'])
if handle:
 try:assert not api.pids(handle);kernel={'state':'openable_empty','pids':[]}
 finally:api.close(handle)
else:assert C.get_last_error()==2;kernel={'state':'absent','winerror':2,'pids':[]}
closure=source_closure(SOURCE);assert closure==load(OLD/'source-for-build.json') and closure['root']['head']==ROOT and len(closure)==8
write('source-after.json',closure);write('kernel-closure.json',{'job_name':result['job_name'],**kernel});(OUT/'CMakeCache-after.txt').write_bytes((BUILD/'CMakeCache.txt').read_bytes());write('candidate-runtime-files.json',inventory(RUNTIME))
for name in ('runtime-fixture-identity-windows-a2','runtime-a6','runtime-windows-assigned-sdk-a1'):
 fresh=inventory(BASE/name);assert fresh==load(OLD/(name+'-before.json'))==load(OLD/(name+'-after.json'));write(name+'-fresh.json',fresh)
text=(OLD/'build-process/stdout.log').read_text(encoding='utf-8',errors='replace');compiled=[line for line in text.splitlines() if 'Building CXX object' in line];linked=[line for line in text.splitlines() if 'Linking CXX executable' in line];assert compiled and linked
write('compile-link-observation.json',{'compile_lines':compiled,'link_lines':linked,'actual_compile_observed':True,'compiler_exit_zero':True,'backend_execution':result['execution'],'build_admitted':False,'lingering_pid_identity':'unknown','scientific_worker_admitted':False,'native_tests':0,'model_runs':0})
obj=BUILD/'Libraries/Nmsdk-PulseLib/CMakeFiles/Nmsdk-PulseLib.core.dir/Core/TimeLearner/NativeCompositeTrainingEvidence.cpp.obj';assert obj.is_file();write('diagnostic-object-preimage.json',{'path':str(obj),**record(obj),'mutated':False})
cc=BUILD/'compile_commands.json';matches=[]
if cc.is_file():
 for entry in load(cc):
  if str(entry.get('file','')).replace('\\','/').endswith('/Core/TimeLearner/NativeCompositeTrainingEvidence.cpp') and 'Nmsdk-PulseLib.core.dir' in entry.get('command',''):matches.append(entry)
write('diagnostic-compile-command.json',{'compile_database_exists':cc.is_file(),'entries':matches,'executed':False})
(OUT/'producer.txt').write_bytes(Path(__file__).read_bytes());files={}
for label,folder in [('job',OLD),('audit',OUT)]:
 for p in folder.rglob('*'):
  if p.is_file() and not p.is_symlink() and not (label=='job' and 'a1-preserved' in p.relative_to(folder).parts):files[label+'/'+p.relative_to(folder).as_posix()]=p
for name in ['windows-composite-service-build-a2.py','windows-composite-service-build-a2.cmd','windows-composite-service-build-a2-plan.json','windows-composite-service-build-a2-task.xml','windows-composite-service-build-a2.stdout.log','windows-composite-service-build-a2.stderr.log']:
 p=BASE/name;assert p.is_file();files['launcher/'+name]=p
bundle=create_native_bundle(files,OUT/'packed',dictionary_bytes=32*1024**2);repo=BASE/'evidence-windows-composite-service-build-a2-refusal';assert not repo.exists();repo.mkdir();git(repo,'init','--quiet');git(repo,'config','core.autocrlf','false')
packs=list((BASE/'source-composite-archive-root-win-a1/.git/objects/pack').glob('*.pack'));assert len(packs)==1
with packs[0].open('rb') as f:subprocess.run(['git','-C',str(repo),'index-pack','--stdin','--promisor'],stdin=f,stdout=subprocess.PIPE,check=True,creationflags=0x08000000)
(repo/'.git/shallow').write_text(ROOT+'\n',encoding='ascii',newline='\n')
def tree(old,changes):
 entries={}
 if old:
  for item in git(repo,'ls-tree','-z',old).split(b'\0'):
   if item:
    meta,name=item.split(b'\t',1);entries[name.decode('utf-8')]=tuple(meta.decode('ascii').split())
 groups={}
 for name,value in changes.items():
  head,sep,tail=name.partition('/')
  if sep:groups.setdefault(head,{})[tail]=value
  else:entries[head]=value
 for name,group in groups.items():entries[name]=('040000','tree',tree(entries[name][2] if name in entries else None,group))
 payload=b''.join((' '.join(value)+'\t'+name).encode('utf-8')+b'\0' for name,value in entries.items());return git(repo,'mktree','--missing','-z',data=payload).decode('ascii').strip()
prefix='Reports/StructTrain/TimeLearner/windows-composite-service-build-a2-refusal';scope={'kind':'windows_compile_exit_zero_descendants_refusal','source_root':ROOT,'pulse':'f925e37247bb987980fce80da47831a1c31d04c9','original_failure_preserved':True,'build_admitted':False,'backend_execution':result['execution'],'all_owned_processes_closed':True,'remaining_pid_at_main_exit':15228,'remaining_pid_identity':'unknown','protected_runtimes_unchanged':True,'actual_native_tests':0,'actual_model_runs':0,'scientific_worker_admitted':False,'whole_plan_complete':False,'prior_A1_evidence':'fd763b2106ce5829738115286a7a807298f6dc1f'}
payloads={prefix+'/primary.tar.xz':(OUT/'packed/primary.tar.xz').read_bytes(),prefix+'/bundle.json':(json.dumps(bundle,indent=2)+'\n').encode(),prefix+'/scope.json':(json.dumps(scope,indent=2)+'\n').encode()};changes={name:('100644','blob',git(repo,'hash-object','-w','--stdin',data=raw).decode().strip()) for name,raw in payloads.items()}
commit=git(repo,'-c','user.name=Codex','-c','user.email=codex@openai.com','commit-tree',tree(git(repo,'rev-parse',ROOT+'^{tree}').decode().strip(),changes),'-p',ROOT,data=b'Preserve Windows A2 compiler success and owned descendant refusal without admission\n').decode().strip();git(repo,'update-ref','refs/heads/evidence',commit)
assert set(git(repo,'diff','--name-status',ROOT,commit).decode().splitlines())=={'A\t'+name for name in payloads}
print(json.dumps({'commit':commit,'parent':ROOT,'repository':str(repo),'prefix':prefix,'archive_bytes':bundle['archive_bytes'],'archive_sha256':bundle['archive_sha256'],'members':len(files),'compile_commands_found':len(matches),'native_admission':False}),flush=True)

from pathlib import Path
import os,sys,json,subprocess,ctypes
sys.dont_write_bytecode=True;os.environ['GIT_NO_LAZY_FETCH']='1'
BASE=Path('C:/Projects/TimeLearnerWorker');SOURCE=BASE/'source-windows-job-drain-034-api-a1';OUT=BASE/'jobs/windows-composite-compile-ab-preservation';ROOT='034b72ff703362500f07ccfbcf0e24408f144a60'
assert not OUT.exists();OUT.mkdir();sys.path.insert(0,str(SOURCE))
from Scripts.StructTrain.TimeLearner.portable_primary import create_native_bundle
from Scripts.StructTrain.TimeLearner.windows_process import _Windows
load=lambda p:json.loads(p.read_text(encoding='utf-8'))
def git(repo,*args,data=None):return subprocess.check_output(['git','-C',str(repo),*args],input=data,creationflags=0x08000000)
api=_Windows();kernel=ctypes.WinDLL('kernel32',use_last_error=True);fn=kernel.OpenJobObjectW;fn.argtypes=(ctypes.c_ulong,ctypes.c_int,ctypes.c_wchar_p);fn.restype=ctypes.c_void_p
files={};receipts={}
for label,grace in [('a4-control',0),('a5-drain',30)]:
 name='windows-composite-compile-'+label;folder=BASE/'jobs'/name;terminal=load(folder/'terminal.json');result=load(folder/'compiler-process/result.json');assert all(terminal['guards'].values()) and result['all_processes_closed'] is True and result['returncode']==0 and terminal['signed_owned_job_drain_seconds']==grace
 ctypes.set_last_error(0);h=fn(4,False,result['job_name'])
 if h:
  try:assert not api.pids(h);closure='openable_empty'
  finally:api.close(h)
 else:assert ctypes.get_last_error()==2;closure='absent'
 receipts[label]={'terminal':terminal,'compiler_result':result,'kernel_state':closure,'actual_object':load(folder/'actual-object.json')}
 for f in folder.rglob('*'):
  if f.is_file() and not f.is_symlink() and 'diagnostic' not in f.relative_to(folder).parts:files[label+'/'+f.relative_to(folder).as_posix()]=f
 for suffix in ['.py','.cmd','-plan.json','-task.xml','.stdout.log','.stderr.log']:
  f=BASE/(name+suffix);assert f.is_file();files[label+'/launcher/'+f.name]=f
assert receipts['a4-control']['compiler_result']['execution']=='descendants_remaining'
(OUT/'receipts.json').write_text(json.dumps(receipts,indent=2)+'\n',encoding='utf-8');files['audit/receipts.json']=OUT/'receipts.json'
bundle=create_native_bundle(files,OUT/'packed',dictionary_bytes=32*1024**2);repo=BASE/'evidence-windows-composite-compile-ab';assert not repo.exists();repo.mkdir();git(repo,'init','--quiet');git(repo,'config','core.autocrlf','false')
packs=list((SOURCE/'.git/objects/pack').glob('*.pack'));assert len(packs)==1
with packs[0].open('rb') as stream:subprocess.run(['git','-C',str(repo),'index-pack','--stdin','--promisor'],stdin=stream,stdout=subprocess.PIPE,check=True,creationflags=0x08000000)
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
prefix='Reports/StructTrain/TimeLearner/windows-composite-compile-ab'
positive=receipts['a5-drain']['compiler_result'];scope={'kind':'windows_actual_compile_signed_owned_job_drain_AB','tools_root':ROOT,'cpp_source_root':'d433acf6ed250e7ed5da781970b3963a51c56a26','pulse':'f925e37247bb987980fce80da47831a1c31d04c9','API26_evidence':'a7333a2f15416642be8b26787900b128d7dc09df','actual_single_compiles':2,'control_signed_grace_seconds':0,'control_backend_execution':receipts['a4-control']['compiler_result']['execution'],'treatment_signed_grace_seconds':30,'treatment_backend_execution':positive['execution'],'treatment_natural_empty':positive['owned_job_drain']['natural_empty'],'both_owned_jobs_kernel_closed':True,'all_source_cache_object_4runtimes_guards_passed':True,'sampled_identity_gaps_retained':True,'full_spawn_history_claimed':False,'A2_remaining_identity':'unknown','A2_A3_reclassified':False,'full_build_accepted':False,'scientific_worker_admitted':False}
payloads={prefix+'/primary.tar.xz':(OUT/'packed/primary.tar.xz').read_bytes(),prefix+'/bundle.json':(json.dumps(bundle,indent=2)+'\n').encode(),prefix+'/scope.json':(json.dumps(scope,indent=2)+'\n').encode()};changes={name:('100644','blob',git(repo,'hash-object','-w','--stdin',data=raw).decode().strip()) for name,raw in payloads.items()}
commit=git(repo,'-c','user.name=Codex','-c','user.email=codex@openai.com','commit-tree',tree(git(repo,'rev-parse',ROOT+'^{tree}').decode().strip(),changes),'-p',ROOT,data=b'Preserve two real compiler controls for explicitly signed bounded owned Job drain\n').decode().strip();git(repo,'update-ref','refs/heads/evidence',commit)
print(json.dumps({'commit':commit,'parent':ROOT,'repository':str(repo),'prefix':prefix,'archive_bytes':bundle['archive_bytes'],'archive_sha256':bundle['archive_sha256'],'members':len(files),'native_admission':False}),flush=True)

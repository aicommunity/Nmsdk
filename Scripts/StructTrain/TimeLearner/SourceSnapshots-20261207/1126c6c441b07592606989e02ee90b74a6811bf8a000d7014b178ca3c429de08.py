from pathlib import Path
import sys,os,json,subprocess,hashlib
sys.dont_write_bytecode=True;os.environ['GIT_NO_LAZY_FETCH']='1'
BASE=Path('C:/Projects/TimeLearnerWorker');SOURCE=BASE/'source-windows-job-drain-034-api-a1';OLD=BASE/'jobs/windows-job-drain-api-a2';OUT=BASE/'jobs/windows-job-drain-api-a2-preservation';ROOT='034b72ff703362500f07ccfbcf0e24408f144a60'
assert not OUT.exists();OUT.mkdir();sys.path.insert(0,str(SOURCE))
from Scripts.StructTrain.TimeLearner.portable_primary import create_native_bundle
load=lambda p:json.loads(p.read_text(encoding='utf-8'))
def git(repo,*args,data=None):return subprocess.check_output(['git','-C',str(repo),*args],input=data,creationflags=0x08000000)
terminal=load(OLD/'terminal.json');suite=load(OLD/'actual-unittest-result.json');assert terminal['passed'] is True and terminal['executed_tests']==26 and all(terminal['guards'].values()) and not suite['skipped'] and not suite['failures'] and not suite['errors']
files={'job/'+f.relative_to(OLD).as_posix():f for f in OLD.rglob('*') if f.is_file() and not f.is_symlink()}
for name in ['windows-job-drain-api-a2.py','windows-job-drain-api-a2.cmd','windows-job-drain-api-a2-plan.json','windows-job-drain-api-a2-task.xml','windows-job-drain-api-a2.stdout.log','windows-job-drain-api-a2.stderr.log']:
 f=BASE/name;assert f.is_file();files['launcher/'+name]=f
bundle=create_native_bundle(files,OUT/'packed',dictionary_bytes=32*1024**2);repo=BASE/'evidence-windows-job-drain-api-a2-accepted';assert not repo.exists();repo.mkdir();git(repo,'init','--quiet');git(repo,'config','core.autocrlf','false')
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
prefix='Reports/StructTrain/TimeLearner/windows-job-drain-api-a2-accepted'
scope={'kind':'windows_python_owned_job_drain_gate','source_root':ROOT,'sdk_root':'d433acf6ed250e7ed5da781970b3963a51c56a26','executed_tests':26,'class_setup_skips':0,'assertion_status':'passed','execution_api':'standard unittest.TextTestRunner after maintained strict validation.preflight','production_validation_run_suite_used':False,'prior_bootstrap_failure':'2e966e03848a184611df82882eb11990f952af51','all_source_cache_4runtime_guards_passed':True,'scientific_worker_admitted':False,'A2_A3_reclassified':False}
payloads={prefix+'/primary.tar.xz':(OUT/'packed/primary.tar.xz').read_bytes(),prefix+'/bundle.json':(json.dumps(bundle,indent=2)+'\n').encode(),prefix+'/scope.json':(json.dumps(scope,indent=2)+'\n').encode()};changes={name:('100644','blob',git(repo,'hash-object','-w','--stdin',data=raw).decode().strip()) for name,raw in payloads.items()}
commit=git(repo,'-c','user.name=Codex','-c','user.email=codex@openai.com','commit-tree',tree(git(repo,'rev-parse',ROOT+'^{tree}').decode().strip(),changes),'-p',ROOT,data=b'Preserve Windows 26 actual production Job API controls and preserved default refusal\n').decode().strip();git(repo,'update-ref','refs/heads/evidence',commit)
print(json.dumps({'commit':commit,'parent':ROOT,'repository':str(repo),'prefix':prefix,'archive_bytes':bundle['archive_bytes'],'archive_sha256':bundle['archive_sha256'],'members':len(files),'native_admission':False}),flush=True)

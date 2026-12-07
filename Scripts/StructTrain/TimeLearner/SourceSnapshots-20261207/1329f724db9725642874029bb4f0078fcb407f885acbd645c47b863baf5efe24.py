from pathlib import Path
import os,sys,json,hashlib,subprocess,io,datetime,shutil
BASE=Path('/home/user/timelearner-refactor');ROOT='bf163c2dc9eb8932193b22b48f82b5aaa1caaa09';TOOL=BASE/'source-duplicate-static-retirement-publication-elder-a3';STATIC_SOURCE=BASE/'source-composite-archive-root-elder-a3';STATIC_ROOT='6dacdb3d4fb3245649aba3a5d69ba8f83f611c8e';JOB='s02-duplicate-static-retirement-elder-a4';OUT=BASE/'readbacks'/JOB;CONTAINER=Path(str(OUT)+'-container');SUPERVISOR=BASE/'readbacks/launch-duplicate-static-retirement-elder-a4.log'
sys.dont_write_bytecode=True;sys.path.insert(0,str(TOOL));os.environ['GIT_NO_LAZY_FETCH']='1';os.environ['GIT_OPTIONAL_LOCKS']='0'
from Scripts.StructTrain.TimeLearner.collector_provenance import capture_owned_supervisor,describe_collection
from Scripts.StructTrain.TimeLearner.contained_process import inspect
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
from Scripts.StructTrain.TimeLearner.portable_primary import create_native_bundle
from Scripts.StructTrain.TimeLearner.runtime import digest_json
load=lambda p:json.loads(p.read_text());sha=lambda b:hashlib.sha256(b).hexdigest()
def git(repo,*args,data=None):return subprocess.check_output(['git','-C',str(repo),*args],input=data)
def rec(p):raw=p.read_bytes();return {'bytes':len(raw),'sha256':sha(raw)}
def inventory(root):
 result={}
 for p in root.rglob('*'):
  assert not p.is_symlink()
  if p.is_file():result[p.relative_to(root).as_posix()]=rec(p)
 return result
registry=Reservations.open_existing(BASE/'resource-reservations.sqlite3')
def closed():
 v=inspect(CONTAINER);assert v['all_processes_closed'] and v['state']['MainPID']=='0' and not v['state']['ControlGroup'] and not Path('/sys/fs/cgroup'+v['binding']['control_group']).exists()
 rows=[r for r in registry.inspect()['leases'] if r['job_id']==JOB];assert len(rows)==1 and rows[0]['state']=='released';return {'kernel':v,'lease':rows[0]}
fresh=closed();binding=load(CONTAINER/'owned-unit.json');request=load(CONTAINER/'request.json');assert binding==fresh['kernel']['binding'] and binding['request_sha256']==request['sha256'] and request['memory_bytes']==256*1024**2 and request['tasks']==32 and request['maximum_wall_seconds']==1200
terminal=load(OUT/'terminal.json');receipt=load(OUT/'receipt.json');plan=load(OUT/'approved-plan.json');ledger=load(OUT/'retirement-ledger.json');assert terminal['cleanup_complete'] and terminal['removed_files']==89 and terminal['guard_observations']==92 and not terminal['heartbeat_errors'] and terminal['CPP_or_model_runs']==0
assert rec(OUT/'approved-plan.json')['sha256']=='923bd5a49e0bbf6893d9fad350a2380dc104f26ebe366bad05dae298c0571406' and len(plan['rows'])==89 and plan['bytes_planned']==765663074 and receipt['files_removed']==89 and receipt['logical_bytes_removed']==765663074 and receipt['all_retained_copies_verified']
assert ledger['removed']==plan['rows'] and ledger['source_tool_root']==STATIC_ROOT and ledger['non_target_manifests_before_after_equal'] and not ledger['ELF_INI_logs_primary_models_source_commonbuild_deleted'] and not ledger['historical_runtime_manifests_unchanged_claim']
assert load(OUT/'non-target-files-before.json')==load(OUT/'non-target-files-after.json') and len(load(OUT/'non-target-files-after.json'))==419
beforeLinks=load(OUT/'retained-symlinks-before.json');afterLinks=load(OUT/'retained-symlinks-after.json');assert beforeLinks==afterLinks=={v['path']:v for v in load(OUT/'approved-retained-symlinks.json')['postclosure_lstat_readlink_snapshot']} and len(afterLinks)==29
for path,expected in afterLinks.items():
 p=Path(path);st=p.lstat();assert p.parent.resolve(strict=True)==p.parent and not any(q.is_symlink() for q in p.parents) and __import__('stat').S_ISLNK(st.st_mode) and [st.st_dev,st.st_ino,st.st_size,st.st_mtime_ns,st.st_ctime_ns,st.st_nlink]==expected['identity'] and os.readlink(p)==expected['link_text']
assert ledger['retained_symlinks_before_after_equal'] and ledger['retained_symlinks_after']==afterLinks
before=load(OUT/'all-runtime-files-before.json');after=load(OUT/'all-runtime-files-after.json');assert before==ledger['runtime_before'] and after==ledger['runtime_after'] and len(before)==len(after)==24 and sum(len(v) for v in before.values())==508 and sum(len(v) for v in after.values())==419
targets={r['target']['path'] for r in plan['rows']};assert all(not (BASE/p).exists() for p in targets)
for name,files in after.items():
 for p,r in files.items():assert rec(BASE/name/p)=={'bytes':r['bytes'],'sha256':r['sha256']}
for r in plan['rows']:
 p=r['keeper']['path'];assert p not in targets and rec(BASE/p)=={'bytes':r['keeper']['identity'][2],'sha256':r['keeper']['sha256']}
journal=[json.loads(line) for line in (OUT/'unlink-journal.jsonl').read_text().splitlines()];assert len(journal)==180 and journal[0]=={'event':'validated_plan','plan':plan} and journal[-1]==receipt
for i,r in enumerate(plan['rows']):assert journal[1+2*i]=={'event':'unlink_intent',**r} and journal[2+2*i]=={'event':'unlinked',**r}
guards=[json.loads(line) for line in (OUT/'fresh-preunlink-guards.jsonl').read_text().splitlines()];assert len(guards)==92 and [v['index'] for v in guards]==list(range(92))
for v in guards:
 assert len(v['kernel81'])==81 and all(r['MainPID']=='0' and not r['ControlGroup'] for r in v['kernel81']) and len(v['owner192'])==192 and not any(r['same_identity_alive'] for r in v['owner192']) and v['held_lease_token']==fresh['lease']['token'] and not v['universal_process_absence_claim']
 assert not v['process_visibility']['matches'] and all(r['matches_approved_baseline'] for r in v['process_visibility']['unreadable_contexts'])
guard=load(CONTAINER/'guard-final.json');assert not guard['guard_triggered'] and guard['outer_closed']
priorA3=inspect(BASE/'readbacks/s02-duplicate-static-retirement-elder-a3-container');assert priorA3['all_processes_closed'] and priorA3['state']['LoadState']=='loaded' and priorA3['state']['ExecMainStatus']=='1' and priorA3['state']['MainPID']=='0' and not priorA3['state']['ControlGroup']
module='Scripts/StructTrain/TimeLearner/static_archive_cleanup.py';assert git(STATIC_SOURCE,'rev-parse','HEAD').decode().strip()==STATIC_ROOT and (STATIC_SOURCE/module).read_bytes()==git(STATIC_SOURCE,'show',STATIC_ROOT+':'+module) and sha((STATIC_SOURCE/module).read_bytes())=='3186e66808ff58f25b801db8e9cc785545eb38e0344d7b43080739031fc963a2'
assert git(TOOL,'rev-parse','HEAD').decode().strip()==ROOT and not git(TOOL,'status','--porcelain','--untracked-files=no','--ignore-submodules=all').strip() and not (TOOL/'.git/objects/info/alternates').exists()
toolLedger={}
for p in sorted((TOOL/'Scripts/StructTrain/TimeLearner').glob('*.py')):
 relative=p.relative_to(TOOL).as_posix();raw=git(TOOL,'show',ROOT+':'+relative);assert p.read_bytes()==raw;toolLedger[relative]={'bytes':len(raw),'sha256':sha(raw),'git_blob':git(TOOL,'rev-parse',ROOT+':'+relative).decode().strip()}
assert len(toolLedger)==177
stage=BASE/'publication-duplicate-static-retirement-elder-a4'/'observer-a1';stage.mkdir(parents=True,exist_ok=False)
def write(n,v):p=stage/n;p.write_text(json.dumps(v,indent=2,allow_nan=False)+'\n');return p
beforeOUT=inventory(OUT);beforeController=inventory(CONTAINER);write('collector-tool-projection.json',{'root':ROOT,'materialized_direct_Python_modules':toolLedger,'scope':'Direct package177 Python modules only; tests/SDK/gitlinks/docs not materialized','SDK_build_source_or_runtime_changed':False})
capture=capture_owned_supervisor(CONTAINER,supervisor_log=SUPERVISOR,worker_stdout=CONTAINER/'stdout.log');assert capture.descriptor['binding']==binding
provenance=describe_collection(capture,collector_tool_root=TOOL,compilation_state='not_started',planned_source={'static_maintenance_tool_root':STATIC_ROOT,'approved_plan_sha256':terminal['approved_plan_sha256'],'scope':'Exact89 derived AR duplicate retirement, no CPP/model run'},actual_sdk_source=None,compiled_runtime=None)
write('collection-provenance.json',provenance);staged=capture.materialize(stage,stage/'bound-inputs')
future={'kind':'post_retirement_runtime_baselines','schema_version':1,'job':JOB,'approved_plan_sha256':terminal['approved_plan_sha256'],'lineage':'Original historical before manifests remain in immutable artifacts. This separate ledger records explicit AR retirement; current runtime unchanged is not claimed.','runtime_manifests_after':{n:{p:{'bytes':r['bytes'],'sha256':r['sha256']} for p,r in v.items()} for n,v in after.items()},'retained_symlinks_after':afterLinks,'removed_relative_paths':sorted(targets),'ELF_INI_logs_primary_models_source_commonbuild_deleted':False,'scientific_verdict':None};write('future-runtime-baselines.json',future)
facts={'kind':'exact89_duplicate_static_AR_retirement_completed','schema_version':1,'approved_plan_sha256':terminal['approved_plan_sha256'],'static_tool_root':STATIC_ROOT,'collector_tool_root':ROOT,'receipt':receipt,'guard':guard,'fresh_kernel_and_lease':fresh,'guard_observations':len(guards),'each_guard_known_kernel_units':81,'each_guard_legacy_owner_records':192,'only_two_reviewed_OS_helper_visibility_exceptions':True,'universal_process_absence_claim':False,'all24_runtime_non_target_file_manifests_equal':True,'preserved_non_target_files':419,'preserved_non_target_symlinks':29,'original_A3_failure':priorA3,'client_launcher_presentation_error_after_Popen_preserved':True,'client_failure_did_not_restart_or_invalidate_completed_worker':True,'retained_keeper_bytes_verified':True,'whole_runtime_historical_unchanged_claim':False,'space_before':load(OUT/'space-before.json'),'space_after':load(OUT/'space-after.json'),'actual_current_free_bytes':shutil.disk_usage(BASE).free,'CPP_models_or_tests_run':False,'scientific_verdict':None,'whole_plan_complete':False,'created_utc':datetime.datetime.now(datetime.timezone.utc).isoformat()};write('verification.json',facts);(stage/'publisher-source.py').write_bytes(Path(__file__).read_bytes())
files={}
for label,folder in [('worker',OUT),('controller',CONTAINER),('observer',stage)]:
 for p in folder.rglob('*'):
  if p.is_file():files[JOB+'/'+label+'/'+p.relative_to(folder).as_posix()]=p
for logical,path in staged.items():files[JOB+'/'+logical]=path
for label in ['worker','supervisor']:
 p=Path('/tmp/timelearner-duplicate-static-retirement-elder-a4-'+label+'.py');files[JOB+'/original-producers/'+p.name]=p
files[JOB+'/supervisor.log']=SUPERVISOR
for p in Path('/tmp/timelearner-duplicate-static-retirement-elder-a4-client-evidence').iterdir():
 assert p.is_file() and not p.is_symlink();files[JOB+'/original-client-launcher/'+p.name]=p
assert beforeOUT==inventory(OUT) and beforeController==inventory(CONTAINER)
expanded=sum(p.stat().st_size for p in files.values());free=shutil.disk_usage(BASE).free;assert free>=512*1024**2+3*(expanded+2048*len(files))+64*1024**2
bundle=create_native_bundle(files,stage/'packed',dictionary_bytes=32*1024**2);assert beforeOUT==inventory(OUT) and beforeController==inventory(CONTAINER)
publication=write('publication-verification.json',{'facts':facts,'worker_controller_unchanged':True,'fresh_after_bundle':closed(),'archive_members':len(files),'space_preflight_free_bytes':free,'expanded_member_bytes':expanded})
repo=BASE/'evidence-duplicate-static-retirement-elder-a4';assert not repo.exists();subprocess.run(['git','init','--quiet',str(repo)],check=True)
for pack in (TOOL/'.git/objects/pack').glob('*.pack'):
 with pack.open('rb') as stream:subprocess.run(['git','-C',str(repo),'index-pack','--stdin','--promisor'],stdin=stream,stdout=subprocess.PIPE,check=True)
(repo/'.git/shallow').write_text(ROOT+'\n')
def rg(*args,data=None):return git(repo,*args,data=data).decode().strip()
prefix='Reports/StructTrain/TimeLearner/'+JOB;payloads={prefix+'/primary.tar.xz':(stage/'packed/primary.tar.xz').read_bytes(),prefix+'/bundle.json':(stage/'packed/bundle.json').read_bytes(),prefix+'/verification.json':(stage/'verification.json').read_bytes(),prefix+'/publication-verification.json':publication.read_bytes()}
def tree(previous,changes):
 entries={}
 if previous:
  for raw in git(repo,'ls-tree','-z',previous).split(b'\0'):
   if raw:
    h,n=raw.split(b'\t',1);mode,kind,oid=h.decode().split();entries[n.decode()]=(mode,kind,oid)
 groups={}
 for name,value in changes.items():
  first,sep,rest=name.partition('/')
  if sep:groups.setdefault(first,{})[rest]=value
  else:entries[first]=('100644','blob',rg('hash-object','-w','--stdin',data=value))
 for name,sub in groups.items():
  old=entries.get(name);entries[name]=('040000','tree',tree(old[2] if old else None,sub))
 return rg('mktree','-z','--missing',data=b''.join((mode+' '+kind+' '+oid+'\t'+name).encode()+b'\0' for name,(mode,kind,oid) in sorted(entries.items())))
commit=rg('-c','user.name=Codex','-c','user.email=codex@openai.com','commit-tree',tree(rg('rev-parse',ROOT+'^{tree}'),payloads),'-p',ROOT,data=b'Publish exact89 duplicate static AR retirement and keeper manifests\n');rg('update-ref','refs/heads/evidence',commit);pack=stage/'evidence.pack'
with pack.open('xb') as stream:subprocess.run(['git','-C',str(repo),'pack-objects','--stdout','--revs'],input=(commit+'\n^'+ROOT+'\n').encode(),stdout=stream,check=True)
result={'evidence_commit':commit,'parent':ROOT,'prefix':prefix,'archive_members':len(files),'archive_bytes':bundle['archive_bytes'],'archive_sha256':bundle['archive_sha256'],'pack_path':str(pack),'pack':rec(pack),'original_passed':True,'client_launcher_presentation_failed':True,'free_disk_after_publication':shutil.disk_usage(BASE).free};write('publication-result.json',result);print(json.dumps(result),flush=True)

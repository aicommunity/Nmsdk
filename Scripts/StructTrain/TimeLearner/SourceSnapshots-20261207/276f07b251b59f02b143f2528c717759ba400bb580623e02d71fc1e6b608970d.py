from pathlib import Path
import os,sys,json,hashlib,sqlite3,subprocess,tarfile,lzma,datetime,stat,io,shutil
base=Path('/home/user/timelearner-refactor');tool=base/'source-publication-lock-recovery-a2';parent='10d45ed93f08928a9992a3cf569c6a4938cdcd64';job='s02-elder-duplicate-fetchcontent-retention-a1';out=base/'readbacks'/job;container=Path(str(out)+'-container');stage=base/'publication-elder-duplicate-fetchcontent-retention-a1';stage.mkdir(exist_ok=False);retained=base/'dependency-retention/llama1971-kompute4565';names=['build-dataset-clock-asan-a1','build-initial-threshold-normal-a4','build-capacitance-state-normal-b1'];targets=[base/name/'_deps/llama_cpp-src' for name in names]
sys.dont_write_bytecode=True;sys.path.insert(0,str(tool))
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
from Scripts.StructTrain.TimeLearner.worker_dependency import inspect_worker_dependency
load=lambda p:json.loads(p.read_text())
def sha(p):
 h=hashlib.sha256()
 with p.open('rb') as stream:
  for chunk in iter(lambda:stream.read(1024**2),b''):h.update(chunk)
 return h.hexdigest()
def record(p):return {'bytes':p.stat().st_size,'sha256':sha(p)}
def inventory(p):return {v.relative_to(p).as_posix():record(v) for v in p.rglob('*') if v.is_file()}
def git(repo,*args,data=None):return subprocess.check_output(['git','-C',str(repo),*args],input=data,env=dict(os.environ,GIT_OPTIONAL_LOCKS='0'))
def write(name,value):p=stage/name;p.write_text(json.dumps(value,indent=2)+'\n');return p
assert git(tool,'rev-parse','HEAD').decode().strip()==parent
c=sqlite3.connect('file:'+str(base/'resource-reservations.sqlite3')+'?mode=ro',uri=True)
try:metadata=dict(c.execute('select key,value from metadata'))
finally:c.close()
registry=Reservations(base/'resource-reservations.sqlite3',capacity=json.loads(metadata['capacity']))
def fresh():
 value=inspect_worker_dependency(container,registry,job);closed=value['closure'];assert value['state']=='ready' and value['reservation_state']=='released' and closed['all_processes_closed'] and closed['state']['LoadState']=='not-found'
 assert closed['binding']['unit']=='timelearner-0489dc73-f206-458b-971d-ce8b3064793b.service' and closed['binding']['invocation_id']=='f967ce068614487a8ebcd18bdadc23b2' and closed['binding']['request_sha256']=='b1314228dc12fffa4a6127d8668f6dbf7d118d1c22437950d06048356ba3ee6c'
 return value
closure=fresh();before=inventory(out);controllerBefore=inventory(container);terminal=load(out/'terminal.json');result=load(out/'result.json');assert terminal['thirdparty_duplicate_cache_maintenance_passed'] and not terminal['heartbeat_errors'] and not (out/'exception.json').exists()
assert result['mode']=='standalone_pinned_current_tree' and result['deleted_targets']==list(map(str,targets)) and all(not p.exists() for p in targets) and result['retained_path']==str(retained)
assert result['free_initial']==487743488 and result['free_before_delete_after_retention']==357634048 and result['free_after']==1853362176
assert load(out/'registry-metadata-before-after.json')['unchanged'] and load(out/'registry-metadata-before-after.json')['before']==metadata
preimages={};expected=[]
for name,target in zip(names,targets):
 pre=load(out/'preimages'/ (name+'.json'));assert pre['target']==str(target) and pre['root_identity']['uid']==1000;preimages[str(target)]=pre
 expected += [(str(target),rel) for rel in pre['files']]
 for rel,row in load(out/'preserved'/(name+'.json')).items():
  p=base/name/rel;s=p.lstat();assert s.st_dev==row['device'] and s.st_ino==row['inode'] and s.st_size==row['bytes'] and s.st_mode==row['mode'] and s.st_mtime_ns==row['mtime_ns']
  if row['kind']=='regular':assert record(p)=={'bytes':row['bytes'],'sha256':row['sha256']}
  else:assert p.is_symlink() and os.readlink(p)==row['target']
 binding=load(out/'build-bindings'/(name+'.json'));assert sha(base/name/'CMakeCache.txt')==binding['CMakeCache']['sha256'] and (base/name/'CMakeCache.txt').read_text()==binding['CMakeCache']['text'] and sha(base/name/'compile_commands.json')==binding['compile_commands_sha256'];assert git(Path(binding['source_root']),'rev-parse','HEAD').decode().strip()==binding['source_head_at_maintenance']
entries=[json.loads(line) for line in (out/'unlink-journal.jsonl').read_text().splitlines()];prepared=[v for v in entries if v['event']=='unlink_prepared'];unlinked=[v for v in entries if v['event']=='unlinked'];assert len(entries)==8802 and len(prepared)==len(unlinked)==4398
assert {(v['target'],v['relative']) for v in prepared}==set(expected)=={(v['target'],v['relative']) for v in unlinked}
for beforeEntry,afterEntry in zip(prepared,unlinked):
 assert beforeEntry['target']==afterEntry['target'] and beforeEntry['relative']==afterEntry['relative'] and beforeEntry['identity']==preimages[beforeEntry['target']]['files'][beforeEntry['relative']] and beforeEntry['identity']['inode']==afterEntry['inode'] and beforeEntry['identity']['bytes']==afterEntry['bytes']
assert sum(v['event']=='target_delete_begin' for v in entries)==sum(v['event']=='target_delete_complete' for v in entries)==3
for index in range(3):
 proof=load(out/('fresh-target-proof-'+str(index)+'.json'));assert proof['all_tracked_bytes_equal'] and proof['whole_preimage_unchanged'] and proof['free_bytes']>=128*1024**2
for label in ['initial','before-target-0','before-target-1','before-target-2']:
 processes=load(out/'process-checks'/(label+'.json'));assert not processes['matched_targets'] and not processes['unrecognized_unreadable_current_uid_contexts'];assert not load(out/'declared-plan-checks'/(label+'.json'))['unretired_plan_references']
retention=load(out/'validated-retention.json');assert retention['all_original_preimages_unchanged'] and retention['main_files']==1115 and retention['kompute_files']==297 and retention['tracked_bytes']==82127453 and retention['free_after_retention']>=128*1024**2
# Revalidate the retained current tree against its own standalone Git object store.
retainedProof=[]
for key,path,pin in [('main',retained,'1971adf55e3ebbfab83771d6174d37b77c352c71'),('kompute',retained/'ggml/src/ggml-kompute/kompute','4565194ed7c32d1d2efa32ceab4d3c6cae006306')]:
 assert path.resolve()==path and git(path,'rev-parse','HEAD').decode().strip()==pin and not git(path,'status','--porcelain','--untracked-files=all','--ignore-submodules=none')
 manifest=load(out/'tracked-manifests'/('retained-final-'+key+'.json'));assert manifest['commit']==pin
 for phase in ['original-0','original-1','original-2','retained-initial','retained-before-target-0','retained-before-target-1','retained-before-target-2']:
  previous=load(out/'tracked-manifests'/(phase+'-'+key+'.json'));assert previous==manifest
 records=list(manifest['files'].items());raw=git(path,'cat-file','--batch',data=b''.join((row['git_blob']+'\n').encode() for _,row in records));cursor=0
 for rel,row in records:
  edge=raw.index(b'\n',cursor);head=raw[cursor:edge].split();size=int(head[2]);blob=raw[edge+1:edge+1+size];assert head[0].decode()==row['git_blob'] and head[1]==b'blob' and len(blob)==row['bytes'] and hashlib.sha256(blob).hexdigest()==row['sha256'] and raw[edge+1+size:edge+2+size]==b'\n';cursor=edge+2+size;p=path/rel
  if row['git_mode']=='120000':assert p.is_symlink() and os.readlink(p).encode()==blob
  else:assert record(p)=={'bytes':row['bytes'],'sha256':row['sha256']}
 assert cursor==len(raw) and not (path/'.git/objects/info/alternates').exists();check=subprocess.run(['git','-C',str(path),'fsck','--full','--strict','--no-reflogs','--no-progress'],stdout=subprocess.PIPE,stderr=subprocess.PIPE,env=dict(os.environ,GIT_OPTIONAL_LOCKS='0'),check=True)
 retainedProof.append({'path':str(path),'commit':pin,'tree':manifest['tree'],'tracked_files':len(records),'fsck_stdout':check.stdout.decode(),'fsck_stderr':check.stderr.decode(),'standalone_current_tree':True,'no_alternates':True})
write('retained-source-postclosure-verification.json',retainedProof);write('fresh-operational-closure.json',closure)
facts={'kind':'elder_verified_duplicate_fetchcontent_retention_and_cleanup','schema_version':1,'tool_root':parent,'original_terminal_success':True,'retention_mode':'standalone_pinned_current_tree','retention_path':str(retained),'retention_main_commit':'1971adf55e3ebbfab83771d6174d37b77c352c71','retention_main_tree':'a7d86f3fb76ebb753d318320c94502a408fa1ccf','retention_kompute_commit':'4565194ed7c32d1d2efa32ceab4d3c6cae006306','retained_tracked_files':1412,'retained_tracked_bytes':82127453,'retained_source_reverified_before_each_target':True,'deleted_literal_thirdparty_clone_roots':list(map(str,targets)),'unlinked_files_and_symlinks':len(unlinked),'per_unlink_preimage_and_postevent_journal_entries':len(entries),'deleted_regular_logical_bytes':result['deleted_regular_logical_bytes'],'deleted_allocated_bytes_inventory':result['deleted_allocated_bytes_inventory'],'free_initial':result['free_initial'],'free_after_retention_before_deletion':result['free_before_delete_after_retention'],'free_after_cleanup_result':result['free_after'],'free_at_terminal':terminal['free_bytes'],'free_at_observer':shutil.disk_usage(base).free,'net_free_increase_at_result':result['free_after']-result['free_initial'],'physical_free_guard_bytes':128*1024**2,'conservative_retention_bound_bytes':load(out/'retention-plan.json')['conservative_upper_bytes'],'standalone_current_tree_no_alternates':True,'all_other_three_build_files_configs_compilecommands_logs_otherdeps_preserved':True,'bound_private_source_HEADs_unchanged':True,'global_reservation_capacity_and_metadata_unchanged':True,'whole_worker_reservation_released':True,'owned_kernel_unit_and_group_absent':True,'process_guard_scope':'Worker UID and all framework leases; exact baseline PAM/SSH-agent plus owned SSH launch ancestry exceptions, privileged other UID OS contexts not fully inspected','project_git_source_runtime_learner_models_or_primary_experiment_data_deleted':False,'thirdparty_tracked_vocab_fixture_data_removed_only_after_duplicate_retention':True,'new_cpp_or_model_execution':False,'scientific_verdict':None,'whole_plan_complete':False,'created_utc':datetime.datetime.now(datetime.timezone.utc).isoformat()}
write('verification.json',facts);(stage/'publisher-source.py').write_bytes(Path(__file__).read_bytes())
files={}
for label,folder in [('worker',out),('controller',container),('observer',stage)]:
 for p in folder.rglob('*'):
  if p.is_file():files[job+'/'+label+'/'+p.relative_to(folder).as_posix()]=p
for label in ['worker','supervisor']:
 p=Path('/tmp/timelearner-'+job+'-'+label+'.py');assert p.is_file();files[job+'/original-producers/'+p.name]=p
assert (out/'producer.py').read_bytes()==Path('/tmp/timelearner-'+job+'-worker.py').read_bytes();files[job+'/supervisor.log']=base/'readbacks'/('launch-'+job+'.log')
archive=stage/'primary.tar.xz'
with lzma.open(archive,'wb',format=lzma.FORMAT_XZ,filters=[{'id':lzma.FILTER_LZMA2,'dict_size':32*1024**2}]) as stream:
 with tarfile.open(fileobj=stream,mode='w|') as tar:
  for name,path in sorted(files.items()):
   raw=path.read_bytes();member=tarfile.TarInfo(name);member.size=len(raw);member.mode=0o644;tar.addfile(member,io.BytesIO(raw))
bundle={'kind':'thirdparty_cache_maintenance_primary','schema_version':1,'members':{name:record(path) for name,path in files.items()},'archive_bytes':archive.stat().st_size,'archive_sha256':sha(archive),'compression':{'codec':'xz-lzma2','dictionary_bytes':32*1024**2},'numeric_or_model_results':False};write('bundle.json',bundle)
assert inventory(out)==before and inventory(container)==controllerBefore
publication=write('publication-verification.json',{'facts':facts,'original_worker_and_controller_unchanged':True,'fresh_closed_worker_after_archive':fresh(),'archive_members':len(files),'archive_writer':'stdlib tarfile/lzma for filesystem metadata; old production tool has no portable_primary module'})
repo=base/'evidence-elder-duplicate-fetchcontent-retention-a1';assert not repo.exists();subprocess.run(['git','init','--quiet',str(repo)],check=True)
for pack in (tool/'.git/objects/pack').glob('*.pack'):
 with pack.open('rb') as stream:subprocess.run(['git','-C',str(repo),'index-pack','--stdin','--promisor'],stdin=stream,stdout=subprocess.PIPE,check=True)
(repo/'.git/shallow').write_text(parent+'\n')
def rg(*args,data=None):return git(repo,*args,data=data).decode().strip()
prefix='Reports/StructTrain/TimeLearner/'+job;payloads={prefix+'/primary.tar.xz':archive.read_bytes(),prefix+'/bundle.json':(stage/'bundle.json').read_bytes(),prefix+'/verification.json':(stage/'verification.json').read_bytes(),prefix+'/publication-verification.json':publication.read_bytes()}
def tree(previous,changes):
 entries={}
 if previous:
  for item in git(repo,'ls-tree','-z',previous).split(b'\0'):
   if item:
    head,name=item.split(b'\t',1);mode,kind,oid=head.decode().split();entries[name.decode()]=(mode,kind,oid)
 groups={}
 for name,value in changes.items():
  first,sep,rest=name.partition('/')
  if sep:groups.setdefault(first,{})[rest]=value
  else:entries[first]=('100644','blob',rg('hash-object','-w','--stdin',data=value))
 for name,sub in groups.items():
  old=entries.get(name);entries[name]=('040000','tree',tree(old[2] if old else None,sub))
 return rg('mktree','-z','--missing',data=b''.join((mode+' '+kind+' '+oid+'\t'+name).encode()+b'\0' for name,(mode,kind,oid) in sorted(entries.items())))
commit=rg('-c','user.name=Codex','-c','user.email=codex@openai.com','commit-tree',tree(rg('rev-parse',parent+'^{tree}'),payloads),'-p',parent,data=b'Preserve standalone pinned dependency and exact duplicate FetchContent cleanup journal\n');rg('update-ref','refs/heads/evidence',commit);pack=stage/'evidence.pack'
with pack.open('xb') as stream:subprocess.run(['git','-C',str(repo),'pack-objects','--stdout','--revs'],input=(commit+'\n^'+parent+'\n').encode(),stdout=stream,check=True)
answer={'evidence_commit':commit,'parent':parent,'prefix':prefix,'archive_members':len(files),'archive_bytes':bundle['archive_bytes'],'archive_sha256':bundle['archive_sha256'],'pack_path':str(pack),'pack':record(pack),'kind':facts['kind'],'free_after_cleanup_result':result['free_after'],'retained_path':str(retained)};write('publication-result.json',answer);print(json.dumps(answer),flush=True)

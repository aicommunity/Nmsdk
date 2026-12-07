from pathlib import Path
import os,sys,json,hashlib,stat,subprocess,sqlite3,shutil,threading,traceback,time,urllib.parse,re
base=Path('/home/user/timelearner-refactor');tool=base/'source-publication-lock-recovery-a2';job='s02-elder-duplicate-fetchcontent-retention-a1';out=base/'readbacks'/job
builds=[base/name for name in ['build-dataset-clock-asan-a1','build-initial-threshold-normal-a4','build-capacitance-state-normal-b1']]
targets=[path/'_deps/llama_cpp-src' for path in builds];retained=base/'dependency-retention/llama1971-kompute4565';mainPin='1971adf55e3ebbfab83771d6174d37b77c352c71';mainTree='a7d86f3fb76ebb753d318320c94502a408fa1ccf';subRel='ggml/src/ggml-kompute/kompute';subPin='4565194ed7c32d1d2efa32ceab4d3c6cae006306'
minimumFree=128*1024**2;maximumCopy=250*1024**2;env=dict(os.environ,GIT_OPTIONAL_LOCKS='0');sys.dont_write_bytecode=True;sys.path.insert(0,str(tool))
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
out.mkdir(exist_ok=False);registry=None;token=None;thread=None;stop=threading.Event();errors=[];passed=False;deleted=[];journal=None;mode=None

def write(name,value):p=out/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(value,indent=2,allow_nan=False)+'\n');return p
def disk():return shutil.disk_usage(base).free
def guard(extra=0):
 assert disk()>=minimumFree+extra,('physical_space_guard',disk(),minimumFree,extra)
 assert not errors
 if token:registry.validate_paths(token)
def sha_stream(stream):
 h=hashlib.sha256()
 for block in iter(lambda:stream.read(1024**2),b''):h.update(block)
 return h.hexdigest()
def sha(path):
 with path.open('rb') as stream:return sha_stream(stream)
def info(path):
 s=path.lstat();return {'device':s.st_dev,'inode':s.st_ino,'mode':s.st_mode,'uid':s.st_uid,'gid':s.st_gid,'links':s.st_nlink,'bytes':s.st_size,'mtime_ns':s.st_mtime_ns,'allocated_bytes':s.st_blocks*512}
def identity_matches(a,b):return all(a[k]==b[k] for k in ['device','inode','mode','uid','gid','links','bytes','mtime_ns'])
def canonical(path):
 assert path.is_absolute() and path.resolve(strict=True)==path and path.is_relative_to(base) and not path.is_symlink(),str(path)
 current=path
 while current!=base:
  assert not current.is_symlink(),str(current);current=current.parent
 return path

def git(repo,*args):
 guard();p=subprocess.run(['git','-C',str(repo),*args],stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=90,env=env)
 assert p.returncode==0 and not p.stderr,(str(repo),args,p.returncode,p.stderr.decode(errors='replace'));return p.stdout

def stat_inventory(root,skip=None):
 result={}
 for directory,dirs,files in os.walk(root,followlinks=False):
  here=Path(directory);kept=[]
  for name in dirs:
   path=here/name
   if skip and path==skip:continue
   if path.is_symlink():result[path.relative_to(root).as_posix()]={**info(path),'kind':'symlink','target':os.readlink(path)}
   else:canonical(path);kept.append(name)
  dirs[:]=kept
  for name in files:
   path=here/name;value=info(path);rel=path.relative_to(root).as_posix()
   if stat.S_ISLNK(value['mode']):result[rel]={**value,'kind':'symlink','target':os.readlink(path)}
   else:
    assert stat.S_ISREG(value['mode']) and value['uid']==os.getuid();assert path.resolve(strict=True)==path and path.is_relative_to(root)
    result[rel]={**value,'kind':'regular','sha256':sha(path)}
 return result

def semantic(repo,pin,label,expectedTree=None):
 canonical(repo);head=git(repo,'rev-parse','HEAD').decode().strip();tree=git(repo,'rev-parse','HEAD^{tree}').decode().strip();assert head==pin and (expectedTree is None or tree==expectedTree)
 assert not git(repo,'status','--porcelain','--untracked-files=all','--ignore-submodules=none') and not git(repo,'ls-files','--others','--ignored','--exclude-standard')
 refs=git(repo,'for-each-ref','--format=%(refname) %(objectname)').decode();refmap=dict(line.split(' ',1) for line in refs.splitlines());assert not any(key.startswith(('refs/stash','refs/notes/')) for key in refmap)
 heads={key:value for key,value in refmap.items() if key.startswith('refs/heads/')}
 if repo.is_relative_to(retained):assert set(heads)<={'refs/heads/retained-current-tree'}
 else:
  assert len(heads)<=1 and all(value==refmap.get('refs/remotes/origin/'+key.removeprefix('refs/heads/')) for key,value in heads.items())
 assert all(key.startswith(('refs/remotes/origin/','refs/tags/','refs/heads/')) for key in refmap)
 origin=git(repo,'config','--get','remote.origin.url').decode().strip();parsed=urllib.parse.urlsplit(origin);assert parsed.scheme=='https' and parsed.hostname=='github.com' and parsed.username is None and parsed.password is None
 config=git(repo,'config','--local','--list').decode();assert not any(word in config.lower() for word in ['credential.','authorization','password=','token='])
 gitdir=Path(git(repo,'rev-parse','--absolute-git-dir').decode().strip());assert gitdir.resolve()==gitdir and gitdir.is_relative_to(repo if repo.is_relative_to(retained) else next(target for target in targets if repo.is_relative_to(target)))
 assert not (gitdir/'objects/info/alternates').exists();assert not any(p.is_file() and not p.name.endswith('.sample') for p in (gitdir/'hooks').glob('*'))
 write('git-metadata/'+label+'.json',{'path':str(repo),'head':head,'tree':tree,'origin':origin,'refs':refmap,'local_config':config,'gitdir':str(gitdir),'clean_tracked_untracked_and_ignored':True,'no_stash_notes_or_custom_local_branch':True,'history_scope':'Upstream fetch refs recorded as recovery metadata; retention stores pinned current tree only.'})
 records=[];objectIDs={pin,tree};links={}
 for entry in git(repo,'ls-tree','-r','-t','-z','HEAD').split(b'\0'):
  if not entry:continue
  meta,name=entry.split(b'\t',1);mode,kind,oid=meta.decode().split();rel=name.decode();assert not Path(rel).is_absolute() and '..' not in Path(rel).parts and '\\' not in rel and ':' not in rel
  if kind=='tree':objectIDs.add(oid)
  elif kind=='commit':links[rel]=oid
  else:assert mode in ['100644','100755','120000'] and kind=='blob';objectIDs.add(oid);records.append((mode,oid,rel))
 packed=git(repo,'cat-file','--batch',) if False else subprocess.run(['git','-C',str(repo),'cat-file','--batch'],input=b''.join((oid+'\n').encode() for _,oid,_ in records),stdout=subprocess.PIPE,stderr=subprocess.PIPE,env=env,check=True,timeout=120).stdout
 cursor=0;values={}
 for mode,oid,rel in records:
  edge=packed.index(b'\n',cursor);header=packed[cursor:edge].split();assert header[0].decode()==oid and header[1]==b'blob';size=int(header[2]);raw=packed[edge+1:edge+1+size];assert packed[edge+1+size:edge+2+size]==b'\n';cursor=edge+2+size;path=repo/rel;st=path.lstat()
  assert st.st_uid==os.getuid()
  if mode=='120000':assert stat.S_ISLNK(st.st_mode) and os.readlink(path).encode()==raw and path.resolve(strict=True).is_relative_to(repo)
  else:
   assert stat.S_ISREG(st.st_mode) and not path.is_symlink() and path.resolve(strict=True)==path and st.st_size==size and sha(path)==hashlib.sha256(raw).hexdigest()
   assert bool(st.st_mode&stat.S_IXUSR)==(mode=='100755')
  values[rel]={'git_mode':mode,'git_blob':oid,'bytes':size,'sha256':hashlib.sha256(raw).hexdigest()}
 assert cursor==len(packed);write('tracked-manifests/'+label+'.json',{'commit':pin,'tree':tree,'files':values,'gitlinks':links})
 return {'pin':pin,'tree':tree,'files':values,'links':links,'objects':sorted(objectIDs),'origin':origin,'bytes':sum(row['bytes'] for row in values.values())}

def bundle_snapshot(root,label):
 main=semantic(root,mainPin,label+'-main',mainTree);assert main['links']=={subRel:subPin}
 sub=semantic(root/subRel,subPin,label+'-kompute');assert not sub['links'];return {'main':main,'kompute':sub}
def payload_equal(a,b):return all(a[key]['files']==b[key]['files'] and a[key]['tree']==b[key]['tree'] and a[key]['links']==b[key]['links'] for key in ['main','kompute'])

def processes(label):
 allowed={2727457:('140328744','(sd-pam)','(sd-pam)','0::/user.slice/user-1000.slice/user@1000.service/init.scope'),2728914:('140329352','ssh-agent','/usr/bin/ssh-agent','0::/user.slice/user-1000.slice/session-772.scope')}
 ancestors=json.loads(os.environ.get('TIMELEARNER_OWNED_LAUNCH_ANCESTORS','{}'));found=[];excluded=[];unknown=[];checked=0;otherUID=0
 for proc in Path('/proc').iterdir():
  if not proc.name.isdecimal():continue
  try:
   if proc.stat().st_uid!=os.getuid():otherUID+=1;continue
   parts=(proc/'stat').read_text().rsplit(') ',1)[1].split();pid=int(proc.name);ticks=parts[19];comm=(proc/'comm').read_text().strip();raw=b'';missing=[]
   for leaf in ['cmdline','maps']:
    try:value=(proc/leaf).read_bytes();raw+=value+b'\n';argv0=value.split(b'\0')[0].decode(errors='replace') if leaf=='cmdline' else argv0
    except PermissionError:missing.append(leaf)
   for leaf in ['cwd','exe']:
    try:raw+=os.readlink(proc/leaf).encode()+b'\n'
    except PermissionError:missing.append(leaf)
   try:
    for fd in (proc/'fd').iterdir():
     try:raw+=os.readlink(fd).encode()+b'\n'
     except FileNotFoundError:pass
     except PermissionError:missing.append('fd:'+fd.name)
   except PermissionError:missing.append('fd')
   matched=[str(target) for target in targets if str(target).encode() in raw];checked+=1
   if matched:found.append({'pid':pid,'start_ticks':ticks,'comm':comm,'targets':matched})
   if missing:
    cgroup=(proc/'cgroup').read_text().strip();entry={'pid':pid,'start_ticks':ticks,'comm':comm,'argv0':argv0,'cgroup':cgroup,'unreadable_channels':missing,'readable_cmdline_sha256':hashlib.sha256((proc/'cmdline').read_bytes()).hexdigest()}
    baseline=allowed.get(pid)==(ticks,comm,argv0,cgroup)
    ownSSH=ancestors.get(str(pid))==ticks and comm=='sshd' and argv0.startswith('sshd: user@') and cgroup.startswith('0::/user.slice/user-1000.slice/session-')
    if baseline or ownSSH:entry['exception']='exact historical PAM/SSH-agent baseline identity' if baseline else 'exact current owned launch SSH ancestry';excluded.append(entry)
    else:unknown.append(entry)
  except (FileNotFoundError,ProcessLookupError):continue
 write('process-checks/'+label+'.json',{'checked_current_uid':checked,'matched_targets':found,'unreadable_current_uid_contexts_excluded':excluded,'unrecognized_unreadable_current_uid_contexts':unknown,'other_uid_system_processes_not_fully_scanned':otherUID,'visibility_scope':'Owned worker UID processes plus all framework leases; privileged unrelated OS contexts not claimed visible.'})
 assert not found and not unknown,(found,unknown)

def declared_plans(label):
 refs=[]
 for folder in base.glob('incoming-*'):
  if not folder.is_dir():continue
  for leaf in ['plan.json','manifest.json','request.json']:
   path=folder/leaf
   if not path.is_file() or path.stat().st_size>2*1024**2:continue
   raw=path.read_bytes();matched=[str(build) for build in builds if build.name.encode() in raw]
   if matched:refs.append({'path':str(path),'build_references':matched,'sha256':hashlib.sha256(raw).hexdigest()})
 write('declared-plan-checks/'+label+'.json',{'unretired_plan_references':refs})
 return refs

def pack_current(src,dest,description):
 guard();assert not dest.exists() or not any(dest.iterdir());dest.mkdir(parents=True,exist_ok=True);subprocess.run(['git','init','--quiet',str(dest)],check=True,env=env);(dest/'.git/shallow').write_text(description['pin']+'\n')
 maker=subprocess.Popen(['git','-C',str(src),'pack-objects','--stdout','--window=0','--depth=0'],stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE,env=env)
 consumer=subprocess.Popen(['git','-C',str(dest),'index-pack','--stdin'],stdin=maker.stdout,stdout=subprocess.PIPE,stderr=subprocess.PIPE,env=env);maker.stdout.close();maker.stdin.write(('\n'.join(description['objects'])+'\n').encode());maker.stdin.close();answer,err=consumer.communicate(timeout=240);producerError=maker.stderr.read();code=maker.wait(timeout=30);assert code==0 and consumer.returncode==0 and not err and not producerError,(code,consumer.returncode,err,producerError)
 guard();git(dest,'remote','add','origin',description['origin']);git(dest,'checkout','--quiet','-b','retained-current-tree',description['pin']);check=subprocess.run(['git','-C',str(dest),'fsck','--full','--strict','--no-reflogs','--no-progress'],stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=120,env=env);assert check.returncode==0,(check.stdout,check.stderr)
 write('retention-pack-'+description['pin'][:8]+'.json',{'pin':description['pin'],'tree':description['tree'],'objects':len(description['objects']),'index_pack_stdout':answer.decode(),'fsck_stdout':check.stdout.decode(),'fsck_stderr':check.stderr.decode(),'no_alternates':not (dest/'.git/objects/info/alternates').exists()})

def journal_event(event):
 journal.write(json.dumps(event,allow_nan=False)+'\n');journal.flush();os.fsync(journal.fileno())
def open_parent(rootFD,parts,directoryInfo):
 current=os.dup(rootFD);built=[]
 try:
  for part in parts:
   assert part not in ['','..','.'] and '/' not in part;new=os.open(part,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW,dir_fd=current);os.close(current);current=new;built.append(part);st=os.fstat(current);old=directoryInfo['/'.join(built)];assert st.st_dev==old['device'] and st.st_ino==old['inode'] and st.st_uid==old['uid']
  return current
 except BaseException:os.close(current);raise

def erase_clone(root,preimage,label):
 canonical(root);rootIdentity=info(root);directoryInfo={'':rootIdentity}
 for directory,dirs,_ in os.walk(root,followlinks=False):
  for name in dirs:
   p=Path(directory,name)
   if not p.is_symlink():directoryInfo[p.relative_to(root).as_posix()]=info(p)
 rootFD=os.open(root,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW);assert os.fstat(rootFD).st_ino==rootIdentity['inode']
 journal_event({'event':'target_delete_begin','target':str(root),'root_identity':rootIdentity,'preimage_file_count':len(preimage),'retention':str(referenceRoot),'free_before':disk()})
 try:
  for relative,old in sorted(preimage.items()):
   guard();parts=Path(relative).parts;assert not Path(relative).is_absolute() and '..' not in parts;parentFD=open_parent(rootFD,parts[:-1],directoryInfo)
   try:
    st=os.stat(parts[-1],dir_fd=parentFD,follow_symlinks=False);current={'device':st.st_dev,'inode':st.st_ino,'mode':st.st_mode,'uid':st.st_uid,'gid':st.st_gid,'links':st.st_nlink,'bytes':st.st_size,'mtime_ns':st.st_mtime_ns};assert identity_matches(current,old) and st.st_nlink==1 and st.st_uid==os.getuid()
    if old['kind']=='regular':
     fd=os.open(parts[-1],os.O_RDONLY|os.O_NOFOLLOW,dir_fd=parentFD)
     with os.fdopen(fd,'rb') as stream:assert sha_stream(stream)==old['sha256']
    else:assert stat.S_ISLNK(st.st_mode) and os.readlink(parts[-1],dir_fd=parentFD)==old['target']
    check=os.stat(parts[-1],dir_fd=parentFD,follow_symlinks=False);assert check.st_dev==old['device'] and check.st_ino==old['inode']
    journal_event({'event':'unlink_prepared','target':str(root),'relative':relative,'identity':old});os.unlink(parts[-1],dir_fd=parentFD);journal_event({'event':'unlinked','target':str(root),'relative':relative,'inode':old['inode'],'bytes':old['bytes']})
   finally:os.close(parentFD)
  for relative in sorted((name for name in directoryInfo if name),key=lambda name:len(Path(name).parts),reverse=True):
   parts=Path(relative).parts;parentFD=open_parent(rootFD,parts[:-1],directoryInfo)
   try:st=os.stat(parts[-1],dir_fd=parentFD,follow_symlinks=False);assert stat.S_ISDIR(st.st_mode) and st.st_ino==directoryInfo[relative]['inode'];os.rmdir(parts[-1],dir_fd=parentFD)
   finally:os.close(parentFD)
 finally:os.close(rootFD)
 assert info(root)['inode']==rootIdentity['inode'] and not any(root.iterdir());root.rmdir();deleted.append(str(root));journal_event({'event':'target_delete_complete','target':str(root),'free_after':disk(),'remaining_original_targets':[str(p) for p in targets if p.exists()]})

(out/'producer.py').write_bytes(Path(__file__).read_bytes());write('owner.json',{'pid':os.getpid(),'start_ticks':Path('/proc/self/stat').read_text().rsplit(') ',1)[1].split()[19],'uid':os.getuid(),'role':'Third-party FetchContent duplicate cache retention/removal; no model or compiler launched'})
try:
 assert base.resolve()==base and retained.resolve(strict=False)==retained and not retained.parent.is_symlink() and not retained.exists() and all(canonical(path)==path for path in builds+targets);guard()
 connection=sqlite3.connect('file:'+str(base/'resource-reservations.sqlite3')+'?mode=ro',uri=True)
 try:metadataBefore=dict(connection.execute('select key,value from metadata'))
 finally:connection.close()
 registry=Reservations(base/'resource-reservations.sqlite3',capacity=json.loads(metadataBefore['capacity']))
 assert not [lease for lease in registry.inspect()['leases'] if lease['state']=='held']
 resources=[{'path':str(path),'access':'write'} for path in builds+[retained,out]]+[{'path':str(path),'access':'read'} for path in [tool,base/'source-capacitance-state-normal-b1',base/'source-initial-threshold-normal-a4']]
 lease=registry.reserve(job,resources,ttl_seconds=120,demands={'slots':1,'memory_bytes':1024**3,'disk_bytes':maximumCopy+16*1024**2});token=lease['token'];write('reservation.json',lease)
 def heartbeat():
  while not stop.wait(2):
   try:
    assert disk()>=minimumFree,('physical_space_guard',disk())
    registry.heartbeat(token,ttl_seconds=120);registry.validate_paths(token)
   except BaseException as e:errors.append(str(e));return
 thread=threading.Thread(target=heartbeat,daemon=True);thread.start();processes('initial');assert not declared_plans('initial')
 freeInitial=disk();write('physical-space-initial.json',{'free_bytes':freeInitial,'guard_minimum_bytes':minimumFree,'copy_upper_bound_limit':maximumCopy})
 preserved={};bindings={};snapshots={};preimages={};rootIdentities={}
 for index,(build,target) in enumerate(zip(builds,targets)):
  canonical(target);rootIdentities[str(target)]=info(target);snapshots[str(target)]=bundle_snapshot(target,'original-'+str(index));assert index==0 or payload_equal(snapshots[str(target)],snapshots[str(targets[0])]);preimages[str(target)]=stat_inventory(target);assert all(v['links']==1 and v['uid']==os.getuid() for v in preimages[str(target)].values());write('preimages/'+build.name+'.json',{'target':str(target),'root_identity':rootIdentities[str(target)],'files':preimages[str(target)]})
  preserved[str(build)]=stat_inventory(build,skip=target);write('preserved/'+build.name+'.json',preserved[str(build)]);sourceMatch=re.search(r'^CMAKE_HOME_DIRECTORY:INTERNAL=(.*)$',(build/'CMakeCache.txt').read_text(),re.M);assert sourceMatch
  sourceRoot=Path(sourceMatch.group(1));assert sourceRoot in [base/'source-capacitance-state-normal-b1',base/'source-initial-threshold-normal-a4'] and sourceRoot.resolve()==sourceRoot;sourceHead=git(sourceRoot,'rev-parse','HEAD').decode().strip()
  bindings[str(build)]={'source_root':str(sourceRoot),'source_head_at_maintenance':sourceHead,'source_head_scope':'Current bound private source HEAD only; not a claim about the original retired build revision','CMakeCache':{'sha256':sha(build/'CMakeCache.txt'),'text':(build/'CMakeCache.txt').read_text()},'compile_commands_sha256':sha(build/'compile_commands.json')};write('build-bindings/'+build.name+'.json',bindings[str(build)])
 first=snapshots[str(targets[0])];upper=2*(first['main']['bytes']+first['kompute']['bytes'])+16*1024**2;mode='standalone_pinned_current_tree' if upper<=maximumCopy and disk()>=minimumFree+upper+16*1024**2 else 'retain_first_original_fallback'
 write('retention-plan.json',{'mode':mode,'retained_path':str(retained),'conservative_upper_bytes':upper,'limit':maximumCopy,'originals_unchanged_before_retention_validation':True,'main_commit':mainPin,'main_tree':mainTree,'kompute_commit':subPin,'deletion_targets':[str(p) for p in (targets if mode.startswith('standalone') else targets[1:])],'project_git_models_runtime_results_deleted':False,'source_type':'CMake-owned clean public third-party checkout; tracked vocabulary fixtures are dependency source data, not learner primary'})
 if mode.startswith('standalone'):
  guard(upper+16*1024**2);(base/'dependency-retention').mkdir(exist_ok=True);pack_current(targets[0],retained,first['main']);pack_current(targets[0]/subRel,retained/subRel,first['kompute']);referenceRoot=retained;reference=bundle_snapshot(retained,'retained-initial');assert payload_equal(first,reference);deleteTargets=targets
 else:referenceRoot=targets[0];reference=first;deleteTargets=targets[1:]
 assert all(stat_inventory(path)==preimages[str(path)] for path in targets)
 write('validated-retention.json',{'mode':mode,'path':str(referenceRoot),'main_commit':mainPin,'main_tree':mainTree,'kompute_commit':subPin,'main_files':len(reference['main']['files']),'kompute_files':len(reference['kompute']['files']),'tracked_bytes':reference['main']['bytes']+reference['kompute']['bytes'],'no_alternates':True,'free_after_retention':disk(),'all_original_preimages_unchanged':all(stat_inventory(path)==preimages[str(path)] for path in targets)})
 journal=(out/'unlink-journal.jsonl').open('x');freeBeforeDelete=disk()
 for index,target in enumerate(deleteTargets):
  guard();processes('before-target-'+str(index));assert not declared_plans('before-target-'+str(index));assert all(v['job_id']==job for v in registry.inspect()['leases'] if v['state']=='held');canonical(target);assert info(target)==rootIdentities[str(target)]
  currentReference=bundle_snapshot(referenceRoot,'retained-before-target-'+str(index));assert payload_equal(reference,currentReference);current=bundle_snapshot(target,'target-before-delete-'+str(index));assert payload_equal(current,currentReference);assert stat_inventory(target)==preimages[str(target)];write('fresh-target-proof-'+str(index)+'.json',{'target':str(target),'retention':str(referenceRoot),'main_commit':mainPin,'kompute_commit':subPin,'all_tracked_bytes_equal':True,'whole_preimage_unchanged':True,'free_bytes':disk()});erase_clone(target,preimages[str(target)],str(index))
 assert all(not path.exists() for path in deleteTargets);referenceAfter=bundle_snapshot(referenceRoot,'retained-final');assert payload_equal(reference,referenceAfter)
 for build,target in zip(builds,targets):
  assert stat_inventory(build,skip=target)==preserved[str(build)]
  assert git(Path(bindings[str(build)]['source_root']),'rev-parse','HEAD').decode().strip()==bindings[str(build)]['source_head_at_maintenance']
 guard();write('result.json',{'mode':mode,'deleted_targets':deleted,'retained_path':str(referenceRoot),'retained_main_commit':mainPin,'retained_main_tree':mainTree,'retained_kompute_commit':subPin,'retained_tracked_source_byte_count':reference['main']['bytes']+reference['kompute']['bytes'],'deleted_regular_logical_bytes':sum(row['bytes'] for target in deleted for row in preimages[target].values() if row['kind']=='regular'),'deleted_allocated_bytes_inventory':sum(row['allocated_bytes'] for target in deleted for row in preimages[target].values()),'free_initial':freeInitial,'free_before_delete_after_retention':freeBeforeDelete,'free_after':disk(),'other_build_files_CMake_configs_compilecommands_logs_otherdeps_unchanged':True,'project_source_runtime_primary_data_deleted':False,'new_model_or_cpp_execution':False,'scientific_verdict':None});passed=True
except BaseException as e:write('exception.json',{'reason':str(e),'traceback':traceback.format_exc(),'already_deleted_targets':deleted,'retention_mode':mode,'free_bytes':disk()})
finally:
 if journal:journal.close()
 stop.set()
 if thread:thread.join(timeout=30)
 if token:
  registry.release(token,note='Bounded filesystem-only maintenance ended; exact duplicate third-party FetchContent cache outcome and retained pinned source recorded separately. No model/compiler executed.');write('reservation-final.json',registry.inspect())
 if registry:
  connection=sqlite3.connect('file:'+str(base/'resource-reservations.sqlite3')+'?mode=ro',uri=True)
  try:metadataAfter=dict(connection.execute('select key,value from metadata'))
  finally:connection.close()
  write('registry-metadata-before-after.json',{'before':metadataBefore,'after':metadataAfter,'unchanged':metadataBefore==metadataAfter})
  if metadataBefore!=metadataAfter:errors.append('registry_metadata_changed');passed=False
 write('terminal.json',{'thirdparty_duplicate_cache_maintenance_passed':passed,'deleted_targets':deleted,'retention_mode':mode,'heartbeat_errors':errors,'free_bytes':disk(),'new_cpp_or_model_execution':False,'scientific_verdict':None,'whole_plan_complete':False});print(json.dumps({'job':job,'passed':passed,'deleted_targets':deleted,'free_bytes':disk()}),flush=True)
raise SystemExit(0 if passed else 1)

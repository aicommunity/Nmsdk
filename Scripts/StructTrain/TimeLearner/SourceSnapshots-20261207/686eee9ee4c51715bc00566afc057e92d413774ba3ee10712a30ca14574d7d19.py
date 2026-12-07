from pathlib import Path
import os,sys,json,ast,hashlib,base64,subprocess
T=Path(os.environ['TEMP']).resolve();sys.path.insert(0,str(T));from tl_remote_api_20261130 import remote,control_dispatch
specs=[dict(case_id='Classic-Ns-Gen-next_segment',source_job='M40-inhibition-Classic-Ns-Gen-nextseg-20261203-r1',audit_job='Elder-inhibition-ClassicNs-NextSeg-retained-full-audit-20261203-r1'),dict(case_id='Classic-Ns-Gen-segment_ei',source_job='M40-inhibition-Classic-Ns-Gen-segei-20261203-r1',audit_job='Elder-inhibition-ClassicNs-SegEI-retained-full-audit-20261203-r1')]
job='Elder-inhibition-ClassicNs-NextSeg-SegEI-Train-primaries-20261203-r2';D=T/(job+'-controls');D.mkdir();cases=[]
for spec in specs:
 sq=json.loads((T/(spec['source_job']+'-controls')/'request.json').read_bytes());aq=json.loads((T/(spec['audit_job']+'-controls')/'request.json').read_bytes())
 s=r'''from pathlib import Path
import sys,json,subprocess,base64,os,stat
sys.dont_write_bytecode=True;sys.path.insert(0,CONFIG['actor'])
from Scripts.StructTrain.TimeLearner.runtime import file_record
from Scripts.StructTrain.TimeLearner.contained_process import inspect
from Scripts.StructTrain.TimeLearner.archive_retirement import _link
S=Path(CONFIG['primary_output']);M=Path(CONFIG['metadata_output']);group=inspect(S/'train/process/contained');assert group['all_processes_closed'];state=subprocess.check_output(['systemctl','--user','show',CONFIG['unit'],'-p','MainPID','-p','ActiveState'],text=True);assert 'MainPID=0\n'in state
p=json.loads((S/'train/process/result.json').read_bytes());ex=json.loads((S/'train/native/execution.json').read_bytes());assert p['execution']=='completed'and p['runtime_provenance']=='loaded_files_captured'and p['all_processes_closed']
roots={}
for label,root,receiver in [('source-train',S,str(S)),('source-controller',M,'/mnt/disk4tb/TimeLearnerRefactor/readbacks/'+M.name)]:
 regular={};links={}
 for folder,dirs,names in os.walk(root,followlinks=False):
  assert not any((Path(folder)/n).is_symlink()for n in dirs)
  for name in names:
   p=Path(folder)/name;v=p.lstat();relative=p.relative_to(root).as_posix()
   if stat.S_ISLNK(v.st_mode):links[relative]=_link(p)
   else:
    assert stat.S_ISREG(v.st_mode);regular[relative]=dict(bytes=v.st_size,original_stat_mtime_ns=v.st_mtime_ns)
 roots[label]=dict(origin=str(root),receiver=receiver,files=regular,links=links,origin_inventory_scope='names/types/sizes plus link records; full SHA captured on the declared receiver')
rt=Path(CONFIG['runtime_manifest']['path']);assert file_record(rt)==CONFIG['runtime_manifest'];raw=rt.read_bytes()
print(json.dumps(dict(source_job=CONFIG['job_id'],roots=roots,original_group=group,original_unit=state,process=file_record(S/'train/process/result.json'),execution=file_record(S/'train/native/execution.json'),training_outcome=ex['training_outcome'],completed_boundary=ex['completed_boundary'],model_revision=ex['model_revision'],runtime_record=file_record(rt),runtime_base64=base64.b64encode(raw).decode())))
'''
 proof=remote(job+'-'+spec['case_id']+'-origin','17','CONFIG='+repr(sq)+'\n'+s)
 raw=base64.b64decode(proof.pop('runtime_base64'),validate=True);assert len(raw)==proof['runtime_record']['size']and hashlib.sha256(raw).hexdigest()==proof['runtime_record']['sha256'];(D/(spec['case_id']+'-runtime.json')).write_bytes(raw)
 (D/(spec['case_id']+'-origin.json')).write_text(json.dumps(proof,indent=2)+'\n','utf8')
 for role,name in [('source',spec['source_job']),('audit',spec['audit_job'])]:
  destination=D/(spec['case_id']+'-'+role+'-controls.bundle');subprocess.run(['git','-C',str(T/(name+'-controls')),'bundle','create',str(destination),'--all'],check=True,capture_output=True)
 cases.append(dict(**spec,audit_root=aq['base']+'/readbacks/'+spec['audit_job'],source_outcome=proof['training_outcome'],source_completed_boundary=proof['completed_boundary'],source_model_revision=proof['model_revision']))
w=r'''from pathlib import Path
import os,sys,json,hashlib,time,traceback,threading,shutil
sys.dont_write_bytecode=True;C=Path(__file__).resolve().parent;q=json.loads((C/'request.json').read_bytes());B,A,D=map(Path,[q[k]for k in('base','actor','data')]);O=B/'readbacks'/q['job_id'];W=D/'workspaces/closed-Train-primary'/q['job_id'];O.mkdir();W.mkdir(parents=True);log=(O/'worker.log').open('x',encoding='utf8',buffering=1);sys.stdout=sys.stderr=log;sys.path.insert(0,str(A))
from Scripts.StructTrain.TimeLearner.runtime import file_record
from Scripts.StructTrain.TimeLearner.generated_metadata import write_json_record
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
from Scripts.StructTrain.TimeLearner.owned_python_job import _source_snapshot,_allocated_output_bytes
from Scripts.StructTrain.TimeLearner.external_archive import _data_root,store_data2,resolve
from Scripts.StructTrain.TimeLearner.portable_primary import create_native_bundle,ALIASES
from Scripts.StructTrain.TimeLearner.closed_native_collection import verify_closed_namespace
from Scripts.StructTrain.TimeLearner.archive_retirement import _link
pool=disk=lease=dl=thread=None;stop=threading.Event();errors=[];begun=time.monotonic()
def req(v,r):
 if not v:raise ValueError(r)
def write(n,v):return write_json_record(O/n,v,output_root=O)
def load(p):return json.loads(Path(p).read_bytes())
def manifest(row):
 from pathlib import PurePosixPath
 R=Path(row['receiver']);regular={};links={};policy=[]
 for name,origin in row['files'].items():
  actual=file_record(R/name);req(actual['size']==origin['bytes'],'Train_archive_original_size_changed:'+name);regular[name]=dict(bytes=actual['size'],sha256=actual['sha256'])
 for name,origin in row['links'].items():
  relative=PurePosixPath(name);text=origin['link_text'];req(relative.name in ALIASES and PurePosixPath(text).name==text and text not in('','.','..'),'Train_archive_alias_contract');target=(relative.parent/text).as_posix();req(target in row['files'],'Train_archive_alias_target');p=R/name
  if p.is_symlink():links[name]=_link(p);req(links[name]['link_text']==text,'Train_archive_alias_text')
  else:
   actual=file_record(p);expected=regular[target];req((actual['size'],actual['sha256'])==(expected['bytes'],expected['sha256']),'Train_archive_regular_alias_bytes');regular[name]=expected
  policy.append(dict(alias=name,target=target,origin_link_provenance_not_reconstructed=True))
 declarations=[dict(root=str(R),relative_path=n,expected_bytes=v['bytes'],expected_sha256=v['sha256'])for n,v in regular.items()];verify_closed_namespace(R,declarations,links)
 return R,declarations,links,policy
try:
 req(file_record(C/'worker.py')['sha256']==q['worker_sha256'],'Train_archive_worker_changed');_data_root(D);before=_source_snapshot(A,q['actor_commit']);req(shutil.disk_usage(B).free>=1536*1024**2+32*1024**2 and shutil.disk_usage(D).free>=34*1024**3,'Train_archive_disk_admission')
 pool=Reservations.open_existing(B/'resource-reservations.sqlite3');disk=Reservations.open_existing(B/'resource-reservations-disk2tb.sqlite3')
 resources=[dict(path=str(p),access=a)for p,a in[(A,'read'),(C,'read'),(O,'write')]]
 for row in q['cases']:
  origin=load(C/(row['case_id']+'-origin.json'));resources.extend(dict(path=r['receiver'],access='read')for r in origin['roots'].values());resources.append(dict(path=row['audit_root'],access='read'))
 lease=pool.reserve(q['job_id'],resources,ttl_seconds=1200,demands=dict(slots=1,memory_bytes=2*1024**3,disk_bytes=32*1024**2));dl=disk.reserve(q['job_id'],[dict(path=str(p),access='write')for p in(W,D/'archive')],ttl_seconds=1200,demands=dict(disk_bytes=2*1024**3));write('reservations.json',dict(main=lease,shared=dl));write('owner.json',dict(pid=os.getpid(),start_ticks=Path('/proc/self/stat').read_text().rsplit(') ',1)[1].split()[19],boot_id=Path('/proc/sys/kernel/random/boot_id').read_text().strip(),unit=q['unit']))
 def guard():
  req(not errors and time.monotonic()-begun<7200 and not(C/'cancel.request').exists(),'Train_archive_cancel_wall_or_monitor');req(shutil.disk_usage(B).free>=1536*1024**2 and _allocated_output_bytes(O)<=32*1024**2,'Train_archive_local_bounds');req(shutil.disk_usage(D).free>=32*1024**3 and _allocated_output_bytes(W)<=1024**3,'Train_archive_shared_bounds');pool.heartbeat(lease['token'],ttl_seconds=1200);disk.heartbeat(dl['token'],ttl_seconds=1200)
 def watch():
  while not stop.wait(10):
   try:guard()
   except BaseException as e:
    errors.append(repr(e));import _thread;_thread.interrupt_main();return
 thread=threading.Thread(target=watch,daemon=True);thread.start();results=[]
 for spec in q['cases']:
  case=spec['case_id'];origin=load(C/(case+'-origin.json'));req(origin['original_group']['all_processes_closed']and'MainPID=0\n'in origin['original_unit'],'Train_archive_original_not_closed');F=Path(spec['audit_root']);audit_terminal_before=file_record(F/'terminal.json');term=load(F/'terminal.json');req(term['execution']=='completed'and term['full_native_Train_audit_passed']and term['training_outcome']==origin['training_outcome']==spec['source_outcome']and term['completed_boundary']==origin['completed_boundary']==spec['source_completed_boundary'],'Train_archive_full_audit_source_mismatch');req(file_record(F/'full-primary-audit.json')==term['full_primary_audit'],'Train_archive_full_audit_bytes_changed');files={};manifests=[];policies=[]
  primary_root=Path(origin['roots']['source-train']['receiver'])
  for key,relative in [('process','train/process/result.json'),('execution','train/native/execution.json')]:
   actual=file_record(primary_root/relative);expected=origin[key];req((actual['size'],actual['sha256'])==(expected['size'],expected['sha256']),'Train_archive_original_small_binding_changed:'+key)
  for label,row in origin['roots'].items():
   root,declarations,links,policy=manifest(row);manifests.append((root,declarations,links));policies.append(dict(label=label,aliases=policy))
   for n in row['files']:files[label+'/'+n]=root/n
   for n in row['links']:
    p=root/n;target=p.resolve(strict=True);req(target.is_relative_to(root)and target.is_file(),'Train_archive_alias_escape');files[label+'/'+n]=target
  for p in F.rglob('*'):
   req(not p.is_symlink(),'Train_archive_audit_alias')
   if p.is_file():files['full-source-audit/'+p.relative_to(F).as_posix()]=p
  for n in(case+'-origin.json',case+'-runtime.json',case+'-source-controls.bundle',case+'-audit-controls.bundle','worker.py','request.json'):files['controls/'+n]=C/n
  write(case+'-alias-policy.json',dict(policy='retain-regular-glog-aliases-v1',roots=policies));files['controls/alias-policy.json']=O/(case+'-alias-policy.json');total=sum(p.stat().st_size for p in files.values());req(total<=8*1024**3,'Train_archive_finite_source_limit');guard();bundle=create_native_bundle(files,W/case,dictionary_bytes=8*1024**2,deduplicate_content=True);objects={n:store_data2(W/case/n,D)for n in('bundle.json','primary.tar.xz')}
  for ref in objects.values():resolve(ref,data_root=D)
  for root,declarations,links in manifests:verify_closed_namespace(root,declarations,links)
  req(file_record(F/'terminal.json')==audit_terminal_before and file_record(F/'full-primary-audit.json')==term['full_primary_audit'],'Train_archive_audit_changed_after')
  catalogue=dict(kind='timelearner_closed_inhibition_Train_complete_primary',schema_version=1,case_id=case,objects=objects,members=len(bundle['members']),expanded_bytes=bundle['expanded_bytes'],source_Train_job=spec['source_job'],training_outcome=origin['training_outcome'],completed_boundary=origin['completed_boundary'],source_model_revision=origin['model_revision'],full_source_audit=term,original_kernel_group_not_reinspected_on_this_other_host=True,origin_proof_member='controls/'+case+'-origin.json',source_regular_and_alias_namespace_checked_before_and_after=True,source_files_deleted=False,recognition_included=False,independent_restoration_complete=False,new_Native_calls=0,new_Train=False,scientific_verdict=None)
  write(case+'-catalogue.json',catalogue);ref=store_data2(O/(case+'-catalogue.json'),D);resolve(ref,data_root=D);results.append(dict(case_id=case,catalogue=ref,objects=objects,members=len(bundle['members']),expanded_bytes=bundle['expanded_bytes'],compressed_bytes=(W/case/'primary.tar.xz').stat().st_size,training_outcome=origin['training_outcome'],completed_boundary=origin['completed_boundary']));guard()
 req(_source_snapshot(A,q['actor_commit'])==before,'Train_archive_actor_changed');write('terminal.json',dict(execution='completed',validity='valid_complete_Train_primary',cases=results,recognition_included=False,independent_restoration_complete=False,source_files_deleted=False,new_Native_calls=0,scientific_verdict=None))
except BaseException as e:
 write('failure.json',dict(reason=repr(e),traceback=traceback.format_exc(),new_Native_calls=0,no_automatic_Native_retry=True));raise
finally:
 stop.set()
 if thread is not None:thread.join(timeout=15)
 if dl is not None:disk.release(dl['token'],note='closed Train source primary publication ended')
 if lease is not None:pool.release(lease['token'],note='closed Train source primary publication ended')
'''
ast.parse(w,feature_version=(3,10));(D/'worker.py').write_bytes(w.encode());q=dict(kind='timelearner_two_closed_Train_primary_publication',schema_version=1,job_id=job,unit='tl-'+job,base='/home/user/timelearner-refactor',actor='/home/user/timelearner-refactor/operators/inhibition-science-a95ea782c641-20261203',actor_commit='a95ea782c641c5f39c886106b803f2b7fa33124d',data='/mnt/disk2tb/Nmsdk-StructTrainExpData',cases=cases,worker_sha256=hashlib.sha256(w.encode()).hexdigest(),preserved_preparation_refusal='r1: foreground original-host full-file hashing exceeded55s observation timeout before producer construction/dispatch. New preparation records original kernel closure and names/types/sizes; full SHA verification runs on Elder under the declared reservation. No Native repeated.',purpose='Publish two already completed and fully audited stopped Train primaries from shared Data2. Recognition bytes and independent restoration remain separate; no scientific probe repeated.')
(D/'request.json').write_text(json.dumps(q,indent=2)+'\n','utf8');r=control_dispatch('11',q['base'],job,D,memory=2*1024**3,wall=7800)
(T/(job+'-dispatch.json')).write_text(json.dumps(r,indent=2)+'\n','utf8');print(json.dumps(r))

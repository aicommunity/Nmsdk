from pathlib import Path
import os,sys,json,hashlib,subprocess,shutil,time,threading,traceback,datetime
sys.dont_write_bytecode=True
C=Path(__file__).resolve().parent;q=json.loads((C/'request.json').read_bytes());B,A,V,arc=map(Path,[q['base'],q['actor'],q['data'],q['archive']]);M=B/'readbacks'/q['job_id'];oldM=B/'readbacks'/q['source_archive_job'];oldO=V/'experiments/timelearner'/q['source_archive_job'];oldC=B/'requests'/q['source_archive_job'];sys.path.insert(0,str(A));os.environ['NMSDK_STRUCTTRAIN_ARCHIVE_ROOT']=str(arc)
from Scripts.StructTrain.TimeLearner.runtime import file_record,source_closure
from Scripts.StructTrain.TimeLearner.owned_python_job import _source_snapshot,_allocated_output_bytes
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations,coalesce_resource_requests
from Scripts.StructTrain.TimeLearner.generated_metadata import write_json_record
from Scripts.StructTrain.TimeLearner.contained_process import inspect
from Scripts.StructTrain.TimeLearner.portable_primary import _bundle_version
from Scripts.StructTrain.TimeLearner.external_archive import store,resolve

def load(p):return json.loads(p.read_bytes())
def require(v,why):
 if not v:raise RuntimeError(why)
def write(p,v,root=None):return write_json_record(p,v,output_root=M if root is None else root)['file']
def git(root,*args):return subprocess.check_output(['git','-C',str(root),*args],stderr=subprocess.STDOUT)
require(file_record(C/'worker.py')['sha256']==q['worker_sha256'] and not M.exists(),'new_recovery_output_required')
require(git(oldC,'rev-parse','HEAD').decode().strip()==q['source_archive_controls_commit'],'original_archive_controls_changed')
for name in git(oldC,'ls-tree','-r','--name-only','HEAD').decode().splitlines():require((oldC/name).read_bytes()==git(oldC,'show','HEAD:'+name),'original_archive_control_bytes_changed')
require(load(oldM/'failure.json')['reason']=='RuntimeError(\'file changed during provenance capture: '+str(oldO/'bundle/bundle.json')+'\')','only_known_new_bundle_metadata_failure_supported')
for root in [oldM,B/'readbacks'/q['continuous_job'],B/'readbacks'/q['reset_job']]:
 owner=load(root/'owner.json');stat=Path('/proc',str(owner['pid']),'stat');require(not stat.exists() or stat.read_text().rsplit(')',1)[1].split()[19]!=str(owner['start_ticks']),'original_controller_still_live')
require(load(V/'data.root.json')['storage_id']=='53aa6baa-14da-4688-b16c-7bbd52b8dae3' and hashlib.sha256((arc/'archive.root.json').read_bytes()).hexdigest()==q['archive_marker_sha256'],'storage_marker_changed')
prior=B/'readbacks'/q['continuous_job'];wait=B/'readbacks'/q['reset_job'];continuous,reset=load(prior/'terminal.json'),load(wait/'terminal.json');require(continuous['execution']==reset['execution']=='completed' and continuous['observations']==32 and reset['observations']==56,'closed_32_plus_56_required')
cases=[dict(group='continuous',**c)for c in continuous['cases']]+[dict(group='reset_per_trial',**c)for c in reset['cases']];roots=[Path(c['result']['path']).parent for c in cases];require(len(roots)==len(set(roots))==11 and all(inspect(p/'run/process/contained')['all_processes_closed']for p in roots),'original_eleven_groups_must_be_closed')
runtime=Path(q['runtime']);rt=load(runtime);rr=file_record(runtime);before=_source_snapshot(A,q['actor_commit']);require(rr['sha256']==q['runtime_sha256'] and source_closure(Path(q['sdk']))==rt['source_closure'],'unchanged_source_runtime_required')
bodypath=oldO/'bundle/bundle.json';primary=oldO/'bundle/primary.tar.xz';bodyrec=file_record(bodypath);primaryrec=file_record(primary);body=load(bodypath);require(_bundle_version(body)==2 and primaryrec['size']==body['archive_bytes'] and primaryrec['sha256']==body['archive_sha256'],'existing_archive_identity_changed')
require(shutil.disk_usage(B).free>=2*1024**3+64*1024**2 and shutil.disk_usage(arc).free>=8*1024**3+512*1024**2,'recovery_disk_admission')
pool=Reservations.open_existing(B/'resource-reservations.sqlite3');volume=Reservations.open_existing(B/'resource-reservations-disk2tb.sqlite3');pubpool=Reservations.open_existing(B/'resource-reservations-archive-publication.sqlite3');lease=pool.reserve(q['job_id'],coalesce_resource_requests([dict(path=str(p),access=a)for p,a in [(C,'read'),(A,'read'),(oldC,'read'),(oldM,'read'),(prior,'read'),(wait,'read'),(Path(q['sdk']),'read'),(runtime.parent,'read'),(M,'write')]]),ttl_seconds=900,demands=dict(slots=1,memory_bytes=2*1024**3,disk_bytes=64*1024**2));vlease=please=None;M.mkdir();write(M/'owner.json',dict(pid=os.getpid(),start_ticks=Path('/proc/self/stat').read_text().rsplit(')',1)[1].split()[19],boot_id=Path('/proc/sys/kernel/random/boot_id').read_text().strip(),unit=q['unit']));begun=time.monotonic();last=[0.]
def guard():
 require(not(C/'cancel.request').exists() and time.monotonic()-begun<q['maximum_wall_seconds'],'recovery_wall_or_cancel')
 require(shutil.disk_usage(B).free>=2*1024**3 and shutil.disk_usage(arc).free>=8*1024**3 and _allocated_output_bytes(M)<=64*1024**2,'recovery_output_or_disk_floor')
 if time.monotonic()-last[0]>10:
  last[0]=time.monotonic();pool.heartbeat(lease['token'],ttl_seconds=900)
  if vlease:volume.heartbeat(vlease['token'],ttl_seconds=900)
  if please:pubpool.heartbeat(please['token'],ttl_seconds=900)
try:
 vlease=volume.reserve(q['job_id']+'-read-existing-primary',coalesce_resource_requests([dict(path=str(p),access='read')for p in roots+[oldO]]),ttl_seconds=900,demands=dict(disk_bytes=1));please=pubpool.reserve(q['job_id']+'-publication',[dict(path=str(arc),access='write')],ttl_seconds=900,demands=dict(disk_bytes=512*1024**2));rows=[];dependencies=[]
 for rel,sha in q['canonical_dependencies']:
  p=arc/rel;record=file_record(p);require(record['sha256']==sha,'canonical_source_dependency_changed');v=load(p)
  for key in ['bundle','primary']:require(file_record(resolve(v[key],arc))['sha256']==v[key]['sha256'],'source_dependency_object_changed')
  dependencies.append(dict(catalogue=record,relative_path=rel,SDK_included=v.get('SDK_included'),new_Native_calls=0))
 for c,r in zip(cases,roots):
  record=file_record(Path(c['result']['path']));require(record==c['result'],'original_case_result_changed');audit=load(oldO/(c['group']+'-rotation'+str(c['rotation'])+'-audit.json'));require(audit['proof']['run_evidence_consistent'] and audit['source_result']==record and audit['counts']==c['counts'] and audit['target_position']==c['target_position'] and audit['target_spike_offsets_seconds']==c['target_spike_offsets_seconds'] and len(audit['actual_inputs_and_spikes'])==8,'original_full_audit_binding_changed');rows.append(dict(group=c['group'],rotation=c['rotation'],target_position=c['target_position'],counts=c['counts'],target_spike_offsets_seconds=c['target_spike_offsets_seconds'],source_result=c['result']));guard()
 files={'producer/worker.py':oldC/'worker.py','producer/request.json':oldC/'request.json','runtime/Console-runtime.json':runtime};controls={B/'requests'/q['continuous_job'],B/'requests'/q['reset_job'],B/'requests'/q['recovered_continuous_job']}
 for i,root in enumerate(roots+[prior,wait,A]+sorted(controls)):
  require(root.is_dir(),'source_root_missing')
  for folder,dirs,names in os.walk(root,followlinks=False):
   dirs[:]=sorted(d for d in dirs if d!='.git');require(not any((Path(folder)/d).is_symlink()for d in dirs),'source_directory_alias')
   for name in sorted(names):
    if name=='.git':continue
    p=Path(folder)/name
    if p.is_symlink():require(p.parent.name=='EventsLog' and p.name in ['NeuroModeler.INFO','NeuroModeler.WARNING','NeuroModeler.ERROR','NeuroModeler.FATAL'] and p.resolve(strict=True).parent==p.parent,'unexpected_source_alias')
    files['source-'+str(i)+'/'+p.relative_to(root).as_posix()]=p
  if root in controls:
   head=git(root,'rev-parse','HEAD').decode().strip();require(head==q['source_control_commits'][root.name],'original_control_commit_changed')
   for name in git(root,'ls-tree','-r','--name-only',head).decode().splitlines():require((root/name).read_bytes()==git(root,'show',head+':'+name),'original_controls_changed')
   bundle=oldO/('source-'+str(i)+'-controls.bundle');require(bundle.is_file(),'original_control_bundle_missing');files['controls/'+bundle.name]=bundle
 for root in roots:
  for p in root.glob('run/process/loaded-files.json'):
   for rec in load(p):
    path=Path(rec['path']);actual=file_record(path);require(actual['size']==rec['size'] and actual['sha256']==rec['sha256'],'loaded_bytes_changed');files['actual-loaded-files/'+rec['sha256']+'/'+path.name]=path
 for p in oldO.glob('*.json'):files['audit/'+p.name]=p
 require(set(files)==set(body['members']),'original_bundle_inventory_set_changed')
 for i,(name,p)in enumerate(files.items()):
  record=file_record(p);expected=body['members'][name];require(record['sha256']==expected['sha256'] and record['size']==expected['bytes'],'original_archived_source_changed:'+name)
  if i%100==0:(M/'progress.json').write_text(json.dumps(dict(phase='verify-existing-primary-sources',verified=i,total=len(files)))+'\n');guard()
 require(file_record(bodypath)==bodyrec and file_record(primary)==primaryrec and _source_snapshot(A,q['actor_commit'])==before and source_closure(Path(q['sdk']))==rt['source_closure'] and file_record(runtime)==rr,'after_check_source_changed')
 fresh=write(M/'publication-bundle.json',body);require(primaryrec['size']+fresh['size']<=512*1024**2,'canonical_publication_budget');recovery=dict(kind='timelearner_existing_primary_metadata_recovery',schema_version=1,original_failure=file_record(oldM/'failure.json'),original_control_commit=q['source_archive_controls_commit'],existing_inventory=bodyrec,existing_archive=primaryrec,all_original_sources_verified=len(files),archive_recompressed=False,Native_calls=0);recovery_record=write(M/'recovery.json',recovery)
 receipt=dict(kind='timelearner_saved_Classic_Rs_candidate_88_continuous_and_matched_reset_primary',schema_version=1,bundle=store(Path(fresh['path']),arc),primary=store(primary,arc),members=len(files),expanded_bytes=body['expanded_bytes'],runtime_manifest=rr,source_closure=rt['source_closure'],model_revision=q['model_revision'],threshold=q['threshold'],observations=88,cases=rows,canonical_dependencies=dependencies,full_native_audits=True,independent_restore_and_temporal_figures_pending=True,source_groups_reobserved_closed=True,new_Native_calls=0,new_Train=False,threshold_selected=False,metadata_recovery=recovery_record,archive_recompressed=False,scientific_verdict=None)
 p=arc/'experiments/2026-12-01'/(q['job_id']+'.json');rec=write(p,receipt,arc);write(M/'terminal.json',dict(execution='completed',catalogue=rec,receipt=receipt,UTC=datetime.datetime.now(datetime.timezone.utc).isoformat()))
except BaseException as e:
 write(M/'failure.json',dict(reason=repr(e),traceback=traceback.format_exc(),original_sources_retained=True,no_Native_retry=True));raise
finally:
 if please:pubpool.release(please['token'],note='Existing primary archive publication recovery ended; no Native calculations or recompression.')
 if vlease:volume.release(vlease['token'],note='Read-only verification of closed primary sources ended; no Data2 outputs written.')
 pool.release(lease['token'],note='Metadata-only existing-primary recovery ended; source failures retained.')

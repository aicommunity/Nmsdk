from pathlib import Path
import datetime,gc,hashlib,json,os,subprocess,sys,time,traceback,threading,shutil
sys.dont_write_bytecode=True
C=Path(__file__).resolve().parent;q=json.loads((C/'request.json').read_bytes());B,A,V,arc=map(Path,[q['base'],q['actor'],q['data'],q['archive']]);M=B/'readbacks'/q['job_id'];O=V/'experiments/timelearner'/q['job_id'];sys.path.insert(0,str(A));os.environ['NMSDK_STRUCTTRAIN_ARCHIVE_ROOT']=str(arc)
from Scripts.StructTrain.TimeLearner.runtime import file_record,source_closure
from Scripts.StructTrain.TimeLearner.owned_python_job import _source_snapshot,_allocated_output_bytes
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations,coalesce_resource_requests
from Scripts.StructTrain.TimeLearner.generated_metadata import write_json_record
from Scripts.StructTrain.TimeLearner.native_pipeline_worker import audit_run_manifest
from Scripts.StructTrain.TimeLearner.contained_process import inspect
from Scripts.StructTrain.TimeLearner.portable_primary import create_native_bundle
from Scripts.StructTrain.TimeLearner.external_archive import store,resolve
from Scripts.StructTrain.TimeLearner.recognition_metrics import load_physical_model_data_evaluation

def load(p):return json.loads(p.read_bytes())
def require(v,why):
 if not v:raise RuntimeError(why)
def write(p,v,root=None):return write_json_record(p,v,output_root=(M if p.is_relative_to(M)else O)if root is None else root)['file']
require(file_record(C/'worker.py')['sha256']==q['worker_sha256'] and not M.exists() and not O.exists(),'new_owned_archive_required')
require(load(V/'data.root.json')['storage_id']=='53aa6baa-14da-4688-b16c-7bbd52b8dae3','Data2_changed')
require(hashlib.sha256((arc/'archive.root.json').read_bytes()).hexdigest()==q['archive_marker_sha256'],'canonical_marker_changed')
prior=B/'readbacks'/q['continuous_job'];wait=B/'readbacks'/q['reset_job'];begun=time.monotonic();pool=Reservations.open_existing(B/'resource-reservations.sqlite3')
while not (wait/'terminal.json').is_file():
 require(not(wait/'failure.json').exists(),'reset_control_failed_preserved_no_Native_retry')
 require(time.monotonic()-begun<q['wait_seconds'] and not(C/'cancel.request').exists(),'reset_completion_wait_budget');time.sleep(10)
old,new=load(prior/'terminal.json'),load(wait/'terminal.json');require(old['execution']==new['execution']=='completed' and old['observations']==32 and new['observations']==56,'exact_completed_32_plus_56_observations_required')
while pool.inspect()['reserved']['slots']:
 require(time.monotonic()-begun<q['wait_seconds']+180,'previous_worker_lease_not_released');time.sleep(2)
for root in [prior,wait]:
 owner=load(root/'owner.json');stat=Path('/proc',str(owner['pid']),'stat')
 for _ in range(20):
  if not stat.exists()or stat.read_text().rsplit(')',1)[1].split()[19]!=str(owner['start_ticks']):break
  time.sleep(1)
 require(not stat.exists()or stat.read_text().rsplit(')',1)[1].split()[19]!=str(owner['start_ticks']),'source_controller_still_live')
require({c['rotation']for c in old['cases']}=={4,5,6,7} and {c['rotation']for c in new['cases']}=={0,2,3,4,5,6,7},'exact_case_coverage_required')
cases=[dict(group='continuous',**c)for c in old['cases']]+[dict(group='reset_per_trial',**c)for c in new['cases']]
roots=[Path(c['result']['path']).parent for c in cases];groups=[r/'run/process/contained'for r in roots];require(len(set(roots))==11 and all(inspect(p)['all_processes_closed']for p in groups),'eleven_original_groups_not_closed')
before=_source_snapshot(A,q['actor_commit']);runtime=Path(q['runtime']);rt=load(runtime);rr=file_record(runtime);require(rr['sha256']==q['runtime_sha256'] and source_closure(Path(q['sdk']))==rt['source_closure'],'unchanged_compiled_runtime_required')
require(shutil.disk_usage(B).free>=2*1024**3+64*1024**2 and shutil.disk_usage(V).free>=33*1024**3 and shutil.disk_usage(arc).free>=8*1024**3+512*1024**2,'archive_disk_admission')
lease=pool.reserve(q['job_id'],coalesce_resource_requests([dict(path=str(p),access=a)for p,a in [(A,'read'),(C,'read'),(prior,'read'),(wait,'read'),(Path(q['sdk']),'read'),(Path(rt['executable']['path']).parent,'read'),(M,'write')]]),ttl_seconds=900,demands=dict(slots=1,memory_bytes=8*1024**3,disk_bytes=64*1024**2))
volume=Reservations.open_existing(B/'resource-reservations-disk2tb.sqlite3');apath=B/'resource-reservations-archive-publication.sqlite3';archive=Reservations.open_existing(apath)if apath.exists()else Reservations(apath,capacity=dict(disk_bytes=512*1024**2),disk_root=arc);vol=pub=None;M.mkdir();write(M/'owner.json',dict(pid=os.getpid(),start_ticks=Path('/proc/self/stat').read_text().rsplit(')',1)[1].split()[19],boot_id=Path('/proc/sys/kernel/random/boot_id').read_text().strip(),unit=q['unit']));stop=threading.Event();errors=[];started=time.monotonic();lock=threading.Lock()
def guard():
 require(not errors and time.monotonic()-started<18000 and not(C/'cancel.request').exists(),'archive_wall_cancel_or_watchdog')
 require(shutil.disk_usage(B).free>=2*1024**3 and shutil.disk_usage(V).free>=32*1024**3 and shutil.disk_usage(arc).free>=8*1024**3,'archive_disk_floor')
 require(_allocated_output_bytes(M)<=64*1024**2 and _allocated_output_bytes(O)<=1024**3,'archive_output_budget')
 with lock:
  pool.heartbeat(lease['token'],ttl_seconds=900)
  if vol:volume.heartbeat(vol['token'],ttl_seconds=900)
  if pub:archive.heartbeat(pub['token'],ttl_seconds=900)
def watch():
 while not stop.wait(10):
  try:guard()
  except BaseException as e:
   errors.append(dict(reason=repr(e),traceback=traceback.format_exc()));import _thread;_thread.interrupt_main();return
try:
 vol=volume.reserve(q['job_id']+'-Data2',coalesce_resource_requests([dict(path=str(p),access='read')for p in roots]+[dict(path=str(O),access='write')]),ttl_seconds=900,demands=dict(disk_bytes=1024**3));pub=archive.reserve(q['job_id']+'-publication',[dict(path=str(arc),access='write')],ttl_seconds=900,demands=dict(disk_bytes=512*1024**2));O.mkdir();t=threading.Thread(target=watch,daemon=True);t.start();rows=[]
 dependencies=[]
 for rel,sha in q['canonical_dependencies']:
  p=arc/rel;record=file_record(p);require(record['sha256']==sha,'canonical_source_dependency_changed');v=load(p)
  for key in ['bundle','primary']:require(file_record(resolve(v[key],arc))['sha256']==v[key]['sha256'],'source_dependency_object_changed')
  dependencies.append(dict(catalogue=record,relative_path=rel,SDK_included=v.get('SDK_included'),new_Native_calls=0))
 for c,r in zip(cases,roots):
  (M/'progress.json').write_text(json.dumps(dict(phase='full_primary_native_evaluation_audit',group=c['group'],rotation=c['rotation'],completed_cases=len(rows)))+chr(10));require(file_record(Path(c['result']['path']))==c['result'],'original_case_result_changed')
  proof=audit_run_manifest(r/'run/run-manifest.json');analysis=load(r/'run/run-manifest.json')['analysis'];saved=load(Path(c['result']['path']));job,obs=load_physical_model_data_evaluation(r/'run/native/evaluation.json');target=next(o for o in obs if o['label']=='target')
  require(proof['run_evidence_consistent'] and analysis['frozen_model_verified'] and len(obs)==8 and analysis['metrics']['pooled_counts']==saved['metrics']['pooled_counts']==c['counts'],'full_primary_scoring_mismatch')
  require(saved['model_revision']==q['model_revision'] and analysis['metrics']['effective_threshold']==q['threshold'] and obs.index(target)==c['target_position'],'model_threshold_or_target_position_changed')
  require(obs[-1]['end']-obs[-1]['stimulus_times'][-1]>=2-1e-12,'final_quiet_tail_incomplete')
  offsets=[t-target['stimulus_times'][-1]for t in target['spike_times']];require(offsets==c['target_spike_offsets_seconds'],'actual_target_offsets_changed')
  write(O/(c['group']+'-rotation'+str(c['rotation'])+'-audit.json'),dict(proof=proof,source_result=c['result'],counts=c['counts'],target_position=c['target_position'],target_spike_offsets_seconds=offsets,actual_inputs_and_spikes=[dict(trial_id=o['trial_id'],sample_id=o['sample_id'],inputs=o['stimulus_times'],spikes=o['spike_times'])for o in obs]))
  rows.append(dict(group=c['group'],rotation=c['rotation'],target_position=c['target_position'],counts=c['counts'],target_spike_offsets_seconds=offsets,source_result=c['result']));del analysis,saved,obs,job;gc.collect();guard()
 files={'producer/worker.py':C/'worker.py','producer/request.json':C/'request.json','runtime/Console-runtime.json':runtime}
 source_roots=roots+[prior,wait,A]
 controls={B/'requests'/q['continuous_job'],B/'requests'/q['reset_job'],B/'requests'/q['recovered_continuous_job']}
 for i,root in enumerate(source_roots+sorted(controls)):
  require(root.is_dir(),'source_root_missing')
  for folder,dirs,names in os.walk(root,followlinks=False):
   dirs[:]=sorted(d for d in dirs if d!='.git');require(not any((Path(folder)/d).is_symlink()for d in dirs),'source_directory_alias')
   for name in sorted(names):
    if name=='.git':continue
    p=Path(folder)/name
    if p.is_symlink():require(p.parent.name=='EventsLog' and p.name in ['NeuroModeler.INFO','NeuroModeler.WARNING','NeuroModeler.ERROR','NeuroModeler.FATAL'] and p.resolve(strict=True).parent==p.parent,'unexpected_source_alias')
    files['source-'+str(i)+'/'+p.relative_to(root).as_posix()]=p
  if root in controls:
   def git(*args):return subprocess.check_output(['git','-C',str(root),*args],stderr=subprocess.STDOUT)
   head=git('rev-parse','HEAD').decode().strip();require(head==q['source_control_commits'][root.name],'original_control_commit_changed')
   for name in git('ls-tree','-r','--name-only',head).decode().splitlines():require((root/name).read_bytes()==git('show',head+':'+name),'original_controls_changed')
   bundle=O/('source-'+str(i)+'-controls.bundle');git('bundle','create',str(bundle),'HEAD');files['controls/'+bundle.name]=bundle
 for root in roots:
  for p in root.glob('run/process/loaded-files.json'):
   for rec in load(p):
    path=Path(rec['path']);actual=file_record(path);require(actual['size']==rec['size'] and actual['sha256']==rec['sha256'],'loaded_bytes_changed');files['actual-loaded-files/'+rec['sha256']+'/'+path.name]=path
 for p in O.glob('*.json'):files['audit/'+p.name]=p
 require(sum(p.stat().st_size for p in files.values())<=8*1024**3,'expanded_source_budget')
 body=create_native_bundle(files,O/'bundle',dictionary_bytes=8*1024**2,deduplicate_content=True);guard();require(body['archive_bytes']+file_record(O/'bundle/bundle.json')['size']<=512*1024**2,'canonical_publication_budget')
 require(_source_snapshot(A,q['actor_commit'])==before and source_closure(Path(q['sdk']))==rt['source_closure'] and file_record(runtime)==rr,'immutable_source_after_check')
 receipt=dict(kind='timelearner_saved_Classic_Rs_candidate_88_continuous_and_matched_reset_primary',schema_version=1,bundle=store(O/'bundle/bundle.json',arc),primary=store(O/'bundle/primary.tar.xz',arc),members=len(files),expanded_bytes=body['expanded_bytes'],runtime_manifest=rr,source_closure=rt['source_closure'],model_revision=q['model_revision'],threshold=q['threshold'],observations=88,cases=rows,canonical_dependencies=dependencies,full_native_audits=True,independent_restore_and_temporal_figures_pending=True,source_groups_reobserved_closed=True,new_Native_calls=0,new_Train=False,threshold_selected=False,scientific_verdict=None)
 p=arc/'experiments/2026-12-01'/(q['job_id']+'.json');rec=write(p,receipt,arc);write(M/'terminal.json',dict(execution='completed',catalogue=rec,receipt=receipt,UTC=datetime.datetime.now(datetime.timezone.utc).isoformat()))
except BaseException as e:
 write(M/'failure.json',dict(reason=repr(e),traceback=traceback.format_exc(),watchdog_errors=errors,source_primary_retained=True,no_Native_retry=True));raise
finally:
 stop.set()
 if 't'in globals():t.join(15)
 if pub:archive.release(pub['token'],note='Metadata-only primary publication ended; no Native calls.')
 if vol:volume.release(vol['token'],note='Metadata-only archive ended; all sources retained.')
 pool.release(lease['token'],note='Full primary audit ended; no Native calls.')

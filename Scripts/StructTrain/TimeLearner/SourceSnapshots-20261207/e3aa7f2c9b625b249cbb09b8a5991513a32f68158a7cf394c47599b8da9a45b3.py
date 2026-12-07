from pathlib import Path
import datetime,hashlib,json,os,shutil,sys,time,traceback
sys.dont_write_bytecode=True
C=Path(__file__).resolve().parent;q=json.loads((C/'request.json').read_bytes());B=Path(q['base']);A=Path(q['actor']);O=B/'readbacks'/q['job_id'];out=B/'readbacks'/(q['job_id']+'-native');sys.path.insert(0,str(A))
from Scripts.StructTrain.TimeLearner.runtime import file_record,source_closure
from Scripts.StructTrain.TimeLearner.owned_python_job import _source_snapshot,_allocated_output_bytes
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations,coalesce_resource_requests
from Scripts.StructTrain.TimeLearner.external_archive import resolve
from Scripts.StructTrain.TimeLearner.native_pipeline_worker import audit_run_manifest,run_job
from Scripts.StructTrain.TimeLearner.job_source_transport import TRANSPORT
from Scripts.StructTrain.TimeLearner.contained_process import inspect
from Scripts.StructTrain.TimeLearner.frozen_physical_iti_study import declare_job,condition
from Scripts.StructTrain.TimeLearner.recognition_metrics import load_physical_model_data_evaluation

def load(p):return json.loads(p.read_bytes())
def write(p,v):
 with p.open('x',encoding='utf8')as f:json.dump(v,f,ensure_ascii=False,indent=2,allow_nan=False);f.write(chr(10))
waiting=B/'readbacks'/q['awaited_job'];waiting_since=time.monotonic();(C/'progress.json').write_text(json.dumps(dict(phase='waiting-for-previous-rotation',UTC=datetime.datetime.now(datetime.timezone.utc).isoformat()))+chr(10))
while True:
 if(waiting/'failure.json').exists():raise RuntimeError('previous_rotation_failed_no_automatic_Train_or_retry')
 if(C/'cancel.request').exists()or time.monotonic()-waiting_since>7200:raise RuntimeError('rotation_wait_stopped')
 if(waiting/'terminal.json').is_file():
  assert load(waiting/'terminal.json')['execution']=='completed';owner=load(waiting/'owner.json');stat=Path('/proc')/str(owner['pid'])/'stat'
  if(not stat.exists()or stat.read_text().rsplit(')',1)[1].split()[19]!=str(owner['start_ticks'])or stat.read_text().rsplit(')',1)[1].split()[0]in ['Z','X'])and inspect(B/'readbacks'/(q['awaited_job']+'-native')/'process/contained')['all_processes_closed']:break
 time.sleep(10)
assert file_record(C/'worker.py')['sha256']==q['worker_sha256']and not O.exists()and not out.exists();arc=Path(q['archive']);assert hashlib.sha256((arc/'archive.root.json').read_bytes()).hexdigest()==q['archive_marker_sha256'];catalogue=arc/q['catalogue_relative'];cr=file_record(catalogue);assert cr['sha256']==q['catalogue_sha256'];bundle=load(resolve(load(catalogue)['bundle'],arc));D=Path(q['source']);models=list((D/'input/source').glob('*.json'));assert len(models)==1;model=models[0];records={}
for p in [D/'native/job.json',model,D/'run-manifest.json']:
 r=file_record(p);expected=bundle['members']['source-2/candidate-Classic-Rs-frozen-test/'+p.relative_to(D).as_posix()];assert expected['bytes']==r['size']and expected['sha256']==r['sha256'];records[str(p)]=r
runtime=Path(q['runtime']);rr=file_record(runtime);assert rr['sha256']==q['runtime_sha256']and source_closure(Path(q['sdk']))==load(runtime)['source_closure'];before=_source_snapshot(A,q['actor_commit']);assert shutil.disk_usage(B).free>=q['minimum_free_bytes']+q['maximum_output_bytes'];pool=Reservations.open_existing(B/'resource-reservations.sqlite3');lease=pool.reserve(q['job_id'],coalesce_resource_requests([dict(path=str(p),access=a)for p,a in[(A,'read'),(C,'read'),(D,'read'),(Path(q['sdk']),'read'),(Path(load(runtime)['executable']['path']).parent,'read'),(O,'write'),(out,'write')]]),ttl_seconds=900,demands=dict(slots=1,memory_bytes=12*1024**3,disk_bytes=q['maximum_output_bytes']));O.mkdir();write(O/'owner.json',dict(pid=os.getpid(),start_ticks=Path('/proc/self/stat').read_text().rsplit(')',1)[1].split()[19],boot_id=Path('/proc/sys/kernel/random/boot_id').read_text().strip(),unit=q['unit']));started=time.monotonic();last=[0.]
def monitor(state=None):
 if time.monotonic()-last[0]<2:return
 last[0]=time.monotonic()
 if(C/'cancel.request').exists():raise RuntimeError('Rs_cadence_cancel_requested')
 if time.monotonic()-started>20000:raise RuntimeError('Rs_cadence_wall_budget')
 if shutil.disk_usage(B).free<q['minimum_free_bytes']:raise RuntimeError('Rs_cadence_disk_floor')
 if _allocated_output_bytes(O)+(_allocated_output_bytes(out)if out.exists()else 0)>q['maximum_output_bytes']:raise RuntimeError('Rs_cadence_output_budget')
 pool.heartbeat(lease['token'],ttl_seconds=900)
try:
 assert audit_run_manifest(D/'run-manifest.json')['run_evidence_consistent'];job,design=declare_job(load(D/'native/job.json'),q['job_id'],rotation=2,cadence='short',reset_policy='preserve_neuron_dynamics');assert design['target_position']==6 and len(job['trials'])==8;write(O/'job.json',job);write(O/'design.json',design);design_threshold=__import__('Scripts.StructTrain.TimeLearner.physical_model_data_evidence',fromlist=['audit_physical_model_data']).audit_physical_model_data(job['source_model_data'],frozen=True)['effective_threshold'];write(O/'condition.json',condition(job,design,load(runtime),threshold=design_threshold));(O/'progress.json').write_text(json.dumps(dict(phase='native-running',UTC=datetime.datetime.now(datetime.timezone.utc).isoformat()))+chr(10));r=run_job('physical-model-evaluate',O/'job.json',model,runtime,out,19800,process_policy=dict(kind='timelearner_native_process_policy',schema_version=1,backend='bound_cgroup',memory_bytes=8*1024**3,tasks=64,cooperative_capture=True),job_source_transport=TRANSPORT,monitor=monitor);metrics=r['analysis']['metrics'];assert r['execution']=='completed'and r['validity']=='valid'and r['analysis']['frozen_model_verified']and len(metrics['trials'])==8 and metrics['effective_threshold']==design_threshold;_,observations=load_physical_model_data_evaluation(out/'native/evaluation.json');last_trial=observations[-1];quiet=last_trial['end']-last_trial['stimulus_times'][-1];assert quiet>=2-1e-12;events=[dict(trial_id=t['trial_id'],sample_id=t['sample_id'],inputs=t['stimulus_times'],spikes=t['spike_times'])for t in observations];assert file_record(catalogue)==cr and file_record(runtime)==rr and all(file_record(Path(p))==rec for p,rec in records.items())and _source_snapshot(A,q['actor_commit'])==before;write(O/'result.json',dict(kind='timelearner_Classic_Rs_short_stream_rotation2',schema_version=1,design=design,metrics=metrics,actual_timing_and_events=events,quiet_tail_seconds=quiet,frozen_model_verified=True,source_catalogue=cr,new_Train=False,threshold_selected=False,matched_reset_control_pending=True,independent_positive_holdout=False,scientific_verdict=None));write(O/'terminal.json',dict(execution='completed',result=file_record(O/'result.json'),counts=metrics['pooled_counts'],new_native_model_calls=1,source_Train_outcome_not_reclassified=True,matched_reset_control_pending=True,scientific_verdict=None,UTC=datetime.datetime.now(datetime.timezone.utc).isoformat()))
except BaseException as e:write(O/'failure.json',dict(type=type(e).__name__,reason=repr(e),traceback=traceback.format_exc(),no_automatic_Native_retry=True));raise
finally:
 if not(out/'process/contained/request.json').is_file()or inspect(out/'process/contained')['all_processes_closed']:pool.release(lease['token'],note='Rs short-stream target-last Native group closed; separate reset control and full matrix remain open.')

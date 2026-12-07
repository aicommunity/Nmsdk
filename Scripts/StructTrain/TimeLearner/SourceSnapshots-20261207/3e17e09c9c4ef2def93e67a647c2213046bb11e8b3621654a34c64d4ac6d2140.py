from tl_remote_api_20261130 import *
w=r'''from pathlib import Path
from copy import deepcopy
import datetime,json,os,sys,traceback
sys.dont_write_bytecode=True
C=Path(__file__).resolve().parent;q=json.loads((C/'request.json').read_bytes());B=Path(q['base']);A=Path(q['actor']);O=B/'readbacks'/q['job_id'];sys.path.insert(0,str(A))
from Scripts.StructTrain.TimeLearner.runtime import file_record
from Scripts.StructTrain.TimeLearner.owned_python_job import _source_snapshot
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations,coalesce_resource_requests
from Scripts.StructTrain.TimeLearner.native_pipeline_worker import audit_run_manifest
from Scripts.StructTrain.TimeLearner.native_evidence import load
from Scripts.StructTrain.TimeLearner.contained_process import inspect
from Scripts.StructTrain.TimeLearner.trial_response_comparison import trial_response_comparison
from Scripts.StructTrain.TimeLearner.recognition_metrics import load_physical_model_data_evaluation
from Scripts.StructTrain.TimeLearner.model_identity import canonical_model_sha256 as digest

def write(p,v):
 with p.open('x',encoding='utf8')as f:json.dump(v,f,indent=2,allow_nan=False);f.write(chr(10))
assert file_record(C/'worker.py')['sha256']==q['worker_sha256']and not O.exists();roots=[B/'readbacks'/name for name in q['source_jobs']];before=_source_snapshot(A,q['actor_commit']);pool=Reservations.open_existing(B/'resource-reservations.sqlite3');lease=pool.reserve(q['job_id'],coalesce_resource_requests([dict(path=str(p),access=a)for p,a in[(A,'read'),(C,'read'),*[(r,'read')for r in roots],*[(B/'readbacks'/(name+'-native'),'read')for name in q['source_jobs']],(O,'write')]]),ttl_seconds=900,demands=dict(slots=1,memory_bytes=3*1024**3,disk_bytes=16*1024**2));O.mkdir();write(O/'owner.json',dict(pid=os.getpid(),start_ticks=Path('/proc/self/stat').read_text().rsplit(')',1)[1].split()[19],boot_id=Path('/proc/sys/kernel/random/boot_id').read_text().strip(),unit=q['unit']))
try:
 rows=[];jobs=[];observations=[];metrics=[];bindings=[]
 for name,root in zip(q['source_jobs'],roots):
  terminal=load(root/'terminal.json');assert terminal['execution']=='completed';run=B/'readbacks'/(name+'-native');assert inspect(run/'process/contained')['all_processes_closed'];audit=audit_run_manifest(run/'run-manifest.json');assert audit['run_evidence_consistent'];job=load(run/'native/job.json');jobs.append(job);spec,obs=load_physical_model_data_evaluation(run/'native/evaluation.json');observations.append(obs);r=load(root/'result.json');assert r['frozen_model_verified']and r['metrics']['validity']=='valid'and len(obs)==8;metrics.append(r['metrics']);bindings.append(dict(result=file_record(root/'result.json'),run_manifest=file_record(run/'run-manifest.json')))
 normalized=[]
 for job in jobs:
  j=deepcopy(job);j.pop('sha256');j.pop('run_id')
  for trial in j['trials']:
   for key in ['run_id','trial_id','reset_policy']:trial.pop(key)
  normalized.append(j)
 assert normalized[0]==normalized[1]and jobs[0]['source_model_data']==jobs[1]['source_model_data'];model=jobs[0]['source_model_data'];sources=[B/'readbacks'/(name+'-native')/'native'for name in q['source_jobs']]
 with trial_response_comparison(model,physical_data=True)as compare:first=compare(load(sources[0]/'trial-0.json'),load(sources[1]/'trial-0.json'))
 assert first['response_preserved']
 for index,(left,right)in enumerate(zip(*observations)):
  assert left['sample_id']==right['sample_id']and len(left['stimulus_times'])==len(right['stimulus_times'])and all(abs(a-b)<=1e-12 for a,b in zip(left['stimulus_times'],right['stimulus_times']))
  if left['label']=='target':
   for policy,o in [('preserve_neuron_dynamics',left),('reset_per_trial',right)]:
    last=o['stimulus_times'][-1];rows.append(dict(policy=policy,last_input=last,spike_times=o['spike_times'],spikes_before_last_input=[s for s in o['spike_times']if s<last-1e-12],spike_offsets_seconds=[s-last for s in o['spike_times']]))
 assert len(rows)==2 and rows[0]['spikes_before_last_input']and not rows[1]['spikes_before_last_input'];assert _source_snapshot(A,q['actor_commit'])==before;proof=dict(kind='timelearner_Rs_short_cadence_matched_reset_comparison',schema_version=1,source_jobs=q['source_jobs'],bindings=bindings,common_job_except_run_and_reset_sha256=digest(normalized[0]),only_declared_scientific_factor='following_trial_reset_policy',first_trial_response_comparison=first,all_actual_input_timestamps_match=True,target_timing=rows,counts=[m['pooled_counts']for m in metrics],both_models_frozen=True,all_native_groups_closed=True,additional_early_target_spike_absent_with_reset=True,causal_conclusion_scope='These two measured runs of this fixed model/order/interval only; no general robustness or independently learned repetition claimed.',new_native_calls=0,scientific_verdict=None);write(O/'report.json',proof);write(O/'terminal.json',dict(execution='completed',report=file_record(O/'report.json'),new_native_calls=0,UTC=datetime.datetime.now(datetime.timezone.utc).isoformat()))
except BaseException as e:write(O/'failure.json',dict(type=type(e).__name__,reason=repr(e),traceback=traceback.format_exc(),no_Native_retry=True));raise
finally:pool.release(lease['token'],note='Closed matched-reset analysis; no Native model calculation or data mutation.')
'''
j='Rs-baseline-short-matched-reset-analysis-m40-20261130';D=T/(j+'-controls');assert not D.exists();D.mkdir();ast.parse(w,feature_version=(3,10));(D/'worker.py').write_text(w,'utf8');q=dict(job_id=j,unit='timelearner-'+j,base='/media/user/Data/TimeLearnerRefactor',actor='/media/user/Data/TimeLearnerRefactor/operators/fourth-reset-78a95aff-20261130',actor_commit='78a95aff906d1099d9a02edab8f8a414a4e2a53c',source_jobs=['rs-baseline-short-continuous-target-last-m40-20261130','rs-baseline-short-reset-target-last-m40-20261130'],worker_sha256=hashlib.sha256((D/'worker.py').read_bytes()).hexdigest());(D/'request.json').write_text(json.dumps(q,indent=2)+chr(10),'utf8');print(control_dispatch('17',q['base'],j,D,memory=4*1024**3,wall=3600))

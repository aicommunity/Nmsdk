from pathlib import Path
import datetime,gc,hashlib,json,os,shutil,sys,time,traceback
sys.dont_write_bytecode=True
C=Path(__file__).resolve().parent;q=json.loads((C/'request.json').read_bytes());B,A,V,arc=map(Path,[q['base'],q['actor'],q['data'],q['archive']]);M=B/'readbacks'/q['job_id'];O=V/'experiments/timelearner'/q['job_id'];D=Path(q['source']);sys.path.insert(0,str(A));os.environ['NMSDK_STRUCTTRAIN_ARCHIVE_ROOT']=str(arc)
from Scripts.StructTrain.TimeLearner.runtime import file_record,source_closure
from Scripts.StructTrain.TimeLearner.generated_metadata import write_json_record
from Scripts.StructTrain.TimeLearner.owned_python_job import _source_snapshot,_allocated_output_bytes
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations,coalesce_resource_requests
from Scripts.StructTrain.TimeLearner.native_pipeline_worker import run_job,audit_run_manifest
from Scripts.StructTrain.TimeLearner.frozen_physical_order_study import declare_job,condition,balanced_orders
from Scripts.StructTrain.TimeLearner.recognition_metrics import load_physical_model_data_evaluation
from Scripts.StructTrain.TimeLearner.physical_model_data_evidence import audit_physical_model_data
from Scripts.StructTrain.TimeLearner.job_source_transport import TRANSPORT
from Scripts.StructTrain.TimeLearner.contained_process import inspect
from Scripts.StructTrain.TimeLearner.external_archive import resolve
def load(p):return json.loads(p.read_bytes())
def require(v,why):
    if not v:raise RuntimeError(why)
def write(p,v):return write_json_record(p,v,output_root=M if p.is_relative_to(M)else O)['file']
def primary(p,v):
    with p.open('x',encoding='utf8')as f:json.dump(v,f,indent=2,allow_nan=False);f.write(chr(10));f.flush();os.fsync(f.fileno())
require(file_record(C/'balanced-worker.py')['sha256']==q['balanced_worker_sha256'] and load(B/'readbacks'/(q['job_id']+'-prepare')/'tests.json')['testsRun']==15 and not M.exists() and not O.exists(),'new_reset_control_output_required')
require(load(V/'data.root.json')['storage_id']=='53aa6baa-14da-4688-b16c-7bbd52b8dae3','Data2_changed')
require(hashlib.sha256((arc/'archive.root.json').read_bytes()).hexdigest()==q['archive_marker_sha256'],'canonical_marker_changed')
before=_source_snapshot(A,q['actor_commit']);begun=time.monotonic();wait=B/'readbacks'/q['wait_for'];pool=Reservations.open_existing(B/'resource-reservations.sqlite3')
while not (wait/'terminal.json').is_file():
    require(not (wait/'failure.json').exists(),'previous_position_run_failed_preserved')
    require(time.monotonic()-begun<q['wait_seconds'] and not(C/'cancel.request').exists(),'previous_run_wait_budget');time.sleep(10)
previous=load(wait/'terminal.json');require(previous['execution']=='completed' and previous['receipt']['observations']==88 and previous['receipt']['new_Native_calls']==0,'complete_previous_88_primary_audit_required')
while pool.inspect()['reserved']['slots']:
    require(time.monotonic()-begun<q['wait_seconds']+120,'previous_lease_not_released');time.sleep(2)
require(all(inspect(Path(c['source_result']['path']).parent/'run/process/contained')['all_processes_closed']for c in previous['receipt']['cases']),'previous_native_groups_live')
catalogue=arc/q['catalogue_relative'];cr=file_record(catalogue);require(cr['sha256']==q['catalogue_sha256'],'source_catalogue_changed');bundle=load(resolve(load(catalogue)['bundle'],arc));records={}
models=list((D/'input/source').glob('*.json'));require(len(models)==1,'original_model_count');model=models[0]
for p in [D/'native/job.json',D/'run-manifest.json',model]:
    rec=file_record(p);expected=bundle['members'][q['source_member_prefix']+p.relative_to(D).as_posix()];require(rec['sha256']==expected['sha256'] and rec['size']==expected['bytes'],'actual_model_source_changed');records[str(p)]=rec
source_job=load(D/'native/job.json');threshold=audit_physical_model_data(source_job['source_model_data'],frozen=True)['effective_threshold'];revision=source_job['source_model_data']['model_revision']
runtime=Path(q['runtime']);rt=load(runtime);rr=file_record(runtime);require(rr['sha256']==q['runtime_sha256'] and source_closure(Path(q['sdk']))==rt['source_closure'],'unchanged_compiled_runtime_required')
require(shutil.disk_usage(B).free>=q['minimum_local_free_bytes']+q['maximum_local_outputs'] and shutil.disk_usage(V).free>=32*1024**3+q['maximum_shared_outputs'],'reset_control_disk_admission')
read_roots=[A,C,D,Path(q['sdk']),Path(rt['executable']['path']).parent,wait]
lease=pool.reserve(q['job_id'],coalesce_resource_requests([dict(path=str(p),access='read')for p in read_roots]+[dict(path=str(M),access='write')]),ttl_seconds=900,demands=dict(slots=1,memory_bytes=12*1024**3,disk_bytes=q['maximum_local_outputs']))
volume=Reservations.open_existing(B/'resource-reservations-disk2tb.sqlite3');vol=None;M.mkdir();write(M/'owner.json',dict(pid=os.getpid(),start_ticks=Path('/proc/self/stat').read_text().rsplit(')',1)[1].split()[19],boot_id=Path('/proc/sys/kernel/random/boot_id').read_text().strip(),unit=q['unit']));started=time.monotonic();last=[0.];groups=[];results=[]
def monitor(state=None):
    if time.monotonic()-last[0]<2:return
    last[0]=time.monotonic();require(not(C/'cancel.request').exists(),'matched_reset_cancelled');require(time.monotonic()-started<q['whole_wall_seconds'],'matched_reset_whole_wall_budget')
    require(shutil.disk_usage(B).free>=q['minimum_local_free_bytes'] and shutil.disk_usage(V).free>=32*1024**3,'matched_reset_disk_floor')
    require(_allocated_output_bytes(M)<=q['maximum_local_outputs'] and _allocated_output_bytes(O)<=q['maximum_shared_outputs'],'matched_reset_output_budget');pool.heartbeat(lease['token'],ttl_seconds=900);volume.heartbeat(vol['token'],ttl_seconds=900)
try:
    vol=volume.reserve(q['job_id']+'-data2',[dict(path=str(O),access='write'),dict(path=str(D),access='read')],ttl_seconds=900,demands=dict(disk_bytes=q['maximum_shared_outputs']));O.mkdir()
    require(audit_run_manifest(D/'run-manifest.json')['run_evidence_consistent'],'original_frozen_source_audit_failed')
    write(M/'experiment-declaration.json',dict(kind='timelearner_saved_Classic_Rs_candidate_short_predecessor_balanced_controls',schema_version=1,cases=q['cases'],sample_orders=balanced_orders([t['sample_id']for t in source_job['trials']]),source_revision=revision,threshold=threshold,cadence='short',M=4,frequency_hz=2000,new_Train=False,threshold_selected=False,independent_stochastic_repetitions=False,expected_response_counts=None,source_previous_primary_audit=file_record(wait/'terminal.json'),source_catalogue=cr,all_permutations_checked=False,higher_order_history_balanced=False,scientific_verdict=None))
    for declared in q['cases']:
        order_index=declared['order_index'];policy=declared['reset_policy'];case=O/declared['case_id'];case.mkdir();out=case/'run';groups.append(out/'process/contained')
        job,design=declare_job(source_job,q['job_id']+'/'+declared['case_id'],order_index=order_index,cadence='short',reset_policy=policy)
        require(job['trials'][0]['reset_policy']=='reset_per_trial' and all(t['reset_policy']==policy for t in job['trials'][1:]) and [t['sample_id']for t in job['trials']]==design['sample_order'],'predecessor_balanced_design_changed')
        primary(case/'job.json',job);write(case/'design.json',design);write(case/'condition.json',condition(job,design,rt,threshold=threshold))
        (M/'progress.json').write_text(json.dumps(dict(phase='frozen-native-balanced-predecessors',order_index=order_index,reset_policy=policy,target_position=design['target_position'],target_predecessor=design['target_predecessor'],completed_cases=len(results),UTC=datetime.datetime.now(datetime.timezone.utc).isoformat()))+'\n')
        r=run_job('physical-model-evaluate',case/'job.json',model,runtime,out,q['per_case_wall_seconds'],process_policy=dict(kind='timelearner_native_process_policy',schema_version=1,backend='bound_cgroup',memory_bytes=8*1024**3,tasks=64,cooperative_capture=True),job_source_transport=TRANSPORT,monitor=monitor)
        metrics=r['analysis']['metrics'];require(r['execution']=='completed' and r['validity']=='valid' and r['analysis']['frozen_model_verified'] and len(metrics['trials'])==8 and metrics['effective_threshold']==threshold,'matched_reset_incomplete_or_changed_model')
        _,observations=load_physical_model_data_evaluation(out/'native/evaluation.json');target=next(o for o in observations if o['label']=='target');require(observations.index(target)==design['target_position'] and observations[-1]['end']-observations[-1]['stimulus_times'][-1]>=2-1e-12,'matched_reset_target_or_quiet_tail_changed')
        value=dict(order_index=order_index,reset_policy=policy,design=design,metrics=metrics,target_spike_offsets_seconds=[t-target['stimulus_times'][-1]for t in target['spike_times']],actual_timing_and_events=[dict(trial_id=t['trial_id'],sample_id=t['sample_id'],inputs=t['stimulus_times'],spikes=t['spike_times'])for t in observations],model_revision=revision,frozen_model_verified=True,source_catalogue=cr,new_Train=False,threshold_selected=False,independent_stochastic_repetitions=False,scientific_verdict=None)
        rec=write(case/'result.json',value);results.append(dict(order_index=order_index,reset_policy=policy,target_position=design['target_position'],target_predecessor=design['target_predecessor'],counts=metrics['pooled_counts'],target_spike_offsets_seconds=value['target_spike_offsets_seconds'],result=rec));write(case/'terminal.json',dict(execution='completed',result=rec))
        del r,metrics,observations,job,value;gc.collect();monitor()
    require(all(file_record(Path(p))==rec for p,rec in records.items()) and file_record(runtime)==rr and file_record(catalogue)==cr and _source_snapshot(A,q['actor_commit'])==before,'matched_reset_source_after_check')
    write(M/'terminal.json',dict(execution='completed',cases=results,observations=8*len(results),primary_output=str(O),predecessor_balanced_controls=True,all_permutations_checked=False,higher_order_history_balanced=False,new_Train=False,threshold_selected=False,full_archive_and_independent_reader_and_temporal_figures_pending=True,source_training_outcome_not_reclassified=True,scientific_verdict=None,UTC=datetime.datetime.now(datetime.timezone.utc).isoformat()))
except BaseException as e:
    write(M/'failure.json',dict(reason=repr(e),traceback=traceback.format_exc(),completed_cases=results,no_automatic_native_retry=True));raise
finally:
    if all(not(g/'request.json').is_file() or inspect(g)['all_processes_closed']for g in groups):
        if vol:volume.release(vol['token'],note='All reset control groups closed; unique primary retained on Data2.')
        pool.release(lease['token'],note='Frozen matched reset controls closed; no new training or threshold selection.')

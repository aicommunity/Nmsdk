from pathlib import Path
from copy import deepcopy
import datetime,hashlib,json,os,shutil,sys,time,traceback
sys.dont_write_bytecode=True
C=Path(__file__).resolve().parent;q=json.loads((C/'request.json').read_bytes());B,A=Path(q['base']),Path(q['actor']);O=B/'readbacks'/q['job_id'];sys.path.insert(0,str(A))
from Scripts.StructTrain.TimeLearner.runtime import file_record,source_closure,applied_loader_environment
from Scripts.StructTrain.TimeLearner.owned_python_job import _source_snapshot,_allocated_output_bytes
from Scripts.StructTrain.TimeLearner.native_pipeline_worker import validate_job,run_job
from Scripts.StructTrain.TimeLearner.contained_runner import execute
from Scripts.StructTrain.TimeLearner.contained_process import inspect
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations,coalesce_resource_requests
from Scripts.StructTrain.TimeLearner.generated_metadata import write_json_record
from Scripts.StructTrain.TimeLearner.model_identity import canonical_model_sha256 as digest
from Scripts.StructTrain.TimeLearner.condition import ConditionSpec,artifact
def load(p):return json.loads(p.read_bytes())
def require(v,why):
    if not v:raise RuntimeError(why)
def write(p,v):return write_json_record(p,v,output_root=O)['file']
require(file_record(C/'worker.py')['sha256']==q['worker_sha256'] and not O.exists(),'fresh_budget24_output_required')
wait=B/'readbacks'/q['wait_for'];start=time.monotonic()
while not (wait/'terminal.json').is_file():
    require(not (wait/'failure.json').exists(),'previous_report_failed_preserved')
    require(time.monotonic()-start<21000 and not (C/'cancel.request').exists(),'wait_budget_or_cancel');time.sleep(10)
require(load(wait/'terminal.json')['execution']=='completed','previous_reader_required')
pool=Reservations.open_existing(B/'resource-reservations.sqlite3')
while pool.inspect()['reserved']['slots']:
    require(time.monotonic()-start<21100,'previous_reader_lease_not_released');time.sleep(2)
original=load(C/'base-job.json');require(file_record(C/'base-job.json')['sha256']==q['base_job_file_sha256'],'baseline_job_changed')
job=load(C/'train-job.json');expected=deepcopy(original);expected['configuration']['run_id']=q['job_id'];expected['configuration']['search']['maximum_candidates_per_input']=24;expected['configuration']['search']['maximum_probes']=512;expected['sha256']=digest({k:v for k,v in expected.items()if k!='sha256'})
require(job==expected,'undeclared_budget24_edit');validate_job('train',job)
rtp=Path(q['runtime']);rt=load(rtp);rr=file_record(rtp);require(rr['sha256']==q['runtime_sha256'] and source_closure(Path(q['sdk']))==rt['source_closure'],'unchanged_compiled_runtime_required');before=_source_snapshot(A,q['actor_commit'])
require(shutil.disk_usage(B).free>=32*1024**3+6*1024**3,'jump32GiB_disk_admission')
lease=pool.reserve(q['job_id'],coalesce_resource_requests([dict(path=str(p),access=a)for p,a in [(A,'read'),(C,'read'),(Path(q['sdk']),'read'),(Path(rt['executable']['path']).parent,'read'),(wait,'read'),(O,'write')]]),ttl_seconds=900,demands=dict(slots=1,memory_bytes=12*1024**3,disk_bytes=6*1024**3))
O.mkdir();write(O/'owner.json',dict(pid=os.getpid(),start_ticks=Path('/proc/self/stat').read_text().rsplit(')',1)[1].split()[19],boot_id=Path('/proc/sys/kernel/random/boot_id').read_text().strip(),unit=q['unit']));begun=time.monotonic();last=[0.];groups=[]
def monitor(state=None):
    if time.monotonic()-last[0]<2:return
    last[0]=time.monotonic();require(not (C/'cancel.request').exists(),'budget24_cancelled');require(time.monotonic()-begun<35000,'budget24_whole_wall_budget')
    require(shutil.disk_usage(B).free>=32*1024**3 and _allocated_output_bytes(O)<=6*1024**3,'budget24_disk_floor_or_output_budget');pool.heartbeat(lease['token'],ttl_seconds=900)
try:
    cfg=deepcopy(job['configuration']);cfg.pop('run_id')
    payloads=dict(algorithm=dict(implementation_id=job['implementation_id'],native_executable_sha256=rt['executable']['sha256']),model_spec=cfg['model'],storage_profiles=dict(profiles=job['profile_archives']),initial_state=dict(fresh_native_preflight=True,imported_references=False),training_plan=dict(configuration=cfg,optional_modes=job['optional_modes'],calculate_mode=job['calculate_mode'],structure_build_mode=job['structure_build_mode']),input_data=dict(initial_isi=cfg['model']['initial_isi']),presentation_protocol=dict(frequency_hz=2000,duration_seconds=cfg['duration'],reset_policy='native_baseline'),calibration_spec=dict(performed=False),evaluation_spec=dict(performed=False),execution_policy=dict(native_memory_bytes=8*1024**3,native_wall_seconds=33000,automatic_retry=False),randomness_spec=dict(stochastic_source_declared=False))
    artifacts={k:artifact(k,v)for k,v in payloads.items()};condition=ConditionSpec(controller_version=2,amplitude_goal='captured_per_input',**{k:v['sha256']for k,v in artifacts.items()});condition.resolve({v['sha256']:v for v in artifacts.values()});require(ConditionSpec.loads(condition.dumps())==condition,'condition_roundtrip');write(O/'condition.json',dict(condition=condition.to_object(),fingerprint=condition.fingerprint,artifacts=artifacts,descriptor_integrity_only=True,scientific_verdict=None))
    write(O/'experiment-declaration.json',dict(kind='timelearner_Branch_Rs_TauH0_bounded_search_inventory_extension',schema_version=1,baseline=q['base_job_file_sha256'],maximum_candidates_before=8,maximum_candidates_after=24,maximum_probes_before=160,maximum_probes_after=512,original_physics_and_tolerances_unchanged=True,source_Train_not_continued=True,fresh_references_required=True,no_automatic_retry=True,scientific_verdict=None))
    with applied_loader_environment(rt):
        (O/'progress.json').write_text(json.dumps(dict(phase='fresh-native-preflight',UTC=datetime.datetime.now(datetime.timezone.utc).isoformat()))+'\n');pre=O/'preflight';groups.append(pre/'process/contained')
        result=run_job('preflight',C/'train-job.json',None,rtp,pre,900,process_policy=dict(kind='timelearner_native_process_policy',schema_version=1,backend='bound_cgroup',memory_bytes=8*1024**3,tasks=64,cooperative_capture=True),monitor=monitor)
        require(result['execution']=='completed' and result['validity']=='valid','budget24_preflight_failed');initial=load(pre/'native/initial-state.json');require(not initial['training_started'] and all(p['length']==1 and p['resistance']==86e6 and p['synapses']==1 for p in initial['parameters']),'fresh_initial_structure_required')
        write(O/'cold-start-accepted.json',dict(preflight_manifest=file_record(pre/'run-manifest.json'),initial=file_record(pre/'native/initial-state.json'),native_initial_verified=True))
        dest=O/'train';dest.mkdir();groups.append(dest/'process/contained');(O/'progress.json').write_text(json.dumps(dict(phase='native-cold-train-candidate24',UTC=datetime.datetime.now(datetime.timezone.utc).isoformat()))+'\n')
        result=execute(rt,['--app-ini',rt['app_ini']['path'],'--timelearner-train',str(C/'train-job.json'),'--timelearner-output',str(dest/'native')],Path(rt['executable']['path']).parent,dest/'process',33000,memory_bytes=8*1024**3,tasks=64,cooperative_capture=True,monitor=monitor)
        write(dest/'process-result.json',result);require(result['all_processes_closed'] and result['runtime_provenance']=='loaded_files_captured','budget24_process_or_runtime_capture_incomplete');ex=load(dest/'native/execution.json');require(ex['sha256']==digest({k:v for k,v in ex.items()if k!='sha256'}) and ex['job_sha256']==job['sha256'],'budget24_execution_binding_changed')
        require(_source_snapshot(A,q['actor_commit'])==before and file_record(rtp)==rr,'source_changed_after_budget24')
        write(O/'terminal.json',dict(execution=result['execution'],training_outcome=ex['training_outcome'],completed_boundary=ex['completed_boundary'],execution_file=file_record(dest/'native/execution.json'),native_execution_counts=ex['native_execution_counts'],model_revision=ex['model_revision'],full_primary_audit_pending=True,classification_not_performed=True,scientific_verdict=None,UTC=datetime.datetime.now(datetime.timezone.utc).isoformat()))
except BaseException as e:
    write(O/'failure.json',dict(reason=repr(e),traceback=traceback.format_exc(),no_automatic_native_retry=True));raise
finally:
    if all(not (g/'request.json').is_file() or inspect(g)['all_processes_closed']for g in groups):pool.release(lease['token'],note='Budget24 native groups closed; full data audit, model transfer and Test remain required.')

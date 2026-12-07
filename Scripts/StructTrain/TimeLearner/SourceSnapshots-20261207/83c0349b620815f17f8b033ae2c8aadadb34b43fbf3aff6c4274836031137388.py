from pathlib import Path
import datetime,hashlib,json,os,shutil,sys,time,traceback
sys.dont_write_bytecode=True
C=Path(__file__).resolve().parent;q=json.loads((C/'request.json').read_bytes());B=Path('/home/user/timelearner-refactor');O=B/'readbacks'/q['job_id'];D=Path('/mnt/disk2tb/Nmsdk-StructTrainExpData/experiments/timelearner')/q['job_id'];A=Path(q['actor']);sys.path.insert(0,str(A))
from Scripts.StructTrain.TimeLearner.runtime import file_record,source_closure
from Scripts.StructTrain.TimeLearner.owned_python_job import _source_snapshot,_allocated_output_bytes
from Scripts.StructTrain.TimeLearner.prepared_physical_export import prepare_threshold,run as threshold_run
from Scripts.StructTrain.TimeLearner.physical_model_data_evidence import audit_physical_model_data
from Scripts.StructTrain.TimeLearner.native_pipeline_worker import run_job
from Scripts.StructTrain.TimeLearner.linux_physical_recognition_sequence import job_for
from Scripts.StructTrain.TimeLearner.physical_threshold_proposal import propose_physical_same_matrix_threshold
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
from Scripts.StructTrain.TimeLearner.job_source_transport import TRANSPORT
from Scripts.StructTrain.TimeLearner.contained_process import inspect
from Scripts.StructTrain.TimeLearner.model_identity import canonical_model_sha256

def load(p):return json.loads(p.read_bytes())
def write(p,v):
 with p.open('x',encoding='utf8')as f:json.dump(v,f,indent=2,allow_nan=False);f.write('\n')
assert file_record(C/'worker.py')['sha256']==q['worker_sha256']and not O.exists()and not D.exists();assert hashlib.sha256((C/'patterns.json').read_bytes()).hexdigest()==q['patterns_sha256'];patterns=load(C/'patterns.json');assert len(patterns)==8
assert shutil.disk_usage(B).free>=2*1024**3 and shutil.disk_usage(D.parent).free>=20*1024**3
assert load(D.parent.parent.parent/'data.root.json')['storage_id']=='53aa6baa-14da-4688-b16c-7bbd52b8dae3'
O.mkdir();D.mkdir();write(O/'owner.json',dict(pid=os.getpid(),start_ticks=Path('/proc/self/stat').read_text().rsplit(')',1)[1].split()[19],boot_id=Path('/proc/sys/kernel/random/boot_id').read_text().strip(),unit=q['unit']));before=_source_snapshot(A,q['actor_commit']);runtime=Path(q['runtime']);runtime_record=file_record(runtime);assert runtime_record['sha256']==q['runtime_sha256'];sdk=Path(q['sdk']);assert source_closure(sdk)==load(runtime)['source_closure'];original=Path(q['conversion_result']);origin_record=file_record(original);assert origin_record['sha256']==q['conversion_result_sha256'];bound=load(original);pool=Reservations.open_existing(B/'resource-reservations.sqlite3');volume=Reservations.open_existing(B/'resource-reservations-disk2tb.sqlite3');results=[];started=time.monotonic()
try:
 for source in bound['cases']:
  name=source['case'];assert name in q['cases'];base=Path(source['recognition_DATA']['path']);assert file_record(base)==source['recognition_DATA'];assert audit_physical_model_data(load(base),frozen=True)['effective_threshold']==100;phases=[];candidate=None
  for phase in ['baseline','threshold','confirmation','frozen-test']:
   key=q['job_id']+'-'+name+'-'+phase;write(O/(name+'-'+phase+'-started.json'),dict(UTC=datetime.datetime.now(datetime.timezone.utc).isoformat(),case=name,phase=phase));assert time.monotonic()-started<q['whole_wall_seconds']-4000 and shutil.disk_usage(B).free>=2*1024**3
   if phase=='threshold':
    if candidate['status']!='candidate':break
    plan=dict(kind='timelearner_prepared_physical_threshold_plan',schema_version=1,source_data=file_record(base),runtime_manifest=runtime_record,sdk_source=str(sdk),python_source=str(A),controls=str(B/'requests'/key),inputs=str(B/'readbacks'/(key+'-inputs')),output=str(B/'readbacks'/key),job_id=key,threshold=candidate['threshold']);path=O/(name+'-threshold-plan.json');write(path,plan);prepare_threshold(path);threshold_run(Path(plan['controls']));terminal=load(Path(plan['output'])/'terminal.json');assert terminal['physical_roundtrip_verified']and not terminal['calibration_confirmed'];active=Path(plan['output'])/'native/model.json';phases.append(dict(phase=phase,native_terminal=terminal,physical_DATA=file_record(active)));continue
   data=base if phase=='baseline'else active;data_record=file_record(data);model=load(data);p=dict(q=dict(job_id=q['job_id']+'-'+name,patterns=patterns));job=job_for(p,phase,model);jp=O/(name+'-'+phase+'-job.json');write(jp,job);out=D/(name+'-'+phase)
   lease=pool.reserve(key,[dict(path=str(p),access=a)for p,a in [(A,'read'),(C,'read'),(sdk,'read'),(Path(load(runtime)['executable']['path']).parent,'read'),(data.parent,'read'),(O,'write')]],ttl_seconds=600,demands=dict(slots=1,memory_bytes=12*1024**3,disk_bytes=64*1024**2));data_lease=volume.reserve(key+'-data',[dict(path=str(out),access='write')],ttl_seconds=600,demands=dict(disk_bytes=1024**3));write(O/(name+'-'+phase+'-reservations.json'),dict(memory=lease,data=data_lease));last=[0.]
   def monitor(state=None):
    if time.monotonic()-last[0]<2:return
    last[0]=time.monotonic();assert time.monotonic()-started<q['whole_wall_seconds']-120 and not(C/'cancel.request').exists();assert shutil.disk_usage(B).free>=2*1024**3 and shutil.disk_usage(D).free>=20*1024**3 and (0 if not out.exists()else _allocated_output_bytes(out))<=768*1024**2;pool.heartbeat(lease['token'],ttl_seconds=600);volume.heartbeat(data_lease['token'],ttl_seconds=600)
   try:
    r=run_job('physical-model-evaluate',jp,data,runtime,out,q['native_wall_seconds'],process_policy=dict(kind='timelearner_native_process_policy',schema_version=1,backend='bound_cgroup',memory_bytes=8*1024**3,tasks=64,cooperative_capture=True),job_source_transport=TRANSPORT,monitor=monitor);assert r['execution']=='completed'and r['validity']=='valid'and r['analysis']['frozen_model_verified']and r['analysis']['metrics']['validity']=='valid'and len(r['analysis']['metrics']['trials'])==8 and file_record(data)==data_record;assert inspect(out/'process/contained')['all_processes_closed'];audit=r['analysis'];phase_result=dict(phase=phase,execution='completed',counts=audit['metrics']['pooled_counts'],model_revision=model['model_revision'],threshold=audit_physical_model_data(model,frozen=True)['effective_threshold'],native_execution=file_record(out/'native/execution.json'),complete_windows=8,frozen_model_verified=True,job_sha256=job['sha256'])
    if phase=='baseline':candidate=propose_physical_same_matrix_threshold(out/'native',job,model);write(O/(name+'-threshold-proposal.json'),candidate);phase_result['proposal']=candidate
    write(O/(name+'-'+phase+'-result.json'),phase_result);phases.append(phase_result)
   finally:
    if not(out/'process/contained/request.json').exists()or inspect(out/'process/contained')['all_processes_closed']:
     pool.release(lease['token'],note='Closed actual evaluation phase; source Train stays budget exhausted.');volume.release(data_lease['token'],note='Closed retained external primary; source Train unchanged.')
  result=dict(case=name,original_source=source,phases=phases,protocol='historical_same_matrix',independent_holdout=False,original_Train_outcome=source['original_source']['training_outcome'],source_Train_model_revision=source['original_source']['model_revision'],training_certificate_transferred=False,scientific_verdict=None);write(O/(name+'-result.json'),result);results.append(result)
 assert file_record(original)==origin_record and file_record(runtime)==runtime_record and _source_snapshot(A,q['actor_commit'])==before;write(O/'result.json',dict(cases=results,original_execution_reclassified=False,CPP_retrained=False,SameMatrix=True,independent_holdout=False,scientific_verdict=None));write(O/'terminal.json',dict(execution='completed',cases=len(results),result=file_record(O/'result.json'),external_primaries=str(D),UTC=datetime.datetime.now(datetime.timezone.utc).isoformat(),scientific_verdict=None))
except BaseException as e:write(O/'failure.json',dict(reason=str(e),traceback=traceback.format_exc(),original_data_retained=True,no_automatic_native_retry=True,scientific_verdict=None));raise

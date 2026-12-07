from pathlib import Path
import os,sys,json,subprocess,shutil,gc,traceback
sys.dont_write_bytecode=True
C=Path(__file__).resolve().parent;q=json.loads((C/'request.json').read_bytes())
B,A,S=map(Path,(q[k] for k in ('base','actor','sdk_source')))
O=B/'readbacks'/q['job_id'];assert not O.exists();O.mkdir()
log=(O/'worker.log').open('x',encoding='utf8',buffering=1);sys.stdout=sys.stderr=log;sys.path.insert(0,str(A))
from Scripts.StructTrain.TimeLearner.runtime import file_record,source_closure
from Scripts.StructTrain.TimeLearner.process_runner import verify_runtime
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations,coalesce_resource_requests
from Scripts.StructTrain.TimeLearner.generated_metadata import write_json_record
from Scripts.StructTrain.TimeLearner.contained_process import inspect
from Scripts.StructTrain.TimeLearner.owned_python_job import _source_snapshot
from Scripts.StructTrain.TimeLearner.physical_model_data_evidence import audit_physical_model_data
from Scripts.StructTrain.TimeLearner.model_identity import canonical_model_sha256 as digest
from Scripts.StructTrain.TimeLearner.prepared_physical_export import prepare_conversion,run
def load(p):return json.loads(Path(p).read_bytes())
def require(value,reason):
 if not value:raise ValueError(reason)
def write(p,v):return write_json_record(p,v,output_root=O)
pool=lease=None
try:
 require(file_record(C/'worker.py')['sha256']==q['worker_sha256'],'recovery_worker_changed')
 source=Path(q['source_output']);rp=Path(q['runtime_manifest']['path']);runtime=load(rp)
 require(file_record(rp)==q['runtime_manifest'],'recovery_new_runtime_manifest_changed')
 verify_runtime(runtime);closure=source_closure(S);require(closure==runtime['source_closure'],'recovery_new_SDK_changed')
 closure_path=C/'source-closure-on-M40.json'
 require(file_record(closure_path)['sha256']==q['source_closure_sha256'],'recovery_original_worker_closure_receipt_changed')
 observed=load(closure_path)
 require(observed['source_host']=='10.245.1.17' and observed['source_output']==str(source) and observed['Native']['all_processes_closed'] is True and observed['source_records']==q['source_records'],'recovery_original_worker_closure_unbound')
 require(shutil.disk_usage(B).free>=33*1024**3,'recovery_disk_floor')
 require(all(file_record(Path(v['path']))==v for v in q['source_records'].values()),'recovery_original_bytes_changed')
 target=q['conversion_job_id'];CC=B/'requests'/target;I=B/'readbacks'/(target+'-inputs');N=B/'readbacks'/target
 before=_source_snapshot(A,q['actor_commit'])
 pool=Reservations.open_existing(B/'resource-reservations.sqlite3')
 resources=[dict(path=str(p),access=a)for p,a in[(A,'read'),(C,'read'),(source,'read'),(S,'read'),(Path(runtime['executable']['path']).parent,'read'),(O,'write'),(CC,'write'),(I,'write'),(N,'write')]]
 lease=pool.reserve(q['job_id'],coalesce_resource_requests(resources),ttl_seconds=1800,demands=dict(slots=1,memory_bytes=6*1024**3,disk_bytes=256*1024**2))
 write(O/'reservations.json',lease);write(O/'owner.json',dict(pid=os.getpid(),start_ticks=Path('/proc/self/stat').read_text().rsplit(') ',1)[1].split()[19],boot_id=Path('/proc/sys/kernel/random/boot_id').read_text().strip(),unit=q['unit']))
 package=load(q['source_records']['physical']['path']);job=load(q['source_records']['job']['path']);process=load(q['source_records']['process']['path'])
 audit=audit_physical_model_data(package,frozen=False);record=package['capture_record']
 require(package['schema_version']==4 and package['source_boundary']['state_kind']=='diagnostic' and package['model_revision']==q['model_revision'],'recovery_physical_source_scope')
 require(record['configuration_sha256']==digest(job['configuration']) and package['configuration']==job['configuration'],'recovery_source_configuration_changed')
 require(record['reference_complete'] and len(record['references'])==4 and record['observed_probes']==434,'recovery_actual_reference_count')
 require(process['execution']=='timeout' and process['runtime_provenance']=='incomplete_loaded_files' and process['all_processes_closed'] is True,'recovery_original_timeout_not_preserved')
 write(O/'physical-audit.json',dict(audit=audit,capture_record=record,actual_parameters=package['parameters'],original_source=q['source_records'],original_execution=process,source_history_complete=False,source_runtime_provenance_valid=False,new_Train=False,Native_import_verified=False,scientific_verdict=None))
 del package,job;gc.collect()
 plan=dict(kind='timelearner_prepared_physical_conversion_plan',schema_version=1,source_data=q['source_records']['physical'],runtime_manifest=q['runtime_manifest'],sdk_source=str(S),python_source=str(A),controls=str(CC),inputs=str(I),output=str(N),job_id=target,conversion_spec=dict(schema_version=1,mode='identity',resistance_bounds=[]),reference_amplitudes=[])
 write(O/'conversion-plan.json',plan);prepare_conversion(O/'conversion-plan.json')
 spec=load(CC/'specification.json');spec['disk']['minimum_free_bytes']=32*1024**3
 (CC/'specification.json').write_text(json.dumps(spec,indent=2)+'\n','utf8');(CC/'.gitattributes').write_bytes(b'* -text\n')
 for args in [('init','-q'),('add','.'),('-c','user.name=TimeLearner','-c','user.email=timelearner@local','commit','-qm','Declare native import of actual Fast3 Classic Ns DATA4; preserve source timeout and incomplete history/capture')]:
  subprocess.run(['git','-C',str(CC),*args],capture_output=True,check=True)
 write(O/'prepared.json',dict(controls=str(CC),controls_commit=subprocess.check_output(['git','-C',str(CC),'rev-parse','HEAD'],text=True).strip(),specification=file_record(CC/'specification.json'),source_Train_repeated=False,scientific_verdict=None))
 require(all(file_record(Path(v['path']))==v for v in q['source_records'].values()) and _source_snapshot(A,q['actor_commit'])==before and source_closure(S)==closure,'recovery_preparation_changed_sources')
 pool.release(lease['token'],note='Preparation ended; production native conversion obtains its own full resource reservation.');lease=None
 run(CC)
 terminal=load(N/'terminal.json')
 require(terminal['physical_roundtrip_verified'] and inspect(N/'process/contained')['all_processes_closed'],'recovery_import_not_verified')
 require(all(file_record(Path(v['path']))==v for v in q['source_records'].values()) and _source_snapshot(A,q['actor_commit'])==before and source_closure(S)==closure,'recovery_import_changed_sources')
 write(O/'terminal.json',dict(execution='completed',validity='valid_native_import_only',native_terminal=file_record(N/'terminal.json'),original_execution='timeout',original_runtime_provenance='incomplete_loaded_files',original_full_history_audit_complete=False,source_model_revision=q['model_revision'],original_observed_probes=434,source_Train_repeated=False,source_training_certificate_created=False,new_frozen_evaluation_pending=True,scientific_verdict=None))
except BaseException as e:
 write(O/'failure.json',dict(reason=repr(e),traceback=traceback.format_exc(),no_automatic_Native_retry=True));raise
finally:
 if lease:pool.release(lease['token'],note='Preparation stopped before conversion; no automatic original Train retry.')

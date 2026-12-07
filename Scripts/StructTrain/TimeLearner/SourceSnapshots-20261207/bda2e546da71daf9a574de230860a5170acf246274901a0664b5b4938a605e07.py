from pathlib import Path
import os,sys,json,hashlib,subprocess,traceback,shutil,gc
sys.dont_write_bytecode=True
C=Path(__file__).resolve().parent;q=json.loads((C/'request.json').read_bytes());B,A=Path(q['base']),Path(q['actor']);O=B/'readbacks'/q['job_id'];assert not O.exists();O.mkdir()
log=(O/'reader.log').open('x',encoding='utf8',buffering=1);sys.stdout=sys.stderr=log;sys.path.insert(0,str(A))
from Scripts.StructTrain.TimeLearner.runtime import file_record,source_closure
from Scripts.StructTrain.TimeLearner.process_runner import verify_runtime
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
from Scripts.StructTrain.TimeLearner.contained_process import inspect
from Scripts.StructTrain.TimeLearner.generated_metadata import write_json_record
from Scripts.StructTrain.TimeLearner.owned_python_job import _source_snapshot
from Scripts.StructTrain.TimeLearner.physical_model_data_evidence import audit_physical_model_data
from Scripts.StructTrain.TimeLearner.model_identity import canonical_model_sha256 as digest
from Scripts.StructTrain.TimeLearner.prepared_physical_export import prepare_conversion
pool=lease=None

def load(p):return json.loads(Path(p).read_bytes())
def require(value,reason):
 if not value:raise ValueError(reason)
def write(p,v):return write_json_record(p,v,output_root=O)

try:
 require(file_record(C/'worker.py')['sha256']==q['worker_sha256'],'L8_audit_worker_changed')
 source=Path(q['source_output']);old=load(B/'requests'/q['source_job_id']/'request.json');runtime_path=Path(q['runtime_manifest']['path']);sdk=Path(old['sdk_source'])
 require(inspect(source/'train/process/contained')['all_processes_closed'],'L8_source_Native_still_live')
 require(file_record(runtime_path)==q['runtime_manifest']and file_record(Path(q['physical']['path']))==q['physical'],'L8_original_sources_changed')
 runtime=load(runtime_path);verify_runtime(runtime);closure=source_closure(sdk);require(closure==runtime['source_closure'],'L8_original_SDK_changed')
 require(shutil.disk_usage(B).free>=33*1024**3,'L8_audit_disk_admission')
 before=_source_snapshot(A,q['actor_commit']);target=q['conversion_job_id'];CC=B/'requests'/target;I=B/'readbacks'/(target+'-inputs');N=B/'readbacks'/target
 pool=Reservations.open_existing(B/'resource-reservations.sqlite3')
 lease=pool.reserve(q['job_id'],[dict(path=str(p),access=a)for p,a in[(A,'read'),(C,'read'),(source,'read'),(sdk,'read'),(Path(runtime['executable']['path']).parent,'read'),(O,'write'),(CC,'write'),(I,'write'),(N,'write')]],ttl_seconds=1800,demands=dict(slots=1,memory_bytes=6*1024**3,disk_bytes=256*1024**2))
 write(O/'reservation.json',lease);write(O/'owner.json',dict(pid=os.getpid(),start_ticks=Path('/proc/self/stat').read_text().rsplit(') ',1)[1].split()[19],boot_id=Path('/proc/sys/kernel/random/boot_id').read_text().strip(),unit=q['unit']))
 package=load(q['physical']['path']);audit=audit_physical_model_data(package);original_job=load(source/'train-job.json')
 audit['threshold_classes']=list(audit['threshold_classes'])
 require(package['schema_version']==4 and package['capture_record']['configuration_sha256']==digest(original_job['configuration']),'L8_physical_source_configuration_differs')
 record=package['capture_record'];require(record['reference_complete']and len(record['references'])==4,'L8_expected_four_original_captured_references')
 write(O/'physical-audit.json',dict(audit=audit,original_source_physical=q['physical'],capture_record=record,actual_parameters=package['parameters'],source_Native_process=load(source/'train/process/result.json'),source_Native_provenance='incomplete_loaded_files; retained as invalid source runtime evidence',new_Train=False,Native_import_verified=False,scientific_verdict=None))
 del package;gc.collect()
 plan=dict(kind='timelearner_prepared_physical_conversion_plan',schema_version=2,worker_root=str(B),source_data=q['physical'],runtime_manifest=q['runtime_manifest'],sdk_source=str(sdk),python_source=str(A),controls=str(CC),inputs=str(I),output=str(N),job_id=target,conversion_spec=dict(schema_version=1,mode='identity',resistance_bounds=[]),reference_amplitudes=[])
 write(O/'conversion-plan.json',plan);prepare_conversion(O/'conversion-plan.json')
 # This is a new not-yet-executed declaration. Keep the .12 floor explicit.
 specification=load(CC/'specification.json');specification['disk']['minimum_free_bytes']=32*1024**3
 (CC/'specification.json').write_text(json.dumps(specification,indent=2)+'\n','utf8')
 (CC/'.gitattributes').write_bytes(b'* -text\n')
 for args in [('init','-q'),('add','.'),('-c','user.name=TimeLearner','-c','user.email=timelearner@local','commit','-qm','Declare native import of actual R6 DATA4; preserve source OOM and missing capture')]:subprocess.run(['git','-C',str(CC),*args],capture_output=True,check=True)
 require(file_record(Path(q['physical']['path']))==q['physical']and _source_snapshot(A,q['actor_commit'])==before and source_closure(sdk)==closure,'L8_audit_sources_changed')
 write(O/'terminal.json',dict(execution='completed',validity='valid_physical_DATA4_consistency_only',source_status_unchanged=True,source_Native_runtime_provenance_valid=False,source_outcome=record['training_outcome'],source_reason=record['training_reason'],source_model_revision=audit['model_revision'],physical_audit=file_record(O/'physical-audit.json'),conversion_controls=str(CC),conversion_controls_commit=subprocess.check_output(['git','-C',str(CC),'rev-parse','HEAD'],text=True).strip(),conversion_specification=file_record(CC/'specification.json'),Native_import_verified=False,new_Train=False,scientific_verdict=None))
except BaseException as e:
 write(O/'failure.json',dict(reason=repr(e),traceback=traceback.format_exc(),no_automatic_Native_retry=True));raise
finally:
 if lease is not None:pool.release(lease['token'],note='L8 retained physical DATA4 audit and native-import preparation ended; no Native and no Train repeated')

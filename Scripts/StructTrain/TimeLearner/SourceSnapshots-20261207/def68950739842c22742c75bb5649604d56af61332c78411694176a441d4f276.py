from pathlib import Path
import datetime,hashlib,json,os,shutil,sys,traceback
sys.dont_write_bytecode=True
C=Path(__file__).resolve().parent;q=json.loads((C/'request.json').read_bytes());B=Path('/home/user/Nmsdk-experiments');O=B/'readbacks'/q['job_id'];A=Path(q['actor']);sys.path.insert(0,str(A))
from Scripts.StructTrain.TimeLearner.runtime import file_record,source_closure
from Scripts.StructTrain.TimeLearner.owned_python_job import _source_snapshot
from Scripts.StructTrain.TimeLearner.prepared_physical_export import prepare_conversion,run
from Scripts.StructTrain.TimeLearner.physical_model_data_evidence import audit_physical_model_data

def load(p):return json.loads(p.read_bytes())
def write(p,v):
 with p.open('x',encoding='utf8')as f:json.dump(v,f,indent=2,allow_nan=False);f.write('\n')
assert file_record(C/'worker.py')['sha256']==q['worker_sha256']and not O.exists();assert shutil.disk_usage(B).free>=32*1024**3+768*1024**2
O.mkdir();write(O/'owner.json',dict(pid=os.getpid(),start_ticks=Path('/proc/self/stat').read_text().rsplit(')',1)[1].split()[19],boot_id=Path('/proc/sys/kernel/random/boot_id').read_text().strip(),unit=q['unit']));before=_source_snapshot(A,q['actor_commit']);receipt=Path(q['receipt']);rr=file_record(receipt);assert rr['sha256']==q['receipt_sha256'];proof=load(receipt);runtime=Path(q['runtime']);assert file_record(runtime)['sha256']==q['runtime_sha256'];sdk=Path(q['sdk']);assert source_closure(sdk)==load(runtime)['source_closure'];rows=[]
try:
 for name in q['cases']:
  source=next(v for v in proof['cases']if v['source_job']==name);audit_record=source['full_primary_data_audit'];assert file_record(Path(audit_record['path']))==audit_record;prior=load(Path(audit_record['path']));assert prior['training_audit']['package_digest_verified']and prior['training_audit']['model_revision']==source['model_revision']and source['original_native_groups_reobserved_closed'];data=Path(source['physical_DATA_projection']['output']['path']);assert file_record(data)==source['physical_DATA_projection']['output'];assert audit_physical_model_data(load(data))['model_revision']==source['model_revision'];key=q['job_id']+'-'+name
  plan=dict(kind='timelearner_prepared_physical_conversion_plan',schema_version=1,source_data=file_record(data),runtime_manifest=file_record(runtime),sdk_source=str(sdk),python_source=str(A),controls=str(B/'requests'/key),inputs=str(B/'readbacks'/(key+'-inputs')),output=str(B/'readbacks'/key),job_id=key,conversion_spec=dict(schema_version=1,mode='identity',resistance_bounds=[]),reference_amplitudes=[])
  path=O/(name+'-plan.json');write(path,plan);prepare_conversion(path);run(Path(plan['controls']));terminal=load(Path(plan['output'])/'terminal.json');assert terminal['physical_roundtrip_verified']and not terminal['training_certificate_transferred']and file_record(data)==source['physical_DATA_projection']['output'];rows.append(dict(case=name,original_source=source,recognition_DATA=file_record(Path(plan['output'])/'native/model.json'),native_terminal=terminal));write(O/(name+'-result.json'),rows[-1]);assert shutil.disk_usage(B).free>=32*1024**3
 assert file_record(receipt)==rr and _source_snapshot(A,q['actor_commit'])==before;write(O/'result.json',dict(kind='timelearner_actual_old_quota_pair_native_identity_conversion',schema_version=1,cases=rows,original_execution_reclassified=False,classification_pending=True,training_certificate_transferred=False,scientific_verdict=None));write(O/'terminal.json',dict(execution='completed',cases=len(rows),UTC=datetime.datetime.now(datetime.timezone.utc).isoformat(),result=file_record(O/'result.json'),classification_pending=True,scientific_verdict=None))
except BaseException as e:write(O/'failure.json',dict(reason=str(e),traceback=traceback.format_exc(),original_data_retained=True,scientific_verdict=None));raise

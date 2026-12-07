from pathlib import Path
import hashlib,json,traceback
b=Path('C:/Projects/TimeLearnerWorker');root=b/'controls/classic-policy4-primary-audit-dj4/restored/science'
try:
 p=root/'train/native/job.json';raw=p.read_bytes();j=json.loads(raw);c=j['configuration'];m=c['model'];initial=root/'preflight/native/initial-state.json';i=json.loads(initial.read_bytes())if initial.is_file()else None
 print(json.dumps(dict(kind='timelearner_original_Classic_policy4_cold_source_readback',job=dict(path=str(p),size=len(raw),sha256=hashlib.sha256(raw).hexdigest()),signed_job_sha256=j['sha256'],configuration_schema=c['schema_version'],branch=m['branch'],normalization=m['normalization'],inputs=m['inputs'],duration=c['duration'],maximum_model_seconds=c['maximum_model_seconds'],maximum_model_ticks=j['maximum_model_ticks'],maximum_wall_seconds=c['maximum_wall_seconds'],search=c['search'],optional_modes=j['optional_modes'],source_initial=dict(path=str(initial),exists=initial.is_file(),sha256=hashlib.sha256(initial.read_bytes()).hexdigest(),size=initial.stat().st_size,training_started=i.get('training_started'),dynamics_checkpoint=i.get('dynamics_checkpoint'),identity_sha256=i['identity']['sha256'])if i else None,new_training_performed=False)))
except BaseException as e:print(json.dumps(dict(operation_error=str(e),traceback=traceback.format_exc())))

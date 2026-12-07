from pathlib import Path
import os,sys,json,hashlib,ast
T=Path(os.environ['TEMP']);sys.path.insert(0,str(T))
from tl_remote_api_20261130 import control_dispatch,remote
r=json.loads((T/'tl-final-ClassicNsFast-timeout-snapshot-20261205.json').read_bytes())
runtime=json.loads((T/'tl-final-ClassicNsFast-new-import-runtime-20261205.json').read_bytes())
job='Jump12-final-ClassicNs-Fast3-DATA4-audit-and-native-import-20261205-r2'
C=T/(job+'-controls');assert not C.exists();C.mkdir()
records={'physical':r['records']['train/native/train_physical_model_data.json'], 'job':r['records']['train-job.json'],'process':r['records']['train/process/result.json']}
probe='''from pathlib import Path
import json,sys,datetime
sys.path.insert(0,'/media/user/Data/TimeLearnerRefactor/operators/matched-physical-485c2ee51047-20261204')
from Scripts.StructTrain.TimeLearner.contained_process import inspect
from Scripts.StructTrain.TimeLearner.runtime import file_record
records=RECORDS
assert all(file_record(Path(v['path']))==v for v in records.values())
state=inspect(Path(SOURCE)/'train/process/contained');assert state['all_processes_closed']
print(json.dumps(dict(kind='timelearner_original_worker_closed_snapshot_observation',schema_version=1,UTC=datetime.datetime.now(datetime.timezone.utc).isoformat(),source_host='10.245.1.17',source_output=SOURCE,Native=state,source_records=records,original_runtime_provenance_valid=False)))
'''.replace('RECORDS',repr(records)).replace('SOURCE',repr(r['source']))
observed=remote('final-ClassicNsFast-closure-on-original-M40-20261205','17',probe)
raw=(json.dumps(observed,ensure_ascii=False,indent=2)+'\n').encode();(C/'source-closure-on-M40.json').write_bytes(raw)
worker=(T/'tl_final_ClassicNsFast_import_worker_20261205.py').read_bytes();ast.parse(worker,feature_version=(3,10));(C/'worker.py').write_bytes(worker)
q=dict(kind='timelearner_final_ClassicNsFast3_closed_snapshot_native_import',schema_version=1,
 job_id=job,unit='tl-'+job,base='/home/user/Nmsdk-experiments',
 actor='/home/user/Nmsdk-experiments/operators/matched-physical-485c2ee51047-20261204',actor_commit=runtime['actor_commit'],
 sdk_source='/home/user/Nmsdk-builds/Jump12-H1-native-SDK-20261203-r2/source',runtime_manifest=runtime['record'],
 source_output=r['source'],source_records=records,source_closure_sha256=hashlib.sha256(raw).hexdigest(),
 model_revision=r['physical_audit']['model_revision'],conversion_job_id='Jump12-final-ClassicNs-Fast3-DATA4-native-identity-import-20261205-r1',
 worker_sha256=hashlib.sha256(worker).hexdigest(),
 purpose='Audit exact20.8MB physical snapshot from closed M40 Classic/Ns/Fast3 timeout,434 observed probes, then production native identity conversion/import on frozen H1 Console. Original33000s timeout/incomplete_loaded_files/incomplete history remain negative; no Train/certificate/recognition claims. Preparation6GiB/256MiB lease ends before production8GiB Native reservation;32GiB disk floor.')
(C/'request.json').write_text(json.dumps(q,ensure_ascii=False,indent=2)+'\n','utf8')
v=control_dispatch('12',q['base'],job,C,memory=10*1024**3,wall=4800)
(T/(job+'-dispatch.json')).write_text(json.dumps(v,indent=2),'utf8')
print(json.dumps(v))

from pathlib import Path
import os,sys,json,hashlib,ast
T=Path(os.environ['TEMP']);sys.path.insert(0,str(T));from tl_remote_api_20261130 import control_dispatch
old='Jump12-final-ClassicNs-Fast3-DATA4-diagnostic24-primary-20261205-r1';job='Jump12-final-ClassicNs-Fast3-DATA4-diagnostic24-primary-receipt-20261205-r3';D=T/(job+'-controls');assert not D.exists();D.mkdir()
w=r'''from pathlib import Path
import json,sys,subprocess,hashlib,shutil,traceback
sys.dont_write_bytecode=True
C=Path(__file__).resolve().parent;q=json.loads((C/'request.json').read_bytes());B,A,D,AR=map(Path,[q[k]for k in('base','actor','data','archive')]);O=B/'readbacks'/q['job_id'];assert not O.exists();O.mkdir();sys.path.insert(0,str(A))
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
from Scripts.StructTrain.TimeLearner.generated_metadata import write_json_record
from Scripts.StructTrain.TimeLearner.external_archive import resolve,store,store_data2,DEFAULT_ROOT
from Scripts.StructTrain.TimeLearner.runtime import file_record
from Scripts.StructTrain.TimeLearner.owned_python_job import _source_snapshot
def req(v,r):
 if not v:raise ValueError(r)
def write(n,v):return write_json_record(O/n,v,output_root=O)
p=d=l=dl=None
try:
 req(file_record(C/'worker.py')['sha256']==q['worker_sha256'],'recovery_worker_changed');S=B/'readbacks'/q['original_producer'];state=subprocess.check_output(['systemctl','--user','show','tl-'+q['original_producer']+'.service','-p','MainPID'],text=True);req(state.strip()=='MainPID=0','recovery_original_producer_live')
 failure=json.loads((S/'failure.json').read_bytes());req(failure['reason'].startswith("RuntimeError('file changed during provenance capture: ")and q['named_catalogue']in failure['reason'],'recovery_unexpected_original_refusal')
 p=Reservations.open_existing(B/'resource-reservations.sqlite3');d=Reservations.open_existing(q['data_registry']);l=p.reserve(q['job_id'],[dict(path=str(v),access=a)for v,a in [(C,'read'),(A,'read'),(S,'read'),(AR,'read'),(O,'write')]],ttl_seconds=1200,demands=dict(slots=1,memory_bytes=512*1024**2,disk_bytes=8*1024**2));dl=d.reserve(q['job_id'],[dict(path=str(D/'archive'),access='write')],ttl_seconds=1200,demands=dict(disk_bytes=8*1024**2));req(shutil.disk_usage(B).free>=32*1024**3,'recovery_jump_disk_floor');before=_source_snapshot(A,q['actor_commit'])
 source=S/'catalogue.json';raw=source.read_bytes();cat=json.loads(raw);named=AR/q['named_catalogue'];expected=dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest());checks=[]
 for _ in range(2):
  b=named.read_bytes();req(len(b)==expected['bytes']and hashlib.sha256(b).hexdigest()==expected['sha256'],'recovery_named_bytes_changed');checks.append(expected)
 for ref in cat['objects'].values():resolve(ref,AR,data_root=D)
 ref=dict(kind='nmsdk_structtrain_external_object',schema_version=1,archive_root=DEFAULT_ROOT,object='objects/sha256/'+expected['sha256'][:2]+'/'+expected['sha256'],sha256=expected['sha256'],bytes=expected['bytes']);resolve(ref,AR)
 req(cat['members']>0 and cat['expanded_bytes']<=2*1024**3 and cat['original_Train_execution']=='timeout'and cat['original_Train_runtime_provenance']=='incomplete_loaded_files','recovery_source_scope')
 req(_source_snapshot(A,q['actor_commit'])==before,'recovery_actor_changed')
 receipt=dict(execution='completed',validity='existing_primary_catalogue_and_objects_rehashed_after_fresh_CIFS_metadata_refusal',catalogue=ref,named_catalogue=dict(path=str(named),size=expected['bytes'],sha256=expected['sha256']),members=cat['members'],expanded_bytes=cat['expanded_bytes'],compressed_bytes=cat['objects']['primary.tar.xz']['bytes'],original_failure=file_record(S/'failure.json'),original_failure_value=failure,previous_recovery_failure=json.loads((B/'readbacks/Jump12-final-ClassicNs-Fast3-DATA4-diagnostic24-primary-receipt-20261205-r2/failure.json').read_bytes()),original_producer_request=file_record(B/'requests'/q['original_producer']/'request.json'),original_producer_worker=file_record(B/'requests'/q['original_producer']/'worker.py'),two_named_complete_reads=checks,archive_objects_rehashed=True,original_failed_producer_unchanged=True,source_files_changed=False,primary_repacked=False,new_Native_calls=0,new_Train=False,scientific_verdict=None)
 write('receipt.json',receipt);rr=store_data2(O/'receipt.json',D);resolve(rr,data_root=D);write('terminal.json',dict(**receipt,recovery_receipt=rr))
except BaseException as e:
 write('failure.json',dict(reason=repr(e),traceback=traceback.format_exc(),no_automatic_retry=True));raise
finally:
 if dl:d.release(dl['token'],note='Existing catalogue receipt recovery only; no repack or model calls.')
 if l:p.release(l['token'],note='Original fresh-CIFS refusal preserved.')
'''
ast.parse(w,feature_version=(3,10));(D/'worker.py').write_text(w,'utf8')
q=dict(job_id=job,unit='tl-'+job,base='/home/user/Nmsdk-experiments',actor='/home/user/Nmsdk-experiments/operators/matched-physical-485c2ee51047-20261204',actor_commit='485c2ee51047cc7fc4931d96ce7c1eb20835f9a1',data='/mnt/disk2tb/Nmsdk-StructTrainExpData',archive='/mnt/disk4tb/Nmsdk-StructTrainExpArchive',data_registry='/home/user/Nmsdk-experiments/closed-cadence-data2-volume-20261201.sqlite3',original_producer=old,named_catalogue='experiments/2026-12-05/'+old+'.json',worker_sha256=hashlib.sha256((D/'worker.py').read_bytes()).hexdigest())
(D/'request.json').write_text(json.dumps(q,indent=2)+'\n','utf8');v=control_dispatch('12',q['base'],job,D,memory=512*1024**2,wall=600);(T/'tl-last-Classic-primary-recovery-r3-launch-20261205.json').write_text(json.dumps(v,indent=2),'utf8');print(json.dumps(v))

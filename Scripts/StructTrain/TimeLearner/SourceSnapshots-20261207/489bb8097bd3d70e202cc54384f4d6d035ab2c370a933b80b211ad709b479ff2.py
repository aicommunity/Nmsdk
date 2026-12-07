from tl_remote_api_20261130 import *
import concurrent.futures
worker=r'''from pathlib import Path
import datetime,json,os,shutil,sys,time,traceback
sys.dont_write_bytecode=True
C=Path(__file__).resolve().parent;q=json.loads((C/'request.json').read_bytes());B=Path(q['base']);O=B/'readbacks'/q['job_id'];S=B/'readbacks'/q['source_job'];A=Path(q['actor']);sys.path.insert(0,str(A))
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
from Scripts.StructTrain.TimeLearner.owned_python_job import _source_snapshot
from Scripts.StructTrain.TimeLearner.native_pipeline_worker import audit_execution
from Scripts.StructTrain.TimeLearner.runtime import file_record
from Scripts.StructTrain.TimeLearner.contained_process import inspect

def load(p):return json.loads(p.read_bytes())
def write(p,v):
 with p.open('x',encoding='utf8')as f:json.dump(v,f,indent=2,allow_nan=False);f.write('\n')
assert file_record(C/'worker.py')['sha256']==q['worker_sha256']and not O.exists();before=_source_snapshot(A,q['actor_commit']);assert load(S/'terminal.json')['execution']=='completed';groups=[S/'preflight/process/contained',S/'factor-preflight/process/contained',S/'train/process/contained',B/'readbacks'/(q['source_job']+'-controller')/'process/contained'];closures=[inspect(p)for p in groups];assert all(x['all_processes_closed']for x in closures);pool=Reservations.open_existing(B/'resource-reservations.sqlite3');lease=pool.reserve(q['job_id'],[dict(path=str(p),access=a)for p,a in[(A,'read'),(C,'read'),(S,'read'),(O,'write')]],ttl_seconds=3600,demands=dict(slots=1,memory_bytes=6*1024**3,disk_bytes=256*1024**2));O.mkdir();write(O/'owner.json',dict(pid=os.getpid(),start_ticks=Path('/proc/self/stat').read_text().rsplit(')',1)[1].split()[19],boot_id=Path('/proc/sys/kernel/random/boot_id').read_text().strip(),unit=q['unit']))
try:
 N=S/'train/native';original=file_record(N/'execution.json');execution=load(N/'execution.json');job=load(N/'job.json');audit=audit_execution('train',N,job);assert audit['training_audit']['package_digest_verified']and audit['training_outcome']=='budget_exhausted'and audit['completed_boundary']is False and file_record(N/'execution.json')==original and _source_snapshot(A,q['actor_commit'])==before;write(O/'full-primary-audit.json',audit);write(O/'owned-closures.json',closures);write(O/'terminal.json',dict(execution='completed',source_job=q['source_job'],source_execution=original,training_outcome=audit['training_outcome'],completed_boundary=False,full_primary_audit=file_record(O/'full-primary-audit.json'),C_history_and_search_evidence= audit['training_audit'].get('capacitance_history'),original_training_outcome_preserved=True,source_native_groups_observed_closed=True,new_native_model_calls=0,recognition_pending=True,scientific_verdict=None,UTC=datetime.datetime.now(datetime.timezone.utc).isoformat()))
except BaseException as e:write(O/'failure.json',dict(reason=str(e),traceback=traceback.format_exc(),source_untouched=True,new_native_model_calls=0,no_Native_retry=True));raise
finally:pool.release(lease['token'],note='Closed full C-On primary audit; no model calculation or certificate promotion.')
'''
for ip,b,src in [('17','/media/user/Data/TimeLearnerRefactor','branch-nsgen-con-m40-20261130-r2'),('12','/home/user/Nmsdk-experiments','classic-nsgen-con-jump12-20261130-r2')]:
 j='COn-full-primary-audit-'+ip+'-20261130';D=T/(j+'-controls');assert not D.exists();D.mkdir();ast.parse(worker,feature_version=(3,10));(D/'worker.py').write_text(worker,'utf8');q=dict(kind='timelearner_COn_full_primary_audit',schema_version=1,job_id=j,unit='timelearner-'+j,base=b,actor=b+'/operators/count-C-factor-87cb3f4e-20261130',actor_commit='87cb3f4e1d7f8286aa27229840fc3d11bac8b8c2',source_job=src,worker_sha256=hashlib.sha256((D/'worker.py').read_bytes()).hexdigest());(D/'request.json').write_text(json.dumps(q,indent=2)+'\n','utf8');print(ip,control_dispatch(ip,b,j,D,memory=7*1024**3,wall=7200))

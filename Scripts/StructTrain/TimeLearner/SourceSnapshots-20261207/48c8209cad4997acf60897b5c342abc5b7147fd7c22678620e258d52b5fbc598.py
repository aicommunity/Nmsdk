from tl_remote_api_20261130 import *
j='M40-BranchRsPSI25-complete-Train-replay4-20261130';D=T/(j+'-controls');D.mkdir();w=r'''from pathlib import Path
import json,sys,os,time,threading,hashlib,shutil,gc,traceback,datetime
sys.dont_write_bytecode=True;os.environ['NMSDK_STRUCTTRAIN_ARCHIVE_ROOT']='/mnt/disk4tb/Nmsdk-StructTrainExpArchive'
C=Path(__file__).resolve().parent;q=json.loads((C/'request.json').read_bytes());B=Path('/home/user/Nmsdk-experiments');O=B/'readbacks'/q['job_id'];A=Path(q['actor']);sys.path.insert(0,str(A))
from Scripts.StructTrain.TimeLearner.runtime import file_record
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
from Scripts.StructTrain.TimeLearner.owned_python_job import _source_snapshot,_allocated_output_bytes
from Scripts.StructTrain.TimeLearner.portable_primary import restore_native_bundle,RETAIN_ALIASES
from Scripts.StructTrain.TimeLearner.external_archive import resolve
from Scripts.StructTrain.TimeLearner.native_pipeline_worker import audit_execution

def load(p):return json.loads(p.read_bytes())
def write(p,v):
 with p.open('x',encoding='utf8')as f:json.dump(v,f,indent=2,allow_nan=False);f.write('\n')
assert file_record(C/'worker.py')['sha256']==q['worker_sha256']and not O.exists();arc=Path(os.environ['NMSDK_STRUCTTRAIN_ARCHIVE_ROOT']);assert hashlib.sha256((arc/'archive.root.json').read_bytes()).hexdigest()=='86826b6ef14dd302a29daa7ec93a5075df0e2962f4397d550d19f52d9d615189';P=arc/q['catalogue'];assert file_record(P)['sha256']==q['catalogue_sha256'];cat=load(P);assert cat['members']==7610 and cat['expanded_bytes']==664208807 and cat['original_Train_outcome']=='budget_exhausted';assert shutil.disk_usage(B).free>=36*1024**3
pool=Reservations.open_existing(B/'resource-reservations.sqlite3');lease=pool.reserve(q['job_id'],[dict(path=str(p),access=a)for p,a in[(A,'read'),(C,'read'),(arc,'read'),(O,'write')]],ttl_seconds=600,demands=dict(slots=1,memory_bytes=10*1024**3,disk_bytes=4*1024**3));O.mkdir();write(O/'owner.json',dict(pid=os.getpid(),start_ticks=Path('/proc/self/stat').read_text().rsplit(')',1)[1].split()[19],boot_id=Path('/proc/sys/kernel/random/boot_id').read_text().strip(),unit=q['unit']));stop=threading.Event();errors=[];before=_source_snapshot(A,q['actor_commit'])
def watch():
 while not stop.wait(10):
  try:assert shutil.disk_usage(B).free>=32*1024**3 and _allocated_output_bytes(O)<=4*1024**3 and not(C/'cancel.request').exists();pool.heartbeat(lease['token'],ttl_seconds=600)
  except BaseException as e:errors.append(str(e));import _thread;_thread.interrupt_main();return
thread=threading.Thread(target=watch,daemon=True);thread.start()
try:
 (O/'packet').mkdir();shutil.copyfile(resolve(cat['bundle'],arc),O/'packet/bundle.json');write(O/'packet/primary.tar.xz.archive.json',cat['primary']);restored=restore_native_bundle(O/'packet/bundle.json',O/'restored',compatibility=RETAIN_ALIASES);assert restored['archive_members_verified']==7610;write(O/'restoration.json',restored);N=O/'restored/primary/native';job=load(N/'job.json');files=[N/n for n in ['job.json','execution.json','train_stopped_summary.json','train_stopped_state.json']];bound={p.name:file_record(p)for p in files};result=audit_execution('train',N,job);assert result['training_outcome']=='budget_exhausted'and result['completed_boundary']is False;write(O/'production-audit.json',result);del result;gc.collect();assert not errors and bound=={p.name:file_record(p)for p in files}and _source_snapshot(A,q['actor_commit'])==before;s=load(N/'train_stopped_summary.json');write(O/'terminal.json',dict(execution='completed',restored_archive_members=7610,full_primary_data_audit_passed=True,source_model_revision=s['actual_model_revision'],source_model_epoch=s['model_epoch'],training_outcome=s['outcome'],reason=s['reason'],source_files=bound,source_unchanged=True,original_process_kernel_not_reobserved_on_replay=True,new_native_model_calls=0,UTC=datetime.datetime.now(datetime.timezone.utc).isoformat(),scientific_verdict=None))
except BaseException as e:write(O/'failure.json',dict(reason=str(e),traceback=traceback.format_exc(),source_archive_retained=True,new_native_model_calls=0));raise
finally:stop.set();thread.join(15);pool.release(lease['token'],note='Closed independent full Branch Rs PSI25 archive restore/primary reader; no model recalculation.')
''';ast.parse(w,feature_version=(3,10));(D/'worker.py').write_text(w,'utf8');P=Path('X:/Nmsdk-StructTrainExpArchive/experiments/2026-11-30/M40-BranchRs-PSI25-complete-Train-primary-20261130.json');q=dict(kind='timelearner_independent_full_archived_training_replay',schema_version=1,job_id=j,unit='timelearner-'+j,worker_sha256=hashlib.sha256((D/'worker.py').read_bytes()).hexdigest(),actor='/home/user/Nmsdk-experiments/operators/generated-catalogue-capture-20261130',actor_commit='7776d4a8a2e58e99725c81d5bd14d1cb97775cd3',catalogue='experiments/2026-11-30/'+P.name,catalogue_sha256=hashlib.sha256(P.read_bytes()).hexdigest(),new_native_model_calls=0);(D/'request.json').write_text(json.dumps(q,indent=2)+'\n','utf8');print(control_dispatch('4','/home/user/Nmsdk-experiments',j,D,memory=10*1024**3,wall=11000))

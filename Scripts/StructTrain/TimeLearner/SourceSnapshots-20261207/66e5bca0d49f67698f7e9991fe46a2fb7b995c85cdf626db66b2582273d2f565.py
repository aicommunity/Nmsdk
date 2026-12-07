from tl_remote_api_20261130 import *
j='Jump12-ClassicNs-baseline-geometry2-pair-full-audit-20261130';D=T/(j+'-controls');D.mkdir()
w=r'''from pathlib import Path
import datetime,gc,hashlib,json,os,shutil,sys,threading,time,traceback
sys.dont_write_bytecode=True
C=Path(__file__).resolve().parent;q=json.loads((C/'request.json').read_bytes());B=Path('/home/user/Nmsdk-experiments');O=B/'readbacks'/q['job_id'];A=Path(q['actor']);sys.path.insert(0,str(A))
from Scripts.StructTrain.TimeLearner.runtime import file_record
from Scripts.StructTrain.TimeLearner.owned_python_job import _source_snapshot,_allocated_output_bytes
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
from Scripts.StructTrain.TimeLearner.native_pipeline_worker import audit_execution
from Scripts.StructTrain.TimeLearner.physical_data_projection import project_file
from Scripts.StructTrain.TimeLearner.portable_primary import create_native_bundle
from Scripts.StructTrain.TimeLearner.external_archive import store,resolve
from Scripts.StructTrain.TimeLearner.contained_process import inspect

def load(p):return json.loads(p.read_bytes())
def encoded(v):return(json.dumps(v,indent=2,allow_nan=False)+'\n').encode('utf8')
def write(p,v):
 with p.open('xb')as f:f.write(encoded(v));f.flush();os.fsync(f.fileno())
def settled_record(p,raw):
 previous=None
 for i in range(6):
  try:
   r=file_record(p);assert r['size']==len(raw)and r['sha256']==hashlib.sha256(raw).hexdigest()
   if r==previous:return r
   previous=r
  except (OSError,RuntimeError,ValueError):previous=None
  time.sleep(2)
 raise RuntimeError('owned_catalogue_did_not_settle')
assert file_record(C/'worker.py')['sha256']==q['worker_sha256']and not O.exists();assert shutil.disk_usage(B).free>=32*1024**3+1024**3
closures={}
for name in q['source_jobs']:
 paths=[B/'readbacks'/(name+'-controller')/'process/contained']+[B/'readbacks'/name/v/'process/contained'for v in ['preflight','factor-preflight','train']];closures[name]={str(p):inspect(p)for p in paths};assert all(v['all_processes_closed']for v in closures[name].values())
pool=Reservations.open_existing(B/'resource-reservations.sqlite3');lease=pool.reserve(q['job_id'],[dict(path=str(p),access=a)for p,a in [(A,'read'),(C,'read'),(B/'readbacks'/q['source_jobs'][0],'read'),(B/'readbacks'/q['source_jobs'][1],'read'),(O,'write')]],ttl_seconds=600,demands=dict(slots=1,memory_bytes=12*1024**3,disk_bytes=1024**3));O.mkdir();write(O/'owner.json',dict(pid=os.getpid(),start_ticks=Path('/proc/self/stat').read_text().rsplit(')',1)[1].split()[19],boot_id=Path('/proc/sys/kernel/random/boot_id').read_text().strip(),unit=q['unit']));before=_source_snapshot(A,q['actor_commit']);write(O/'original-native-group-closures.json',closures);stop=threading.Event();errors=[];begun=time.monotonic()
def guard():assert not errors and time.monotonic()-begun<14000 and not(C/'cancel.request').exists()and shutil.disk_usage(B).free>=32*1024**3 and _allocated_output_bytes(O)<=1024**3;pool.heartbeat(lease['token'],ttl_seconds=600)
def watch():
 while not stop.wait(10):
  try:guard()
  except BaseException as e:errors.append(str(e));import _thread;_thread.interrupt_main();return
thread=threading.Thread(target=watch,daemon=True);thread.start()
try:
 rows=[];files={'producer/worker.py':C/'worker.py','producer/request.json':C/'request.json','original-native-group-closures.json':O/'original-native-group-closures.json'}
 for name in q['source_jobs']:
  N=B/'readbacks'/name/'train/native';execution=load(N/'execution.json');job=load(N/'job.json');assert execution['job_sha256']==job['sha256']and execution['completed_boundary']is False;assert job['configuration']['model']['normalization']=='N0'and job['configuration']['model']['branch']is False;record=file_record(N/'execution.json');audit=audit_execution('train',N,job);assert audit['training_audit']['package_digest_verified']and audit['training_audit']['model_revision']==execution['model_revision'];write(O/(name+'-full-audit.json'),audit);package=N/execution['package_path'];sr=file_record(package);projection=project_file(package,O/(name+'-solo-DATA.json'),expected_bytes=sr['size'],expected_sha256=sr['sha256'],maximum_source_bytes=4*1024**3,maximum_output_bytes=128*1024**2);assert projection['model_revision']==execution['model_revision']and file_record(N/'execution.json')==record;row=dict(source_job=name,source_execution=record,source_package=sr,source_native_job=file_record(N/'job.json'),source_summary=file_record(N/'train_stopped_summary.json'),source_runtime=file_record(B/'requests'/name/'runtime.json'),full_primary_data_audit=file_record(O/(name+'-full-audit.json')),physical_DATA_projection=projection,training_outcome=audit['training_outcome'],completed_boundary=audit['completed_boundary'],model_revision=execution['model_revision'],native_execution_verified_by_this_data_reader=audit['native_execution_verified'],original_native_groups_reobserved_closed=True,actual_model_Test_pending=True,new_native_model_calls=0,scientific_verdict=None);write(O/(name+'-result.json'),row);rows.append(row)
  for fn in ['-full-audit.json','-solo-DATA.json','-result.json']:files['audit-and-DATA/'+name+fn]=O/(name+fn)
  for fn in ['execution.json','job.json','train_stopped_summary.json']:files['native-source/'+name+'/'+fn]=N/fn
  del audit,job,execution;gc.collect();guard()
 assert not errors and _source_snapshot(A,q['actor_commit'])==before;write(O/'result.json',dict(cases=rows,new_native_model_calls=0,source_Train_unchanged=True,full_original_Train_archival_pending=True,actual_model_Test_pending=True,scientific_verdict=None));files['result.json']=O/'result.json';bundle=create_native_bundle(files,O/'bundle',dictionary_bytes=8*1024**2,deduplicate_content=True);arc=Path('/mnt/disk4tb/Nmsdk-StructTrainExpArchive');assert hashlib.sha256((arc/'archive.root.json').read_bytes()).hexdigest()=='86826b6ef14dd302a29daa7ec93a5075df0e2962f4397d550d19f52d9d615189';primary=store(O/'bundle/primary.tar.xz',arc);reference=store(O/'bundle/bundle.json',arc);receipt=dict(kind='timelearner_Jump12_actual_Classic_Ns_baseline_geometry2_audited_DATA',schema_version=1,bundle=reference,primary=primary,members=len(files),expanded_bytes=bundle['expanded_bytes'],cases=rows,full_original_Train_primary_not_in_this_bundle=True,full_original_Train_retained=True,actual_model_Test_pending=True,new_native_model_calls=0,scientific_verdict=None);friendly=arc/'experiments/2026-11-30/Jump12-ClassicNs-baseline-geometry2-pair-audited-DATA-20261130.json';write(friendly,receipt);fr=settled_record(friendly,encoded(receipt));write(O/'terminal.json',dict(execution='completed',cases=2,result=file_record(O/'result.json'),receipt=receipt,catalogue=fr,UTC=datetime.datetime.now(datetime.timezone.utc).isoformat(),new_native_model_calls=0))
except BaseException as e:write(O/'failure.json',dict(reason=str(e),traceback=traceback.format_exc(),sources_retained=True,no_native_retry=True,new_native_model_calls=0));raise
finally:stop.set();thread.join(15);pool.release(lease['token'],note='Closed full independent baseline/geometry2 native primary data audit; original Train unchanged.')
'''
ast.parse(w,feature_version=(3,10));(D/'worker.py').write_text(w,'utf8');q=dict(kind='timelearner_same_runtime_Classic_Ns_pair_data_audit',schema_version=1,job_id=j,unit='timelearner-'+j,actor='/home/user/Nmsdk-experiments/operators/fleet-workspace-466-20261130',actor_commit='466cd421783e11753b544e2fd92c1b24d5e7fc86',worker_sha256=hashlib.sha256((D/'worker.py').read_bytes()).hexdigest(),source_jobs=['stockgen-ns-classic-baseline-jump12-20261130','stockgen-ns-classic-geometry2-jump12-20261130'],new_native_model_calls=0,minimum_free_bytes=32*1024**3);(D/'request.json').write_text(json.dumps(q,indent=2)+'\n','utf8');print(control_dispatch('12','/home/user/Nmsdk-experiments',j,D,memory=12*1024**3,wall=15000))

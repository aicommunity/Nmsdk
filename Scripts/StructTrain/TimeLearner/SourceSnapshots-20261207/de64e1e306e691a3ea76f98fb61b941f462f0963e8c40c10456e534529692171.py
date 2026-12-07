from tl_remote_api_20261130 import *
j='M40-three-GenNs-search-policies-independent-replay4-20261130';D=T/(j+'-controls');D.mkdir()
w=r'''from pathlib import Path,PurePosixPath
import datetime,gc,hashlib,json,os,shutil,sys,threading,time,traceback
sys.dont_write_bytecode=True
C=Path(__file__).resolve().parent;q=json.loads((C/'request.json').read_bytes());B=Path('/home/user/Nmsdk-experiments');O=B/'readbacks'/q['job_id'];A=Path(q['actor']);sys.path.insert(0,str(A));arc=Path('/mnt/disk4tb/Nmsdk-StructTrainExpArchive');os.environ['NMSDK_STRUCTTRAIN_ARCHIVE_ROOT']=str(arc)
from Scripts.StructTrain.TimeLearner.runtime import file_record
from Scripts.StructTrain.TimeLearner.owned_python_job import _source_snapshot,_allocated_output_bytes
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
from Scripts.StructTrain.TimeLearner.native_pipeline_worker import audit_execution
from Scripts.StructTrain.TimeLearner.portable_primary import restore_native_bundle,RETAIN_ALIASES,create_native_bundle
from Scripts.StructTrain.TimeLearner.external_archive import store,resolve

def load(p):return json.loads(p.read_bytes())
def encoded(v):return(json.dumps(v,indent=2,allow_nan=False)+'\n').encode('utf8')
def write(p,v):
 with p.open('xb')as f:f.write(encoded(v));f.flush();os.fsync(f.fileno())
assert file_record(C/'worker.py')['sha256']==q['worker_sha256']and not O.exists()and shutil.disk_usage(B).free>=24*1024**3;assert hashlib.sha256((arc/'archive.root.json').read_bytes()).hexdigest()=='86826b6ef14dd302a29daa7ec93a5075df0e2962f4397d550d19f52d9d615189';catalogue=arc/q['catalogue_relative'];cr=file_record(catalogue);assert cr['sha256']==q['catalogue_sha256'];cat=load(catalogue);assert cat['members']==4231 and cat['expanded_bytes']==2609564466 and cat['glog_alias_compatibility']==RETAIN_ALIASES;previous=B/'readbacks/M40-BranchRsPSI25-complete-Train-replay4-20261130';assert load(previous/'terminal.json')['execution']=='completed';dependency=previous/'restored';dep_runtime=load(dependency/'runtime-manifest.json');pool=Reservations.open_existing(B/'resource-reservations.sqlite3');lease=pool.reserve(q['job_id'],[dict(path=str(p),access=a)for p,a in [(A,'read'),(C,'read'),(arc,'read'),(dependency,'read'),(O,'write')]],ttl_seconds=600,demands=dict(slots=1,memory_bytes=6*1024**3,disk_bytes=6*1024**3));O.mkdir();write(O/'owner.json',dict(pid=os.getpid(),start_ticks=Path('/proc/self/stat').read_text().rsplit(')',1)[1].split()[19],boot_id=Path('/proc/sys/kernel/random/boot_id').read_text().strip(),unit=q['unit']));before=_source_snapshot(A,q['actor_commit']);stop=threading.Event();errors=[];begun=time.monotonic()

def guard():assert not errors and time.monotonic()-begun<18000 and not(C/'cancel.request').exists()and shutil.disk_usage(B).free>=16*1024**3 and _allocated_output_bytes(O)<=6*1024**3;pool.heartbeat(lease['token'],ttl_seconds=600)
def watch():
 while not stop.wait(10):
  try:guard()
  except BaseException as e:errors.append(str(e));import _thread;_thread.interrupt_main();return
thread=threading.Thread(target=watch,daemon=True);thread.start()
try:
 (O/'packet').mkdir();shutil.copyfile(resolve(cat['bundle'],arc),O/'packet/bundle.json');write(O/'packet/primary.tar.xz.archive.json',cat['primary']);restoration=restore_native_bundle(O/'packet/bundle.json',O/'restored',compatibility=RETAIN_ALIASES);assert restoration['archive_members_verified']==4231;write(O/'restoration.json',restoration);rows=[]
 for i,name in enumerate(q['source_jobs']):
  R=O/'restored'/('source-'+str(3*i));controls=O/'restored'/('source-'+str(3*i+2));runtime=load(controls/'runtime.json');assert runtime['runtime_fingerprint']==dep_runtime['runtime_fingerprint']and runtime['source_closure']==dep_runtime['source_closure']and runtime['executable']['sha256']==dep_runtime['executable']['sha256'];N=R/'train/native';loaded=load(R/'train/process/loaded-files.json');loaded_records=[]
  for record in loaded:
   p=dependency/'actual-loaded-files'/record['sha256']/PurePosixPath(record['path']).name;r=file_record(p);assert r['sha256']==record['sha256']and r['size']==record['size'];loaded_records.append(dict(original=record,retained_dependency_bytes=r))
  er=file_record(N/'execution.json');execution=load(N/'execution.json');job=load(N/'job.json');audit=audit_execution('train',N,job);assert audit['training_audit']['package_digest_verified']and audit['training_audit']['model_revision']==execution['model_revision']and audit['completed_boundary']is False and file_record(N/'execution.json')==er;write(O/(name+'-full-audit.json'),audit);row=dict(source_job=name,source_model_revision=execution['model_revision'],training_outcome=audit['training_outcome'],full_primary_data_audit=file_record(O/(name+'-full-audit.json')),source_execution=er,shared_runtime_fingerprint=runtime['runtime_fingerprint'],shared_source_closure_equal=True,all_actual_loaded_file_bytes_retained=True,loaded_files=loaded_records,original_kernel_not_reobserved_on_replay=True,native_execution_verified_by_data_reader=audit['native_execution_verified'],cold_training_reproduced=False,new_native_model_calls=0,scientific_verdict=None);rows.append(row);del audit,job,execution;gc.collect();guard()
 assert not errors and _source_snapshot(A,q['actor_commit'])==before and file_record(catalogue)==cr;write(O/'result.json',dict(cases=rows,restored_members=4231,full_data_audits=3,shared_SDK_and_all_actual_loaded_bytes_verified=True,source_archive_unchanged=True,new_native_model_calls=0,scientific_verdict=None));files={'producer/worker.py':C/'worker.py','producer/request.json':C/'request.json','source-catalogue.json':catalogue,'restoration.json':O/'restoration.json','result.json':O/'result.json'}
 for row in rows:files[row['source_job']+'-full-audit.json']=O/(row['source_job']+'-full-audit.json')
 bundle=create_native_bundle(files,O/'bundle',dictionary_bytes=8*1024**2,deduplicate_content=True);primary=store(O/'bundle/primary.tar.xz',arc);reference=store(O/'bundle/bundle.json',arc);receipt=dict(kind='timelearner_three_Gen_Ns_search_policy_original_Train_independent_replay',schema_version=1,bundle=reference,primary=primary,members=len(files),expanded_bytes=bundle['expanded_bytes'],source_catalogue=cr,full_primary_data_audits=3,shared_runtime_and_all_actual_loaded_bytes_verified=True,original_native_execution_not_reattested=True,new_native_model_calls=0,scientific_verdict=None);friendly=arc/'experiments/2026-11-30/M40-three-GenNs-search-policies-independent-replay4-20261130.json';raw=encoded(receipt);write(friendly,receipt);prior=None;fr=None
 for k in range(6):
  try:
   now=file_record(friendly);assert now['size']==len(raw)and now['sha256']==hashlib.sha256(raw).hexdigest()
   if prior==now:fr=now;break
   prior=now
  except(OSError,ValueError,RuntimeError):prior=None
  time.sleep(2)
 assert fr is not None;write(O/'terminal.json',dict(execution='completed',receipt=receipt,catalogue=fr,result=file_record(O/'result.json'),new_native_model_calls=0,UTC=datetime.datetime.now(datetime.timezone.utc).isoformat()))
except BaseException as e:write(O/'failure.json',dict(reason=str(e),traceback=traceback.format_exc(),no_native_retry=True,source_archives_retained=True,new_native_model_calls=0));raise
finally:stop.set();thread.join(15);pool.release(lease['token'],note='Independent replay of original search policies closed; no Native calls.')
'''
ast.parse(w,feature_version=(3,10));(D/'worker.py').write_text(w,'utf8');q=dict(kind='timelearner_three_search_policy_original_Train_and_SDK_independent_replay',schema_version=1,job_id=j,unit='timelearner-'+j,actor='/home/user/Nmsdk-experiments/operators/generated-catalogue-capture-20261130',actor_commit='7776d4a8a2e58e99725c81d5bd14d1cb97775cd3',catalogue_relative='experiments/2026-11-30/M40-three-GenNs-search-policies-original-Train-primary-20261130.json',catalogue_sha256='5132b5f33d156dd0b07776ee7345ef1e0d7576ab1fc35e8c9c9263a53c4b8474',source_jobs=['stockgen-ns-branch-geometry2-m40-20261130','stockgen-ns-classic-roundrobin1-m40-20261130','stockgen-ns-classic-geometry2-m40-20261130'],worker_sha256=hashlib.sha256((D/'worker.py').read_bytes()).hexdigest(),new_native_model_calls=0);(D/'request.json').write_text(json.dumps(q,indent=2)+'\n','utf8');print(control_dispatch('4','/home/user/Nmsdk-experiments',j,D,memory=6*1024**3,wall=19000))

from pathlib import Path,PurePosixPath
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
def write(p,v):
 with p.open('x',encoding='utf8')as f:json.dump(v,f,indent=2,allow_nan=False);f.write('\n');f.flush();os.fsync(f.fileno())
assert file_record(C/'worker.py')['sha256']==q['worker_sha256']and not O.exists()and shutil.disk_usage(B).free>=24*1024**3
assert hashlib.sha256((arc/'archive.root.json').read_bytes()).hexdigest()==q['archive_marker_sha256'];cats=[]
for v in q['catalogues']:
 p=arc/v['path'];r=file_record(p);assert r['sha256']==v['sha256'];cat=load(p);assert cat['members']==v['members']and cat['expanded_bytes']==v['expanded_bytes'];cats.append((p,r,cat))
before=_source_snapshot(A,q['actor_commit']);pool=Reservations.open_existing(B/'resource-reservations.sqlite3');lease=pool.reserve(q['job_id'],[dict(path=str(p),access=a)for p,a in [(A,'read'),(C,'read'),(arc,'read'),(Path(q['restored_source_root']),'read'),(O,'write')]],ttl_seconds=600,demands=dict(slots=1,memory_bytes=6*1024**3,disk_bytes=6*1024**3));O.mkdir();write(O/'owner.json',dict(pid=os.getpid(),start_ticks=Path('/proc/self/stat').read_text().rsplit(')',1)[1].split()[19],boot_id=Path('/proc/sys/kernel/random/boot_id').read_text().strip(),unit=q['unit']));stop=threading.Event();errors=[];start=time.monotonic()
def guard():
 assert not errors and time.monotonic()-start<18000 and not(C/'cancel.request').exists()and shutil.disk_usage(B).free>=16*1024**3 and _allocated_output_bytes(O)<=6*1024**3;pool.heartbeat(lease['token'],ttl_seconds=600)
def watch():
 while not stop.wait(10):
  try:guard()
  except BaseException as e:errors.append(str(e));import _thread;_thread.interrupt_main();return
thread=threading.Thread(target=watch,daemon=True);thread.start()
try:
 SOURCE=Path(q['restored_source_root'])
 for name,(p,r,cat)in zip(['primary','SDK','report'],cats):
  members=load(resolve(cat['bundle'],arc))['members'];assert len(members)==cat['members']
  for logical,record in members.items():
   observed=file_record(SOURCE/name/logical);assert observed['size']==record['bytes']and observed['sha256']==record['sha256']
  write(O/(name+'-restoration.json'),dict(reused_exact_restored_bytes=True,root=str(SOURCE/name),all_members_reverified=len(members),no_Native_call=True));guard()
 SDK=SOURCE/'SDK';runtime=load(SDK/'runtime-manifest.json');assert runtime['runtime_fingerprint']==q['runtime_fingerprint']and runtime['source_closure']==cats[1][2]['source_closure'];rows=[]
 for i,name in enumerate(q['source_jobs']):
  train=SOURCE/'primary'/('source-'+str(3*i));controls=SOURCE/'primary'/('source-'+str(3*i+2));truntime=load(controls/'runtime.json');assert truntime['runtime_fingerprint']==runtime['runtime_fingerprint']and truntime['source_closure']==runtime['source_closure'];N=train/'train/native';audit=audit_execution('train',N,load(N/'job.json'));assert audit['training_audit']['package_digest_verified']and audit['completed_boundary']is False;write(O/(name+'-Train-audit.json'),audit);outcomes={'train':audit['training_outcome']};loaded_count=[];del audit;gc.collect()
  for phase,N in [('Train',N)]+[(phase,SOURCE/'primary/source-7'/(name+'-'+phase)/'native')for phase in ['baseline','confirmation','frozen-test']]:
   manifest=load(N.parent/('process/result.json'if phase=='Train'else'run-manifest.json'));assert manifest['runtime_fingerprint']==runtime['runtime_fingerprint'];loaded=load(N.parent/'process/loaded-files.json')
   for record in loaded:
    p=SDK/'actual-runtime-files'/record['sha256']/PurePosixPath(record['path']).name;r=file_record(p);assert r['sha256']==record['sha256']and r['size']==record['size']
   loaded_count.append(dict(phase=phase,actual_loaded_files=len(loaded),all_bytes_present=True))
   if phase!='Train':
    job=load(N/'job.json');er=file_record(N/'execution.json');result=audit_execution('physical-model-evaluate',N,job,(job['source_model_data'],));assert file_record(N/'execution.json')==er;write(O/(name+'-'+phase+'-audit.json'),result);outcomes[phase]=result;del job,result;gc.collect()
   guard()
  rows.append(dict(source_job=name,outcomes=outcomes,source_loaded_file_sets=loaded_count,runtime_fingerprint=runtime['runtime_fingerprint'],new_native_model_calls=0,original_native_execution_not_reattested=True))
 assert not errors and _source_snapshot(A,q['actor_commit'])==before and all(file_record(p)==r for p,r,cat in cats);result=dict(cases=rows,Train_audits=2,physical_evaluation_audits=6,SDK_restored_members=6431,primary_restored_members=3050,report_restored_members=310,rendered_report=str(SOURCE/'report/report/index.html'),manual_visual_QA_pending=True,new_native_model_calls=0,scientific_verdict=None);write(O/'result.json',result)
 files={'producer/worker.py':C/'worker.py','producer/request.json':C/'request.json','result.json':O/'result.json'}
 for p in O.glob('*-audit.json'):files[p.name]=p
 for p in O.glob('*-restoration.json'):files[p.name]=p
 bundle=create_native_bundle(files,O/'bundle',dictionary_bytes=8*1024**2,deduplicate_content=True);primary=store(O/'bundle/primary.tar.xz',arc);reference=store(O/'bundle/bundle.json',arc);receipt=dict(kind='timelearner_Jump12_pair_and_actual_runtime_independent_replay',schema_version=1,bundle=reference,primary=primary,members=len(files),expanded_bytes=bundle['expanded_bytes'],source_catalogues=[r for p,r,cat in cats],Train_audits=2,physical_evaluation_audits=6,all_actual_loaded_bytes_verified=True,original_native_execution_not_reattested=True,new_native_model_calls=0,scientific_verdict=None);friendly=arc/'experiments/2026-11-30/Jump12-Train-Test-SDK-independent-replay4-20261130-r2.json';write(friendly,receipt);assert load(friendly)==receipt;write(O/'terminal.json',dict(execution='completed',catalogue=file_record(friendly),receipt=receipt,result=file_record(O/'result.json'),new_native_model_calls=0,UTC=datetime.datetime.now(datetime.timezone.utc).isoformat()))
except BaseException as e:write(O/'failure.json',dict(reason=str(e),traceback=traceback.format_exc(),no_native_retry=True,source_archives_retained=True,new_native_model_calls=0));raise
finally:stop.set();thread.join(15);pool.release(lease['token'],note='Independent archive/data/SDK verification closed; no Native calls.')

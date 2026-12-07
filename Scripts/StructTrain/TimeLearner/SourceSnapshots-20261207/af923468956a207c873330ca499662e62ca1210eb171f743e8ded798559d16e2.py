from tl_remote_api_20261130 import *
j='M40-six-Ns-original-Train-and-shared-SDK-independent-replay4-20261130';D=T/(j+'-controls');D.mkdir();six=json.loads(json.loads((T/'tl-cycle-Win8-Ns-primary-r2-20261130.json').read_bytes())['stdout'])['terminal.json'];(D/'archive-catalogue-declarations.json').write_text(json.dumps(six['cases'],indent=2)+'\n','utf8')
w=r'''from pathlib import Path,PurePosixPath
import datetime,gc,hashlib,json,os,shutil,sys,threading,time,traceback
sys.dont_write_bytecode=True
C=Path(__file__).resolve().parent;q=json.loads((C/'request.json').read_bytes());B=Path('/home/user/Nmsdk-experiments');O=B/'readbacks'/q['job_id'];A=Path(q['actor']);sys.path.insert(0,str(A));os.environ['NMSDK_STRUCTTRAIN_ARCHIVE_ROOT']='/mnt/disk4tb/Nmsdk-StructTrainExpArchive'
from Scripts.StructTrain.TimeLearner.runtime import file_record
from Scripts.StructTrain.TimeLearner.owned_python_job import _source_snapshot,_allocated_output_bytes
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
from Scripts.StructTrain.TimeLearner.native_pipeline_worker import audit_execution
from Scripts.StructTrain.TimeLearner.portable_primary import restore_native_bundle,RETAIN_ALIASES,create_native_bundle
from Scripts.StructTrain.TimeLearner.external_archive import resolve,store

def load(p):return json.loads(p.read_bytes())
def encoded(v):return(json.dumps(v,indent=2,allow_nan=False)+'\n').encode('utf8')
def write(p,v):
 with p.open('xb')as f:f.write(encoded(v));f.flush();os.fsync(f.fileno())
def settled_owned_record(p,raw):
 previous=None
 for i in range(6):
  try:
   r=file_record(p);assert r['size']==len(raw)and r['sha256']==hashlib.sha256(raw).hexdigest()
   if r==previous:return r
   previous=r
  except (OSError,RuntimeError,ValueError):previous=None
  time.sleep(2)
 raise RuntimeError('owned_catalogue_did_not_settle')
assert file_record(C/'worker.py')['sha256']==q['worker_sha256']and file_record(C/'archive-catalogue-declarations.json')['sha256']==q['catalogues_sha256']and not O.exists();assert shutil.disk_usage(B).free>=32*1024**3;arc=Path(os.environ['NMSDK_STRUCTTRAIN_ARCHIVE_ROOT']);assert hashlib.sha256((arc/'archive.root.json').read_bytes()).hexdigest()=='86826b6ef14dd302a29daa7ec93a5075df0e2962f4397d550d19f52d9d615189';previous=B/'readbacks/M40-BranchRsPSI25-complete-Train-replay4-20261130';assert load(previous/'terminal.json')['execution']=='completed';dependency=previous/'restored';dep_runtime=load(dependency/'runtime-manifest.json');declarations=load(C/'archive-catalogue-declarations.json');assert len(declarations)==6
pool=Reservations.open_existing(B/'resource-reservations.sqlite3');lease=pool.reserve(q['job_id'],[dict(path=str(p),access=a)for p,a in [(A,'read'),(C,'read'),(arc,'read'),(dependency,'read'),(O,'write')]],ttl_seconds=600,demands=dict(slots=1,memory_bytes=4*1024**3,disk_bytes=8*1024**3));O.mkdir();write(O/'owner.json',dict(pid=os.getpid(),start_ticks=Path('/proc/self/stat').read_text().rsplit(')',1)[1].split()[19],boot_id=Path('/proc/sys/kernel/random/boot_id').read_text().strip(),unit=q['unit']));before=_source_snapshot(A,q['actor_commit']);stop=threading.Event();errors=[];begun=time.monotonic()

def guard():assert not errors and time.monotonic()-begun<18000 and not(C/'cancel.request').exists()and shutil.disk_usage(B).free>=20*1024**3 and _allocated_output_bytes(O)<=8*1024**3;pool.heartbeat(lease['token'],ttl_seconds=600)
def watch():
 while not stop.wait(10):
  try:guard()
  except BaseException as e:errors.append(str(e));import _thread;_thread.interrupt_main();return
thread=threading.Thread(target=watch,daemon=True);thread.start()
try:
 # Recover only the final metadata receipt of the already rendered exhibits.
 old=B/'readbacks/Ns-Gen-rejected-basin-waveforms-analysis4-20261130';own=load(old/'owner.json');unit=own['unit']+'.service';import subprocess
 state=dict(line.split('=',1)for line in subprocess.check_output(['systemctl','--user','show',unit,'-p','MainPID','-p','ActiveState','-p','ControlGroup'],text=True).splitlines());assert state['MainPID']=='0'and state['ActiveState']in ['inactive','failed'];assert load(old/'failure.json')['reason'].startswith('file changed during provenance capture:');exhibit_path=arc/'experiments/2026-11-30/Ns-Gen-rejected-basin-waveforms-20261130.json';exhibit=load(exhibit_path);assert exhibit['rejections']==exhibit['figures']==9 and resolve(exhibit['bundle'],arc).is_file()and resolve(exhibit['primary'],arc).is_file();original=load(old/'result.json')
 for case in original['cases']:
  for r in case['source_records'].values():assert file_record(Path(r['path']))==r
  for r in case['rejections']:
   if r['figure']is not None:assert file_record(Path(r['figure']['path']))==r['figure']
 write(O/'rejected-waveform-publication-recovery.json',dict(execution='completed',original_producer_failure_retained=True,figures_recalculated=False,new_model_calls=0,source_and_figure_bytes_reverified=True,original_unit=state,catalogue=file_record(exhibit_path),receipt=exhibit,old_cache_reservation_recovery_pending=True,scientific_verdict=None));rows=[]
 for item in declarations:
  guard();record=item['friendly_record'];path=arc/'experiments/2026-11-30'/PurePosixPath(record['path'].replace('\\','/')).name;cr=file_record(path);assert cr['sha256']==record['sha256']and cr['size']==record['size'];cat=load(path);assert cat==item['receipt'];sdk=cat['declared_shared_runtime_bundle'];dp=arc/'experiments/2026-11-30'/PurePosixPath(sdk['catalogue']['path'].replace('\\','/')).name;dpr=file_record(dp);assert dpr['sha256']==sdk['catalogue']['sha256']and dpr['size']==sdk['catalogue']['size'];assert resolve(sdk['bundle'],arc).is_file()and resolve(sdk['primary'],arc).is_file();case=O/cat['source_job'];case.mkdir();(case/'packet').mkdir();shutil.copyfile(resolve(cat['bundle'],arc),case/'packet/bundle.json');write(case/'packet/primary.tar.xz.archive.json',cat['primary']);restoration=restore_native_bundle(case/'packet/bundle.json',case/'restored',compatibility=RETAIN_ALIASES);assert restoration['archive_members_verified']==cat['members'];write(case/'restoration.json',restoration);root=case/'restored';runtime=load(root/'controls/runtime.json');assert runtime['runtime_fingerprint']==dep_runtime['runtime_fingerprint']and runtime['source_closure']==dep_runtime['source_closure'];assert runtime['executable']['sha256']==dep_runtime['executable']['sha256'];N=root/'primary/train/native';loaded=load(root/'primary/train/process/loaded-files.json');loaded_records=[]
  for r in loaded:
   p=dependency/'actual-loaded-files'/r['sha256']/PurePosixPath(r['path']).name;fr=file_record(p);assert fr['sha256']==r['sha256']and fr['size']==r['size'];loaded_records.append(dict(original=r,dependency_bytes=fr))
  execution_record=file_record(N/'execution.json');job=load(N/'job.json');execution=load(N/'execution.json');audit=audit_execution('train',N,job);assert audit['training_audit']['package_digest_verified']and audit['training_audit']['model_revision']==cat['source_model_revision']==execution['model_revision'];assert audit['training_outcome']==cat['source_Train_outcome']and audit['completed_boundary']is False and file_record(N/'execution.json')==execution_record;write(case/'full-primary-audit.json',audit);row=dict(source_job=cat['source_job'],catalogue=cr,restored_members=restoration['archive_members_verified'],source_model_revision=execution['model_revision'],training_outcome=audit['training_outcome'],full_primary_data_audit=file_record(case/'full-primary-audit.json'),shared_runtime_fingerprint=runtime['runtime_fingerprint'],shared_source_closure_equal=True,all_actual_loaded_file_bytes_retained=True,loaded_files=loaded_records,original_kernel_not_reobserved_on_replay=True,native_execution_verified_by_data_reader=audit['native_execution_verified'],cold_training_reproduced=False,new_native_model_calls=0,scientific_verdict=None);write(case/'result.json',row);rows.append(row);del audit,job,execution;gc.collect()
 assert not errors and _source_snapshot(A,q['actor_commit'])==before;write(O/'result.json',dict(cases=rows,shared_SDK_dependency_byte_closure_verified=True,all_six_original_Train_primary_archives_independently_restored_and_audited=True,new_native_model_calls=0,source_archive_unchanged=True,scientific_verdict=None));files={'producer/worker.py':C/'worker.py','producer/request.json':C/'request.json','catalogue-declarations.json':C/'archive-catalogue-declarations.json','result.json':O/'result.json','rejected-waveform-publication-recovery.json':O/'rejected-waveform-publication-recovery.json'}
 for case in rows:
  name=case['source_job']
  for fn in ['result.json','restoration.json','full-primary-audit.json']:files[name+'/'+fn]=O/name/fn
 bundle=create_native_bundle(files,O/'bundle',dictionary_bytes=8*1024**2,deduplicate_content=True);primary=store(O/'bundle/primary.tar.xz',arc);reference=store(O/'bundle/bundle.json',arc);receipt=dict(kind='timelearner_six_Ns_original_Train_and_shared_SDK_independent_replay',schema_version=1,bundle=reference,primary=primary,members=len(files),expanded_bytes=bundle['expanded_bytes'],cases=6,full_primary_data_audits=6,shared_runtime_and_all_actual_loaded_bytes_verified=True,original_native_execution_not_reattested=True,new_native_model_calls=0,scientific_verdict=None);friendly=arc/'experiments/2026-11-30/M40-six-Ns-original-Train-and-shared-SDK-independent-replay4-20261130.json';write(friendly,receipt);fr=settled_owned_record(friendly,encoded(receipt));write(O/'terminal.json',dict(execution='completed',receipt=receipt,catalogue=fr,result=file_record(O/'result.json'),UTC=datetime.datetime.now(datetime.timezone.utc).isoformat(),new_native_model_calls=0,scientific_verdict=None))
except BaseException as e:write(O/'failure.json',dict(reason=str(e),traceback=traceback.format_exc(),original_sources_retained=True,no_native_retry=True,new_native_model_calls=0));raise
finally:stop.set();thread.join(15);pool.release(lease['token'],note='Closed independent original Ns primary and shared SDK bytes replay; no native model calls.')
'''
ast.parse(w,feature_version=(3,10));(D/'worker.py').write_text(w,'utf8');q=dict(kind='timelearner_six_Ns_archive_dependency_replay',schema_version=1,job_id=j,unit='timelearner-'+j,actor='/home/user/Nmsdk-experiments/operators/generated-catalogue-capture-20261130',actor_commit='7776d4a8a2e58e99725c81d5bd14d1cb97775cd3',worker_sha256=hashlib.sha256((D/'worker.py').read_bytes()).hexdigest(),catalogues_sha256=hashlib.sha256((D/'archive-catalogue-declarations.json').read_bytes()).hexdigest(),new_native_model_calls=0);(D/'request.json').write_text(json.dumps(q,indent=2)+'\n','utf8');print(control_dispatch('4','/home/user/Nmsdk-experiments',j,D,memory=4*1024**3,wall=19000))

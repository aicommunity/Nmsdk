from pathlib import Path
import ctypes,datetime,gc,hashlib,json,os,shutil,sys,time,traceback,uuid
sys.dont_write_bytecode=True
B=Path('D:/Projects/TimeLearnerWorker');C=Path(__file__).resolve().parent;q=json.loads((C/'request.json').read_bytes());A=Path(q['actor']);sys.path.insert(0,str(A));log=(C/'worker.log').open('x',encoding='utf8',buffering=1);sys.stdout=log;sys.stderr=log
from Scripts.StructTrain.TimeLearner.windows_stopped_recognition_study import _kernel
from Scripts.StructTrain.TimeLearner.runtime import file_record
from Scripts.StructTrain.TimeLearner.owned_python_job import _source_snapshot
from Scripts.StructTrain.TimeLearner.native_pipeline_worker import audit_execution
from Scripts.StructTrain.TimeLearner.physical_data_projection import project_file
from Scripts.StructTrain.TimeLearner.portable_primary import create_native_bundle
from Scripts.StructTrain.TimeLearner.external_archive import store,resolve

def load(p):return json.loads(p.read_bytes())
def encoded(v):return(json.dumps(v,indent=2,allow_nan=False)+'\n').encode('utf8')
def write(p,v):
 with p.open('xb')as f:f.write(encoded(v));f.flush();os.fsync(f.fileno())
def own_published_record(p,raw):
 previous=None
 for i in range(6):
  try:
   r=file_record(p);assert r['size']==len(raw)and r['sha256']==hashlib.sha256(raw).hexdigest()
   if r==previous:return r
   previous=r
  except (OSError,RuntimeError,ValueError):previous=None
  time.sleep(2)
 raise RuntimeError('fresh_owned_catalogue_did_not_settle')
try:
 assert file_record(C/'worker.py')['sha256']==q['worker_sha256']and file_record(C/'original-process-closures.json')['sha256']==q['closures_sha256'];proof=load(C/'original-process-closures.json');assert all(x['all_processes_closed']for v in proof.values()for x in v['closures'].values());api,k=_kernel();whole=api.create_job(None,'Local\\TimeLearnerAudit-'+str(uuid.uuid4()));api.check(whole);limits=api.Limits();limits.basic.flags=0x200|0x8;limits.basic.processes=32;limits.job_memory=8*1024**3;api.check(api.set_job(whole,9,ctypes.byref(limits),ctypes.sizeof(limits)));api.check(api.assign(whole,k.GetCurrentProcess()));h=k.OpenProcess(0x101000,False,os.getpid())
 try:write(C/'owner.json',dict(pid=os.getpid(),**api.identity(h)))
 finally:k.CloseHandle(h)
 O=B/'jobs'/q['job_id'];assert not O.exists()and shutil.disk_usage(B).free>=32*1024**3;O.mkdir();before=_source_snapshot(A,q['actor_commit']);source=Path('//10.245.1.17/disk4tb/TimeLearnerRefactor');rows=[];files={'producer/worker.py':C/'worker.py','producer/request.json':C/'request.json','producer/original-process-closures.json':C/'original-process-closures.json'}
 for case in q['cases']:
  name=case['job'];N=source/'readbacks'/name/'train/native';execution=load(N/'execution.json');job=load(N/'job.json');runtime=load(source/'requests'/name/'runtime.json');assert runtime['runtime_fingerprint']==q['expected_runtime_fingerprint'];assert execution['job_sha256']==job['sha256']==case['job_sha256']and execution['training_outcome']==case['outcome'];assert job['configuration']['model']['normalization']=='N0'and job['configuration']['model']['branch']==case['branch'];record=file_record(N/'execution.json');audit=audit_execution('train',N,job);assert audit['training_audit']['package_digest_verified']and audit['training_audit']['model_revision']==execution['model_revision'];write(O/(name+'-full-audit.json'),audit);package=N/execution['package_path'];source_record=file_record(package);projection=project_file(package,O/(name+'-solo-DATA.json'),expected_bytes=source_record['size'],expected_sha256=source_record['sha256'],maximum_source_bytes=4*1024**3,maximum_output_bytes=128*1024**2);assert projection['model_revision']==execution['model_revision']and file_record(N/'execution.json')==record;row=dict(source_job=name,source_execution=record,source_package=source_record,source_summary=file_record(N/'train_stopped_summary.json'),source_native_job=file_record(N/'job.json'),source_control=file_record(source/'requests'/name/'request.json'),source_runtime=file_record(source/'requests'/name/'runtime.json'),full_primary_data_audit=file_record(O/(name+'-full-audit.json')),physical_DATA_projection=projection,model_revision=execution['model_revision'],training_outcome=audit['training_outcome'],completed_boundary=audit['completed_boundary'],native_execution_verified_by_this_data_reader=audit['native_execution_verified'],original_Linux_kernel_not_reobserved_from_Windows=True,actual_model_Test_pending=True,new_native_model_calls=0,scientific_verdict=None);write(O/(name+'-result.json'),row);rows.append(row)
  for suffix in ['-full-audit.json','-solo-DATA.json','-result.json']:files['audit-and-DATA/'+name+suffix]=O/(name+suffix)
  for rel in ['execution.json','job.json','train_stopped_summary.json']:files['native-source/'+name+'/'+rel]=N/rel
  del audit,job,execution;gc.collect()
 assert _source_snapshot(A,q['actor_commit'])==before;write(O/'result.json',dict(cases=rows,new_native_model_calls=0,original_Train_unchanged=True,full_original_Train_archival_pending=True,actual_model_Test_pending=True,scientific_verdict=None));files['result.json']=O/'result.json';bundle=create_native_bundle(files,O/'bundle',dictionary_bytes=8*1024**2,deduplicate_content=True);archive=Path('//10.245.1.17/disk4tb/Nmsdk-StructTrainExpArchive');assert hashlib.sha256((archive/'archive.root.json').read_bytes()).hexdigest()=='86826b6ef14dd302a29daa7ec93a5075df0e2962f4397d550d19f52d9d615189';primary=store(O/'bundle/primary.tar.xz',archive);reference=store(O/'bundle/bundle.json',archive);assert resolve(primary,archive).is_file()and resolve(reference,archive).is_file();receipt=dict(kind='timelearner_actual_geometry2_Branch_and_roundrobin_Classic_audited_DATA',schema_version=1,bundle=reference,primary=primary,members=len(files),expanded_bytes=bundle['expanded_bytes'],cases=rows,full_Train_primary_not_in_this_bundle=True,full_original_Train_retained=True,new_native_model_calls=0,actual_model_Test_pending=True,scientific_verdict=None);friendly=archive/'experiments/2026-11-30/M40-Branch-geometry2-and-Classic-roundrobin-audited-DATA-20261130.json';write(friendly,receipt);fr=own_published_record(friendly,encoded(receipt));write(C/'terminal.json',dict(execution='completed',cases=2,result=file_record(O/'result.json'),receipt=receipt,friendly_record=fr,new_native_model_calls=0,UTC=datetime.datetime.now(datetime.timezone.utc).isoformat()))
except BaseException as e:write(C/'failure.json',dict(reason=str(e),traceback=traceback.format_exc(),source_retained=True,no_native_retry=True,new_native_model_calls=0));raise

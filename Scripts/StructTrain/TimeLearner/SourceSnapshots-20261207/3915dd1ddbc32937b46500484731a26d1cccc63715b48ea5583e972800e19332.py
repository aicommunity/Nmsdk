from tl_remote_api_20261130 import *
import re
j='classic-gen-ns32-pulse-dependence14-20261130';D=T/(j+'-controls');D.mkdir()
w=r'''from pathlib import Path
import ctypes,datetime,hashlib,json,os,shutil,subprocess,sys,time,traceback,uuid
sys.dont_write_bytecode=True
B=Path('C:/Projects/TimeLearnerWorker');C=Path(__file__).resolve().parent;q=json.loads((C/'request.json').read_bytes());A=Path(q['actor']);sys.path.insert(0,str(A));log=(C/'worker.log').open('x',encoding='utf8',buffering=1);sys.stdout=log;sys.stderr=log
from Scripts.StructTrain.TimeLearner.windows_stopped_recognition_study import _kernel,live
from Scripts.StructTrain.TimeLearner.windows_closed_frequency_recognition import _group_closed
from Scripts.StructTrain.TimeLearner import prepared_physical_repeat as repeat,prepared_physical_study as study
from Scripts.StructTrain.TimeLearner.runtime import file_record
from Scripts.StructTrain.TimeLearner.owned_python_job import _source_snapshot

def load(p):return json.loads(p.read_bytes())
def write(p,v):
 with p.open('x',encoding='utf8',newline='\n')as f:json.dump(v,f,indent=2,allow_nan=False);f.write('\n');f.flush();os.fsync(f.fileno())
def commit_controls(path,message):
 def git(*args):return subprocess.check_output(['git','-C',str(path),*args],stderr=subprocess.STDOUT,creationflags=subprocess.CREATE_NO_WINDOW).decode().strip()
 if not(path/'.git').exists():git('init','-q')
 with(path/'.gitattributes').open('x',encoding='ascii',newline='\n')as f:f.write('* -text\n')
 git('add','.');git('-c','user.name=TimeLearner','-c','user.email=timelearner@local','commit','-qm',message);return git('rev-parse','HEAD')
try:
 assert file_record(C/'worker.py')['sha256']==q['worker_sha256'];api,k=_kernel();whole=api.create_job(None,'Local\\TimeLearnerFrozenStudy-'+str(uuid.uuid4()));api.check(whole);limits=api.Limits();limits.basic.flags=0x200|0x8;limits.basic.processes=128;limits.job_memory=12*1024**3;api.check(api.set_job(whole,9,ctypes.byref(limits),ctypes.sizeof(limits)));api.check(api.assign(whole,k.GetCurrentProcess()));h=k.OpenProcess(0x101000,False,os.getpid())
 try:write(C/'owner.json',dict(pid=os.getpid(),**api.identity(h)))
 finally:k.CloseHandle(h)
 started=time.monotonic();pred=Path(q['predecessor_controls']);po=load(pred/'owner.json');last_wait=0
 while live(api,k,po):
  assert time.monotonic()-started<q['maximum_wait_seconds']and not(C/'cancel.request').exists();now=time.monotonic()
  if now-last_wait>60:(C/'waiting.json').write_text(json.dumps(dict(UTC=datetime.datetime.now(datetime.timezone.utc).isoformat(),reason='exact_Branch32_predecessor_is_live',pid=po['pid']))+'\n','utf8');last_wait=now
  time.sleep(15)
 for phase in ['conversion','baseline','threshold','confirmation','frozen-test']:
  process=B/'jobs'/(pred.name+'-'+phase)/'process'
  for p in process.rglob('owned-process.json'):
   owner=load(p);assert not live(api,k,owner)and _group_closed(api,k,owner)
 mem=api.Memory();mem.length=ctypes.sizeof(mem);api.check(api.memory_status(ctypes.byref(mem)));assert mem.available_physical>=12*1024**3 and shutil.disk_usage(B).free>=36*1024**3;before=_source_snapshot(A,q['actor_commit']);source=B/'controls/classic-nsgen-cap32-win14-actual-test-20261130-frozen-test';name=q['job_id']+'-repeat8';declaration=dict(kind='timelearner_physical_repeat_preparation',schema_version=2,worker_root=str(B),source_controls=str(source),run_id=name,python_source=str(A),python_root=q['actor_commit']);write(C/'repeat-declaration.json',declaration);controls=repeat.prepare(declaration);head=commit_controls(controls,'Prepare exact frozen Classic cap32 replay; no Train or calibration');write(C/'repeat-prepared.json',dict(controls=str(controls),commit=head));result=repeat.run(controls);write(C/'repeat-result.json',result)
 study_name=q['job_id']+'-third-pulse';destination=B/'controls'/study_name;destination.mkdir();declaration=dict(kind='timelearner_physical_study_preparation',schema_version=3,worker_root=str(B),source_controls=str(controls),destination=str(destination),inputs=str(B/'jobs'/(study_name+'-inputs')),output=str(B/'jobs'/study_name),run_id=study_name,study=dict(protocol='third_pulse'),python_source=str(A),python_root=q['actor_commit'],execution_limits=dict(memory_bytes=8*1024**3,maximum_wall_seconds=10800));write(C/'third-pulse-declaration.json',declaration);prepared=study.prepare(declaration);head=commit_controls(destination,'Prepare frozen third-pulse mechanism study on actual Classic cap32');write(C/'third-pulse-prepared.json',dict(result=prepared,commit=head,controls=str(destination)));study.run(destination);terminal=load(B/'jobs'/study_name/'terminal.json');assert terminal['execution']=='completed'and _source_snapshot(A,q['actor_commit'])==before;write(C/'terminal.json',dict(execution='completed',repeat=result,third_pulse=terminal,new_Train=False,threshold_changed=False,independent_holdout=False,full_primary_archival_pending=True,scientific_verdict=None,UTC=datetime.datetime.now(datetime.timezone.utc).isoformat()))
except BaseException as e:write(C/'failure.json',dict(reason=str(e),traceback=traceback.format_exc(),original_source_unchanged=True,no_native_retry=True,new_Train=False));raise
'''
ast.parse(w,feature_version=(3,14));(D/'worker.py').write_text(w,'utf8');q=dict(kind='timelearner_frozen_Classic_cap32_pulse_dependence',schema_version=1,job_id=j,actor='C:/Projects/TimeLearnerWorker/source-generated-catalogue-20261130',actor_commit='7776d4a8a2e58e99725c81d5bd14d1cb97775cd3',worker_sha256=hashlib.sha256((D/'worker.py').read_bytes()).hexdigest(),predecessor_controls='C:/Projects/TimeLearnerWorker/controls/branch-nsgen-cap32-win14-actual-test-20261130',maximum_wait_seconds=7200,new_Train=False,threshold_frozen=True,independent_holdout=False);(D/'request.json').write_text(json.dumps(q,indent=2)+'\n','utf8');p=pack_controls(D,'Queue fixed-model repeat and third-pulse test after the exact active predecessor');p.update(q=q,sha256=p['pack_sha256']);prep=json.loads((T/'timelearner-Win8-full-primary-template-controls-20261130.json').read_bytes())['prepare.py'];prep=prep.replace("B=Path('D:/Projects/TimeLearnerWorker')","B=Path('C:/Projects/TimeLearnerWorker')").replace("C:\\\\Python313\\\\python.exe","C:\\\\Users\\\\User\\\\AppData\\\\Local\\\\Python\\\\pythoncore-3.14-64\\\\python.exe").replace('feature_version=(3,13)','feature_version=(3,14)').replace('new_native_model_calls=0','new_Train=False,frozen_native_study_scheduled=True');prep=re.sub("RegistrationInfo.Description='[^']*'","RegistrationInfo.Description='Frozen repeat and third-pulse study after exact predecessor; no new Train'",prep);print(remote('Win14-Classic32-pulse-dependence-queue-dispatch','14',prep+'\nprepare('+repr(p)+')\n',py='C:/Users/User/AppData/Local/Python/pythoncore-3.14-64/python.exe'))

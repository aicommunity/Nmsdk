from pathlib import Path
import ctypes,datetime,hashlib,json,os,shutil,subprocess,sys,time,traceback,uuid
sys.dont_write_bytecode=True
B=Path('D:/Projects/TimeLearnerWorker');C=Path(__file__).resolve().parent;q=json.loads((C/'request.json').read_bytes());A=Path(q['actor']);sys.path.insert(0,str(A));log=(C/'worker.log').open('x',encoding='utf8',buffering=1);sys.stdout=log;sys.stderr=log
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
  if now-last_wait>60:(C/'waiting.json').write_text(json.dumps(dict(UTC=datetime.datetime.now(datetime.timezone.utc).isoformat(),reason='exact_previous_science_controller_is_live',pid=po['pid']))+'\n','utf8');last_wait=now
  time.sleep(15)
 for phase in ['conversion','baseline','threshold','confirmation','frozen-test']:
  process=B/'jobs'/(pred.name+'-'+phase)/'process'
  for p in process.rglob('owned-process.json'):
   owner=load(p);assert not live(api,k,owner)and _group_closed(api,k,owner)
 mem=api.Memory();mem.length=ctypes.sizeof(mem);api.check(api.memory_status(ctypes.byref(mem)));assert mem.available_physical>=12*1024**3 and shutil.disk_usage(B).free>=36*1024**3;before=_source_snapshot(A,q['actor_commit']);source=B/'controls'/q['source_controls'];name=q['job_id']+'-repeat8';declaration=dict(kind='timelearner_physical_repeat_preparation',schema_version=2,worker_root=str(B),source_controls=str(source),run_id=name,python_source=str(A),python_root=q['actor_commit']);write(C/'repeat-declaration.json',declaration);controls=repeat.prepare(declaration);head=commit_controls(controls,'Repeat actual Ns Gen matrix before fixed-model robustness study');write(C/'repeat-prepared.json',dict(controls=str(controls),commit=head));result=repeat.run(controls);write(C/'repeat-result.json',result);stages=[]
 for index,item in enumerate(q['studies']):
  assert shutil.disk_usage(B).free>=32*1024**3 and not(C/'cancel.request').exists()and time.monotonic()-started<q['maximum_controller_seconds'];study_name=q['job_id']+'-'+item['name'];destination=B/'controls'/study_name;destination.mkdir();declaration=dict(kind='timelearner_physical_study_preparation',schema_version=3,worker_root=str(B),source_controls=str(controls),destination=str(destination),inputs=str(B/'jobs'/(study_name+'-inputs')),output=str(B/'jobs'/study_name),run_id=study_name,study=item['study'],python_source=str(A),python_root=q['actor_commit'],execution_limits=dict(memory_bytes=8*1024**3,maximum_wall_seconds=10800));write(C/(item['name']+'-declaration.json'),declaration);prepared=study.prepare(declaration);head=commit_controls(destination,'Predeclared fixed-model '+item['name']+'; no Train or calibration');write(C/(item['name']+'-prepared.json'),dict(result=prepared,commit=head,controls=str(destination)));(C/'progress.json').write_text(json.dumps(dict(UTC=datetime.datetime.now(datetime.timezone.utc).isoformat(),running_study=study_name,case_index=index,declared_cases=len(q['studies'])))+'\n','utf8');study.run(destination);terminal=load(B/'jobs'/study_name/'terminal.json');assert terminal['execution']=='completed'and terminal['validity']=='valid'and terminal['frozen_model_verified'];record=dict(name=item['name'],study=item['study'],terminal=terminal);write(C/(item['name']+'-closed.json'),record);stages.append(record)
 assert _source_snapshot(A,q['actor_commit'])==before;write(C/'terminal.json',dict(execution='completed',repeat=result,stages=stages,completed_cases=len(stages),paired_same_cadence_first_trial_comparison_pending=True,new_Train=False,threshold_changed=False,independent_positive_holdout=False,full_primary_archival_pending=True,scientific_verdict=None,UTC=datetime.datetime.now(datetime.timezone.utc).isoformat()))

except BaseException as e:write(C/'failure.json',dict(reason=str(e),traceback=traceback.format_exc(),original_source_unchanged=True,no_native_retry=True,new_Train=False));raise

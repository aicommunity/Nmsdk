from pathlib import Path
import os,sys,json,subprocess,shutil,traceback,threading
sys.dont_write_bytecode=True;c=Path(__file__).resolve().parent;q=json.loads((c/'request.json').read_bytes());source=Path(q['source']);sys.path.insert(0,str(source));out=Path(q['output']);out.mkdir();log=(out/'worker.log').open('x',buffering=1);sys.stdout=log;sys.stderr=log
from Scripts.StructTrain.TimeLearner.runtime import file_record,source_closure,loaded_process_files
from Scripts.StructTrain.TimeLearner.process_runner import verify_runtime
from Scripts.StructTrain.TimeLearner.owned_python_job import _source_snapshot
from Scripts.StructTrain.TimeLearner.native_pipeline_worker import run_job,validate_job
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
from Scripts.StructTrain.TimeLearner.contained_process import inspect,stop
def load(p):return json.loads(p.read_bytes())
def write(p,z):p.write_bytes((json.dumps(z,indent=2,allow_nan=False)+'\n').encode())
def capture(label):
 rows=loaded_process_files(os.getpid(),Path(sys.executable));write(out/(label+'-loaded-files.json'),rows);folder=out/'actual-reader-loaded-bytes';folder.mkdir(exist_ok=True)
 for row in rows:
  assert file_record(Path(row['path']))==row;p=folder/row['sha256']
  if not p.exists():shutil.copyfile(row['path'],p)
  b=p.read_bytes();assert(len(b),__import__('hashlib').sha256(b).hexdigest())==(row['size'],row['sha256'])
registry=lease=None;watch_done=threading.Event();disk_failure=[]
def watch_disk():
 while not watch_done.wait(10):
  size=0
  for p in out.rglob('*'):
   try:
    if p.is_file():size+=p.stat().st_size
   except FileNotFoundError:pass
  free=shutil.disk_usage(out).free
  if free>16*1024**3 and size<8*1024**3:continue
  disk_failure.append(dict(free_bytes=free,own_output_bytes=size));write(out/'disk-failure.json',disk_failure[-1])
  for phase in ['preflight','factor-preflight','train']:
   directory=out/phase/'process/contained'
   if(directory/'request.json').exists():stop(directory)
  return
try:
 write(out/'owner.json',dict(pid=os.getpid(),start_ticks=Path('/proc/self/stat').read_text().rsplit(')',1)[1].split()[19],boot_id=Path('/proc/sys/kernel/random/boot_id').read_text().strip()));before=_source_snapshot(source,q['source_commit']);write(out/'source-before.json',before);runtime=load(c/'runtime.json');assert source_closure(Path(q['sdk']))==runtime['source_closure'];verify_runtime(runtime);job=load(c/'job.json');factor=load(c/'factor-job.json');validate_job('train',job);validate_job('preflight',factor);assert job['configuration']['model']['branch']and job['owner_class']=='NNeuronTimeLearnerBranch'and job['configuration']['model']['normalization']=='N1';frozen={str(p):file_record(p)for p in [c/'worker.py',c/'request.json',c/'original-job.json',c/'job.json',c/'factor-job.json',c/'runtime.json']};write(out/'frozen-inputs.json',frozen);capture('before');registry=Reservations.open_existing(Path(q['registry']));assert registry.inspect()['reserved']['slots']==0
 available=int(next(v.split()[1]for v in Path('/proc/meminfo').read_text().splitlines()if v.startswith('MemAvailable:')))*1024;assert available>=14*1024**3 and shutil.disk_usage(out).free>32*1024**3
 lease=registry.reserve(q['job_id'],[dict(path=str(p),access=a)for p,a in [(source,'read'),(Path(q['sdk']),'read'),(c,'read'),(Path(runtime['executable']['path']).parent,'read'),(out,'write')]],ttl_seconds=49000,demands=dict(slots=1,memory_bytes=12*1024**3,disk_bytes=8*1024**3));write(out/'reservation.json',lease)
 threading.Thread(target=watch_disk,daemon=True).start()
 for phase,path in [('preflight',c/'job.json'),('factor-preflight',c/'factor-job.json'),('train',c/'job.json')]:
  assert {name:file_record(Path(name))for name in frozen}==frozen;assert shutil.disk_usage(out).free>16*1024**3;mode='train'if phase=='train'else'preflight';wall=39600 if mode=='train'else 900;policy=dict(kind='timelearner_native_process_policy',schema_version=1,backend='bound_cgroup',memory_bytes=8*1024**3,tasks=128,cooperative_capture=True);result=run_job(mode,path,None,c/'runtime.json',out/phase,wall,process_policy=policy);assert result['validity']=='valid'and inspect(out/phase/'process/contained')['all_processes_closed'];write(out/(phase+'-result.json'),result)
  if phase!='train':
   initial=load(out/phase/'native/initial-state.json');assert initial['training_started']is False;params=initial['parameters'];assert len(params)==4 and all(p['length']==1 and p['synapses']==1 and p['resistance']==(86e6 if phase=='preflight'else 43e6)for p in params);nodes=initial['identity']['model']['nodes'];root=next(n for n in nodes if n['path']=='$');assert root['parameters']['NumSomaMembraneParts']['data']['value']=='1';assert any(n['path']=='$.Dendrite1_1'for n in nodes)and not any(n['path'].startswith('$.Dendrite2_')for n in nodes)
   if phase=='preflight':baseline=initial
   else:assert initial['identity']['sha256']!=baseline['identity']['sha256']
   write(out/(phase+'-accepted.json'),dict(execution='completed',validity='valid',actual_initial_model_revision=initial['identity']['sha256'],actual_parameters=params,one_shared_cable_and_one_soma_verified=True,all_coincident_aliases_share_declared_Rs=True,factor_not_used_for_Train=phase=='factor-preflight',new_Train_started=False))
  else:
   execution=load(out/'train/native/execution.json');write(out/'training-outcome.json',dict(training_outcome=execution['training_outcome'],completed_boundary=execution['completed_boundary'],model_revision=execution['model_revision'],full_primary_audit=result['analysis'],scientific_verdict=None))
  folder=out/'actual-native-loaded-bytes';folder.mkdir(exist_ok=True)
  for row in load(out/phase/'process/loaded-files.json'):
   assert file_record(Path(row['path']))==row;p=folder/row['sha256']
   if not p.exists():shutil.copyfile(row['path'],p)
   b=p.read_bytes();assert(len(b),__import__('hashlib').sha256(b).hexdigest())==(row['size'],row['sha256'])
 assert not disk_failure and _source_snapshot(source,q['source_commit'])==before and source_closure(Path(q['sdk']))==runtime['source_closure']and {name:file_record(Path(name))for name in frozen}==frozen;write(out/'source-after.json',before);capture('after');write(out/'terminal.json',dict(execution='completed',validity='valid',training_outcome=execution['training_outcome'],completed_boundary=execution['completed_boundary'],model_revision=execution['model_revision'],topology='Branch',normalization='tip_resistance',new_cold_training=True,reference_amplitude_goal='CapturedPerInput',threshold_not_tuned=True,classification_performed=False,full_primary_archival_pending=True,scientific_verdict=None,whole_stage_accepted=False))
except BaseException as e:write(out/'failure.json',dict(error=str(e),traceback=traceback.format_exc(),scientific_verdict=None));raise
finally:
 watch_done.set()
 if lease is not None and all(not(out/phase/'process/contained/request.json').exists()or inspect(out/phase/'process/contained')['all_processes_closed']for phase in ['preflight','factor-preflight','train']):registry.release(lease['token'],note='Declared Branch resistance phases closed; no recognition verdict inferred')

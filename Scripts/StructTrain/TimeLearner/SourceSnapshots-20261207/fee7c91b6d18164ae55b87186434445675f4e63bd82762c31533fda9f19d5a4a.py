from pathlib import Path
import os,sys,json,copy,subprocess,shutil,traceback
sys.dont_write_bytecode=True;c=Path(__file__).resolve().parent;q=json.loads((c/'request.json').read_bytes());source=Path(q['source']);sys.path.insert(0,str(source));out=Path(q['output']);out.mkdir();log=(out/'worker.log').open('x',buffering=1);sys.stdout=log;sys.stderr=log
from Scripts.StructTrain.TimeLearner.runtime import file_record,source_closure,loaded_process_files
from Scripts.StructTrain.TimeLearner.owned_python_job import _source_snapshot
from Scripts.StructTrain.TimeLearner.native_pipeline_worker import run_job,validate_job
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
from Scripts.StructTrain.TimeLearner.contained_process import inspect
from Scripts.StructTrain.TimeLearner.model_identity import canonical_model_sha256 as sha
def load(p):return json.loads(p.read_bytes())
def write(p,v):p.write_bytes((json.dumps(v,indent=2,allow_nan=False)+'\n').encode())
def capture(label):
 records=loaded_process_files(os.getpid(),Path(sys.executable));folder=out/'actual-reader-loaded-bytes';folder.mkdir(exist_ok=True)
 for r in records:
  assert file_record(Path(r['path']))==r;path=folder/r['sha256']
  if not path.exists():shutil.copyfile(r['path'],path)
  observed=file_record(path);assert(observed['size'],observed['sha256'])==(r['size'],r['sha256'])
 write(out/(label+'-loaded-files.json'),records)
registry=lease=None
try:
 write(out/'owner.json',dict(pid=os.getpid(),start_ticks=Path('/proc/self/stat').read_text().rsplit(')',1)[1].split()[19],boot_id=Path('/proc/sys/kernel/random/boot_id').read_text().strip()));before=_source_snapshot(source,q['source_commit']);write(out/'source-before.json',before);capture('before');runtime_path=c/'runtime.json';runtime=load(runtime_path);assert source_closure(Path(q['sdk']))==runtime['source_closure'];original_path=Path(q['original_source']['path']);assert file_record(original_path)==q['original_source'];reference_path=Path(q['reference_initial']['path']);assert file_record(reference_path)==q['reference_initial'];reference=load(reference_path);job=load(c/'job.json');factor=load(c/'factor-job.json');validate_job('train',job);validate_job('preflight',factor);assert job['configuration']['model']['normalization']=='N1'and not job['configuration']['model']['branch'];frozen={str(path):file_record(path)for path in [c/'request.json',c/'job.json',c/'factor-job.json',runtime_path,c/'condition.json',original_path,reference_path]};write(out/'frozen-inputs.json',frozen)
 registry=Reservations.open_existing(Path(q['registry']));assert registry.inspect()['reserved']['slots']==0;available=int(next(v.split()[1]for v in Path('/proc/meminfo').read_text().splitlines()if v.startswith('MemAvailable:')))*1024;assert available>=36*1024**3 and shutil.disk_usage(out).free>=32*1024**3
 lease=registry.reserve(q['job_id'],[dict(path=str(path),access=a)for path,a in [(source,'read'),(Path(q['sdk']),'read'),(c,'read'),(original_path.parent,'read'),(Path(runtime['executable']['path']).parent,'read'),(out,'write')]],ttl_seconds=49000,demands=dict(slots=1,memory_bytes=32*1024**3,disk_bytes=8*1024**3));write(out/'reservation.json',lease)
 for phase,path in [('preflight',c/'job.json'),('factor-preflight',c/'factor-job.json'),('train',c/'job.json')]:
  assert {name:file_record(Path(name))for name in frozen}==frozen;assert shutil.disk_usage(out).free>16*1024**3;mode='train'if phase=='train'else'preflight';memory=16*1024**3 if mode=='train'else 8*1024**3;wall=39600 if mode=='train'else 900;policy=dict(kind='timelearner_native_process_policy',schema_version=1,backend='bound_cgroup',memory_bytes=memory,tasks=128,cooperative_capture=True);result=run_job(mode,path,None,runtime_path,out/phase,wall,process_policy=policy);assert result['validity']=='valid'and inspect(out/phase/'process/contained')['all_processes_closed'];write(out/(phase+'-result.json'),result)
  if phase!='train':
   initial=load(out/phase/'native/initial-state.json');assert initial['training_started']is False
   if phase=='preflight':assert initial['identity']==reference['identity']and initial['parameters']==reference['parameters']and initial['identity']['sha256']=='5c97864335ce7cc91a3bcd071514e2bceb8b88e38aa122e055d8306881450964'
   else:
    assert initial['parameters'][0]['resistance']==43000000. and all(initial['parameters'][i]==reference['parameters'][i]for i in [1,2,3]);assert initial['identity']['sha256']!=reference['identity']['sha256']
   write(out/(phase+'-accepted.json'),dict(execution='completed',validity='valid',actual_initial_model_revision=initial['identity']['sha256'],actual_parameters=initial['parameters'],factor_not_used_for_Train=phase=='factor-preflight',new_Train_started=False))
  else:
   execution=load(out/'train/native/execution.json');write(out/'training-outcome.json',dict(training_outcome=execution['training_outcome'],completed_boundary=execution['completed_boundary'],model_revision=execution['model_revision'],full_primary_audit=result['analysis'],scientific_verdict=None))
  folder=out/'actual-native-loaded-bytes';folder.mkdir(exist_ok=True)
  for r in load(out/phase/'process/loaded-files.json'):
   assert file_record(Path(r['path']))==r;target=folder/r['sha256']
   if not target.exists():shutil.copyfile(r['path'],target)
   observed=file_record(target);assert(observed['size'],observed['sha256'])==(r['size'],r['sha256'])
 assert _source_snapshot(source,q['source_commit'])==before and source_closure(Path(q['sdk']))==runtime['source_closure']and {name:file_record(Path(name))for name in frozen}==frozen;write(out/'source-after.json',before);capture('after');write(out/'terminal.json',dict(execution='completed',validity='valid',training_outcome=execution['training_outcome'],completed_boundary=execution['completed_boundary'],model_revision=execution['model_revision'],normalization='tip_resistance',new_cold_training=True,initial_graph_matches_original_Count8=True,reference_amplitude_goal='CapturedPerInput',threshold_not_tuned=True,classification_performed=False,comparison_to_Count8_is_algorithm_family_not_isolated_normalization_factor=True,full_primary_archival_pending=True,scientific_verdict=None))
except BaseException as e:write(out/'failure.json',dict(error=str(e),traceback=traceback.format_exc(),scientific_verdict=None));raise
finally:
 if lease is not None and all(not(out/phase/'process/contained/request.json').exists()or inspect(out/phase/'process/contained')['all_processes_closed']for phase in ['preflight','factor-preflight','train']):registry.release(lease['token'],note='Declared cold resistance-normalization phases closed; outcome is not a recognition verdict')

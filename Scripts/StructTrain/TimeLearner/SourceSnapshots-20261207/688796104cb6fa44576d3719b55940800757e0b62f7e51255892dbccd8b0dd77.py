from pathlib import Path
from datetime import datetime,timezone
import json,os,sys,time,traceback,subprocess
c=Path(sys.argv[1]);d=json.loads((c/'queue.json').read_bytes());source=Path(d['source']);sys.path.insert(0,str(source));sys.dont_write_bytecode=True
from Scripts.StructTrain.TimeLearner.contained_process import inspect
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
from Scripts.StructTrain.TimeLearner.runtime import file_record
from Scripts.StructTrain.TimeLearner.owned_python_job import run
from Scripts.StructTrain.TimeLearner.validation import fixture_fingerprint,package_fingerprint
def write(n,v):
 p=c/n;t=p.with_name(p.name+'.new');t.write_text(json.dumps(v,indent=2,allow_nan=False)+'\n');os.replace(t,p)
try:
 from Scripts.StructTrain.TimeLearner.owned_native_job import _identity
 write('queue-owner.json',_identity(os.getpid()))
 assert file_record(c/'supervisor.py')==d['supervisor']
 assert package_fingerprint()==d['package_fingerprint']
 for key in ('native_owner','outer_owner','original_request','original_resistance_job'):
  assert file_record(Path(d[key]['path']))==d[key],key
 start=time.monotonic();base=Path(d['base']);original=Path(d['original']);controller=Path(d['controller'])
 registry=Reservations.open_existing(base/'resource-reservations.sqlite3')
 while True:
  if (c/'cancel.request').exists():raise RuntimeError('audit_queue_cancelled_without_stopping_Train')
  if time.monotonic()-start>d['maximum_wait_seconds']:raise TimeoutError('original_Train_or_resources_not_ready')
  native=inspect(Path(d['native_owner']['path']).parent);outer=inspect(Path(d['outer_owner']['path']).parent)
  assert native['binding']==d['native_binding'] and outer['binding']==d['outer_binding']
  reason='waiting_for_original_native_and_controller_closure'
  if native['all_processes_closed'] and outer['all_processes_closed']:
   p=controller/'supervisor-result.json'
   if p.exists():
    supervisor=json.loads(p.read_bytes())
    assert supervisor['reason'] is None and not supervisor['record_errors'] and supervisor['outer_closed']
    assert len(supervisor['children_closed'])==3
    terminal=json.loads((original/'terminal.json').read_bytes());process=json.loads((original/'train/process/result.json').read_bytes())
    assert terminal['execution']=='completed' and terminal['validity']=='pending_full_primary_audit'
    assert terminal['full_primary_audit_complete'] is False
    assert process['execution']=='completed' and process['all_processes_closed'] is True and process['runtime_provenance']=='loaded_files_captured'
    reserved=registry.inspect()['reserved']['slots']
    mem=int(next(s.split()[1] for s in Path('/proc/meminfo').read_text().splitlines() if s.startswith('MemAvailable:')))*1024
    if reserved==0 and mem>=16*1024**3+256*1024**2:
     write('source-closure.json',dict(observed_utc=datetime.now(timezone.utc).isoformat(),native=native,controller=outer,
       pending_terminal=file_record(original/'terminal.json'),native_process=file_record(original/'train/process/result.json'),
       supervisor=file_record(p),reserved_slots=reserved,available_physical_bytes=mem,original_outcome_unchanged=True));break
    reason='waiting_for_released_resources_after_closed_Train'
  write('queue-state.json',dict(reason=reason,observed_utc=datetime.now(timezone.utc).isoformat(),
   native_closed=native['all_processes_closed'],controller_closed=outer['all_processes_closed'],
   elapsed_wait_seconds=time.monotonic()-start,no_Train_restarted=True,scientific_verdict=None))
  time.sleep(15)
 fixture=c/'original-fixture';fixture.mkdir()
 original_job=Path(d['original_resistance_job']['path']);assert file_record(original_job)==d['original_resistance_job']
 (fixture/'job.json').write_bytes(original_job.read_bytes())
 bindings=dict(TIMELEARNER_MATCHED_COUNT_NATIVE=str(original/'train/native'),TIMELEARNER_MATCHED_COUNT_ORIGINAL=str(fixture))
 declarations={}
 for key,value in bindings.items():
  root=Path(value);actual={p for p in root.rglob('*') if p.is_file()};pattern='**/*.*';matched=set(root.glob(pattern))
  assert actual and matched==actual and all(p.is_file() and not p.is_symlink() for p in matched),'full_fixture_coverage'
  count,fingerprint=fixture_fingerprint(root,pattern);declarations[key]=dict(pattern=pattern,files=count,fingerprint=fingerprint)
 suite=dict(kind='timelearner_python_validation_suite',schema_version=1,suite_id=d['name'],package_fingerprint=d['package_fingerprint'],
  modules=['Scripts.StructTrain.TimeLearner.tests.test_closed_matched_count_training'],
  expected_test_ids=['Scripts.StructTrain.TimeLearner.tests.test_closed_matched_count_training.ClosedMatchedCountTrainingTest.test_actual_complete_primary_and_single_package_decode'],fixtures=declarations)
 write('suite.json',suite)
 request=dict(kind='timelearner_owned_python_job',schema_version=1,job_id=d['name'],worker_host=d['host'],execution_root=d['base'],tool_commit=d['source_commit'],
  limits=dict(memory_bytes=16*1024**3,tasks=128,maximum_wall_seconds=7200),
  disk=dict(minimum_free_bytes=16*1024**3,maximum_output_bytes=2*1024**3),
  operation=dict(kind='python-controller-validation',source=dict(path=str(source),commit=d['source_commit']),
   suite={k:v for k,v in file_record(c/'suite.json').items() if k!='size'},fixtures=bindings,
   fixture_byte_limits=dict(maximum_file_bytes=4*1024**3,maximum_total_bytes=16*1024**3)))
 write('request.json',request)
 for key in ('native_owner','outer_owner','original_request','original_resistance_job'):assert file_record(Path(d[key]['path']))==d[key]
 assert package_fingerprint()==d['package_fingerprint']
 write('queue-state.json',dict(reason='running_complete_primary_audit',original_Train_closed=True,scientific_verdict=None))
 code=run(c/'request.json')
 write('queue-terminal.json',dict(returncode=code,original_outcome_unchanged=True,new_Train_started=False,new_model_executed=False,scientific_verdict=None))
 if code:raise RuntimeError('original_full_primary_audit_failed_preserved')
except BaseException as error:
 write('queue-exception.json',dict(reason=str(error),traceback=traceback.format_exc(),original_Train_not_restarted=True,scientific_verdict=None));raise

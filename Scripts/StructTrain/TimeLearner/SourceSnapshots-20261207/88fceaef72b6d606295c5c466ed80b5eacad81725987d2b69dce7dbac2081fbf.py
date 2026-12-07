from pathlib import Path
import datetime,importlib.util,json,os,subprocess,sys,time,traceback
c=Path(sys.argv[1]);q=json.loads((c/'queue.json').read_bytes());b=Path(q['base']);source=Path(q['source']);sys.path.insert(0,str(source));sys.dont_write_bytecode=True
from Scripts.StructTrain.TimeLearner.owned_native_job import _identity
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
from Scripts.StructTrain.TimeLearner.runtime import file_record
from Scripts.StructTrain.TimeLearner.validation import package_fingerprint,fixture_fingerprint,preflight
from Scripts.StructTrain.TimeLearner.owned_python_job import _source_snapshot
def write(p,v):
 with p.open('x',encoding='utf-8',newline='\n')as f:json.dump(v,f,indent=2,allow_nan=False);f.write('\n')
try:
 write(c/'queue-owner.json',_identity());start=time.monotonic();registry=Reservations.open_existing(b/'resource-reservations.sqlite3')
 for key in ('previous_request','status_source','original_source','original_copy'):assert file_record(Path(q[key]['path']))==q[key]
 spec=importlib.util.spec_from_file_location('bound_original_count_status',q['status_source']['path']);module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
 while True:
  assert time.monotonic()-start<7200 and not(c/'cancel.request').exists(),'audit_queue_wait_or_cancel'
  status=module.inspect_training(Path(q['previous_request']['path']))
  if status['all_processes_closed'] and not status['supervisor_live'] and registry.inspect()['reserved']['slots']==0:
   assert status['terminal']['execution']=='completed'and status['terminal']['validity']=='pending_full_primary_audit','original_Train_not_completed_preserved'
   write(c/'original-closed-boundary.json',status);break
  pending=c/'waiting.new';pending.write_text(json.dumps(dict(utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),all_processes_closed=status['all_processes_closed'],supervisor_live=status['supervisor_live'],waiting_for='original_policy0_native_and_supervisor_closed_and_free_slot'))+'\n');os.replace(pending,c/'waiting.json');time.sleep(20)
 _source_snapshot(source,q['source_commit']);native=b/'readbacks/classic-n0-length-policy0-elder-dh3/train/native'
 bindings={'TIMELEARNER_MATCHED_COUNT_NATIVE':str(native),'TIMELEARNER_MATCHED_COUNT_ORIGINAL':str(c/'original')};fixtures={}
 for key,path in bindings.items():
  count,h=fixture_fingerprint(Path(path),'job.json');fixtures[key]=dict(pattern='job.json',files=count,fingerprint=h)
 name=q['job'];module_name='Scripts.StructTrain.TimeLearner.tests.test_closed_matched_count_training'
 suite=dict(kind='timelearner_python_validation_suite',schema_version=1,suite_id=name,package_fingerprint=package_fingerprint(),modules=[module_name],
  expected_test_ids=[module_name+'.ClosedMatchedCountTrainingTest.test_actual_complete_primary_and_single_package_decode'],fixtures=fixtures)
 preflight(suite,bindings);write(c/'suite.json',suite)
 request=dict(kind='timelearner_owned_python_job',schema_version=1,job_id=name,worker_host=os.uname().nodename,execution_root=str(b),tool_commit=q['source_commit'],
  limits=dict(memory_bytes=24*1024**3,tasks=64,maximum_wall_seconds=3600),disk=dict(minimum_free_bytes=4*1024**3,maximum_output_bytes=2*1024**3),
  operation=dict(kind='python-controller-validation',source=dict(path=str(source),commit=q['source_commit']),suite={k:v for k,v in file_record(c/'suite.json').items()if k in ('path','sha256')},fixtures=bindings))
 write(c/'request.json',request)
 env=dict(os.environ,PYTHONDONTWRITEBYTECODE='1',GIT_NO_LAZY_FETCH='1',GIT_OPTIONAL_LOCKS='0')
 with(c/'audit-stdout.log').open('xb')as stdout,(c/'audit-stderr.log').open('xb')as stderr:
  p=subprocess.run([sys.executable,'-B','-m','Scripts.StructTrain.TimeLearner.owned_python_job','run',str(c/'request.json')],cwd=source,env=env,stdout=stdout,stderr=stderr,timeout=3900)
 out=Path(q['output']);result=json.loads((out/'controller-result.json').read_bytes());closure=json.loads((out/'closure-and-reservation.json').read_bytes())
 write(c/'queue-terminal.json',dict(returncode=p.returncode,controller=result,closure=closure,no_native_execution=True,scientific_verdict=None))
 assert p.returncode==0 and closure['closure']['all_processes_closed'],'primary_audit_failed_preserved'
except BaseException as e:write(c/'queue-exception.json',dict(reason=str(e),traceback=traceback.format_exc(),no_native_restart=True,scientific_verdict=None));raise

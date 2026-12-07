from pathlib import Path
import datetime,json,os,sys,time,traceback
c=Path(sys.argv[1]);d=json.loads((c/'queue-specification.json').read_bytes());b=Path(d['base']);sdk=Path(d['sdk'])
sys.path.insert(0,str(sdk));sys.dont_write_bytecode=True
from Scripts.StructTrain.TimeLearner.owned_native_job import _identity,_same_process
from Scripts.StructTrain.TimeLearner.contained_process import inspect
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
from Scripts.StructTrain.TimeLearner.runtime import file_record
from Scripts.StructTrain.TimeLearner.linux_stopped_recognition_study import context,launch
def read(p):return json.loads(Path(p).read_bytes())
def write(p,v):
 with Path(p).open('x',encoding='utf-8',newline='\n')as f:json.dump(v,f,indent=2,allow_nan=False);f.write('\n')
def state(v):
 tmp=c/'queue-state.pending';tmp.write_text(json.dumps(v,allow_nan=False)+'\n');os.replace(tmp,c/'queue-state.json')
try:
 write(c/'queue-owner.json',_identity());begun=time.monotonic()
 assert all(file_record(Path(v['path']))==v for v in d['controlled_inputs'])
 assert file_record(c/'after-Train-queue.py')==d['worker']
 context(c/'request.json')
 prior=Path(d['primary_controls']);assert read(prior/'queue-owner.json')==d['primary_owner']
 while True:
  actual=inspect(Path(d['native_contained']));assert actual['binding']==d['native_binding']
  primary_live=_same_process(d['primary_owner'])
  dependency_live=False
  if d['dependency']is not None:
   dep=d['dependency'];assert read(Path(dep['controls'])/'queue-owner.json')==dep['owner']
   dependency_live=_same_process(dep['owner'])
  available=Reservations.read_snapshot(b/'resource-reservations.sqlite3')['available']['slots']
  state(dict(reason='waiting_for_exact_Train_full_primary_audit_and_declared_dependency',observed_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),Train_closed=actual['all_processes_closed'],primary_queue_live=primary_live,dependency_live=dependency_live,available_slots=available,elapsed_wait_seconds=time.monotonic()-begun,new_native_execution_started=False))
  if actual['all_processes_closed']and not primary_live and not dependency_live and available>0:
   assert(prior/'queue-terminal.json').is_file()or(prior/'queue-exception.json').is_file(),'primary_queue_missing_terminal'
   audit=b/'readbacks'/d['primary_job'];result=read(audit/'controller-result.json');closed=read(audit/'closure-and-reservation.json')
   assert result['execution']=='completed'and result['all_processes_closed']and closed['closure']['all_processes_closed']and read(audit/'worker/terminal.json')['operation_passed'],'full_primary_audit_failed'
   validation=read(audit/'worker/validation/result.json');assert validation['executed_tests']==1 and validation['assertion_status']=='passed'and not any(validation[k]for k in ('failures','errors','skipped'))
   if d['dependency']is not None:
    dep=Path(d['dependency']['controls']);assert(dep/'queue-terminal.json').is_file(),'dependency_not_accounted_for'
   proof=read(audit/'worker/tmp/matched-count-training-audit.json');outcome=proof['full_primary_audit']
   if outcome['training_outcome']!='budget_exhausted'or outcome['completed_boundary']is not False:
    write(c/'queue-terminal.json',dict(execution='not_dispatched',reason='different_Train_outcome_requires_corresponding_evaluation_protocol',observed_training_outcome=outcome['training_outcome'],completed_boundary=outcome['completed_boundary'],original_Train_unchanged=True,scientific_verdict=None));sys.exit(0)
   break
  assert time.monotonic()-begun<d['maximum_wait_seconds'],'observation_budget_exhausted_without_restart'
  time.sleep(15)
 assert all(file_record(Path(v['path']))==v for v in d['controlled_inputs'])
 result=launch(c/'request.json');write(c/'recognition-dispatch.json',result)
 write(c/'queue-terminal.json',dict(execution='dispatched',job=d['job'],dispatch=result,source_Train_outcome='budget_exhausted',full_primary_audit_passed=True,selected_threshold_replay_required=True,new_recognition_completed=False,original_Train_unchanged=True,scientific_verdict=None))
except BaseException as e:
 if isinstance(e,SystemExit)and e.code==0:raise
 write(c/'queue-exception.json',dict(reason=str(e),traceback=traceback.format_exc(),original_Train_not_restarted=True,recognition_not_restarted=True,scientific_verdict=None));raise

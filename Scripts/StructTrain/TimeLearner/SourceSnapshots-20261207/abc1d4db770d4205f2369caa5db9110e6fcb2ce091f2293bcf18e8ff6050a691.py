from pathlib import Path
import datetime,json,os,sys,time,traceback
c=Path(sys.argv[1]);d=json.loads((c/'queue-spec.json').read_bytes());b=Path(d['base']);actor=Path(d['actor']);sys.path.insert(0,str(actor));sys.dont_write_bytecode=True
from Scripts.StructTrain.TimeLearner.owned_native_job import _identity,_same_process
from Scripts.StructTrain.TimeLearner.owned_python_job import _source_snapshot
from Scripts.StructTrain.TimeLearner.runtime import file_record
from Scripts.StructTrain.TimeLearner.contained_process import inspect
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
from Scripts.StructTrain.TimeLearner.linux_stopped_recognition_study import context,launch
def read(p):return json.loads(Path(p).read_bytes())
def write(p,v):
 with p.open('x',encoding='utf-8',newline='\n')as f:json.dump(v,f,indent=2,allow_nan=False);f.write('\n')
def closure(root):
 root=Path(root);owner=root/'supervisor-identity.json'
 if owner.is_file()and _same_process(read(owner)):return False
 if root.is_dir():
  for p in root.iterdir():
   q=p/'process/contained'
   if p.is_dir()and(q/'request.json').exists()and not inspect(q)['all_processes_closed']:return False
  child=root/'run/process/contained'
  if(child/'request.json').exists()and not inspect(child)['all_processes_closed']:return False
 return True
try:
 write(c/'queue-owner.json',_identity());start=time.monotonic();plan=context(c/'request.json');old=Path(d['old_output']);registry=Reservations.open_existing(b/'resource-reservations.sqlite3')
 while True:
  assert time.monotonic()-start<d['maximum_wait_seconds'],'recognition_recovery_wait_budget';assert not(c/'cancel.request').exists(),'recognition_recovery_cancelled';_source_snapshot(actor,d['source_root']);assert all(file_record(Path(r['path']))==r for r in d['inputs'])
  oldlive=_same_process(d['old_owner']);oldclosed=closure(old);terminal=any((old/n).is_file()for n in ('terminal.json','exception.json'));extra=d['extra'];extralive=_same_process(extra['owner'])if extra else False;extraclosed=closure(extra['output'])if extra else True;available=registry.inspect()['reserved']['slots']==0
  state=dict(reason='waiting_for_exact_failed_preparation_and_previously_queued_holdout',observed_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),old_queue_live=oldlive,old_supervisor_and_phases_closed=oldclosed,old_terminal_present=terminal,holdout_owner_live=extralive,holdout_phases_closed=extraclosed,slot_available=available,elapsed_wait_seconds=time.monotonic()-start,new_native_started=False)
  p=c/'queue-state.pending';p.write_text(json.dumps(state)+'\n');os.replace(p,c/'queue-state.json')
  if not oldlive and oldclosed and terminal and not extralive and extraclosed and available:break
  time.sleep(15)
 if(old/'terminal.json').is_file()and read(old/'terminal.json').get('execution')=='completed':
  write(c/'queue-terminal.json',dict(execution='not_dispatched',reason='previous_recognition_already_completed',original_Train_unchanged=True));sys.exit(0)
 error=old/'baseline-prepare/process/contained/stderr.log';assert error.is_file()and d['old_error_must_contain']in error.read_text(),'different_failure_requires_fresh_diagnosis'
 assert not(b/'readbacks'/(d['old_job']+'-baseline')/'native').exists(),'old_native_already_started_no_duplicate_evaluation'
 audit=Path(plan['spec']['source_audit_job']);validation=read(audit/'worker/validation/result.json');assert read(audit/'controller-result.json')['all_processes_closed']and read(audit/'worker/terminal.json')['operation_passed']and validation['executed_tests']==1 and validation['assertion_status']=='passed'and not any(validation[k]for k in ('failures','errors','skipped'))
 outcome=read(audit/'worker/tmp/matched-count-training-audit.json')['full_primary_audit'];assert outcome['training_outcome']=='budget_exhausted'and outcome['completed_boundary']is False
 write(c/'confirmed_previous_failure.json',dict(error=file_record(error),old_queue_identity=d['old_owner'],original_primary_audit=file_record(audit/'worker/validation/result.json'),no_old_native_evaluation=True,original_Train_unchanged=True))
 result=launch(c/'request.json');write(c/'recognition-dispatch.json',result);write(c/'queue-terminal.json',dict(execution='dispatched',dispatch=result,original_Train_not_restarted=True,scientific_verdict=None))
except BaseException as error:
 if isinstance(error,SystemExit)and error.code==0:raise
 write(c/'queue-exception.json',dict(reason=str(error),traceback=traceback.format_exc(),original_Train_not_restarted=True,scientific_verdict=None));raise

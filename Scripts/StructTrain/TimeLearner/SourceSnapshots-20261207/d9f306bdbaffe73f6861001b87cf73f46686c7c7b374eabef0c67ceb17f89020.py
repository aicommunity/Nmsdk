from pathlib import Path
import sys,json,time,traceback,datetime,subprocess
c=Path(sys.argv[1]);spec=json.loads((c/'queue-specification.json').read_bytes());b=c.parents[1];out=Path(spec['output']);source=Path(spec['source']);sys.path.insert(0,str(source));sys.dont_write_bytecode=True
from Scripts.StructTrain.TimeLearner.owned_native_job import _identity,_same_process,status
from Scripts.StructTrain.TimeLearner.contained_process import inspect
from Scripts.StructTrain.TimeLearner.runtime import file_record
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
from Scripts.StructTrain.TimeLearner.linux_count_training import context,launch
from Scripts.StructTrain.TimeLearner.external_archive import _root,store

def read(p):return json.loads(p.read_bytes())
def write(p,v):
 with p.open('x',encoding='utf-8',newline='\n')as f:json.dump(v,f,indent=2,allow_nan=False);f.write('\n')
def guard():
 assert all(file_record(c/n)==r for n,r in spec['frozen_inputs'].items())
 prior=b/'requests'/spec['prior_job'];assert all(file_record(prior/n)==r for n,r in spec['prior_controls'].items())
def git(*args):return subprocess.check_output(['git','-c','maintenance.auto=false','-c','gc.auto=0','-C',str(c),*args],stderr=subprocess.PIPE,timeout=60).decode().strip()
try:
 write(out/'owner.json',_identity());registry=Reservations.open_existing(b/'resource-reservations.sqlite3');begun=time.monotonic();prior_output=b/'readbacks'/spec['prior_job'];prior_controller=b/'readbacks'/(spec['prior_job']+'-controller')
 write(out/'waiting.json',dict(waiting_for='same policy4 Train execution and exact-owned descendants to close, then available declared worker resources',native_train_not_started=True,scientific_verdict=None))
 while True:
  guard();assert not(out/'cancel.request').exists(),'policy0_queue_cancelled';assert time.monotonic()-begun<spec['maximum_wait_seconds'],'policy0_wait_budget_exhausted_without_restart'
  if(prior_output/'exception.json').is_file():raise RuntimeError('policy4_failed_preserved_without_restart; inspect failure before paired control')
  if(prior_output/'terminal.json').is_file():
   terminal=read(prior_output/'terminal.json');assert terminal['execution']=='completed'and terminal['validity']=='pending_full_primary_audit','policy4_native_execution_not_completed'
   owner=status(prior_controller)
   if not owner['supervisor_live']and owner.get('outer')and owner['outer']['all_processes_closed']and owner.get('result',{}).get('outer_closed'):
    assert all(inspect(p.parent)['all_processes_closed']for p in prior_output.rglob('owned-unit.json'))
    if registry.inspect()['reserved']['slots']==0:
     plan=context(c/'request.json');break
  time.sleep(20)
 guard();binding=read(c/'paired-binding.json');assert plan['job']==read(c/'input/declared-policy0.json')
 write(c/'launch-boundary.json',dict(prior_native_terminal=file_record(prior_output/'terminal.json'),prior_execution_completed=True,prior_full_primary_audit_complete=False,prior_source_training_outcome=terminal['training_outcome'],all_prior_descendants_closed=True,comparison=binding,calibration_performed=False,training_control_native_admission_still_required=True,observed_utc=datetime.datetime.now(datetime.timezone.utc).isoformat()))
 git('add','--','launch-boundary.json');git('commit','-qm','Bind closed policy4 execution before paired policy0 cold Train');git('bundle','create',str(c/'ready-controls.bundle'),'--all');archive=_root('/mnt/nmsdk-structtrain-archive');write(out/'ready-controls.json',dict(commit=git('rev-parse','HEAD'),bundle=store(c/'ready-controls.bundle',archive)))
 dispatch=launch(c/'request.json');write(out/'training-dispatch.json',dispatch);write(out/'terminal.json',dict(execution='dispatched',policy=0,training_outcome_not_yet_known=True,full_primary_audits_pending_for_both_models=True,training_dispatch=dispatch,scientific_verdict=None))
except BaseException as e:write(out/'exception.json',dict(reason=str(e),traceback=traceback.format_exc(),models_not_restarted=True,scientific_verdict=None));raise

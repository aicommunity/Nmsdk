from pathlib import Path
import json, os, sys, time, traceback
c=Path(sys.argv[1]); d=json.loads((c/'specification.json').read_bytes()); b=Path(d['base']); actor=Path(d['actor']); out=Path(d['output'])
sys.path.insert(0,str(actor)); sys.dont_write_bytecode=True
from Scripts.StructTrain.TimeLearner.owned_python_job import run as prepare, _source_snapshot
from Scripts.StructTrain.TimeLearner.owned_native_job import launch, status, _identity
from Scripts.StructTrain.TimeLearner.runtime import file_record
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
def read(p): return json.loads(Path(p).read_bytes())
def write(p,v):
 with Path(p).open('x',encoding='utf-8',newline='\n') as f:json.dump(v,f,indent=2,allow_nan=False);f.write('\n')
try:
 write(out/'owner.json',_identity())
 _source_snapshot(actor,d['tool_commit'])
 assert all(file_record(Path(r['path']))==r for r in d['controlled_inputs'])
 assert Reservations.open_existing(b/'resource-reservations.sqlite3').inspect()['reserved']['slots']==0
 code=prepare(c/'canonical-request.json');write(out/'canonical-returncode.json',dict(returncode=code))
 assert code==0,'canonical_preparation_failed'
 p=Path(d['prepared']); canonical=read(p/'same-SDK-validation.json')
 assert len(canonical['selected_ids'])==213 and canonical['source_closure']['root']['head']==d['source_commit']
 assert Reservations.open_existing(b/'resource-reservations.sqlite3').inspect()['reserved']['slots']==0
 request=p/'owned-native-request.json'; assert launch(request)==0,'SDK_launch_failed'
 controller=b/'readbacks'/(Path(d['native_output']).name+'-controller')
 write(out/'native-launch.json',dict(controller=str(controller),request=file_record(request),source_commit=d['source_commit'],selected_tests=213,scientific_verdict=None))
 begun=time.monotonic()
 while True:
  current=status(controller)
  if not current['supervisor_live']:
   assert current['outer'] and current['outer']['all_processes_closed'] and current['result'] and current['result']['outer_closed'],'SDK_closure_unproven'
   terminal=read(Path(d['native_output'])/'terminal.json')
   assert terminal['built'] and terminal['job_validation_passed'] and terminal['cohort_assertions_passed'],'SDK_validation_failed'
   assert terminal['expected_cpp_cases']==terminal['audited_completed_cpp_cases']==terminal['actual_audited_assertion_passed_cpp_cases']==213
   assert not terminal['actual_audited_failed_cpp_ids'] and not terminal['heartbeat_errors'] and not terminal['final_capture_errors']
   assert current['result']['reason'] is None and not current['result']['record_errors']
   assert Reservations.open_existing(b/'resource-reservations.sqlite3').inspect()['reserved']['slots']==0
   write(out/'terminal.json',dict(execution='completed',SDK_validated=True,selected_tests=213,terminal=file_record(Path(d['native_output'])/'terminal.json'),source_commit=d['source_commit'],scientific_verdict=None,new_Train_started=False))
   break
  assert time.monotonic()-begun<27000,'SDK_supervisor_observation_budget_exhausted_without_restart'
  time.sleep(15)
except BaseException as e:
 write(out/'exception.json',dict(reason=str(e),traceback=traceback.format_exc(),restart_performed=False,scientific_verdict=None));raise

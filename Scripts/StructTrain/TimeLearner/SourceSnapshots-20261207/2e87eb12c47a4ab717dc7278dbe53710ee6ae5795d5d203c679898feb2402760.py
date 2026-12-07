from pathlib import Path
import datetime,json,os,sys,time,threading,traceback
c=Path(sys.argv[1]);b=c.parents[1];source=b/'source-n0-length-full-sdk-elder-ax22';out=b/'readbacks'/c.name
sys.path.insert(0,str(source));sys.dont_write_bytecode=True
from Scripts.StructTrain.TimeLearner.owned_native_job import _identity,_same_process,status
from Scripts.StructTrain.TimeLearner.runtime import file_record
from Scripts.StructTrain.TimeLearner.native_gate import run_native_gate
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
from Scripts.StructTrain.TimeLearner.contained_process import inspect
def read(p):return json.loads(p.read_bytes())
def write(p,v):
 with p.open('x',encoding='utf-8',newline='\n')as f:json.dump(v,f,indent=2,allow_nan=False);f.write('\n')
lease=None;thread=None;stop=threading.Event();errors=[]
try:
 write(out/'owner.json',_identity());started=time.monotonic();predecessor=b/'readbacks/n0-length-full-sdk-elder-ax35';native=b/'readbacks/s07-n0-length-full-sdk-elder-ax35';controller=b/'readbacks/s07-n0-length-full-sdk-elder-ax35-controller'
 write(out/'waiting.json',dict(predecessor=str(predecessor),maximum_wait_seconds=28800,scientific_verdict=None))
 while True:
  assert not(out/'cancel.request').exists(),'codec_queue_cancelled'
  assert time.monotonic()-started<28800,'codec_queue_observation_budget_exhausted_without_restart'
  assert not(predecessor/'exception.json').exists(),'predecessor_SDK_failed'
  if(predecessor/'terminal.json').is_file():
   done=read(predecessor/'terminal.json');assert done['execution']=='completed'and done['SDK_validated']and done['selected_tests']==114
   state=status(controller)
   if not _same_process(read(predecessor/'owner.json')) and not state['supervisor_live']:
    assert state['outer']['all_processes_closed']and state['result']['outer_closed'],'SDK_group_not_closed'
    actual=read(native/'terminal.json');assert actual['built']and actual['job_validation_passed']and actual['cohort_assertions_passed']
    assert actual['expected_cpp_cases']==actual['audited_completed_cpp_cases']==actual['actual_audited_assertion_passed_cpp_cases']==114
    assert not actual['actual_audited_failed_cpp_ids']and not actual['heartbeat_errors']and not actual['final_capture_errors']
    registry=Reservations.open_existing(b/'resource-reservations.sqlite3')
    if registry.inspect()['reserved']['slots']==0:break
  time.sleep(15)
 runtime=native/'measured-count-full-native114-runtime.json';manifest=read(runtime)
 assert manifest['source_closure']['root']['head']=='49c4f08cc4cbc4675ce3e6dba160b931ab18d556'
 assert manifest['source_closure']['Libraries/Nmsdk-PulseLib']['head']=='f52713ce3d807c9a0abd8655caff82daba400519'
 spec=dict(kind='timelearner_native_test_gate',schema_version=3,runtime_manifest=str(runtime),source_root=str(source),expected_test_ids=['CandidateWindowCold7/N0LengthNeighborhoodSurvivesEveryBaseAndLegacyOmitsIt','CandidateWindowRuntime2/N0LengthPolicyRoundtripsWithoutAColdConfiguration'],maximum_wall_seconds=300,asan_options='',cooperative_runtime_capture=True,process_limits=dict(memory_bytes=2*1024**3,tasks=64))
 write(out/'gate-specification.json',spec)
 lease=registry.reserve(c.name,[dict(path=str(source),access='read'),dict(path=str(Path(manifest['executable']['path']).parent),access='read'),dict(path=str(out),access='write')],ttl_seconds=120,demands=dict(slots=1,memory_bytes=2*1024**3,disk_bytes=64*1024**2));write(out/'reservation.json',lease)
 def heartbeat():
  while not stop.wait(10):
   try:registry.heartbeat(lease['token'],ttl_seconds=120);registry.validate_paths(lease['token'])
   except BaseException as e:errors.append(str(e));return
 thread=threading.Thread(target=heartbeat);thread.start()
 result=run_native_gate(out/'gate-specification.json',out/'gate')
 assert inspect(out/'gate/process/contained')['all_processes_closed'],'codec_native_descendants_remaining'
 assert result['execution']=='completed'and result['validity']=='valid'and result['assertion_status']=='passed','codec_actual_assertions_failed'
 assert result['inventory']['expected']==result['inventory']['observed']==2 and not result['inventory']['failed_test_ids']
 assert not errors,'codec_reservation_heartbeat_failed'
 write(out/'terminal.json',dict(execution='completed',actual_native_tests_passed=2,gate_result=file_record(out/'gate/result.json'),SDK114_terminal=file_record(native/'terminal.json'),source_root='49c4f08cc4cbc4675ce3e6dba160b931ab18d556',PulseLib='f52713ce3d807c9a0abd8655caff82daba400519',all_processes_closed=True,physical_Train_started=False,scientific_verdict=None))
except BaseException as e:
 write(out/'exception.json',dict(reason=str(e),traceback=traceback.format_exc(),restart_performed=False,scientific_verdict=None));raise
finally:
 stop.set()
 if thread is not None:thread.join(timeout=15)
 if lease is not None:
  marker=out/'gate/process/contained/owned-unit.json'
  if not marker.exists()or inspect(marker.parent)['all_processes_closed']:
   registry.release(lease['token'],note='codec queue reached verified native closure')

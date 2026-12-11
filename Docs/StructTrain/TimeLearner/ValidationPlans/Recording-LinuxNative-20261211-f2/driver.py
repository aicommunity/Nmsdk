import os,sys,json,shutil,threading,traceback
from pathlib import Path
control=Path(__file__).resolve().parent;q=json.loads((control/'request.json').read_bytes())
base=Path('/home/user/Nmsdk-experiments');sdk=Path(q['sdk_root']);source=sdk/'source';out=base/'readbacks'/q['job_id']
assert not out.exists() and json.loads((sdk/'terminal.json').read_bytes())['full_sdk_built']
sys.path.insert(0,str(source))
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
from Scripts.StructTrain.TimeLearner.runtime import file_record,source_closure,snapshot,applied_loader_environment
from Scripts.StructTrain.TimeLearner.contained_runner import execute
from Scripts.StructTrain.TimeLearner.contained_process import inspect,stop as stop_native
from Scripts.StructTrain.TimeLearner.native_gate import audit_junit,_environment
from Scripts.StructTrain.TimeLearner.gtest_full_names import filter_argument
from Scripts.StructTrain.TimeLearner.native_test_environment import ARTIFACT_ENVIRONMENT
from Scripts.StructTrain.TimeLearner.owned_python_job import _allocated_output_bytes
from Scripts.StructTrain.TimeLearner.process_runner import verify_runtime
assert file_record(Path(__file__))['sha256']==q['driver_sha256']
assert os.sched_getaffinity(0)==set(q['scheduling']['cpu_affinity']) and os.getpriority(os.PRIO_PROCESS,0)==q['scheduling']['nice']
assert shutil.disk_usage(base).free>=q['minimum_free_bytes']+q['maximum_new_bytes']
assert inspect(base/'controls'/sdk.name/'process')['all_processes_closed']
registry=Reservations.open_existing(base/'resource-reservations.sqlite3')
demands=dict(slots=1,memory_bytes=3*1024**3,disk_bytes=q['maximum_new_bytes'])
options={}
if registry.managed_units:
 demands['tasks']=96;options['controller_directory']=control/'process'
lease=registry.reserve(q['job_id'],[dict(path=str(p),access=a) for p,a in ((sdk,'read'),(Path(q['loader_library_path']).parents[2],'read'),(control,'read'),(out,'write'))],
 ttl_seconds=7200,demands=demands,**options)
end=threading.Event();errors=[];accepted=False
def write(name,value):
 with (out/name).open('x') as stream:json.dump(value,stream,indent=2);stream.write('\n')
def budget(_=None):
 assert not errors,errors
 assert _allocated_output_bytes(out)<q['maximum_new_bytes'],'native_output_budget'
 assert shutil.disk_usage(base).free>=q['minimum_free_bytes'],'native_disk_floor'
def heartbeat():
 while not end.wait(3):
  try:registry.heartbeat(lease['token'],ttl_seconds=7200);budget()
  except BaseException as error:
   errors.append(str(error))
   path=out/'process/contained'
   if (path/'request.json').exists():stop_native(path)
   return
try:
 out.mkdir();write('reservation.json',lease);thread=threading.Thread(target=heartbeat,daemon=True);thread.start()
 before=source_closure(source);assert before['root']['head']==q['source_commit']
 exes=json.loads((sdk/'executables.json').read_bytes())
 executable=Path(exes['Test_PulseLib_StorageComponents']['executable']['path'])
 assert file_record(executable)==exes['Test_PulseLib_StorageComponents']['executable']
 inis=list((sdk/'runtime').rglob('NeuroModelerConsole.ini'));assert len(inis)==1
 os.environ['LD_LIBRARY_PATH']=q['loader_library_path']
 manifest=snapshot(source,executable,inis[0],sdk/'build/CMakeCache.txt');write('runtime.json',manifest)
 artifact=out/'test-artifacts';artifact.mkdir()
 environment={name:None for name in ARTIFACT_ENVIRONMENT}
 environment.update(TIMELEARNER_EXECUTION_OUTPUT=str(out/'native'),TIMELEARNER_COMPOSITE_OUTPUT=str(out/'native-composite'),
  TIMELEARNER_ARCHIVE_TEST_DIR=str(artifact),TIMELEARNER_COMPAT_BASELINE=None,TIMELEARNER_COMPAT_CHILD=None,
  TIMELEARNER_ARCHIVE_CHILD_INPUT=None,TIMELEARNER_ARCHIVE_CHILD_OUTPUT=None,ASAN_OPTIONS='')
 arguments=[filter_argument(q['expected_test_ids']),'--gtest_output=xml:'+str(out/'native.xml')]
 write('command.json',dict(arguments=arguments,scheduling=q['scheduling']))
 with applied_loader_environment(manifest),_environment(environment):
  result=execute(manifest,arguments,executable.parent,out/'process',q['maximum_wall_seconds'],
   memory_bytes=2*1024**3,tasks=64,cooperative_capture=True,scheduling=q['scheduling'],monitor=budget,
   managed_reservation=(registry,lease['token']) if registry.managed_units else None)
 write('process-result.json',result)
 assert result['schema_version']==2 and result['ownership_scope']=='bound_cgroup' and result['execution']=='completed' and result['returncode']==0 and result['all_processes_closed'] and result['runtime_provenance']=='loaded_files_captured'
 inventory=audit_junit(out/'native.xml',q['expected_test_ids'],full_names=True)
 assert inventory['assertion_status']=='passed'
 verify_runtime(manifest)
 assert source_closure(source)==before and file_record(Path(__file__))['sha256']==q['driver_sha256']
 budget();write('inventory.json',inventory);accepted=True
except BaseException as error:
 if out.exists():write('failure.json',dict(reason=str(error),traceback=traceback.format_exc()))
 raise
finally:
 end.set()
 if 'thread' in globals():thread.join(timeout=10)
 path=out/'process/contained'
 closed=not (path/'request.json').exists() or inspect(path)['all_processes_closed']
 if out.exists():write('terminal.json',dict(execution='completed' if accepted else 'failed',testsRun=len(q['expected_test_ids']) if accepted else None,
  all_native_processes_closed=closed,full_R1_R4_acceptance=False,scientific_verdict=None))
 if closed:registry.release(lease['token'],note='Owned recording native test unit closed')

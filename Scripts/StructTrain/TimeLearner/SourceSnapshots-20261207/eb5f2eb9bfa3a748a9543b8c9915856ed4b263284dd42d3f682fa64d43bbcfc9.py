from pathlib import Path
import json,os,sys,traceback
sys.dont_write_bytecode=True;c=Path(__file__).resolve().parent;q=json.loads((c/'request.json').read_bytes());p=Path(q['output']);p.mkdir();sys.path.insert(0,q['actor']);os.environ['PYTHONPATH']=q['actor'];os.environ['PYTHONDONTWRITEBYTECODE']='1'
def write(path,row):
 with path.open('x',encoding='utf8',newline='\n')as f:json.dump(row,f,indent=2);f.write('\n')
try:
 write(p/'owner.json',dict(pid=os.getpid(),start_ticks=Path('/proc/self/stat').read_text().rsplit(')',1)[1].split()[19],boot_id=Path('/proc/sys/kernel/random/boot_id').read_text().strip()))
 from Scripts.StructTrain.TimeLearner.runtime import file_record,resolved_libraries,runtime_content_identity,digest_json
 from Scripts.StructTrain.TimeLearner.contained_runner import execute
 executable=Path(sys.executable).resolve();runtime=dict(schema_version=2,source_closure=dict(kind='actual_external_disk_and_managed_unit_controls',root=q['actor_commit']),executable=file_record(executable),app_ini=file_record(c/'request.json'),compiler=file_record(executable),resolved_libraries=resolved_libraries(executable),loaded_process_files=None,loader_environment={},build_flags=dict(role='actual infrastructure controls, no neuron model'))
 runtime['runtime_identity']=runtime_content_identity(runtime);runtime['runtime_fingerprint']=digest_json(runtime['runtime_identity']);write(p/'runtime.json',runtime)
 os.environ['TIMELEARNER_MANAGED_RESERVATION_OUTPUT']=str(p/'managed-fixtures')
 os.environ['TIMELEARNER_TEST_CONTROLLER_DIRECTORY']=str(p/'process/contained')
 os.environ['TIMELEARNER_LEGACY_RESERVATIONS_SOURCE']=q['legacy_source']
 result=execute(runtime,['-B',str(c/'tests.py'),str(c/'request.json')],Path(q['actor']),p/'process',900,memory_bytes=256*1024**2,tasks=128,cooperative_capture=False)
 write(p/'process-result.json',result);assert result['returncode']==0 and result['all_processes_closed']
 proof=json.loads((p/'tests.json').read_bytes());assert proof['skipped']==proof['errors']==proof['failures']==0
 write(p/'terminal.json',dict(execution='completed',validity='valid',actor=q['actor'],actor_commit=q['actor_commit'],**proof,scientific_or_native_SDK_admission=False))
except BaseException as e:write(p/'failure.json',dict(error=str(e),traceback=traceback.format_exc()));raise

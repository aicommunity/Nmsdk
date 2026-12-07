from pathlib import Path
import json,os,shutil,sys,traceback
sys.dont_write_bytecode=True;c=Path(__file__).resolve().parent;q=json.loads((c/'request.json').read_bytes());out=Path(q['output']);out.mkdir();log=(out/'worker.log').open('x',buffering=1);sys.stdout=log;sys.stderr=log
def write(p,v):
 with p.open('x',encoding='utf8',newline='\n')as f:json.dump(v,f,indent=2,allow_nan=False);f.write('\n')
lease=registry=None;child=None
try:
 write(out/'owner.json',dict(pid=os.getpid(),start_ticks=Path('/proc/self/stat').read_text().rsplit(')',1)[1].split()[19],boot_id=Path('/proc/sys/kernel/random/boot_id').read_text().strip()))
 sys.path.insert(0,str(c));from prepare_actor import prepare_actor
 actor=prepare_actor(q['actor'],q['transport']);write(out/'actor.json',actor);assert actor['commit']==q['source_commit'];source=Path(q['actor']);sys.path.insert(0,str(source))
 from Scripts.StructTrain.TimeLearner.runtime import file_record,resolved_libraries,runtime_content_identity,digest_json
 from Scripts.StructTrain.TimeLearner.owned_python_job import _source_snapshot
 from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
 from Scripts.StructTrain.TimeLearner.contained_runner import execute
 from Scripts.StructTrain.TimeLearner.contained_process import inspect
 assert file_record(source/'Scripts/StructTrain/TimeLearner/native_calibration_worker.py')['sha256']==q['production_module_sha256']
 before=_source_snapshot(source,q['source_commit']);write(out/'source-before.json',before)
 registry=Reservations.open_existing(Path('/home/user/timelearner-refactor/resource-reservations.sqlite3'));lease=registry.reserve('primary-records-regression-fr1143',[dict(path=str(p),access=a)for p,a in[(source,'read'),(c,'read'),(out,'write')]],ttl_seconds=3600,demands=dict(slots=1,memory_bytes=2*1024**3,disk_bytes=64*1024**2));write(out/'reservation.json',lease);assert shutil.disk_usage(out).free>4*1024**3
 executable=Path(sys.executable).resolve();runtime=dict(schema_version=2,source_closure=dict(kind='owned_python_metadata_projection',tool_root=q['source_commit'],SDK_source_verified=False),executable=file_record(executable),app_ini=file_record(c/'request.json'),compiler=file_record(executable),resolved_libraries=resolved_libraries(executable),loaded_process_files=None,loader_environment={},build_flags=dict(role='eight unconditional primary-record regression cases',legacy_compiler_field_is_Python=True));runtime['runtime_identity']=runtime_content_identity(runtime);runtime['runtime_fingerprint']=digest_json(runtime['runtime_identity']);write(out/'runtime.json',runtime)
 temporary=out/'temporary';temporary.mkdir();os.environ['TMPDIR']=str(temporary);child=out/'tests-process/contained'
 result=execute(runtime,['-B',str(c/'test-runner.py')],source,out/'tests-process',1800,memory_bytes=512*1024**2,tasks=128);write(out/'tests-result.json',result);assert result['execution']=='completed'and result['all_processes_closed']
 strict=json.loads((out/'strict-test-result.json').read_bytes());assert strict==dict(testsRun=8,skipped=0,errors=0,failures=0)
 assert _source_snapshot(source,q['source_commit'])==before;write(out/'source-after.json',before);write(out/'terminal.json',dict(execution='completed',validity='valid',strict_tests=strict,production_source_commit=q['source_commit'],test_upstream_commit=q['test_upstream_commit'],full_legacy_corpus_regressions_completed=False,new_Train=False,scientific_verdict=None))
except BaseException as e:
 write(out/'failure.json',dict(error=str(e),traceback=traceback.format_exc(),scientific_verdict=None));raise
finally:
 if lease is not None and (child is None or not(child/'request.json').exists()or inspect(child)['all_processes_closed']):registry.release(lease['token'],note='Eight mandatory non-skipped primary record checks closed; legacy corpus coverage remains separate')

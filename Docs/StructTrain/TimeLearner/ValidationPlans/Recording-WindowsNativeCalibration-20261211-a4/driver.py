import sys,os,json,gzip,hashlib,shutil,traceback
from pathlib import Path
control=Path(__file__).resolve().parent;q=json.loads((control/'request.json').read_bytes())
sdk=Path(q['sdk_root']);source=sdk/'source';runtime=sdk/'runtime';out=Path(q['output'])
assert not out.exists() and not out.is_relative_to(sdk)
admission=Path(q['sdk_admission_root'])
for name,sha in q['sdk_admission_hashes'].items():assert hashlib.sha256((admission/name).read_bytes()).hexdigest()==sha
build_terminal=json.loads((admission/'terminal.json').read_bytes())
assert json.loads((admission/'verification.json').read_bytes())['source_commit']==q['source_commit']
assert json.loads((admission/'process-result.json').read_bytes())['all_processes_closed']
assert build_terminal['execution']=='completed' and build_terminal['full_sdk_built']
assert json.loads((sdk/'readback/build-result.json').read_bytes())['all_processes_closed']
sys.path.insert(0,str(source))
from Scripts.StructTrain.TimeLearner.runtime import source_closure,file_record,build_flags,runtime_content_identity,digest_json
from Scripts.StructTrain.TimeLearner.native_gate import run_native_gate
import Scripts.StructTrain.TimeLearner.windows_process as backend
assert file_record(Path(__file__))['sha256']==q['driver_sha256']
for record in q['extra_libraries']:assert file_record(Path(record['path']))==record
assert file_record(Path(q['metadata_git']['path']))==q['metadata_git']
assert shutil.disk_usage(out.parent).free>=q['minimum_free_bytes']+q['maximum_new_bytes']
before=source_closure(source);assert before['root']['head']==q['source_commit']
with gzip.open(admission/'runtime-files.json.gz','rb') as stream:expected=json.load(stream)
def inventory(root):
 result={}
 for parent,dirs,files in os.walk(root):
  dirs[:]=[d for d in dirs if d!='.git']
  for name in dirs+files:
   p=Path(parent)/name;assert not p.is_symlink() and not p.is_junction()
  for name in files:
   if name=='.git':continue
   p=Path(parent)/name;record=file_record(p)
   result[p.relative_to(root).as_posix()]=dict(bytes=record['size'],sha256=record['sha256'])
 return result
assert inventory(runtime)==expected
out.mkdir();accepted=False
def write(name,value):
 with (out/name).open('x',encoding='utf-8',newline='\n') as stream:json.dump(value,stream,indent=2);stream.write('\n')
try:
 executables=list(runtime.rglob('Test_PulseLib_StorageComponents.exe'));assert len(executables)==1
 inis=list(runtime.rglob('NeuroModelerConsole.ini'));assert len(inis)==1
 profile=build_flags(sdk/'build/CMakeCache.txt');back=file_record(Path(backend.__file__))
 build_q=json.loads((control.parent/'windows-sdk-a8/request.json').read_bytes())
 compiler=build_q['tools']['compiler'];assert file_record(Path(compiler['path']))==compiler
 profile.update(role='isolated_recording_windows_native_validation',windows_backend_sha256=back['sha256'])
 profile['sdk_admission_sha256']=q['sdk_admission_hashes']['verification.json']
 profile['metadata_git']=q['metadata_git']
 manifest=dict(schema_version=2,windows_source_root=str(source),source_closure=before,
  executable=file_record(executables[0]),app_ini=file_record(inis[0]),compiler=compiler,build_flags=profile,
  resolved_libraries=[file_record(runtime/p) for p in sorted(expected) if p.lower().endswith('.dll')]+q['extra_libraries'],
  loaded_process_files=None,windows_backend=back,
  loader_environment=q['loader_environment'])
 manifest['runtime_identity']=runtime_content_identity(manifest);manifest['runtime_fingerprint']=digest_json(manifest['runtime_identity'])
 write('runtime.json',manifest)
 gate=dict(kind='timelearner_native_test_gate',schema_version=7,runtime_manifest=str(out/'runtime.json'),
  source_root=str(source),expected_test_ids=q['expected_test_ids'],maximum_wall_seconds=q['maximum_wall_seconds'],
  asan_options='',cooperative_runtime_capture=True,
  process_limits=dict(memory_bytes=q['memory_bytes'],maximum_processes=q['maximum_processes']),
  worker_lock='C:/nmrec-windows/locks/native.lock',artifact_directories={'TIMELEARNER_ARCHIVE_TEST_DIR':'native-artifacts'})
 write('specification.json',gate)
 result=run_native_gate(out/'specification.json',out/'gate')
 assert result['execution']=='completed' and result['validity']=='valid' and result['assertion_status']=='passed'
 assert sum(p.stat().st_size for p in out.rglob('*') if p.is_file())<=q['maximum_new_bytes']
 assert shutil.disk_usage(out.parent).free>=q['minimum_free_bytes']
 assert inventory(runtime)==expected and source_closure(source)==before
 assert file_record(Path(__file__))['sha256']==q['driver_sha256']
 write('result.json',result);accepted=True
except BaseException as error:
 write('failure.json',dict(reason=str(error),traceback=traceback.format_exc()));raise
finally:
 write('terminal.json',dict(execution='completed' if accepted else 'failed',testsRun=len(q['expected_test_ids']) if accepted else None,
  full_R1_R4_acceptance=False,scientific_verdict=None))

from pathlib import Path
import os,sys,json,time,subprocess,traceback,shutil
sys.dont_write_bytecode=True;source=Path('/home/user/Nmsdk');sys.path.insert(0,str(source));controls=Path(__file__).resolve().parent;spec=json.loads((controls/'request.json').read_bytes());out=Path(spec['output']);out.mkdir();log=(out/'worker.log').open('x',buffering=1);sys.stdout=log;sys.stderr=log
from Scripts.StructTrain.TimeLearner.runtime import file_record,source_closure,applied_loader_environment
from Scripts.StructTrain.TimeLearner.native_gate import run_native_gate
from Scripts.StructTrain.TimeLearner.portable_primary import create_native_bundle
from Scripts.StructTrain.TimeLearner.owned_python_job import _source_snapshot
from Scripts.StructTrain.TimeLearner.contained_process import inspect
def load(p):return json.loads(p.read_bytes())
def write(p,v):
 with p.open('x')as f:json.dump(v,f,indent=2,allow_nan=False);f.write(chr(10))
def live(z):
 try:return Path('/proc/sys/kernel/random/boot_id').read_text().strip()==z['boot_id']and Path('/proc',str(z['pid']),'stat').read_text().rsplit(')',1)[1].split()[19]==z['start_ticks']
 except OSError:return False
try:
 write(out/'owner.json',dict(pid=os.getpid(),start_ticks=Path('/proc/self/stat').read_text().rsplit(')',1)[1].split()[19],boot_id=Path('/proc/sys/kernel/random/boot_id').read_text().strip(),invocation_id=os.environ.get('INVOCATION_ID')))
 original=Path(spec['original']);old_owner=load(original/'owner.json');deadline=time.monotonic()+21600
 while live(old_owner):
  assert time.monotonic()<deadline,'original_matrix_did_not_close';time.sleep(20)
 for phase in ['search','lifecycle','recognition']:assert inspect(original/phase/'process/contained')['all_processes_closed']
 original_junit=file_record(original/'recognition/native.xml');assert original_junit['sha256']==spec['original_JUnit_sha256'];result=load(original/'recognition-result.json');assert result['inventory']['failed_test_ids']==spec['expected_test_ids'];assert not load(original/'suite-outcomes.json')['all_assertions_passed']
 before=_source_snapshot(source,spec['source_commit']);write(out/'source-before.json',before);runtime=load(original/'runtime.json');assert source_closure(source)==runtime['source_closure'];write(out/'runtime.json',runtime);results=[]
 for index,name in enumerate(spec['expected_test_ids']):
  assert shutil.disk_usage('/').free>=spec['minimum_free_bytes']+spec['maximum_output_bytes'];leaf='case-'+str(index).zfill(2);gate=dict(kind='timelearner_native_test_gate',schema_version=6,runtime_manifest=str(out/'runtime.json'),source_root=str(source),expected_test_ids=[name],maximum_wall_seconds=1800,asan_options='',cooperative_runtime_capture=True,process_limits=dict(memory_bytes=8*1024**3,tasks=128),data_inputs=[],artifact_directories={'TIMELEARNER_PROFILE_TEST_DIR':'profiles','TIMELEARNER_PROBE_OUTPUT':'probes','TIMELEARNER_ARCHIVE_TEST_DIR':'archives'})
  path=out/(leaf+'-gate.json');write(path,gate)
  with applied_loader_environment(runtime):r=run_native_gate(path,out/leaf)
  write(out/(leaf+'-result.json'),r);assert r['validity']=='valid'and inspect(out/leaf/'process/contained')['all_processes_closed'];results.append(dict(test_id=name,leaf=leaf,result=r));write(out/('progress-'+str(index).zfill(2)+'.json'),results)
 assert _source_snapshot(source,spec['source_commit'])==before;write(out/'outcomes.json',dict(expected=len(results),observed=len(results),results=results,all_assertions_passed=all(r['result']['assertion_status']=='passed'for r in results),original_combined_invocation_failed=True,original_binary_unchanged=True,scientific_verdict=None))
 files={p.relative_to(out).as_posix():p for p in out.rglob('*')if p.is_file()and not p.is_symlink()and p!=out/'worker.log'}
 for p in controls.iterdir():
  if p.is_file():files['controls/'+p.name]=p
 subprocess.run(['git','-C',str(controls),'bundle','create',str(out/'controls.bundle'),'--all'],check=True,capture_output=True);files['controls.bundle']=out/'controls.bundle'
 for row in results:
  for r in load(out/row['leaf']/'process/loaded-files.json'):
   p=Path(r['path']);assert file_record(p)==r;files['actual-loaded-bytes/'+r['sha256']]=p
 packed=create_native_bundle(files,out/'packed',dictionary_bytes=8*1024**2,deduplicate_content=True);write(out/'producer-result.json',dict(kind='timelearner_same_binary_recognition_precondition_isolated10',schema_version=1,members=len(packed['members']),objects={n:file_record(out/'packed'/n)for n in ['bundle.json','primary.tar.xz']},results=results,original_JUnit=original_junit,original_combined_invocation_failed=True,source_or_binary_changed=False,independent_primary_readback_pending=True,scientific_verdict=None));write(out/'terminal.json',dict(execution='completed',tests=len(results),all_assertions_passed=all(r['result']['assertion_status']=='passed'for r in results),source_or_binary_changed=False,original_failure_retained=True))
except BaseException as e:write(out/'failure.json',dict(error=str(e),traceback=traceback.format_exc()));raise

from pathlib import Path
import os,sys,json,subprocess,shutil,traceback,time
sys.dont_write_bytecode=True
source=Path('/home/user/Nmsdk');sys.path.insert(0,str(source))
controls=Path(__file__).resolve().parent
out=Path('/home/user/Nmsdk-experiments/Algorithm-matrix-worker4-fr316');out.mkdir()
log=(out/'worker.log').open('x',encoding='utf8',buffering=1);sys.stdout=log;sys.stderr=log
from Scripts.StructTrain.TimeLearner.runtime import file_record,source_closure,applied_loader_environment
from Scripts.StructTrain.TimeLearner.process_runner import verify_runtime
from Scripts.StructTrain.TimeLearner.owned_python_job import _source_snapshot
from Scripts.StructTrain.TimeLearner.native_gate import run_native_gate
from Scripts.StructTrain.TimeLearner.gtest_full_names import parse_listing
from Scripts.StructTrain.TimeLearner.portable_primary import create_native_bundle
from Scripts.StructTrain.TimeLearner.external_archive import store

def load(p):return json.loads(p.read_bytes())
def write(p,v):
 with p.open('x',encoding='utf8')as f:json.dump(v,f,indent=2,allow_nan=False);f.write(chr(10))
def guard():
 assert shutil.disk_usage(out).free>=spec['minimum_free_bytes'],'worker4_disk_reserve'
 total=sum(p.stat().st_size for p in out.rglob('*')if p.is_file()and not p.is_symlink())
 assert total<=spec['maximum_output_bytes'],'matrix_output_budget'
 return total
try:
 write(out/'owner.json',dict(pid=os.getpid(),start_ticks=Path('/proc/self/stat').read_text().rsplit(')',1)[1].split()[19],boot_id=Path('/proc/sys/kernel/random/boot_id').read_text().strip(),invocation_id=os.environ.get('INVOCATION_ID')))
 spec=load(controls/'request.json');assert source==Path(spec['source_root']);assert shutil.disk_usage(out).free>=spec['minimum_free_bytes']+spec['maximum_output_bytes']
 before=_source_snapshot(source,spec['source_root_commit']);write(out/'source-before.json',before)
 runtime=load(Path(spec['source_runtime']));assert runtime['source_closure']==source_closure(source);assert load(Path(spec['source_runtime_acceptance']))['tests']==16
 with applied_loader_environment(runtime):exe=verify_runtime(runtime)
 write(out/'runtime.json',runtime);write(out/'declaration.json',spec)
 r=subprocess.run([str(exe),'--gtest_list_tests'],cwd=exe.parent,env=dict(os.environ,**runtime['loader_environment']),capture_output=True,timeout=60);assert r.returncode==0,r.stderr.decode();(out/'actual-listing.txt').write_bytes(r.stdout);actual=parse_listing(r.stdout.decode());allids=[n for x in spec['partitions']for n in x['expected_test_ids']];assert len(allids)==len(set(allids))and set(allids)<=set(actual)
 write(out/'inventory-checked.json',dict(actual_cases=len(actual),selected=len(allids),all_exact_names_present=True,source_library_versions=runtime['source_closure']))
 results=[]
 for phase in spec['partitions']:
  guard();gate=dict(kind='timelearner_native_test_gate',schema_version=6,runtime_manifest=str(out/'runtime.json'),source_root=str(source),expected_test_ids=phase['expected_test_ids'],maximum_wall_seconds=phase['maximum_wall_seconds'],asan_options='',cooperative_runtime_capture=True,process_limits=dict(memory_bytes=spec['native_memory_bytes'],tasks=spec['native_tasks']),data_inputs=[],artifact_directories={'TIMELEARNER_PROFILE_TEST_DIR':'profiles','TIMELEARNER_PROBE_OUTPUT':'probes','TIMELEARNER_ARCHIVE_TEST_DIR':'archives'})
  path=out/(phase['name']+'-gate.json');write(path,gate)
  result=run_native_gate(path,out/phase['name']);write(out/(phase['name']+'-result.json'),result);results.append(dict(name=phase['name'],result=result));write(out/(phase['name']+'-space.json'),dict(output_bytes=guard(),free_bytes=shutil.disk_usage(out).free))
  assert result['validity']=='valid','native_matrix_incomplete_'+phase['name']+':'+result['reason']
 assert _source_snapshot(source,spec['source_root_commit'])==before
 write(out/'source-after.json',_source_snapshot(source,spec['source_root_commit']));write(out/'suite-outcomes.json',dict(partitions=results,total_tests=len(allids),all_assertions_passed=all(x['result']['assertion_status']=='passed'for x in results),skipped=0,scientific_verdict=None))
 files={p.relative_to(out).as_posix():p for p in out.rglob('*')if p.is_file()and not p.is_symlink()and p!=out/'worker.log'}
 files['controls/request.json']=controls/'request.json';files['controls/worker.py']=Path(__file__);files['controls/.gitattributes']=controls/'.gitattributes';files['runtime/Test_PulseLib_StorageComponents']=exe
 (out/'controls.bundle').parent.mkdir(exist_ok=True);r=subprocess.run(['git','-C',str(controls),'bundle','create',str(out/'controls.bundle'),'--all'],capture_output=True);assert r.returncode==0,r.stderr.decode();files['controls.bundle']=out/'controls.bundle'
 for phase in spec['partitions']:
  for record in load(out/phase['name']/'process/loaded-files.json'):
   path=Path(record['path']);assert file_record(path)==record;files['actual-loaded-bytes/'+record['sha256']]=path
 packed=create_native_bundle(files,out/'packed',dictionary_bytes=8*1024**2,deduplicate_content=True)
 nas=Path('/mnt/nmsdk-structtrain-archive');cp=nas/'experiments/2026-11-27/Algorithm-matrix-worker4-fr316.json';write(cp,dict(kind='timelearner_actual_native_algorithm_matrix',schema_version=1,objects={n:store(out/'packed'/n,nas)for n in ['bundle.json','primary.tar.xz']},members=len(packed['members']),expanded_bytes=packed['expanded_bytes'],source_closure=runtime['source_closure'],tests=len(allids),outcomes=results,all_actual_loaded_bytes_preserved=True,complete_primary_independent_readback_pending=True,scientific_verdict=None))
 write(out/'terminal.json',dict(execution='completed',catalog=file_record(cp),tests=len(allids),all_assertions_passed=all(x['result']['assertion_status']=='passed'for x in results),all_groups_closed=True,new_scientific_Train=False,scientific_verdict=None))
except BaseException as e:
 write(out/'failure.json',dict(error=str(e),traceback=traceback.format_exc()));raise

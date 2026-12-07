from pathlib import Path
import sys,os,json,shutil,traceback,unittest,math
sys.dont_write_bytecode=True
c=Path(__file__).resolve().parent;q=json.loads((c/'request.json').read_bytes());source=Path(q['actor']);sys.path.insert(0,str(source));out=Path(q['output']);out.mkdir();log=(out/'worker.log').open('x',buffering=1);sys.stdout=log;sys.stderr=log
from Scripts.StructTrain.TimeLearner.owned_python_job import _source_snapshot
from Scripts.StructTrain.TimeLearner.runtime import file_record,loaded_process_files,source_closure,applied_loader_environment
from Scripts.StructTrain.TimeLearner.native_gate import run_native_gate
from Scripts.StructTrain.TimeLearner.contained_process import inspect
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
def load(p):return json.loads(p.read_bytes())
def write(p,v):p.write_bytes((json.dumps(v,indent=2,allow_nan=False)+'\n').encode())
def capture(label):
 rows=loaded_process_files(os.getpid(),Path(sys.executable));folder=out/'actual-reader-loaded-bytes';folder.mkdir(exist_ok=True)
 for r in rows:
  assert file_record(Path(r['path']))==r;p=folder/r['sha256']
  if not p.exists():shutil.copyfile(r['path'],p)
  a=file_record(p);assert(a['size'],a['sha256'])==(r['size'],r['sha256'])
 write(out/(label+'-loaded-files.json'),rows)
registry=lease=None
try:
 write(out/'owner.json',dict(pid=os.getpid(),start_ticks=Path('/proc/self/stat').read_text().rsplit(')',1)[1].split()[19],boot_id=Path('/proc/sys/kernel/random/boot_id').read_text().strip()));before=_source_snapshot(source,q['actor_commit']);sdk=Path(q['sdk']);sdk_before=_source_snapshot(sdk,q['sdk_commit']);write(out/'source-before.json',before);write(out/'sdk-before.json',sdk_before);capture('before');runtime_path=Path(q['runtime']['path']);assert file_record(runtime_path)==q['runtime'];runtime=load(runtime_path);assert source_closure(sdk)==runtime['source_closure'];assert shutil.disk_usage(out).free>33*1024**3
 registry=Reservations(Path(q['registry']),capacity=dict(slots=1,memory_bytes=16*1024**3,disk_bytes=24*1024**3));lease=registry.reserve(q['job_id'],[dict(path=str(p),access=a)for p,a in[(source,'read'),(sdk,'read'),(c,'read'),(Path(runtime['executable']['path']).parent,'read'),(out,'write')]],ttl_seconds=1500,demands=dict(slots=1,memory_bytes=8*1024**3,disk_bytes=1024**3));write(out/'reservation.json',lease)
 suite=unittest.TestLoader().loadTestsFromNames(q['test_modules']);r=unittest.TextTestRunner(stream=log,verbosity=2).run(suite);meta=dict(tests=r.testsRun,errors=len(r.errors),failures=len(r.failures),skipped=len(r.skipped),passed=r.wasSuccessful());write(out/'python-tests.json',meta);assert meta==dict(tests=8,errors=0,failures=0,skipped=0,passed=True)
 gate=dict(kind='timelearner_native_test_gate',schema_version=6,runtime_manifest=str(runtime_path),source_root=str(sdk),expected_test_ids=q['expected_native_tests'],maximum_wall_seconds=900,asan_options='',cooperative_runtime_capture=True,process_limits=dict(memory_bytes=4*1024**3,tasks=64),data_inputs=[],artifact_directories={'TIMELEARNER_IDENTITY_TEST_DIR':'identity'});write(out/'gate.json',gate)
 with applied_loader_environment(runtime):result=run_native_gate(out/'gate.json',out/'gate')
 write(out/'gate-result.json',result);assert result['validity']=='valid'and result['assertion_status']=='passed'and result['inventory']['observed']==8 and inspect(out/'gate/process/contained')['all_processes_closed']
 cost=load(out/'gate/test-artifacts/identity/observer-read-cost.json');assert cost['measurement_only']and not cost['dynamics_calculated']and cost['reads']==128 and all(type(cost[k])in(int,float)and math.isfinite(cost[k])and cost[k]>0 for k in['full_seconds','observer_seconds']);write(out/'identity-cost-summary.json',dict(source=cost,full_to_observer_wall_ratio=cost['full_seconds']/cost['observer_seconds'],only_this_declared_graph_and_host=True,no_active_experiment_profiled=True))
 rows=load(out/'gate/process/loaded-files.json');folder=out/'actual-native-loaded-bytes';folder.mkdir()
 for r in rows:
  assert file_record(Path(r['path']))==r;p=folder/r['sha256']
  if not p.exists():shutil.copyfile(r['path'],p)
  a=file_record(p);assert(a['size'],a['sha256'])==(r['size'],r['sha256'])
 assert _source_snapshot(source,q['actor_commit'])==before and _source_snapshot(sdk,q['sdk_commit'])==sdk_before and file_record(runtime_path)==q['runtime'];write(out/'source-after.json',before);write(out/'sdk-after.json',sdk_before);capture('after');write(out/'terminal.json',dict(execution='completed',validity='valid',python=meta,native=result,identity_cost=cost,production_same_tree_native_roundtrip_executed=False,scope='shared reader scope and real ledger conflicts; actual eight native identity observer guards; not all Linux coordinator phases',full_primary_archival_pending=True,scientific_verdict=None))
except BaseException as e:write(out/'failure.json',dict(error=str(e),traceback=traceback.format_exc(),scientific_verdict=None));raise
finally:
 if lease is not None and (not(out/'gate/process/contained/request.json').exists()or inspect(out/'gate/process/contained')['all_processes_closed']):registry.release(lease['token'],note='Shared SDK metadata and actual identity observer gate closed.')

from pathlib import Path
import os,sys,json,subprocess,time,shutil,traceback,unittest,io
sys.dont_write_bytecode=True
base=Path('C:/Projects/TimeLearnerWorker');c=Path(__file__).resolve().parent
actor=base/'source-windows-native-gate-fr712';sys.path.insert(0,str(actor))
from Scripts.StructTrain.TimeLearner.runtime import source_closure,file_record,runtime_content_identity,digest_json
from Scripts.StructTrain.TimeLearner.process_runner import verify_runtime
from Scripts.StructTrain.TimeLearner.windows_stopped_recognition_study import _kernel,live
from Scripts.StructTrain.TimeLearner.native_gate import run_native_gate
from Scripts.StructTrain.TimeLearner.native_test_environment import ARTIFACT_ENVIRONMENT
from Scripts.StructTrain.TimeLearner.gtest_full_names import parse_listing,partition
from Scripts.StructTrain.TimeLearner.owned_python_job import _source_snapshot
import Scripts.StructTrain.TimeLearner.windows_process as backend
out=base/'jobs/full-storage-components-fr712';out.mkdir()
log=(out/'worker.log').open('x',encoding='utf-8',buffering=1);sys.stdout=log;sys.stderr=log
def load(p):return json.loads(p.read_bytes())
def write(p,v):p.write_bytes((json.dumps(v,indent=2,allow_nan=False)+'\n').encode())
try:
    api,k=_kernel();write(out/'owner.json',dict(pid=os.getpid(),**api.identity(k.GetCurrentProcess())))
    old=base/'jobs/full-storage-components-fr709';assert not live(api,k,load(old/'owner.json'))
    assert 'TopologiesAndRates/NativeTimingProperties' in load(old/'failure.json')['error']
    original=base/'jobs/structured-types-native-fr183/runtime.json';runtime=load(original);sdk=Path(runtime['windows_source_root'])
    offset=int(os.environ.get('GIT_CONFIG_COUNT','0'));scopes=[actor,c,*[sdk if role=='root'else sdk/role for role in runtime['source_closure']]]
    for i,p in enumerate(scopes,offset):os.environ['GIT_CONFIG_KEY_'+str(i)]='safe.directory';os.environ['GIT_CONFIG_VALUE_'+str(i)]=p.absolute().as_posix()
    os.environ['GIT_CONFIG_COUNT']=str(offset+len(scopes))
    before=_source_snapshot(actor,'279d374f1a99bf15513cd192f2f17f558fefb801');write(out/'source-before.json',before)
    stream=io.StringIO();result=unittest.TextTestRunner(stream=stream,verbosity=2).run(unittest.defaultTestLoader.loadTestsFromName('Scripts.StructTrain.TimeLearner.tests.test_windows_full_name_gate'))
    (out/'python-tests.log').write_text(stream.getvalue(),encoding='utf-8');write(out/'python-tests.json',dict(tests=result.testsRun,failures=len(result.failures),errors=len(result.errors),skipped=len(result.skipped)));assert result.testsRun==6 and result.wasSuccessful() and not result.skipped
    assert source_closure(sdk)==runtime['source_closure'];verify_runtime(runtime)
    runtime['windows_backend']=file_record(Path(backend.__file__));runtime['build_flags']['windows_backend_sha256']=runtime['windows_backend']['sha256']
    runtime['runtime_identity']=runtime_content_identity(runtime);runtime['runtime_fingerprint']=digest_json(runtime['runtime_identity']);write(out/'runtime.json',runtime);verify_runtime(runtime)
    for key in ['PATH','QT_PLUGIN_PATH','QT_QPA_PLATFORM']:
        if runtime['loader_environment'].get(key) is None:os.environ.pop(key,None)
        else:os.environ[key]=runtime['loader_environment'][key]
    os.environ['TIMELEARNER_TEST_MODEL_TIME_US']='0'
    for key in ['TIMELEARNER_COMPAT_BASELINE','TIMELEARNER_COMPAT_CHILD','TIMELEARNER_ARCHIVE_CHILD_INPUT','TIMELEARNER_ARCHIVE_CHILD_OUTPUT']:os.environ.pop(key,None)
    discovery=load(old/'discovery-result.json');assert discovery['execution']=='completed' and discovery['all_processes_closed'] and discovery['runtime_provenance']=='loaded_files_captured'
    stdout=list((old/'discovery').glob('*stdout*'));assert len(stdout)==1
    original_listing=stdout[0].read_bytes();(out/'compiled-test-inventory.log').write_bytes(original_listing)
    all_names=parse_listing(original_listing.decode());excluded=[];ids=[]
    for name in all_names:
        suite,case=name.split('.')
        if suite=='NativeRecordedRecoveryArchive' or any(v.startswith('DISABLED_')for v in suite.split('/')+case.split('/')):excluded.append(name)
        else:ids.append(name)
    leaves=partition(ids,50);assert len(ids)>436
    declaration=dict(kind='full_current_Windows_native_StorageComponents_inventory',schema_version=2,all_compiled_names=all_names,all_enabled_discovered_test_ids=ids,excluded_external_recorded_or_disabled=excluded,partitions=leaves,source_commit=before['root_commit'],compiled_root_commit=runtime['source_closure']['root']['head'],runtime=file_record(original),maximum_partition_wall_seconds=1800,maximum_total_wall_seconds=20000,initial_test_model_time_us=0,previous_failed_preparation_preserved=True,scientific_verdict=None)
    write(c/'discovered-inventory.json',declaration)
    for args in [['add','discovered-inventory.json'],['commit','-m','Declare exact full GoogleTest identities and finite Windows native partitions before calculation']]:subprocess.run(['git','-C',str(c),*args],check=True,capture_output=True,creationflags=subprocess.CREATE_NO_WINDOW)
    write(out/'inventory.json',declaration);results=[];begun=time.monotonic()
    for index,names in enumerate(leaves):
        assert time.monotonic()-begun<20000 and shutil.disk_usage(base).free>16*1024**3
        assert source_closure(sdk)==runtime['source_closure'];verify_runtime(runtime)
        group=out/('partition-'+str(index));group.mkdir()
        gate=dict(kind='timelearner_native_test_gate',schema_version=7,runtime_manifest=str(out/'runtime.json'),source_root=str(sdk),expected_test_ids=names,maximum_wall_seconds=1800,asan_options='',cooperative_runtime_capture=True,process_limits=dict(memory_bytes=8*1024**3,maximum_processes=32),worker_lock=str(base/'locks/worker.lock'),artifact_directories={name:'fixture-'+str(i)for i,name in enumerate(sorted(ARTIFACT_ENVIRONMENT))})
        write(group/'gate.json',gate);r=run_native_gate(group/'gate.json',group/'native-gate');results.append(dict(partition=index,tests=len(names),result=r));write(out/'progress.json',dict(completed_partitions=len(results),total_partitions=len(leaves),declared_tests=len(ids),results=results))
        assert r['validity']=='valid',r
    assert source_closure(sdk)==runtime['source_closure'] and _source_snapshot(actor,'279d374f1a99bf15513cd192f2f17f558fefb801')==before;verify_runtime(runtime);write(out/'source-after.json',before)
    write(out/'terminal.json',dict(execution='completed',validity='valid',declared_tests=len(ids),partitions=len(results),all_partitions_observed=True,assertion_status='passed' if all(r['result']['assertion_status']=='passed'for r in results)else'failed',results=results,known_fixture_failures_not_excluded=True,new_build=False,new_scientific_Train=False,scientific_verdict=None))
except BaseException as e:
    write(out/'failure.json',dict(error=str(e),traceback=traceback.format_exc()));raise

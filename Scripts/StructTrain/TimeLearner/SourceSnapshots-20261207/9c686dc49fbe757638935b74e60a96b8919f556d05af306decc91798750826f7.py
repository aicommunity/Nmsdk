from pathlib import Path
import os,sys,json,subprocess,re,time,shutil,traceback
sys.dont_write_bytecode=True
base=Path('C:/Projects/TimeLearnerWorker');c=Path(__file__).resolve().parent;out=base/'jobs/full-storage-components-fr709';out.mkdir()
log=(out/'worker.log').open('x',encoding='utf-8',buffering=1);sys.stdout=log;sys.stderr=log
source=base/'source-structured-types-fr139';sys.path.insert(0,str(source))
from Scripts.StructTrain.TimeLearner.runtime import source_closure,file_record
from Scripts.StructTrain.TimeLearner.process_runner import verify_runtime
from Scripts.StructTrain.TimeLearner.windows_stopped_recognition_study import _kernel
from Scripts.StructTrain.TimeLearner.windows_process import execute
from Scripts.StructTrain.TimeLearner.native_gate import run_native_gate
from Scripts.StructTrain.TimeLearner.native_test_environment import ARTIFACT_ENVIRONMENT
def load(p):return json.loads(p.read_bytes())
def write(p,v):p.write_bytes((json.dumps(v,indent=2,allow_nan=False)+'\n').encode())
try:
    api,k=_kernel();write(out/'owner.json',dict(pid=os.getpid(),**api.identity(k.GetCurrentProcess())))
    original=base/'jobs/structured-types-native-fr183/runtime.json';runtime=load(original)
    offset=int(os.environ.get('GIT_CONFIG_COUNT','0'))
    scopes=[c,*[source if role=='root'else source/role for role in runtime['source_closure']]]
    for i,p in enumerate(scopes,offset):os.environ['GIT_CONFIG_KEY_'+str(i)]='safe.directory';os.environ['GIT_CONFIG_VALUE_'+str(i)]=p.absolute().as_posix()
    os.environ['GIT_CONFIG_COUNT']=str(offset+len(scopes))
    assert Path(runtime['executable']['path']).name=='Test_PulseLib_StorageComponents.exe'
    assert runtime['source_closure']['root']['head']=='cde0b851a3c156b3c31e6dbadc27b320de9a3884'
    assert runtime['source_closure']['Libraries/Nmsdk-PulseLib']['head']=='5f36aebb9bfdef747c04319f3ab065be199de67c'
    assert source_closure(source)==runtime['source_closure'];exe=verify_runtime(runtime);write(out/'runtime.json',runtime)
    for key in ['PATH','QT_PLUGIN_PATH','QT_QPA_PLATFORM']:
        if runtime['loader_environment'].get(key) is None:os.environ.pop(key,None)
        else:os.environ[key]=runtime['loader_environment'][key]
    os.environ['TIMELEARNER_TEST_MODEL_TIME_US']='0'
    for key in ['TIMELEARNER_COMPAT_BASELINE','TIMELEARNER_COMPAT_CHILD','TIMELEARNER_ARCHIVE_CHILD_INPUT','TIMELEARNER_ARCHIVE_CHILD_OUTPUT']:os.environ.pop(key,None)
    assert shutil.disk_usage(base).free>24*1024**3
    listed=execute(runtime,['--gtest_list_tests'],exe.parent,out/'discovery',memory_bytes=2*1024**3,maximum_processes=4,maximum_wall_seconds=120,lock_file=base/'locks/worker.lock',cooperative_capture=True)
    assert listed['execution']=='completed' and listed['returncode']==0 and listed['all_processes_closed'] and listed['runtime_provenance']=='loaded_files_captured'
    write(out/'discovery-result.json',listed)
    # Read the backend's explicit output file, not a guessed subprocess stream.
    candidates=list((out/'discovery').glob('*stdout*'));assert len(candidates)==1,[str(p)for p in candidates]
    suite=None;ids=[];excluded=[]
    for line in candidates[0].read_text(encoding='utf-8',errors='strict').splitlines():
        plain=line.split('#',1)[0].rstrip()
        if plain and not plain[0].isspace() and plain.endswith('.'):
            suite=plain[:-1];continue
        if line.startswith('  ') and plain.strip() and suite:
            name=plain.strip();identifier=suite+'/'+name
            assert re.fullmatch('[A-Za-z_][A-Za-z0-9_]*/[A-Za-z_][A-Za-z0-9_]*',identifier),identifier
            if suite=='NativeRecordedRecoveryArchive' or suite.startswith('DISABLED_') or name.startswith('DISABLED_'):excluded.append(identifier)
            else:ids.append(identifier)
    assert len(ids)>436 and len(ids)==len(set(ids))
    declaration=dict(kind='full_current_Windows_native_StorageComponents_inventory',schema_version=1,all_enabled_discovered_test_ids=ids,excluded_external_recorded_or_disabled=excluded,exclusion_policy='Existing CTest -NativeRecordedRecoveryArchive.* and GoogleTest disabled convention; no known-failure exclusions',runtime=file_record(original),maximum_cases_per_partition=50,maximum_partition_wall_seconds=1800,maximum_total_wall_seconds=20000,initial_test_model_time_us=0,scientific_verdict=None)
    write(c/'discovered-inventory.json',declaration)
    subprocess.run(['git','-C',str(c),'add','discovered-inventory.json'],check=True,capture_output=True,creationflags=subprocess.CREATE_NO_WINDOW)
    subprocess.run(['git','-C',str(c),'commit','-m','Declare complete enabled native inventory from immutable compiled executable before calculation'],check=True,capture_output=True,creationflags=subprocess.CREATE_NO_WINDOW)
    write(out/'inventory.json',declaration)
    results=[];begun=time.monotonic()
    for index,start in enumerate(range(0,len(ids),50)):
        assert time.monotonic()-begun<20000 and shutil.disk_usage(base).free>16*1024**3
        assert source_closure(source)==runtime['source_closure'];verify_runtime(runtime)
        group=out/('partition-'+str(index));group.mkdir()
        for name in ARTIFACT_ENVIRONMENT:
            folder=group/'artifacts'/name;folder.mkdir(parents=True);os.environ[name]=str(folder)
        gate=dict(kind='timelearner_native_test_gate',schema_version=4,runtime_manifest=str(out/'runtime.json'),source_root=str(source),expected_test_ids=ids[start:start+50],maximum_wall_seconds=1800,asan_options='',cooperative_runtime_capture=True,process_limits=dict(memory_bytes=8*1024**3,maximum_processes=32),worker_lock=str(base/'locks/worker.lock'))
        write(group/'gate.json',gate);r=run_native_gate(group/'gate.json',group/'native-gate');results.append(dict(partition=index,tests=len(ids[start:start+50]),result=r));write(out/'progress.json',dict(completed_partitions=len(results),total_partitions=(len(ids)+49)//50,declared_tests=len(ids),results=results))
        # Complete remaining partitions even after a valid assertion failure.
        assert r['validity']=='valid',r
    assert source_closure(source)==runtime['source_closure'];verify_runtime(runtime)
    write(out/'terminal.json',dict(execution='completed',validity='valid',declared_tests=len(ids),partitions=len(results),all_partitions_observed=True,assertion_status='passed' if all(r['result']['assertion_status']=='passed'for r in results)else'failed',results=results,known_fixture_failures_not_excluded=True,new_build=False,new_scientific_Train=False,scientific_verdict=None))
except BaseException as e:
    write(out/'failure.json',dict(error=str(e),traceback=traceback.format_exc()));raise

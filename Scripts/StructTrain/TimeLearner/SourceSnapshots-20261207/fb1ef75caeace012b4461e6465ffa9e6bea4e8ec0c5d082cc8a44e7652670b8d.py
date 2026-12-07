from pathlib import Path
import os,sys,json,subprocess,time,hashlib,shutil,traceback
sys.dont_write_bytecode=True;base=Path('C:/Projects/TimeLearnerWorker');c=Path(__file__).resolve().parent
actor=base/'source-native-remainder-fr724';sys.path.insert(0,str(actor))
from Scripts.StructTrain.TimeLearner.runtime import file_record,source_closure,runtime_content_identity,digest_json
from Scripts.StructTrain.TimeLearner.owned_python_job import _source_snapshot
from Scripts.StructTrain.TimeLearner.process_runner import verify_runtime
from Scripts.StructTrain.TimeLearner.native_gate import run_native_gate
from Scripts.StructTrain.TimeLearner.native_test_environment import ARTIFACT_ENVIRONMENT
from Scripts.StructTrain.TimeLearner.windows_stopped_recognition_study import _kernel,live
import Scripts.StructTrain.TimeLearner.windows_process as backend
out=base/'jobs/full-storage-components-remainder-fr724';out.mkdir()
log=(out/'worker.log').open('x',encoding='utf-8',buffering=1);sys.stdout=log;sys.stderr=log
def load(p):return json.loads(p.read_bytes())
def write(p,v):p.write_bytes((json.dumps(v,indent=2,allow_nan=False)+'\n').encode())
try:
    api,k=_kernel();write(out/'owner.json',dict(pid=os.getpid(),**api.identity(k.GetCurrentProcess())))
    old=base/'jobs/full-storage-components-fr712';old_controls=base/'controls/full-storage-components-fr712'
    assert not live(api,k,load(old/'owner.json')) and(old/'failure.json').is_file()
    for p in old.glob('partition-*/native-gate/process/owned-process.json'):assert not live(api,k,load(p))
    original=load(old/'runtime.json');sdk=Path(original['windows_source_root'])
    offset=int(os.environ.get('GIT_CONFIG_COUNT','0'));scopes=[actor,c,old_controls,*[sdk if role=='root'else sdk/role for role in original['source_closure']]]
    for i,p in enumerate(scopes,offset):os.environ['GIT_CONFIG_KEY_'+str(i)]='safe.directory';os.environ['GIT_CONFIG_VALUE_'+str(i)]=p.absolute().as_posix()
    os.environ['GIT_CONFIG_COUNT']=str(offset+len(scopes))
    before=_source_snapshot(actor,'d8415831ee80e8ef557bd3de8c4c77121fc6db0e');write(out/'source-before.json',before)
    inventory_raw=(old/'inventory.json').read_bytes();assert inventory_raw==subprocess.check_output(['git','-C',str(old_controls),'show','HEAD:discovered-inventory.json'],creationflags=subprocess.CREATE_NO_WINDOW)
    inventory=json.loads(inventory_raw);leaves=inventory['partitions'];previous=load(old/'progress.json')
    assert len(leaves)==48 and len(inventory['all_enabled_discovered_test_ids'])==2355 and previous['completed_partitions']==8
    assert [r['partition']for r in previous['results']]==list(range(8))
    assert all(r['result']['validity']=='valid'for r in previous['results'][:7])and previous['results'][7]['result']['validity']=='incomplete_test_observation'
    write(out/'previous-results.json',previous);write(out/'previous-failure.json',load(old/'failure.json'))
    declaration=dict(kind='independent_native_partitions_remaining_after_retained_incomplete_leaf',schema_version=1,original_inventory=file_record(old/'inventory.json'),original_controls_commit='b0604d37253c6516e668b32dc6b8396d1f73ef3e',previous_valid_cases=350,previous_valid_failed_cases=1,previous_unresolved_partition=7,selected_partitions=[dict(index=i,expected_test_ids=leaves[i])for i in range(8,48)],selected_cases=sum(len(p)for p in leaves[8:]),will_not_rerun_previous_cases=True,unresolved_leaf_does_not_block_other_independent_processes=True,no_missing_or_skipped_test_promoted=True,compiled_SDK_unchanged=True,scientific_verdict=None)
    assert declaration['selected_cases']==1955;write(c/'remaining-inventory.json',declaration)
    for args in [['add','remaining-inventory.json'],['commit','-m','Declare exact remaining1955 independent native cases; preserve all350 complete and50 unresolved prior cases']]:subprocess.run(['git','-C',str(c),*args],check=True,capture_output=True,creationflags=subprocess.CREATE_NO_WINDOW)
    write(out/'inventory.json',declaration)
    runtime=dict(original);runtime['build_flags']=dict(original['build_flags']);runtime['windows_backend']=file_record(Path(backend.__file__));runtime['build_flags']['windows_backend_sha256']=runtime['windows_backend']['sha256'];runtime['runtime_identity']=runtime_content_identity(runtime);runtime['runtime_fingerprint']=digest_json(runtime['runtime_identity']);write(out/'runtime.json',runtime)
    assert source_closure(sdk)==runtime['source_closure'];verify_runtime(runtime)
    for name in ['PATH','QT_PLUGIN_PATH','QT_QPA_PLATFORM']:
        if runtime['loader_environment'].get(name)is None:os.environ.pop(name,None)
        else:os.environ[name]=runtime['loader_environment'][name]
    os.environ['TIMELEARNER_TEST_MODEL_TIME_US']='0'
    results=[];started=time.monotonic()
    for index in range(8,48):
        assert time.monotonic()-started<22000 and shutil.disk_usage(base).free>16*1024**3
        group=out/('partition-'+str(index));group.mkdir()
        spec=dict(kind='timelearner_native_test_gate',schema_version=7,runtime_manifest=str(out/'runtime.json'),source_root=str(sdk),expected_test_ids=leaves[index],maximum_wall_seconds=1800,asan_options='',cooperative_runtime_capture=True,process_limits=dict(memory_bytes=8*1024**3,maximum_processes=32),worker_lock=str(base/'locks/worker.lock'),artifact_directories={name:'fixture-'+str(i)for i,name in enumerate(sorted(ARTIFACT_ENVIRONMENT))})
        write(group/'gate.json',spec);r=run_native_gate(group/'gate.json',group/'native-gate');process=load(group/'native-gate/process/result.json')
        assert process['all_processes_closed'] is True
        results.append(dict(partition=index,tests=len(leaves[index]),result=r,whole_owned_process_group_closed=True))
        write(out/'progress.json',dict(completed_partitions=len(results),total_partitions=40,declared_tests=1955,results=results))
        # These are independent C++ test processes. Preserve an invalid leaf;
        # never promote it or skip it in the final coverage calculation.
        assert source_closure(sdk)==runtime['source_closure'];verify_runtime(runtime)
    assert _source_snapshot(actor,'d8415831ee80e8ef557bd3de8c4c77121fc6db0e')==before;write(out/'source-after.json',before)
    write(out/'terminal.json',dict(execution='completed',validity='valid'if all(r['result']['validity']=='valid'for r in results)else'incomplete_test_observation',declared_tests=1955,partitions=40,results=results,previous_cases_preserved=True,original2355_all_passed=False,new_build=False,new_Train=False,whole_plan_or_stage_accepted=False,scientific_verdict=None))
except BaseException as e:write(out/'failure.json',dict(error=str(e),traceback=traceback.format_exc()));raise

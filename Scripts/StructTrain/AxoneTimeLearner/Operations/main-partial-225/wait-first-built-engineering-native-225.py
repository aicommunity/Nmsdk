"""Admit actual new compiler artifacts, then execute their first engineering gate."""
import argparse,ctypes,hashlib,importlib.util,json,os,shutil,socket,sys,time,traceback
from contextlib import redirect_stdout
from pathlib import Path
from types import SimpleNamespace
import io
p=argparse.ArgumentParser(description=__doc__);p.add_argument('--scenario',choices=['host33','arbor115'],required=True);a=p.parse_args()
CTL=Path(r'C:\Projects\nmsdk-axone-control');DATA=Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
assert socket.gethostname().upper()=='AQUA3060'
if a.scenario=='host33':
    root='b80d969ba8fdd93227673bb6a48047aa28b70c42';family='main-peer-host';count=33;preflights=1
    build_owner=CTL/'main-peer-host-build-223-owner-02/result.json';observer=CTL/'main-peer-host-build-auxiliary-223-01/result.json'
    contract='P6-main-peer-host-admission-v1.json';memory=1024**3;wall=1800;models=False
else:
    root='0b08cc3c2a0b0943fd56780964dbfd4c02389557';family='arbor-local-sequence';count=115;preflights=6
    build_owner=CTL/'arbor-distinct-fixture-build-224-owner-01/result.json';observer=CTL/'arbor-distinct-build-auxiliary-224-01/result.json'
    contract='P8-arbor-local-sequence-foundations-v1.json';memory=8*1024**3;wall=10800;models=True
short=root[:8];sdk=Path(r'C:\Projects\nmsdk-axone-sdks')/short
build=Path(r'C:\Projects\nmsdk-axone-builds')/(short+'-'+family+'-release-01')
evidence=DATA/'Builds'/('build-'+family+'-'+short+'-01')/'build-result.json'
name=f'engineering-{a.scenario}-{short}-01';out=CTL/(name+'-owner');assert not out.exists();out.mkdir()
state=dict(kind='axone_first_built_engineering_native_owner',root_commit=root,scenario=a.scenario,
    finished=False,complete=False,models_executed=False,native_repeated=False,phase='waiting_for_actual_new_full_build')
def read(p):return json.loads(Path(p).read_bytes())
def record(p):
    raw=Path(p).read_bytes();return dict(path=str(p),bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())
def save():(out/'result.json').write_text(json.dumps(state,indent=2)+'\n')
def load(p):
    s=importlib.util.spec_from_file_location('engineering_native_sealer',p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
save();lock=None
try:
    os.environ['PATH']=r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd;'+os.environ.get('PATH','')
    sys.dont_write_bytecode=True;sys.path[:0]=[str(sdk),str(sdk/'Scripts/StructTrain/AxoneTimeLearner')]
    from Scripts.StructTrain.TimeLearner.runtime import source_closure
    from Scripts.StructTrain.AxoneTimeLearner.windows_owned_worker import OwnedWorker
    from Scripts.StructTrain.AxoneTimeLearner.run_main_evaluation_pipeline import exclusive_dispatch
    from Scripts.StructTrain.AxoneTimeLearner.native_group_admission import inventory
    deadline=time.monotonic()+8*3600
    while True:
        owner=read(build_owner)
        if owner['finished']:break
        assert time.monotonic()<deadline,'full_build_wait_limit';time.sleep(5)
    controller_path=build_owner.parent/'build-controller/result.json';controller=read(controller_path);built=read(evidence)
    assert controller['finished'] and controller['complete'] and controller['full_sdk_compiled'] and not controller['models_executed']
    assert controller['root_commit']==root and controller['build_profile_returncode']==0
    assert built['completed'] and built['error'] is None and all(built[k]==0 for k in ('configure_exit','build_exit','deployment_exit'))
    assert len(built['preflight_exits'])==preflights and all(r['exit_code']==0 for r in built['preflight_exits'])
    before=source_closure(sdk);assert before==controller['source_before']==controller['source_after']
    assert before['root']['head']==root and all(v['status']=='' for v in before.values())
    job=owner['build_owned_job'];assert job['all_processes_closed'] and job['validity']=='valid' and job['returncode']==0
    auxiliary_exception=None
    if job['execution']!='completed' or job['descendants_terminated']:
        while True:
            watch=read(observer)
            if watch['finished']:break
            assert time.monotonic()<deadline,'observer_wait_limit';time.sleep(1)
        assert job['execution']=='descendants_remaining' and job['descendants_terminated'] and watch['complete'] and not watch['processes_stopped']
        assert watch['build_owned_job_result']==job and watch['observed_job']['job_name']==job['job_name']
        assert watch['observed_job']['creation_filetime']==job['process_times']['creation_filetime']
        assert job['job_pids_after_main_signal']==job['descendants_at_main_exit'] and job['descendants_at_main_exit']
        captured=[]
        for pid in job['descendants_at_main_exit']:
            matches=[r for r in watch['auxiliaries'] if r['pid']==pid];assert len(matches)==1;row=matches[0]
            assert row['job_membership_verified'] and row['query_handle_retained'] and row['executable']==watch['expected_image']['path']
            assert row['same_handle_exit_times']['creation_filetime']==row['creation_filetime']
            assert int(row['same_handle_exit_times']['exit_filetime'])>int(job['process_times']['exit_filetime'])
            captured.append(row)
        assert record(watch['expected_image']['path'])==watch['expected_image']
        auxiliary_exception=dict(original_owner_remains_failed=True,identified_auxiliary_only=captured,observer=record(observer))
    else:assert owner['complete']
    proof=dict(kind='axone_independent_compiled_artifact_admission',complete=True,root_commit=root,full_sdk_compiled=True,
        models_executed=False,native_gate_still_required=True,original_build_owner=record(build_owner),
        build_owned_job=job,auxiliary_exception=auxiliary_exception,evidence=[record(controller_path),record(evidence)])
    (out/'compiled-artifact-admission.json').write_text(json.dumps(proof,indent=2)+'\n')
    state.update(phase='waiting_for_exclusive_engineering_native_slot',compiled_artifact_admission=record(out/'compiled-artifact-admission.json'));save()
    while lock is None:
        candidate=exclusive_dispatch(CTL/'local-evaluation-admission-worker.lock')
        try:candidate.__enter__();lock=candidate
        except OSError:
            assert time.monotonic()<deadline,'host_slot_wait_limit';time.sleep(5)
    assert not(DATA/'Locks/native-worker.lock.group-active.json').exists(),'unresolved_previous_group'
    class Memory(ctypes.Structure):
        _fields_=[('length',ctypes.c_ulong),('load',ctypes.c_ulong)]+[(s,ctypes.c_ulonglong)for s in
            ('total_physical','available_physical','total_page','available_page','total_virtual','available_virtual','available_extended')]
    kernel=ctypes.WinDLL('kernel32',use_last_error=True)
    while True:
        m=Memory();m.length=ctypes.sizeof(m);assert kernel.GlobalMemoryStatusEx(ctypes.byref(m))
        if m.available_physical>=memory+4*1024**3:break
        assert time.monotonic()<deadline,'native_physical_memory_wait_limit';time.sleep(5)
    assert shutil.disk_usage(DATA).free>=64*1024**3
    base=DATA/'Runtime'/(short+'-'+family+'-release-01');runtime=DATA/'Runtime'/(name+'-projection');native=DATA/'NativeChecks'/name
    assert not runtime.exists() and not native.exists() and not(DATA/'Seals'/name).exists(),'native_already_started_no_retry'
    original=inventory(base);runtime.mkdir();projected={}
    for relative,row in original.items():
        if relative.startswith('Lib.CMake/') and relative.endswith('.lib'):continue
        dst=runtime/relative;dst.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(base/relative,dst);projected[relative]=row
    assert inventory(runtime)==projected and inventory(base)==original
    protocol=sdk/'Bin/Configs/SpikeSamples/StructTrain/AxoneTimeLearner/protocols'/contract
    recipe=read(protocol);assert len(recipe['expected_test_ids'])==count and recipe['maximum_memory_bytes']==memory
    args=['--source-root',str(sdk),'--runtime',str(runtime),'--cache',str(build/'CMakeCache.txt'),'--protocol',str(protocol),
        '--data-root',str(DATA),'--output',str(native),'--archive-id','7d37d9df-beda-4bdd-9cc2-7068e364f154',
        '--expected-root-commit',root,'--partition','all','--wall-seconds',str(wall),'--memory-bytes',str(memory)]
    state.update(phase=f'first_native_{count}',models_executed=None if models else False);save();stop=None
    with OwnedWorker(python=sys.executable,entry=sdk/'Scripts/StructTrain/AxoneTimeLearner/Run-Server15NativeGate.py',
        arguments=args,output=DATA/'Reviews'/name,memory_bytes=memory+2*1024**3,maximum_processes=16,maximum_wall_seconds=wall+600)as worker:
        while True:
            files=[p for p in native.rglob('*')if p.is_file()]if native.exists()else[]
            if sum(p.stat().st_size for p in files)>=2*1024**3-16*1024**2:stop='primary_budget'
            elif sum(p.stat().st_size for p in files if p.suffix=='.log')>=16*1024**2:stop='log_budget'
            elif shutil.disk_usage(DATA).free<64*1024**3:stop='free_disk_budget'
            result=worker.cancel()if stop else worker.poll()
            if result is not None:break
            time.sleep(.25)
    state.update(native_owned_job=result,stop_reason=stop);save();assert result['all_processes_closed'] and (native/'result.json').is_file()
    seal=load(sdk/'Scripts/StructTrain/AxoneTimeLearner/Seal-Server15Attempt.py')
    with redirect_stdout(io.StringIO()):
        seal.seal(SimpleNamespace(data_root=DATA,archive_id='7d37d9df-beda-4bdd-9cc2-7068e364f154',attempt=native,
            role='native',seal_id=name,maximum_bytes=2*1024**3,maximum_files=1000000))
        seal.verify(SimpleNamespace(data_root=DATA,archive_id='7d37d9df-beda-4bdd-9cc2-7068e364f154',
            verify_pointer=DATA/'Seals'/name/'pointer.archive.json',maximum_bytes=2*1024**3,maximum_files=1000000))
    actual=read(native/'result.json');state['native_pointer']=record(DATA/'Seals'/name/'pointer.archive.json');save()
    assert result['execution']=='completed' and result['validity']=='valid' and result['returncode']==0 and not result['descendants_terminated']
    assert stop is None and actual['complete'] and actual['native_checks_passed'] and actual['expected_cases']==count and actual['selected_test_id']is None
    assert source_closure(sdk)==before and inventory(base)==original and inventory(runtime)==projected
    state.update(complete=True,models_executed=models,phase=f'native_{count}_complete')
except Exception:state['error']=traceback.format_exc()
finally:
    if lock is not None:lock.__exit__(None,None,None)
    state['finished']=True;save()
raise SystemExit(0 if state['complete']else 1)

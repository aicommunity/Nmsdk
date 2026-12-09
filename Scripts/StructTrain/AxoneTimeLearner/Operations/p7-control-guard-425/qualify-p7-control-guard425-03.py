"""Qualify P7 artifact/control runtime binding without running any control Native."""
import ast
import importlib.util
import os
from pathlib import Path
import socket
import subprocess
import sys
import traceback
import unittest

assert socket.gethostname().upper() == 'AQUA3060'
sys.dont_write_bytecode = True
C = Path(r'C:\Projects\nmsdk-axone-control')
D = Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
SDK = C.parent/'nmsdk-axone-sdks/686dbaf1'
CACHE = C.parent/'nmsdk-axone-timelearner'
OWN = C/'p7-control-guard425-source-03'
OWNER = C/'p7-control-guard425-owner-03'
OUT = D/'Reviews/p7-control-guard425-qualification-03'
GIT = Path(r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe')
os.environ.update(GIT_NO_LAZY_FETCH='1',GIT_OPTIONAL_LOCKS='0',PATH=str(GIT.parent)+os.pathsep+os.environ.get('PATH',''))
sys.path[:0] = [str(OWN),str(SDK)]
from native_test_extension import git, read, record, save
from Scripts.StructTrain.AxoneTimeLearner.windows_owned_worker import OwnedWorker
from Scripts.StructTrain.TimeLearner.runtime import source_closure


def load(name, path):
    spec = importlib.util.spec_from_file_location(name,path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


def natural(job):
    return (job['execution'] == 'completed' and job['validity'] == 'valid' and job['returncode'] == 0 and
            job['all_processes_closed'] and not job['descendants_terminated'])


def declaration():
    own = read(OWN/'source.json')
    assert record(__file__) == own['entry_record']
    for package in own['packs']:
        path = OWN/package['name']
        assert record(path) == {k:package[k] for k in ('bytes','sha256')}
        with path.open('rb') as stream:
            done = subprocess.run([str(GIT),'-C',str(CACHE/package['repository_path']),'index-pack','--stdin'],
                stdin=stream,capture_output=True,creationflags=0x08000000)
        assert done.returncode == 0,done.stderr.decode(errors='replace')
    assert Path(__file__).read_bytes() == git(GIT,CACHE,'show',own['root_commit']+':'+own['workspace_path'])
    for row in own['files']:
        path = OWN/row['name']
        assert record(path) == {k:row[k] for k in ('bytes','sha256')}
        assert path.read_bytes() == git(GIT,CACHE,'show',own['root_commit']+':'+row['workspace_path'])
        if path.suffix == '.py':ast.parse(path.read_bytes(),filename=str(path))
    assert record(OWN/'protocol.json') == own['policy_record']
    assert (OWN/'protocol.json').read_bytes() == git(GIT,CACHE/'Bin','show',own['bin_commit']+':'+own['policy_workspace_path'])
    assert git(GIT,CACHE,'rev-parse',own['root_commit']+':Bin').decode().strip() == own['bin_commit']
    policy = read(OWN/'protocol.json')
    assert policy['kind'] == 'axone_P7_control_runtime_guard_qualification' and policy['schema_version'] == 1
    assert policy['expected_tests'] == 13 and policy['actual_control_reading_allowed'] is False
    assert policy['models_allowed'] is False and policy['compiler_allowed'] is False
    assert policy['limits'] == dict(memory_bytes=1024**3,maximum_processes=16,maximum_wall_seconds=900)
    assert policy['frozen_execution_root']=='3ea7f8fafdb6d8eaf4475211ccc97831e380fd02'
    for row in own['frozen_files']:
        path=OWN/row['name']
        assert record(path)=={k:row[k] for k in ('bytes','sha256')}
        assert path.read_bytes()==git(GIT,CACHE,'show',policy['frozen_execution_root']+':'+row['workspace_path'])
        ast.parse(path.read_bytes(),filename=str(path))
    assert (OWN/'qualified_runtime.py').read_bytes()==(SDK/'Scripts/StructTrain/TimeLearner/runtime.py').read_bytes()
    for name,commit in policy['qualified_dependency_roots'].items():
        assert (OWN/name).read_bytes()==git(GIT,CACHE,'show',commit+':Scripts/StructTrain/AxoneTimeLearner/'+name)
    return own,policy


def worker():
    OUT.mkdir(exist_ok=False)
    state = dict(complete=False,models_executed=False,compiler_executed=False,
                 native_repeated=False,scientific_P7_admitted=False,actual_P7_control_read=False)
    try:
        before = source_closure(SDK)
        own,policy = declaration()
        prefix = 'Scripts.StructTrain.AxoneTimeLearner.'
        # Pin production modules before importing old fixture functions.
        for name in ('closed_p7_projection','p7_common_corpus','full_bound_p7_build','full_bound_p7_artifacts','p7_control_runtime_bridge','p7_control_runtime_guard'):
            load(name,OWN/(name+'.py'))
        load(prefix+'test_full_bound_p7_artifacts',OWN/'test_full_bound_p7_artifacts.py')
        load(prefix+'p7_control_runtime_bridge',OWN/'p7_control_runtime_bridge.py')
        load(prefix+'test_p7_control_runtime_bridge',OWN/'test_p7_control_runtime_bridge.py')
        tests=load(prefix+'test_p7_control_runtime_guard',OWN/'test_p7_control_runtime_guard.py')
        all_cases=list(unittest.defaultTestLoader.loadTestsFromTestCase(tests.P7ControlRuntimeGuardTests))
        assert {case._testMethodName for case in all_cases}==set(policy['retained_test_names']+policy['target_test_names'])
        assert len(policy['retained_test_names'])==9 and len(policy['target_test_names'])==13
        old=policy['retained_original02']
        for ref in old['records'].values():
            assert record(ref['path'])=={key:ref[key] for key in ('bytes','sha256')}
        original_owner=read(old['records']['owner']['path']);original_proof=read(old['records']['proof']['path'])
        old_job=original_owner['owned_job']
        assert original_owner['finished'] and not original_owner['complete']
        assert old_job['execution']=='process_error' and old_job['validity']=='valid' and old_job['returncode']==1
        assert old_job['all_processes_closed'] and not old_job['descendants_terminated']
        assert old_job['process_times']['creation_filetime']=='134412658727183556'
        assert original_owner['verification']==old['records']['proof']
        assert original_proof['source_tests']==dict(tests_run=22,failures=6,errors=8,skipped=0)
        old_source=read(old['records']['source']['path'])
        assert old_source['root_commit']=='4aaf63371cf7815528945fb8a7b9341516c31569'
        assert record(old['records']['entry']['path'])==old_source['entry_record']
        test_bytes=(OWN/'test_p7_control_runtime_guard.py').read_bytes()
        assert test_bytes==git(GIT,CACHE,'show',old_source['root_commit']+':Scripts/StructTrain/AxoneTimeLearner/test_p7_control_runtime_guard.py')
        old_guard=git(GIT,CACHE,'show',old_source['root_commit']+':Scripts/StructTrain/AxoneTimeLearner/p7_control_runtime_guard.py')
        old_line=b"info_ref = artifacts.ref(spec['compiler_info'],compiler_info['path'])"
        new_line=b"info_ref = artifacts.ref(spec['compiler_info'],bridge.win(compiler_info['path']))"
        assert old_guard.count(old_line)==1 and old_guard.replace(old_line,new_line)==(OWN/'p7_control_runtime_guard.py').read_bytes()
        log=Path(old['records']['test_log']['path']).read_text(encoding='utf-8')
        for name in policy['retained_test_names']:
            expected=name+' (Scripts.StructTrain.AxoneTimeLearner.test_p7_control_runtime_guard.P7ControlRuntimeGuardTests.'+name+') ... ok'
            assert log.splitlines().count(expected)==1
        suite=unittest.TestSuite(case for case in all_cases if case._testMethodName in policy['target_test_names'])
        legacy=(OWN/'frozen-Run-Server15NativeGate.py').read_bytes()
        controller=(OWN/'frozen-run_robustness_control_controller.py').read_bytes()
        slot=(OWN/'frozen-run_robustness_control_slot.py').read_bytes()
        assert b'axon_engineering_native_gate' in legacy and b'NeuroModelerConsole.ini' in legacy
        assert b'NeuroModelerConsole.exe' not in legacy
        assert b'shutil.copytree(args.runtime, directory)' in controller and b'runtime_execution_capsule' not in controller
        assert b'Run-Server15NativeGate.py' in slot
        with (OUT/'source-tests.log').open('x',encoding='utf-8') as stream:
            result = unittest.TextTestRunner(stream=stream,verbosity=2).run(suite)
        state['source_tests'] = dict(tests_run=result.testsRun,failures=len(result.failures),
                                    errors=len(result.errors),skipped=len(result.skipped))
        assert state['source_tests'] == dict(tests_run=policy['expected_tests'],failures=0,errors=0,skipped=0)
        assert source_closure(SDK) == before
        state.update(complete=True,producer_root=own['root_commit'],frozen_execution_sources_bound=True,
                     base_sdk_unchanged=True,old_source_suites_repeated=False,
                     existing_SDKs_and_jobs_not_modified=True,physical_file_adapter_cases_executed=True,
                     real_frozen_compiler_metadata_read_in_original02=True,retained_source_tests=9,qualified_test_cases=22,original02_whole_accepted=False,
                     fixture_results_are_not_model_observations=True,
                     actual_runtime412_artifact_admitted=False,
                     actual1plus10_performed=False)
    except Exception:
        state['error'] = traceback.format_exc()
    state['finished'] = True
    save(OUT/'verification.json',state)
    return 0 if state['complete'] else 1


def main():
    if sys.argv[1:] == ['--worker']:return worker()
    assert not sys.argv[1:]
    OWNER.mkdir(exist_ok=False)
    state = dict(complete=False,models_executed=False,native_repeated=False,scientific_P7_admitted=False)
    try:
        with OwnedWorker(python=sys.executable,entry=Path(__file__),arguments=['--worker'],
                         output=C/'p7-control-guard425-job-03',memory_bytes=1024**3,
                         maximum_processes=16,maximum_wall_seconds=900) as owned:
            job = owned.wait()
        state['owned_job'] = job
        if (OUT/'verification.json').is_file():
            state['verification'] = dict(path=str(OUT/'verification.json'),**record(OUT/'verification.json'))
            state['complete'] = natural(job) and read(OUT/'verification.json')['complete']
    except Exception:
        state['error'] = traceback.format_exc()
    state['finished'] = True
    save(OWNER/'result.json',state)
    return 0 if state['complete'] else 1


if __name__ == '__main__':
    raise SystemExit(main())

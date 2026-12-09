"""Qualify repaired build provenance; no compiler, EXE or model replay."""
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
SDK = C.parent/'nmsdk-axone-sdks/4683d09e'
CACHE = C.parent/'nmsdk-axone-timelearner'
OWN = C/'p7-artifacts450-qualification-source-01'
OWNER = C/'p7-artifacts450-qualification-owner-01'
OUT = D/'Reviews/p7-artifacts450-qualification-01'
GIT = Path(r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe')
os.environ.update(GIT_NO_LAZY_FETCH='1',GIT_OPTIONAL_LOCKS='0',PATH=str(GIT.parent)+os.pathsep+os.environ.get('PATH',''))
sys.path[:0] = [str(OWN),str(SDK),str(SDK/'Scripts/StructTrain/AxoneTimeLearner')]
from native_test_extension import git,read,record,save
from Scripts.StructTrain.AxoneTimeLearner.windows_owned_worker import OwnedWorker
from Scripts.StructTrain.TimeLearner.runtime import source_closure


def natural(job):
    return (job['execution']=='completed' and job['validity']=='valid' and type(job['returncode']) is int and
            job['returncode']==0 and job['all_processes_closed'] and not job['descendants_terminated'])


def bound(ref):
    assert record(ref['path'])=={key:ref[key] for key in ('bytes','sha256')}
    return read(ref['path'])


def declaration():
    own=read(OWN/'source.json');assert record(__file__)==own['entry_record']
    packet=own['packet_verification'];assert record(OWN/packet['name'])=={key:packet[key] for key in ('bytes','sha256')}
    checked=read(OWN/packet['name'])
    assert checked['complete'] and not checked['project_code_or_tests_executed'] and not checked['builds_or_models_executed']
    assert all(row['all_selected_objects_present'] and not row['alternates_or_remotes_used'] for row in checked['checks'])
    for package in own['packs']:
        path=OWN/package['name'];assert record(path)=={key:package[key] for key in ('bytes','sha256')}
        with path.open('rb') as stream:
            done=subprocess.run([str(GIT),'-C',str(CACHE/package['repository_path']),'index-pack','--stdin'],
                stdin=stream,capture_output=True,creationflags=0x08000000)
        assert done.returncode==0,done.stderr.decode(errors='replace')
    for row in own['files']:
        path=OWN/row['name'];assert record(path)=={key:row[key] for key in ('bytes','sha256')}
        assert path.read_bytes()==git(GIT,CACHE,'show',own['root_commit']+':'+row['workspace_path'])
        if path.suffix=='.py':ast.parse(path.read_bytes(),filename=str(path))
    assert git(GIT,CACHE,'rev-parse',own['root_commit']+':Bin').decode().strip()==own['bin_commit']
    assert record(OWN/'protocol.json')==own['policy_record']
    assert (OWN/'protocol.json').read_bytes()==git(GIT,CACHE/'Bin','show',own['bin_commit']+':'+own['policy_workspace_path'])
    policy=read(OWN/'protocol.json')
    assert policy['kind']=='axone_repaired_full_P7_artifact_qualification' and policy['schema_version']==1
    assert policy['expected_tests']==9 and policy['limits']==dict(memory_bytes=2*1024**3,maximum_processes=16,maximum_wall_seconds=1800)
    assert all(policy[key] is False for key in ('compiler_allowed','models_allowed','executable_invocation_allowed','sdk_creation_allowed'))
    return own,policy


def load(name):
    spec=importlib.util.spec_from_file_location(name,OWN/(name+'.py'))
    module=importlib.util.module_from_spec(spec);sys.modules[name]=module;spec.loader.exec_module(module)
    return module


def worker():
    OUT.mkdir(exist_ok=False)
    state=dict(complete=False,models_executed=False,compiler_executed=False,executable_invoked=False,
               sdk_created=False,scientific_P7_admitted=False,old_suites_repeated=False,
               actual_runtime_manifest_created=False)
    try:
        own,policy=declaration();before=source_closure(SDK)
        subject=load('full_bound_p7_repaired_artifacts')
        assert before['root']['head']==subject.EXECUTION['root_commit'] and before['Bin']['head']==subject.EXECUTION['bin_commit']
        sdk=bound(subject.SDK_PROOF);assert sdk['complete'] and sdk['finished']
        assert policy['execution_source']==subject.EXECUTION and policy['wrapper_source']==subject.WRAPPER
        # Reuse the accepted dependency files. Import only the old fixture, never its suite.
        for name in ('full_bound_p7_artifacts.py','test_full_bound_p7_artifacts.py'):
            raw=(OWN/name).read_bytes()
            assert raw==git(GIT,CACHE,'show',subject.EXECUTION['root_commit']+':Scripts/StructTrain/AxoneTimeLearner/'+name)
        tests=load('test_full_bound_p7_repaired_artifacts')
        suite=unittest.defaultTestLoader.loadTestsFromModule(tests)
        with (OUT/'source-tests.log').open('x',encoding='utf-8') as stream:
            result=unittest.TextTestRunner(stream=stream,verbosity=2).run(suite)
        counts=dict(tests_run=result.testsRun,failures=len(result.failures),errors=len(result.errors),skipped=len(result.skipped))
        state['source_tests']=counts
        assert counts==dict(tests_run=9,failures=0,errors=0,skipped=0)
        assert source_closure(SDK)==before
        state.update(complete=True,producer_root=own['root_commit'],bin_commit=own['bin_commit'],
            execution_source=subject.EXECUTION,wrapper_source=subject.WRAPPER,
            physical_closed_build_guard_AST_retained=True,compiled_sdk_unchanged=True,
            unchanged_legacy_fixture_imported_without_suite=True,
            failed_build01_not_promoted=True,actual_closed_build02_still_required=True,
            fixture_manifest_is_not_actual_runtime=True)
    except Exception:state['error']=traceback.format_exc()
    state['finished']=True;save(OUT/'verification.json',state)
    return 0 if state['complete'] else 1


def main():
    if sys.argv[1:]==['--worker']:return worker()
    assert not sys.argv[1:]
    own=read(OWN/'source.json');assert record(__file__)==own['entry_record']
    OWNER.mkdir(exist_ok=False);state=dict(complete=False,finished=False,models_executed=False,scientific_P7_admitted=False)
    try:
        with OwnedWorker(python=sys.executable,entry=Path(__file__),arguments=['--worker'],
                         output=C/'p7-artifacts450-qualification-job-01',**read(OWN/'protocol.json')['limits']) as owned:
            job=owned.wait()
        state['owned_job']=job
        if (OUT/'verification.json').is_file():
            state['verification']=dict(path=str(OUT/'verification.json'),**record(OUT/'verification.json'))
            state['complete']=natural(job) and read(OUT/'verification.json')['complete']
    except Exception:state['error']=traceback.format_exc()
    state['finished']=True;save(OWNER/'result.json',state)
    return 0 if state['complete'] else 1


if __name__=='__main__':raise SystemExit(main())

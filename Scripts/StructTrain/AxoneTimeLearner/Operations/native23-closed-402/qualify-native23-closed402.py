"""Bounded qualification joining the full23 case inventory and scoped closed lifecycle."""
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
OWN = C/'native23-closed402-source-01'
OWNER = C/'native23-closed402-owner-01'
OUT = D/'Reviews/native23-closed402-01'
GIT = Path(r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe')
os.environ.update(GIT_NO_LAZY_FETCH='1', GIT_OPTIONAL_LOCKS='0', PATH=str(GIT.parent)+os.pathsep+os.environ.get('PATH',''))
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
    return (job['execution']=='completed' and job['validity']=='valid' and job['returncode']==0 and
            job['all_processes_closed'] and not job['descendants_terminated'])


def declaration():
    own = read(OWN/'source.json')
    assert record(__file__)==own['entry_record']
    for package in own['packs']:
        path = OWN/package['name']
        assert record(path)=={key:package[key] for key in ('bytes','sha256')}
        with path.open('rb') as stream:
            done = subprocess.run([str(GIT),'-C',str(CACHE/package['repository_path']),'index-pack','--stdin'],
                                  stdin=stream,capture_output=True,creationflags=0x08000000)
        assert done.returncode==0,done.stderr.decode(errors='replace')
    for row in own['files']:
        path = OWN/row['name']
        assert record(path)=={key:row[key] for key in ('bytes','sha256')}
        assert path.read_bytes()==git(GIT,CACHE,'show',own['root_commit']+':'+row['workspace_path'])
        if path.suffix=='.py':
            ast.parse(path.read_bytes(),filename=str(path))
    assert Path(__file__).read_bytes()==git(GIT,CACHE,'show',own['root_commit']+':'+own['workspace_path'])
    assert git(GIT,CACHE,'rev-parse',own['root_commit']+':Bin').decode().strip()==own['bin_commit']
    assert record(OWN/'protocol.json')==own['policy_record']
    assert (OWN/'protocol.json').read_bytes()==git(GIT,CACHE/'Bin','show',own['bin_commit']+':'+own['policy_workspace_path'])
    policy=read(OWN/'protocol.json')
    assert policy['kind']=='axone_native23_closed_composition_qualification' and policy['schema_version']==1
    assert policy['expected_tests']==17 and policy['actual_native_reading_complete'] is False
    assert policy['models_allowed'] is False and policy['compiler_allowed'] is False
    assert policy['limits']==dict(memory_bytes=512*1024**2,maximum_processes=16,maximum_wall_seconds=600)
    return own,policy


def worker():
    OUT.mkdir(exist_ok=False)
    state=dict(complete=False,models_executed=False,compiler_executed=False,
               actual_native_reading_complete=False,full_P8_accepted=False)
    try:
        own,policy=declaration()
        before=source_closure(SDK)
        for old in policy['qualified_components']:
            for ref in (old['owner'],old['proof']):
                assert record(ref['path'])=={k:ref[k] for k in ('bytes','sha256')}
            owner=read(old['owner']['path']);proof=read(old['proof']['path'])
            assert owner['finished'] and owner['complete'] and natural(owner['owned_job'])
            assert owner['verification']==old['proof'] and proof['complete']
            assert proof['source_tests']==dict(tests_run=old['tests_run'],failures=0,errors=0,skipped=0)
        prefix='Scripts.StructTrain.AxoneTimeLearner.'
        for name in ('joint_calibration_observation','joint_calibration_series',
                     'native_threshold_proposal_reading','native23_calibration_reading',
                     'readiness21_closed_reading','scoped_native_process_reading'):
            module=load(prefix+name,OWN/(name+'.py'))
            sys.modules[name]=module
        load('own_feedback_trace_reading',OWN/'own_feedback_trace_reading.py')
        module=load(prefix+'native23_own_feedback_case_reading',OWN/'native23_own_feedback_case_reading.py')
        sys.modules['native23_own_feedback_case_reading']=module
        for name in ('test_joint_calibration_observation','test_joint_calibration_series',
                     'test_native_threshold_proposal_reading','test_native23_calibration_reading',
                     'test_native23_own_feedback_case_reading','test_scoped_native_process_reading'):
            # Builders only: old test classes are never loaded into the new suite.
            load(prefix+name,OWN/(name+'.py'))
        module=load(prefix+'native23_closed_composition',OWN/'native23_closed_composition.py')
        protocol=read(OWN/'native396-protocol.json')
        assert record(OWN/'native396-protocol.json')==policy['native396_policy_record']
        assert (OWN/'native396-protocol.json').read_bytes()==git(GIT,CACHE/'Bin','show',
            own['bin_commit']+':Configs/SpikeSamples/StructTrain/AxoneTimeLearner/protocols/P8-first-actual-joint-native23-backend395-v1.json')
        module.declaration(protocol)
        tests=load('native23_closed_composition_tests402',OWN/'test_native23_closed_composition.py')
        suite=unittest.defaultTestLoader.loadTestsFromModule(tests)
        with (OUT/'tests.stderr.log').open('x',encoding='utf-8') as stream:
            result=unittest.TextTestRunner(stream=stream,verbosity=2).run(suite)
        counts=dict(tests_run=result.testsRun,failures=len(result.failures),errors=len(result.errors),skipped=len(result.skipped))
        state['source_tests']=counts
        assert counts==dict(tests_run=17,failures=0,errors=0,skipped=0)
        assert source_closure(SDK)==before
        state.update(complete=True,producer_root=own['root_commit'],base_sdk_unchanged=True,
                     actual_cases_from_native23_read=False,source_fixtures_are_model_results=False)
    except Exception:
        state['error']=traceback.format_exc()
    state['finished']=True
    save(OUT/'verification.json',state)
    return 0 if state['complete'] else 1


def main():
    if sys.argv[1:]==['--worker']:
        return worker()
    assert not sys.argv[1:]
    own=read(OWN/'source.json')
    assert record(__file__)==own['entry_record']
    OWNER.mkdir(exist_ok=False)
    state=dict(complete=False,models_executed=False,actual_native_reading_complete=False)
    try:
        with OwnedWorker(python=sys.executable,entry=Path(__file__),arguments=['--worker'],
                         output=C/'native23-closed402-job-01',memory_bytes=512*1024**2,
                         maximum_processes=16,maximum_wall_seconds=600) as owned:
            job=owned.wait()
        state['owned_job']=job
        if (OUT/'verification.json').is_file():
            state['verification']=dict(path=str(OUT/'verification.json'),**record(OUT/'verification.json'))
            state['complete']=natural(job) and read(OUT/'verification.json')['complete']
    except Exception:
        state['error']=traceback.format_exc()
    state['finished']=True
    save(OWNER/'result.json',state)
    return 0 if state['complete'] else 1


if __name__=='__main__':
    raise SystemExit(main())

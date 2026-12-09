"""Qualify whole Store5 case reading without launching/repeating any Native."""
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
OWN = C/'durable-store420-source-01'
OWNER = C/'durable-store420-owner-01'
OUT = D/'Reviews/durable-store420-qualification-01'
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
    assert policy['kind'] == 'axone_durable_store_case_reader_qualification' and policy['schema_version'] == 1
    assert policy['expected_tests'] == 12 and policy['actual_native_reading_allowed'] is False
    assert policy['models_allowed'] is False and policy['compiler_allowed'] is False
    assert policy['limits'] == dict(memory_bytes=512*1024**2,maximum_processes=16,maximum_wall_seconds=900)
    for row in policy['compiled_source_records']:
        raw = git(GIT,CACHE/row['repository_path'],'show',row['commit']+':'+row['workspace_path'])
        assert len(raw) == row['bytes'] and __import__('hashlib').sha256(raw).hexdigest() == row['sha256']
    return own,policy


def worker():
    OUT.mkdir(exist_ok=False)
    state = dict(complete=False,models_executed=False,compiler_executed=False,
                 native_repeated=False,full_P8_accepted=False,actual_store5_read=False)
    try:
        before = source_closure(SDK)
        own,policy = declaration()
        prefix = 'Scripts.StructTrain.AxoneTimeLearner.'
        # Pin production before fixture imports. Importing old fixture helpers
        # does not execute any test from their TestCase classes.
        for name in ('joint_calibration_observation','joint_calibration_series',
                     'native_threshold_proposal_reading','native23_calibration_reading',
                     'durable_arbor_store_reading','durable_store_case_reading'):
            load(prefix+name,OWN/(name+'.py'))
        for name in ('test_joint_calibration_observation','test_joint_calibration_series',
                     'test_native_threshold_proposal_reading','test_native23_calibration_reading',
                     'test_durable_arbor_store_reading'):
            load(prefix+name,OWN/(name+'.py'))
        tests = load(prefix+'test_durable_store_case_reading',OWN/'test_durable_store_case_reading.py')
        suite = unittest.defaultTestLoader.loadTestsFromTestCase(tests.DurableStoreCaseTests)
        with (OUT/'source-tests.log').open('x',encoding='utf-8') as stream:
            result = unittest.TextTestRunner(stream=stream,verbosity=2).run(suite)
        state['source_tests'] = dict(tests_run=result.testsRun,failures=len(result.failures),
                                    errors=len(result.errors),skipped=len(result.skipped))
        assert state['source_tests'] == dict(tests_run=policy['expected_tests'],failures=0,errors=0,skipped=0)
        assert source_closure(SDK) == before
        state.update(complete=True,producer_root=own['root_commit'],compiled_source_rules_bound=True,
                     base_sdk_unchanged=True,old_source_suites_repeated=False,
                     store5_controller_and_claim_not_modified=True,
                     fixture_results_are_not_model_observations=True,
                     terminal_waveform_attestation_available=False,
                     declaration_capture_order_attested=False)
    except Exception:
        state['error'] = traceback.format_exc()
    state['finished'] = True
    save(OUT/'verification.json',state)
    return 0 if state['complete'] else 1


def main():
    if sys.argv[1:] == ['--worker']:return worker()
    assert not sys.argv[1:]
    OWNER.mkdir(exist_ok=False)
    state = dict(complete=False,models_executed=False,native_repeated=False,full_P8_accepted=False)
    try:
        with OwnedWorker(python=sys.executable,entry=Path(__file__),arguments=['--worker'],
                         output=C/'durable-store420-job-01',memory_bytes=512*1024**2,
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

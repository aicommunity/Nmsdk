"""Qualify the complete sealed Store5 reader without launching/repeating Native."""
import ast
import importlib.util
import os
from pathlib import Path
import socket
import subprocess
import sys
import traceback
import tempfile
import unittest

assert socket.gethostname().upper() == 'AQUA3060'
sys.dont_write_bytecode = True
C = Path(r'C:\Projects\nmsdk-axone-control')
D = Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
SDK = C.parent/'nmsdk-axone-sdks/686dbaf1'
CACHE = C.parent/'nmsdk-axone-timelearner'
OWN = C/'store5-closed421-source-01'
OWNER = C/'store5-closed421-owner-01'
OUT = D/'Reviews/store5-closed421-qualification-01'
GIT = Path(r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe')
os.environ.update(GIT_NO_LAZY_FETCH='1',GIT_OPTIONAL_LOCKS='0',PATH=str(GIT.parent)+os.pathsep+os.environ.get('PATH',''))
sys.path[:0] = [str(OWN),str(SDK)]
from native_test_extension import git, read, record, save
from Scripts.StructTrain.AxoneTimeLearner.windows_owned_worker import OwnedWorker
from Scripts.StructTrain.TimeLearner.runtime import source_closure
from Scripts.StructTrain.TimeLearner.process_runner import verify_runtime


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
    assert policy['kind'] == 'axone_store5_closed_reader_qualification' and policy['schema_version'] == 1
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
        old=ast.parse((OWN/'previous416-native23_archive_reading.py').read_bytes())
        current=ast.parse((OWN/'store5_archive_reading.py').read_bytes())
        for name in ('need','private','record','read','bound','member','snapshot','allocation','natural','loaded_bytes'):
            expected=next(n for n in old.body if isinstance(n,ast.FunctionDef) and n.name==name)
            actual=next(n for n in current.body if isinstance(n,ast.FunctionDef) and n.name==name)
            assert ast.dump(expected)==ast.dump(actual),'qualified_archive_primitive_changed:'+name
        assert (OWN/'previous416-native23_archive_reading.py').read_bytes()==git(GIT,CACHE,'show',
            '7e578319577b35b2284e3e308ae1465caf95020f:Scripts/StructTrain/AxoneTimeLearner/native23_archive_reading.py')
        assert (OWN/'durable_store_case_reading.py').read_bytes()==git(GIT,CACHE,'show',
            '6a9c3a1c09dbf907084af938e0143bf7e6b0096f:Scripts/StructTrain/AxoneTimeLearner/durable_store_case_reading.py')
        fixtures=OUT/'fixtures';fixtures.mkdir();tempfile.tempdir=str(fixtures)
        for name in ('joint_calibration_observation','joint_calibration_series',
                     'native_threshold_proposal_reading','native23_calibration_reading',
                     'durable_arbor_store_reading','durable_store_case_reading',
                     'readiness21_closed_reading','scoped_native_process_reading','store5_archive_reading'):
            module=load(prefix+name,OWN/(name+'.py'))
            if name=='scoped_native_process_reading':sys.modules[name]=module
        for name in ('test_joint_calibration_observation','test_joint_calibration_series',
                     'test_native_threshold_proposal_reading','test_native23_calibration_reading',
                     'test_durable_arbor_store_reading','test_durable_store_case_reading',
                     'test_scoped_native_process_reading'):
            load(prefix+name,OWN/(name+'.py'))
        tests=load(prefix+'test_store5_archive_reading',OWN/'test_store5_archive_reading.py')
        suite=unittest.defaultTestLoader.loadTestsFromTestCase(tests.Store5ArchiveTests)
        with (OUT/'source-tests.log').open('x',encoding='utf-8') as stream:
            result = unittest.TextTestRunner(stream=stream,verbosity=2).run(suite)
        state['source_tests'] = dict(tests_run=result.testsRun,failures=len(result.failures),
                                    errors=len(result.errors),skipped=len(result.skipped))
        assert state['source_tests'] == dict(tests_run=policy['expected_tests'],failures=0,errors=0,skipped=0)
        module=sys.modules[prefix+'store5_archive_reading']
        for name in ('previous416','previous420'):
            owner=module.bound(policy[name+'_owner'],1024**2)
            proof=module.bound(policy[name+'_proof'],1024**2)
            assert owner['finished'] and owner['complete'] and module.natural(owner['owned_job'])
            assert owner['verification']==policy[name+'_proof'] and proof['complete']
        assert record(OWN/'native417-protocol.json')==policy['native_policy_record']
        assert (OWN/'native417-protocol.json').read_bytes()==git(GIT,CACHE/'Bin','show',
            '257904947421d89ebac1c98b03de223c5885d1f6:Configs/SpikeSamples/StructTrain/AxoneTimeLearner/protocols/P8-first-durable-store5-native-v1.json')
        native_policy=read(OWN/'native417-protocol.json')
        module.declaration(native_policy)
        artifact=module.artifact_binding(native_policy)
        assert artifact['complete'] and artifact['accepted_build394_and_runtime397_reused']
        runtime=module.bound(native_policy['runtime_manifest'],1024**2)
        verify_runtime(runtime)
        assert source_closure(SDK)==runtime['source_closure']
        assert source_closure(SDK) == before
        state.update(complete=True,producer_root=own['root_commit'],compiled_source_rules_bound=True,
                     base_sdk_unchanged=True,old_source_suites_repeated=False,
                     reused_archive_primitives_AST_identical=10,actual_closed_runtime397_read_only_bound=True,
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
                         output=C/'store5-closed421-job-01',memory_bytes=512*1024**2,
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

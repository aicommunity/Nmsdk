"""Qualify the distinct catalogue contract and saved g06 bindings; no models."""
import ast
import ctypes
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import socket
import subprocess
import sys
import traceback
import unittest

assert socket.gethostname().upper() == 'AQUA3060'
sys.dont_write_bytecode = True
C = Path(r'C:\Projects\nmsdk-axone-control');D = Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
SDK = Path(r'C:\Projects\nmsdk-axone-sdks\686dbaf1')
OLD = C/'postcal-binding367-source-01';SOURCE = OLD/'source'
OWN = C/'accounted-catalog370-source-02';META = C/'accounted-catalog370-git-02'
OUT = D/'Reviews/accounted-catalog370-02';OWNER = C/'accounted-catalog370-owner-02'
CAPSULES = D/'Reviews/postcal-binding367-source-01/capsules'
GIT = Path(r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe')
os.environ.update(PATH=str(GIT.parent)+os.pathsep+os.environ.get('PATH',''),GIT_NO_LAZY_FETCH='1',
                  AXONE_READER_SOURCE_ROOT=str(SOURCE))
sys.path[:0] = [str(OWN),str(SOURCE/'Scripts/StructTrain/AxoneTimeLearner'),str(SOURCE),str(SDK)]
from Scripts.StructTrain.AxoneTimeLearner.windows_owned_worker import OwnedWorker
from Scripts.StructTrain.TimeLearner.windows_process import _Windows
from Scripts.StructTrain.TimeLearner.runtime import source_closure


def read(path,maximum=64*1024**2):
    path = Path(path);assert 0 < path.stat().st_size <= maximum
    return json.loads(path.read_bytes())


def record(path):
    path = Path(path)
    with path.open('rb') as stream:return dict(bytes=path.stat().st_size,sha256=hashlib.file_digest(stream,'sha256').hexdigest())


def save(path,value):
    raw = (json.dumps(value,indent=2,sort_keys=True,allow_nan=False)+'\n').encode();assert len(raw) <= 1024**2
    with Path(path).open('xb') as stream:stream.write(raw);stream.flush();os.fsync(stream.fileno())


def natural(job):
    return job['execution'] == 'completed' and job['validity'] == 'valid' and job['returncode'] == 0 and job['all_processes_closed'] and not job['descendants_terminated']


def load(name,path):
    spec = importlib.util.spec_from_file_location(name,path);module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module;spec.loader.exec_module(module);return module


def declaration():
    own = read(OWN/'source.json');assert record(__file__) == own['entry_record'];assert not META.exists()
    done = subprocess.run([str(GIT),'init','--bare','--initial-branch=axone_metadata',str(META)],capture_output=True,creationflags=0x08000000)
    assert done.returncode == 0
    pack = OWN/own['pack']['name'];assert record(pack) == {key:own['pack'][key] for key in ('bytes','sha256')}
    with pack.open('rb') as stream:done = subprocess.run([str(GIT),'-C',str(META),'index-pack','--stdin'],stdin=stream,capture_output=True,creationflags=0x08000000)
    assert done.returncode == 0;(META/'shallow').write_text(own['root_commit']+'\n',encoding='ascii')
    def blob(root,path):return subprocess.check_output([str(GIT),'-C',str(META),'show',root+':'+path],creationflags=0x08000000)
    for row in own['files']:
        path = OWN/row['name'];assert record(path) == {key:row[key] for key in ('bytes','sha256')}
        assert path.read_bytes() == blob(own['root_commit'],row['workspace_path'])
        if path.suffix == '.py':ast.parse(path.read_bytes())
    assert blob(own['bin_commit'],own['policy_workspace_path']) == (OWN/'protocol.json').read_bytes()
    assert record(OWN/'protocol.json') == own['policy_record']
    assert subprocess.check_output([str(GIT),'-C',str(META),'rev-parse',own['root_commit']+':Bin'],creationflags=0x08000000).decode().strip() == own['bin_commit']
    policy = read(OWN/'protocol.json');assert policy['kind'] == 'axone_accounted_parent_catalog_source_protocol' and policy['schema_version'] == 1
    assert policy['expected_source_tests'] == 20 and policy['actual_saved_postcal_bindings'] == 10
    assert policy['limits'] == dict(memory_bytes=2*1024**3,maximum_processes=16,maximum_wall_seconds=900)
    for name,ref in policy['registered_scheduler_sources'].items():
        expected = {key:ref[key] for key in ('bytes','sha256')}
        assert record(ref['path']) == record(OWN/name) == expected
    review_path = D/'Reviews/postcal-binding367-closed-review-01/verification.json'
    assert record(review_path) == policy['closed_metadata_review']
    review = read(review_path);owner = read(C/'postcal-binding367-review-owner-01/result.json')
    assert owner['finished'] and owner['complete'] and natural(owner['owned_job']) and review['complete']
    assert {key:owner['verification'][key] for key in ('bytes','sha256')} == record(review_path)
    assert review['metadata_results_independently_verified'] and review['original_whole_qualification_accepted'] is False
    old = read(OLD/'source.json');assert old['root_commit'] == policy['source_projection_root']
    for row in old['files']+old['bin_files']:
        if row['name'].startswith('source/'):
            assert record(OLD/row['name']) == {key:row[key] for key in ('bytes','sha256')}
    return own,policy


def worker():
    OUT.mkdir(exist_ok=False)
    state = dict(kind='axone_accounted_parent_catalog_source_qualification',complete=False,models_executed=False,
        compiler_executed=False,training_repeated=False,real_310_catalogue_generated=False,global_P7_dispatch_admitted=False,full_P7_completed=False)
    try:
        own,policy = declaration();before = source_closure(SDK)
        import accounted_parent_catalog as catalogue
        assert Path(catalogue.__file__).resolve() == (OWN/'accounted_parent_catalog.py').resolve()
        tests = load('accounted_catalogue_tests370',OWN/'test_accounted_parent_catalog.py')
        result = unittest.TextTestRunner(stream=sys.stderr,verbosity=2).run(unittest.defaultTestLoader.loadTestsFromModule(tests))
        units = dict(tests_run=result.testsRun,failures=len(result.failures),errors=len(result.errors),skipped=len(result.skipped))
        assert units == dict(tests_run=20,failures=0,errors=0,skipped=0)
        assert record(CAPSULES/'index.json') == policy['saved_capsule_index']
        index = read(CAPSULES/'index.json');assert len(index['cases']) == 10
        rows = []
        for i,row in enumerate(index['cases']):
            path = CAPSULES/row['name'];assert path.name == 'case'+str(60+i)+'.json'
            assert record(path) == {key:row[key] for key in ('bytes','sha256')}
            capsule = read(path,8*1024**2);actual = catalogue.postcal_row(capsule['binding'])
            assert actual['model_id'] == catalogue.legacy.universe()[60+i]
            assert not actual['complete_numeric_observations'] and not actual['original_native_execution_verified']
            rows.append(dict(model_id=actual['model_id'],actual_windows=actual['actual_windows'],missing_windows=actual['missing_windows'],
                original_runtime_status=actual['original_runtime_status'],complete_numeric_observations=False,classifier_accepted_before_test=False))
        save(OUT/'actual-postcal-rows.json',dict(complete=True,rows=rows,original_capsules_modified=False,global_P7_dispatch_admitted=False))
        joined = read(C/'retained-main235-catalog-join-01/result.json',1024**2)
        assert joined['finished'] and joined['complete'] and len(joined['cases']) == 10
        for i,saved in enumerate(joined['cases']):
            assert saved['case_id'] == catalogue.legacy.universe()[i]
            row = catalogue.common(saved['case_id'],'retained_composite')
            outcome = dict(case_id=saved['case_id'],evidence_kind='retained_composite',original_root_commit=catalogue.legacy.ORIGINAL,
                continuation_root_commit=catalogue.legacy.TAIL,original_native_execution_verified=saved['original_native_execution_verified'],
                composite_native_execution_verified=saved['composite_native_execution_verified'],
                new_tail_native_execution_verified=saved['new_native_execution_verified'],original_runtime_uncertainty_preserved=True,
                classifier_accepted_before_test=saved['classifier_accepted'],actual_windows=saved['quantities']['complete_windows'],
                actual_samples=saved['quantities']['complete_samples'],calibration=saved['calibration'],quantities=saved['quantities'],
                independent_counts=saved['independent_counts'],historical_counts=saved['historical_counts'],
                references={key:saved['references'][key] for key in catalogue.REFS})
            row.update(retained_outcome=outcome,complete_numeric_observations=True,original_native_execution_verified=False,
                original_runtime_uncertainty_preserved=True,classifier_accepted_before_test=False,diagnostic_evaluation=True,
                **{key:outcome[key] for key in ('actual_windows','actual_samples','calibration','independent_counts','historical_counts')})
            catalogue.row_shape(row)
        # A live queue must be rejected; retain a read-only kernel handle while
        # checking its real current metadata. No successor or Native is started.
        api = _Windows();kernel = ctypes.WinDLL('kernel32',use_last_error=True)
        opening = kernel.OpenProcess;opening.argtypes = [api.W.DWORD,api.W.BOOL,api.W.DWORD];opening.restype = api.W.HANDLE
        handle = opening(0x00101000,False,10720);assert handle
        try:
            assert api.identity(handle)['creation_filetime'] == '134411169634910052' and api.running(handle)
            try:catalogue.terminal_queue(read(catalogue.QUEUE_PATH,1024**2),read(catalogue.OWNER_PATH,1024**2),
                read(Path(r'E:\Nmsdk-AxoneTimeLearner-Exchange\Control\peer-main-queue-v1\plan.json'),1024**2))
            except ValueError as error:assert str(error) == 'accounted_parent_catalog_exhausted_actual319_required'
            else:raise AssertionError('live_queue_was_admitted')
            assert api.running(handle)
        finally:api.close(handle)
        assert source_closure(SDK) == before
        state.update(complete=True,producer_root=own['root_commit'],source_tests=units,actual_saved_postcal_bindings=10,actual_saved_composite_rows=10,
            actual_live319_rejected=True,original_g06_runtime_states_preserved=True,compiled_sdk_unchanged=True,
            original_367_negative_owner_preserved=True,legacy_full260_guard_unchanged=True,
            actual_310_collector_typed_runtime_handoff_and_cpp_route_still_required=True)
    except Exception:state['error'] = traceback.format_exc()
    state['finished'] = True;save(OUT/'verification.json',state)
    return 0 if state['complete'] else 1


def main():
    if sys.argv[1:] == ['--worker']:return worker()
    assert not sys.argv[1:];own = read(OWN/'source.json');assert record(__file__) == own['entry_record']
    OWNER.mkdir(exist_ok=False);state = dict(kind='axone_accounted_parent_catalog_source_owner',complete=False,models_executed=False)
    try:
        with OwnedWorker(python=sys.executable,entry=Path(__file__),arguments=['--worker'],output=C/'accounted-catalog370-job-02',
            memory_bytes=2*1024**3,maximum_processes=16,maximum_wall_seconds=900) as owned:job = owned.wait()
        state['owned_job'] = job;state['verification'] = dict(path=str(OUT/'verification.json'),**record(OUT/'verification.json'))
        state['complete'] = natural(job) and read(OUT/'verification.json')['complete']
    except Exception:state['error'] = traceback.format_exc()
    state['finished'] = True;save(OWNER/'result.json',state)
    return 0 if state['complete'] else 1


if __name__ == '__main__':raise SystemExit(main())

"""Read already closed real P7 parents on .15, without waiting or running models."""
import ast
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
OWN = C/'accounted-collection371-source-01';META = C/'accounted-collection371-git-01'
OUT = D/'Reviews/accounted-collection371-01';OWNER = C/'accounted-collection371-owner-01'
GIT = Path(r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe')
os.environ.update(PATH=str(GIT.parent)+os.pathsep+os.environ.get('PATH',''),GIT_NO_LAZY_FETCH='1',
                  AXONE_READER_SOURCE_ROOT=str(SOURCE))
sys.path[:0] = [str(OWN),str(SOURCE/'Scripts/StructTrain/AxoneTimeLearner'),str(SOURCE),str(SDK)]
from Scripts.StructTrain.AxoneTimeLearner.windows_owned_worker import OwnedWorker
from Scripts.StructTrain.TimeLearner.runtime import source_closure


def read(path,maximum=64*1024**2):
    path = Path(path);assert 0 < path.stat().st_size <= maximum
    return json.loads(path.read_bytes())


def record(path):
    path = Path(path)
    with path.open('rb') as stream:return dict(bytes=path.stat().st_size,sha256=hashlib.file_digest(stream,'sha256').hexdigest())


def save(path,value,mutable=False):
    raw = (json.dumps(value,indent=2,sort_keys=True,allow_nan=False)+'\n').encode();assert len(raw) <= 32*1024**2
    with Path(path).open('wb' if mutable else 'xb') as stream:stream.write(raw);stream.flush();os.fsync(stream.fileno())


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
    policy = read(OWN/'protocol.json')
    assert policy['kind'] == 'axone_accounted_parent_collection_protocol' and policy['schema_version'] == 1
    assert policy['expected_source_tests'] == 23 and policy['minimum_ready_parents'] == 210
    assert policy['limits'] == dict(memory_bytes=3*1024**3,maximum_processes=16,maximum_wall_seconds=7200)
    proof_path = D/'Reviews/accounted-catalog370-02/verification.json'
    assert record(proof_path) == policy['catalogue_source_qualification']
    accepted = read(proof_path);owner = read(C/'accounted-catalog370-owner-02/result.json')
    assert owner['finished'] and owner['complete'] and natural(owner['owned_job']) and accepted['complete']
    assert accepted['source_tests'] == dict(tests_run=20,failures=0,errors=0,skipped=0)
    assert {key:owner['verification'][key] for key in ('bytes','sha256')} == record(proof_path)
    old = read(OLD/'source.json');assert old['root_commit'] == '0876b31443b08f9822a10947f12544d60a5326d1'
    for row in old['files']+old['bin_files']:
        if row['name'].startswith('source/'):
            assert record(OLD/row['name']) == {key:row[key] for key in ('bytes','sha256')}
    return own,policy


def worker():
    OUT.mkdir(exist_ok=False)
    state = dict(kind='axone_accounted_parent_collection',complete=False,models_executed=False,compiler_executed=False,
        training_repeated=False,numeric_trace_audits_repeated=False,full_raw_archive_audits_performed=False,
        full310_catalogue_generated=False,global_P7_dispatch_admitted=False,full_P7_completed=False)
    try:
        own,policy = declaration();before = source_closure(SDK)
        import accounted_parent_catalog as catalogue
        import accounted_parent_collection as collection
        import bind_robustness_batches as bindings
        assert Path(collection.__file__).resolve() == (OWN/'accounted_parent_collection.py').resolve()
        suite = unittest.TestSuite()
        for name in ('test_accounted_parent_catalog.py','test_accounted_parent_collection.py'):
            module = load(Path(name).stem,OWN/name);suite.addTests(unittest.defaultTestLoader.loadTestsFromModule(module))
        result = unittest.TextTestRunner(stream=sys.stderr,verbosity=2).run(suite)
        units = dict(tests_run=result.testsRun,failures=len(result.failures),errors=len(result.errors),skipped=len(result.skipped))
        assert units == dict(tests_run=23,failures=0,errors=0,skipped=0)
        state['source_tests'] = units
        queue_raw = catalogue.QUEUE_PATH.read_bytes();assert 0 < len(queue_raw) <= 1024**2
        with (OUT/'observed-queue.json').open('xb') as stream:stream.write(queue_raw)
        queue = json.loads(queue_raw)
        assert record(collection.LOCAL_CLOSEOUT) == policy['local_fifty_closeout']
        local = read(collection.LOCAL_CLOSEOUT,1024**2)
        adapter = load('collection371_archive',OWN/'Seal-Server15Attempt.py')
        codec = load('collection371_codec',SOURCE/'Scripts/StructTrain/AxoneTimeLearner/Analyze-Server15CanonicalStudy.py')
        inputs = bindings.source_inputs(SOURCE)
        collector = collection.Collector(D,adapter,codec,inputs,
            on_progress=lambda value:save(OUT/'progress.json',value,mutable=True))
        value = collection.collect_ready(collector,queue,local)
        assert policy['minimum_ready_parents'] <= value['ready_parent_count'] <= 310
        assert not value['all_parent_models_accounted'] and not value['p7_matrix_admitted']
        current = read(catalogue.QUEUE_PATH,1024**2)
        now = {r['group_ordinal']:r for r in current['groups']}
        for group in queue['groups']:
            if group['phase'] == 'complete':
                assert all(now[group['group_ordinal']][key] == group[key] for key in ('phase','condition_ids','finalizer','finalizer_owned_job'))
        value.update(producer_root=own['root_commit'],observed_queue_record=record(OUT/'observed-queue.json'),
            verified_sdk_contexts=len(collector.contexts),local_closeout_record=record(collection.LOCAL_CLOSEOUT))
        save(OUT/'ready-parents.json',value)
        assert sum(p.stat().st_size for p in OUT.rglob('*') if p.is_file()) <= policy['maximum_output_bytes']
        assert source_closure(SDK) == before
        state.update(complete=True,producer_root=own['root_commit'],ready_parent_count=value['ready_parent_count'],
            pending_parent_count=len(value['pending_parent_ids']),ready_inventory_record=record(OUT/'ready-parents.json'),
            compiled_sdk_unchanged=True,source_contexts_verified=len(collector.contexts),
            source_queue_not_modified=True,selected_parent_still_requires_full_archive_verification=True)
    except Exception:state['error'] = traceback.format_exc()
    state['finished'] = True;save(OUT/'verification.json',state)
    return 0 if state['complete'] else 1


def main():
    if sys.argv[1:] == ['--worker']:return worker()
    assert not sys.argv[1:];own = read(OWN/'source.json');assert record(__file__) == own['entry_record']
    OWNER.mkdir(exist_ok=False);state = dict(kind='axone_accounted_parent_collection_owner',complete=False,models_executed=False)
    try:
        with OwnedWorker(python=sys.executable,entry=Path(__file__),arguments=['--worker'],output=C/'accounted-collection371-job-01',
            memory_bytes=3*1024**3,maximum_processes=16,maximum_wall_seconds=7200) as owned:job = owned.wait()
        state['owned_job'] = job;state['verification'] = dict(path=str(OUT/'verification.json'),**record(OUT/'verification.json'))
        state['complete'] = natural(job) and read(OUT/'verification.json')['complete']
    except Exception:state['error'] = traceback.format_exc()
    state['finished'] = True;save(OWNER/'result.json',state)
    return 0 if state['complete'] else 1


if __name__ == '__main__':raise SystemExit(main())

"""Qualify readiness21 metadata admission while the immutable full SDK builds."""
import ast
import hashlib
import importlib.util
import io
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
C = Path(r'C:\Projects\nmsdk-axone-control')
D = Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
CACHE = Path(r'C:\Projects\nmsdk-axone-timelearner')
BASE = Path(r'C:\Projects\nmsdk-axone-sdks\d23db61e')
SDK = BASE.parent / '686dbaf1'
OWN = C / 'packet-readiness324-source-03'
OWNER = C / 'packet-readiness324-source-owner-03'
OUT = D / 'Reviews/packet-readiness324-source-03'
PREFIX = 'Scripts/StructTrain/AxoneTimeLearner/'
FILES = [PREFIX + name for name in ('Run-Server15NativeGate.py',
    'packet_readiness_runtime_contract.py', 'test_packet_readiness_runtime_contract.py')]
GIT = Path(r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe')
os.environ.update(GIT_NO_LAZY_FETCH='1', PATH=str(GIT.parent) + os.pathsep + os.environ.get('PATH', ''))
sys.path.insert(0, str(BASE))
from Scripts.StructTrain.AxoneTimeLearner.windows_owned_worker import OwnedWorker
from Scripts.StructTrain.TimeLearner.runtime import source_closure


def read(path):
    path = Path(path)
    assert 0 < path.stat().st_size <= 1024**2
    return json.loads(path.read_bytes())


def record(path):
    path = Path(path)
    with path.open('rb') as stream:
        return dict(bytes=path.stat().st_size, sha256=hashlib.file_digest(stream, 'sha256').hexdigest())


def save(path, value):
    raw = (json.dumps(value, indent=2, sort_keys=True, allow_nan=False) + '\n').encode()
    assert len(raw) <= 1024**2
    with Path(path).open('xb') as stream:
        stream.write(raw)
        stream.flush()
        os.fsync(stream.fileno())


def git(repo, *args):
    return subprocess.check_output([str(GIT), '-c', 'gc.auto=0', '-c', 'maintenance.auto=false',
                                   '-C', str(repo), *args], creationflags=0x08000000)


def natural(job):
    return job['execution'] == 'completed' and job['validity'] == 'valid' and job['returncode'] == 0 and job['all_processes_closed'] and not job['descendants_terminated']


def worker():
    OUT.mkdir(exist_ok=False)
    state = dict(kind='axone_packet_readiness324_admission_source_qualification', finished=False, complete=False,
        models_executed=False, compiler_executed=False, inventory_command_repeated=False,
        artifacts_admitted=False, native21_started=False, full_P8_accepted=False)
    try:
        own = read(OWN/'source.json')
        assert record(__file__) == own['entry_record']
        for item in own['packs']:
            path = C/item['name']
            assert record(path) == {key: item[key] for key in ('bytes', 'sha256')}
            with path.open('rb') as stream:
                done = subprocess.run([str(GIT), '-C', str(CACHE), 'index-pack', '--stdin'],
                    stdin=stream, capture_output=True, creationflags=0x08000000)
            assert done.returncode == 0
        assert git(CACHE, 'show', own['root_commit'] + ':' + own['workspace_path']) == Path(__file__).read_bytes()
        ast.parse(Path(__file__).read_bytes())
        before = {name: source_closure(BASE.parent/name) for name in
            ('2d04abb4', '4429c5d8', '3fad7436', '732244a2', 'ce7def2e', 'b80d969b', 'd23db61e', '686dbaf1')}
        tools = OUT/'tools'
        tools.mkdir()
        for name in FILES:
            raw = git(CACHE, 'show', own['root_commit'] + ':' + name)
            ast.parse(raw)
            (tools/Path(name).name).write_bytes(raw)
        work = OUT/'fixtures'
        work.mkdir()
        os.environ.update(AXONE_READINESS_SOURCE=str(SDK), AXONE_READINESS_TOOLS=str(tools),
            AXONE_READINESS_WORK=str(work), AXONE_READINESS_TOOLS_COMMIT=own['root_commit'])
        sys.path.insert(0, str(tools))
        path = tools/'test_packet_readiness_runtime_contract.py'
        spec = importlib.util.spec_from_file_location('readiness324_source_checks', path)
        tests = importlib.util.module_from_spec(spec)
        sys.modules[spec.name] = tests
        spec.loader.exec_module(tests)
        stream = io.StringIO()
        result = unittest.TextTestRunner(stream=stream, verbosity=2).run(unittest.defaultTestLoader.loadTestsFromModule(tests))
        (OUT/'source-tests.log').write_text(stream.getvalue(), encoding='utf-8')
        state['source_tests'] = dict(tests_run=result.testsRun, failures=len(result.failures), errors=len(result.errors), skipped=len(result.skipped))
        assert state['source_tests'] == dict(tests_run=18, failures=0, errors=0, skipped=0)
        contract = sys.modules['packet_readiness_runtime_contract']
        metadata = dict(root_commit=own['root_commit'], records=[contract.source_record(tools, Path(name).name) |
            {'workspace_path': name} for name in contract.TOOLS])
        preview = contract.contract(SDK, metadata)
        source_admission = contract.admit_source(preview, SDK, tools/'Run-Server15NativeGate.py')
        save(OUT/'candidate-recipe.json', preview)
        assert before == {name: source_closure(BASE.parent/name) for name in before}
        state.update(complete=True, producer_root=own['root_commit'], compiled_root=contract.ROOT,
            expected_native_count=21, required_linked_inventory=344,
            all_eight_source_closures_unchanged=True, source_admission=source_admission,
            candidate_recipe_record=record(OUT/'candidate-recipe.json'),
            source_records=[dict(workspace_path=name, staged_name=Path(name).name, **record(tools/Path(name).name)) for name in FILES],
            first_native_requires_closed_build_artifact_admission_publication_and_capacity=True)
    except Exception:
        state['error'] = traceback.format_exc()
    state['finished'] = True
    save(OUT/'verification.json', state)
    return 0 if state['complete'] else 1


def main():
    if sys.argv[1:] == ['--worker']:
        return worker()
    assert not sys.argv[1:]
    own = read(OWN/'source.json')
    assert record(__file__) == own['entry_record']
    OWNER.mkdir(exist_ok=False)
    state = dict(kind='axone_packet_readiness324_source_owner', finished=False, complete=False, models_executed=False)
    try:
        with OwnedWorker(python=sys.executable, entry=Path(__file__), arguments=['--worker'],
            output=D/'Reviews/packet-readiness324-source-job-03', memory_bytes=1024**3,
            maximum_processes=8, maximum_wall_seconds=900) as owned:
            job = owned.wait()
        state['owned_job'] = job
        proof = read(OUT/'verification.json')
        state['verification'] = dict(path=str(OUT/'verification.json'), **record(OUT/'verification.json'))
        assert natural(job) and proof['finished'] and proof['complete']
        state['complete'] = True
    except Exception:
        state['error'] = traceback.format_exc()
    state['finished'] = True
    save(OWNER/'result.json', state)
    return 0 if state['complete'] else 1


if __name__ == '__main__':
    raise SystemExit(main())

"""Admit exact Git recipe bytes against the already accepted startup artifacts."""
import ast
import hashlib
import importlib
import json
import os
from pathlib import Path
import socket
import subprocess
import sys
import traceback

assert socket.gethostname().upper() == 'AQUA3060'
sys.dont_write_bytecode = True
C = Path(r'C:\Projects\nmsdk-axone-control')
D = Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
SDK = Path(r'C:\Projects\nmsdk-axone-sdks\d23db61e')
BASE = Path(r'C:\Projects\nmsdk-axone-sdks\2d04abb4')
CACHE = Path(r'C:\Projects\nmsdk-axone-timelearner')
OWN = C/'startup17-publication308-source-01'
OWNER = C/'startup17-publication308-owner-01'
OUT = D/'Reviews/startup17-publication308-01'
ARTIFACTS = D/'Reviews/startup-targeted307-artifacts-01'
TOOLS = D/'Reviews/startup-targeted307-source-01/tools'
RECIPE_BIN = '575f8e3dc57c6cbb7395b07e95e262b3cfa03c93'
RECIPE_NAME = 'Configs/SpikeSamples/StructTrain/AxoneTimeLearner/P8/startup17-d23db61e-v1/diagnostic-contract.json'
GIT = Path(r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe')
os.environ['PATH'] = str(GIT.parent)+os.pathsep+os.environ.get('PATH', '')
os.environ['GIT_NO_LAZY_FETCH'] = '1'
sys.path.insert(0, str(BASE))
from Scripts.StructTrain.TimeLearner.runtime import source_closure
from Scripts.StructTrain.AxoneTimeLearner.windows_owned_worker import OwnedWorker


def read(path):
    path = Path(path)
    assert 0 < path.stat().st_size <= 1024**2
    return json.loads(path.read_bytes())


def record(path):
    path = Path(path)
    with path.open('rb') as f:
        return dict(bytes=path.stat().st_size, sha256=hashlib.file_digest(f, 'sha256').hexdigest())


def save(path, value):
    raw = (json.dumps(value, indent=2, allow_nan=False)+'\n').encode()
    assert len(raw) <= 1024**2
    with Path(path).open('xb') as f:
        f.write(raw)
        f.flush()
        os.fsync(f.fileno())


def git(repo, *args):
    return subprocess.check_output([str(GIT), '-c', 'gc.auto=0', '-c', 'maintenance.auto=false',
                                   '-C', str(repo), *args], creationflags=0x08000000)


def natural(job):
    return job['execution'] == 'completed' and job['validity'] == 'valid' and job['returncode'] == 0 and job['all_processes_closed'] and not job['descendants_terminated']


def worker():
    OUT.mkdir(exist_ok=False)
    state = dict(kind='axone_startup17_exact_recipe_publication', finished=False, complete=False,
                 models_executed=False, compiler_repeated=False, source_tests_repeated=False,
                 inventory_command_repeated=False, native17_executed=False, full_P8_accepted=False)
    try:
        own = read(OWN/'source.json')
        assert record(__file__) == own['entry_record']
        for package in own['packs']:
            path = C/package['name']
            assert record(path) == {key: package[key] for key in ('bytes', 'sha256')}
            with path.open('rb') as f:
                result = subprocess.run([str(GIT), '-C', str(CACHE/package['repository_path']),
                                         'index-pack', '--stdin'], stdin=f, capture_output=True, creationflags=0x08000000)
            assert result.returncode == 0
        assert git(CACHE, 'show', own['root_commit']+':'+own['workspace_path']) == Path(__file__).read_bytes()
        ast.parse(Path(__file__).read_bytes())
        assert git(CACHE, 'rev-parse', own['root_commit']+':Bin').decode().strip() == RECIPE_BIN
        before = {name: source_closure(BASE.parent/name) for name in
                  ('2d04abb4', '4429c5d8', '3fad7436', '732244a2', 'ce7def2e', 'b80d969b', 'd23db61e')}
        source_proof = read(D/'Reviews/startup-targeted307-source-01/verification.json')
        assert source_proof['finished'] and source_proof['complete']
        assert source_proof['source_tests'] == dict(tests_run=12, failures=0, errors=0, skipped=0)
        for row in source_proof['source_records']:
            path = TOOLS/row['staged_name']
            assert record(path) == {key: row[key] for key in ('bytes', 'sha256')}
            assert git(CACHE, 'show', source_proof['producer_root']+':'+row['workspace_path']) == path.read_bytes()
        sys.path.insert(0, str(TOOLS))
        helper = importlib.import_module('startup_targeted_contract')
        assert Path(helper.__file__).resolve() == (TOOLS/'startup_targeted_contract.py').resolve()
        raw = git(CACHE/'Bin', 'show', RECIPE_BIN+':'+RECIPE_NAME)
        assert raw == (ARTIFACTS/'diagnostic-contract.json').read_bytes()
        assert dict(bytes=len(raw), sha256=hashlib.sha256(raw).hexdigest()) == dict(
            bytes=9559, sha256='e77bf44204848f04013ffaec05e03baf1343ae44fd9e27027d7c927b366ee276')
        recipe = json.loads(raw)
        admission = helper.admit_runtime(recipe, SDK, TOOLS/'Run-Server15NativeGate.py', data=D,
            runtime=D/'Runtime'/helper.PROJECTION_NAME,
            cache=Path(r'C:\Projects\nmsdk-axone-builds')/helper.BUILD_NAME/'CMakeCache.txt',
            wall_seconds=86400, memory_bytes=8*1024**3, partition='all', case_id=None)
        save(OUT/'diagnostic-contract.json', recipe)
        assert (OUT/'diagnostic-contract.json').read_bytes() == raw
        assert before == {name: source_closure(BASE.parent/name) for name in before}
        publication = dict(kind='axone_startup17_published_recipe', producer_root=own['root_commit'],
            bin_commit=RECIPE_BIN, workspace_path=RECIPE_NAME,
            record=dict(bytes=len(raw), sha256=hashlib.sha256(raw).hexdigest()),
            path=str(OUT/'diagnostic-contract.json'))
        save(OWN/'publication.json', publication)
        state.update(complete=True, producer_root=own['root_commit'], publication=publication,
            admission=admission, exact_git_recipe_bytes_verified=True, all_seven_sdks_unchanged=True,
            native17_and_science_still_required=True)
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
    state = dict(kind='axone_startup17_publication_owner', finished=False, complete=False, models_executed=False)
    try:
        with OwnedWorker(python=sys.executable, entry=Path(__file__), arguments=['--worker'],
                         output=D/'Reviews/startup17-publication308-job-01', memory_bytes=2*1024**3,
                         maximum_processes=16, maximum_wall_seconds=900) as owned:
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

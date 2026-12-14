"""Read exact Git publication of already qualified declarations; no regeneration."""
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
SDK = C.parent/'nmsdk-axone-sdks/686dbaf1'
CACHE = C.parent/'nmsdk-axone-timelearner'
OWN = C/'p8-evaluation428-publication-source-01'
OWNER = C/'p8-evaluation428-publication-owner-01'
OUT = D/'Reviews/p8-evaluation428-publication-01'
QUALIFIED = D/'Reviews/p8-evaluation428-qualification-01'
GIT = Path(r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe')
os.environ.update(GIT_NO_LAZY_FETCH='1', GIT_OPTIONAL_LOCKS='0', PATH=str(GIT.parent)+os.pathsep+os.environ.get('PATH', ''))
sys.path[:0] = [str(OWN), str(SDK)]
from native_test_extension import git, read, record, save
from Scripts.StructTrain.AxoneTimeLearner.windows_owned_worker import OwnedWorker
from Scripts.StructTrain.TimeLearner.runtime import source_closure


def natural(job):
    return (job['execution'] == 'completed' and job['validity'] == 'valid' and job['returncode'] == 0 and
            job['all_processes_closed'] and not job['descendants_terminated'])


def worker():
    OUT.mkdir(exist_ok=False)
    state = dict(complete=False, models_executed=False, compiler_executed=False,
        source_tests_repeated=False, generation_repeated=False, full_P8_accepted=False)
    try:
        before = source_closure(SDK); own = read(OWN/'source.json')
        assert record(__file__) == own['entry_record']
        for package in own['packs']:
            path = OWN/package['name']; assert record(path) == {k: package[k] for k in ('bytes', 'sha256')}
            with path.open('rb') as stream:
                done = subprocess.run([str(GIT), '-C', str(CACHE/package['repository_path']), 'index-pack', '--stdin'],
                    stdin=stream, capture_output=True, creationflags=0x08000000)
            assert done.returncode == 0, done.stderr.decode(errors='replace')
        assert Path(__file__).read_bytes() == git(GIT, CACHE, 'show', own['root_commit']+':'+own['workspace_path'])
        assert git(GIT, CACHE, 'rev-parse', own['root_commit']+':Bin').decode().strip() == own['bin_commit']
        owner_path = C/'p8-evaluation428-owner-01/result.json'
        proof_path = QUALIFIED/'verification.json'
        owner = read(owner_path); proof = read(proof_path)
        assert owner['complete'] and owner['finished'] and natural(owner['owned_job'])
        assert owner['verification'] == dict(path=str(proof_path), **record(proof_path))
        assert proof['complete'] and proof['finished'] and proof['producer_root'] == '01e5638a1bf6011ddfc9ab9f455148b337ffb920'
        assert proof['source_tests'] == dict(tests_run=14, failures=0, errors=0, skipped=0)
        assert proof['declaration_count'] == 400 and proof['reproducible_exact_bytes'] is True
        ref = proof['generated_index']; path = Path(ref['path'])
        assert record(path) == {k: ref[k] for k in ('bytes', 'sha256')}
        index = read(path); prefix = 'Configs/SpikeSamples/StructTrain/AxoneTimeLearner/P8/independent-evaluation-source-v1/'
        assert index['kind'] == 'axone_p8_independent_evaluation_source_index' and index['panel_count'] == 400
        assert index['runtime_execution_allowed'] is False and index['generator_source_root'] == proof['producer_root']
        assert git(GIT, CACHE/'Bin', 'show', own['bin_commit']+':'+prefix+'index.json') == path.read_bytes()
        assert len(index['declarations']) == 400
        total = 0; names = set()
        import hashlib
        for row in index['declarations']:
            name = row['workspace_path']; assert name.startswith(prefix) and '..' not in Path(name).parts and name not in names
            names.add(name); original = QUALIFIED/'generated'/name
            expected = {k: row[k] for k in ('bytes', 'sha256')}; assert record(original) == expected
            raw = git(GIT, CACHE/'Bin', 'show', own['bin_commit']+':'+name)
            assert dict(bytes=len(raw), sha256=hashlib.sha256(raw).hexdigest()) == expected
            assert raw == original.read_bytes(); total += len(raw)
        assert total == proof['declaration_bytes']
        inv_path = Path(proof['input_inventory']['path'])
        assert record(inv_path) == {k: proof['input_inventory'][k] for k in ('bytes', 'sha256')}
        for name, expected in read(inv_path).items():
            raw = git(GIT, CACHE/'Bin', 'show', own['bin_commit']+':'+name)
            assert dict(bytes=len(raw), sha256=hashlib.sha256(raw).hexdigest()) == expected
        assert source_closure(SDK) == before
        state.update(complete=True, producer_root=own['root_commit'], published_bin_commit=own['bin_commit'],
            qualification=dict(path=str(proof_path), **record(proof_path)),
            qualified_owner=dict(path=str(owner_path), **record(owner_path)),
            declaration_count=400, declaration_bytes=total, all_401_git_files_exactly_verified=True,
            all_406_input_git_files_unchanged=True, base_sdk_unchanged=True,
            scientific_Test_performed=False, runtime_execution_allowed=False)
    except Exception: state['error'] = traceback.format_exc()
    state['finished'] = True; save(OUT/'verification.json', state)
    return 0 if state['complete'] else 1


def main():
    if sys.argv[1:] == ['--worker']: return worker()
    assert not sys.argv[1:]; OWNER.mkdir(exist_ok=False)
    state = dict(complete=False, models_executed=False, full_P8_accepted=False)
    try:
        with OwnedWorker(python=sys.executable, entry=Path(__file__), arguments=['--worker'],
                         output=C/'p8-evaluation428-publication-job-01', memory_bytes=1024**3,
                         maximum_processes=16, maximum_wall_seconds=1800) as owned:
            job = owned.wait()
        state['owned_job'] = job
        if (OUT/'verification.json').is_file():
            state['verification'] = dict(path=str(OUT/'verification.json'), **record(OUT/'verification.json'))
            state['complete'] = natural(job) and read(OUT/'verification.json')['complete']
    except Exception: state['error'] = traceback.format_exc()
    state['finished'] = True; save(OWNER/'result.json', state)
    return 0 if state['complete'] else 1


if __name__ == '__main__': raise SystemExit(main())

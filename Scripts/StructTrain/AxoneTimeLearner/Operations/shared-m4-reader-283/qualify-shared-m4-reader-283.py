"""Bounded source-only qualification; no compiler or physical replay."""
import ast, hashlib, importlib, io, json, os, socket, subprocess, sys, traceback, unittest
from pathlib import Path

assert socket.gethostname().upper() == 'AQUA3060'
sys.dont_write_bytecode = True
C = Path(r'C:\Projects\nmsdk-axone-control')
D = Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
SDK = Path(r'C:\Projects\nmsdk-axone-sdks\2d04abb4')
CACHE = Path(r'C:\Projects\nmsdk-axone-timelearner')
OWN = C / 'shared-m4-reader283-source-01'
OWNER = C / 'shared-m4-reader283-owner-01'
REVIEW = D / 'Reviews/shared-m4-reader283-source-01'
GIT = Path(r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe')
os.environ['PATH'] = str(GIT.parent) + os.pathsep + os.environ.get('PATH', '')
sys.path.insert(0, str(SDK))
from Scripts.StructTrain.TimeLearner.runtime import source_closure
from Scripts.StructTrain.AxoneTimeLearner.windows_owned_worker import OwnedWorker

FILES = ['Scripts/StructTrain/AxoneTimeLearner/shared_m4_observation.py',
         'Scripts/StructTrain/AxoneTimeLearner/test_shared_m4_observation.py',
         'Scripts/StructTrain/AxoneTimeLearner/archived_axone_wiring.py',
         'Scripts/StructTrain/AxoneTimeLearner/test_archived_axone_wiring.py',
         'Scripts/StructTrain/TimeLearner/model_identity.py', 'Scripts/StructTrain/TimeLearner/native_evidence.py',
         'Scripts/StructTrain/AxoneTimeLearner/Operations/shared-m4-reader-283/qualify-shared-m4-reader-283.py']


def small(path):
    assert Path(path).stat().st_size <= 1024**2
    return json.loads(Path(path).read_bytes())


def record(path):
    with Path(path).open('rb') as stream:
        return dict(bytes=Path(path).stat().st_size, sha256=hashlib.file_digest(stream, 'sha256').hexdigest())


def save(path, value):
    path.write_text(json.dumps(value, indent=2)+'\n')


def git(repository, *arguments):
    return subprocess.check_output([str(GIT), '-c', 'gc.auto=0', '-c', 'maintenance.auto=false', '-C', str(repository), *arguments], creationflags=0x08000000)


def cpp(root, pulse):
    result = {}
    for repo, commit, prefix, dest in ((CACHE, root, 'Tests/Integration', ''),
                                      (CACHE/'Libraries/Nmsdk-PulseLib', pulse, 'Core', 'Libraries/Nmsdk-PulseLib/')):
        for item in git(repo, 'ls-tree', '-r', '-z', commit, '--', prefix).split(b'\0'):
            if not item:
                continue
            meta, name = item.split(b'\t', 1)
            mode, kind, oid = meta.decode().split()
            assert mode in ('100644', '100755') and kind == 'blob'
            result[dest+name.decode()] = oid
    return result


def worker():
    REVIEW.mkdir(exist_ok=False)
    state = dict(kind='axone_shared_m4_observation_source_qualification', finished=False, complete=False, models_executed=False,
                 compilers_executed=False, real_M4_artifacts_read=False, full_case_replay_verified=False, full_P8_accepted=False)
    try:
        manifest = small(OWN/'source.json')
        assert record(__file__) == manifest['entry_record']
        pack = C/manifest['pack']['name']
        assert record(pack) == {k: manifest['pack'][k] for k in ('bytes', 'sha256')}
        with pack.open('rb') as stream:
            done = subprocess.run([str(GIT), '-C', str(CACHE), 'index-pack', '--stdin'], stdin=stream, capture_output=True, creationflags=0x08000000)
        assert done.returncode == 0
        root = manifest['root_commit']
        before = source_closure(SDK)
        assert before['root']['head'] == '2d04abb47fb0feca0782f0986bd7c254aa43c8aa'
        assert all(r['status'] == '' and ('recorded_gitlink' not in r or r['head'] == r['recorded_gitlink']) for r in before.values())
        pulse = git(CACHE, 'rev-parse', root+':Libraries/Nmsdk-PulseLib').decode().strip()
        assert pulse == '67de11685dbbdbf6da35a5507b976c165af7474a'
        assert git(CACHE, 'rev-parse', before['root']['head']+':Libraries/Nmsdk-PulseLib').decode().strip() == pulse
        namespace = cpp(root, pulse)
        assert len(namespace) == 614 and namespace == cpp(before['root']['head'], pulse)
        source = REVIEW/'source'
        records = []
        for name in FILES:
            raw = git(CACHE, 'show', root+':'+name)
            ast.parse(raw)
            path = source/name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(raw)
            records.append(dict(path=name, **record(path)))
        assert (source/FILES[-1]).read_bytes() == Path(__file__).read_bytes()
        for name in FILES[2:6]:
            assert (source/name).read_bytes() == (SDK/name).read_bytes().replace(b'\r\n', b'\n')
        sys.path[:0] = [str(source/'Scripts/StructTrain/AxoneTimeLearner'), str(source)]
        module = importlib.import_module('shared_m4_observation')
        assert Path(module.__file__).resolve() == (source/FILES[0]).resolve()
        suite = unittest.defaultTestLoader.loadTestsFromName('test_shared_m4_observation')
        log = io.StringIO()
        tested = unittest.TextTestRunner(stream=log, verbosity=2).run(suite)
        (REVIEW/'source-tests.log').write_text(log.getvalue())
        state['source_tests'] = dict(tests_run=tested.testsRun, failures=len(tested.failures), errors=len(tested.errors), skipped=len(tested.skipped))
        assert tested.testsRun == 39 and tested.wasSuccessful() and not tested.skipped
        assert source_closure(SDK) == before
        assert all(record(source/r['path']) == {k: r[k] for k in ('bytes', 'sha256')} for r in records)
        state.update(complete=True, producer_root=root, source_records=records, CPP_namespace_files=614, CPP_unchanged_from_compiled_producer=True,
                     SDK_source_unchanged=True, parsed_source_files=len(FILES), existing_dependency_files_unchanged=4,
                     qualification_scope='synthetic_metadata_streams_and_graph_documents_only')
    except Exception:
        state['error'] = traceback.format_exc()
    state['finished'] = True
    save(REVIEW/'verification.json', state)
    return 0 if state['complete'] else 1


def main():
    if sys.argv[1:] == ['--worker']:
        return worker()
    assert not sys.argv[1:]
    manifest = small(OWN/'source.json')
    assert record(__file__) == manifest['entry_record']
    OWNER.mkdir(exist_ok=False)
    state = dict(kind='axone_shared_m4_reader_source_owner', finished=False, complete=False, models_executed=False)
    save(OWNER/'result.json', state)
    try:
        with OwnedWorker(python=sys.executable, entry=Path(__file__), arguments=['--worker'], output=D/'Reviews/shared-m4-reader283-job-01',
                         memory_bytes=2*1024**3, maximum_processes=16, maximum_wall_seconds=1800) as owned:
            job = owned.wait()
        state['owned_job'] = job
        proof = small(REVIEW/'verification.json')
        state['verification'] = proof
        assert job['execution'] == 'completed' and job['validity'] == 'valid' and job['returncode'] == 0
        assert job['all_processes_closed'] and not job['descendants_terminated'] and proof['finished'] and proof['complete']
        state['complete'] = True
    except Exception:
        state['error'] = traceback.format_exc()
    state['finished'] = True
    save(OWNER/'result.json', state)
    return 0 if state['complete'] else 1


if __name__ == '__main__':
    raise SystemExit(main())

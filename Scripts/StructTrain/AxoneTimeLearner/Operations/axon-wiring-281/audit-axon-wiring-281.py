"""Finite all260 archive audit under a Windows Job; never execute a neuron."""
import ast, hashlib, importlib, io, json, os, shutil, socket, subprocess, sys, traceback, unittest
from collections import Counter
from pathlib import Path

assert socket.gethostname().upper() == 'AQUA3060'
sys.dont_write_bytecode = True
C = Path(r'C:\Projects\nmsdk-axone-control')
D = Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
SDK = Path(r'C:\Projects\nmsdk-axone-sdks\3fad7436')
ACTIVE = Path(r'C:\Projects\nmsdk-axone-sdks\ce7def2e')
CACHE = Path(r'C:\Projects\nmsdk-axone-timelearner')
GIT = Path(r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe')
os.environ['PATH'] = str(GIT.parent) + os.pathsep + os.environ.get('PATH', '')
sys.path.insert(0, str(SDK))
from Scripts.StructTrain.TimeLearner.runtime import source_closure
from Scripts.StructTrain.AxoneTimeLearner.windows_owned_worker import OwnedWorker

SOURCE = C / 'axon-wiring281-audit-source-01'
OWNER = C / 'axon-wiring281-audit-owner-01'
REVIEW = D / 'Reviews/axon-wiring281-all260-01'
BIN = 'dac86a070a17d1d320fab585c3715d84154b1b85'
INDEX = 'Configs/SpikeSamples/StructTrain/AxoneTimeLearner/P6/main-axone-evaluation-index.json'
FILES = ['Scripts/StructTrain/AxoneTimeLearner/archived_axone_wiring.py',
         'Scripts/StructTrain/AxoneTimeLearner/test_archived_axone_wiring.py',
         'Scripts/StructTrain/AxoneTimeLearner/Operations/axon-wiring-281/audit-axon-wiring-281.py']


def small(path):
    assert Path(path).stat().st_size <= 1024**2
    return json.loads(Path(path).read_bytes())


def record(path):
    path = Path(path)
    with path.open('rb') as stream:
        return dict(bytes=path.stat().st_size, sha256=hashlib.file_digest(stream, 'sha256').hexdigest())


def save(path, value):
    text = json.dumps(value, indent=2) + '\n'
    assert len(text.encode()) <= 1024**2
    path.write_text(text)


def git(repo, *args):
    return subprocess.check_output([str(GIT), '-c', 'gc.auto=0', '-c', 'maintenance.auto=false', '-C', str(repo), *args], creationflags=0x08000000)


def batch(repo, specifications):
    raw = subprocess.check_output([str(GIT), '-C', str(repo), 'cat-file', '--batch'], input=('\n'.join(specifications) + '\n').encode(), creationflags=0x08000000)
    assert len(raw) <= 8*1024**2
    offset, result = 0, []
    for spec in specifications:
        end = raw.index(b'\n', offset)
        header = raw[offset:end].split()
        assert len(header) == 3 and header[1] == b'blob'
        size = int(header[2])
        offset = end + 1
        blob = raw[offset:offset+size]
        assert len(blob) == size and hashlib.sha1(b'blob ' + str(size).encode() + b'\0' + blob).hexdigest().encode() == header[0]
        offset += size
        assert raw[offset:offset+1] == b'\n'
        offset += 1
        result.append(blob)
    assert offset == len(raw)
    return result


def worker():
    REVIEW.mkdir(exist_ok=False)
    state = dict(kind='axone_archived_internal_synapse_wiring_audit', finished=False, complete=False, models_executed=False,
                 training_repeated=False, source_archives_modified=False, archives_loaded_into_simulator=False,
                 old_training_or_native_verdict_promoted=False, sealed_pointer_reverified=False,
                 node_deletion_numerical_equivalence_verified=False, dynamic_synapse_activity_measured=False,
                 full_P8_accepted=False, cases=[])
    try:
        manifest = small(SOURCE / 'source.json')
        assert record(__file__) == manifest['entry_record']
        pack = C / manifest['pack']['name']
        assert record(pack) == {k: manifest['pack'][k] for k in ('bytes', 'sha256')}
        with pack.open('rb') as stream:
            done = subprocess.run([str(GIT), '-C', str(CACHE), 'index-pack', '--stdin'], stdin=stream, capture_output=True, creationflags=0x08000000)
        assert done.returncode == 0
        before = {str(p): source_closure(p) for p in (SDK, ACTIVE)}
        root = manifest['root_commit']
        assert git(CACHE, 'rev-parse', root + ':Bin').decode().strip() == BIN
        projection = REVIEW / 'source'
        inputs = []
        for name, blob in zip(FILES, batch(CACHE, [root + ':' + name for name in FILES])):
            ast.parse(blob)
            path = projection / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(blob)
            inputs.append(dict(path=name, **record(path)))
        assert (projection / FILES[-1]).read_bytes() == Path(__file__).read_bytes()
        for name in ('Scripts/StructTrain/TimeLearner/model_identity.py', 'Scripts/StructTrain/TimeLearner/native_evidence.py'):
            assert git(CACHE, 'show', root + ':' + name) == (SDK / name).read_bytes().replace(b'\r\n', b'\n')
            inputs.append(dict(path=str(SDK / name), **record(SDK / name)))
        sys.path.insert(0, str(projection / 'Scripts/StructTrain/AxoneTimeLearner'))
        audit = importlib.import_module('archived_axone_wiring')
        suite = unittest.defaultTestLoader.loadTestsFromName('test_archived_axone_wiring')
        log = io.StringIO()
        checked = unittest.TextTestRunner(stream=log, verbosity=2).run(suite)
        (REVIEW / 'source-tests.log').write_text(log.getvalue())
        state['source_tests'] = dict(tests_run=checked.testsRun, failures=len(checked.failures), errors=len(checked.errors), skipped=len(checked.skipped))
        assert checked.testsRun == 19 and checked.wasSuccessful() and not checked.skipped
        state.update(producer_root=root, bin_commit=BIN, source_inputs=inputs, phase='reading_byte_bound_archives')
        save(REVIEW / 'verification.json', state)
        index_raw = git(CACHE / 'Bin', 'show', BIN + ':' + INDEX)
        index = audit.strict_json(index_raw)
        assert index['kind'] == 'axone_main_evaluation_index' and len(index['configurations']) == 260
        rows = sorted(index['configurations'].items())
        specifications = [BIN + ':' + ref['workspace_path'][4:] for _, ref in rows]
        assert all(ref['workspace_path'].startswith('Bin/Configs/SpikeSamples/StructTrain/AxoneTimeLearner/P6/main-axone-evaluation-v3/') for _, ref in rows)
        conditions = batch(CACHE / 'Bin', specifications)
        provenance, total = Counter(), Counter()
        all_archive_refs = []
        for (case_id, ref), blob in zip(rows, conditions):
            row = dict(case_id=case_id, complete=False)
            try:
                canonical = blob.replace(b'\r\n', b'\n')
                assert len(canonical) == ref['canonical_lf_bytes'] and audit.sha(canonical) == ref['canonical_lf_sha256']
                condition = audit.strict_json(blob)
                assert condition['id'] == case_id and condition['frequency_hz'] == 20000
                binding = condition['training_binding']
                artifact = binding['archive']
                path = audit.member(D, artifact['data_relative_path'])
                assert path.stat().st_size <= 8*1024**2
                archive = audit.decode_bound(path.read_bytes(), artifact)
                summary = audit.audit_archive(archive)
                stored = dict(bytes=artifact['stored_bytes'], sha256=artifact['stored_sha256'])
                assert record(path) == stored
                all_archive_refs.append((path, stored))
                kind = binding.get('provenance_kind', 'direct_training_v1')
                provenance[kind] += 1
                for key in ('segments', 'internal_synapses', 'unconnected_zero_inputs', 'unconnected_zero_weight_inputs', 'rest_outputs_zero', 'internal_trainers', 'direct_segment_wirings'):
                    total[key] += summary[key]
                row.update(complete=True, provenance_kind=kind, original_training_complete=binding['training_complete'],
                           archive_reference=artifact, wiring=summary)
            except Exception:
                row['error'] = traceback.format_exc()
            state['cases'].append(row)
            if len(state['cases']) % 10 == 0:
                save(REVIEW / 'verification.json', state)
        assert all(record(path) == expected for path, expected in all_archive_refs)
        assert all(source_closure(p) == before[str(p)] for p in (SDK, ACTIVE))
        assert all(record(projection / r['path']) == {k: r[k] for k in ('bytes', 'sha256')} for r in inputs[:3])
        state.update(case_count=len(state['cases']), passed=sum(r['complete'] for r in state['cases']),
                     provenance_counts=dict(provenance), totals=dict(total), frozen_SDKs_unchanged=True,
                     all_read_archives_still_equal=True, bin_index=dict(path=INDEX, bytes=len(index_raw), sha256=audit.sha(index_raw)))
        assert state['case_count'] == state['passed'] == 260
        state.update(complete=True, phase='all260_stock_wiring_and_saved_rest_inputs_verified')
    except Exception:
        state['error'] = traceback.format_exc()
    state['finished'] = True
    save(REVIEW / 'verification.json', state)
    return 0 if state['complete'] else 1


def main():
    if sys.argv[1:] == ['--worker']:
        return worker()
    assert not sys.argv[1:]
    manifest = small(SOURCE / 'source.json')
    assert record(__file__) == manifest['entry_record']
    OWNER.mkdir(exist_ok=False)
    state = dict(kind='axone_archived_wiring_audit_owner', finished=False, complete=False, models_executed=False)
    save(OWNER / 'result.json', state)
    try:
        assert shutil.disk_usage(D).free >= 64*1024**3
        with OwnedWorker(python=sys.executable, entry=Path(__file__), arguments=['--worker'], output=D / 'Reviews/axon-wiring281-all260-job-01',
                         memory_bytes=1024**3, maximum_processes=8, maximum_wall_seconds=1800) as owned:
            job = owned.wait()
        state['owned_job'] = job
        proof = small(REVIEW / 'verification.json')
        state['verification'] = dict(path=str(REVIEW / 'verification.json'), **record(REVIEW / 'verification.json'))
        assert job['execution'] == 'completed' and job['validity'] == 'valid' and job['returncode'] == 0
        assert job['all_processes_closed'] and not job['descendants_terminated'] and proof['finished'] and proof['complete']
        state.update(complete=True, cases=proof['case_count'], totals=proof['totals'], source_tests=proof['source_tests'])
    except Exception:
        state['error'] = traceback.format_exc()
    state['finished'] = True
    save(OWNER / 'result.json', state)
    return 0 if state['complete'] else 1


if __name__ == '__main__':
    raise SystemExit(main())

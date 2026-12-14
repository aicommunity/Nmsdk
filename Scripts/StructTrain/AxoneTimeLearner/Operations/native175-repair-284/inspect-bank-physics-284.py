"""Bounded read of retained failed-bank traces, without model execution."""
import ast
import csv
import hashlib
import json
import math
import os
import socket
import subprocess
import sys
import traceback
from pathlib import Path

assert socket.gethostname().upper() == 'AQUA3060'
sys.dont_write_bytecode = True
C = Path(r'C:\Projects\nmsdk-axone-control')
D = Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
SDK = Path(r'C:\Projects\nmsdk-axone-sdks\2d04abb4')
CACHE = Path(r'C:\Projects\nmsdk-axone-timelearner')
OWN = C / 'native175-repair284-physics-source-01'
OWNER = C / 'native175-repair284-physics-owner-01'
REVIEW = D / 'Reviews/native175-repair284-physics-01'
NATIVE = D / 'NativeChecks/private-peer-foundations175-ce7def2e-01/native-gate'
GIT = Path(r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe')
os.environ['PATH'] = str(GIT.parent) + os.pathsep + os.environ.get('PATH', '')
sys.path.insert(0, str(SDK))
from Scripts.StructTrain.AxoneTimeLearner.windows_owned_worker import OwnedWorker


def small(path):
    assert 0 < path.stat().st_size <= 1024**2
    return json.loads(path.read_bytes())


def record(path):
    with path.open('rb') as stream:
        return dict(bytes=path.stat().st_size, sha256=hashlib.file_digest(stream, 'sha256').hexdigest())


def save(path, value):
    raw = (json.dumps(value, indent=2) + '\n').encode()
    assert len(raw) <= 1024**2
    with path.open('xb') as stream:
        stream.write(raw)


def trace(path, header):
    before = record(path)
    assert 0 < before['bytes'] <= 1024**2
    with path.open(encoding='utf-8-sig', newline='') as stream:
        reader = csv.reader(stream)
        if header:
            assert next(reader) == ['tick', 'time', 'source', 'path1', 'path2', 'soma1', 'soma2', 'lt_input', 'neuron_output']
        lo = [math.inf] * 9
        hi = [-math.inf] * 9
        high = [False] * 4
        edges = [[] for _ in range(4)]
        count = 0
        extra_columns = set()
        for row in reader:
            assert len(row) in (9, 12) and (not header or len(row) == 9)
            values = [float(v) for v in row]
            assert all(math.isfinite(v) for v in values)
            assert values[0] == count and abs(values[1] - count / 2000) <= 1e-12
            extra_columns.add(len(row) - 9)
            for i, value in enumerate(values[:9]):
                lo[i] = min(lo[i], value)
                hi[i] = max(hi[i], value)
            for i, column in enumerate((2, 3, 4, 8)):
                now = values[column] > .5
                if now and not high[i]:
                    edges[i].append(count)
                high[i] = now
            count += 1
            assert count <= 601
    assert count == 601 and all(not v for v in high)
    assert edges[0] and len(edges[0]) == len(edges[1]) == len(edges[2]) == 2
    assert record(path) == before
    return dict(name=path.name, path=str(path), **before, rows=count,
                extra_column_counts=sorted(extra_columns),
                soma1_range=[lo[5], hi[5]], soma2_range=[lo[6], hi[6]],
                decision_potential_range=[lo[7], hi[7]],
                neuron_output_range=[lo[8], hi[8]],
                source_onsets=edges[0], first_terminal_onsets=edges[1],
                last_terminal_onsets=edges[2], receiver_output_onsets=edges[3])


def worker():
    REVIEW.mkdir(exist_ok=False)
    state = dict(kind='axone_native175_retained_bank_physics_inspection', finished=False,
                 complete=False, models_executed=False, training_repeated=False,
                 threshold_edited=False, original_failure_promoted=False, cases=[])
    try:
        manifest = small(OWN / 'source.json')
        assert record(Path(__file__)) == manifest['entry_record']
        pack = C / manifest['pack']['name']
        assert record(pack) == {k: manifest['pack'][k] for k in ('bytes', 'sha256')}
        with pack.open('rb') as stream:
            done = subprocess.run([str(GIT), '-C', str(CACHE), 'index-pack', '--stdin'],
                                  stdin=stream, capture_output=True, creationflags=0x08000000)
        assert done.returncode == 0
        raw = subprocess.check_output([str(GIT), '-C', str(CACHE), 'show',
                                       manifest['root_commit'] + ':' + manifest['workspace_path']], creationflags=0x08000000)
        assert raw == Path(__file__).read_bytes()
        ast.parse(raw)
        previous = small(D / 'Reviews/native175-repair284-inspection-01/verification.json')
        assert previous['finished'] and previous['complete'] and previous['exact_case_count'] == 4
        job = small(NATIVE / 'process/result.json')
        assert job['all_processes_closed'] and job['returncode'] == 1
        for mode in ('Ns', 'Rs'):
            for peer in (False, True):
                name = ('Actual' + mode + 'BankReplacementRefreshesOnlyItsRetainedFeedbackReceiver' if peer
                        else 'Actual' + mode + 'NormalizationWritesHaveADistinctDomain')
                directory = NATIVE / 'native' / ('AxoneNativeProbe' if peer else 'AxoneManagedTraining') / name
                prefix = 'private-peer-window' if peer else 'probe'
                paths = sorted(directory.glob(prefix + '*.csv'), key=lambda p: int(p.stem[len(prefix):]))
                assert len(paths) == (9 if peer else 6)
                state['cases'].append(dict(test=name, family='peer' if peer else 'managed',
                                           windows=[trace(path, not peer) for path in paths]))
        state.update(complete=True, producer_root=manifest['root_commit'],
                     exact_case_count=len(state['cases']), physical_windows=30,
                     samples=30 * 601, original_traces_unchanged=True)
    except Exception:
        state['error'] = traceback.format_exc()
    state['finished'] = True
    save(REVIEW / 'verification.json', state)
    return 0 if state['complete'] else 1


def main():
    if sys.argv[1:] == ['--worker']:
        return worker()
    assert not sys.argv[1:]
    manifest = small(OWN / 'source.json')
    assert record(Path(__file__)) == manifest['entry_record']
    OWNER.mkdir(exist_ok=False)
    state = dict(kind='axone_native175_bank_physics_inspection_owner', finished=False,
                 complete=False, models_executed=False)
    save(OWNER / 'initial.json', state)
    try:
        with OwnedWorker(python=sys.executable, entry=Path(__file__), arguments=['--worker'],
                         output=D / 'Reviews/native175-repair284-physics-job-01',
                         memory_bytes=1024**3, maximum_processes=16, maximum_wall_seconds=900) as owned:
            job = owned.wait()
        state['owned_job'] = job
        proof = small(REVIEW / 'verification.json')
        state['verification'] = dict(path=str(REVIEW / 'verification.json'), **record(REVIEW / 'verification.json'))
        assert job['execution'] == 'completed' and job['validity'] == 'valid' and job['returncode'] == 0
        assert job['all_processes_closed'] and not job['descendants_terminated'] and proof['finished'] and proof['complete']
        state['complete'] = True
    except Exception:
        state['error'] = traceback.format_exc()
    state['finished'] = True
    save(OWNER / 'result.json', state)
    return 0 if state['complete'] else 1


if __name__ == '__main__':
    raise SystemExit(main())

"""Run on Elder via python3 -B -. Test only admission and release with injected contention."""
import ast
import hashlib
import json
import sqlite3
import sys
import time
from pathlib import Path
from unittest.mock import Mock

base = Path('/home/user/dendr-timelearner2')
sdk = Path('/mnt/disk4tb/Nmsdk-DendrTimeLearner-2-Work/sdk/short20k-sdk-20261212-a1')
controls = [base / 'controls' / f'short20k-{role}-archive-bridge-20261212-a3'
            for role in ('search', 'evaluation')]
job = 'short20k-archive-contracts-20261212-a1'
out = base / 'readbacks' / job
sys.path.insert(0, str(sdk))
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations, ReservationError

main = Reservations.open_existing(Path('/home/user/timelearner-refactor/resource-reservations.sqlite3'))
resources = [dict(path=str(p), access='read') for p in [sdk, *controls]]
resources.append(dict(path=str(out), access='write'))
lease = main.reserve('dtl2-'+job, resources, ttl_seconds=600,
                     demands=dict(memory_bytes=1024**3, disk_bytes=32*1024**2, slots=1))
try:
    out.mkdir()
    def read_worker(c):
        data = (c/'worker.py').read_bytes()
        q = json.loads((c/'request.json').read_bytes())
        assert q['job_id'] == c.name and hashlib.sha256(data).hexdigest() == q['worker_sha256']
        return data

    source = read_worker(controls[0])
    assert source == read_worker(controls[1])
    functions = [n for n in ast.parse(source).body
                 if isinstance(n, ast.FunctionDef) and n.name in ('reserve_bounded', 'release')]
    assert len(functions) == 2
    checks = []
    locked = sqlite3.OperationalError('database is locked')
    full = ReservationError('reservation_capacity_exhausted')
    conflict = ReservationError('reservation_resource_conflict')
    unknown = ReservationError('invalid_owner')
    io = sqlite3.OperationalError('disk I/O error')
    for test, action, errors, expected, calls in [
        ('mixed_contention', 'reserve', [full, conflict, locked], None, 4),
        ('no_admission_after_deadline', 'reserve', [full]*4, TimeoutError, 4),
        ('bad_owner', 'reserve', [unknown], ReservationError, 1),
        ('storage_error', 'reserve', [io], sqlite3.OperationalError, 1),
        ('release_after_lock', 'release', [locked], None, 2),
        ('release_lock_timeout', 'release', [locked]*61, sqlite3.OperationalError, 61),
        ('release_io_error', 'release', [io], sqlite3.OperationalError, 1),
    ]:
        clock = Mock()
        elapsed = [0]
        clock.monotonic = lambda: elapsed[0]
        clock.sleep = lambda seconds: elapsed.__setitem__(0, elapsed[0]+seconds)
        ns = dict(time=clock, deadline=8, progress=Mock(), ident=test,
                  ReservationError=ReservationError, sqlite3=sqlite3)
        exec(compile(ast.Module(body=functions, type_ignores=[]), 'frozen-archive', 'exec'), ns)
        fake = Mock()
        method = getattr(fake, action)
        method.side_effect = errors + ['accepted']
        try:
            if action == 'reserve':
                assert ns['reserve_bounded'](fake, 'test', ttl_seconds=5) == 'accepted'
            else:
                ns['release'](fake, {'token':'test'})
        except Exception as exc:
            assert type(exc) is expected, repr(exc)
        else:
            assert expected is None
        assert method.call_count == calls
        assert all(c.args == ('test',) for c in method.call_args_list)
        checks.append(dict(test=test, calls=calls, simulated_seconds=elapsed[0], passed=True))
    assert all(read_worker(c) == source for c in controls)
    assert main.owned_lease(lease['token'])['state'] == 'held'
    result = dict(job=job, sources=[c.name for c in controls],
                  worker_sha256=hashlib.sha256(source).hexdigest(), checks=checks,
                  scope='frozen reserve_bounded and release only, simulated registry and clock',
                  Native_calls=0, model_windows=0, positive_owned_Main=True)
    (out/'result.json').write_text(json.dumps(result, indent=2))
finally:
    for attempt in range(10):
        try:
            main.release(lease['token'], note='Archive admission unit tests, no model work')
            break
        except sqlite3.OperationalError as exc:
            if 'locked' not in str(exc) or attempt == 9:
                raise
            time.sleep(2)
print(json.dumps(result, indent=2))

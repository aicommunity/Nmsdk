"""Bounded Linux regression gate for the existing idle-capacity protocol.

Tests use private temporary ledgers. The real host ledger supplies a positive
reservation and is never resized, recovered or otherwise repaired by this job.
"""
import argparse
import hashlib
import json
from pathlib import Path
import sys
import unittest


def write(path, value):
    with path.open('x', encoding='utf-8', newline='\n') as stream:
        json.dump(value, stream, indent=2, allow_nan=False); stream.write('\n')


def run(controls):
    controls = controls.resolve(strict=True)
    q = json.loads((controls/'request.json').read_bytes())
    base = Path('/home/user/Nmsdk-experiments')
    assert q['kind'] == 'dendr_timelearner2_idle_volume_regression' and q['schema_version'] == 1
    assert controls.parent == base/'controls' and controls.name == q['job_id']
    assert q['unit'] == 'dendr-timelearner2-'+q['job_id']
    assert Path('/proc/self/cgroup').read_text().strip().split(':', 2)[2].endswith('/'+q['unit']+'.service')
    assert hashlib.sha256(Path(__file__).read_bytes()).hexdigest() == q['worker_sha256']
    for name, sha in q['files'].items():
        assert not Path(name).is_absolute() and '..' not in Path(name).parts
        assert hashlib.sha256((controls/name).read_bytes()).hexdigest() == sha
    sys.dont_write_bytecode = True; sys.path.insert(0, str(controls))
    from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
    ledger = Reservations.open_existing(base/'resource-reservations.sqlite3')
    output = base/'readbacks'/q['job_id']; assert not output.exists(); output.mkdir()
    lease = ledger.reserve('dtl2-'+q['job_id'], [dict(path=str(p), access=a) for p,a in
        ((controls, 'read'), (output, 'write'))], ttl_seconds=600,
        demands=dict(slots=1, memory_bytes=256*1024**2, disk_bytes=64*1024**2))
    write(output/'reservation.json', lease)
    try:
        suite = unittest.defaultTestLoader.loadTestsFromName(
            'Scripts.StructTrain.TimeLearner.tests.test_idle_capacity_resize')
        with (output/'tests.txt').open('x') as stream:
            result = unittest.TextTestRunner(stream=stream, verbosity=2).run(suite)
        record = dict(kind='dendr_timelearner2_idle_volume_regression_result', schema_version=1,
            execution='completed', validity='valid' if result.wasSuccessful() and result.testsRun == 7 and
            not result.skipped else 'invalid', tests=result.testsRun, failures=len(result.failures),
            errors=len(result.errors), skipped=len(result.skipped), scientific_trains=0,
            production_capacity_changed=False, input_files=q['files'])
        write(output/'terminal.json', record)
        assert record['validity'] == 'valid'
    finally:
        ledger.release(lease['token'], note='Private idle-volume protocol regressions closed')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__); parser.add_argument('controls', type=Path)
    run(parser.parse_args().controls)

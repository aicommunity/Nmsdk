"""Restore an immutable Python-reader source closure; never compile an SDK."""
import argparse
import hashlib
import importlib.util
import json
from pathlib import Path
import shutil
import sys


def write(path, value):
    with path.open('x') as stream:json.dump(value, stream, indent=2); stream.write('\n')


def module(path, name, sha):
    assert hashlib.sha256(path.read_bytes()).hexdigest() == sha
    spec = importlib.util.spec_from_file_location(name, path); value = importlib.util.module_from_spec(spec)
    sys.modules[name] = value; spec.loader.exec_module(value); return value


def run(controls):
    controls = controls.resolve(strict=True); q = json.loads((controls/'request.json').read_bytes())
    m40 = q['schema_version'] == 2
    jump12 = q['schema_version'] == 3
    base = Path('/media/user/Data/Nmsdk-DendrTimeLearner-2-Work') if m40 else Path('/home/user/dendr-timelearner2')
    host = Path('/home/user/timelearner-refactor') if jump12 else (Path('/media/user/Data/TimeLearnerRefactor') if m40 else Path('/home/user/Nmsdk-experiments'))
    assert q['kind'] == 'dendr_timelearner2_python_source_restore' and q['schema_version'] in (1, 2, 3)
    if m40:assert q['worker_host'] == 'M40'
    if jump12:assert q['worker_host'] == 'Jump12'
    assert controls.parent == base/'controls' and controls.name == q['job_id']
    assert q['unit'] == 'dendr-timelearner2-'+q['job_id']
    assert Path('/proc/self/cgroup').read_text().strip().split(':', 2)[2].endswith('/'+q['unit']+'.service')
    assert hashlib.sha256(Path(__file__).read_bytes()).hexdigest() == q['worker_sha256']
    helper = module(controls/'git_source_restore.py', 'dendr_reader_source_transport', q['restore_sha256'])
    reservations = module(controls/'resource_reservations.py', 'dendr_reader_source_reservations', q['reservation_sha256'])
    raw = (controls/'source-declaration.json').read_bytes(); assert hashlib.sha256(raw).hexdigest() == q['declaration_sha256']
    declaration = json.loads(raw)
    assert declaration['kind'] == 'dendr_timelearner2_sdk_source_declaration'
    assert {r['relative'] for r in declaration['repositories']} == {'root', 'Bin', 'Rdk',
        'Libraries/Nmsdk-MotionControlLib', 'Libraries/Nmsdk-PulseLib', 'Libraries/Rdk-BasicLib',
        'Libraries/Rdk-CvBasicLib', 'Libraries/Rdk-HardwareLib'}
    assert sum(sum(v['bytes'] for v in r['projection']['inventory'].values())
        for r in declaration['repositories']) <= 2*1024**3
    if jump12:assert sum(sum(v['bytes'] for v in r['projection']['inventory'].values())
        for r in declaration['repositories']) <= 256*1024**2
    packets = Path(q['packet_root']).resolve(strict=True)
    assert packets.parent == Path('/mnt/disk2tb/Nmsdk-DendrTimeLearner-2-Data/incoming')
    output = base/'readbacks'/q['job_id']; sdk = base/'sdk/historical-python-support-20261207-a1'
    assert not output.exists() and not sdk.exists() and shutil.disk_usage(base).free >= (34 if jump12 else (72 if m40 else 24))*1024**3
    output.mkdir(); registry = reservations.Reservations.open_existing(host/'resource-reservations.sqlite3')
    lease = registry.reserve('dtl2-'+q['job_id'], [dict(path=str(p), access=a) for p,a in
        ((controls, 'read'), (packets, 'read'), (output, 'write'), (sdk, 'write'))],
        ttl_seconds=1800, demands=dict(slots=1, memory_bytes=3*1024**3, disk_bytes=(2 if jump12 else 8)*1024**3))
    write(output/'reservation.json', lease)
    try:
        for row in declaration['repositories']:
            helper.restore_repository(sdk if row['relative'] == 'root' else sdk/row['relative'], row['projection'], packets)
            registry.heartbeat(lease['token'], ttl_seconds=1800)
        sys.dont_write_bytecode = True; sys.path.insert(0, str(sdk))
        from Scripts.StructTrain.TimeLearner.runtime import source_closure
        before = source_closure(sdk)
        assert before['root']['head'] == q['expected_root_commit']
        write(output/'terminal.json', dict(kind='dendr_timelearner2_python_source_restore_result', schema_version=1,
            execution='completed', validity='valid', python_readers_only=True, source_closure=before,
            sdk=str(sdk), runtime_built=False, native_model_calls=0, scientific_trains=0, scientific_verdict=None))
    finally:registry.release(lease['token'], note='Immutable reader source projection closed; no Native build')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__); parser.add_argument('controls', type=Path)
    run(parser.parse_args().controls)

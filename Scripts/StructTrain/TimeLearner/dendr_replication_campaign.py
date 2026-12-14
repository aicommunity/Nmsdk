"""Finite same-host Data4 replication with positive existing Main reservation."""
import argparse
import hashlib
import json
from pathlib import Path, PurePosixPath
import shutil
import sys


def write(path, value):
    with path.open('x') as stream:json.dump(value, stream, indent=2); stream.write('\n')


def run(controls):
    controls = controls.resolve(strict=True); q = json.loads((controls/'request.json').read_bytes())
    base = Path('/media/user/Data/Nmsdk-DendrTimeLearner-2-Work'); host = Path('/media/user/Data/TimeLearnerRefactor')
    assert controls.parent == base/'controls' and controls.name == q['job_id']
    assert q['kind'] == 'dendr_timelearner2_replication_campaign' and q['schema_version'] == 1
    assert q['unit'] == 'dendr-timelearner2-'+q['job_id']
    assert Path('/proc/self/cgroup').read_text().strip().split(':', 2)[2].endswith('/'+q['unit']+'.service')
    assert hashlib.sha256(Path(__file__).read_bytes()).hexdigest() == q['worker_sha256']
    sdk = base/'sdk/m40-sdk-20261207-a2'; sys.dont_write_bytecode = True; sys.path.insert(0, str(sdk))
    from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
    from Scripts.StructTrain.TimeLearner.study_archive import ArchiveContext, replicate
    from Scripts.StructTrain.TimeLearner.external_archive import validate_reference
    from Scripts.StructTrain.TimeLearner.runtime import source_closure
    primary = ArchiveContext(Path('/mnt/disk2tb/Nmsdk-DendrTimeLearner-2-Data'), 'dendr-timelearner2',
        q['archive_id'], q['primary_storage_id'], 'primary'); primary.checked()
    replica = ArchiveContext(Path('/media/user/Data/Nmsdk-DendrTimeLearner-2-Data'), 'dendr-timelearner2',
        q['archive_id'], q['replica_storage_id'], 'replica'); replica.checked()
    assert 0 < len(q['objects']) <= 256 and sum(r['reference']['bytes'] for r in q['objects']) <= 2*1024**3
    assert shutil.disk_usage(replica.root).free >= (64+32+2)*1024**3
    output = base/'readbacks'/q['job_id']; assert not output.exists(); output.mkdir()
    ledger = Reservations.open_existing(host/'resource-reservations.sqlite3'); before = source_closure(sdk)
    lease = ledger.reserve('dtl2-'+q['job_id'], [dict(path=str(p), access=a) for p,a in
        ((controls, 'read'), (sdk, 'read'), (output, 'write'), (replica.root, 'write'))],
        ttl_seconds=1800, demands=dict(slots=1, memory_bytes=1024**3, disk_bytes=2*1024**3))
    write(output/'reservation.json', lease); rows = []
    try:
        for row in q['objects']:
            reference = validate_reference(row['reference'])
            result = replicate(reference, primary, replica)
            sidecar = row.get('sidecar')
            if sidecar is not None:
                path = PurePosixPath(sidecar)
                assert not path.is_absolute() and '..' not in path.parts and path.parts[0] == 'runs'
                data = (primary.root/sidecar).read_bytes(); assert json.loads(data) == reference
                target = replica.root/sidecar; target.parent.mkdir(parents=True, exist_ok=True)
                if target.exists():assert target.read_bytes() == data
                else:
                    with target.open('xb') as stream:stream.write(data)
            rows.append(dict(label=row['label'], sidecar=sidecar, **result))
            ledger.heartbeat(lease['token'], ttl_seconds=1800)
        assert source_closure(sdk) == before; primary.checked(); replica.checked()
        write(output/'terminal.json', dict(kind='dendr_timelearner2_replication_campaign_result', schema_version=1,
            execution='completed', validity='valid', objects=rows, all_destinations_verified=True,
            all_sources_preserved=True, source_files_deleted=0, scientific_trains=0, scientific_verdict=None))
    finally:ledger.release(lease['token'], note='Declared Data4 replication and full hashes closed')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__); parser.add_argument('controls', type=Path)
    run(parser.parse_args().controls)

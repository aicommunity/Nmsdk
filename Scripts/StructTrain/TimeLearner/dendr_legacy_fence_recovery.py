"""Recover one archived, bound .12 controller's exact old Main slot fence.

This administrative job uses the original exclusive auxiliary pool. It never
starts a model, clears another lease or infers science from process closure.
"""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import sys
import traceback


def write(path, value):
    with path.open('x', encoding='utf8', newline='\n') as stream:
        json.dump(value, stream, ensure_ascii=False, indent=2, allow_nan=False); stream.write('\n')


def run(controls):
    controls = controls.resolve(strict=True); q = json.loads((controls/'request.json').read_bytes())
    base = Path('/home/user/dendr-timelearner2'); host = Path('/home/user/timelearner-refactor')
    assert sys.platform == 'linux' and controls.parent == base/'controls' and controls.name == q['job_id']
    assert q['kind'] == 'dendr_timelearner2_exact_legacy_fence_recovery' and q['schema_version'] == 1
    assert q['unit'] == 'dendr-timelearner2-'+q['job_id']
    assert Path('/proc/self/cgroup').read_text().strip().split(':', 2)[2].endswith('/'+q['unit']+'.service')
    assert hashlib.sha256(Path(__file__).read_bytes()).hexdigest() == q['worker_sha256']
    sdk = Path('/home/user/Nmsdk-operators/observer-recorded-phase-Pulse0d-20261130')
    sys.dont_write_bytecode = True; sys.path.insert(0, str(sdk))
    from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
    from Scripts.StructTrain.TimeLearner.runtime import source_closure, file_record
    from Scripts.StructTrain.TimeLearner.portable_primary import restore_native_bundle, RETAIN_ALIASES
    from Scripts.StructTrain.TimeLearner.contained_process import inspect
    primary = Path('/mnt/disk2tb/Nmsdk-DendrTimeLearner-2-Data')
    archive_marker = json.loads((primary/'archive.root.json').read_bytes())
    storage_marker = json.loads((primary/'study.root.json').read_bytes())
    assert archive_marker == dict(kind='nmsdk_structtrain_external_experiment_archive', schema_version=2,
        study_id='dendr-timelearner2', archive_id=q['archive_id'])
    assert storage_marker == dict(kind='nmsdk_research_archive_storage', schema_version=1,
        study_id='dendr-timelearner2', archive_id=q['archive_id'], storage_id=q['storage_id'], role='primary')
    before = source_closure(sdk); assert before['root']['head'] == '4e82bc644b9e8447c5714e8c76cb145710ef7848'
    output = base/'readbacks'/q['job_id']; cache = primary/'historical-input-cache'/q['job_id']
    assert not output.exists() and not cache.exists(); output.mkdir()
    main = Reservations.open_existing(host/'resource-reservations.sqlite3')
    auxiliary = Reservations.open_existing(host/'resource-reservations-genpsi26-20261130.sqlite3')
    root = Reservations.open_existing(host/'root-volume-reservations.sqlite3')
    volume = Reservations.open_existing(host/'resource-reservations-disk2tb.sqlite3')
    assert not any(v['state'] == 'held' for v in auxiliary.inspect()['leases'])
    held = [v for v in main.inspect()['leases'] if v['state'] == 'held']
    assert len(held) == 1 and held[0]['token'] == q['fence_token'] and held[0]['job_id'] == q['fence_job_id']
    assert held[0]['owner'] == q['original_owner']
    assert shutil.disk_usage(base).free >= 32*1024**3+128*1024**2
    assert shutil.disk_usage(primary).free >= 66*1024**3
    lease = disk = local = None
    try:
        lease = auxiliary.reserve('dtl2-'+q['job_id'], [dict(path=str(p), access=a) for p,a in
            ((controls, 'read'), (sdk, 'read'), (output, 'write'))], ttl_seconds=1800,
            demands=dict(slots=1, memory_bytes=3*1024**3, disk_bytes=128*1024**2))
        local = root.reserve('dtl2-'+q['job_id'], [dict(path=str(output), access='write')],
            ttl_seconds=1800, demands=dict(disk_bytes=128*1024**2))
        disk = volume.reserve('dtl2-'+q['job_id'], [dict(path=str(cache), access='write')],
            ttl_seconds=1800, demands=dict(disk_bytes=2*1024**3))
        write(output/'reservations.json', dict(auxiliary=lease, root=local, primary=disk))
        # Verify the just-copied wire on the reserved local filesystem. CIFS
        # can still change its own new inode metadata immediately after close;
        # the historical source reader and its strict checks stay unchanged.
        cache.mkdir(); package = output/'package'; package.mkdir()
        old = Path('/mnt/disk4tb/Nmsdk-StructTrainExpArchive')
        for key, name in [('catalogue','catalogue.json'), ('bundle','bundle.json'), ('primary','primary.tar.xz')]:
            record = q[key]
            relative = record.get('source_relative_path', record.get('object'))
            assert relative and not Path(relative).is_absolute() and '..' not in Path(relative).parts
            source = old/relative; observed = file_record(source)
            assert (observed['size'], observed['sha256']) == (record['bytes'], record['sha256'])
            shutil.copyfile(source, package/name)
            copied = file_record(package/name)
            assert (copied['size'], copied['sha256']) == (record['bytes'], record['sha256'])
        catalogue = json.loads((package/'catalogue.json').read_bytes())
        assert catalogue['kind'] == 'timelearner_closed_Classic_Gen_complete_Train_primary'
        assert catalogue['members'] == 7135 and catalogue['expanded_bytes'] == 785763205
        assert all(catalogue[k][f] == q[k][f] for k in ('bundle','primary') for f in ('sha256','bytes'))
        receipt = restore_native_bundle(package/'bundle.json', cache/'source', compatibility=RETAIN_ALIASES)
        index = json.loads((package/'bundle.json').read_bytes())
        directories = sorted({n.rsplit('/',1)[0] for n in index['members'] if n.endswith('/owned-unit.json')})
        assert directories == ['controller/contained','primary/Classic-Rs-Gen-2000Hz-train/process/contained']
        closures = [dict(directory=name, observation=inspect(cache/'source'/name)) for name in directories]
        assert all(row['observation']['all_processes_closed'] for row in closures)
        controller = closures[0]['observation']['binding']
        assert (controller['initial_main_pid'],controller['initial_start_ticks']) == (3033496,'662995916')
        assert controller['unit'] == 'timelearner-f789f3ee-2d7c-487e-8c81-097d912b859b.service'
        assert controller['invocation_id'] == 'd7754accb141467ba6b493eeb9ebb811'
        child_request = json.loads((cache/'source'/directories[1]/'request.json').read_bytes())
        assert all(child_request['controller'][k] == q['original_owner'][k] for k in ('pid','start_ticks'))
        assert source_closure(sdk) == before
        write(output/'fresh-closure-proof.json', dict(original_lease=held[0], archive_source=q['catalogue'],
            full_source_restoration=receipt, complete_archived_child_inventory=directories, closures=closures,
            source_before=before, new_native_calls=0, scientific_verdict=None))
        event = main.recover_closed_worker(q['fence_token'], cache/'source/controller/contained',
            note='Exact archived controller and its complete one-Native child inventory freshly checked closed; release only the original Main slot fence. Old scientific outcomes and all other leases preserved.')
        write(output/'recovery.json', event)
        assert not any(v['state'] == 'held' for v in main.inspect()['leases'])
        assert source_closure(sdk) == before
        write(output/'terminal.json', dict(kind='dendr_timelearner2_exact_legacy_fence_recovery_result',
            schema_version=1, execution='completed', validity='valid', released_token=q['fence_token'],
            recovered_main_only=True, other_legacy_claims_released=False, capacity_changed=False,
            scientific_trains=0, native_model_calls=0, source_files_deleted=0, scientific_verdict=None))
    except BaseException as error:
        write(output/'failure.json', dict(error=str(error), traceback=traceback.format_exc(),
            new_native_calls=0, automatic_retry=False, scientific_verdict=None))
        raise
    finally:
        if disk:volume.release(disk['token'], note='Verified historical closure proof source restored without calculation')
        if local:root.release(local['token'], note='Administrative recovery output writer closed')
        if lease:auxiliary.release(lease['token'], note='Administrative recovery closed; no Native model created')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__); parser.add_argument('controls', type=Path)
    run(parser.parse_args().controls)

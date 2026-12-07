"""Archive a completed frozen matrix without occupying its model slot.

The existing closed-primary collector owns finite byte/child-closure checks.
This adapter adds bounded, low-priority I/O admission and canonical publication.
It does not rerun, rescore, or change any model and never deletes source data.
"""
from pathlib import Path
import argparse
import hashlib
import json
import os
import shutil
import stat
import sys
import threading
import traceback
import _thread


def load(path):
    return json.loads(Path(path).read_bytes())


def write(path, value):
    with Path(path).open('x', encoding='utf-8', newline='\n') as stream:
        json.dump(value, stream, indent=2, allow_nan=False)
        stream.write('\n')


def run(controls):
    controls = Path(controls).resolve(strict=True)
    q = load(controls/'request.json')
    base = Path('/home/user/timelearner-refactor')
    assert sys.platform == 'linux' and q['kind'] == 'timelearner_linux_closed_matrix_archive' and q['schema_version'] == 1
    assert controls.parent == base/'requests'
    source, out, actor = Path(q['source']), Path(q['output']), Path(q['actor'])
    assert source.parent == out.parent == base/'readbacks' and source != out and not out.exists()
    archive = Path('/mnt/disk4tb/Nmsdk-StructTrainExpArchive')
    assert load(archive/'archive.root.json')['authoritative_root'] == '/media/user/Data/Nmsdk-StructTrainExpArchive'
    cache = Path(q['cache'])
    assert cache == out/'packed-primary' and not cache.exists()
    terminal = load(source/'terminal.json')
    assert terminal['execution'] == 'completed' and terminal['validity'] == 'valid'
    assert terminal['completed_cadence_cases'] == len(terminal['rows']) == 8 and terminal['accepted_observations'] == 64
    assert load(source/'source-before.json') == load(source/'source-after.json')
    sys.dont_write_bytecode = True
    sys.path.insert(0, str(actor))
    from Scripts.StructTrain.TimeLearner.archive_retirement import snapshot
    from Scripts.StructTrain.TimeLearner.closed_primary_bundle import collect
    from Scripts.StructTrain.TimeLearner.contained_process import inspect
    from Scripts.StructTrain.TimeLearner.external_archive import store
    from Scripts.StructTrain.TimeLearner.owned_python_job import _source_snapshot, _allocated_output_bytes
    from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
    from Scripts.StructTrain.TimeLearner.runtime import file_record

    out.mkdir()
    write(out/'owner.json', dict(pid=os.getpid(), start_ticks=Path('/proc/self/stat').read_text().rsplit(')',1)[1].split()[19],
        boot_id=Path('/proc/sys/kernel/random/boot_id').read_text().strip()))
    done, monitor_errors = threading.Event(), []
    registry = lease = thread = None
    try:
        before = _source_snapshot(actor,q['actor_commit'])
        write(out/'source-before.json',before)
        # Reject an unexpectedly large or special namespace before hashing it.
        entries = list(source.rglob('*'))
        regular = [p for p in entries if stat.S_ISREG(p.lstat().st_mode)]
        assert len(entries) <= 4096 and sum(p.stat().st_size for p in regular) <= q['maximum_source_bytes']
        assert all(p.stat().st_size <= q['maximum_source_file_bytes'] for p in regular)
        for p in entries:
            mode = p.lstat().st_mode
            assert stat.S_ISDIR(mode) or stat.S_ISREG(mode) or stat.S_ISLNK(mode)
        primary = Reservations.open_existing(base/'resource-reservations.sqlite3')
        registry = Reservations(base/'closed-primary-io-reservations.sqlite3', capacity=dict(slots=1,memory_bytes=q['memory_bytes'],disk_bytes=q['maximum_local_output_bytes']))
        def guard():
            assert not monitor_errors, str(monitor_errors)
            assert not (out/'cancel.request').exists(), 'matrix_archive_cancel_requested'
            p = primary.inspect()
            assert p['reserved']['memory_bytes'] + q['memory_bytes'] <= p['capacity']['memory_bytes'], 'matrix_archive_combined_memory_budget'
            assert p['reserved']['disk_bytes'] + q['maximum_local_output_bytes'] <= p['capacity']['disk_bytes'], 'matrix_archive_combined_local_disk_budget'
            memory = {x.split(':',1)[0]:int(x.split()[1])*1024 for x in Path('/proc/meminfo').read_text().splitlines() if x.startswith('MemAvailable:')}
            assert memory['MemAvailable'] >= q['minimum_available_memory_bytes'], 'matrix_archive_available_memory'
            assert shutil.disk_usage(base).free >= q['minimum_root_free_bytes'], 'matrix_archive_root_floor'
            assert shutil.disk_usage(archive).free >= q['minimum_archive_free_bytes'], 'matrix_archive_archive_floor'
            assert _allocated_output_bytes(out) <= q['maximum_local_output_bytes'], 'matrix_archive_local_output_ceiling'
            if cache.exists():
                assert _allocated_output_bytes(cache) <= q['maximum_cache_bytes'], 'matrix_archive_cache_ceiling'
        guard()
        lease = registry.reserve(q['job_id'],[dict(path=str(p),access=a)for p,a in [(actor,'read'),(source,'read'),(controls,'read'),(out,'write')]],
            ttl_seconds=600,demands=dict(slots=1,memory_bytes=q['memory_bytes'],disk_bytes=q['maximum_local_output_bytes']))
        write(out/'reservation.json',lease)
        def monitor():
            while not done.wait(5):
                try:
                    registry.heartbeat(lease['token'],ttl_seconds=600)
                    guard()
                except BaseException as error:
                    monitor_errors.append(str(error))
                    _thread.interrupt_main()  # This Python archiver only; model units are separate.
                    return
        thread = threading.Thread(target=monitor,daemon=True)
        thread.start()
        captured = snapshot(source.parent,[source.name])
        root = dict(directory=str(source),prefix='matrix',files={n:dict(bytes=r['bytes'],sha256=r['sha256'])for n,r in captured['regular'][source.name].items()},links=captured['links'][source.name])
        units = []
        for binding in source.rglob('owned-unit.json'):
            state = inspect(binding.parent)
            assert state['all_processes_closed'], 'matrix_archive_native_group_not_closed'
            units.append(dict(directory=str(binding.parent),binding=state['binding']))
        assert len(units) >= 8
        manifest = dict(kind='timelearner_closed_primary_bundle',schema_version=1,base=str(base),roots=[root],closed_units=units,
            bounds=dict(maximum_file_bytes=q['maximum_source_file_bytes'],maximum_total_bytes=q['maximum_source_bytes'],maximum_archive_bytes=q['maximum_archive_bytes']),scientific_verdict=None)
        write(out/'primary-bundle-manifest.json',manifest)
        bundle = collect(manifest,cache,guard,lambda name,value:write(out/name,value))
        guard()
        refs={name:store(cache/name,archive)for name in ['primary.tar.xz','bundle.json']}
        refs['primary-bundle-proof.json']=store(out/'primary-bundle-proof.json',archive)
        assert _source_snapshot(actor,q['actor_commit']) == before
        write(out/'source-after.json',before)
        catalog = dict(kind='timelearner_closed_frozen_cadence_primary',schema_version=1,source=str(source),source_terminal=file_record(source/'terminal.json'),
            cases=[dict(phase=r['phase'],counts=r['counts'],condition_fingerprint=r['condition_fingerprint'])for r in terminal['rows']],
            complete_conditions=8,complete_observations=64,model_revision=terminal['model_revision'],threshold=terminal['threshold'],
            objects=refs,logical_members=len(bundle['members']),expanded_bytes=bundle['expanded_bytes'],unique_content_bytes=bundle['unique_content_bytes'],
            all_source_bytes_retained=True,all_owned_native_groups_closed=True,independent_primary_readback_complete=False,
            temporal_figures_complete=False,source_namespaces_unchanged=True,model_slot_used=False,full_global_multirole_resource_admission=False,
            producer_root=q['producer_root'],producer_actor=q['actor_commit'],new_Train=False,threshold_selected=False,scientific_verdict=None)
        write(out/'catalog.json',catalog)
        reference=store(out/'catalog.json',archive)
        catalog_path=archive/q['catalog_relative_path']
        assert catalog_path.parent == archive/'experiments/2026-11-29' and not catalog_path.exists()
        catalog_raw=(out/'catalog.json').read_bytes()
        catalog_path.write_bytes(catalog_raw)
        # This is our newly written metadata. CIFS can refresh stat attributes
        # during first access; bind its known bytes instead of weakening any
        # immutable-source provenance check.
        assert catalog_path.read_bytes()==catalog_raw and hashlib.sha256(catalog_raw).hexdigest()==reference['sha256']
        write(out/'terminal.json',dict(execution='completed',validity='bytes_and_closure_verified',catalog=reference,catalog_relative_path=q['catalog_relative_path'],
            logical_members=len(bundle['members']),archive_bytes=bundle['archive_bytes'],source_files_not_deleted=True,independent_primary_readback_complete=False,
            temporal_figures_complete=False,new_Train=False,scientific_verdict=None))
    except BaseException as error:
        write(out/'failure.json',dict(error=str(error),traceback=traceback.format_exc(),monitor_errors=monitor_errors,scientific_verdict=None))
        raise
    finally:
        done.set()
        if thread is not None:thread.join(timeout=10)
        if lease is not None:registry.release(lease['token'],note='Owned I/O archiver stopped; no model process launched')


def finalize_existing(controls):
    """Finalize already stored bytes on M40, retaining a failed producer run."""
    controls=Path(controls).resolve(strict=True);q=load(controls/'request.json')
    base=Path('/media/user/Data/TimeLearnerRefactor');out=Path(q['output'])
    assert q['kind']=='timelearner_closed_matrix_catalog_finalization'and q['schema_version']==1
    assert controls.parent==base/'requests'and out.parent==base/'readbacks'and not out.exists()
    nas=Path('/media/user/Data/Nmsdk-StructTrainExpArchive')
    assert load(nas/'archive.root.json')['authoritative_root']==str(nas)
    old=nas/q['source_catalog_relative_path']
    assert old.parent==nas/'experiments/2026-11-29'
    raw=old.read_bytes();assert hashlib.sha256(raw).hexdigest()==q['source_catalog_sha256']
    original=json.loads(raw);assert original['kind']=='timelearner_closed_frozen_cadence_primary'and original['complete_conditions']==8 and original['complete_observations']==64
    sys.dont_write_bytecode=True;sys.path.insert(0,q['actor'])
    from Scripts.StructTrain.TimeLearner.external_archive import resolve,store
    from Scripts.StructTrain.TimeLearner.runtime import file_record
    out.mkdir()
    try:
        sources={name:resolve(reference,nas)for name,reference in original['objects'].items()}
        assert set(sources)=={'primary.tar.xz','bundle.json','primary-bundle-proof.json'}
        bundle=load(sources['bundle.json']);proof=load(sources['primary-bundle-proof.json'])
        assert bundle['archive_sha256']==original['objects']['primary.tar.xz']['sha256']
        assert bundle['archive_bytes']==original['objects']['primary.tar.xz']['bytes']
        assert len(bundle['members'])==original['logical_members']
        assert proof['collection_status']=='completed'and proof['original_files_rewritten']is False
        for field in ['before','after']:
            assert len(proof[field])>=8 and all(row['observation']['all_processes_closed']for row in proof[field])
        assert[ r['observation']['binding']for r in proof['before'] ]==[ r['observation']['binding']for r in proof['after'] ]
        catalog={**original,'publication_status':'published_bytes_and_closure_pending_independent_reader',
            'publication_finalization':dict(original_catalog=file_record(old),failed_attempt_preserved=q['failed_attempt'],
                producer_root=q['producer_root'],stored_objects_reread_on_M40=True,archive_repacked=False,new_Train=False)}
        write(out/'catalog.json',catalog);reference=store(out/'catalog.json',nas)
        target=nas/q['catalog_relative_path'];assert target.parent==old.parent and not target.exists()
        new_raw=(out/'catalog.json').read_bytes();target.write_bytes(new_raw)
        assert target.read_bytes()==new_raw and file_record(target)['sha256']==reference['sha256']
        write(out/'terminal.json',dict(execution='completed',validity='stored_bytes_and_closure_verified',catalog=reference,
            catalog_relative_path=q['catalog_relative_path'],archive_members=len(bundle['members']),archive_bytes=bundle['archive_bytes'],
            independent_primary_readback_complete=False,temporal_figures_complete=False,archive_repacked=False,new_Train=False,scientific_verdict=None))
    except BaseException as error:
        write(out/'failure.json',dict(error=str(error),traceback=traceback.format_exc(),scientific_verdict=None));raise


def main():
    p=argparse.ArgumentParser()
    p.add_argument('--controls',required=True)
    p.add_argument('--finalize-only',action='store_true')
    args=p.parse_args()
    (finalize_existing if args.finalize_only else run)(args.controls)


if __name__=='__main__':main()

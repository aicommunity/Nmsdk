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
    data = Path('/mnt/disk2tb/Nmsdk-StructTrainExpData')
    assert load(archive/'archive.root.json')['authoritative_root'] == '/media/user/Data/Nmsdk-StructTrainExpArchive'
    assert load(data/'data.root.json')['storage_id'] == '53aa6baa-14da-4688-b16c-7bbd52b8dae3'
    cache = Path(q['cache'])
    assert cache.parent == data/'cache/timelearner' and not cache.exists()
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
        registry = Reservations(base/'artifact-io-reservations.sqlite3', capacity=dict(slots=1,memory_bytes=q['memory_bytes'],disk_bytes=q['maximum_metadata_bytes']))
        def guard():
            assert not monitor_errors, str(monitor_errors)
            assert not (out/'cancel.request').exists(), 'matrix_archive_cancel_requested'
            p = primary.inspect()
            assert p['reserved']['memory_bytes'] + q['memory_bytes'] <= p['capacity']['memory_bytes'], 'matrix_archive_combined_memory_budget'
            memory = {x.split(':',1)[0]:int(x.split()[1])*1024 for x in Path('/proc/meminfo').read_text().splitlines() if x.startswith('MemAvailable:')}
            assert memory['MemAvailable'] >= q['minimum_available_memory_bytes'], 'matrix_archive_available_memory'
            assert shutil.disk_usage(base).free >= q['minimum_root_free_bytes'], 'matrix_archive_root_floor'
            assert shutil.disk_usage(data).free >= q['minimum_data_free_bytes'], 'matrix_archive_data_floor'
            assert shutil.disk_usage(archive).free >= q['minimum_archive_free_bytes'], 'matrix_archive_archive_floor'
            assert _allocated_output_bytes(out) <= q['maximum_metadata_bytes'], 'matrix_archive_metadata_ceiling'
            if cache.exists():
                assert _allocated_output_bytes(cache) <= q['maximum_cache_bytes'], 'matrix_archive_cache_ceiling'
        guard()
        lease = registry.reserve(q['job_id'],[dict(path=str(p),access=a)for p,a in [(actor,'read'),(source,'read'),(controls,'read'),(out,'write'),(cache,'write')]],
            ttl_seconds=600,demands=dict(slots=1,memory_bytes=q['memory_bytes'],disk_bytes=q['maximum_metadata_bytes']))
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
        cache.mkdir()
        bundle = collect(manifest,cache/'packed-primary',guard,lambda name,value:write(out/name,value))
        guard()
        refs={name:store(cache/'packed-primary'/name,archive)for name in ['primary.tar.xz','bundle.json']}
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
        catalog_path.write_bytes((out/'catalog.json').read_bytes())
        assert file_record(catalog_path)['sha256'] == reference['sha256']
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


def main():
    p=argparse.ArgumentParser()
    p.add_argument('--controls',required=True)
    run(p.parse_args().controls)


if __name__=='__main__':main()

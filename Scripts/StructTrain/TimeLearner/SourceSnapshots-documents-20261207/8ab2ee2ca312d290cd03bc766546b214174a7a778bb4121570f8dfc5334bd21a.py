"""Preserve a finite, closed Windows primary inventory without starting a model.

This worker attests retained bytes and observed process identities. Scientific
validity remains with the separately recorded execution/observation auditors.
It never changes or deletes sources and never acquires the native host lock.
"""
from pathlib import Path
import ctypes
import importlib.util
import json
import os
import re
import shutil
import sys
import threading
import time
import traceback


def require(value, reason):
    if not value:
        raise ValueError(reason)


def validate_request(q):
    fields = {'kind', 'schema_version', 'job_id', 'worker_root', 'actor',
              'actor_commit', 'output_root', 'worker_sha256', 'inventory',
              'archive_root', 'archive_marker', 'data2_root', 'data2_marker',
              'catalogue_relative_path', 'memory_bytes', 'maximum_output_bytes',
              'maximum_archive_bytes', 'maximum_source_bytes',
              'minimum_free_bytes', 'minimum_archive_free_bytes',
              'minimum_data2_free_bytes', 'maximum_wall_seconds', 'archive_policy'}
    require(type(q) is dict and set(q) == fields and
            q['kind'] == 'timelearner_windows_closed_primary_archive' and
            type(q['schema_version']) is int and q['schema_version'] == 1,
            'closed_windows_archive_request_schema')
    require(type(q['job_id']) is str and
            re.fullmatch('[a-z][a-z0-9-]{1,99}', q['job_id']),
            'closed_windows_archive_job_id')
    for field in ('memory_bytes', 'maximum_output_bytes', 'maximum_archive_bytes',
                  'maximum_source_bytes', 'minimum_free_bytes',
                  'minimum_archive_free_bytes', 'minimum_data2_free_bytes',
                  'maximum_wall_seconds'):
        require(type(q[field]) is int and q[field] > 0,
                'closed_windows_archive_integer_limit:' + field)
    require(q['memory_bytes'] == 2*1024**3 and
            q['maximum_archive_bytes'] <= q['maximum_output_bytes'] <= 2*1024**3 and
            q['maximum_source_bytes'] <= 24*1024**3 and
            q['minimum_free_bytes'] >= 32*1024**3 and
            q['minimum_archive_free_bytes'] >= 8*1024**3 and
            q['minimum_data2_free_bytes'] >= 32*1024**3 and
            q['maximum_wall_seconds'] <= 7200,
            'closed_windows_archive_limit_scope')
    for field in ('worker_sha256', 'actor_commit'):
        length = 40 if field == 'actor_commit' else 64
        require(type(q[field]) is str and
                re.fullmatch('[0-9a-f]{'+str(length)+'}', q[field]),
                'closed_windows_archive_digest:' + field)
    require(type(q['catalogue_relative_path']) is str and
            re.fullmatch(r'experiments/2026-12-03/[A-Za-z0-9-]+\.json',
                         q['catalogue_relative_path']),
            'closed_windows_archive_catalogue_scope')
    return q


def validate_closed_identity_observation(row, owner):
    """Bind a completed observer's immutable process-lifetime observation.

    A terminated PID/filetime identity cannot become live again when Windows
    reuses its PID. The archive token need not query an unrelated new process.
    This does not upgrade the retained result to a fresh whole-group attestation.
    """
    require(type(row) is dict and row.get('original_identity_live') is False and
            type(row.get('identity')) is dict and row['identity'] == owner and
            type(owner.get('pid')) is int and owner['pid'] > 0 and
            type(owner.get('creation_filetime')) is str and
            owner['creation_filetime'].isdigit() and
            type(owner.get('executable')) is str and bool(owner['executable']),
            'closed_windows_archive_unproven_or_changed_source_identity')


def run(request):
    request = Path(request).resolve(strict=True)
    q = validate_request(json.loads(request.read_bytes()))
    require(os.name == 'nt', 'closed_windows_archive_windows_required')
    base, actor, output = (Path(q[k]) for k in ('worker_root', 'actor', 'output_root'))
    require(base.resolve(strict=True) == base and actor.resolve(strict=True) == actor and
            actor.is_relative_to(base) and request.parent == base/'controls'/q['job_id'] and
            output == base/'jobs'/q['job_id'] and not output.exists(),
            'closed_windows_archive_owned_paths')
    output.mkdir()
    log = (output/'worker.log').open('x', encoding='utf8', buffering=1)
    sys.stdout = sys.stderr = log
    sys.dont_write_bytecode = True
    sys.path.insert(0, str(actor))
    from .generated_metadata import write_json_record
    from .owned_python_job import _source_snapshot
    from .portable_primary import create_native_bundle, _name
    from .runtime import file_record
    from .windows_cold_frequency_matrix import live_output_bytes
    from .windows_stopped_recognition_study import _kernel

    def write(name, value):
        return write_json_record(output/name, value, output_root=output)['file']

    begun = time.monotonic()
    done = threading.Event()
    failures = []
    thread = None
    whole = None

    def guard():
        require(not failures and not (request.parent/'cancel.request').exists(),
                'closed_windows_archive_cancel_or_monitor_failure')
        require(time.monotonic()-begun < q['maximum_wall_seconds'],
                'closed_windows_archive_wall_limit')
        require(shutil.disk_usage(base).free >= q['minimum_free_bytes'] and
                live_output_bytes(output) <= q['maximum_output_bytes'],
                'closed_windows_archive_local_disk_limit')
        require(shutil.disk_usage(q['archive_root']).free >= q['minimum_archive_free_bytes'] and
                shutil.disk_usage(q['data2_root']).free >= q['minimum_data2_free_bytes'],
                'closed_windows_archive_external_disk_floor')

    def monitor():
        while not done.wait(10):
            try:
                guard()
            except BaseException as error:
                failures.append(repr(error))
                import _thread
                _thread.interrupt_main()
                return

    try:
        require(file_record(Path(__file__))['sha256'] == q['worker_sha256'],
                'closed_windows_archive_worker_changed')
        policy = request.parent/'external_archive_selected.py'
        require(file_record(policy) == q['archive_policy'],
                'closed_windows_archive_policy_changed')
        spec = importlib.util.spec_from_file_location(
            'Scripts.StructTrain.TimeLearner.closed_primary_archive_policy', policy)
        archive_policy = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(archive_policy)
        resolve, store, store_data2 = (archive_policy.resolve, archive_policy.store,
                                      archive_policy.store_data2)
        api, kernel = _kernel()
        whole = api.create_job(None, 'Local\\TimeLearner-PrimaryArchive-'+q['job_id'])
        api.check(whole)
        limits = api.Limits()
        limits.basic.flags = 0x2000 | 0x200 | 0x8 | 0x20
        limits.basic.processes = 32
        limits.basic.priority = 0x4000
        limits.job_memory = q['memory_bytes']
        api.check(api.set_job(whole, 9, ctypes.byref(limits), ctypes.sizeof(limits)))
        api.check(api.assign(whole, kernel.GetCurrentProcess()))
        memory = api.Memory()
        memory.length = ctypes.sizeof(memory)
        api.check(api.memory_status(ctypes.byref(memory)))
        require(memory.available_physical >= q['memory_bytes']+3*1024**3 and
                shutil.disk_usage(base).free >= q['minimum_free_bytes']+q['maximum_output_bytes'],
                'closed_windows_archive_local_admission')
        write('owner.json', dict(pid=os.getpid(), **api.identity(kernel.GetCurrentProcess())))
        write('limits-readback.json', api.limits(whole))
        before = _source_snapshot(actor, q['actor_commit'])
        for key in ('archive_marker', 'data2_marker', 'inventory'):
            require(file_record(Path(q[key]['path'])) == q[key],
                    'closed_windows_archive_bound_file_changed:'+key)
        require(Path(q['inventory']['path']).parent == request.parent,
                'closed_windows_archive_inventory_outside_controls')
        inventory = json.loads(Path(q['inventory']['path']).read_bytes())
        require(type(inventory.get('new_Native_calls')) is int and
                inventory['new_Native_calls'] == 0 and
                0 < len(inventory['files']) <= 24000 and
                sum(r['size'] for r in inventory['files'].values()) ==
                inventory['total_source_bytes'] <= q['maximum_source_bytes'],
                'closed_windows_archive_finite_source_inventory')
        roots = {prefix: Path(path) for prefix, path in inventory['roots'].items()}
        sources = {}
        for prefix, root in roots.items():
            _name(prefix)
            require(root.resolve(strict=True) == root and root.is_dir() and
                    not root.is_symlink() and not root.is_junction() and
                    (root.is_relative_to(base/'jobs') or root.is_relative_to(base/'controls')) and
                    not root.is_relative_to(output) and not output.is_relative_to(root),
                    'closed_windows_archive_source_root_scope')
            for directory, children, names in os.walk(root, followlinks=False):
                children[:] = [n for n in children if n != '.git']
                for name in children+names:
                    p = Path(directory)/name
                    require(not p.is_symlink() and not p.is_junction(),
                            'closed_windows_archive_source_alias')
                for name in names:
                    p = Path(directory)/name
                    key = prefix+'/'+p.relative_to(root).as_posix()
                    require(key in inventory['files'] and key not in sources and
                            inventory['files'][key] == dict(path=str(p), size=p.stat().st_size),
                            'closed_windows_archive_source_namespace_changed')
                    sources[key] = p
        require(set(sources) == set(inventory['files']),
                'closed_windows_archive_missing_source')
        for binding in inventory['known_bindings']:
            require(file_record(Path(binding['path'])) == binding,
                    'closed_windows_archive_scientific_binding_changed')
        closure = []
        for row in inventory['owned_processes']:
            owner_path = Path(row['owner']['path'])
            require(file_record(owner_path) == row['owner'],
                    'closed_windows_archive_source_owner_changed')
            validate_closed_identity_observation(row, json.loads(owner_path.read_bytes()))
            closure.append(row['owner'])
        for case in inventory['source_cases']:
            for phase in case['phases']:
                result = json.loads(Path(phase['process_result']['path']).read_bytes())
                require(result['all_processes_closed'] is True,
                        'closed_windows_archive_missing_retained_group_closure')
        guard()
        thread = threading.Thread(target=monitor, daemon=True)
        thread.start()
        write('progress.json', dict(phase='lossless-primary-bundle', source_files=len(sources)))
        # Retain this new declaration as data too; source directories remain unchanged.
        sources['collection/source-inventory.json'] = Path(q['inventory']['path'])
        sources['collection/request.json'] = request
        sources['collection/worker.py'] = Path(__file__)
        sources['collection/external_archive.py'] = policy
        bundle = create_native_bundle(sources, output/'primary',
                                      dictionary_bytes=8*1024**2, deduplicate_content=True)
        require(bundle['archive_bytes'] <= q['maximum_archive_bytes'],
                'closed_windows_archive_compressed_limit')
        guard()
        archive, data2 = Path(q['archive_root']), Path(q['data2_root'])
        objects = {}
        for name in ('bundle.json', 'primary.tar.xz'):
            objects[name] = store_data2(output/'primary'/name, data2)
            resolve(objects[name], archive, data_root=data2)
            guard()
        catalogue = dict(kind='timelearner_closed_windows_recognition_full_primary',
            schema_version=1, job_id=q['job_id'], objects=objects,
            members=len(bundle['members']), expanded_bytes=bundle['expanded_bytes'],
            source_cases=inventory['source_cases'], source_roots=inventory['roots'],
            source_inventory=q['inventory'], source_statuses_preserved=True,
            new_Native_calls=0, bound_closed_identity_records=len(closure),
            identity_observation_source='bound_precollection_observer',
            identity_observation_UTC=inventory['UTC'],
            retained_native_group_closure_rechecked=True,
            fresh_full_group_ownership_attested=False, sources_deleted=False,
            independent_primary_reader_complete=False, scientific_verdict=None)
        write('catalogue.json', catalogue)
        reference = store(output/'catalogue.json', archive)
        destination = archive/q['catalogue_relative_path']
        require(destination.parent.is_dir() and not destination.exists(),
                'closed_windows_archive_fresh_named_catalogue')
        raw = (output/'catalogue.json').read_bytes()
        with destination.open('xb') as stream:
            stream.write(raw)
        require(file_record(destination)['sha256'] == reference['sha256'],
                'closed_windows_archive_named_catalogue_changed')
        require(_source_snapshot(actor, q['actor_commit']) == before,
                'closed_windows_archive_actor_changed')
        for row in inventory['owned_processes']:
            require(file_record(Path(row['owner']['path'])) == row['owner'],
                    'closed_windows_archive_source_owner_changed_after_collection')
        guard()
        write('terminal.json', dict(execution='completed', validity='valid',
            members=len(bundle['members']), expanded_bytes=bundle['expanded_bytes'],
            compressed_bytes=bundle['archive_bytes'], catalogue=file_record(destination),
            catalogue_object=reference, objects=objects, new_Native_calls=0,
            sources_deleted=False, scientific_verdict=None))
    except BaseException as error:
        write('failure.json', dict(reason=repr(error), traceback=traceback.format_exc(),
                                  new_Native_calls=0, sources_deleted=False))
        raise
    finally:
        done.set()
        if thread is not None:
            thread.join(timeout=12)
        # Closing a KILL_ON_JOB_CLOSE handle while this process is in that job
        # would terminate it before orderly interpreter exit. OS exit owns it.
        log.flush()
    return output/'terminal.json'

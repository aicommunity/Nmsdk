"""Restore retained cold primary and project DATA, without repeating Train.

Original audit reports and process records retain their original scope. A DATA
projection verifies physical consistency only; subsequent native import and
evaluation are still required.
"""
from pathlib import Path
import gc
import json
import os
import shutil
import sys
import threading
import time
import traceback


def run(request):
    C = Path(request).resolve(strict=True).parent; q = json.loads((C/'request.json').read_bytes())
    B, A, D, AR = map(Path, (q[k] for k in ('base', 'actor', 'data', 'archive')))
    O = B/'readbacks'/q['job_id']; W = D/'workspaces/retained-cold-projection'/q['job_id']
    sys.dont_write_bytecode = True; sys.path.insert(0, str(A))
    from Scripts.StructTrain.TimeLearner.native_evidence import load, require
    from Scripts.StructTrain.TimeLearner.runtime import file_record
    from Scripts.StructTrain.TimeLearner.owned_python_job import _source_snapshot, _allocated_output_bytes
    from Scripts.StructTrain.TimeLearner.generated_metadata import write_json_record
    from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations, coalesce_resource_requests
    from Scripts.StructTrain.TimeLearner.external_archive import resolve, materialize, _data_root, store_data2
    from Scripts.StructTrain.TimeLearner.portable_primary import restore_native_bundle, RETAIN_ALIASES
    from Scripts.StructTrain.TimeLearner.physical_data_projection import project_file
    from Scripts.StructTrain.TimeLearner.physical_model_data_evidence import audit_physical_model_data
    require(q['kind'] == 'timelearner_retained_cold_physical_projection_job' and q['schema_version'] == 1 and
            C == B/'requests'/q['job_id'] and not O.exists() and not W.exists() and
            file_record(C/'worker.py')['sha256'] == q['worker_sha256'] and
            file_record(Path(__file__).resolve()) == q['controller_record'], 'retained_projection_scope')
    _data_root(D)
    require(shutil.disk_usage(B).free >= q['minimum_metadata_free_bytes'] + 32*1024**2 and
            shutil.disk_usage(D).free >= 32*1024**3 + q['maximum_workspace_bytes'],
            'retained_projection_disk_admission')
    before = _source_snapshot(A, q['actor_commit']); main = Reservations.open_existing(B/'resource-reservations.sqlite3')
    disk = Reservations.open_existing(q['data_registry']); lease = volume = thread = None
    stop = threading.Event(); errors = []; started = time.monotonic()
    O.mkdir(); W.mkdir(parents=True)
    log = (O/'worker.log').open('x', encoding='utf8', buffering=1); sys.stdout = sys.stderr = log
    def write(p, value):
        return write_json_record(p, value, output_root=W if p.is_relative_to(W) else O)
    def guard():
        require(not errors and not(C/'cancel.request').exists() and
                time.monotonic()-started < q['maximum_wall_seconds'] and
                shutil.disk_usage(B).free >= q['minimum_metadata_free_bytes'] and
                shutil.disk_usage(D).free >= 32*1024**3 and
                _allocated_output_bytes(O) <= 32*1024**2 and
                _allocated_output_bytes(W) <= q['maximum_workspace_bytes'], 'retained_projection_bound')
        if lease: main.heartbeat(lease['token'], ttl_seconds=1200)
        if volume: disk.heartbeat(volume['token'], ttl_seconds=1200)
    try:
        group = Path('/sys/fs/cgroup')/Path('/proc/self/cgroup').read_text().strip().split(':', 2)[-1].lstrip('/')
        require((group/'memory.max').read_text().strip() == str(q['memory_bytes']) and
                (group/'memory.swap.max').read_text().strip() == '0', 'retained_projection_kernel_limits')
        available = int(next(l.split()[1] for l in Path('/proc/meminfo').read_text().splitlines()
                             if l.startswith('MemAvailable:')))*1024
        require(available >= q['memory_bytes']+1024**3, 'retained_projection_host_memory')
        lease = main.reserve(q['job_id'], coalesce_resource_requests([dict(path=str(p), access=a) for p,a in
            ((A,'read'), (C,'read'), (AR,'read'), (D/'archive','read'), (O,'write'))]), ttl_seconds=1200,
            demands=dict(slots=1, memory_bytes=q['memory_bytes'], disk_bytes=32*1024**2))
        volume = disk.reserve(q['job_id'], [dict(path=str(W), access='write'),
            dict(path=str(D/'archive'), access='write')], ttl_seconds=1200,
                              demands=dict(disk_bytes=q['maximum_workspace_bytes']))
        write(O/'reservations.json', dict(main=lease, data=volume))
        write(O/'owner.json', dict(pid=os.getpid(), unit=q['unit'],
            boot_id=Path('/proc/sys/kernel/random/boot_id').read_text().strip(),
            start_ticks=Path('/proc/self/stat').read_text().rsplit(') ',1)[1].split()[19]))
        def watch():
            while not stop.wait(10):
                try: guard()
                except BaseException as e:
                    errors.append(repr(e)); import _thread; _thread.interrupt_main(); return
        thread = threading.Thread(target=watch, daemon=True); thread.start(); guard()
        catalogue = load(resolve(q['catalogue'], AR, data_root=D))
        source = W/'source'; source.mkdir()
        for name in ('bundle.json','primary.tar.xz'):
            materialize(catalogue['objects'][name], source/name, AR, data_root=D)
        bundle = load(source/'bundle.json')
        require(len(bundle['members']) == q['expected_members'] == catalogue['members'] and
                bundle['expanded_bytes'] == catalogue['expanded_bytes'], 'retained_projection_catalogue_inventory')
        restoration = restore_native_bundle(source/'bundle.json', W/'restored', compatibility=RETAIN_ALIASES)
        write(W/'restoration.json', restoration); rows = []; guard()
        for case in q['cases']:
            native = W/'restored'/case['native_prefix']; package = native/'train_stopped_state.json'
            expected = bundle['members'][case['native_prefix']+'/train_stopped_state.json']
            output = W/(case['id']+'-physical-DATA.json')
            projection = project_file(package, output, expected_bytes=expected['bytes'],
                expected_sha256=expected['sha256'], maximum_source_bytes=1024**3)
            audit = audit_physical_model_data(load(output), frozen=False)
            execution = load(native/'execution.json')
            require(projection['model_revision'] == audit['model_revision'] == execution['model_revision'] ==
                    case['expected_final_model_revision'], 'retained_projection_final_model_mismatch')
            report = W/'restored'/case['full_primary_audit_member']; full = file_record(report)
            require(full['sha256'] == case['full_primary_audit_sha256'], 'retained_projection_original_audit_changed')
            write(W/(case['id']+'-projection.json'), projection)
            ref = store_data2(output, D)
            rows.append(dict(id=case['id'], projection=projection, physical_DATA=ref, physical_audit=audit,
                original_full_primary_audit=full, original_training_outcome=execution['training_outcome'],
                source_execution_re_attested=False, native_import_verified=False, new_Train=0, new_Native_calls=0))
            del audit, execution; gc.collect(); guard()
        require(_source_snapshot(A, q['actor_commit']) == before, 'retained_projection_source_changed')
        receipt = dict(kind='timelearner_retained_cold_physical_projection_receipt', schema_version=1,
            catalogue=q['catalogue'], restored=restoration, cases=rows,
            source_histories_retained_separately=True, native_import_verified=False,
            training_certificate_transferred=False, recognition_complete=False, new_Train=0,
            new_Native_calls=0, scientific_verdict=None)
        write(O/'receipt.json', receipt); ref = store_data2(O/'receipt.json', D)
        write(O/'terminal.json', dict(execution='completed', validity='valid_physical_projection',
            cases=len(rows), receipt=ref, new_Train=0, new_Native_calls=0,
            native_import_verified=False, recognition_complete=False, scientific_verdict=None))
    except BaseException as e:
        write(O/'failure.json', dict(reason=repr(e), traceback=traceback.format_exc(), no_Native_retry=True)); raise
    finally:
        stop.set()
        if thread: thread.join(timeout=15)
        if volume: disk.release(volume['token'], note='Retained projection ended; original archive untouched.')
        if lease: main.release(lease['token'], note='Data-only projection ended; no Native or Train launched.')

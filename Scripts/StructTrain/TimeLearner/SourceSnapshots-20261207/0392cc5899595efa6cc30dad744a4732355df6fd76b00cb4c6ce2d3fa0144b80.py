"""Retain one closed negative Train, its real runtime and frozen declarations.

This is byte/closure collection. The unchanged scientific outcome is invalid_model.
It never evaluates the stopped model or alters its still-running parent queue.
"""
from pathlib import Path
import _thread
import argparse
import datetime
import hashlib
import json
import os
import shutil
import stat
import subprocess
import sys
import threading
import traceback

sys.dont_write_bytecode = True
GIB = 1024**3


def load(p):
    return json.loads(Path(p).read_bytes())


def write(p, q):
    with Path(p).open('x', encoding='utf8') as stream:
        json.dump(q, stream, indent=2, allow_nan=False)
        stream.write('\n')


def run(controls):
    controls = Path(controls).resolve(strict=True)
    q = load(controls/'request.json')
    base = Path('/home/user/Nmsdk-experiments')
    assert controls.parent == base/'requests' and q['schema_version'] == 1
    assert q['kind'] == 'timelearner_closed_negative_cold_Train_primary'
    actor, source, out, original = map(Path, (q['actor'], q['source_case'], q['output'], q['original_controls']))
    assert source == Path('/mnt/disk2tb/Nmsdk-StructTrainExpData/experiments/timelearner/Cold-frequency-Classic-Branch-Rs-fr1516/candidate-Classic-Rs-20000Hz')
    assert out.parent == base/'readbacks' and not out.exists()
    nas = Path('/mnt/disk4tb/Nmsdk-StructTrainExpArchive')
    assert load(nas/'archive.root.json')['authoritative_root'] == '/media/user/Data/Nmsdk-StructTrainExpArchive'
    sys.path.insert(0, str(actor))
    from Scripts.StructTrain.TimeLearner.contained_process import inspect
    from Scripts.StructTrain.TimeLearner.external_archive import store
    from Scripts.StructTrain.TimeLearner.owned_python_job import _source_snapshot, _allocated_output_bytes
    from Scripts.StructTrain.TimeLearner.portable_primary import create_native_bundle
    from Scripts.StructTrain.TimeLearner.process_runner import verify_runtime
    from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
    from Scripts.StructTrain.TimeLearner.runtime import file_record, source_closure

    out.mkdir()
    write(out/'owner.json', dict(pid=os.getpid(), start_ticks=Path('/proc/self/stat').read_text().rsplit(')', 1)[1].split()[19],
        boot_id=Path('/proc/sys/kernel/random/boot_id').read_text().strip(), utc=datetime.datetime.now(datetime.timezone.utc).isoformat()))
    pool = Reservations.open_existing(base/'resource-reservations.sqlite3')
    io_path = base/'report-reservations.sqlite3'
    io = Reservations.open_existing(io_path) if io_path.exists() else Reservations(io_path)
    lease = thread = None
    stop, errors = threading.Event(), []
    staging = nas/'staging'/q['job_id']

    def guard():
        assert not errors and not (out/'cancel.request').exists()
        available = pool.inspect()['available']
        assert available['memory_bytes'] >= q['memory_bytes'] and available['disk_bytes'] >= q['maximum_output_bytes']
        assert shutil.disk_usage(base).free >= q['minimum_free_bytes']
        assert shutil.disk_usage(nas).free >= 16*GIB
        used = _allocated_output_bytes(out)+(_allocated_output_bytes(staging) if staging.exists() else 0)
        assert used <= q['maximum_output_bytes']

    def inventory(root):
        rows = {}
        for path in root.rglob('*'):
            mode = path.lstat().st_mode
            assert stat.S_ISDIR(mode) or stat.S_ISREG(mode), 'closed_negative_special_namespace'
            if stat.S_ISREG(mode):
                record = file_record(path)
                rows[path.relative_to(root).as_posix()] = dict(bytes=record['size'], sha256=record['sha256'])
        assert len(rows) <= 2048 and sum(r['bytes'] for r in rows.values()) <= GIB
        return rows

    def git(*args):
        return subprocess.check_output(['git', '-C', str(original), *args], env={**os.environ, 'GIT_NO_LAZY_FETCH':'1'})

    try:
        before_actor = _source_snapshot(actor, q['actor_commit'])
        write(out/'source-before.json', before_actor)
        assert file_record(controls/'worker.py')['sha256'] == q['worker_sha256']
        assert not staging.exists() and shutil.disk_usage(nas).free >= 16*GIB+q['maximum_output_bytes']
        guard()
        lease = io.reserve(q['job_id'], [dict(path=str(p), access=a) for p,a in
            ((actor,'read'), (controls,'read'), (source,'read'), (out,'write'), (base/'bounded-primary-io','write'))], ttl_seconds=600)
        write(out/'reservation.json', lease)
        def watched():
            while not stop.wait(10):
                try:
                    guard(); io.heartbeat(lease['token'], ttl_seconds=600)
                except BaseException as error:
                    errors.append(str(error)); _thread.interrupt_main(); return
        thread = threading.Thread(target=watched, daemon=True); thread.start()
        closed = inspect(source/'process/contained')
        assert closed['all_processes_closed'] is True and closed['binding'] == q['closed_binding']
        write(out/'native-closure-before.json', closed)
        execution = load(source/'native/execution.json')
        assert execution['sha256'] == q['execution_semantic_sha256'] and execution['training_outcome'] == 'invalid_model'
        assert execution['completed_boundary'] is False and execution['native_execution_counts']['native_trials'] == 24
        assert file_record(source/'native/train_stopped_state.json')['sha256'] == q['package_file_sha256']
        original_head = git('rev-parse','HEAD').decode().strip()
        assert original_head == q['original_controls_commit'] and not git('status','--porcelain').strip()
        git('bundle','create',str(out/'original-controls.bundle'),'--all')
        assert subprocess.run(['git','bundle','verify',str(out/'original-controls.bundle')],cwd=original,capture_output=True).returncode == 0
        before = inventory(source)
        assert len(before) == q['expected_case_files'] and sum(r['bytes'] for r in before.values()) == q['expected_case_bytes']
        write(out/'source-case-inventory-before.json', before)
        files = {'case/'+name:source/name for name in before}
        files['original-control-Git/original-controls.bundle'] = out/'original-controls.bundle'
        for path in original.iterdir():
            if path.is_file(): files['original-controls/'+path.name] = path
        meta = base/'readbacks/Cold-frequency-Classic-Branch-Rs-fr1516'
        for name in q['immutable_metadata']:
            files['original-case-metadata/'+name] = meta/name
        for path in controls.iterdir():
            if path.is_file(): files['collector-control/'+path.name] = path
        runtime = load(source/'process/runtime.json'); verify_runtime(runtime)
        sdk = Path(q['native_sdk'])
        assert source_closure(sdk) == runtime['source_closure']
        loaded = load(source/'process/loaded-files.json')
        assert type(loaded) is list and len(loaded) == 26
        retained = {}
        for role, records in (('actual-loaded',loaded), ('app-ini',[runtime['app_ini']]), ('compiler',[runtime['compiler']])):
            for i, record in enumerate(records):
                path = Path(record['path']); actual = file_record(path)
                assert actual['size'] == record['size'] and actual['sha256'] == record['sha256']
                logical = 'runtime/'+role+'/'+str(i).zfill(3)+'-'+path.name
                files[logical] = path; retained[logical] = actual
        write(out/'retained-runtime.json', retained)
        files['collector-proof/retained-runtime.json'] = out/'retained-runtime.json'
        files['collector-proof/source-case-inventory-before.json'] = out/'source-case-inventory-before.json'
        files['collector-proof/native-closure-before.json'] = out/'native-closure-before.json'
        assert sum(p.stat().st_size for p in files.values()) <= GIB
        (nas/'staging').mkdir(exist_ok=True)
        bundle = create_native_bundle(files, staging, dictionary_bytes=32*1024**2, deduplicate_content=True)
        guard()
        after = inventory(source)
        assert after == before and inspect(source/'process/contained')['binding'] == closed['binding']
        assert inspect(source/'process/contained')['all_processes_closed'] is True
        assert git('rev-parse','HEAD').decode().strip() == original_head and not git('status','--porcelain').strip()
        assert source_closure(sdk) == runtime['source_closure']
        assert _source_snapshot(actor, q['actor_commit']) == before_actor
        for record in retained.values(): assert file_record(Path(record['path'])) == record
        objects = {name:store(staging/name,nas) for name in ('bundle.json','primary.tar.xz')}
        catalog = dict(kind='timelearner_closed_negative_cold_Train_primary', schema_version=1,
            source_case=str(source), source_queue_controller_may_still_be_running=True,
            original_outcome='invalid_model', completed_boundary=False, raw_native_trials=24,
            source_runtime_fingerprint=runtime['runtime_fingerprint'], source_closure=runtime['source_closure'],
            original_controls_commit=original_head, collector_control_commit=subprocess.check_output(['git','-C',str(controls),'rev-parse','HEAD']).decode().strip(),
            producer_root=q['producer_root'], objects=objects, members=len(bundle['members']),
            expanded_bytes=bundle['expanded_bytes'], archive_bytes=bundle['archive_bytes'],
            all_native_processes_closed=True, all_original_case_names_and_bytes_retained=True,
            actual_loaded_runtime_files_retained=True, source_case_files=len(before),
            independent_restore_and_audit_complete=False, new_Train=False, new_Test=False, scientific_verdict=None)
        write(out/'catalog.json',catalog)
        target=nas/'experiments/2026-11-29'/(q['job_id']+'.json')
        assert not target.exists(); target.parent.mkdir(parents=True,exist_ok=True)
        target.write_bytes((out/'catalog.json').read_bytes())
        assert target.read_bytes()==(out/'catalog.json').read_bytes()
        write(out/'source-after.json',before_actor)
        write(out/'terminal.json',dict(execution='completed',validity='bytes_and_native_closure_verified',
            catalog=file_record(target), original_outcome='invalid_model', native_trials=24,
            independent_restore_and_audit_complete=False, new_Train=False, new_Test=False, scientific_verdict=None))
    except BaseException as error:
        write(out/'failure.json',dict(error=str(error),traceback=traceback.format_exc(),monitor_errors=errors,new_Train=False,new_Test=False)); raise
    finally:
        stop.set()
        if thread is not None: thread.join(timeout=12)
        if lease is not None: io.release(lease['token'],note='Closed negative Train archive collector stopped; live parent queue and runtimes unchanged.')


if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--controls',required=True)
    run(parser.parse_args().controls)

"""Audit a closed native Train using the complete production evidence path.

This reader never runs a model or changes the archived Train. Its memory is
bounded by the owning systemd unit; a separate IO reservation leaves an active
model's declared resources intact. Arithmetic diagnostics are not certificates.
"""
from pathlib import Path
import argparse
import datetime
import hashlib
import json
import os
import shutil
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


def digest(path):
    h = hashlib.sha256()
    with Path(path).open('rb') as stream:
        for block in iter(lambda: stream.read(1024**2), b''):
            h.update(block)
    return h.hexdigest()


def available_memory():
    fields = dict(line.split(':', 1) for line in Path('/proc/meminfo').read_text().splitlines())
    return int(fields['MemAvailable'].split()[0])*1024


def run(controls):
    sys.dont_write_bytecode = True
    controls = Path(controls).resolve(strict=True)
    q = load(controls/'request.json')
    version = q.get('schema_version')
    assert q['kind'] == 'timelearner_closed_training_audit' and type(version) is int and version in (1, 2)
    base, actor, source, out = (Path(q[k]) for k in ('worker_root', 'actor', 'source_case', 'output'))
    assert controls.parent == base/'requests' and out.parent == base/'readbacks' and not out.exists()
    assert source.is_absolute() and source.resolve(strict=True) == source and not source.is_symlink()
    assert source != out and not out.is_relative_to(source) and not source.is_relative_to(out)
    marker = source
    while marker != marker.parent and not (marker/'data.root.json').is_file():
        marker = marker.parent
    assert load(marker/'data.root.json')['storage_id'] == '53aa6baa-14da-4688-b16c-7bbd52b8dae3'
    out.mkdir()
    write(out/'owner.json', dict(pid=os.getpid(), start_ticks=Path('/proc/self/stat').read_text().rsplit(')', 1)[1].split()[19],
        boot_id=Path('/proc/sys/kernel/random/boot_id').read_text().strip()))
    sys.path.insert(0, str(actor))
    from Scripts.StructTrain.TimeLearner.native_pipeline_worker import audit_execution, _artifact_records
    from Scripts.StructTrain.TimeLearner.owned_python_job import _source_snapshot, _allocated_output_bytes
    from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations, coalesce_resource_requests
    from Scripts.StructTrain.TimeLearner.runtime import file_record
    from Scripts.StructTrain.TimeLearner.candidate_window_contract import calculate_window
    from Scripts.StructTrain.TimeLearner.candidate_window_binding_evidence import reference_seed
    lease = monitor = None
    stop = threading.Event()
    failures = []
    pool = Reservations.open_existing(base/'resource-reservations.sqlite3')
    io = pool if version == 2 else Reservations.open_existing(base/'report-reservations.sqlite3')
    if version == 2:
        assert file_record(Path(__file__))['sha256'] == q['worker_sha256']
        group = Path('/sys/fs/cgroup')/Path('/proc/self/cgroup').read_text().strip().split(':', 2)[-1].lstrip('/')
        assert (group/'memory.max').read_text().strip() == str(q['memory_bytes'])
        assert (group/'memory.swap.max').read_text().strip() == '0'
        assert available_memory() >= q['memory_bytes']+1024**3
        job_path = Path(q['source_job']['path'])
        assert job_path.parent == source.parent and file_record(job_path) == q['source_job']
    else:
        job_path = source/'job.json'

    def check_resources():
        state = pool.inspect()
        if version == 1:
            assert state['available']['memory_bytes'] >= q['memory_bytes']
        assert available_memory() >= q['minimum_available_memory_bytes']
        assert shutil.disk_usage(base).free >= q['minimum_free_bytes']
        assert _allocated_output_bytes(out) <= q['maximum_output_bytes']
        assert not (out/'cancel.request').exists()

    try:
        before = _source_snapshot(actor, q['actor_commit'])
        write(out/'source-before.json', before)
        check_resources()
        resources = [dict(path=str(p), access=a) for p, a in
            [(actor, 'read'), (controls, 'read'), (source, 'read'), (out, 'write')]]
        if version == 2:
            resources.append(dict(path=str(job_path.parent), access='read'))
            lease = io.reserve(q['job_id'], coalesce_resource_requests(resources), ttl_seconds=600,
                demands=dict(slots=1, memory_bytes=q['memory_bytes'], disk_bytes=q['maximum_output_bytes']))
        else:
            resources.append(dict(path=str(base/'bounded-primary-io'), access='write'))
            lease = io.reserve(q['job_id'], resources, ttl_seconds=600)
        write(out/'reservation.json', lease)

        def heartbeat():
            while not stop.wait(10):
                try:
                    check_resources()
                    io.heartbeat(lease['token'], ttl_seconds=600)
                except BaseException as error:
                    failures.append(str(error))
                    _thread.interrupt_main()
                    return

        monitor = threading.Thread(target=heartbeat, daemon=True)
        monitor.start()
        native = source/'native'
        job = load(job_path)
        execution = load(native/'execution.json')
        assert execution['execution'] == 'completed'
        package_path = native/execution['package_path']
        assert package_path.parent == native and package_path.name in ('train_stopped_state.json', 'train_learned_state.json')
        execution_hash, package_hash = digest(native/'execution.json'), digest(package_path)
        assert (execution_hash, package_hash) == (q['execution_file_sha256'], q['package_file_sha256'])
        write(out/'progress.json', dict(stage='full-production-native-training-audit', source_case=str(source)))
        audit = audit_execution('train', native, job)
        write(out/'production-training-audit.json', audit)
        if version == 2:
            # The old arithmetic diagnostic describes a zero-edit seed stall.
            # Edited completed histories use the full production auditor above;
            # they cannot be reconstructed from their final parameters as seeds.
            assert digest(native/'execution.json') == execution_hash and digest(package_path) == package_hash
            assert file_record(job_path) == q['source_job']
            assert _source_snapshot(actor, q['actor_commit']) == before and not failures
            final_artifacts = _artifact_records(native, execution)
            write(out/'terminal.json', dict(kind='timelearner_closed_training_audit_result', schema_version=2,
                execution='completed', UTC=datetime.datetime.now(datetime.timezone.utc).isoformat(),
                source_case=str(source), execution_file_sha256=execution_hash, package_file_sha256=package_hash,
                production_audit=audit, source_and_primary_unchanged=True,
                final_artifacts_rehashed=len(final_artifacts), reference_only_arithmetic_diagnostics_applicable=False,
                original_process_ownership_reattested=False, new_Train=False, new_Native_calls=0,
                scientific_verdict=None))
            return
        summary = load(native/('train_learned_summary.json' if execution['completed_boundary'] else 'train_stopped_summary.json'))
        history = summary.get('historical_summary', summary)
        # Reconstruct seeds from the ACTUAL source binding only AFTER the
        # production auditor has verified all external traces and logical joins.
        package = load(package_path)
        historical = package.get('historical_state', package)
        archive, protocol = historical['measurement_archive'], historical['protocol']
        diagnostics = []
        policy = job['configuration']['composite_measurement']['candidate_window_policy']
        for ordinal, group in enumerate(archive['records'], 1):
            if group['purpose'] != 'reference' or group.get('measurement') is None:
                continue
            index = group['logical_request']['input_index']
            peak = group['measurement']['actual_peak']
            params = history['actual_parameters']
            assert history['applied_edits'] == 0 and history['model_epoch'] == 0
            seed = reference_seed(group, archive['source_binding'], protocol)
            assert seed['initial_parameters'] == params
            candidate = dict(grid=seed['grid'], declared_maximum_samples=job['configuration']['maximum_samples'],
                parameters=params, capacitance=seed['initial_capacitance'])
            try:
                result = dict(computation=calculate_window(policy, seed, candidate))
            except ValueError as error:
                result = dict(rejection=str(error))
            p = policy['inputs'][index]
            diagnostics.append(dict(group='group-'+str(ordinal).zfill(6)+'.json', input_index=index, measured_first_frame=peak['first_sample'],
                measured_last_frame=peak['last_sample'], proposed_first=peak['first_sample']-p['base_left_guard_frames'],
                proposed_last=peak['last_sample']+p['base_right_guard_frames'], hard_first=p['hard_first_frame'], hard_last=p['hard_last_frame'],
                diagnostic_only=True, reference_seed_from_verified_primary=True, native_seed_replay_attested=False, **result))
        write(out/'window-arithmetic-diagnostics.json', diagnostics)
        final_artifacts = _artifact_records(native, execution)
        assert digest(native/'execution.json') == execution_hash and digest(package_path) == package_hash
        assert _source_snapshot(actor, q['actor_commit']) == before and not failures
        write(out/'source-after.json', before)
        write(out/'terminal.json', dict(kind='timelearner_closed_training_audit_result', schema_version=1,
            execution='completed', UTC=datetime.datetime.now(datetime.timezone.utc).isoformat(), source_case=str(source),
            execution_file_sha256=execution_hash, package_file_sha256=package_hash, production_audit=audit,
            arithmetic_diagnostics=diagnostics, final_artifacts_rehashed=len(final_artifacts),
            source_and_primary_unchanged=True, new_Train=False, scientific_verdict=None))
    except BaseException as error:
        write(out/'failure.json', dict(error=str(error), traceback=traceback.format_exc(), new_Train=False))
        raise
    finally:
        stop.set()
        if monitor is not None:
            monitor.join(15)
        if lease is not None:
            io.release(lease['token'], note='Closed primary-data audit controller has stopped its monitor; no model process was launched.')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--controls', type=Path, required=True)
    run(parser.parse_args().controls)

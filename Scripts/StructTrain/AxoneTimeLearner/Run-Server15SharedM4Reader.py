"""One independent read of closed shared-M4 files; execute only in OwnedWorker."""
import argparse
import importlib.util
import io
import json
import os
from pathlib import Path
import socket
import sys
import traceback
from contextlib import redirect_stdout
from types import SimpleNamespace

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).parent))
import shared_m4_runtime_contract as h


def native_arguments(a, gate, runtime, cache, attempt, group_ticket):
    return ['--source-root', str(a.source_root), '--runtime', str(runtime), '--cache', str(cache),
        '--protocol', str(a.protocol), '--data-root', str(a.data_root), '--output', str(attempt),
        '--archive-id', '7d37d9df-beda-4bdd-9cc2-7068e364f154', '--expected-root-commit', h.COMPILED_ROOT,
        '--partition', 'all', '--case-id', h.native_id(a.condition_id), '--wall-seconds', '86400',
        '--memory-bytes', str(h.NATIVE_MEMORY), '--native-group-ticket', '../' + group_ticket.name]


def validate_owned_native(job, request, identity, *, entry, arguments, gate_pid):
    h.need(h.natural(job) and request['entry'] == dict(path=str(entry), size=entry.stat().st_size,
        sha256=h.raw_record(entry)['sha256']), 'reader_native_job_or_entry')
    h.need(request['arguments'] == arguments and request['memory_bytes'] == h.OUTER_MEMORY and
        request['maximum_processes'] == 32 and request['maximum_wall_seconds'] == 87000, 'reader_native_arguments_or_limits')
    h.need(job['job_name'] == request['job_name'] == identity['job_name'] and identity['pid'] == gate_pid and
        identity['creation_filetime'] == job['process_times']['creation_filetime'], 'reader_native_process_binding')


def audit(a):
    h.need(socket.gethostname().upper() == 'AQUA3060', 'reader_server')
    for key in ('source_root', 'protocol', 'data_root'): setattr(a, key, getattr(a, key).resolve(strict=True))
    h.need(a.data_root == Path(r'E:\Nmsdk-AxoneTimeLearner-Data') and
        a.source_root == Path(r'C:\Projects\nmsdk-axone-sdks\2d04abb4'), 'reader_declared_roots')
    value = h.read(a.protocol); gate = Path(__file__).with_name('Run-Server15NativeGate.py')
    h.admit_source(value, a.source_root, gate)
    runtime = h.slot_runtime(a.data_root, a.condition_id)
    cache = Path(r'C:\Projects\nmsdk-axone-builds') / h.BUILD_NAME / 'CMakeCache.txt'
    before = h.artifacts(a.source_root, data=a.data_root, runtime=runtime, cache=cache,
        tools_root=Path(__file__).resolve().parents[3], condition_id=a.condition_id)
    claim = h.claim_path(a.condition_id); expected_claim = h.claim_value(value, a.condition_id)
    h.need(h.read(claim) == expected_claim, 'reader_original_claim')
    attempt = a.data_root / 'NativeChecks' / expected_claim['attempt_id']
    association = h.read(claim.with_name('group.json')); group_ticket = Path(association['ticket']['path'])
    h.need(h.record(group_ticket) == association['ticket'], 'reader_group_ticket_changed')
    manifest_path = group_ticket.parent / 'manifest.json'; manifest = h.read(manifest_path)
    h.need(h.record(manifest_path) == association['manifest'], 'reader_group_manifest_changed')
    ordinal = [w['case_id'] for w in manifest['workers']].index(a.condition_id)
    worker = manifest['workers'][ordinal]; owned = Path(worker['output'])
    h.need(owned == group_ticket.parent / ('w' + str(ordinal)) and group_ticket.parent.is_relative_to(a.data_root / 'GroupWorkers'),
        'reader_group_owned_output')
    job, request, process = (h.read(owned / n) for n in ('result.json', 'request.json', 'owned-process.json'))
    use = h.read(claim.with_name('native-start-authorized.json'))
    h.need(use['kind'] == 'axone_shared_m4_native_start_authorization' and use['condition_id'] == a.condition_id and
        use['claim_record'] == h.raw_record(claim) and use['actual_model_execution_attested'] is False, 'reader_claim_consumption')
    validate_owned_native(job, request, process, entry=gate,
        arguments=native_arguments(a, gate, runtime, cache, attempt, group_ticket), gate_pid=use['gate_pid'])
    admission = h.read(attempt / 'native-group-admission-before.json')
    h.need(admission == h.read(attempt / 'native-group-admission-after.json') and admission['caller_pid'] == use['gate_pid'] and
        admission['caller_kernel_job_membership_verified'] is True and admission['coordinator_lock_observed_held'] is True and
        admission['execution_scope'] == 'shared_m4_engineering_private_slots_v1' and
        admission['worker_binding']['job_name'] == job['job_name'] == worker['job_name'], 'reader_captured_group_membership')
    for row in admission['external_data_inputs']:
        h.need(h.raw_record(row['path']) == dict(bytes=row['bytes'], sha256=row['sha256']), 'reader_group_evidence_changed')
    result = h.read(attempt / 'result.json')
    h.need(result['complete'] and result['native_checks_passed'] and result['expected_cases'] == 1 and
        result['selected_test_id'] == h.native_id(a.condition_id) and result['source_commit'] == h.COMPILED_ROOT,
        'reader_native_not_complete')
    consumption = h.read(attempt / 'shared-m4-primary-claim.json')
    h.need(consumption == dict(primary_claim=h.record(claim), consumption=use), 'reader_captured_consumption')
    pointer = a.data_root / 'Seals' / expected_claim['attempt_id'] / 'pointer.archive.json'
    pointer_before = h.record(pointer)
    adapter_spec = importlib.util.spec_from_file_location('shared_m4_closed_archive',
        a.source_root / 'Scripts/StructTrain/AxoneTimeLearner/Seal-Server15Attempt.py')
    adapter = importlib.util.module_from_spec(adapter_spec); adapter_spec.loader.exec_module(adapter)
    def verify_seal():
        with redirect_stdout(io.StringIO()):
            adapter.verify(SimpleNamespace(data_root=a.data_root, archive_id='7d37d9df-beda-4bdd-9cc2-7068e364f154',
                verify_pointer=pointer, maximum_bytes=8 * 1024**3, maximum_files=1000000))
        h.need(h.record(pointer) == pointer_before, 'reader_native_seal_changed')
    verify_seal()
    condition = h.read(a.source_root / value['condition_records'][a.condition_id]['workspace_path'])
    native_dir = attempt / 'native-gate/process/AxoneNativeProbe' / h.native_id(a.condition_id).split('.', 1)[1]
    reader_path = Path(__file__).with_name('shared_m4_observation.py')
    spec = importlib.util.spec_from_file_location('qualified_shared_m4_observation', reader_path)
    reader = importlib.util.module_from_spec(spec); spec.loader.exec_module(reader)
    verdict = reader.audit_case(native_dir, condition)
    verify_seal()
    h.need(before == h.artifacts(a.source_root, data=a.data_root, runtime=runtime, cache=cache,
        tools_root=Path(__file__).resolve().parents[3], condition_id=a.condition_id), 'reader_context_changed')
    return dict(kind='axone_shared_m4_independent_case_reading', finished=True, complete=True,
        condition_id=a.condition_id, source_commit=h.COMPILED_ROOT, native_job=h.record(owned / 'result.json'),
        native_result=h.record(attempt / 'result.json'), native_pointer=pointer_before, recipe=h.record(a.protocol), data_audit=verdict,
        reader_source=h.record(reader_path), models_executed_by_reader=False, training_repeated=False,
        classification_attested=False, independent_Cal_Test_performed=False, full_P8_accepted=False)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source-root', type=Path, required=True)
    parser.add_argument('--protocol', type=Path, required=True)
    parser.add_argument('--data-root', type=Path, required=True)
    parser.add_argument('--condition-id', choices=h.ids(), required=True)
    a = parser.parse_args()
    target = Path.cwd() / 'verification.json'; h.need(not target.exists(), 'reader_fresh_output')
    state = dict(kind='axone_shared_m4_independent_case_reading', finished=False, complete=False, models_executed_by_reader=False)
    try: state = audit(a)
    except Exception: state.update(finished=True, error=traceback.format_exc())
    raw = (json.dumps(state, indent=2) + '\n').encode(); h.need(len(raw) <= 1024**2, 'reader_result_size')
    with target.open('xb') as f: f.write(raw); f.flush(); os.fsync(f.fileno())
    return 0 if state['complete'] else 1


if __name__ == '__main__': raise SystemExit(main())

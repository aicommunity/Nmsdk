"""Execute one declared P5 span batch or cold gate; preserve every attempt."""
from __future__ import annotations
import argparse
from contextlib import redirect_stdout
import importlib.util
import io
import json
import os
from pathlib import Path
import re
import shutil
import socket
import subprocess
import sys
import traceback
from types import SimpleNamespace
import uuid

sys.path.insert(0, str(Path(__file__).resolve().parent))
from main_capacity import DiskCapacity, record
from main_execution_budget import GIB, validate_limits

SCRIPTS = 'Scripts/StructTrain/AxoneTimeLearner/'
GIT = r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe'


def need(value, reason):
    if not value:
        raise RuntimeError(reason)


def read(path):
    return json.loads(path.read_bytes())


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for name in ('source-root', 'runtime', 'cache', 'data-root', 'protocol'):
        p.add_argument('--'+name, type=Path, required=True)
    p.add_argument('--root-commit', required=True); p.add_argument('--attempt-id', required=True)
    p.add_argument('--cold-case-id')
    a = p.parse_args(); sys.dont_write_bytecode = True
    need(socket.gethostname().upper() == 'AQUA3060' and re.fullmatch('[0-9a-f]{40}', a.root_commit), 'p5_batch_server_and_source')
    need(re.fullmatch('[a-z][a-z0-9-]{1,95}', a.attempt_id), 'p5_batch_attempt_id')
    source = a.source_root.resolve(strict=True); protocol_path = a.protocol.resolve(strict=True)
    need(protocol_path.is_relative_to(source/'Bin/Configs/SpikeSamples/StructTrain/AxoneTimeLearner/protocols'),
         'p5_batch_protocol_outside_frozen_sdk')
    need(subprocess.check_output([GIT, '-C', str(source), 'rev-parse', 'HEAD']).decode().strip() == a.root_commit,
         'p5_batch_exact_frozen_source')
    protocol = read(protocol_path)
    kinds = ('axone_all_spans_local_m4_initialization_contract', 'axone_all_spans_local_m4_span_training_contract')
    need(protocol['kind'] in kinds and protocol['runtime_execution_allowed'] is True, 'p5_batch_bound_protocol_required')
    if a.cold_case_id:
        need(protocol['kind'] == kinds[0] and a.cold_case_id in protocol['expected_test_ids'],
             'p5_batch_no_duplicate_scientific_smoke')
    spec = importlib.util.spec_from_file_location('p5_batch_archive', source/SCRIPTS/'Seal-Server15Attempt.py')
    seal = importlib.util.module_from_spec(spec); spec.loader.exec_module(seal)
    data, marker, _ = seal.root_identity(a.data_root, protocol['archive_id'])
    need(Path(protocol['data_root']).resolve(strict=True) == data, 'p5_batch_wrong_data_root')
    limits = protocol['execution_limits']; validate_limits(limits)
    attempt = data/'NativeChecks'/a.attempt_id; control = data/'Experiments'/('dispatch-'+a.attempt_id)
    need(not attempt.exists() and not control.exists() and not (data/'Seals'/a.attempt_id).exists(), 'p5_batch_no_retry')
    control.mkdir(parents=True)
    state = {'kind': 'axone_all_spans_local_m4_dispatch', 'schema_version': 1, 'attempt_id': a.attempt_id,
        'root_commit': a.root_commit, 'protocol_id': protocol['protocol_id'], 'span_ms': protocol.get('span_ms'),
        'native_controller_started': False, 'native_process_closure_verified': False,
        'independent_training_audit_complete': False, 'scientific_result': None, 'finished': False, 'complete': False}
    try:
        auxiliary_reserve = 2*GIB if protocol['kind'] == kinds[1] else GIB
        need(shutil.disk_usage(data).free >= limits['minimum_free_bytes']+limits['maximum_primary_bytes']+auxiliary_reserve,
             'p5_batch_insufficient_space')
        pool = DiskCapacity(protocol['capacity_policy']['registry_directory'])
        need(record(pool.directory/'capability.json') == protocol['capacity_policy']['capability_record'] and
             pool.capability['volume_serial'] == marker['volume_serial'], 'p5_batch_capacity_policy_changed')
        ticket_path = pool.reserve(a.attempt_id, protocol['capacity_case_id'], a.root_commit,
            limits['maximum_primary_bytes']+auxiliary_reserve, str(uuid.uuid4()))
        ticket = read(ticket_path); state['disk_reservation'] = {'path': str(ticket_path), **record(ticket_path)}
        environment = dict(os.environ, GIT_CONFIG_COUNT='2', GIT_CONFIG_KEY_0='gc.auto', GIT_CONFIG_VALUE_0='0',
                           GIT_CONFIG_KEY_1='maintenance.auto', GIT_CONFIG_VALUE_1='false')
        environment['PATH'] = str(Path(GIT).parent)+os.pathsep+environment.get('PATH', '')
        arguments = [sys.executable, '-I', '-S', '-B', str(source/SCRIPTS/'Run-Server15NativeGate.py'),
            '--source-root', str(source), '--runtime', str(a.runtime.resolve(strict=True)),
            '--cache', str(a.cache.resolve(strict=True)), '--protocol', str(protocol_path),
            '--data-root', str(data), '--output', str(attempt), '--archive-id', protocol['archive_id'],
            '--expected-root-commit', a.root_commit, '--partition', 'all',
            '--wall-seconds', str(limits['maximum_wall_seconds']), '--memory-bytes', str(limits['maximum_memory_bytes']),
            '--study-capacity-reservation', str(ticket_path)]
        if a.cold_case_id:
            arguments += ['--case-id', a.cold_case_id]
        (control/'request.json').write_text(json.dumps({'arguments': arguments, 'limits': limits,
            'protocol_record': {'path': str(protocol_path), **record(protocol_path)}}, indent=2)+'\n', encoding='utf-8')
        state['native_controller_started'] = True
        (control/'state.json').write_text(json.dumps(state, indent=2)+'\n', encoding='utf-8')
        with (control/'supervisor.stdout.log').open('xb') as stdout, (control/'supervisor.stderr.log').open('xb') as stderr:
            child = subprocess.run(arguments, stdout=stdout, stderr=stderr, env=environment,
                creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
        state['supervisor_returncode'] = child.returncode
        need((attempt/'result.json').exists(), 'p5_batch_no_terminal_record_reservation_retained')
        with redirect_stdout(io.StringIO()):
            seal.seal(SimpleNamespace(data_root=data, archive_id=protocol['archive_id'], attempt=attempt,
                role='native', seal_id=a.attempt_id, maximum_bytes=64*GIB, maximum_files=1000000))
            pointer_path = data/'Seals'/a.attempt_id/'pointer.archive.json'
            seal.verify(SimpleNamespace(data_root=data, archive_id=protocol['archive_id'], verify_pointer=pointer_path,
                maximum_bytes=64*GIB, maximum_files=1000000))
        pointer = read(pointer_path)
        quantity = pool.commit_closed(ticket['token'], pointer['total_bytes'], pointer)
        state.update(native_process_closure_verified=True, native_pointer={'path': str(pointer_path), **record(pointer_path)},
            quantity_commit=quantity, native_checks_passed=pointer['status']['native_checks_passed'], complete=True,
            status='native_passed_pending_independent_audit' if pointer['status']['native_checks_passed'] else 'closed_native_failure')
    except Exception:
        state.update(status='stopped_without_retry', failure=traceback.format_exc())
    state['finished'] = True
    (control/'state.json').write_text(json.dumps(state, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')
    print(json.dumps({k: state.get(k) for k in ('attempt_id', 'protocol_id', 'status', 'complete', 'native_checks_passed', 'failure')}))
    return 0 if state.get('native_checks_passed') is True and state['complete'] else 1


if __name__ == '__main__':
    raise SystemExit(main())

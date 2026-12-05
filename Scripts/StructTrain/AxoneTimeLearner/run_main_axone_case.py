"""Execute one of 260 main AX cases after its actual phase admission."""
from __future__ import annotations
import argparse
from contextlib import redirect_stdout
import importlib.util
import io
import hashlib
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

BASE = 'Bin/Configs/SpikeSamples/StructTrain/AxoneTimeLearner'
SCRIPTS = 'Scripts/StructTrain/AxoneTimeLearner/'
GIT = r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe'


def need(value, reason):
    if not value:
        raise ValueError(reason)


def read(path):
    return json.loads(Path(path).read_bytes())


def main(canonical_only=False):
    p = argparse.ArgumentParser(description=__doc__)
    for name in ('source-root', 'runtime', 'cache', 'data-root'):
        p.add_argument('--'+name, required=True, type=Path)
    p.add_argument('--root-commit', required=True); p.add_argument('--condition-id', required=True)
    p.add_argument('--canonical-phase-pointer',type=Path)
    p.add_argument('--native-group-ticket',type=Path)
    p.add_argument('--registered-supervision-profile',type=Path)
    p.add_argument('--prestart-recovery-plan',type=Path);p.add_argument('--prestart-recovery-bin-commit')
    p.add_argument('--capacity-reservation',type=Path,help='Preallocated group ticket; never allocate a second native reservation.')
    a = p.parse_args()
    need((a.native_group_ticket is None)==(a.capacity_reservation is None),'main_case_group_requires_preallocated_capacity')
    need(socket.gethostname().upper() == 'AQUA3060' and re.fullmatch('[0-9a-f]{40}', a.root_commit), 'main_case_server_and_source')
    source, runtime, cache = a.source_root.resolve(strict=True), a.runtime.resolve(strict=True), a.cache.resolve(strict=True)
    need(subprocess.check_output([GIT, '-C', str(source), 'rev-parse', 'HEAD']).decode().strip() == a.root_commit,
         'main_case_exact_frozen_source')
    index = read(source/BASE/'P4/main-axone-training-index.json')
    need(index['runtime_execution_allowed'] is True and index['protocol_id']=='P4-main-axone-training-v3' and
         a.condition_id in index['configurations'], 'main_case_bound_index')
    names = list(index['configurations']); ordinal = names.index(a.condition_id)
    config_record = index['configurations'][a.condition_id]; config_path = source/config_record['workspace_path']
    raw = config_path.read_bytes().replace(b'\r\n', b'\n')
    need(len(raw) == config_record['canonical_lf_bytes'] and
         hashlib.sha256(raw).hexdigest() == config_record['canonical_lf_sha256'], 'main_case_bound_configuration_bytes')
    config = json.loads(raw); limits = config['execution_limits']; validate_limits(limits)
    condition = read(source/config['source_condition_record']['workspace_path'])
    spec = importlib.util.spec_from_file_location('main_case_archive_adapter', source/SCRIPTS/'Seal-Server15Attempt.py')
    seal = importlib.util.module_from_spec(spec); spec.loader.exec_module(seal)
    data, marker, _ = seal.root_identity(a.data_root, config['archive_id'])
    need(Path(config['data_root']).resolve(strict=True) == data, 'main_case_data_root')
    from main_canonical_phase import require_phase
    phase=require_phase(source,a.root_commit,data,a.condition_id,a.canonical_phase_pointer,seal,canonical_only)
    attempt_id = f'am-{a.root_commit[:8]}-{ordinal:03d}-01'
    recovery=None
    if a.prestart_recovery_plan is not None or a.prestart_recovery_bin_commit is not None:
        need(a.native_group_ticket is not None and a.registered_supervision_profile is not None,
            'main_case_prestart_recovery_requires_registered_owned_group')
        import prestart_training_recovery as prestart
        attempt_id,recovery=prestart.select_attempt(a,data=data,source=source,config=config,condition=condition,seal=seal,normal_attempt=attempt_id)
    attempt = data/'NativeChecks'/attempt_id
    control = data/'Experiments'/('dispatch-'+attempt_id)
    need(not attempt.exists() and not control.exists() and not (data/'Seals'/attempt_id).exists(), 'main_case_attempt_already_exists_no_retry')
    control.mkdir(parents=True)
    state = {'kind': 'axone_main_case_dispatch', 'schema_version': 1, 'condition_id': a.condition_id,
        'root_commit': a.root_commit, 'attempt_id': attempt_id, 'native_controller_started': False,
        'native_process_closure_verified': False, 'independent_training_audit_complete': False,
        'scientific_result': None, 'finished': False, 'complete': False,'canonical_phase_admission':phase}
    try:
        need(shutil.disk_usage(data).free >= limits['minimum_free_bytes']+limits['maximum_primary_bytes']+GIB,
             'main_case_insufficient_space_for_reservation')
        pool = DiskCapacity(config['capacity_policy']['registry_directory'])
        need(record(pool.directory/'capability.json') == config['capacity_policy']['capability_record'] and
             pool.capability['volume_serial'] == marker['volume_serial'], 'main_case_quantity_capability_changed')
        if a.capacity_reservation is None:
            ticket_path = pool.reserve(attempt_id, a.condition_id, a.root_commit, limits['maximum_primary_bytes']+GIB, str(uuid.uuid4()))
        else:
            ticket_path=a.capacity_reservation.resolve(strict=True)
            admitted=pool.admit(ticket_path,case_id=a.condition_id,root_commit=a.root_commit,storage_id=config['archive_id'],
                minimum_bytes=limits['maximum_primary_bytes']+GIB)
            need(admitted['ticket']['attempt_id']==attempt_id,'main_case_preallocated_attempt_disagrees')
        ticket = read(ticket_path); state['disk_reservation'] = {'path': str(ticket_path), **record(ticket_path)}
        environment = dict(os.environ)
        environment['PATH'] = str(Path(GIT).parent)+os.pathsep+environment.get('PATH', '')
        gate_entry=(Path(__file__).parent/'Run-Server15NativeGate.py' if a.registered_supervision_profile is not None
            else source/SCRIPTS/'Run-Server15NativeGate.py')
        arguments = [sys.executable, '-I', '-S', '-B', str(gate_entry),
            '--source-root', str(source), '--runtime', str(runtime), '--cache', str(cache),
            '--protocol', str(source/BASE/'protocols/P4-main-axone-training-v3.json'),
            '--data-root', str(data), '--output', str(attempt), '--archive-id', config['archive_id'],
            '--expected-root-commit', a.root_commit, '--partition', 'all',
            '--case-id', 'P4Main/AxoneMainStudy.TrainAndExportDeclaredCondition/'+a.condition_id,
            '--wall-seconds', str(limits['maximum_wall_seconds']), '--memory-bytes', str(limits['maximum_memory_bytes']),
            '--main-condition', str(config_path), '--capacity-reservation', str(ticket_path)]
        if a.canonical_phase_pointer is not None:
            arguments+=['--main-canonical-phase',str(a.canonical_phase_pointer.resolve(strict=True))]
        if a.native_group_ticket is not None:
            arguments+=['--native-group-ticket',str(a.native_group_ticket.resolve(strict=True))]
            state['native_group_ticket']={'path':str(a.native_group_ticket.resolve(strict=True)),**record(a.native_group_ticket)}
        if a.registered_supervision_profile is not None:
            arguments+=['--registered-supervision-profile',str(a.registered_supervision_profile.resolve(strict=True))]
        if recovery is not None:
            arguments+=['--prestart-recovery-plan',str(a.prestart_recovery_plan.resolve(strict=True)),
                '--prestart-recovery-bin-commit',a.prestart_recovery_bin_commit]
            state['prestart_recovery']=recovery
        (control/'request.json').write_text(json.dumps({'arguments': arguments, 'limits': limits}, indent=2)+'\n', encoding='utf-8')
        state['native_controller_started'] = True
        (control/'state.json').write_text(json.dumps(state, indent=2)+'\n', encoding='utf-8')
        with (control/'supervisor.stdout.log').open('xb') as stdout, (control/'supervisor.stderr.log').open('xb') as stderr:
            child = subprocess.run(arguments, stdout=stdout, stderr=stderr, env=environment,
                creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
        state['supervisor_returncode'] = child.returncode
        need((attempt/'result.json').exists(), 'main_case_supervisor_has_no_terminal_record_reservation_retained')
        with redirect_stdout(io.StringIO()):
            seal.seal(SimpleNamespace(data_root=data, archive_id=config['archive_id'], attempt=attempt,
                role='native', seal_id=attempt_id, maximum_bytes=64*GIB, maximum_files=1000000))
            pointer_path = data/'Seals'/attempt_id/'pointer.archive.json'
            seal.verify(SimpleNamespace(data_root=data, archive_id=config['archive_id'], verify_pointer=pointer_path,
                maximum_bytes=64*GIB, maximum_files=1000000))
        pointer = read(pointer_path)
        capacity = pool.commit_closed(ticket['token'], pointer['total_bytes'], pointer)
        state.update(native_process_closure_verified=True, native_pointer={'path': str(pointer_path), **record(pointer_path)},
            quantity_commit=capacity, native_checks_passed=pointer['status']['native_checks_passed'],
            status='native_passed_pending_independent_training_audit' if pointer['status']['native_checks_passed'] else 'closed_native_failure',
            complete=True)
    except Exception:
        state.update(status='stopped_without_retry', failure=traceback.format_exc())
    state['finished'] = True
    (control/'state.json').write_text(json.dumps(state, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')
    print(json.dumps({k: state.get(k) for k in ('condition_id', 'status', 'complete', 'native_checks_passed', 'failure')}))
    return 0 if state.get('native_checks_passed') is True and state['complete'] else 1


if __name__ == '__main__':
    raise SystemExit(main())

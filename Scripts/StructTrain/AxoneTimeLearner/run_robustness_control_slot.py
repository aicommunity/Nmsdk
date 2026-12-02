"""One owned P7 engineering-control slot; never acquire a primary-science claim."""
import argparse
import json
import os
from pathlib import Path
import subprocess
import sys
import traceback

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import robustness_window_control as c
from main_capacity import DiskCapacity, record


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--request', type=Path, required=True);p.add_argument('--request-sha256', required=True)
    p.add_argument('--native-group-ticket', type=Path)
    a = p.parse_args();sys.dont_write_bytecode = True
    raw = a.request.read_bytes();c.need(c.b.h.sha(raw) == a.request_sha256, 'immutable_slot_request')
    request = json.loads(raw)
    c.need(request.get('kind') == 'axone_robustness_control_slot_request' and request.get('schema_version') == 1,
           'slot_request_scope')
    source = Path(request['source_root']).resolve(strict=True);data = Path(request['data_root']).resolve(strict=True)
    c.need(source.is_relative_to(Path(r'C:\Projects\nmsdk-axone-sdks')) and
           (source/c.b.h.SCRIPTS/'run_robustness_control_slot.py').read_bytes() == Path(__file__).read_bytes(), 'published_slot')
    recipe = c.b.h.read(source/c.CONTRACT);plan = c.b.h.read(source/c.PLAN)
    condition_path = c.b.h.member(source, plan['condition_record']['workspace_path']);condition = c.b.h.read(condition_path)
    selected = c.PREFIX+request['case_id'];c.condition_valid(recipe, condition, selected)
    c.execution_scope(recipe, selected, a.native_group_ticket)
    pool = DiskCapacity(condition['capacity_policy']['registry_directory'])
    capacity = pool.admit(Path(request['capacity_ticket']), case_id=condition['id'], root_commit=request['root_commit'],
        storage_id=c.b.h.ARCHIVE, minimum_bytes=condition['execution_limits']['maximum_primary_bytes']+1024**3)['ticket']
    c.need(capacity['attempt_id'] == request['attempt_id'] and capacity['owner_nonce'] == request['owner_nonce'], 'slot_quantity_owner')
    with Path('slot-started.json').open('xb') as f:f.write(c.b.encode({'immutable_request_sha256': a.request_sha256}))
    output = data/'NativeChecks'/request['attempt_id'];c.need(not output.exists(), 'slot_no_native_retry')
    state = {'kind': 'axone_robustness_control_slot_result', 'schema_version': 1,
             'complete': False, 'native_checks_passed': False, 'case_id': request['case_id'],
             'attempt_id': request['attempt_id'], 'primary_scientific_replicates': 0, 'request_record': record(a.request)}
    try:
        argv = ['--source-root', str(source), '--runtime', request['runtime'], '--cache', request['cache'],
            '--protocol', str(source/c.CONTRACT), '--data-root', str(data), '--output', str(output),
            '--archive-id', c.b.h.ARCHIVE, '--expected-root-commit', request['root_commit'],
            '--case-id', selected, '--partition', 'all', '--wall-seconds', str(condition['execution_limits']['maximum_wall_seconds']),
            '--memory-bytes', str(condition['execution_limits']['maximum_memory_bytes']),
            '--main-condition', str(condition_path), '--capacity-reservation', request['capacity_ticket']]
        if a.native_group_ticket is not None:argv += ['--native-group-ticket', str(a.native_group_ticket.resolve(strict=True))]
        os.environ['PATH'] = str(Path(c.runtime.GIT).parent)+os.pathsep+os.environ.get('PATH', '')
        os.environ['GIT_OPTIONAL_LOCKS'] = '0'
        command = [sys.executable, '-I', '-S', '-B', str(source/c.b.h.SCRIPTS/'Run-Server15NativeGate.py'), *argv]
        Path('native-command.json').write_bytes(c.b.encode({'arguments': command}))
        done = subprocess.run(command, creationflags=subprocess.CREATE_NO_WINDOW)
        state['native_controller_returncode'] = done.returncode
        c.need((output/'result.json').is_file(), 'slot_native_terminal_missing_reservation_retained')
        seal = c.b.h.load('P7_control_slot_sealer', source/c.b.h.SCRIPTS/'Seal-Server15Attempt.py')
        from run_robustness_engineering_pipeline import seal_attempt
        path, pointer = seal_attempt(seal, data, output, 'native')
        state.update(native_pointer={'path': str(path), **record(path)},
            native_checks_passed=pointer['status']['native_checks_passed'],
            native_quantity_commit=pool.commit_closed(capacity['token'], pointer['total_bytes'], pointer))
        c.quantity_commit_valid(state['native_quantity_commit'])
        state['complete'] = True
    except Exception:
        state['error'] = traceback.format_exc()
    Path('slot-result.json').write_bytes(c.b.encode(state))
    print(json.dumps({key: state.get(key) for key in ('complete', 'case_id', 'native_checks_passed', 'error')}))
    return 0 if state['complete'] and state['native_checks_passed'] is True else 1


if __name__ == '__main__':
    raise SystemExit(main())

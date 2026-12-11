"""Bounded read-only qualification on actual647 inputs; no scientific dispatch."""
import copy
import importlib.util
from pathlib import Path
import sys
import traceback
sys.dont_write_bytecode = True
OWN = Path(r'C:\Projects\nmsdk-axone-control\p8-peer648-source-01')
spec = importlib.util.spec_from_file_location('r2_648_support', OWN/'p8_peer_control_support.py')
support = importlib.util.module_from_spec(spec); sys.modules[spec.name] = support; spec.loader.exec_module(support)
P = support.read(OWN/'protocol.json')
support.need(P['kind'] == 'axone_P8_original_R2_admission648_qualification' and
             P['node'] == 'AQUA3060' and P['Native_allowed'] is P['new_physical_claims_allowed'] is False and
             P['limits'] == dict(memory_bytes=2*1024**3, maximum_processes=16, maximum_wall_seconds=1800),
             'finite_readonly648_policy')
ctx = support.PeerControl(648, Path(__file__), P, source_files=5)


def worker():
    result = dict(complete=False, Native_executed=False, first_claim_consumed=False,
                  new_tickets_created=False, scientific_dispatch_admitted=False, full_P8_accepted=False)
    try:
        own, _ = ctx.declaration()
        module = support.load('r2_648_validation', OWN/'p8_original_r2_admission.py')
        source = support.C/'p8-peer647-aqua3060-01'
        proof = support.read(source/'verification.json')
        support.need(proof['complete'] is True and proof['reservations_created'] is True and
                     support.natural(support.read(source/'owner.json')), 'closed647')
        rows = []; protected = {}
        for label in ('seq', 'roundrobin'):
            case = 'p8s_span25_r02_cyclic_o0_uniform_managed_' + label
            directory = source/case
            a = support.read(directory/'admission.json')
            declared = [r for r in proof['admissions'] if Path(r['path']).parent.name == case]
            support.need(len(declared) == 1 and support.record(directory/'admission.json') ==
                         {k:declared[0][k] for k in ('bytes', 'sha256')}, 'original_admission_record')
            raw = ctx.blob(ctx.receiver/'Bin', own['bin_commit'], a['generated_config_workspace_path'])
            support.need(raw == (directory/'runtime-case.json').read_bytes(), 'actual647_and_Git_config_match')
            rows.append((a, raw, label, Path(a['first_claim']).parent.exists()))
            for path in (directory/'admission.json', directory/'runtime-case.json'):
                protected[str(path)] = support.record(path)
        module.validate_pair(rows)
        rejected = []
        def refuse(name, altered):
            try: module.validate_pair(altered)
            except (ValueError, KeyError, TypeError): rejected.append(name)
            else: raise ValueError('fault_not_rejected_' + name)
        for path, replacement in [
            (('native_limits', 'maximum_wall_seconds'), 108000),
            (('outer_limits', 'maximum_wall_seconds'), 118800),
            (('native_limits', 'memory_bytes'), 8*1024**3),
            (('central_capacity_admission', 'ticket', 'registry_directory'), r'C:\wrong-pool'),
            (('central_capacity_admission', 'ticket', 'reserved_bytes'), 16*1024**3),
            (('physical_execution_sha256',), '0'*64),
            (('schedule',), 'safe_step_round_robin'),
            (('execution_node',), 'MINIPC'),
            (('first_claim_consumed',), True),
            (('automatic_retry_allowed',), True),
            (('independent_Test_admitted',), True),
            (('reader646_inventory', 'sha256'), '0'*64),
            (('producer_root',), '0'*40),
        ]:
            altered = copy.deepcopy(rows); current = altered[0][0]
            for key in path[:-1]: current = current[key]
            current[path[-1]] = replacement; refuse('.'.join(path), altered)
        altered = copy.deepcopy(rows); a, raw, label, _ = altered[0]
        altered[0] = (a, raw, label, True); refuse('actual_claim_exists', altered)
        altered = copy.deepcopy(rows); a, raw, label, exists = altered[0]
        altered[0] = (a, raw+b' ', label, exists); refuse('configuration_byte_change', altered)
        refuse('duplicate_schedule', [rows[0], rows[0]])
        refuse('missing_schedule', [rows[0]])
        support.need(all(support.record(path) == record for path, record in protected.items()) and
                     all(not Path(r[0]['first_claim']).parent.exists() for r in rows), 'unchanged_inputs_and_claims')
        result.update(complete=True, producer_root=own['root_commit'], producer_bin=own['bin_commit'],
                      actual_configurations_read=2, semantic_faults_rejected=rejected,
                      validator_record=support.ref(OWN/'p8_original_r2_admission.py'),
                      production_dispatch_and_runtime_resource_qualification_still_required=True)
    except Exception: result['error'] = traceback.format_exc()
    result['finished'] = True; support.save(ctx.out/'verification.json', result)
    return 0 if result['complete'] else 1


if __name__ == '__main__':
    raise SystemExit(worker() if sys.argv[1:] == ['--worker'] else ctx.run())

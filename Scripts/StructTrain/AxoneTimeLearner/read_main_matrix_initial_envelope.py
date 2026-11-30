"""Read the declared initial structures, without inferring M4 propagation."""
from __future__ import annotations
import argparse
from collections import Counter
import hashlib
import importlib.util
import json
from pathlib import Path
import socket

AUDIT_SHA = '97eee457fde6b2e2a3741e2ba138ecc42817852ce1497ed1ffc127265a95b8aa'


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--input-root', required=True, type=Path)
    p.add_argument('--source-root', required=True, type=Path)
    p.add_argument('--output', required=True, type=Path)
    a = p.parse_args()
    assert socket.gethostname().upper() == 'AQUA3060' and not a.output.exists()
    module_path = a.source_root/'Scripts/StructTrain/AxoneTimeLearner/audit_main_matrix_inputs.py'
    assert hashlib.sha256(module_path.read_bytes()).hexdigest() == AUDIT_SHA
    spec = importlib.util.spec_from_file_location('accepted_main_input_audit', module_path)
    audit = importlib.util.module_from_spec(spec); spec.loader.exec_module(audit)
    checked = audit.audit(a.input_root, a.source_root)
    manifest_raw = audit.raw(a.input_root/audit.MANIFEST)
    manifest = json.loads(manifest_raw)
    # One representative per (span,capacity,seed), without inflating the
    # distribution by method, normalization or canonical budget repetitions.
    unique = {}
    for record in manifest['cases']:
        c = audit.record_value(a.input_root, record)
        if c['method'] != 'classic' or c['normalization'] != 'ns' or c['training']['maximum_actual_presentations'] != 2048:
            continue
        state = c['initial_state']
        key = (c['nominal_span_ms'], c['receiver_capacity_f'], state['seed_index'])
        assert key not in unique
        unique[key] = {'span_ms': key[0], 'capacity_f': key[1], 'seed_index': key[2],
            'desired_extra_delay_ticks': state['desired_extra_delay_ticks'],
            'passive_attachments': state['passive_attachments'],
            'passive_mapping_errors_s': [r['passive_mapping_error_s'] for r in state['measured_mapping']],
            'axone_delay1_ticks': [r['axone_delay1_ticks'] for r in state['measured_mapping']],
            'branch_physical_banks': len(set(state['passive_attachments']))}
    assert len(unique) == 110
    summaries = []
    for capacity in (1e-9, 25e-12):
        rows = [r for (span, cap, seed), r in unique.items() if cap == capacity]
        errors = [abs(e) for r in rows for e in r['passive_mapping_errors_s']]
        ticks = [t for r in rows for t in r['axone_delay1_ticks']]
        summaries.append({'capacity_f': capacity, 'unique_initial_states': len(rows),
            'maximum_absolute_passive_mapping_error_s': max(errors),
            'maximum_initial_axone_delay1_ticks': max(ticks),
            'initial_states_exceeding_old_pilot_12000_ticks': sum(any(t > 12000 for t in r['axone_delay1_ticks']) for r in rows),
            'initial_inputs_exceeding_old_pilot_12000_ticks': sum(t > 12000 for t in ticks),
            'initial_states_with_branch_aliases': sum(r['branch_physical_banks'] < 4 for r in rows),
            'branch_physical_bank_count_histogram': dict(sorted(Counter(r['branch_physical_banks'] for r in rows).items()))})
    result = {'kind': 'axone_main_initial_envelope_readback', 'schema_version': 1, 'complete': True,
        'input_manifest_canonical_lf_sha256': hashlib.sha256(manifest_raw).hexdigest(),
        'producer_sha256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        'audit_module_sha256': AUDIT_SHA, 'verified_conditions': checked['conditions_verified'],
        'unique_mapping_states': 110, 'summaries': summaries, 'initial_states': list(unique.values()),
        'models_executed': False, 'is_measured_model_evidence': False,
        'runtime_execution_allowed': False, 'scientific_result': None}
    a.output.write_text(json.dumps(result, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')
    print(json.dumps({'complete': True, 'summaries': summaries, 'models_executed': False}))


if __name__ == '__main__':
    main()

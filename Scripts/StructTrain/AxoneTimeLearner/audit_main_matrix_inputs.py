"""Independently audit the declared input layer, never execute a model."""
from __future__ import annotations
import argparse
from collections import Counter, defaultdict
import hashlib
import json
import math
from pathlib import Path
import socket

BASE = 'Bin/Configs/SpikeSamples/StructTrain/AxoneTimeLearner'
MANIFEST = BASE+'/P4/main-matrix-inputs-v1/manifest.json'


def need(value, reason):
    if not value:
        raise ValueError(reason)


def raw(path):
    return path.read_bytes().replace(b'\r\n', b'\n')


def sha(value):
    return hashlib.sha256(value).hexdigest()


def fingerprint(value):
    return sha(json.dumps(value, ensure_ascii=False, sort_keys=True,
                          separators=(',', ':'), allow_nan=False).encode())


def record_value(root, record):
    name = record['workspace_path']
    need(not Path(name).is_absolute() and '..' not in Path(name).parts, 'unsafe_source_path')
    data = raw(root/name)
    need(len(data) == record['canonical_lf_bytes'] and sha(data) == record['canonical_lf_sha256'],
         'source_record_mismatch:'+name)
    need(len(data) <= 1024**2, 'source_file_too_large')
    return json.loads(data)


def audit(root, source_root):
    manifest = json.loads(raw(root/MANIFEST))
    need(manifest['kind'] == 'axone_main_matrix_input_manifest' and manifest['schema_version'] == 1,
         'wrong_input_manifest')
    need(manifest['status'] == 'declared_input_layer_only' and
         manifest['runtime_execution_allowed'] is False and manifest['models_executed'] is False,
         'input_layer_is_not_executable')
    dependencies = {r['workspace_path']: record_value(source_root, r) for r in manifest['source_dependencies']}
    need(len(dependencies) == 7, 'source_dependency_count')
    map_name = 'Docs/StructTrain/AxoneTimeLearner/PassiveTransferMeasuredMap-20261130.json'
    measured = dependencies[map_name]
    points = {r['id']: r for r in measured['rows']}
    need(len(points) == 20 and sum(r['delay_map_eligible'] for r in points.values()) == 18,
         'accepted_map_scope')
    corpora = {}
    corpus_counts = []
    for record in manifest['corpora']:
        c = record_value(root, record)
        span = c['nominal_span_ms']
        need(span not in corpora and c['frequency_hz'] == 20000 and c['M'] == 4, 'corpus_identity')
        need(c['models_executed'] is False and c['used_for_training_or_response_selection'] is False,
             'prospective_corpus_not_response_selected')
        old = dependencies[f'{BASE}/P6/common-inputs-v1/span{span}_f20000.json']
        need(c['target'] == old['target'] and c['historical_matrix'] == old['historical_matrix'],
             'historical_inputs_changed')
        excluded = {tuple(row['expected_source_ticks']) for group in
                    ('historical_matrix', 'calibration_foils', 'independent_test_foils') for row in old[group]}
        if span == 25:
            p5 = dependencies[BASE+'/P5/local-m4-v1/corpus.json']
            excluded.update(tuple(row['expected_source_ticks']) for group in
                            ('calibration_foils', 'independent_test_foils') for row in p5[group])
        need(c['excluded_unique_tick_vectors'] == len(excluded), 'wrong_exclusion_count')
        seen = set(excluded)
        target = c['target']['expected_source_ticks']
        for group, count in (('calibration_foils', 16), ('independent_test_foils', 256)):
            need(len(c[group]) == count, 'wrong_corpus_cardinality')
            for row in c[group]:
                ticks = tuple(row['expected_source_ticks'])
                need(len(ticks) == 4 and ticks[0] == target[0] and ticks[-1] == target[-1] and
                     all(b-a >= 40 for a, b in zip(ticks, ticks[1:])), 'invalid_new_pattern_ticks')
                need(ticks not in seen, 'prior_or_duplicate_cal_test_pattern')
                seen.add(ticks)
                need(fingerprint(list(ticks)) == row['source_tick_json_sha256'] and
                     fingerprint(row['isi_s']) == row['isi_json_sha256'], 'pattern_digest')
                for i in range(1, 4):
                    need(abs(row['isi_s'][i]-(ticks[i]-ticks[i-1])/20000) < 1e-14, 'pattern_isi_disagrees')
        corpora[span] = record
        corpus_counts.append({'span_ms': span, 'excluded_previous': len(excluded), 'new_cal': 16, 'new_test': 256})
    need(set(corpora) == {25, 50, 100, 200, 480}, 'corpus_span_scope')
    expected = set()
    for method in ('classic', 'branch', 'axone'):
        for span in corpora:
            for capacity in ('c1000pf', 'c25pf'):
                for norm in ('ns', 'rs'):
                    for state in ('canonical', *(f'hetero_s{i:02d}' for i in range(10))):
                        for budget in ((128, 512, 2048) if state == 'canonical' else (2048,)):
                            expected.add(f'{method}_span{span}_{capacity}_{norm}_{state}_b{budget}')
    seen_cases, counts, pairings = set(), Counter(), defaultdict(list)
    training_upper = 0
    for record in manifest['cases']:
        c = record_value(root, record)
        check = dict(c); declared = check.pop('input_fingerprint_sha256')
        need(fingerprint(check) == declared, 'input_fingerprint')
        case_id = c['id']
        need(case_id in expected and case_id not in seen_cases, 'duplicate_or_unexpected_condition')
        seen_cases.add(case_id)
        need(c['runtime_execution_allowed'] is False and c['models_executed'] is False and
             c['scientific_result'] is None and c['status'] == 'declared_input_layer_only', 'false_execution_claim')
        method, capacity, norm = c['method'], c['receiver_capacity_f'], c['normalization']
        need(method in ('classic', 'branch', 'axone') and capacity in (1e-9, 25e-12) and norm in ('ns', 'rs'),
             'condition_dimensions')
        need(c['owner_class'] == {'classic': 'NNeuronTimeLearner', 'branch': 'NNeuronTimeLearnerBranch',
                                  'axone': 'NNeuronAxoneTimeLearner'}[method], 'owner_class')
        need(c['source'] == {'dataset_class': 'NDatasetMatrix', 'generator_class': 'NPulseGeneratorTransit',
             'amplitude': 1., 'pulse_width_s': .001, 'frequency_deviation': 0.,
             'one_generator_full_packet_to_every_physical_path': True}, 'source_recipe')
        need(c['corpus_record'] == corpora[c['nominal_span_ms']], 'condition_corpus_binding')
        state, train = c['initial_state'], c['training']
        seed = state['seed_index']
        need(seed is None or type(seed) is int and 0 <= seed < 10, 'seed_index')
        budget = train['maximum_actual_presentations']
        need(budget in ((128, 512, 2048) if seed is None else (2048,)), 'training_budget')
        cap_id = 'c1000pf' if capacity == 1e-9 else 'c25pf'
        state_id = 'canonical' if seed is None else f'hetero_s{seed:02d}'
        need(case_id == f'{method}_span{c["nominal_span_ms"]}_{cap_id}_{norm}_{state_id}_b{budget}',
             'condition_id_disagrees_with_dimensions')
        desired = state['desired_extra_delay_ticks']
        need(len(desired) == 4 and desired[-1] == 0 and desired == sorted(desired, reverse=True) and
             all(type(t) is int and 0 <= t <= c['nominal_span_ms']*20 for t in desired), 'desired_delay_order')
        need(seed is not None or desired == [0]*4, 'canonical_not_minimal')
        need(train['amplitude_absolute_tolerance'] == 1e-5 and train['amplitude_relative_tolerance'] == 0 and
             train['all_characterization_reference_omit_recovery_and_final_windows_count'] is True and
             train['only_target_presented'] is True and not any(train[k] for k in ('post_tune', 'inhibition', 'c_trim')),
             'training_protocol_changed')
        need(train['synchronization_tolerance_s'] == (.001223388540446074 if capacity == 1e-9 else .0001),
             'short_kernel_tolerance_changed')
        need(state['synapses_per_physical_bank'] == 1 and state['resistance_ohm'] == 86e6,
             'initial_amplitude_parameters')
        mappings = state['measured_mapping']; attachments, delay_ticks, delay_s = [], [], []
        need(len(mappings) == 4, 'mapping_shape')
        for i, row in enumerate(mappings):
            point = points[row['measured_m1_point_id']]
            need(point['delay_map_eligible'] and point['capacity_f'] == capacity, 'censored_or_wrong_capacity_map')
            requested = desired[i]/20000
            eligible = [p for p in points.values() if p['capacity_f'] == capacity and p['delay_map_eligible']]
            nearest = min(eligible, key=lambda p: (abs(p['measured_extra_peak_delay_s']-requested), p['length']))
            need(point['id'] == nearest['id'] and row['input_index'] == i and
                 row['desired_extra_delay_ticks'] == desired[i] and row['passive_attachment'] == point['length'],
                 'not_nearest_eligible_measured_point')
            extra = point['measured_extra_peak_delay_s']
            need(abs(row['measured_m1_extra_delay_s']-extra) < 1e-14 and
                 abs(row['passive_mapping_error_s']-(extra-requested)) < 1e-14, 'false_mapping_error')
            ticks, seconds = row['axone_delay1_ticks'], row['axone_delay1_s']
            need(type(ticks) is int and ticks >= 40 and math.floor(seconds*20000) == ticks and
                 abs((ticks-40)/20000-extra) <= .000025000001, 'native_delay_tick_encoding')
            need(abs(row['axone_nominal_extra_delay_s']-(ticks-40)/20000) < 1e-14 and
                 abs(row['axone_nominal_mapping_error_s']-((ticks-40)/20000-requested)) < 1e-14 and
                 abs(row['axone_nominal_minus_measured_m1_s']-((ticks-40)/20000-extra)) < 1e-14,
                 'false_axone_mapping_error')
            attachments.append(point['length']); delay_ticks.append(ticks); delay_s.append(seconds)
        physical = len(set(attachments)) if method == 'branch' else 4
        need(state['physical_receiving_banks'] == physical and
             state['branch_logical_input_aliases'] == (method == 'branch' and physical < 4), 'hidden_bank_alias')
        need(state['passive_attachments'] == ([1]*4 if method == 'axone' else attachments), 'attachment_recipe')
        if method == 'axone':
            a = c['axon_recipe']
            need(a['edited_delay_component'] == 'Delay1' and a['fixed_other_internode_delay_s'] == .002 and
                 a['delay1_ticks'] == delay_ticks and a['delay1_seconds'] == delay_s and
                 a['private_nodes'] == 3 and a['private_paths'] == 4, 'axon_recipe')
        else:
            need(c['axon_recipe'] is None, 'unexpected_axon_recipe')
        need(len(c['unbound_execution_requirements']) == 6, 'missing_execution_preconditions')
        need(c['evaluation'] == {'maximum_calibration_presentations': 51, 'calibration_foils': 16,
             'test_target_windows': 1, 'test_foil_windows': 256, 'historical_windows': 8,
             'fresh_cold_target_replay_windows': 1, 'threshold_frozen_before_test': True,
             'diagnostic_evaluation_after_failed_training': True}, 'evaluation_protocol_changed')
        counts[(method, 'canonical' if seed is None else 'heterogeneous')] += 1
        training_upper += budget
        pairings[(c['nominal_span_ms'], seed, budget)].append((capacity, norm, method, desired, mappings))
    need(seen_cases == expected and len(seen_cases) == manifest['condition_count'] == 780, 'missing_conditions')
    need(training_upper == manifest['upper_bound_actual_training_presentations'] == 1390080, 'aggregate_probe_budget')
    for group in pairings.values():
        need(len(group) == 12 and all(row[3] == group[0][3] for row in group), 'unpaired_desired_initials')
        for capacity in (1e-9, 25e-12):
            same_capacity = [row[4] for row in group if row[0] == capacity]
            need(all(row == same_capacity[0] for row in same_capacity), 'unpaired_measured_mapping')
    return {'kind': 'axone_main_matrix_input_audit', 'schema_version': 1, 'complete': True,
        'conditions_verified': len(seen_cases), 'canonical': sum(n for (m, s), n in counts.items() if s == 'canonical'),
        'heterogeneous': sum(n for (m, s), n in counts.items() if s == 'heterogeneous'),
        'per_method': {m: sum(n for (method, s), n in counts.items() if method == m) for m in ('classic', 'branch', 'axone')},
        'corpus_counts': corpus_counts, 'actual_training_upper_bound': training_upper,
        'runtime_execution_allowed': False, 'models_executed': False, 'scientific_result': None}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--input-root', required=True, type=Path); p.add_argument('--source-root', required=True, type=Path)
    p.add_argument('--output', required=True, type=Path); a = p.parse_args()
    need(socket.gethostname().upper() == 'AQUA3060', 'audit_is_server15_only')
    need(not a.output.exists(), 'new_audit_namespace_required')
    result = audit(a.input_root, a.source_root)
    a.output.write_text(json.dumps(result, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')
    print(json.dumps(result))


if __name__ == '__main__':
    main()

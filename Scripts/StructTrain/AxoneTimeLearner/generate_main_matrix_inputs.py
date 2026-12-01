"""Declare 780 paired initial conditions and fresh Cal/Test inputs, without models.

Run only on AQUA3060. This is an input layer, not an executable native contract:
candidate envelopes, measured reference windows and resource reservations must
be bound separately before any of these conditions can execute.
"""
from __future__ import annotations
import argparse
from decimal import Decimal, ROUND_HALF_UP
import hashlib
import json
import math
from pathlib import Path
import socket
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from generate_common_input_corpus import SplitMix64, sample_group

BASE = 'Bin/Configs/SpikeSamples/StructTrain/AxoneTimeLearner'
MAP = 'Docs/StructTrain/AxoneTimeLearner/PassiveTransferMeasuredMap-20261130.json'
FREQUENCY = 20000
METHODS = ('classic', 'branch', 'axone')
SPANS = (25, 50, 100, 200, 480)
CAPACITIES = (('c1000pf', 1e-9), ('c25pf', 25e-12))
NORMALIZATIONS = ('ns', 'rs')
INPUTS = BASE + '/P4/main-matrix-inputs-v1'
CORPUS = BASE + '/P6/main-inputs-v1'


def encoded(value):
    return (json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False)+'\n').encode()


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def canonical_digest(value):
    return digest(json.dumps(value, ensure_ascii=False, sort_keys=True,
                            separators=(',', ':'), allow_nan=False).encode())


def lf(path):
    return path.read_bytes().replace(b'\r\n', b'\n')


def source(root, name):
    raw = lf(root/name)
    return json.loads(raw), {'workspace_path': name, 'canonical_lf_bytes': len(raw),
                            'canonical_lf_sha256': digest(raw)}


def write(output, name, value):
    raw = encoded(value)
    if len(raw) > 1024**2:
        raise ValueError('source_file_exceeds_1MiB:'+name)
    path = output/name
    if path.exists():
        raise FileExistsError('immutable_source_output_already_exists:'+name)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(raw)
    return {'workspace_path': name, 'canonical_lf_bytes': len(raw),
            'canonical_lf_sha256': digest(raw)}


def delay_seconds(ticks):
    # NAxoneDelay truncates delay*frequency. Select the first representable
    # double >= ticks/F that actually survives that conversion, with no pad.
    result = ticks/FREQUENCY
    while math.floor(result*FREQUENCY) < ticks:
        result = math.nextafter(result, math.inf)
    if math.floor(result*FREQUENCY) != ticks:
        raise ValueError('cannot_encode_exact_native_delay_tick')
    return result


def desired_ticks(span, seed):
    if seed is None:
        return [0]*4, None
    actual_seed = 0x41584D3400000000 + span*16 + seed
    rng = SplitMix64(actual_seed)
    ticks = sorted((rng.below(span*FREQUENCY//1000+1) for _ in range(3)), reverse=True)
    return [*ticks, 0], {'seed_index': seed, 'seed_decimal': str(actual_seed),
        'algorithm': 'splitmix64-unbiased-three-ticks-descending-v1', 'rng_draws': rng.draws}


def map_initials(rows, capacity, desired):
    eligible = [row for row in rows if row['capacity_f'] == capacity and row['delay_map_eligible']]
    if not eligible or not any(row['length'] == 1 for row in eligible):
        raise ValueError('missing_measured_minimum_path')
    result = []
    for i, ticks in enumerate(desired):
        requested = ticks/FREQUENCY
        row = min(eligible, key=lambda r: (abs(r['measured_extra_peak_delay_s']-requested), r['length']))
        extra = row['measured_extra_peak_delay_s']
        parameter_ticks = 40 + int((Decimal(str(extra))*FREQUENCY).to_integral_value(rounding=ROUND_HALF_UP))
        result.append({'input_index': i, 'desired_extra_delay_ticks': ticks,
            'desired_extra_delay_s': requested, 'measured_m1_point_id': row['id'],
            'passive_attachment': row['length'], 'measured_m1_extra_delay_s': extra,
            'passive_mapping_error_s': extra-requested,
            'axone_delay1_ticks': parameter_ticks, 'axone_delay1_s': delay_seconds(parameter_ticks),
            'axone_nominal_extra_delay_s': (parameter_ticks-40)/FREQUENCY,
            'axone_nominal_mapping_error_s': (parameter_ticks-40)/FREQUENCY-requested,
            'axone_nominal_minus_measured_m1_s': (parameter_ticks-40)/FREQUENCY-extra})
    return result


def corpus(root, output, span):
    old, old_record = source(root, f'{BASE}/P6/common-inputs-v1/span{span}_f20000.json')
    groups = ('historical_matrix', 'calibration_foils', 'independent_test_foils')
    excluded = {tuple(row['expected_source_ticks']) for group in groups for row in old[group]}
    records = [old_record]
    if span == 25:
        p5, record = source(root, BASE+'/P5/local-m4-v1/corpus.json')
        records.append(record)
        for group in ('calibration_foils', 'independent_test_foils'):
            excluded.update(tuple(row['expected_source_ticks']) for row in p5[group])
    excluded_count = len(excluded)
    target = old['target']
    first = target['historical_isi_decimal_s'][0]
    cal_seed, test_seed = 0x41584D3600000000+span, 0x41584D3610000000+span
    cal, cal_trace = sample_group(span, 'calibration_foil', 16, cal_seed, first,
                                 target['expected_source_ticks'], excluded, 40)
    test, test_trace = sample_group(span, 'test_foil', 256, test_seed, first,
                                   target['expected_source_ticks'], excluded, 40)
    for row in cal+test:
        row['id'] = 'mainv1_'+row['id']
    value = {'kind': 'axone_main_input_corpus', 'schema_version': 1,
        'corpus_id': f'P4-P6-main-span{span}-v1', 'nominal_span_ms': span,
        'M': 4, 'frequency_hz': FREQUENCY, 'target': target,
        'historical_matrix': old['historical_matrix'], 'calibration_foils': cal,
        'independent_test_foils': test, 'excluded_prior_corpus_records': records,
        'excluded_unique_tick_vectors': excluded_count,
        'sampler': {'algorithm': 'splitmix64-unbiased-pair-rejection-v1',
            'minimum_interval_ticks': 40, 'calibration': cal_trace, 'test': test_trace,
            'maximum_attempts_per_group': 1000000},
        'fixed_across_methods_capacities_normalizations_seeds_and_budgets': True,
        'used_for_training_or_response_selection': False,
        'source_tick_projection_is_measurement': False, 'models_executed': False}
    return write(output, f'{CORPUS}/span{span}_f20000.json', value), records


def generate(root, output):
    if socket.gethostname().upper() != 'AQUA3060':
        raise RuntimeError('input_generation_is_server15_only')
    if output.exists():
        raise FileExistsError('new_output_namespace_required')
    output.mkdir(parents=True)
    measured, map_record = source(root, MAP)
    if measured['eligible_points'] != 18 or len(measured['rows']) != 20:
        raise ValueError('unexpected_accepted_measured_map')
    corpus_records, dependencies, cases = [], {MAP: map_record}, []
    for span in SPANS:
        corpus_record, source_records = corpus(root, output, span)
        corpus_records.append(corpus_record)
        dependencies.update((r['workspace_path'], r) for r in source_records)
        for capacity_id, capacity in CAPACITIES:
            for normalization in NORMALIZATIONS:
                for seed in (None, *range(10)):
                    desired, sampler = desired_ticks(span, seed)
                    initial = map_initials(measured['rows'], capacity, desired)
                    attachments = [row['passive_attachment'] for row in initial]
                    for budget in ((128, 512, 2048) if seed is None else (2048,)):
                        for method in METHODS:
                            state = 'canonical' if seed is None else f'hetero_s{seed:02d}'
                            case_id = f'{method}_span{span}_{capacity_id}_{normalization}_{state}_b{budget}'
                            physical_banks = len(set(attachments)) if method == 'branch' else 4
                            value = {'kind': 'axone_main_matrix_input_condition', 'schema_version': 1,
                                'id': case_id, 'status': 'declared_input_layer_only',
                                'runtime_execution_allowed': False, 'method': method,
                                'owner_class': {'classic': 'NNeuronTimeLearner', 'branch': 'NNeuronTimeLearnerBranch',
                                                'axone': 'NNeuronAxoneTimeLearner'}[method],
                                'nominal_span_ms': span, 'frequency_hz': FREQUENCY, 'M': 4,
                                'receiver_capacity_f': capacity, 'normalization': normalization,
                                'corpus_record': corpus_record, 'measured_map_record': map_record,
                                'source': {'dataset_class': 'NDatasetMatrix', 'generator_class': 'NPulseGeneratorTransit',
                                    'amplitude': 1., 'pulse_width_s': .001, 'frequency_deviation': 0.,
                                    'one_generator_full_packet_to_every_physical_path': True},
                                'initial_state': {'kind': state, 'seed_index': seed, 'sampler': sampler,
                                    'desired_extra_delay_ticks': desired, 'measured_mapping': initial,
                                    'passive_attachments': attachments if method != 'axone' else [1]*4,
                                    'physical_receiving_banks': physical_banks,
                                    'branch_logical_input_aliases': method == 'branch' and physical_banks < 4,
                                    'synapses_per_physical_bank': 1, 'resistance_ohm': 86e6,
                                    'initial_lt_threshold': 1.},
                                'axon_recipe': None if method != 'axone' else {
                                    'tree_class': 'NAxoneTreeChain', 'stem_class': 'NAxoneChain', 'stem_nodes': 1,
                                    'private_class': 'NAxoneChainAndDelay', 'private_nodes': 3, 'private_paths': 4,
                                    'edited_delay_component': 'Delay1', 'fixed_other_internode_delay_s': .002,
                                    'delay1_ticks': [r['axone_delay1_ticks'] for r in initial],
                                    'delay1_seconds': [r['axone_delay1_s'] for r in initial],
                                    'node_capacity_f': 25e-12, 'node_threshold': .02,
                                    'node_threshold_off': 0., 'node_integration': True,
                                    'node_stabilizer': True, 'node_time_constant_s': .00144},
                                'training': {'maximum_actual_presentations': budget,
                                    'all_characterization_reference_omit_recovery_and_final_windows_count': True,
                                    'only_target_presented': True, 'post_tune': False, 'inhibition': False, 'c_trim': False,
                                    'amplitude_absolute_tolerance': 1e-5, 'amplitude_relative_tolerance': 0.,
                                    'synchronization_tolerance_s': .001223388540446074 if capacity == 1e-9 else .0001},
                                'evaluation': {'maximum_calibration_presentations': 51,
                                    'calibration_foils': 16, 'test_target_windows': 1, 'test_foil_windows': 256,
                                    'historical_windows': 8, 'fresh_cold_target_replay_windows': 1,
                                    'threshold_frozen_before_test': True, 'diagnostic_evaluation_after_failed_training': True},
                                'unbound_execution_requirements': [
                                    'accepted_native_adapters_and_scope', 'fresh_measured_reference_windows',
                                    'candidate_structural_and_amplitude_bounds', 'model_window_and_reset_policy',
                                    'controller_versions_and_all_actual_probe_counters',
                                    'per_condition_wall_memory_primary_budget_and_batch_storage_reservation'],
                                'models_executed': False, 'scientific_result': None}
                            value['input_fingerprint_sha256'] = canonical_digest(value)
                            cases.append(write(output, f'{INPUTS}/{case_id}.json', value))
    if len(cases) != 780:
        raise ValueError('main_matrix_cardinality')
    manifest = {'kind': 'axone_main_matrix_input_manifest', 'schema_version': 1,
        'protocol_id': 'P3-P4-P6-main-matrix-inputs-v1', 'status': 'declared_input_layer_only',
        'runtime_execution_allowed': False, 'models_executed': False,
        'producer_canonical_lf_sha256': digest(lf(Path(__file__))),
        'cases': cases, 'corpora': corpus_records, 'source_dependencies': list(dependencies.values()),
        'condition_count': 780, 'canonical_conditions': 180, 'heterogeneous_conditions': 600,
        'upper_bound_actual_training_presentations': 1390080,
        'maximum_evaluation_windows_per_complete_condition': 317,
        'M1_mapping_is_not_M4_propagation_evidence': True,
        'branch_is_a_separate_topology_not_a_pure_carrier_pair': True}
    write(output, INPUTS+'/manifest.json', manifest)
    return manifest


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source-root', required=True, type=Path)
    parser.add_argument('--output-root', required=True, type=Path)
    args = parser.parse_args()
    result = generate(args.source_root.resolve(), args.output_root.resolve())
    print(json.dumps({k: result[k] for k in ('condition_count', 'canonical_conditions',
        'heterogeneous_conditions', 'upper_bound_actual_training_presentations', 'runtime_execution_allowed')}))


if __name__ == '__main__':
    main()

"""Bind historical P8 targets to published P5 training parameters, without models.

These are input bindings, not scientific case admission or training attestations.
The caller supplies exact, externally verified Git bytes for all three inputs.
"""
import copy
import json
import math
import struct

import p8_common_input_panels as panels

BASE = 'Configs/SpikeSamples/StructTrain/AxoneTimeLearner/'
PROTOTYPES = BASE + 'P5/all-spans-local-m4-source-v1/'
OUTPUT = BASE + 'P8/training-input-bindings-v1/'
METHODS = ('managed', 'teacher_plastic', 'teacher_frozen', 'activity_plastic', 'activity_frozen')
INITIALS = ('uniform', 'hetero')
KINDS = {'managed': ('managed', True), 'teacher_plastic': ('physical_teacher', True),
         'teacher_frozen': ('physical_teacher', False), 'activity_plastic': ('receiver_activity', True),
         'activity_frozen': ('receiver_activity', False)}
PROFILE_KEYS = ('initial_delay_ticks', 'maximum_presentations', 'learning_presentations',
                'maximum_delay_ticks', 'receiver_reference', 'axon', 'source', 'feedback_delay_s',
                'rule', 'tolerances', 'receiving_bank_domain', 'normalization_changes_allowed')


def need(condition, reason):
    if not condition:
        raise ValueError('p8_training_inputs_' + reason)


def read(raw):
    need(type(raw) is bytes and 0 < len(raw) <= 1024**2, 'bounded_bytes')

    def pairs(items):
        result = {}
        for key, value in items:
            need(key not in result, 'duplicate_key')
            result[key] = value
        return result

    def invalid(value):
        raise ValueError('p8_training_inputs_nonfinite_' + value)

    return json.loads(raw, object_pairs_hook=pairs, parse_constant=invalid)


def bits(values):
    need(type(values) is list and all(type(v) in (int, float) and math.isfinite(v) for v in values),
         'finite_number_vector')
    return [struct.pack('>d', v).hex() for v in values]


def prototype_path(span, initial, method):
    need(type(span) is int and span in panels.SPANS and initial in INITIALS and method in METHODS,
         'prototype_factors')
    return PROTOTYPES + f'span{span}_{initial}_{method}.json'


def build(panel_raw, corpus_raw, prototype_raw, *, initial, method):
    panel, prototype = read(panel_raw), read(prototype_raw)
    panels.validate(panel, corpus_raw, corpus_bin_commit=panel['corpus']['bin_commit'])
    corpus = panels.load_corpus(corpus_raw, panel['span_ms'])
    path = prototype_path(panel['span_ms'], initial, method)
    need(prototype.get('kind') == 'axone_all_spans_local_m4_source_configuration' and
         prototype.get('schema_version') == 1 and prototype.get('runtime_execution_allowed') is False and
         prototype.get('id') == path.rsplit('/', 1)[1][:-5] and
         prototype.get('protocol_id') == 'P5-all-spans-local-m4-source-v1', 'published_prototype_scope')
    need(prototype.get('span_ms') == panel['span_ms'] and prototype.get('M') == 4 and
         prototype.get('frequency_hz') == 20000 and prototype.get('end_tick') == 30000 and
         (prototype.get('method'), prototype.get('plasticity_enabled')) == KINDS[method] and
         prototype.get('role') == 'rule_comparison', 'prototype_method_and_clock')
    need(bits(prototype['source_isi_s']) == bits(corpus['historical_matrix'][0]['isi_s']) and
         prototype['expected_source_ticks'] == corpus['historical_matrix'][0]['expected_source_ticks'] and
         prototype['evaluation_corpus_sha256'] == panels.raw_record(corpus_raw)['sha256'],
         'original_prototype_target_and_corpus')
    need(prototype['maximum_presentations'] == 128 and
         prototype['learning_presentations'] == (0 if method == 'managed' else 120) and
         len(prototype['initial_delay_ticks']) == 4 and
         prototype['maximum_delay_ticks'] == 12000 and
         prototype['normalization_changes_allowed'] is False, 'original_budgets_and_bank_policy')
    offset = prototype['teacher_offset_after_last_input_s']
    need(type(offset) in (float, int) and math.isfinite(offset) and 0 < offset < .1 and
         type(prototype['teacher_first_isi_s']) in (float, int) and
         math.isfinite(prototype['teacher_first_isi_s']), 'original_teacher_timing')
    profile = {key: copy.deepcopy(prototype[key]) for key in PROFILE_KEYS}
    targets = []
    for receiver in panel['receivers']:
        row = corpus['historical_matrix'][receiver['target_historical_index']]
        # Preserve the exact old teacher value for matrix_0. Other targets use
        # the same declared offset, binary64 left-to-right accumulation, and no
        # Cal/Test-dependent timing selection. Actual onsets require recording.
        teacher = (prototype['teacher_first_isi_s'] if receiver['target_historical_index'] == 0
                   else sum(row['isi_s']) + offset)
        need(math.isfinite(teacher) and 0 < teacher < 1.5, 'teacher_inside_complete_window')
        targets.append(dict(receiver_id=receiver['id'], target_historical_index=receiver['target_historical_index'],
            target_sample_id=row['id'], original_row=copy.deepcopy(row), isi_binary64_be=bits(row['isi_s']),
            teacher_first_isi_s=teacher, teacher_first_isi_binary64_be=bits([teacher])[0],
            teacher_enabled=method.startswith('teacher_'), local_feedback_enabled=method != 'managed',
            plasticity_enabled=prototype['plasticity_enabled'], maximum_presentations=128,
            learning_presentations=prototype['learning_presentations']))
    identifier = panel['id'].replace('p8_inputs_', 'p8_training_inputs_') + '_' + initial + '_' + method
    return dict(kind='axone_p8_training_input_binding', schema_version=1, id=identifier,
        runtime_execution_allowed=False, scientific_case_complete=False, models_executed=False,
        scientific_training_performed=False, full_P8_accepted=False,
        panel=dict(workspace_path=panels.PANEL_BASE + panel['id'] + '.json', record=panels.raw_record(panel_raw)),
        corpus=copy.deepcopy(panel['corpus']),
        prototype=dict(workspace_path=path, record=panels.raw_record(prototype_raw)),
        span_ms=panel['span_ms'], frequency_hz=20000, M=4, end_tick=30000,
        initial=initial, method=method, role=prototype['role'], receiver_count=panel['receiver_count'],
        target_policy=panel['target_policy'], target_offset=panel['target_offset'],
        unique_target_classes=panel['unique_target_classes'], receiver_targets=targets,
        physical_and_algorithm_parameters=profile,
        teacher_timing=dict(offset_after_last_input_s=offset, prototype_matrix_0_value_preserved=True,
            other_targets_rule='binary64_left_to_right_sum_of_original_ISI_plus_original_span_offset',
            actual_source_and_teacher_onsets_must_be_recorded=True, timing_selected_using_Test=False),
        scheduling=dict(supported_coordinators=['complete_sessions', 'safe_step_round_robin'],
            round_robin_step='managed_anchor_input_pair_or_local_epoch_including_ensuing_whole_final_pass',
            one_physical_window_open_at_once=True, sessions_restarted_at_switch=False,
            budgets_are_per_receiver=True, extra_measurements_charged_to_same_budget=True,
            local_trace_policy='original_algorithm_reset_before_new_presentation',
            final_fresh_joint_readout_required=True, scheduling_is_external_experimental_control=True),
        training_input_policy=dict(one_ordinary_generator_full_packet_to_every_path=True,
            pulse_ordinal_routing=False, only_selected_receiver_private_delays_may_change=True,
            shared_plasticity_requires_separate_coordinated_phase=True,
            Cal_or_Test_rows_available_to_training=False, targets_are_not_independent_training_replicates=True),
        outstanding_admission=['exact_physical_topology_and_all_bindings', 'actual_executor_and_window_writer',
            'scalar_byte_file_count_reservation', 'full_scientific_scenario_matrix',
            'real_model_export_joint_Cal_and_frozen_Test', 'independent_scientific_reader'])


def validate(value, panel_raw, corpus_raw, prototype_raw):
    need(value == build(panel_raw, corpus_raw, prototype_raw, initial=value['initial'], method=value['method']),
         'binding_changed')
    return True


def configuration_set(loader):
    """All400 panels x10 P5 method/initial profiles, not4000 experiments."""
    for span in panels.SPANS:
        corpus = loader(panels.corpus_path(span))
        prototypes = {(initial, method): loader(prototype_path(span, initial, method))
                      for initial in INITIALS for method in METHODS}
        for count in panels.RECIPIENTS:
            for policy in panels.POLICIES:
                for offset in range(8):
                    panel_raw = loader(panels.PANEL_BASE + panels.identifier(span, count, policy, offset) + '.json')
                    for (initial, method), prototype in prototypes.items():
                        value = build(panel_raw, corpus, prototype, initial=initial, method=method)
                        yield OUTPUT + value['id'] + '.json', value

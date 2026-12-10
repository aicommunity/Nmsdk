"""Author private P8 TrainCal cases without giving Test rows to the trainer.

A source case is never a runtime authority. The native actor must separately
bind code/runtime, original inputs, first-execution claim and real resources.
"""
import copy
import hashlib
import json
import re

import p8_common_input_panels as panels
import p8_independent_evaluation as evaluation
import p8_joint_calibration as calibration
import p8_training_input_bindings as training

BASE = training.BASE + 'P8/private-scientific-source-v1/'
SCHEDULES = ('complete_sessions', 'safe_step_round_robin')
# New target7 at every duration avoids retraining the old P5 matrix_0 case.
# The two-recipient pair differs only in the declared coordinator schedule.
# This first, prespecified cohort measures the real pipeline; it is not the
# full P8 scenario matrix and cannot close the goal by itself.
FIRST_COHORT = tuple((span, 1, panels.POLICIES[0], 7, 'uniform', 'managed', SCHEDULES[0])
                     for span in panels.SPANS) + (
    (25, 2, panels.POLICIES[1], 0, 'uniform', 'managed', SCHEDULES[0]),
    (25, 2, panels.POLICIES[1], 0, 'uniform', 'managed', SCHEDULES[1]))


def need(condition, reason):
    if not condition:
        raise ValueError('p8_private_science_' + reason)


def identifier(span, count, policy, offset, initial, method, schedule):
    panels.identifier(span, count, policy, offset)
    training.prototype_path(span, initial, method)
    need(schedule in SCHEDULES, 'schedule')
    tag = 'same' if policy == panels.POLICIES[0] else 'cyclic'
    order = 'seq' if schedule == SCHEDULES[0] else 'roundrobin'
    return f'p8s_span{span}_r{count:02d}_{tag}_o{offset}_{initial}_{method}_{order}'


def input_paths(span, count, policy, offset, initial, method):
    panel_id = panels.identifier(span, count, policy, offset)
    binding_id = panel_id.replace('p8_inputs_', 'p8_training_inputs_') + '_' + initial + '_' + method
    return dict(training_binding=training.OUTPUT + binding_id + '.json',
        panel=panels.PANEL_BASE + panel_id + '.json', corpus=panels.corpus_path(span),
        prototype=training.prototype_path(span, initial, method),
        calibration=calibration.BASE + panel_id.replace('p8_inputs_', 'p8_cal_') + '.json',
        evaluation=evaluation.BASE + panel_id.replace('p8_inputs_', 'p8_eval_') + '.json')


def build(inputs, *, schedule, input_bin_commit):
    need(type(input_bin_commit) is str and re.fullmatch('[0-9a-f]{40}', input_bin_commit), 'input_Git_commit')
    need(type(inputs) is dict and set(inputs) == {'training_binding', 'panel', 'corpus', 'prototype', 'calibration', 'evaluation'}, 'six_exact_inputs')
    binding = training.read(inputs['training_binding'])
    training.validate(binding, inputs['panel'], inputs['corpus'], inputs['prototype'])
    cal = training.read(inputs['calibration'])
    calibration.validate(cal, inputs['panel'], inputs['corpus'])
    evaluated = training.read(inputs['evaluation'])
    evaluation.validate(evaluated, inputs['panel'], inputs['corpus'])
    need(cal['receiver_count'] == evaluated['receiver_count'] == binding['receiver_count'], 'same_actual_roster')
    for own, c, e in zip(binding['receiver_targets'], cal['recipients'], evaluated['recipients']):
        need(own['receiver_id'] == c['receiver_id'] == e['receiver_id'] and
             own['target_sample_id'] == c['target_sample_id'] == e['target_sample_id'], 'same_receiver_target_in_Train_Cal_Test')
    factors = (binding['span_ms'], binding['receiver_count'], binding['target_policy'], binding['target_offset'], binding['initial'], binding['method'])
    paths = input_paths(*factors)
    id = identifier(*factors, schedule)
    records = {key: dict(workspace_path=paths[key], **panels.raw_record(raw)) for key, raw in inputs.items()}
    parameters = binding['physical_and_algorithm_parameters']
    physical_parameters = copy.deepcopy(parameters)
    # Archive identity carries the actual full physical image. File paths and
    # review/publication names cannot create a fresh first-execution key.
    physical_parameters['receiver_reference'] = {'archive_sha256': parameters['receiver_reference']['archive_sha256']}
    target_rows = [dict(isi_binary64_be=r['isi_binary64_be'], source_ticks=r['original_row']['expected_source_ticks'],
        teacher_first_isi_binary64_be=r['teacher_first_isi_binary64_be'] if r['teacher_enabled'] else None)
        for r in binding['receiver_targets']]
    cal_rows = [dict(isi_binary64_be=training.bits(r['isi_s']), source_ticks=r['source_ticks'],
        target_labels=[r['sample_id'] == receiver['target_sample_id'] for receiver in cal['recipients']]) for r in cal['trials']]
    identity = dict(topology='common_stem_private_leaves', algorithm='P8_private_M4_scientific_v1', schedule=schedule,
        method=binding['method'], physical_parameters=physical_parameters, targets=target_rows, Cal=cal_rows,
        Cal_policy=dict(proposal=cal['proposal_algorithm'], response=cal['response_algorithm'],
            maximum_global_presentations=cal['maximum_global_presentations'],
            recipient_bounds_and_response=[{k: r[k] for k in ('minimum_threshold', 'maximum_threshold', 'response')} for r in cal['recipients']]),
        frequency_hz=20000, end_tick=30000)
    count = binding['receiver_count'];unique = binding['unique_target_classes']
    return dict(kind='axone_p8_private_train_cal_source', schema_version=1, id=id,
        runtime_execution_allowed=False, actual_native_execution_performed=False,
        full_scientific_scenario_matrix=False, scientific_P8_complete=False,
        input_bin_commit=input_bin_commit, input_records=records, factors=dict(zip(
            ('span_ms', 'receiver_count', 'target_policy', 'target_offset', 'initial', 'method'), factors)),
        topology='common_stem_private_leaves', schedule=schedule,
        training_binding=copy.deepcopy(binding), calibration_declaration=copy.deepcopy(cal),
        source_evaluation_record=panels.raw_record(inputs['evaluation']), independent_Test_available_to_training=False,
        maximum_train_windows=128*count, fresh_joint_windows=count,
        maximum_Cal_windows=3*(unique+16), maximum_total_root_samples=(129*count+3*(unique+16))*30001,
        later_evaluation_windows=264+2*unique, later_primary_Test_windows_per_receiver=257,
        later_fresh_imports=1+unique, evaluation_requires_separate_admitted_process=True,
        planned_physical_execution_sha256=hashlib.sha256(panels.canonical(identity)).hexdigest(),
        first_execution_key_excludes_branch_paths_and_repackaging=True,
        actual_runtime_authority=None, actual_resource_ticket=None, actual_parent_archive=None,
        diagnostic_training_and_calibration_outcomes_retained=True,
        outstanding=['qualified_runtime_and_actual_M4_constructor', 'whole_scientific_scenario_manifest',
            'first_execution_claim_and_aggregate_resources', 'source_to_runtime_authority_binding',
            'actual_TrainCal_parent_freeze_and_export', 'independent_reader_and_separate_Test'])


def from_loader(loader, factors, *, input_bin_commit):
    span, count, policy, offset, initial, method, schedule = factors
    names = input_paths(span, count, policy, offset, initial, method)
    return build({key: loader(name) for key, name in names.items()}, schedule=schedule, input_bin_commit=input_bin_commit)


def validate(value, loader):
    f = value['factors']
    factors = tuple(f[k] for k in ('span_ms', 'receiver_count', 'target_policy', 'target_offset', 'initial', 'method')) + (value['schedule'],)
    need(value == from_loader(loader, factors, input_bin_commit=value['input_bin_commit']), 'source_case_changed')
    return True


def first_cohort(loader, *, input_bin_commit):
    values = {}
    keys = set()
    for factors in FIRST_COHORT:
        value = from_loader(loader, factors, input_bin_commit=input_bin_commit)
        need(value['id'] not in values and value['planned_physical_execution_sha256'] not in keys, 'duplicate_first_execution')
        values[value['id']] = value
        keys.add(value['planned_physical_execution_sha256'])
    need(len(values) == 7, 'complete_first_seven_not_full_P8')
    return values

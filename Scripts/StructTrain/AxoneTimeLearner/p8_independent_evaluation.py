"""Exact post-Cal P8 evaluation declarations, never a runtime admission.

One common source window observes every receiver. Other receivers' positive
windows stay outside the primary own-target-plus-256-foils Test projection.
Train/Cal data, historical readout and cold-import replay have separate roles.
"""
import copy
import json

import p8_common_input_panels as panels

BASE = 'Configs/SpikeSamples/StructTrain/AxoneTimeLearner/P8/independent-evaluation-source-v1/'
KIND = 'axone_p8_independent_evaluation_source'
PHASES = ('IndependentTest', 'HistoricalReadout', 'ColdTargetReplay')


def canonical(value):
    return (json.dumps(value, sort_keys=True, separators=(',', ':'), allow_nan=False)+'\n').encode()


def build(panel_raw, corpus_raw):
    panels.need(type(panel_raw) is bytes and 0 < len(panel_raw) <= 1024**2, 'test_panel_bytes')
    panel = json.loads(panel_raw)
    panels.validate(panel, corpus_raw, corpus_bin_commit=panel['corpus']['bin_commit'])
    corpus = panels.load_corpus(corpus_raw, panel['span_ms'])
    targets = panel['phases']['independent_test']['target_historical_indices']
    target_rows = [corpus['historical_matrix'][i] for i in targets]
    inputs = (target_rows+corpus['independent_test_foils'], corpus['historical_matrix'], target_rows)
    target_ticks = {r['id']: corpus['historical_matrix'][r['target_historical_index']]['expected_source_ticks']
                    for r in panel['receivers']}
    phases = []
    for purpose, rows in zip(PHASES, inputs):
        phases.append(dict(purpose=purpose, independent_test=purpose == 'IndependentTest',
            cold_import_before_phase=purpose == 'ColdTargetReplay',
            cold_import_before_every_window=purpose == 'ColdTargetReplay',
            reset_all_physics_before_every_window=True,
            trials=[dict(sample_id=row['id'], original_row=copy.deepcopy(row),
                isi_s=copy.deepcopy(row['isi_s']), source_ticks=copy.deepcopy(row['expected_source_ticks']),
                end_tick=30000, receiver_labels={r['id']: 'target' if row['expected_source_ticks'] == target_ticks[r['id']] else 'foil'
                                              for r in panel['receivers']}) for row in rows]))
    u = panel['unique_target_classes']
    slots = {row['id']: i for i, row in enumerate(inputs[0])}
    recipients = [dict(receiver_id=r['id'], target_sample_id=r['target_id'],
        primary_test_trial_indices=[slots[r['target_id']]]+list(range(u, u+256)),
        primary_test_windows=257, primary_target_windows=1, primary_foil_windows=256,
        historical_windows=8, cold_target_trial_index=targets.index(r['target_historical_index']),
        response=dict(anchor='last_stimulus', begin_offset_s=0., end_offset_s=None,
                      reject_target_outside_window=True)) for r in panel['receivers']]
    windows = u+256+8+u
    return dict(kind=KIND, schema_version=1,
        id=panel['id'].replace('p8_inputs_', 'p8_eval_'), runtime_execution_allowed=False,
        full_scientific_case=False, evaluation_executed=False, full_P8_accepted=False,
        input_panel=dict(path=panels.PANEL_BASE+panel['id']+'.json', record=panels.raw_record(panel_raw)),
        corpus=copy.deepcopy(panel['corpus']), source=copy.deepcopy(panel['source']),
        frequency_hz=20000, M=4, end_tick=30000, receiver_count=panel['receiver_count'],
        unique_target_classes=u, phases=phases, recipients=recipients,
        global_evaluation_windows=windows, maximum_root_samples=windows*30001,
        maximum_receiver_sample_vectors=windows*30001*panel['receiver_count'],
        freeze=dict(before_first_Test=True, physical_export_and_manifest_required=True,
            source_corpus_and_complete_receiver_roster_bound=True,
            tree_and_receiver_images_and_thresholds_bound=True,
            calibration_outcome_per_receiver_preserved=True,
            diagnostic_outcome_is_not_confirmed_calibration=True,
            no_train_no_threshold_selection_no_topology_or_delay_or_weight_edits=True,
            before_and_after_every_window_identity_check=True,
            cold_import_same_physical_export_and_thresholds=True,
            dynamic_state_is_reset_not_claimed_to_be_a_checkpoint=True),
        acquisition=dict(one_complete_common_source_window_for_all_receivers=True,
            one_actual_root_calculation_per_tick=True, queue_then_whole_root_reset=True,
            absolute_clock_rewind_allowed=False, full_joint_window_persisted_before_advance=True,
            independent_requests_declared_before_Queue=True,
            observation_sha256_and_full_source_waveform_check_required=True,
            physical_terminal_dense_trace_sink_required=True,
            retained_complete_matrices_at_once=1, retained_joint_windows_at_once=1,
            scalar_and_byte_and_file_count_admission_still_required=True),
        interpretation=dict(primary_Test_excludes_other_receivers_positive_windows=True,
            historical_readout_is_separate_and_not_independent_if_used_in_training=True,
            cold_replay_is_reproducibility_not_an_independent_training_replica=True,
            Test_never_used_for_model_or_threshold_or_schedule_selection=True,
            labels_for_external_evaluation_only=True, potentials_in_arbitrary_model_units=True,
            complete_window_required_before_absence_is_a_negative_response=True,
            source_declaration_is_not_execution_or_scientific_acceptance=True),
        response_algorithm='post-anchor-target-whole-window-foil-v1')


def validate(value, panel_raw, corpus_raw):
    panels.need(value == build(panel_raw, corpus_raw), 'independent_evaluation_declaration_changed')
    return True


def configuration_set(loader):
    index = json.loads(loader(panels.PANEL_BASE+'index.json'))
    panels.need(index.get('kind') == 'axone_p8_common_input_panel_index' and
        index.get('runtime_execution_allowed') is False and index.get('panel_count') == 400 and
        type(index.get('panels')) is list and len(index['panels']) == 400, 'test_complete_panel_index')
    expected = {panels.PANEL_BASE+panels.identifier(s, n, p, o)+'.json'
        for s in panels.SPANS for n in panels.RECIPIENTS for p in panels.POLICIES for o in range(8)}
    records = {row['workspace_path']: row for row in index['panels']}
    panels.need(len(records) == 400 and set(records) == expected, 'test_exact_panel_cartesian_set')
    corpora = {s: loader(panels.corpus_path(s)) for s in panels.SPANS}
    values = {}
    for path in sorted(expected):
        raw = loader(path)
        panels.need(panels.raw_record(raw) == {k: records[path][k] for k in ('bytes', 'sha256')}, 'test_panel_raw_record')
        panel = json.loads(raw)
        value = build(raw, corpora[panel['span_ms']])
        encoded = canonical(value)
        panels.need(len(encoded) <= 1024**2, 'test_config_exceeds_1MiB')
        values[BASE+value['id']+'.json'] = encoded
    return values

"""Compose Native23 Cal evidence readers against the frozen engineering design.

The eight Cal cases have different evidence scopes. Guard-only cases never
count as calibration, and the mutation case has no finished Cal summary.
Caller must bind files to the sealed archive, runtime, closed process and JUnit.
"""
import copy
import re
import struct

from Scripts.StructTrain.AxoneTimeLearner.joint_calibration_observation import audit_shared_window, need, number
from Scripts.StructTrain.AxoneTimeLearner.native_threshold_proposal_reading import audit_series_characterization
from Scripts.StructTrain.TimeLearner.model_identity import canonical_model_sha256 as digest

SCALES = {
    'OneRecipientUsesTheSamePrimaryCalProjection': 1,
    'TwoRecipientsShareOneActualWindow': 2,
    'FourRecipientsPreserveEveryPrimaryProjection': 4,
    'EightRecipientsKeepSeparateThresholdDecisions': 8,
    'SixteenRecipientsRetainOnePrimaryMatrixAtATime': 16,
}
EMPTY_GUARDS = frozenset(('MissingWholeRootResetFailsBeforeCalculation',
                         'OmittingAPhysicalRecipientFailsBeforeMutation'))
MUTATION = 'StoredObservationMutationCannotSelectAThreshold'


def native_design(count, *, soma_channels=4):
    need(type(count) is int and count in (1, 2, 4, 8, 16), 'native_cal_roster')
    need(type(soma_channels) is int and soma_channels in (2, 4), 'native_cal_soma_profile')
    return dict(run_id='joint_calibration_engineering', frequency_hz=2000, end_tick=600,
                soma_channels=soma_channels, maximum_global_presentations=6,
                response_anchor='last_stimulus', response_begin_offset=0., response_end_offset=None,
                reject_target_outside_window=True, foil_sample_ids=['cal_foil'],
                trials=[dict(sample_id='target0', pattern_isi=[.01, .08], source_ticks=[20, 180]),
                        dict(sample_id='cal_foil', pattern_isi=[.01, .1], source_ticks=[20, 220])],
                recipients=[dict(receiver_id='r'+str(i+1), target_sample_id='target0',
                                 minimum_threshold=1e-9, maximum_threshold=1.) for i in range(count)])


def identity(value):
    need(type(value) is dict and value['valid'] is True and value['diagnostics'] == [] and
         value['sha256'] == digest(value['model']), 'native_cal_edit_identity')
    nodes = value['model']['nodes']
    need(type(nodes) is list and nodes and len({n['path'] for n in nodes}) == len(nodes),
         'native_cal_edit_nodes')
    zones = [node for node in nodes if node['path'] == '$.LTZone']
    need(len(zones) == 1, 'native_cal_actual_threshold_node')
    parameter = zones[0]['parameters']['Threshold']
    need(parameter['binding'] is False and parameter['data']['type'] == 'binary64' and
         type(parameter['data']['value']) is str and re.fullmatch('[0-9a-f]{16}', parameter['data']['value']),
         'native_cal_typed_threshold')
    scalar = struct.unpack('>d', bytes.fromhex(parameter['data']['value']))[0]
    need(number(scalar) > 0, 'native_cal_positive_threshold')
    return zones[0], parameter, scalar


def audit_soma_count(snapshot, channels):
    """Bind the requested full soma count to typed, hashed physical images."""
    identity(snapshot)
    nodes = snapshot['model']['nodes']
    root, = [node for node in nodes if node['path'] == '$']
    parameter = root['parameters']['NumSomaMembraneParts']
    need(parameter['binding'] is False and parameter['data'] ==
         dict(type='signed_integer', value=str(channels)), 'native_cal_typed_soma_count')
    somas = {node['path'] for node in nodes if re.fullmatch(r'\$\.Soma[1-9][0-9]*', node['path'])}
    need(somas == {'$.Soma'+str(i+1) for i in range(channels)}, 'native_cal_physical_soma_nodes')


def audit_threshold_edits(summary, observations, *, soma_channels=None, composite_revision=False):
    """Verify actual physical before/after model images, including NoGap peers."""
    need(type(composite_revision) is bool, 'native_cal_revision_scope')
    edits = summary['threshold_edits']
    recipients = summary['recipients']
    need(type(edits) is list and type(observations) is list and observations, 'native_cal_edit_roster')
    active = [r for r in recipients if r['state'] not in ('NoMeasuredGap', 'BudgetExhausted')]
    need([edit['receiver_id'] for edit in edits] == [r['receiver_id'] for r in active],
         'native_cal_edit_recipient_order')
    for recipient in recipients:
        rid = recipient['receiver_id']
        models = [window['receivers'][rid]['model_sha256'] for window in observations]
        need(all(type(v) is str and re.fullmatch('[0-9a-f]{64}', v) for v in models), 'native_cal_frame_models')
        if recipient['state'] in ('NoMeasuredGap', 'BudgetExhausted'):
            need(all(v == models[0] for v in models), 'native_cal_inactive_physics_changed')
            continue
        edit = next(e for e in edits if e['receiver_id'] == rid)
        need(edit['only_parameter'] == 'LTZone.Threshold' and
             edit['initial_threshold'] == recipient['initial_threshold'] and
             edit['proposed_threshold'] == recipient['current_threshold'] == recipient['proposal']['threshold'],
             'native_cal_edit_scalar_binding')
        before, after = edit['before'], edit['after']
        _, before_parameter, first = identity(before)
        _, after_parameter, final = identity(after)
        if soma_channels is not None:
            audit_soma_count(before, soma_channels)
            audit_soma_count(after, soma_channels)
        need(first == edit['initial_threshold'] and final == edit['proposed_threshold'],
             'native_cal_actual_threshold_value')
        restored_parameter = copy.deepcopy(after_parameter)
        restored_parameter['data']['value'] = before_parameter['data']['value']
        need(restored_parameter == before_parameter, 'native_cal_threshold_metadata_changed')
        restored = copy.deepcopy(after['model'])
        node, = [n for n in restored['nodes'] if n['path'] == '$.LTZone']
        node['parameters']['Threshold'] = copy.deepcopy(before_parameter)
        need(restored == before['model'], 'native_cal_changed_more_than_threshold')
        # Frozen Native23 has two Characterization inputs, then whole passes.
        if composite_revision:
            # Native observations hash {tree, receiver, frequency_hz}, not the
            # receiver alone. This archive did not persist the tree fingerprint.
            # Check only the available temporal invariants; do not claim that
            # they independently bind either image to the composite digest.
            need(len(models) >= 4 and models[:2] == [models[0]]*2 and
                 all(value == models[2] for value in models[2:]) and
                 ((models[0] == models[2]) == (before['sha256'] == after['sha256'])),
                 'native_cal_composite_revision_sequence')
        else:
            need(models[:2] == [before['sha256']]*2 and
                 all(v == after['sha256'] for v in models[2:]), 'native_cal_edit_observation_binding')
    return dict(complete=True, actual_threshold_edits=len(edits),
                physical_receiver_images_checked=len(edits)*2,
                only_declared_threshold_parameter_changed=True,
                unchanged_inactive_recipient_hashes_checked=True,
                independent_image_to_observation_revision_binding=not composite_revision,
                physical_binding_complete=not composite_revision,
                observation_revision_scope='tree_receiver_frequency' if composite_revision else 'receiver',
                missing_binding_inputs=['persisted_tree_fingerprint'] if composite_revision else [],
                whole_tree_physical_images_available_in_this_fixture=False)


def mutation_requests(ordinal, *, soma_channels=4):
    declaration = native_design(2, soma_channels=soma_channels)
    trial = declaration['trials'][ordinal]
    return [dict(receiver_id=r['receiver_id'], run_id=declaration['run_id']+'/Characterization/'+r['receiver_id'],
                 trial_id='window'+str(ordinal), sample_id=trial['sample_id'],
                 label='target' if ordinal == 0 else 'foil', pattern_isi=trial['pattern_isi'],
                 source_ticks=trial['source_ticks'], frequency_hz=2000, end_tick=600, soma_channels=soma_channels)
            for r in declaration['recipients']]


def audit_native_cal_case(case_name, file_names, load_json, *, soma_channels=4, bind_soma_images=False,
                         composite_revision=False):
    """Read exactly one frozen case; load_json receives a safe relative filename."""
    need(type(case_name) is str and callable(load_json), 'native_cal_case')
    names = set(file_names)
    need(all(type(n) is str and n and '/' not in n and '\\' not in n and '..' not in n for n in names)
         and len(names) == len(file_names), 'native_cal_file_names')
    if case_name in EMPTY_GUARDS:
        need(not names, 'native_cal_guard_unexpected_files')
        return dict(complete=True, case=case_name, evidence_scope='junit_guard_only',
                    saved_joint_windows=0, calibration_series_read=False,
                    guard_outcome_requires_separate_cpp_junit=True,
                    physical_ownership_attested=False, models_executed_by_reader=False, full_P8_accepted=False)
    if case_name == MUTATION:
        expected = ['joint-cal-Characterization_'+str(i)+'.json' for i in (0, 1)]
        need(names == set(expected), 'native_cal_mutation_saved_roster')
        rows = [audit_shared_window(load_json(name), mutation_requests(i, soma_channels=soma_channels))
                for i, name in enumerate(expected)]
        return dict(complete=True, case=case_name, evidence_scope='original_stored_observations_before_mutated_load',
                    saved_joint_windows=2, full_frames_read=sum(sum(r['samples'] for r in row['receivers'].values()) for row in rows),
                    calibration_series_read=False, threshold_selected_by_reader=False,
                    mutated_load_copy_persisted=False, guard_outcome_requires_separate_cpp_junit=True,
                    physical_ownership_attested=False, models_executed_by_reader=False, full_P8_accepted=False)
    need(case_name in SCALES, 'native_cal_unknown_case')
    summary_name = 'joint-calibration-summary.json'
    need(summary_name in names, 'native_cal_missing_summary')
    summary = load_json(summary_name)
    declaration = native_design(SCALES[case_name], soma_channels=soma_channels)
    need(all(r['initial_threshold'] == 1. for r in summary['recipients']), 'native_cal_initial_fixture_profile')
    windows = {}
    for name in sorted(names-{summary_name}):
        match = re.fullmatch(r'joint-cal-((?:Characterization|Candidate|Confirmation)_[0-5])\.json', name)
        need(match is not None, 'native_cal_unexpected_file')
        windows[match.group(1)] = load_json(name)
    result = audit_series_characterization(summary, windows, declaration)
    edits = audit_threshold_edits(summary, result['observations'],
                                  soma_channels=soma_channels if bind_soma_images else None,
                                  composite_revision=composite_revision)
    # Keep compact scientific outcomes without returning the full frame matrices.
    return dict(complete=True, case=case_name, evidence_scope='complete_cal_series',
                available_evidence_reading_complete=True, physical_binding_complete=not composite_revision,
                saved_joint_windows=result['windows'], full_frames_read=result['full_frames_read'],
                receivers=result['receivers'], recipient_decisions=result['recipient_decisions'],
                all_journal_digests_checked=result['all_journal_digests_checked'],
                characterization_proposals_recomputed=result['characterization_proposals_recomputed'],
                threshold_edits=edits, calibration_series_read=True, physical_ownership_attested=False,
                models_executed_by_reader=False, classification_evaluated=False, full_P8_accepted=False)

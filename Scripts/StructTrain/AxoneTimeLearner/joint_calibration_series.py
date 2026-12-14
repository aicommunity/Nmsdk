"""Bind every complete shared Cal pass to independently declared inputs.

No model execution or threshold search. Numerical observations are read through
the independent schema3 reader; reported candidate decisions are cross-checked
against all primary native spike histories. Characterization proposal selection
and physical ownership need their separate evidence and are not attested here.
"""
from Scripts.StructTrain.AxoneTimeLearner.joint_calibration_observation import (
    audit_shared_window, close, need, number)


def response(observation, *, target, begin_offset, end_offset):
    """Existing post-anchor target / whole-window foil Cal criterion."""
    spikes = observation['native_spike_times']
    begin = observation['native_stimulus_times'][-1] + begin_offset
    end = observation['end'] if end_offset is None else observation['native_stimulus_times'][-1] + number(end_offset)
    need(begin <= end and (begin >= observation['begin'] or close(begin, observation['begin'])) and
         (end <= observation['end'] or close(end, observation['end'])), 'response_extent')
    early = sum(t < begin and not close(t, begin) for t in spikes)
    late = sum(t > end and not close(t, end) for t in spikes)
    inside = len(spikes)-early-late
    return dict(criterion_met=inside > 0 and early == late == 0 if target else not spikes,
                early=early, inside=inside, late=late, target=target)


def audit_series(summary, windows, declaration):
    """Require every window, receiver, journal hash and complete Cal pass."""
    recipients = declaration['recipients']
    trials = declaration['trials']
    foils = declaration['foil_sample_ids']
    need(declaration['response_anchor'] == 'last_stimulus' and
         declaration['reject_target_outside_window'] is True, 'series_response_contract')
    need(type(recipients) is list and 1 <= len(recipients) <= 16 and type(trials) is list and trials,
         'series_declaration')
    ids = [r['receiver_id'] for r in recipients]
    samples = [t['sample_id'] for t in trials]
    need(len(ids) == len(set(ids)) and all(type(v) is str and v for v in ids) and
         len(samples) == len(set(samples)), 'series_duplicate_id')
    targets = {r['target_sample_id'] for r in recipients}
    need(type(foils) is list and foils and len(foils) == len(set(foils)) and not targets.intersection(foils) and
         set(samples) == targets.union(foils) and set(samples[:len(targets)]) == targets and
         samples[len(targets):] == foils, 'series_primary_design')
    need(summary['kind'] == 'axone_arbor_threshold_calibration' and type(summary['schema_version']) is int and summary['schema_version'] == 1 and
         summary['run_id'] == declaration['run_id'] and summary['finished'] is True and
         summary['state'] == 'Finished' and summary['reason'] == '', 'series_incomplete')
    need(summary['potentials_in_arbitrary_model_units'] is True and
         summary['other_receivers_targets_used_for_primary_calibration'] is False and
         summary['independent_test_performed'] is False and summary['training_attested'] is False and
         summary['full_P8_accepted'] is False, 'series_scope')
    need(summary['proposal_algorithm'] == 'nonspiking-native-ltz-bracket-v2' and
         summary['response_algorithm'] == 'post-anchor-target-whole-window-foil-v1', 'series_algorithm')
    count = summary['completed_global_observations']
    maximum = declaration['maximum_global_presentations']
    need(type(count) is int and count in (len(trials), 2*len(trials), 3*len(trials)) and
         type(maximum) is int and len(trials) <= count <= maximum <= 3*len(trials) and
         summary['maximum_global_presentations'] == maximum and
         summary['requested_global_presentations'] == count == summary['actual_global_presentations'], 'series_counts')
    journal, reported = summary['journal'], summary['recipients']
    need(type(journal) is list and len(journal) == count and type(reported) is list and
         [row['receiver_id'] for row in reported] == ids, 'series_roster')
    refs = [row['window_reference'] for row in journal]
    need(all(type(v) is str and v for v in refs) and len(refs) == len(set(refs)) and
         type(windows) is dict and set(windows) == set(refs), 'series_window_roster')
    states = ('NoMeasuredGap', 'BudgetExhausted', 'CandidateRejected', 'ConfirmationFailed', 'Confirmed')
    for row, declared in zip(reported, recipients):
        need(row['target_sample_id'] == declared['target_sample_id'] and
             row['primary_calibration_samples'] == [declared['target_sample_id'], *foils], 'series_primary_projection')
        need(row['state'] in states and row['calibration_confirmed'] is (row['state'] == 'Confirmed'),
             'series_recipient_state')
        need(number(row['initial_threshold']) > 0 and number(row['current_threshold']) > 0, 'series_threshold')
        if row['state'] in ('NoMeasuredGap','BudgetExhausted'):
            need(row['initial_threshold'] == row['current_threshold'], 'series_inactive_threshold_changed')
    observations = []
    for ordinal, entry in enumerate(journal):
        phase = ('Characterization','Candidate','Confirmation')[ordinal//len(trials)]
        trial = trials[ordinal%len(trials)]
        need(type(entry['ordinal']) is int and entry['ordinal'] == ordinal and entry['purpose'] == phase and
             entry['sample_id'] == trial['sample_id'] and type(entry['thresholds']) is list and
             len(entry['thresholds']) == len(ids) and all(number(t) > 0 for t in entry['thresholds']), 'series_journal')
        expected_thresholds = [row['initial_threshold'] if phase == 'Characterization' else row['current_threshold']
                               for row in reported]
        need(entry['thresholds'] == expected_thresholds, 'series_threshold_history')
        requests = [dict(receiver_id=recipient['receiver_id'],
            run_id=declaration['run_id']+'/'+phase+'/'+recipient['receiver_id'], trial_id='window'+str(ordinal),
            sample_id=trial['sample_id'], label='target' if trial['sample_id'] == recipient['target_sample_id'] else 'foil',
            pattern_isi=trial['pattern_isi'], source_ticks=trial['source_ticks'],
            frequency_hz=declaration['frequency_hz'], end_tick=declaration['end_tick'],
            soma_channels=declaration['soma_channels']) for recipient in recipients]
        observed = audit_shared_window(windows[entry['window_reference']], requests)
        need(entry['observation_sha256'] == [observed['receivers'][r]['observation_sha256'] for r in ids],
             'series_observation_digest')
        observations.append(observed)
    decisions = {}
    for row, recipient in zip(reported, recipients):
        state = row['state']
        if state in ('NoMeasuredGap','BudgetExhausted'):
            decisions[row['receiver_id']] = dict(reported_state=state, response_checked=False,
                characterization_proposal_independently_recomputed=False)
            continue
        need(count >= 2*len(trials), 'series_candidate_missing')
        result = {}
        for phase_index, name in ((1,'Candidate'),(2,'Confirmation')):
            if phase_index == 2 and state == 'CandidateRejected':
                break
            need(count >= (phase_index+1)*len(trials), 'series_confirmation_missing')
            primary = [i for i,t in enumerate(trials) if t['sample_id'] == recipient['target_sample_id'] or t['sample_id'] in foils]
            assessed = [response(observations[phase_index*len(trials)+i]['receivers'][row['receiver_id']],
                target=trials[i]['sample_id'] == recipient['target_sample_id'],
                begin_offset=number(declaration['response_begin_offset']), end_offset=declaration['response_end_offset'])
                for i in primary]
            result[name] = dict(criterion_met=all(r['criterion_met'] for r in assessed), observations=assessed)
        expected_candidate = state != 'CandidateRejected'
        need(result['Candidate']['criterion_met'] is expected_candidate, 'series_candidate_decision')
        if state != 'CandidateRejected':
            need(result['Confirmation']['criterion_met'] is (state == 'Confirmed'), 'series_confirmation_decision')
        decisions[row['receiver_id']] = dict(reported_state=state, response_checked=True, phases=result,
            characterization_proposal_independently_recomputed=False)
    return dict(complete=True, windows=count, receivers=len(ids), full_frames_read=sum(
        sum(r['samples'] for r in window['receivers'].values()) for window in observations),
        observations=observations, recipient_decisions=decisions, all_journal_digests_checked=True,
        physical_ownership_attested=False, characterization_proposals_recomputed=False,
        models_executed=False, classification_evaluated=False, full_P8_accepted=False)

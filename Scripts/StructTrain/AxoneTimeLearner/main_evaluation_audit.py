"""Audit frozen main AX Cal/Test data; never execute a neuron model."""
from __future__ import annotations
import copy
import hashlib
import json
import math


def require(value,reason):
    if not value:raise RuntimeError(reason)


def audit_acceptance(study,lock,training_complete,calibration,*,training_native_verified=True):
    require(type(training_complete) is bool and type(calibration['confirmed']) is bool and
            type(training_native_verified) is bool,'main_eval_boolean_outcome_required')
    require(study.get('source_training_native_execution_verified',True) is training_native_verified and
            lock.get('training_native_execution_verified',True) is training_native_verified,'main_eval_parent_capture_status_changed')
    accepted=training_complete and training_native_verified and calibration['confirmed']
    require(study['classifier_accepted_before_test'] is lock['classifier_accepted_before_test'] is accepted and
            study['diagnostic_evaluation'] is lock['diagnostic_evaluation'] is (not accepted) and
            study['source_training_complete'] is lock['training_complete'] is training_complete and
            study['calibration_complete'] is lock['calibration_complete'] is calibration['confirmed'],
            'main_eval_false_pretest_acceptance')
    return accepted


def audit_calibration(report, measured, threshold):
    require(report['kind'] == 'axone_threshold_calibration_attempt' and report['schema_version'] == 1
            and report['maximum_presentations'] == 51 and report['initial_threshold'] == 1.
            and report['minimum_threshold'] == 1e-9 and report['maximum_threshold'] == 1.
            and report['response_anchor'] == 'last_stimulus' and report['response_begin_offset'] == 0.
            and report['response_end_offset'] is None and report['reject_target_outside_window'] is True,
            'm4_eval_calibration_design_changed')
    characterization = [row for row in measured if row['phase'] == 'Characterization']
    require(len(characterization) == 17 and all(row['spikes'] == 0 and row['threshold'] == 1. for row in characterization),
            'm4_eval_nonspiking_characterization_incomplete')
    target = next(row for row in characterization if row['target'])
    foil_max = max(row['maximum_full'] for row in characterization if not row['target'])
    proposal = report['proposal']
    require(proposal['target_minimum_inside'] == target['maximum_inside']
            and proposal['target_maximum_outside'] == target['maximum_outside']
            and proposal['foil_maximum_full'] == foil_max, 'm4_eval_threshold_not_actual_comparator')
    lower, upper = max(1e-9, foil_max, target['maximum_outside']), min(1., target['maximum_inside'])
    require(proposal['lower_bound'] == lower and proposal['upper_bound'] == upper, 'm4_eval_threshold_bracket_changed')

    def permitted(value):
        return math.isfinite(value) and 1e-9 <= value <= 1. and value > foil_max and value > target['maximum_outside'] and value < target['maximum_inside']

    proposed = next((value for value in ((lower + upper) / 2., 1e-9, 1.) if permitted(value)), None)
    require(proposed == proposal['threshold'] == report['proposed_threshold'], 'm4_eval_threshold_proposal_algorithm_changed')
    require(report['requested_presentations'] == report['actual_presentations'] == report['completed_observations'] == len(measured)
            and report['expected_current_threshold'] == threshold, 'm4_eval_calibration_inventory_changed')
    require([row['id'] for row in measured] == [row['id'] for row in report['external_observation_index']], 'm4_eval_calibration_journal_order')
    phases = ['Characterization'] + (['Candidate'] if proposed is not None else [])
    if any(row['phase'] == 'Confirmation' for row in measured):
        phases.append('Confirmation')
    require([row['phase'] for row in measured] == [phase for phase in phases for _ in range(17)]
            and [row['id'] for row in measured] == [f'cal{i}' for i in range(len(measured))], 'm4_eval_calibration_phase_order')
    confirmed = False
    if proposed is None:
        require(len(measured) == 17 and report['state'] == 'NoMeasuredGap' and threshold == 1.
                and report['threshold_edit'] == {} and report['candidate_assessment'] == {}
                and report['fresh_confirmation_assessment'] == {}, 'm4_eval_no_gap_outcome_changed')
    else:
        require(threshold == proposed, 'm4_eval_applied_threshold_changed')
        candidate = [row for row in measured if row['phase'] == 'Candidate']
        confirmation = [row for row in measured if row['phase'] == 'Confirmation']
        require(len(candidate) == 17 and all(row['threshold'] == proposed for row in candidate + confirmation),
                'm4_eval_candidate_incomplete')

        def met(rows):
            return all((row['hit'] and not row['target_outside_spikes']) if row['target'] else not row['hit'] for row in rows)

        candidate_met = met(candidate)
        require(report['candidate_assessment']['criterion_met'] is candidate_met, 'm4_eval_candidate_assessment_changed')
        if not candidate_met:
            require(not confirmation and len(measured) == 34 and report['state'] == 'CandidateRejected'
                    and report['fresh_confirmation_assessment'] == {}, 'm4_eval_rejected_candidate_continued')
        else:
            require(len(confirmation) == 17 and len(measured) == 51, 'm4_eval_fresh_confirmation_missing')
            confirmed = met(confirmation)
            require(report['fresh_confirmation_assessment']['criterion_met'] is confirmed
                    and report['state'] == ('Confirmed' if confirmed else 'ConfirmationFailed'), 'm4_eval_confirmation_changed')
    require(report['calibration_complete'] is confirmed, 'm4_eval_false_calibration_claim')
    return {'confirmed': confirmed, 'state': report['state'], 'threshold': threshold,
            'lower_bound': lower, 'upper_bound': upper, 'target_minimum_inside': target['maximum_inside'],
            'target_maximum_outside': target['maximum_outside'], 'foil_maximum_full': foil_max}


def audit_frames(folder,artifacts,index,corpus,calibration,imported,frozen,threshold,codec,canonical,*,legacy_label_correction=False):
    """Check every evaluation sample; provenance/claims belong to the caller.

    A single known old pilot label correction is opt-in. New main executions
    must call this with False. This function never constructs a model.
    """
    require(type(legacy_label_correction) is bool,'main_eval_explicit_correction_scope')
    require(len(corpus['calibration_foils'])==16 and len(corpus['independent_test_foils'])==256 and
            len(corpus['historical_matrix'])==8,'main_eval_corpus_inventory')
    target=corpus['target'];expected={}
    for row in [target,*corpus['historical_matrix'],*corpus['calibration_foils'],*corpus['independent_test_foils']]:
        if row['id'] in expected:
            require(all(expected[row['id']][k]==row[k] for k in ('isi_s','expected_source_ticks','role')),'main_eval_conflicting_corpus_id')
        expected[row['id']]=row
    cal_phases=('Characterization','Candidate','Confirmation')
    prefix=[r for r in index if r['phase'] in cal_phases]
    require(len(prefix) in (17,34,51) and len(index)==len(prefix)+266 and index[:len(prefix)]==prefix,
            'main_eval_phase_inventory')
    ordered=[(f'cal{i}',r['phase'],r['corpus_id']) for i,r in enumerate(prefix)]
    ordered += [(f'test{i}','independent_Test',row['id']) for i,row in enumerate([target,*corpus['independent_test_foils']])]
    ordered += [(f'historical{i}','historical_matrix',row['id']) for i,row in enumerate(corpus['historical_matrix'])]
    ordered += [('target-replay','cold_target_replay',target['id'])]
    require([(r['id'],r['phase'],r['corpus_id']) for r in index]==ordered,'main_eval_declared_window_order')
    for phase in cal_phases:
        rows=[r for r in prefix if r['phase']==phase]
        if rows:require([r['corpus_id'] for r in rows]==[r['id'] for r in [target,*corpus['calibration_foils']]],'main_eval_calibration_row_order')
    require(len({r['id'] for r in index})==len(index),'main_eval_duplicate_window_id')
    matrices=[dict(TP=0,FP=0,FN=0,TN=0,target_trials_with_outside_spikes=0) for _ in range(2)]
    measured_cal=[];checked=[];seen=set();corrections=[];snapshots={};first_target=None
    previous_cal=previous_test=None;baseline=None;first_physical=first_test_physical=None
    for ordinal,record in enumerate(index):
        for key in ('trace','observation','physical'):
            require(artifacts.get(record[key]['path'])==record[key],'main_eval_undeclared_window_payload')
        row=expected[record['corpus_id']]
        require(record['role']==row['role'],'main_eval_window_label_changed')
        raw=codec.payload(folder,record['trace']);observation=json.loads(codec.payload(folder,record['observation']))
        measured,rows=codec.recognition(raw,observation,row,canonical)
        trial=(observation['run_id'],observation['trial_id']);require(trial not in seen,'main_eval_reused_trial');seen.add(trial)
        # Reset/calculate continuity and the source waveform are primary data.
        require(rows[0]['source']==0. and rows[-1]['source']==0.,'main_eval_censored_source')
        starts=[];ends=[];high=False
        for i,sample in enumerate(rows):
            if sample['source']==1. and not high:starts.append(i)
            if sample['source']==0. and high:ends.append(i)
            high=sample['source']==1.
        require(len(starts)==len(ends)==4 and all(abs(b-a-20)<=2 for a,b in zip(starts,ends)),
                'main_eval_source_pulse_width_or_count')
        physical=json.loads(codec.payload(folder,record['physical']));identity=physical['identity']
        for key,digest in [('tree_model_identity','tree_sha256'),('receiver_model_identity','receiver_sha256')]:
            typed=physical[key]
            require(typed['valid'] is True and typed['diagnostics']==[] and canonical(typed['model'])==typed['sha256']==identity[digest] and
                    typed==physical[key+'_after'],'main_eval_changed_within_window')
        protected=codec.protected_receiver(physical['receiver_model_identity']);actual_threshold=codec.snapshot_threshold(physical['receiver_model_identity'])
        snapshots[actual_threshold]=physical['receiver_model_identity']
        if baseline is None:
            first_physical=physical;baseline=protected
            require(identity==imported and actual_threshold==1.,'main_eval_initial_physics_not_imported_training')
        require(protected==baseline and identity['tree_sha256']==imported['tree_sha256'] and identity['source']==imported['source'] and
                identity['paths']==imported['paths'] and identity['frequency_hz']==20000 and
                identity['root_order']==['DatasetMatrix','Axon','Neuron'],'main_eval_unowned_graph_changed')
        effective,correction=codec.window_threshold_record(record,physical,calibration,legacy_label_correction)
        if correction:corrections.append(correction)
        require(observation['model_before']==canonical(identity),'main_eval_observation_revision')
        measured.update(id=record['id'],phase=record['phase'],threshold=effective['threshold'],
            raw_sha256=record['trace']['raw_sha256'],observation_sha256=record['observation']['raw_sha256'],
            physical_sha256=record['physical']['raw_sha256'],
            terminal_right_censored=[rows[-1][f'path{i}']>.5 for i in range(1,5)])
        if record['phase'] in cal_phases:
            require((previous_cal is None and observation['begin']==0.) or
                    (previous_cal is not None and codec.equal(observation['begin'],previous_cal+1/20000)), 'main_eval_calibration_clock')
            previous_cal=observation['end'];journal=calibration['external_observation_index'][len(measured_cal)]
            require(journal['id']==record['id'] and journal['purpose']==record['phase'] and journal['threshold']==effective['threshold'] and
                    journal['observation_sha256']==canonical(observation),'main_eval_calibration_journal_not_observed')
            measured_cal.append(measured)
        else:
            require(identity==frozen and actual_threshold==effective['threshold']==threshold,'main_eval_test_changed_frozen_model')
            if first_test_physical is None:first_test_physical=physical
            if record['phase']=='cold_target_replay':
                require(first_target is not None and raw==first_target and observation['begin']==0.,'main_eval_cold_replay_not_equal')
            else:
                require((previous_test is None and observation['begin']==0.) or
                        (previous_test is not None and codec.equal(observation['begin'],previous_test+1/20000)), 'main_eval_test_clock')
                previous_test=observation['end'];matrix=matrices[0 if record['phase']=='independent_Test' else 1]
                matrix[('TP' if measured['hit'] else 'FN') if measured['target'] else ('FP' if measured['hit'] else 'TN')]+=1
                matrix['target_trials_with_outside_spikes']+=int(bool(measured['target_outside_spikes']))
                if record['id']=='test0':first_target=raw
        checked.append(measured)
    calibration_result=audit_calibration(calibration,measured_cal,threshold)
    require(legacy_label_correction or not corrections,'main_eval_unrequested_label_correction')
    if legacy_label_correction:require(len(corrections)==1 and corrections[0]['id']=='cal16','main_eval_expected_known_single_correction')
    if calibration_result['confirmed'] or calibration_result['state']!='NoMeasuredGap':
        edit=calibration['threshold_edit']
        require(edit['before']==snapshots[1.] and edit['after']==snapshots[threshold] and
                codec.protected_receiver(edit['before'])==codec.protected_receiver(edit['after']),'main_eval_calibration_changed_other_parameters')
    require(matrices[0]['TP']+matrices[0]['FN']==1 and matrices[0]['FP']+matrices[0]['TN']==256 and
            sum(matrices[1][k] for k in ('TP','FP','FN','TN'))==8,'main_eval_confusion_count')
    return {'calibration':calibration_result,'independent_counts':matrices[0],'historical_counts':matrices[1],
            'actual_windows':len(checked),'actual_samples':len(checked)*30001,'checked_windows':checked,'label_corrections':corrections,
            'terminal_packet_extra_test_windows':sum(any(n>4 for n in r['terminal_event_counts']) for r in checked if r['phase']=='independent_Test'),
            'terminal_packet_loss_test_windows':sum(any(n<4 for n in r['terminal_event_counts']) for r in checked if r['phase']=='independent_Test'),
            'cold_target_replay_all_samples_equal':True,'initial_physical':first_physical,'first_test_physical':first_test_physical}

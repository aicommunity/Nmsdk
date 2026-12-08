"""Independent numerical reconstruction of native nonspiking Cal proposals.

Every full schema3 frame is checked against an external request. The bracket
uses the measured comparator potential, not soma voltage or a reported maximum.
Exact rational averaging independently supplies the binary64 midpoint. This is
read-only evidence analysis: it does not change a model or calibrate a neuron.
"""
from fractions import Fraction

from Scripts.StructTrain.AxoneTimeLearner.joint_calibration_observation import (
    audit_observation, close, need, number)
from Scripts.StructTrain.AxoneTimeLearner.joint_calibration_series import audit_series
from Scripts.StructTrain.TimeLearner.model_identity import canonical_model_sha256 as digest


def derive_proposal(observations, requests, *, training_pattern_hash, minimum_threshold,
                    maximum_threshold, begin_offset=0., end_offset=None,
                    reject_target_outside_window=True):
    """Reconstruct the last-stimulus/per-trial-reset bracket and full evidence."""
    minimum, maximum = number(minimum_threshold), number(maximum_threshold)
    offset = number(begin_offset)
    end_offset = None if end_offset is None else number(end_offset)
    need(0 < minimum <= maximum and offset >= 0 and
         (end_offset is None or end_offset >= offset) and
         type(reject_target_outside_window) is bool, 'proposal_declaration')
    need(type(requests) is list and type(observations) is list and len(requests) >= 2 and
         len(observations) == len(requests), 'proposal_roster')
    wanted = {(q['run_id'], q['trial_id']):q for q in requests}
    actual = {(o['run_id'], o['trial_id']):o for o in observations}
    need(len(wanted) == len(requests) == len(actual) and set(wanted) == set(actual), 'proposal_ids')
    need({q['label'] for q in requests} == {'target','foil'} and
         all((q['label']=='target') == (digest(q['pattern_isi'])==training_pattern_hash) for q in requests),
         'proposal_target_declaration')
    rows, target_inside, target_outside, foil_full = [], [], [], []
    revision = path = zone_class = None
    for key in sorted(wanted):
        value, request = actual[key], wanted[key]
        checked = audit_observation(value, request)
        need(not checked['native_spike_times'], 'proposal_characterization_has_spikes')
        descriptor = value['threshold_potential_source']
        if revision is None:
            revision, path, zone_class = value['model_before'], descriptor['path'], descriptor['class']
        need((value['model_before'],descriptor['path'],descriptor['class']) == (revision,path,zone_class),
             'proposal_physical_context_changed')
        begin = value['stimulus_times'][-1]+offset
        end = value['end'] if end_offset is None else value['stimulus_times'][-1]+end_offset
        need((begin >= value['begin'] or close(begin,value['begin'])) and
             (begin <= end or close(begin,end)) and (end <= value['end'] or close(end,value['end'])),
             'proposal_response_extent')
        inside, outside = [], []
        for frame in value['samples']:
            time, potential = number(frame['time']), number(frame['lt_potential'])
            in_window = (time >= begin or close(time,begin)) and (time <= end or close(time,end))
            (inside if in_window else outside).append(potential)
        need(inside, 'proposal_missing_response_samples')
        peak_inside, peak_outside = max(inside), max(outside) if outside else None
        peak_full = max(inside+outside)
        if request['label']=='target':
            target_inside.append(peak_inside)
            target_outside.extend(outside)
        else:
            foil_full.append(peak_full)
        rows.append(dict(**{k:value[k] for k in ('run_id','trial_id','sample_id','label','pattern_hash','begin','end')},
            response_begin=begin,response_end=end,maximum_inside=peak_inside,maximum_outside=peak_outside,
            maximum_full=peak_full,observation_sha256=checked['observation_sha256']))
    need(target_inside and foil_full, 'proposal_unbalanced_roster')
    target, foil = min(target_inside), max(foil_full)
    outside = max(target_outside) if target_outside else None
    lower = max(minimum,foil,outside if reject_target_outside_window and outside is not None else minimum)
    upper = min(maximum,target)
    # One correctly rounded average without overflowing an intermediate sum.
    midpoint = float((Fraction(lower)+Fraction(upper))/2)
    threshold = next((v for v in (midpoint,minimum,maximum) if minimum <= v <= maximum and
        v > foil and v < target and (not reject_target_outside_window or outside is None or v > outside)),None)
    status = 'proposed' if threshold is not None else 'no_representable_threshold' if lower < upper else 'no_measured_gap'
    evidence = dict(kind='timelearner_threshold_proposal',schema_version=1,
        algorithm='nonspiking-native-ltz-bracket-v2',model_revision=revision,training_pattern_hash=training_pattern_hash,
        threshold_potential_path=path,threshold_potential_class=zone_class,minimum_threshold=minimum,maximum_threshold=maximum,
        anchor='last_stimulus',begin_offset=offset,end_offset=end_offset,reject_target_outside_window=reject_target_outside_window,
        target_minimum_inside=target,foil_maximum_full=foil,target_maximum_outside=outside,
        lower_bound=lower,upper_bound=upper,threshold=threshold,status=status,trials=rows,
        calibrated=False,evaluation_verdict=None)
    evidence['sha256'] = digest(evidence)
    return evidence


def audit_proposal(reported, observations, requests, **declaration):
    need(type(reported) is dict and 'sha256' in reported, 'proposal_signed_evidence')
    need(reported['sha256'] == digest({k:v for k,v in reported.items() if k!='sha256'}), 'proposal_report_digest')
    derived = derive_proposal(observations,requests,**declaration)
    need(reported == derived, 'proposal_disagrees_with_full_measured_frames')
    return dict(complete=True,status=derived['status'],threshold=derived['threshold'],
        proposal_sha256=derived['sha256'],target_minimum_inside=derived['target_minimum_inside'],
        foil_maximum_full=derived['foil_maximum_full'],target_maximum_outside=derived['target_maximum_outside'],
        potential_units='arbitrary_model_units',calibrated=False,models_executed=False)


def audit_series_characterization(summary, windows, declaration):
    """Add actual proposal/state checks to the separately qualified series reader."""
    result = audit_series(summary,windows,declaration)
    trials = declaration['trials']
    for recipient, reported in zip(declaration['recipients'],summary['recipients']):
        primary = [i for i,t in enumerate(trials) if t['sample_id']==recipient['target_sample_id'] or
                   t['sample_id'] in declaration['foil_sample_ids']]
        index = [r['receiver_id'] for r in declaration['recipients']].index(recipient['receiver_id'])
        observations = [windows[summary['journal'][i]['window_reference']][index] for i in primary]
        requests = [dict(receiver_id=recipient['receiver_id'],run_id=declaration['run_id']+'/Characterization/'+recipient['receiver_id'],
            trial_id='window'+str(i),sample_id=trials[i]['sample_id'],
            label='target' if trials[i]['sample_id']==recipient['target_sample_id'] else 'foil',
            pattern_isi=trials[i]['pattern_isi'],source_ticks=trials[i]['source_ticks'],
            frequency_hz=declaration['frequency_hz'],end_tick=declaration['end_tick'],soma_channels=declaration['soma_channels']) for i in primary]
        target = next(t for t in trials if t['sample_id']==recipient['target_sample_id'])
        checked = audit_proposal(reported['proposal'],observations,requests,
            training_pattern_hash=digest(target['pattern_isi']),minimum_threshold=recipient['minimum_threshold'],
            maximum_threshold=recipient['maximum_threshold'],begin_offset=declaration['response_begin_offset'],
            end_offset=declaration['response_end_offset'],reject_target_outside_window=declaration['reject_target_outside_window'])
        if checked['threshold'] is None:
            need(reported['state']=='NoMeasuredGap', 'proposal_final_state')
        elif declaration['maximum_global_presentations'] < 3*len(trials):
            need(reported['state']=='BudgetExhausted', 'proposal_unreserved_complete_passes')
        else:
            need(reported['state'] in ('CandidateRejected','ConfirmationFailed','Confirmed') and
                 reported['current_threshold']==checked['threshold'], 'proposal_selected_threshold_or_state')
        decision = result['recipient_decisions'][recipient['receiver_id']]
        decision.update(characterization_proposal_independently_recomputed=True,proposal=checked)
    result['characterization_proposals_recomputed'] = True
    return result

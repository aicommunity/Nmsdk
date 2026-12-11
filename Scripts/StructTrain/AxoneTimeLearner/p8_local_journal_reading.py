"""Audit the complete local phase history against ordered physical captures.

This checks protocol, phase/count/revision/edit consistency and final residuals.
Dense observations, delivered feedback, batch arithmetic and auxiliary physical
images require their separate readers; metadata consistency cannot prove them.
"""
import math
import re


def need(condition, reason):
    if not condition:raise ValueError('p8_local_journal_'+reason)


def close(a,b):return math.isclose(a,b,rel_tol=3e-11,abs_tol=2e-13)


def relative(capture,index):
    observation=capture['observation'];peak=observation['peaks'][index]
    origin=observation['stimuli'][0]['time']
    return peak['raw_potential'],peak['time']-origin,peak['plateau_end']-origin


def certificate(report,captures,paths,tolerances):
    references,finals=captures[:4],captures[-4:];value=report.get('final_certificate')
    if not all(c['valid'] for c in references):
        need(value is None and report['state']=='MissingInitialReference' and
            report['reason']=='initial_somatic_assignment_unavailable' and report['training_complete'] is False,
            'missing_initial_reference_is_not_a_certificate')
        return dict(present=False,initial_references_available=False,exact=False)
    if not all(c['valid'] for c in finals):
        need(value is None and report['state']=='InvalidObservation' and
            report['reason']=='local_fresh_final_verification_rejected' and report['training_complete'] is False,
            'invalid_final_observation_is_not_a_certificate')
        return dict(present=False,initial_references_available=True,exact=False)
    need(type(value) is dict and len(value['residuals'])==4 and
        value['model_revision']==report['current_model_revision'] and value['model_epoch']==report['model_epoch'] and
        value['reference_model_revision']==references[0]['revision'] and value['reference_model_epoch']==0 and
        len({c['revision'] for c in finals})==len({c['trial'][0] for c in finals})==1,'fresh_frozen_final_certificate_context')
    fixed=relative(finals[-1],3);exact=True
    for i,residual in enumerate(value['residuals']):
        measured,reference=relative(finals[i],i),relative(references[i],i)
        low,high=measured[1]-fixed[2],measured[2]-fixed[1];amplitude=measured[0]-reference[0]
        tolerance=tolerances['amplitude_absolute']+tolerances['amplitude_relative']*abs(reference[0])
        amplitude_ok=abs(amplitude)<=tolerance;timing_ok=max(abs(low),abs(high))<=tolerances['sync_s']
        exact=exact and amplitude_ok and timing_ok
        need(residual['trial_id']==finals[i]['trial'][1] and residual['input_id']==paths[i]['id'] and
            residual['target_raw_potential']==reference[0] and residual['measured_raw_potential']==measured[0] and
            residual['amplitude_residual']==amplitude and residual['amplitude_tolerance']==tolerance and
            close(residual['timing_low'],low) and close(residual['timing_high'],high) and
            residual['within_amplitude'] is amplitude_ok and residual['within_timing'] is timing_ok,
            'final_residuals_from_actual_reference_and_final_observations')
    need(value['exact'] is exact and report['training_complete'] is exact and
        report['state']==('Exact' if exact else 'OutsideTolerance') and
        report['reason']==('' if exact else 'bounded_local_epochs_finished'),'honest_terminal_certificate_verdict')
    return dict(present=True,initial_references_available=True,exact=exact,all_four_residuals_recomputed=True)


def audit_journal(report,captures,paths,declared,pattern_hash,*,schema_profile='current_sequential_v1'):
    """Captures come from the physical-window reader, never from trial journal.

    Required capture fields: purpose,input,trial,revision,epoch,valid,
    capture_complete,packet_preserved,observation,before_ticks,after_ticks.
    """
    n=len(captures);learning=declared['learning_presentations'];maximum=declared['maximum_presentations']
    need(type(learning) is int and 1<=learning<=120 and type(maximum) is int and learning+8<=maximum<=128 and
        1<=n<=learning+8 and len(paths)==4,'bounded_declared_history')
    need(report['kind']=='axone_local_training_attempt' and report['schema_version']==1 and
        report['maximum_presentations']==maximum and report['declared_learning_presentations']==learning and
        report['requested_presentations']==report['actual_presentations']==n and
        report['source_isi_s']==declared['source_isi_s'] and report['window_end_tick']==30000 and
        report['maximum_delay_ticks']==12000 and report['frequency_hz']==20000 and
        report['teacher_first_isi_s']==declared['teacher_first_isi_s'] and report['rules']==declared['rules'] and
        report['plasticity_enabled'] is declared['plasticity_enabled'] and report['feedback_event_threshold']==.5,
        'actual_declared_local_domain_and_counts')
    need(schema_profile in ('current_sequential_v1','legacy_P5_without_peer_transitions_v1'),'explicit_known_report_profile')
    if schema_profile=='current_sequential_v1':
        need('peer_transitions' in report and report['peer_transitions']==[],'current_report_requires_explicit_empty_peer_transitions')
    else:need('peer_transitions' not in report,'legacy_profile_requires_original_absent_field')
    need(report['normalization']=='frozen_receiving_banks' and
        report['rule_input_policy']=='actual_terminal_and_delivered_feedback_edges_only' and
        report['trace_reset_policy']=='fresh_traces_per_reset_presentation_fractional_delay_retained' and
        report['classification_evaluated'] is report['portable_training_proof'] is False and
        report['feedback_context']['mode']==declared['feedback_mode'],
        'local_sequential_scope_and_trace_policy')
    protocol=report['verification_protocol']
    need(protocol['schema_version']==3 and protocol['routing']=='axone_full_burst' and
        protocol['wave_assignment']=='ordered_whole_burst' and protocol['peak_selection']=='assigned_burst_wave' and
        protocol['pattern_hash']==pattern_hash and protocol['inputs']==[dict(id=p['id'],stimulus_id='pulse'+str(i)) for i,p in enumerate(paths)] and
        protocol['stimulus_ids']==['pulse'+str(i) for i in range(4)] and protocol['origin_stimulus_id']=='pulse0',
        'unchanged_full_packet_verification_protocol')
    phases=[('CapturingReferences',i) for i in range(4)]+[('LocalPlasticity',0)]*learning+[
        ('FinalVerification',i) for i in range(4)]
    journal=report['journal'];edits=report['edit_journal'];seen=set();raw=valid=local=0;edit_positions=[]
    need(type(journal) is list and type(edits) is list and len(journal) in (n-1,n),'whole_closed_presentation_journal')
    for k,c in enumerate(captures):
        need((c['purpose'],c['input'])==phases[k] and type(c['valid']) is bool and c['capture_complete'] is True and
            c['trial'] not in seen and re.fullmatch('[0-9a-f]{64}',c['revision']) and
            type(c['epoch']) is int and c['epoch']>=0,'ordered_actual_phases_and_unique_trials');seen.add(c['trial'])
        if k<4:need(c['epoch']==0 and c['before_ticks']==declared['initial_delay_ticks'],'initial_unmodified_references')
        completed=c['capture_complete'] and c['packet_preserved']
        if completed:raw+=1;valid+=int(c['valid'])
        else:need(k==n-1 and report['state']=='InvalidObservation' and
            report['reason']=='axone_local_complete_physical_packet_required','only_terminal_physical_packet_failure')
        if k<len(journal):
            event=journal[k]
            need(completed and event['kind']=='presentation' and event['purpose']==c['purpose'] and
                (event['run_id'],event['trial_id'])==c['trial'] and event['input_index']==c['input'] and
                event['epoch']==c['epoch'] and event['model_revision']==c['revision'] and
                event['raw_complete'] is True and event['somatic_assignment_valid'] is c['valid'] and
                type(event['local_events']) is list,'every_journal_presentation_matches_actual_window')
            if c['purpose']!='LocalPlasticity':need(event['local_events']==[],'no_local_events_outside_plastic_phase')
            else:local+=1;edit_positions.append(k)
        else:need(k==n-1 and (not completed or (not c['valid'] and report['state']=='InvalidObservation' and
            report['reason']=='axone_local_invalid_nondiagnostic_observation')),'only_terminal_unjournalled_failure')
    need(report['complete_physical_windows']==raw and report['completed_observations']==valid and
        report['learning_presentations']==local==len(edits),'counts_from_ordered_actual_presentations')
    positions={position:edit for position,edit in zip(edit_positions,edits)};epoch=0;latent=list(map(float,declared['initial_delay_ticks']))
    for k,c in enumerate(captures):
        need(c['epoch']==epoch,'actual_epoch_before_window')
        following=captures[k+1] if k+1<n else None
        if k in positions:
            edit=positions[k]
            need(edit['learning_presentation']==edit_positions.index(k)+1 and
                edit['plasticity_enabled'] is declared['plasticity_enabled'] and edit['before_epoch']==epoch and
                edit['before_revision']==c['revision'] and edit['before_ticks']==c['before_ticks'] and
                edit['after_ticks']==c['after_ticks'] and edit['before_latent_ticks']==latent and
                type(edit['changed']) is bool and following is not None,'one_closed_batch_per_learning_presentation')
            changed=edit['changed'];epoch+=int(changed);latent=edit['latent_ticks']
            need(edit['resulting_epoch']==epoch and edit['resulting_revision']==following['revision'] and
                (following['revision']!=c['revision']) is changed and
                (c['after_ticks']!=c['before_ticks']) is changed and c['after_ticks'][3]==c['before_ticks'][3] and
                (declared['plasticity_enabled'] or (not changed and latent==edit['before_latent_ticks'])),
                'journal_revision_epoch_delay_and_frozen_control_consistency')
        else:need(c['after_ticks']==c['before_ticks'],'no_edit_outside_closed_learning_batch')
        if following is not None:
            need(c['after_ticks']==following['before_ticks'] and (k in positions or following['revision']==c['revision']),
                'no_unjournalled_physical_delay_or_revision_transition')
    need(report['current_model_revision']==captures[-1]['revision'] and report['model_epoch']==epoch,'actual_terminal_revision_epoch')
    final=None
    if len(journal)==learning+8:
        need(local==learning and report['state'] in ('Exact','OutsideTolerance','MissingInitialReference','InvalidObservation'),
            'closed_local_budget_and_fresh_final_pass')
        final=certificate(report,captures,paths,declared['tolerances'])
    else:need(report['state']=='InvalidObservation' and report['training_complete'] is False and
        'final_certificate' not in report,'early_failure_cannot_borrow_a_certificate')
    return dict(complete=True,windows=n,journalled_presentations=len(journal),complete_physical_windows=raw,
        valid_observations=valid,learning_presentations=local,delay_edits=sum(int(e['changed']) for e in edits),
        state=report['state'],exact=report['training_complete'],final_certificate=final,
        all_phase_budgets_and_actual_journal_transitions_checked=True,
        dense_observations_attested_by_this_function=False,feedback_delivery_attested_by_this_function=False,
        batch_arithmetic_attested_by_this_function=False,auxiliary_images_and_cleanup_attested_by_this_function=False,
        whole_local_training_semantics_accepted=False,full_P8_accepted=False)

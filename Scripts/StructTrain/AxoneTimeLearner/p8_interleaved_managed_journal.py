"""Managed numeric journals with physically verified foreign revision boundaries.

Never erase peer_transitions or relabel the terminal certificate. The complete
physical peer ledger is recomputed before residual checks. Full private receipt
content, joint/Cal/export and archive provenance remain separate obligations.
"""
import copy
import math
from p8_scientific_parent_reading import need,relative,close,digest,ordered_paths
from p8_interleaved_peer_reading import audit_managed_peers

def _numeric_journal(report,captures,paths,target,boundary,candidate_revisions):
    n=len(captures);protocol=report['verification_protocol'];isi=target['original_row']['isi_s']
    need(report['kind']=='axone_managed_training_attempt' and report['schema_version']==1 and
        report['maximum_presentations']==128 and report['maximum_delay_ticks']==12000 and report['maximum_synapses']==1 and
        report['normalization']=='synapse_count' and report['minimum_resistance']==report['maximum_resistance']==86e6 and
        report['source_isi_s']==isi and report['window_end_tick']==30000 and
        report['requested_presentations']==report['actual_presentations']==n and 1<=n<=128,'exact_managed_domain_and_counts')
    need(protocol['schema_version']==3 and protocol['routing']=='axone_full_burst' and protocol['wave_assignment']=='ordered_whole_burst' and
        protocol['peak_selection']=='assigned_burst_wave' and protocol['pattern_hash']==digest(isi) and
        protocol['inputs']==[dict(id=p['id'],stimulus_id='pulse'+str(i)) for i,p in enumerate(paths)] and
        protocol['stimulus_ids']==['pulse'+str(i) for i in range(4)] and protocol['origin_stimulus_id']=='pulse0','full_packet_protocol')
    need(report['classification_evaluated'] is report['portable_training_proof'] is False,
        'managed_interleaved_scope')
    presentations=[e for e in report['journal'] if e['kind']=='presentation'];valid=sum(c['valid'] for c in captures)
    need(valid==report['completed_observations']==len(presentations),'completed_observations_from_data')
    seen=set()
    for k,c in enumerate(captures):
        trial=c['trial'];need(trial not in seen,'unique_actual_train_trial');seen.add(trial)
        if c['valid']:
            need(k<len(presentations),'journal_entry_for_valid_probe');e=presentations[k];v=relative(c,c['input'])
            need((e['run_id'],e['trial_id'])==trial and e['purpose']==c['purpose'] and e['input_index']==c['input'] and
                e['epoch']==c['epoch'] and e['model_revision']==c['revision'] and e['raw_potential']==v[0] and
                close(e['arrival'],v[1]) and close(e['plateau_end'],v[2]),'journal_measured_from_primary_trace')
        else:need(k==n-1 and report['state']=='InvalidObservation' and not report['training_complete'],'terminal_negative_probe')
    if valid>=4:
        need(all(c['purpose']=='CapturingReferences' and c['input']==i and c['epoch']==0 for i,c in enumerate(captures[:4])),
            'separate_initial_four_reference_trials')
    position=-1;transitions=set();edits=0
    for e in report['journal']:
        if e['kind']=='presentation':position+=1;continue
        need(e['kind']=='candidate_measurement' and valid>=4 and 1<=position<n-1 and position not in transitions,'located_candidate_measurement')
        transitions.add(position);a,b,anchor=captures[position],captures[position+1],captures[position-1];i=e['input_index']
        need(type(i) is int and 0<=i<3 and a['purpose']=='MeasuringInput' and a['input']==i and
            anchor['purpose']=='MeasuringAnchor' and anchor['input']==3 and
            a['revision']==anchor['revision']==e['model_revision'] and a['epoch']==anchor['epoch']==e['epoch'],'fresh_same_revision_anchor')
        measured,fixed,reference=relative(a,i),relative(anchor,3),relative(captures[i],i)
        low,high=measured[1]-fixed[2],measured[2]-fixed[1];amplitude=measured[0]-reference[0]
        timing=max(abs(low),abs(high))<=.0001;within_amplitude=abs(amplitude)<=.01*abs(reference[0])
        need(e['raw_potential']==measured[0] and e['target_raw_potential']==reference[0] and e['amplitude_residual']==amplitude and
            close(e['timing_residual_low'],low) and close(e['timing_residual_high'],high) and
            e['within_timing'] is timing and e['within_amplitude'] is within_amplitude,'independent_candidate_residuals')
        changed=e['parameter_changed'];need(type(changed) is bool,'typed_edit_decision')
        if changed:
            need(not timing and 'delay_ticks' in e and type(e['delay_ticks']) is int and 1<=e['delay_ticks']<=12000 and
                'synapses' not in e and 'resistance' not in e,'only_delay_training_edit')
            # Native delay storage may use nextafter so floor(seconds*Hz)
            # equals the proposed integer. Preserve the observed binary64;
            # do not demand a second representation produced by division.
            need(math.floor(b['delays'][i]*20000)==e['delay_ticks'] and
                all(b['delays'][k]==a['delays'][k] for k in range(4) if k!=i),'actual_integer_delay_transaction')
            edits+=1
        else:need(b['delays']==a['delays'],'no_edit_preserves_exact_delay_bits')
        expected=candidate_revisions[position]
        need(b['epoch']==a['epoch']+int(changed) and e['resulting_revision']==expected and
            (expected!=a['revision']) is changed,'actual_own_transaction_before_foreign_adoptions')
        boundary(position+1,expected,b['revision'])
    for k,(a,b) in enumerate(zip(captures,captures[1:])):
        if k not in transitions:
            need(a['delays']==b['delays'] and a['epoch']==b['epoch'],'no_unjournalled_own_change')
            boundary(k+1,a['revision'],b['revision'])
    boundary(n,captures[-1]['revision'],report['current_model_revision'])
    need(report['model_epoch']==captures[-1]['epoch'],'terminal_own_epoch_preserved')
    if report['state']!='InvalidObservation':
        need(report['state'] in ('Exact','OutsideTolerance','BudgetExhausted') and valid==n and n>=8,'closed_managed_search')
        certificate=report.get('final_certificate');need(type(certificate) is dict,'fresh_final_certificate')
        finals=captures[-4:];need(all(c['purpose']=='FinalVerification' and c['input']==i for i,c in enumerate(finals)) and
            len({c['revision'] for c in finals})==len({c['trial'][0] for c in finals})==1 and
            certificate['model_revision']==finals[-1]['revision'] and certificate['model_epoch']==finals[-1]['epoch'] and
            certificate['reference_model_revision']==captures[0]['revision'] and certificate['reference_model_epoch']==0 and
            len(certificate['residuals'])==4,'fresh_complete_frozen_final_pass')
        fixed=relative(finals[-1],3);exact=True
        for i,r in enumerate(certificate['residuals']):
            measured,ref=relative(finals[i],i),relative(captures[i],i);low,high=measured[1]-fixed[2],measured[2]-fixed[1]
            amplitude=measured[0]-ref[0];tolerance=.01*abs(ref[0]);wa=abs(amplitude)<=tolerance;wt=max(abs(low),abs(high))<=.0001;exact=exact and wa and wt
            need(r['trial_id']==finals[i]['trial'][1] and r['input_id']==paths[i]['id'] and r['target_raw_potential']==ref[0] and
                r['measured_raw_potential']==measured[0] and r['amplitude_residual']==amplitude and r['amplitude_tolerance']==tolerance and
                close(r['timing_low'],low) and close(r['timing_high'],high) and r['within_amplitude'] is wa and r['within_timing'] is wt,
                'certificate_recomputed_from_primary_trace')
        current=certificate['model_revision']==report['current_model_revision']
        # The physical ledger and boundary(n,...) independently prove every adoption.
        if not current:
            need(any(t['actual']==n and t['before_revision']==certificate['model_revision']
                     and t['certificate_rewritten'] is False for t in report['peer_transitions']),
                 'stale_only_after_verified_terminal_adoption')
        need(certificate['exact'] is exact and (report['state']=='Exact') is exact and
             report['training_complete'] is (exact and current),'exact_measurement_and_current_certificate')
    else:
        exact=current=None
        need(report['training_complete'] is False,'invalid_cannot_be_trained')
    return dict(complete=True,state=report['state'],exact=report['training_complete'],
        measured_exact=exact,certificate_current=current,presentations=n,valid_observations=valid,delay_edits=edits,
        search_order_reimplemented=False,all_measured_delay_changes_and_terminal_residuals_checked=True)


def read_managed_interleaved_journal(stream,coordinator,rid,*,final_tree_sha256):
    ledger=audit_managed_peers(stream,coordinator,final_tree_sha256=final_tree_sha256)
    need(rid in stream.ids,'actual_interleaved_journal_receiver')
    row=next(r for r in coordinator['cohort']['sessions'] if r['receiver_id']==rid)
    report=row['training'];captures=stream.captures[rid]
    target=next(t for t in stream.targets if t['receiver_id']==rid)
    candidates={};position=4*len(stream.ids);own_count={r:4 for r in stream.ids}
    for step in coordinator['private_steps']:
        actor=step['receiver_id'];size=step['actual_actor_presentations'];begin=own_count[actor]
        after=stream.global_captures[position+size]['tree_sha256'] if position+size<len(stream.global_captures) else final_tree_sha256
        if actor==rid:
            descriptor=copy.deepcopy(stream.initial_descriptors[rid]);descriptor['tree_sha256']=after
            for k,c in enumerate(captures[begin:begin+size],start=begin):
                if c['purpose']=='MeasuringInput':candidates[k]=digest(descriptor)
        position+=size;own_count[actor]+=size
    adoptions={}
    for value in report['peer_transitions']:adoptions.setdefault(value['actual'],[]).append(value)
    used=set()
    def boundary(count,before,after):
        need(count not in used,'each_own_capture_boundary_read_once');used.add(count)
        current=before
        for value in adoptions.get(count,[]):
            need(value['before_revision']==current,'foreign_revision_chain_starts_after_own_transaction')
            current=value['after_revision']
        need(current==after,'all_and_only_verified_foreign_revision_changes')
    value=_numeric_journal(report,captures,stream.training_paths(rid) if getattr(stream,'r2_ports',False) else ordered_paths(stream.ids,rid),target,boundary,candidates)
    need(used==set(range(1,len(captures)+1)) and set(adoptions)<=used,'all_actual_adoptions_consumed')
    own=next(r for r in ledger['receivers'] if r['receiver_id']==rid)
    need(value['delay_edits']==own['own_delay_edits'],'numeric_journal_edits_match_complete_physical_timeline')
    return dict(**value,peer_adoptions_read=own['peer_adoptions'],physical_peer_ledger_read=True,
        certificate_rebased=False,private_receipt_content_read=False,joint_Cal_export_read=False,
        scientific_TrainCal_accepted=False,Native_executed=False)
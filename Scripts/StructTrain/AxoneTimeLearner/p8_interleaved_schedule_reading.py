"""Independent managed interleaving journal checks, without dense acceptance.

Windows are the complete ordered primary Train JSON inventory, never a filtered
projection. The caller must additionally read dense waveforms, transactions,
peer revisions, certificates, joint/Cal/export and archive provenance. This
module alone grants neither full TrainCal acceptance nor execution authority.
"""
from collections import Counter
import re


def need(value,reason):
    if not value:raise ValueError('p8_interleaved_schedule_'+reason)


def audit_managed_schedule(report,windows,targets):
    ids=[t['receiver_id'] for t in targets];count=len(ids)
    need(1<=count<=16 and len(set(ids))==count,'ordered_unique_receiver_roster')
    need(report['kind']=='axone_arbor_interleaved_training' and report['schema_version']==1 and
        report['phase']=='Complete' and report['stage']=='FreshJointReadout' and report['reason']=='' and
        report['receiver_training_count']==report['all_physical_receivers']==report['initialized_sessions']==count,
        'completed_native_interleaved_scope')
    for key in ('original_reference_barrier_complete','training_helpers_removed','training_complete',
        'fresh_joint_pattern_readouts_complete','independent_Cal_Test_required'):
        need(report[key] is True,'required_'+key)
    for key in ('recovery_required','sessions_restarted','references_recaptured','source_packet_split',
        'shared_plasticity','classifier_accepted','full_P8_accepted'):
        need(report[key] is False,'forbidden_'+key)
    need(report['physical_steps_performed_by_coordinator']==0,'no_hidden_coordinator_simulation')
    need(type(windows) is list and 4*count<len(windows)<=128*count and
        len(report['presentations'])==len(windows),'complete_bounded_global_journal')
    seen=set();actors=[]
    for ordinal,(value,saved) in enumerate(zip(windows,report['presentations'])):
        rid=value['receiver_id'];need(rid in ids,'known_actor')
        observation=value['evidence']['observation'];spec=observation['specification']
        trial=(spec['run_id'],spec['trial_id']);need(trial not in seen,'unique_actual_trial');seen.add(trial)
        need(value['capture_complete'] is True and type(value['packet_preserved']) is bool and
            type(observation['valid']) is bool,'complete_typed_window')
        expected=dict(receiver_id=rid,purpose=value['purpose'],run_id=trial[0],trial_id=trial[1],
            capture_complete=True,packet_preserved=value['packet_preserved'],observation_valid=observation['valid'],
            before_reference_barrier=ordinal<4*count)
        need(saved==expected,'coordinator_matches_every_primary_window')
        if ordinal<4*count:
            need(rid==ids[ordinal%count] and value['purpose']=='CapturingReferences' and
                value['input_index']==ordinal//count,'original_reference_round_robin')
        else:need(value['purpose']!='CapturingReferences','no_reference_recapture')
        actors.append(rid)
    steps=report['private_steps'];need(type(steps) is list and steps,'actual_private_steps')
    need(report['closed_training_cohort']['verified_private_steps']==steps and
        report['cohort']['verified_private_steps']==steps,'same_before_and_after_detachment_steps')
    position=4*count;step_actors=[]
    for ordinal,step in enumerate(steps):
        rid=step['receiver_id'];size=step['actual_actor_presentations']
        need(step['kind']=='axone_validated_private_peer_step' and step['schema_version']==1 and
            step['step_serial']==str(ordinal+1) and rid in ids and type(size) is int and size in (2,4,6),
            'typed_serialized_managed_safe_step')
        block=windows[position:position+size]
        need(len(block)==size and all(v['receiver_id']==rid for v in block),'private_step_cannot_switch_actor')
        grammar=[(v['purpose'],v['input_index']) for v in block]
        pair=[('MeasuringAnchor',3),('MeasuringInput',block[1]['input_index'])] if size in (2,6) else []
        if pair:need(type(pair[1][1]) is int and 0<=pair[1][1]<3,'measured_private_input')
        final=[('FinalVerification',i) for i in range(4)]
        need(grammar==(pair if size==2 else final if size==4 else pair+final),'anchor_pair_and_final_pass_are_indivisible')
        need(step['peer_transitions_applied']==count-1 and step['whole_retained_context_verified'] is True and
            type(step['tree_changed']) is bool and step['receiving_bank_changed'] is False,'complete_private_peer_scope')
        for key in ('references_recaptured','peer_algorithms_restarted','fractional_delays_reinitialized',
            'source_packet_split','shared_edit_authorized','native_execution_attested'):
            need(step[key] is False,'private_step_forbidden_'+key)
        position+=size;step_actors.append(rid)
    need(position==len(windows),'all_post_reference_windows_partitioned_once')
    remaining=Counter(step_actors);cursor=0
    for rid in step_actors:
        wanted=next(ids[(cursor+i)%count] for i in range(count) if remaining[ids[(cursor+i)%count]])
        need(rid==wanted,'round_robin_among_receivers_with_remaining_steps')
        remaining[rid]-=1;cursor=(ids.index(rid)+1)%count
    selections=report['source_packet_selections']
    expected_actors=ids+actors[:4*count]+step_actors+ids
    need(len(selections)==len(expected_actors),'all_initial_reference_step_and_joint_packet_selections')
    by_id={t['receiver_id']:t['original_row']['isi_s'] for t in targets};previous=by_id[ids[0]]
    for ordinal,(row,rid) in enumerate(zip(selections,expected_actors)):
        isi=by_id[rid];changed=isi!=previous
        need(row['receiver_id']==rid and row['source_isi_s']==isi and
            row['selection_boundary']==('SessionInitialization' if ordinal<count else 'ClosedPresentation') and
            row['matrix_changed'] is changed and row['source_rebuilt'] is changed and row['source_ready'] is True and
            row['only_declared_matrix_data_changed'] is True and row['physical_steps']==0,'exact_whole_packet_selection')
        a,b=row['before_model_sha256'],row['after_model_sha256']
        need(type(a) is type(b) is str and re.fullmatch('[0-9a-f]{64}',a) and re.fullmatch('[0-9a-f]{64}',b) and
            ((a!=b) is changed),'packet_identity_change_matches_actual_matrix_change')
        previous=isi
    joint=report['joint_readouts']
    need(len(joint)==count and [r['packet_receiver_id'] for r in joint]==ids and
        all(r['samples']==30001 and r['observed_receivers']==count and r['capture_complete'] is True and
            r['classifier_accepted'] is False for r in joint),'complete_fresh_joint_metadata')
    return dict(complete=True,receivers=count,primary_training_windows=len(windows),reference_windows=4*count,
        private_steps=len(steps),packet_selections=len(selections),schedule_journal_read=True,
        dense_samples_read=False,peer_revision_semantics_read=False,scientific_TrainCal_accepted=False,
        Native_executed=False)
"""Reconstruct managed peer revisions from the complete physical timeline.

Caller first verifies all dense windows, owned tree domains and the global
schedule. No report-provided tree hash is accepted as a substitute for that
physical stream. Managed search residuals/receipts and joint/Cal/export remain
separate mandatory checks; this ledger cannot issue full TrainCal acceptance.
"""
import copy
from Scripts.StructTrain.TimeLearner.model_identity import canonical_model_sha256 as digest


def need(value,reason):
    if not value:raise ValueError('p8_interleaved_peer_'+reason)


def audit_managed_peers(stream,report,*,final_tree_sha256):
    need(stream.schedule_profile=='current_interleaved_managed_v1','explicit_physical_interleaved_profile')
    ids=stream.ids;timeline=stream.global_captures;count=len(ids)
    need(1<=count<=16 and set(stream.initial_descriptors)==set(ids) and
        len(timeline)==len(stream.sequence) and len(timeline)>4*count,'complete_physical_roster_and_timeline')
    for ordinal,row in enumerate(timeline):
        need(row['ordinal']==ordinal and row['receiver_id']==stream.sequence[ordinal],'ordered_physical_capture')
    cohort=report['cohort'];sessions=cohort['sessions']
    need(cohort['attached'] is False and cohort['controllers_remaining']==cohort['helpers_remaining']==0 and
        [row['receiver_id'] for row in sessions]==ids,'all_actual_closed_training_sessions')
    training={}
    for row in sessions:
        need(row['stage']=='before_detach' and row['presentation_open'] is row['private_mutation_open'] is
            row['private_mutation_recovery_required'] is row['classifier_accepted'] is False,'closed_session_without_recovery')
        value=row['training'];rid=row['receiver_id']
        need(value['kind']=='axone_managed_training_attempt' and value['schema_version']==1 and
            value['state'] in ('Exact','OutsideTolerance','BudgetExhausted'),'closed_managed_session')
        training[rid]=value
    def revision(rid,tree):
        descriptor=copy.deepcopy(stream.initial_descriptors[rid]);descriptor['tree_sha256']=tree
        return digest(descriptor)
    tree=timeline[0]['tree_sha256'];initial_tree=tree
    current={rid:revision(rid,tree) for rid in ids};epochs={rid:0 for rid in ids};totals={rid:0 for rid in ids}
    peer_serial={rid:0 for rid in ids};capture_serial={rid:0 for rid in ids};measured_edits={rid:0 for rid in ids}
    def window(row,expected_epoch):
        rid=row['receiver_id'];index=capture_serial[rid]
        need(index<len(stream.captures[rid]),'actual_capture_for_every_global_window')
        value=stream.captures[rid][index]
        need(value['valid'] is True and row['own_epoch']==value['epoch']==expected_epoch and
            row['revision']==value['revision']==revision(rid,row['tree_sha256']),'physical_revision_and_own_epoch')
        totals[rid]+=1;capture_serial[rid]+=1
    for ordinal,row in enumerate(timeline[:4*count]):
        rid=ids[ordinal%count]
        need(row['receiver_id']==rid and row['tree_sha256']==initial_tree and
            stream.captures[rid][ordinal//count]['purpose']=='CapturingReferences','unchanged_original_reference_barrier')
        window(row,0)
    position=4*count
    for serial,step in enumerate(report['private_steps']):
        actor=step['receiver_id'];size=step['actual_actor_presentations']
        need(actor in ids and type(size) is int and size in (2,4,6) and step['step_serial']==str(serial+1),
            'actual_ordered_managed_step')
        block=timeline[position:position+size]
        need(len(block)==size and all(row['receiver_id']==actor for row in block) and
            block[0]['tree_sha256']==tree and block[0]['revision']==current[actor],'safe_step_starts_at_current_revision')
        last=tree;changes=0
        for row in block:
            if row['tree_sha256']!=last:changes+=1
            window(row,epochs[actor]+changes);last=row['tree_sha256']
        after=timeline[position+size]['tree_sha256'] if position+size<len(timeline) else final_tree_sha256
        changes+=int(after!=last)
        need(changes<=1 and type(step['tree_changed']) is bool and step['tree_changed'] is bool(changes) and
            step['receiving_bank_changed'] is False and step['peer_transitions_applied']==count-1,
            'physical_step_changes_match_owned_epoch_not_peer_epochs')
        epochs[actor]+=changes;measured_edits[actor]+=changes;current[actor]=revision(actor,after)
        for peer in ids:
            if peer==actor:continue
            rows=training[peer]['peer_transitions'];index=peer_serial[peer]
            need(index<len(rows),'one_transition_for_every_foreign_step_including_noop')
            expected=dict(before_revision=current[peer],after_revision=revision(peer,after),own_epoch=epochs[peer],
                requested=totals[peer],actual=totals[peer],completed=totals[peer],
                references_recaptured=False,search_restarted=False,certificate_rewritten=False)
            need(rows[index]==expected,'exact_physical_peer_adoption_preserves_own_algorithm_history')
            peer_serial[peer]+=1;current[peer]=expected['after_revision']
        position+=size;tree=after
    need(position==len(timeline) and tree==final_tree_sha256,'all_physical_steps_reach_verified_final_tree')
    results=[]
    for rid in ids:
        value=training[rid];captures=stream.captures[rid]
        need(capture_serial[rid]==len(captures)==totals[rid] and
            peer_serial[rid]==len(value['peer_transitions']) and value['model_epoch']==epochs[rid] and
            value['current_model_revision']==current[rid] and
            value['requested_presentations']==value['actual_presentations']==value['completed_observations']==totals[rid],
            'complete_terminal_algorithm_revision_and_counts')
        final=captures[-4:];certificate=value['final_certificate']
        need(len(final)==4 and all(c['purpose']=='FinalVerification' and c['input']==i for i,c in enumerate(final)) and
            len({c['revision'] for c in final})==len({c['epoch'] for c in final})==1 and
            certificate['model_revision']==final[-1]['revision'] and certificate['model_epoch']==final[-1]['epoch'] and
            certificate['reference_model_revision']==captures[0]['revision'] and certificate['reference_model_epoch']==0,
            'peer_adoption_does_not_rewrite_frozen_certificate_or_original_references')
        results.append(dict(receiver_id=rid,presentations=totals[rid],own_delay_edits=measured_edits[rid],
            final_epoch=epochs[rid],peer_adoptions=peer_serial[rid],final_model_revision=current[rid],
            certificate_model_revision=certificate['model_revision'],original_reference_revision=captures[0]['revision']))
    return dict(complete=True,receivers=results,total_peer_adoptions=sum(peer_serial.values()),
        physical_revision_timeline_read=True,own_epochs_and_counts_preserved=True,
        frozen_certificate_revision_anchors_preserved=True,managed_residuals_and_receipts_read=False,
        scientific_TrainCal_accepted=False,Native_executed=False)
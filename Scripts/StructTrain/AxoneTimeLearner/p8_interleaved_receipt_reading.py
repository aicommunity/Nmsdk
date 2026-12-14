"""Read serialized managed delay receipts against physical/journal evidence.

The fixed scientific body rewinds each 30001-sample window at 20kHz. Rdk
UTime uses microseconds, so both a closed mutation and adoption occur at
1500050. Serialized receipts are not independent authority for Native
execution; the caller must separately attest the actual archive/runtime.
"""
from p8_interleaved_managed_journal import read_managed_interleaved_journal


def need(value,reason):
    if not value:raise ValueError('p8_interleaved_receipt_'+reason)


def audit_managed_private_receipts(stream,coordinator,*,final_tree_sha256):
    numeric=[read_managed_interleaved_journal(stream,coordinator,rid,final_tree_sha256=final_tree_sha256) for rid in stream.ids]
    sessions={row['receiver_id']:row for row in coordinator['cohort']['sessions']}
    receipts={rid:[] for rid in stream.ids};position=4*len(stream.ids)
    for serial,step in enumerate(coordinator['private_steps']):
        actor=step['receiver_id'];size=step['actual_actor_presentations'];block=stream.global_captures[position:position+size]
        need(len(block)==size and step['physical_clock_at_adoption']=='1500050','actual_fixed_window_closed_adoption_clock')
        before=block[0]['tree_sha256']
        after=stream.global_captures[position+size]['tree_sha256'] if position+size<len(stream.global_captures) else final_tree_sha256
        changed=before!=after
        need(step['tree_changed'] is changed and step['receiving_bank_changed'] is False,'physical_private_tree_domain')
        rows=step['private_receipts'];need(type(rows) is list and len(rows)==int(changed),'exact_receipt_count_for_actual_managed_edit')
        if changed:
            training=sessions[actor]['training'];run=stream.captures[actor][0]['trial'][0]
            need(training['run_id']==run,'original_controller_session_run')
            receiver=stream.initial_descriptors[actor]['receiver_sha256']
            expected=dict(kind='axone_committed_private_mutation_receipt',schema_version=1,
                transaction='terminal_delays',committed=True,run_id=run,session_serial='1',sequence=str(len(receipts[actor])+1),
                physical_clock='1500050',frequency=20000,controller_version=2,before_tree=before,after_tree=after,
                before_receiver=receiver,after_receiver=receiver,physical_parameters_changed=True,
                peer_adoption_authorized=False,native_execution_attested=False)
            need(rows[0]==expected,'exact_serialized_committed_receipt_and_physical_images')
            receipts[actor].append(rows[0])
        position+=size
    need(position==len(stream.global_captures),'all_actual_step_receipts_read')
    results=[]
    for rid,value in zip(stream.ids,numeric):
        need(sessions[rid]['private_mutation_receipts']==receipts[rid] and
            len(receipts[rid])==value['delay_edits'],'whole_controller_receipt_history_matches_measured_edits')
        results.append(dict(receiver_id=rid,receipts=len(receipts[rid]),numeric_journal=value))
    return dict(complete=True,receivers=results,total_receipts=sum(len(v) for v in receipts.values()),
        serialized_private_receipt_content_read=True,physical_images_and_numeric_journals_read=True,
        Native_execution_attested_by_receipts=False,joint_Cal_export_read=False,scientific_TrainCal_accepted=False,
        Native_executed=False)
"""Source-bound metadata ledger for all 640 conditions; no DATA decoder.

This verifies compact publications against their package indexes. It neither
repeats full scientific audits nor treats a queue label as scientific evidence.
Live states are explicitly a queue snapshot, not an attestation of live handles.
"""
from collections import Counter
import argparse
import hashlib
import json
from pathlib import Path

from .dendr_condition_requests import load_matrix,PREFIX
from .dendr_global_lock_readiness import coverage
from .external_archive import resolve
from .native_evidence import load,require


def index_join(index,member,reference):
    require(index['members'].get(member)==dict(bytes=reference['bytes'],sha256=reference['sha256']),
        'condition_ledger_result_index_mismatch')


def compact(reference,context):
    require(0<reference['bytes']<=4*1024**2,'condition_ledger_compact_metadata_ceiling')
    return load(resolve(reference,context))


def closed(context,descriptor):
    published=context.checked()/'runs'/descriptor['job_id']
    ref=load(published/'scientific-result.json.archive.json')
    require(ref==descriptor['result_reference'],'condition_ledger_queue_reference_mismatch')
    result=compact(ref,context);terminal_ref=load(published/'terminal.json.archive.json')
    end=compact(terminal_ref,context)
    require(end['execution']=='completed' and end['validity']=='valid' and
        end['condition_id']==result['condition_id']==descriptor['condition_id'] and
        result['frequency_hz']==descriptor['frequency_hz'],'condition_ledger_identity_or_terminal')
    if 'frequency_hz' in end:
        require(end['frequency_hz']==result['frequency_hz'],'condition_ledger_terminal_frequency_mismatch')
    else:
        require(descriptor['phase']=='Cal' and descriptor['job_id']=='calibration-classic-ns-c1000pf-f2000-20261210-a1' and
            end['kind']=='dendr_timelearner2_Cal_phase_terminal','condition_ledger_unknown_legacy_terminal')
    publication=end['publication'];v=publication['packing']['verification'];restored=publication['restoration']
    require(v['all_original_bytes_verified'] is True and restored['source_archive_modified'] is False and
        restored['archive_members_verified']==v['files'],'condition_ledger_publication_not_restored')
    index=compact(publication['references']['bundle/bundle.json'],context)
    index_join(index,'controller/result.json',ref)
    require(result['physical_windows']==descriptor['result']['physical_windows'],'condition_ledger_queue_windows_mismatch')
    row=dict(job_id=descriptor['job_id'],worker_host=descriptor['worker_host'],state='complete',
        frequency_hz=result['frequency_hz'],result_reference=ref,terminal_reference=terminal_ref,
        index_reference=publication['references']['bundle/bundle.json'],physical_windows=result['physical_windows'],
        replica_status_at_queue_snapshot=descriptor.get('replication'),metadata_index_join_checked=True)
    if descriptor['phase']=='Train':
        roles={'dendr_timelearner2_resource_pilot_result':False,'dendr_timelearner2_condition_Train_result':False,
            'dendr_timelearner2_frequency_control_result':True,'dendr_timelearner2_condition_frequency_control_result':True}
        require(end['kind'] in roles and roles[end['kind']]==descriptor['conditional_frequency_control'],
            'condition_ledger_terminal_frequency_role')
        if 'conditional_frequency_control' in result:
            require(result['conditional_frequency_control']==descriptor['conditional_frequency_control'],
                'condition_ledger_measurement_frequency_role')
        else:
            require(result['kind']=='dendr_timelearner2_resource_pilot_measurements' and result['schema_version']==1 and
                end['kind']=='dendr_timelearner2_resource_pilot_result','condition_ledger_unknown_legacy_frequency_role')
        require(result['kind'] in ('dendr_timelearner2_resource_pilot_measurements','dendr_timelearner2_condition_measurements') and
            result['scientific_trains']==1 and result['full_source_join_verified'] is True and
            result['native_execution_attested_separately'] is True and result['frequency_decision_before_cal_or_test'] is True and
            result['calibration_or_test_executed'] is False and
            result['physical_windows']==result['native_training_windows']+result['final_windows'],
            'condition_ledger_Train_contract_mismatch')
        for field in ('native_training_outcome','native_stop_reason','native_training_windows','final_windows','postrestore_status',
            'study_converged','original_criterion_satisfied_after_restoration','frequency_control_20000_eligible',
            'actual_model_revision','primary_result'):
            row[field]=result.get(field)
        row['full_source_join_reported_by_producer']=True
        row['Native_wall_seconds']=sum(n['wall_seconds'] for n in result['native_resources'])
    else:
        require(result['kind']=='dendr_timelearner2_Cal_result' and result['scientific_trains']==0 and
            result['Test_launched'] is False and result['original_Train_changed'] is False and
            result['physical_windows'] in (17,51) and (not result['calibration_success'] or
            (result['physical_windows']==51 and result['threshold_proposal_status']=='candidate')),
            'condition_ledger_Cal_contract_mismatch')
        for field in ('calibration_success','threshold_proposal_status','selected_model_revision','selected_threshold',
            'primary_training_result','source_training_converged'):
            row[field]=result[field]
    return row


def select_attempts(context,descriptors):
    """Keep every failed predecessor; select only an authorized retry chain."""
    if len(descriptors)==1:return descriptors[0],[]
    from .dendr_technical_train_retry import validate
    by_id={d['job_id']:d for d in descriptors};require(len(by_id)==len(descriptors),'condition_ledger_duplicate_job')
    successors={}
    for d in descriptors:
        incoming=context.checked()/'incoming'/d['job_id'];q=load(incoming/'request.json')
        if q.get('technical_retry') is not True:continue
        require(hashlib.sha256((incoming/'request.json').read_bytes()).hexdigest()==d['request_sha256'],
            'condition_ledger_retry_request_changed')
        a=validate(incoming,q,context);previous=a['previous_job']
        require(previous in by_id and by_id[previous]['state']=='failed' and previous not in successors,
            'condition_ledger_retry_previous_not_unique_failed_attempt')
        successors[previous]=d['job_id']
    roots=set(by_id)-set(successors.values());require(len(roots)==1,'condition_ledger_unrelated_duplicate_Train')
    current=roots.pop();history=[];seen=set()
    while current in successors:
        require(current not in seen,'condition_ledger_retry_cycle');seen.add(current)
        old=by_id[current];history.append(dict(job_id=current,state=old['state'],failure=old.get('failure')))
        current=successors[current]
    require(len(seen)+1==len(descriptors),'condition_ledger_disconnected_retry_chain')
    return by_id[current],history

def build(sdk,context,state):
    matrix=load_matrix(sdk);conditions={c['id']:c for c in matrix};trains={};cals={}
    index_path=Path(sdk)/PREFIX/'method-matrix-source-v1/index.json';index_raw=index_path.read_bytes()
    grouped={}
    for d in state['jobs'].values():grouped.setdefault((d['phase'],d['condition_id'],d['frequency_hz']),[]).append(d)
    for (group_phase,_,_),descriptors in grouped.items():
        if group_phase=='Train':descriptor,previous_attempts=select_attempts(context,descriptors)
        else:
            require(len(descriptors)==1,'condition_ledger_duplicate_frequency_phase');descriptor=descriptors[0];previous_attempts=[]
        identity=descriptor['condition_id'];require(identity in conditions,'condition_ledger_foreign_condition')
        phase=descriptor['phase'];require(phase in ('Train','Cal'),'condition_ledger_unknown_phase')
        key=(identity,descriptor['frequency_hz']);target=trains if phase=='Train' else cals
        require(key not in target,'condition_ledger_duplicate_frequency_phase')
        primary=2000 if conditions[identity]['receiver_capacity_f']==1e-9 else 20000
        require(descriptor['conditional_frequency_control']==(descriptor['frequency_hz']!=primary) and
            (descriptor['frequency_hz']==primary or primary==2000 and descriptor['frequency_hz']==20000),
            'condition_ledger_frequency_role_mismatch')
        target[key]=closed(context,descriptor) if descriptor['state']=='complete' else dict(
            job_id=descriptor['job_id'],worker_host=descriptor['worker_host'],frequency_hz=descriptor['frequency_hz'],
            state=descriptor['state'],failure=descriptor.get('failure'),live_handle_rechecked_here=False)
        if previous_attempts:target[key]['technical_previous_attempts']=previous_attempts
    rows=[]
    for identity,condition in conditions.items():
        primary=2000 if condition['receiver_capacity_f']==1e-9 else 20000;realizations=[]
        for frequency in (primary,20000) if primary==2000 else (primary,):
            key=(identity,frequency);train=trains.get(key);cal=cals.get(key)
            if train is None and cal is None and frequency!=primary:continue
            if train and train['state']=='complete':
                require(train['physical_windows']<=condition['training']['physical_packet_limit'],'condition_ledger_Train_budget_exceeded')
                if frequency!=primary:
                    base=trains.get((identity,primary))
                    require(base and base['state']=='complete' and base['frequency_control_20000_eligible'] is True and
                        train['primary_result']==base['result_reference'],'condition_ledger_control_primary_join')
            if cal and cal['state']=='complete':
                require(train and train['state']=='complete' and cal['primary_training_result']==train['result_reference'] and
                    cal['source_training_converged']==train['study_converged'],'condition_ledger_Train_Cal_join')
            realizations.append(dict(frequency_hz=frequency,conditional_frequency_control=frequency!=primary,
                Train=train or dict(state='not_scheduled'),Cal=cal or dict(state='not_scheduled')))
        rows.append(dict(condition_id=identity,method=condition['method'],normalization=condition['normalization'],
            nominal_span_ms=condition['nominal_span_ms'],receiver_capacity_f=condition['receiver_capacity_f'],
            initial_state_kind=condition['initial_state']['kind'],variant=condition['variant'],
            physical_packet_limit=condition['training']['physical_packet_limit'],primary_frequency_hz=primary,realizations=realizations))
    complete=lambda values:[r for r in values if r['state']=='complete']
    primary_rows=[r['realizations'][0]['Train'] for r in rows];complete_primary=complete(primary_rows)
    control_rows=[r for row in rows for r in row['realizations'] if r['conditional_frequency_control']]
    complete_controls=complete([r['Train'] for r in control_rows]);complete_cal=complete(cals.values())
    readiness=coverage(matrix,[dict(condition_id=identity,frequency_hz=frequency) for (identity,frequency),r in cals.items() if r['state']=='complete'])
    return dict(kind='dendr_timelearner2_all_condition_metadata_ledger',schema_version=1,
        method_matrix_index=dict(bytes=len(index_raw),sha256=hashlib.sha256(index_raw).hexdigest()),
        archive_id=context.archive_id,study_id=context.study_id,
        queue_recorded_unix=state['recorded_unix'],declared_conditions=640,conditions=rows,
        completed_primary_Train=len(complete_primary),remaining_primary_Train=640-len(complete_primary),
        primary_Train_queue_states=dict(Counter(r['state'] for r in primary_rows)),
        primary_native_outcomes=dict(Counter(r['native_training_outcome'] for r in complete_primary)),
        completed_frequency_controls=len(complete_controls),completed_Cal=len(complete_cal),
        closed_primary_Train_windows=sum(r['physical_windows'] for r in complete_primary),
        closed_frequency_control_Train_windows=sum(r['physical_windows'] for r in complete_controls),
        closed_Cal_windows=sum(r['physical_windows'] for r in complete_cal),
        study_converged_primary=sum(r['study_converged'] is True for r in complete_primary),
        calibrated_models=sum(r['calibration_success'] is True for r in complete_cal),
        global_lock_readiness=readiness,queue_errors=state['errors'],Test_launched=state['Test_launched'],
        metadata_index_joins_checked=True,full_scientific_DATA_reaudited_here=False,
        scientific_training_retry_history_exhaustively_recounted=False,live_handles_rechecked_here=False,
        Native_or_plot_calls=0,goal_complete=False)


if __name__=='__main__':
    from .dendr_study import contexts
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('sdk',type=Path)
    p.add_argument('configuration',type=Path);p.add_argument('queue_state',type=Path);p.add_argument('output',type=Path)
    a=p.parse_args();raw=a.queue_state.read_bytes()
    result=build(a.sdk,contexts(load(a.configuration))['primary'],json.loads(raw))
    result['queue_snapshot_sha256']=hashlib.sha256(raw).hexdigest()
    with a.output.open('xb') as stream:stream.write((json.dumps(result,indent=2,allow_nan=False)+'\n').encode())

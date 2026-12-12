"""Bind only the actual707 frozen Evaluation; no model, reserve or replay."""
import copy
from pathlib import Path
import sys
import traceback
sys.dont_write_bytecode=True
C=Path(r'C:\Projects\nmsdk-axone-control')
D=Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
OWN=C/'p8-peer708-source-01'
sys.path.insert(0,str(OWN))
import p8_peer_control_support as support
import p8_span480_evaluation as execution
import p8_server15_cohost_resources as host
P=support.read(OWN/'protocol.json')
support.need(P['kind']=='axone_P8_actual_frozen480_execution_binding' and P['node']=='AQUA3060' and
    P['Native_allowed'] is P['models_allowed'] is P['new_reservations_allowed'] is
    P['first_claim_consumption_allowed'] is False,'read_only_actual_execution_binding')
ctx=support.PeerControl(708,Path(__file__),P,source_files=12)
PRIMARY=execution.PRIMARY
RAW='Docs/StructTrain/AxoneTimeLearner/Attempts/p8-evaluation707-startup/'
SOURCE='b43baaef28baed536bd40d9fb7aa764a72a7832e'


def claim_semantics(first,row,gate,owner):
    support.need(first['kind']=='axone_P8_frozen480_first_physical_claim' and first['schema_version']==1 and
        first['physical_execution_sha256']==execution.KEY and first['case_id']==execution.CASE and
        first['attempt_id']==execution.ATTEMPT and first['execution_node']=='AQUA3060' and
        first['producer_root']==SOURCE and first['producer_bin']==P['producer707_bin'] and
        first['runtime_fingerprint']==execution.FP,'actual707_first_claim_condition')
    support.need(first['Train_allowed'] is first['Cal_allowed'] is first['automatic_native_retry_allowed'] is False,
        'no_training_or_retry')
    support.need(first['original_coordinator']['identity']==owner and
        first['data_inputs']==gate['data_inputs'] and first['original_parent_inputs']==row['data_inputs'] and
        first['capacity_admission']==row['central_capacity_admission'] and
        first['accepted_parent_scope']==row['accepted_parent_scope'],'exact_original_owner_and_inputs')
    return True


def worker():
    value=dict(complete=False,models_executed=False,Native_executed=False,new_reservations_created=False,
        first_claim_consumed_by_this_binding=False,scientific_reading_attested=False,full_P8_accepted=False)
    try:
        own,_=ctx.declaration();old=C/'p8-peer707-source-01'
        records={}
        # Independently pinned startup bytes remain distinct from current live
        # observations; the snapshot is never treated as proof of liveness.
        for name in ('runtime.json','accepted-admission.json','first-native-claim.json','gate-specification.json',
            'resource-preflight.json','wrapper-resource-preflight.json','parent-archive-preflight.json',
            'owned-job/request.json','owned-job/owned-process.json','owned-job/limits-before-exec.json',
            'native-gate/process/request.json','native-gate/process/owned-process.json','native-gate/process/limits-before-exec.json',
            'execution-context/source.json','execution-context/protocol.json','execution-context/source-packet-verification.json'):
            support.need((PRIMARY/name).read_bytes()==ctx.blob(ctx.receiver/'Bin',own['bin_commit'],RAW+name),
                'exact_Git_pinned_startup_'+name)
            records[name]=support.record(PRIMARY/name)
        source=support.read(old/'source.json')
        support.need((old/'source.json').read_bytes()==(PRIMARY/'execution-context/source.json').read_bytes() and
            (old/'protocol.json').read_bytes()==(PRIMARY/'execution-context/protocol.json').read_bytes() and
            source['root_commit']==SOURCE and source['bin_commit']==P['producer707_bin'] and len(source['files'])==11,
            'exact_actual707_descriptor_and_policy')
        support.need((old/'protocol.json').read_bytes()==ctx.blob(ctx.receiver/'Bin',own['bin_commit'],source['policy_workspace_path']),
            'actual707_policy_Git_bytes')
        source_records=[]
        for row in source['files']:
            raw=ctx.blob(ctx.receiver,own['root_commit'],row['workspace_path'])
            support.need((old/row['name']).read_bytes()==(PRIMARY/'execution-context'/row['name']).read_bytes()==raw and
                support.record(old/row['name'])=={k:row[k] for k in ('bytes','sha256')},'all11_actual707_Git_source_bytes')
            source_records.append(row)
        support.need(support.record(source['entry_record']['path'])==
            {k:source['entry_record'][k] for k in ('bytes','sha256')},'actual_unchanged707_entry')
        row=support.read(PRIMARY/'accepted-admission.json');execution.semantics(row)
        gate=support.read(PRIMARY/'gate-specification.json');first=support.read(PRIMARY/'first-native-claim.json')
        owner=support.read(PRIMARY/'owned-job/owned-process.json')
        claim_semantics(first,row,gate,owner)
        central=Path(row['first_claim'])
        support.need(support.record(central)==support.record(PRIMARY/'first-native-claim.json') and
            first['original_gate_specification']==support.ref(PRIMARY/'gate-specification.json') and
            first['exact_admission']==support.ref(PRIMARY/'accepted-admission.json'),'one_unchanged_original_claim')
        support.need(gate['expected_test_ids']==[execution.ID] and gate['schema_version']==8 and
            gate['maximum_wall_seconds']==execution.NATIVE['maximum_wall_seconds'] and
            gate['process_limits']=={k:execution.NATIVE[k] for k in ('memory_bytes','maximum_processes')},'exact_scientific_gate')
        for staged,original in zip(gate['data_inputs'],row['data_inputs']):
            support.need(staged['name']==original['name'] and support.record(staged['path'])==
                support.record(original['path'])=={k:original[k] for k in ('bytes','sha256')},'exact_staged_and_original_frozen_input')
        observations=[]
        for directory,expected,limits in [(PRIMARY/'owned-job',P['owner'],execution.OWNER),
            (PRIMARY/'native-gate/process',P['native'],execution.NATIVE)]:
            observation=host.actor(directory,expected,limits)
            support.need(observation['state']=='running' and observation['named_Job_membership'] is True,
                'actual_current_original_process_and_Job')
            observations.append(dict(directory=str(directory),expected=expected,limits=limits,observation=observation))
        faults=[]
        for key,bad in [('physical_execution_sha256','0'*64),('producer_root','0'*40),('execution_node','MINIPC'),
            ('Train_allowed',True),('Cal_allowed',True),('automatic_native_retry_allowed',True),('data_inputs',[])]:
            changed=copy.deepcopy(first);changed[key]=bad
            try:claim_semantics(changed,row,gate,owner)
            except ValueError:faults.append(key)
            else:raise ValueError('bad_original707_claim_accepted_'+key)
        binding=dict(kind='axone_P8_frozen480_execution_binding',schema_version=1,
            producer_root=own['root_commit'],producer_bin=own['bin_commit'],scientific_producer_root=SOURCE,
            scientific_producer_bin=P['producer707_bin'],original_primary=str(PRIMARY),
            owner_control=str(C/'p8-peer707-aqua3060-01'),case=row,actors=observations,
            frozen_startup_records=records,actual_source_descriptor=source,actual_source_records=source_records,
            original_claim=support.ref(central),runtime_fingerprint=execution.FP,
            models_executed_by_binding=False,scientific_reading_attested=False,loaded_runtime_provenance_attested=False)
        support.save(ctx.out/'bindings.json',binding)
        value.update(complete=True,producer_root=own['root_commit'],producer_bin=own['bin_commit'],
            actors=observations,source_files_verified=11,startup_records_verified=len(records),
            claim_faults_rejected=faults,binding=support.ref(ctx.out/'bindings.json'))
    except Exception:value['error']=traceback.format_exc()
    value['finished']=True;support.save(ctx.out/'verification.json',value)
    return 0 if value['complete'] else 1


if __name__=='__main__':raise SystemExit(worker() if sys.argv[1:]==['--worker'] else ctx.run())

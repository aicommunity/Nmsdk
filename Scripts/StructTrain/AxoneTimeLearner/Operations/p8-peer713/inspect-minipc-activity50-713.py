"""Inspect two unstarted activity50 cases from MINIPC's actual User session."""
import json
from pathlib import Path
import shutil
import sys
import traceback
sys.dont_write_bytecode=True
C=Path(r'C:\Projects\nmsdk-axone-control')
OWN=C/'p8-peer713-source-01'
sys.path.insert(0,str(OWN))
import p8_peer_control_support as support
import p8_activity_case_execution as execution
import p8_local_cohort_dispatch as peer
P=support.read(OWN/'protocol.json')
support.need(P['kind']=='axone_P8_MINIPC_activity50_inspection' and P['node']=='MINIPC' and
    all(P[k] is False for k in ('Native_allowed','models_allowed','new_reservations_allowed',
        'claims_change_allowed','scientific_dispatch_admitted')),'inspection_only_no_execution_authority')
ctx=support.PeerControl(713,Path(__file__),P,source_files=10)
RAW='Docs/StructTrain/AxoneTimeLearner/Attempts/p8-activity50-central712/'
BASE='Configs/SpikeSamples/StructTrain/AxoneTimeLearner/P8/'


def worker():
    value=dict(complete=False,models_executed=False,Native_executed=False,new_reservations_created=False,
        claims_changed=False,scientific_dispatch_admitted=False,full_P8_accepted=False)
    try:
        own,_=ctx.declaration();root=peer.shared(support,ctx.node)
        central=root/'Reviews/p8-activity50-central712-closed-01'
        for name in ('verification.json','owner.json'):
            support.need((central/name).read_bytes()==ctx.blob(ctx.receiver/'Bin',own['bin_commit'],RAW+name),
                'exact_Git_and_shared_closed712_readback')
        proof=support.read(central/'verification.json')
        support.need(proof['complete'] is proof['pair_physics_and_inputs_identical'] is True and
            proof['Native_executed'] is proof['models_executed'] is proof['new_reservations_created'] is proof['claims_changed'] is False and
            proof['execution_node']=='MINIPC' and len(proof['cases'])==2 and len(proof['actual_metadata_faults_rejected'])==6 and
            support.natural(support.read(central/'owner.json')),'actual_closed_central_two_unstarted_cases')
        checked=[]
        for r in proof['cases']:
            a=r['admission'];row=r['queue_row']
            source_raw=ctx.blob(ctx.receiver/'Bin',own['bin_commit'],row['source']['workspace_path'])
            configuration_raw=ctx.blob(ctx.receiver/'Bin',own['bin_commit'],a['generated_config_workspace_path'])
            execution.validate_case(row,source_raw,configuration_raw,a,node='MINIPC')
            ticket=peer.mapped(root,a['capacity_ticket']['path']);claim=peer.mapped(root,a['first_claim'])
            receiver=peer.mapped(root,a['receiver_reference']['path'])
            support.need(support.record(ticket)=={k:a['capacity_ticket'][k] for k in ('bytes','sha256')} and
                support.read(ticket)==a['central_capacity_admission']['ticket']==r['actual_active_admission']['ticket'] and
                r['allocation_state']=='reserved' and not claim.parent.exists(),'same_central_ticket_and_absent_physical_claim')
            support.need(support.record(receiver)=={k:a['receiver_reference'][k] for k in ('bytes','sha256')},'exact_shared_receiver_reference')
            support.need(a['span_ms']==50 and a['initial']=='uniform' and a['method'] in ('activity_plastic','activity_frozen'),
                'original50_uniform_pair_not_a_new_condition')
            checked.append(dict(case_id=a['case_id'],attempt_id=a['attempt_id'],physical_execution_sha256=a['physical_execution_sha256'],
                mapped_ticket=str(ticket),mapped_claim=str(claim),mapped_receiver=support.ref(receiver),claim_absent=True,
                original_configuration_record=r['configuration_record']))
        manifest=peer.runtime(ctx,support,root)
        memory=peer.resources();free=shutil.disk_usage(Path('D:/')).free
        support.need(memory['total_physical_bytes']>=29*execution.GIB and memory['available_physical_bytes']>=12*execution.GIB,
            'actual_peer_memory_for_two_additional_cases')
        required=(64+48+12)*execution.GIB
        support.need(free>=required,'D_disk_covers_old8_lanes_new_pair_and64GiB_headroom')
        old=peer.existing_actors(ctx,support)
        probe=root/'Reviews/p8-activity50-minipc713-write-probe-01.json'
        support.save(probe,dict(kind='axone_MINIPC_activity50_shared_write_probe',models_executed=False,
            producer_root=own['root_commit'],cases=2,new_claims_created=False))
        support.need(support.read(probe)['producer_root']==own['root_commit'],'actual_User_session_shared_write_readback')
        value.update(complete=True,producer_root=own['root_commit'],producer_bin=own['bin_commit'],
            cases=checked,shared_root=str(root),shared_marker=support.ref(root/'archive.root.json'),shared_write_probe=support.ref(probe),
            local_runtime=support.ref(C/'p8-peer580-minipc-01/runtime.json'),runtime_fingerprint=manifest['runtime_fingerprint'],
            actual_memory=memory,D_free_bytes=free,D_required_bytes=required,old589_actors=old,
            prospective_primary_root=r'D:\Nmsdk-AxoneTimeLearner-Activity691',
            seven_existing_scientific_Native_lanes_previously_observed=True,
            old_lane_budget_counted_conservatively=8,maximum_additional_cases=2,
            central_registry_not_opened_as_local_SQLite=True,local_execution_adapter_still_required=True,
            exact_central_active_readback_used=True,original_admissions_and_physical_keys_unchanged=True)
    except Exception:value['error']=traceback.format_exc()
    value['finished']=True;support.save(ctx.out/'verification.json',value)
    return 0 if value['complete'] else 1


if __name__=='__main__':raise SystemExit(worker() if sys.argv[1:]==['--worker'] else ctx.run())

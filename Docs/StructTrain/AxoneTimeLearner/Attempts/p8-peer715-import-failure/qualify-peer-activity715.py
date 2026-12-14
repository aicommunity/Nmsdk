"""Exercise both real MINIPC activity50 preclaim paths without Native."""
import copy
from pathlib import Path
import shutil
import sys
import traceback
sys.dont_write_bytecode=True
C=Path(r'C:\Projects\nmsdk-axone-control')
OWN=C/'p8-peer715-source-01'
SCRATCH=Path(r'D:\Nmsdk-AxoneTimeLearner-Activity715-Qualification')
sys.path.insert(0,str(OWN))
import p8_peer_control_support as support
import p8_activity_peer_execution as execution
import p8_activity_capacity_rpc as rpc
import p8_local_cohort_dispatch as peer
import p8_longwall_output_guard as guard
import p8_server15_cohost_resources as memory
P=support.read(OWN/'protocol.json')
support.need(P['kind']=='axone_P8_activity_peer_preclaim' and P['node']=='MINIPC' and
    all(P[k] is False for k in ('Native_allowed','models_allowed','first_claim_consumption_allowed','new_reservations_allowed')) and
    P['limits']==dict(memory_bytes=execution.GIB,maximum_processes=16,maximum_wall_seconds=600),'explicit_preclaim_only')
ctx=support.PeerControl(715,Path(__file__),P,source_files=14)
RAW='Docs/StructTrain/AxoneTimeLearner/Attempts/'


def worker():
    value=dict(complete=False,models_executed=False,Native_executed=False,new_reservations_created=False,
        first_claim_consumed=False,actual_peer_preclaim_controlplane_qualified=False,scientific_dispatch_admitted=False)
    try:
        own,_=ctx.declaration();root=peer.shared(support,ctx.node)
        central=root/'Reviews/p8-activity50-central712-closed-01'
        for name in ('verification.json','owner.json'):
            support.need((central/name).read_bytes()==ctx.blob(ctx.receiver/'Bin',own['bin_commit'],
                RAW+'p8-activity50-central712/'+name),'exact_closed712')
            local=C/'p8-peer713-minipc-01'/name
            support.need(local.read_bytes()==ctx.blob(ctx.receiver/'Bin',own['bin_commit'],
                RAW+'p8-activity50-inspection713/'+name),'exact_closed713')
        proof=support.read(central/'verification.json');inspection=support.read(C/'p8-peer713-minipc-01/verification.json')
        support.need(proof['complete'] is inspection['complete'] is True and
            support.natural(support.read(central/'owner.json')) and support.natural(support.read(C/'p8-peer713-minipc-01/owner.json')),
            'actual_central_and_peer_preparation')
        manifest=peer.runtime(ctx,support,root);available=peer.resources()
        support.need(available['available_physical_bytes']>=12*execution.GIB and
            shutil.disk_usage(Path('D:/')).free>=(64+48+12)*execution.GIB,'actual_pair_resource_headroom')
        SCRATCH.mkdir(parents=True,exist_ok=False);results=[];faults=[]
        memory.LANE=dict(name='MINIPC_activity50_preclaim',minimum_available_before_start_bytes=12*execution.GIB,
            minimum_available_during_run_bytes=2*execution.GIB,only_own_cancel_file_written=True)
        for item in proof['cases']:
            a=item['admission'];row=item['queue_row']
            child=copy.copy(ctx);child.out=SCRATCH/a['attempt_id'];child.out.mkdir(exist_ok=False)
            monitor=memory.MemoryGuard(guard.make_guard(child.out,P,manifest),memory_provider=peer.resources)
            source_raw=ctx.blob(ctx.receiver/'Bin',own['bin_commit'],row['source']['workspace_path'])
            config_raw=ctx.blob(ctx.receiver/'Bin',own['bin_commit'],a['generated_config_workspace_path'])
            code=execution.execute(child,support,row=row,source_raw=source_raw,configuration_raw=config_raw,
                admission=a,shared_root=root,runtime_manifest=manifest,monitor=monitor,qualification_only=True)
            observed=support.read(child.out/'result.json')
            support.need(code==0 and observed['complete'] is observed['actual_peer_preclaim_controlplane_qualified'] is True and
                observed['Native_executed'] is observed['first_claim_consumed'] is False,'actual_complete_preclaim_not_mocked_gate')
            bad=copy.deepcopy(a);bad['capacity_ticket']['sha256']='0'*64
            try:rpc.request_active(root,bad,observed['original_coordinator'],service_root=P['capacity_service_root'],role='qualification')
            except ValueError as error:
                support.need('fresh_active_original_allocation:' in str(error),'actual_negative_central_reply_required')
                faults.append(a['case_id']+':actual_bad_ticket_RPC')
            else:raise ValueError('bad_ticket_RPC_accepted')
            support.need(not execution.mapped(root,a['first_claim']).parent.exists(),'no_qualification_claim_created')
            results.append(dict(case_id=a['case_id'],attempt_id=a['attempt_id'],result=support.ref(child.out/'result.json'),
                fresh_capacity_readback=observed['fresh_central_capacity_readback'],gate=support.ref(child.out/'gate-specification.json'),
                real_preclaim_passed=True))
        value.update(complete=True,producer_root=own['root_commit'],producer_bin=own['bin_commit'],
            actual_peer_preclaim_controlplane_qualified=True,cases=results,actual_central_faults_rejected=faults,
            peer_executor_source_record=support.record(OWN/'p8_activity_peer_execution.py'),
            capacity_rpc_source_record=support.record(OWN/'p8_activity_capacity_rpc.py'),
            original_executor_source_record=support.record(OWN/'p8_activity_case_execution.py'),
            original_runtime_and_receiver_bytes_preserved=True,production_owner_limits_still_required=execution.OWNER,
            peer_archive_qualification_and_production_wrapper_still_required=True,full_P8_accepted=False)
    except Exception:value['error']=traceback.format_exc()
    value['finished']=True;support.save(ctx.out/'verification.json',value)
    return 0 if value['complete'] else 1


if __name__=='__main__':raise SystemExit(worker() if sys.argv[1:]==['--worker'] else ctx.run())

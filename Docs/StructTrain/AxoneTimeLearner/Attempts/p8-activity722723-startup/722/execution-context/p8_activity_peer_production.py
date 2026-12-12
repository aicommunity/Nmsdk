"""Original691 MINIPC activity50 producer; no automatic retry or new ticket."""
import hashlib
import json
from pathlib import Path
import shutil
import sys
import traceback

BASE='Configs/SpikeSamples/StructTrain/AxoneTimeLearner/P8/'
RAW='Docs/StructTrain/AxoneTimeLearner/Attempts/'
C=Path(r'C:\Projects\nmsdk-axone-control')
DATA=Path(r'D:\Nmsdk-AxoneTimeLearner-Activity691')
PAIR=tuple('p8s_span50_r01_same_o7_uniform_activity_'+method+'_seq' for method in ('plastic','frozen'))


def main(own,stage,entry):
    own=Path(own);sys.path.insert(0,str(own))
    import p8_peer_control_support as support
    import p8_activity_peer_execution as execution
    import p8_local_cohort_dispatch as peer
    import p8_server15_cohost_resources as memory
    policy=support.read(own/'protocol.json')
    support.need(policy['kind']=='axone_P8_activity_peer_case_wrapper' and policy['node']=='MINIPC' and
        policy['Native_allowed'] is policy['models_allowed'] is policy['first_claim_consumption_allowed'] is True and
        policy['new_reservations_allowed'] is policy['automatic_retry_allowed'] is False and
        policy['case_id'] in PAIR and policy['limits']==execution.OWNER and
        policy['native_limits']==execution.NATIVE,'explicit_original_pair_production_role')
    ctx=support.PeerControl(stage,entry,policy,source_files=policy['source_files'])
    import p8_longwall_output_guard as guard
    method='plastic' if policy['case_id']==PAIR[0] else 'frozen'
    support.need(policy['production_directory']=='production'+str(stage),'fresh_explicit_production_directory')
    ctx.out=DATA/policy['production_directory']/('p8-activity691-n8-span50-r01-uniform-activity-'+method+'-01')
    ctx.job=ctx.out/'owned-job'

    def worker():
        value=dict(complete=False,Native_executed=False,first_claim_consumed=False,new_reservations_created=False)
        try:
            declaration,_=ctx.declaration();root=peer.shared(support,ctx.node)
            def raw(path):return ctx.blob(ctx.receiver/'Bin',declaration['bin_commit'],path)
            qualifications={}
            for number,scope in ((716,'p8-peer716-qualified'),(717,'p8-peer717-qualified')):
                dest=ctx.out/('qualification'+str(number));dest.mkdir(exist_ok=False)
                for name in ('verification.json','owner.json'):
                    with (dest/name).open('xb') as stream:stream.write(raw(RAW+scope+'/'+name))
                proof=support.read(dest/'verification.json')
                support.need(proof['complete'] is True and support.natural(support.read(dest/'owner.json')),
                    'closed_actual_qualification_'+str(number))
                qualifications[number]=dict(proof=support.ref(dest/'verification.json'),owner=support.ref(dest/'owner.json'))
                if number==717:
                    support.need(proof['activity_peer_archive_metadata_qualified'] is True and
                        proof['Native_executed'] is False and
                        proof['peer_archive_source_record']==support.record(own/'p8_activity_peer_archive.py') and
                        proof['base_archive_source_record']==support.record(own/'p8_activity_case_archive.py'),
                        'exact_qualified_peer_archive_sources')
            queue=json.loads(raw(BASE+'operations-v1/activity20-queue-v1.json'))
            row=next(r for r in queue['cases'] if r['case_id']==policy['case_id'])
            admission_path=RAW+'p8-activity691/cases/'+row['case_id']+'/admission.json'
            admission_raw=raw(admission_path);admission=json.loads(admission_raw)
            support.need(admission['attempt_id']==ctx.out.name,'original_attempt_not_renamed')
            manifest=peer.runtime(ctx,support,root)
            support.need(peer.resources()['available_physical_bytes']>=12*execution.GIB and
                shutil.disk_usage(DATA).free>=(64+48+12)*execution.GIB,'actual_pair_headroom')
            memory.LANE=dict(name='MINIPC_original691_activity50',minimum_available_before_start_bytes=12*execution.GIB,
                minimum_available_during_run_bytes=2*execution.GIB,only_own_cancel_file_written=True)
            monitor=memory.MemoryGuard(guard.make_guard(ctx.out,policy,manifest),memory_provider=peer.resources)
            support.save(ctx.out/'wrapper-resource-preflight.json',monitor.preflight())
            context=ctx.out/'execution-context';context.mkdir(exist_ok=False)
            for name in ('source.json','protocol.json','source-packet-verification.json',*[r['name'] for r in declaration['files']]):
                shutil.copyfile(own/name,context/name)
            support.save(ctx.out/'accepted-admission.json',admission)
            support.save(ctx.out/'case-launch.json',dict(case_id=row['case_id'],attempt_id=admission['attempt_id'],
                source_root=declaration['root_commit'],source_bin=declaration['bin_commit'],primary=str(ctx.out),
                execution_node=ctx.node,published_admission=dict(workspace_path=admission_path,
                    bytes=len(admission_raw),sha256=hashlib.sha256(admission_raw).hexdigest()),
                configuration_workspace_path=admission['generated_config_workspace_path'],configuration_record=admission['runtime_case']))
            code=execution.execute(ctx,support,row=row,source_raw=raw(row['source']['workspace_path']),
                configuration_raw=raw(admission['generated_config_workspace_path']),admission=admission,
                shared_root=root,runtime_manifest=manifest,monitor=monitor,qualification=qualifications[716])
            result=support.read(ctx.out/'result.json')
            active_path=ctx.out/'active-capacity-preflight.json'
            if active_path.is_file():
                active=support.read(active_path);rpc=ctx.out/'capacity-rpc';rpc.mkdir(exist_ok=False)
                for name in ('request','response'):
                    source=Path(active[name]['path'])
                    support.need(support.record(source)=={k:active[name][k] for k in ('bytes','sha256')},
                        'unchanged_actual_dispatch_wire_'+name)
                    shutil.copyfile(source,rpc/(name+'.json'))
                    support.need(support.record(rpc/(name+'.json'))==support.record(source),'exact_retained_wire_copy')
                ready=root/'Controls/p8-activity50-capacity714-01/service-ready.json'
                support.need(support.record(ready)==policy['capacity_ready_record'],'pinned_actual_service_ready')
                shutil.copyfile(ready,rpc/'service-ready.json')
            value.update(complete=code==0,Native_executed=result['Native_executed'],
                first_claim_consumed=result['first_claim_consumed'],case_id=row['case_id'],attempt_id=admission['attempt_id'],
                result_record=support.ref(ctx.out/'result.json'),publication_and_full_independent_reading_still_required=True)
        except Exception:value['error']=traceback.format_exc()
        value['finished']=True;support.save(ctx.out/'wrapper-result.json',value)
        return 0 if value['complete'] else 1

    if sys.argv[1:]==['--worker']:return worker()
    ctx.out.parent.mkdir(parents=True,exist_ok=True)
    return ctx.run()

"""Published activity case wrapper; inspection never creates a first claim.

Two additional .15 lanes are separate from the eight already budgeted Native
lanes. A future dispatch requires closed archive qualification as well as the
exact published configuration and the qualified preclaim executor.
"""
import importlib.util
import json
from pathlib import Path
import shutil
import sys
import traceback

GIB=1024**3
C=Path(r'C:\Projects\nmsdk-axone-control')
D=Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
BASE='Configs/SpikeSamples/StructTrain/AxoneTimeLearner/P8/'
RAW='Docs/StructTrain/AxoneTimeLearner/Attempts/'
PAIR=('p8s_span25_r01_same_o7_uniform_activity_plastic_seq','p8s_span25_r01_same_o7_uniform_activity_frozen_seq')


def load(name,path):
    spec=importlib.util.spec_from_file_location(name,path);module=importlib.util.module_from_spec(spec)
    sys.modules[name]=module;spec.loader.exec_module(module);return module


def context(own,stage,entry):
    own=Path(own);sys.path.insert(0,str(own))
    support=load('activity_wrapper_support',own/'p8_peer_control_support.py')
    p=support.read(own/'protocol.json');mode=p['mode']
    support.need(p['kind']=='axone_P8_activity_first_pair_wrapper' and p['node']=='AQUA3060' and
        mode in ('inspect','dispatch') and p['Native_allowed'] is (mode=='dispatch') and
        p['new_tickets_allowed'] is p['automatic_retry_allowed'] is False and
        ((mode=='inspect' and p['case_ids']==list(PAIR) and
          p['limits']==dict(memory_bytes=2*GIB,maximum_processes=16,maximum_wall_seconds=600)) or
         (mode=='dispatch' and len(p['case_ids'])==1 and p['case_ids'][0] in PAIR and
          p['limits']==dict(memory_bytes=8*GIB,maximum_processes=32,maximum_wall_seconds=118800))),
        'specific_first_pair_and_explicit_role')
    ctx=support.PeerControl(stage,entry,p,source_files=11)
    if mode=='dispatch':
        method='plastic' if p['case_ids'][0]==PAIR[0] else 'frozen'
        attempt=f'p8-activity691-n15-span25-r01-uniform-activity-{method}-01'
        ctx.out=D/'Cohorts/p8-activity691-aqua3060-01'/attempt
        ctx.job=ctx.out/'owned-job'
    return ctx,support,p


def cases(ctx,support,p):
    own,_=ctx.declaration();cache={}
    def raw(path):
        if path not in cache:cache[path]=ctx.blob(ctx.receiver/'Bin',own['bin_commit'],path)
        return cache[path]
    import p8_activity_case_execution as execution
    import p8_activity_semantics as science
    from Scripts.StructTrain.AxoneTimeLearner.main_capacity import DiskCapacity
    for phase in (689,692):
        scope=RAW+('p8-activity689/' if phase==689 else 'p8-activity692/')
        for name in ('verification.json','owner.json'):
            path=C/f'p8-peer{phase}-aqua3060-01'/name
            support.need(path.read_bytes()==raw(scope+name),'exact_actual_closed_prerequisite')
        proof=json.loads(raw(scope+'verification.json'));closed=json.loads(raw(scope+'owner.json'))
        support.need(proof['complete'] is True and support.natural(closed),'closed_successful_prerequisite')
        if phase==689:
            support.need(proof['actual_preclaim_controlplane_qualified'] is True and
                proof['activity_executor_source_record']==support.record(ctx.own/'p8_activity_case_execution.py'),
                'same_exact_preclaim_executor')
        else:support.need(proof['all20_exact_Git_configurations_verified'] is
            proof['all20_active_reservations_verified'] is True,'all20_published_configs_qualified')
    queue=json.loads(raw(BASE+'operations-v1/activity20-queue-v1.json'))
    pool=DiskCapacity(C/'p8-activity691-capacity-v1');selected=[]
    for case in p['case_ids']:
        row=next(r for r in queue['cases'] if r['case_id']==case)
        admission_path=RAW+'p8-activity691/cases/'+case+'/admission.json'
        admission_raw=raw(admission_path);a=json.loads(admission_raw)
        source=raw(row['source']['workspace_path']);config=raw(a['generated_config_workspace_path'])
        value=execution.validate_case(row,source,config,a,node=ctx.node)
        active=pool.admit(a['capacity_ticket']['path'],case_id=case,
            root_commit=a['central_capacity_admission']['ticket']['root_commit'],
            storage_id=pool.capability['storage_id'],minimum_bytes=8*GIB)
        support.need(all(active[k]==a['central_capacity_admission'][k] for k in ('ticket','ticket_record')) and
            not Path(a['first_claim']).parent.exists(),'active_original_ticket_and_unconsumed_claim')
        selected.append(dict(row=row,source_raw=source,configuration_raw=config,admission=a,
            admission_Git_record=dict(workspace_path=admission_path,bytes=len(admission_raw),
                sha256=science.hashlib.sha256(admission_raw).hexdigest())))
    return own,pool,selected


def worker(ctx,support,p):
    value=dict(complete=False,Native_executed=False,new_reservations_created=False,first_claim_consumed=False)
    try:
        own,pool,selected=cases(ctx,support,p)
        from Scripts.StructTrain.TimeLearner.process_runner import verify_runtime
        from Scripts.StructTrain.TimeLearner.runtime import source_closure
        manifest=support.read(D/'Reviews/p8-longwall-runtime519-01/runtime.json');verify_runtime(manifest)
        support.need(source_closure(support.SDK)==manifest['source_closure'],'unchanged_scientific_SDK')
        import p8_activity_case_execution as execution
        import p8_longwall_output_guard as guard
        import p8_server15_cohost_resources as memory
        memory.LANE=dict(name='activity691_first_pair',maximum_new_scientific_owners=2,
            already_budgeted_old_Native_lanes=8,minimum_available_before_start_bytes=12*GIB,
            minimum_available_during_run_bytes=2*GIB,other_processes_terminated=False)
        monitor=memory.MemoryGuard(guard.make_guard(ctx.out,p,manifest));preflight=monitor.preflight()
        support.save(ctx.out/'wrapper-resource-preflight.json',preflight)
        if p['mode']=='inspect':
            value.update(complete=True,producer_root=own['root_commit'],producer_bin=own['bin_commit'],
                cases=[dict(case_id=r['row']['case_id'],attempt_id=r['admission']['attempt_id'],
                    config=r['admission']['runtime_case'],ticket=r['admission']['capacity_ticket']) for r in selected],
                activity_wrapper_source_record=support.record(Path(__file__)),
                actual_dispatch_performed=False,archive_qualification_still_required=True)
        else:
            qualification=p['archive_qualification'];proof=support.read(qualification['proof']['path'])
            support.need(support.record(qualification['proof']['path'])==
                {k:qualification['proof'][k] for k in ('bytes','sha256')} and
                proof['complete'] is proof['activity_archive_contract_qualified'] is True and
                proof['Native_executed'] is False,'closed_archive_path_qualified_before_science')
            closed=support.read(qualification['owner']['path'])
            support.need(support.record(qualification['owner']['path'])==
                {k:qualification['owner'][k] for k in ('bytes','sha256')} and support.natural(closed),
                'actual_closed_archive_qualification_owner')
            r=selected[0];a=r['admission']
            context_dir=ctx.out/'execution-context';context_dir.mkdir(exist_ok=False)
            for name in ['source.json','protocol.json','source-packet-verification.json',*[f['name'] for f in own['files']]]:
                shutil.copyfile(ctx.own/name,context_dir/name)
            support.save(ctx.out/'case-launch.json',dict(case_id=a['case_id'],attempt_id=a['attempt_id'],
                source_root=own['root_commit'],source_bin=own['bin_commit'],primary=str(ctx.out),
                execution_node=ctx.node,published_admission=r['admission_Git_record'],
                configuration_workspace_path=a['generated_config_workspace_path'],configuration_record=a['runtime_case']))
            support.save(ctx.out/'accepted-admission.json',a)
            from Scripts.StructTrain.AxoneTimeLearner.run_main_evaluation_pipeline import exclusive_dispatch
            lane=0 if a['case_id']==PAIR[0] else 1
            with exclusive_dispatch(D/'Locks'/f'p8-activity691-lane{lane}.lock'):
                code=execution.execute(ctx,support,row=r['row'],source_raw=r['source_raw'],
                    configuration_raw=r['configuration_raw'],admission=a,pool=pool,runtime_manifest=manifest,
                    receiver_reference=a['receiver_reference'],monitor=monitor,
                    qualification=dict(proof=support.ref(C/'p8-peer689-aqua3060-01/verification.json'),
                        owner=support.ref(C/'p8-peer689-aqua3060-01/owner.json')))
            observed=support.read(ctx.out/'result.json')
            value.update(complete=code==0,Native_executed=observed['Native_executed'],
                first_claim_consumed=observed['first_claim_consumed'],case_id=a['case_id'],attempt_id=a['attempt_id'],
                result_record=support.ref(ctx.out/'result.json'),actual_dispatch_performed=True,
                publication_and_full_independent_reading_still_required=True)
    except Exception:value['error']=traceback.format_exc()
    value['finished']=True;support.save(ctx.out/'wrapper-result.json',value)
    return 0 if value['complete'] else 1


def main(own,stage,entry):
    ctx,support,p=context(own,stage,entry)
    if sys.argv[1:]==['--worker']:return worker(ctx,support,p)
    if p['mode']=='dispatch':ctx.out.parent.mkdir(parents=True,exist_ok=True)
    return ctx.run()

"""One new frozen Evaluation lane per host, retaining all original P8 jobs.

Two saved parents run sequentially on .15, one on .8. The aggregate Job is
8GiB even while child ownership is nested. No Train, Cal or automatic replay.
"""
from contextlib import redirect_stdout
import io
import json
from pathlib import Path
import shutil
import socket
import sys
import time
import traceback
from types import SimpleNamespace

MIB,GIB=1024**2,1024**3
C=Path(r'C:\Projects\nmsdk-axone-control')
D=Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
SDK=C.parent/'nmsdk-axone-sdks/p8-longwall516-01'
BASE='Configs/SpikeSamples/StructTrain/AxoneTimeLearner/P8/actual-frozen-evaluation-v1/'
NATIVE=dict(memory_bytes=6*GIB,maximum_processes=16,maximum_wall_seconds=159600)
CHILD=dict(memory_bytes=8*GIB,maximum_processes=32,maximum_wall_seconds=170400)
PRIMARY=dict(maximum_primary_bytes=6*GIB,maximum_log_bytes=64*MIB,minimum_free_bytes=64*GIB,guard_poll_seconds=1.)
ID='AxoneP8ScientificEvaluation.ImportsFrozenModelAndCapturesDeclaredPhases'
FP='c1a0ad778f91b386f3f33a463221dd321473da9ab97d4fbd2b1fcc85edbf8d6c'


def need(condition,reason):
    if not condition:raise ValueError('p8_frozen_dispatch_'+reason)


def load(name,path):
    import importlib.util
    spec=importlib.util.spec_from_file_location(name,path);module=importlib.util.module_from_spec(spec)
    sys.modules[name]=module;spec.loader.exec_module(module);return module


def context(own,stage,node,mode):
    own=Path(own);sys.path.insert(0,str(own))
    support=load('P8_frozen_peer_support',own/'p8_peer_control_support.py')
    p=support.read(own/'protocol.json')
    spans=[50,200] if node=='AQUA3060' else [100]
    need(mode in ('qualify','dispatch') and p['kind']=='axone_P8_frozen_evaluation_dispatch' and
        p['schema_version']==1 and p['stage']==stage and p['node']==node and p['mode']==mode and
        p['spans_ms']==spans and p['maximum_parallel']==1 and p['native_limits']==NATIVE and
        p['case_owner_limits']==CHILD and p['primary_limits']==PRIMARY and
        p['minimum_start_available_bytes']==16*GIB and p['minimum_run_available_bytes']==2*GIB and
        p['aggregate_primary_bytes']==len(spans)*6*GIB and p['minimum_disk_free_bytes']==64*GIB and
        p['old_primary_headroom_bytes']==(18 if node=='AQUA3060' else 24)*GIB and
        p['Native_allowed'] is (mode=='dispatch') and
        p['Train_allowed'] is p['Cal_allowed'] is p['new_tickets_allowed'] is p['automatic_retry_allowed'] is False,
        'finite_exact_scope')
    limits=(dict(memory_bytes=2*GIB,maximum_processes=16,maximum_wall_seconds=1800) if mode=='qualify' else
        dict(memory_bytes=8*GIB,maximum_processes=64,maximum_wall_seconds=len(spans)*170400+1800))
    need(p['limits']==limits,'exact_aggregate_limits')
    expected_primary=(D/'Cohorts/p8-frozen-evaluation613-aqua3060-01' if node=='AQUA3060' else
        Path(r'D:\Nmsdk-AxoneTimeLearner-FrozenEvaluation613'))
    need(p['primary_root']==str(expected_primary),'explicit_primary_location')
    descriptor=support.read(own/'source.json')
    ctx=support.PeerControl(stage,Path(descriptor['entry_record']['path']),p,source_files=14)
    cohort=load('P8_frozen_qualified_cohort_helpers',own/'p8_local_cohort_dispatch.py')
    control=load('P8_frozen_qualified_admission_semantics',own/'p8_frozen_evaluation_control.py')
    return ctx,support,p,cohort,control


def parent_contracts(ctx,support,rows):
    """Use each original reader's published contract/sealer, on .15 only."""
    need(ctx.node=='AQUA3060','central_original_contract_verification')
    definitions={50:(547,'read-whole-span50-traincal547.py'),100:(555,'read-whole-span100-traincal555.py'),
        200:(564,'read-whole-span200-traincal564.py')}
    results=[]
    for row in rows:
        stage,filename=definitions[row['span_ms']]
        entry=C/('p8-reading'+str(stage)+'-source-01')/filename
        reader=load('P8_frozen_original_reader'+str(stage),entry)
        need(entry.read_bytes()==reader.blob(row['accepted_parent_scope']['reader_root'],
            'Scripts/StructTrain/AxoneTimeLearner/Operations/p8-reading'+str(stage)+'/'+filename),'original_reader_Git_entry')
        _,_,_,contract,sealer=reader.declaration()
        primary=Path(row['accepted_TrainCal_reading']['original_primary'])
        status=contract.terminal(primary);reader.source_bytes(contract)
        need(status['positive_closed_Native_evidence_complete'] is True,'original_closed_contract')
        pointer=Path(row['accepted_TrainCal_reading']['pointer']['path'])
        with redirect_stdout(io.StringIO()):
            sealer.verify(SimpleNamespace(data_root=D,archive_id='7d37d9df-beda-4bdd-9cc2-7068e364f154',
                maximum_bytes=8*GIB,maximum_files=50000,verify_pointer=pointer))
        results.append(dict(span_ms=row['span_ms'],original_contract_revalidated=True,
            original_source_Git_blobs_revalidated=True,sealed_inventory_verified=True,pointer=support.ref(pointer),
            reader_root=row['accepted_parent_scope']['reader_root'],TrainCal_reexecuted=False))
    sys.path.insert(0,str(ctx.own));return results


def admitted(ctx,support,p,cohort,control,*,unstarted):
    own,_=ctx.declaration();root=cohort.shared(support,ctx.node)
    admission_dir=root/'Reviews/p8-frozen-evaluation613-admission-01'
    receipt=support.read(admission_dir/'verification.json')
    need(support.record(admission_dir/'verification.json')==p['central_admission']['proof'] and
        support.record(admission_dir/'owner.json')==p['central_admission']['owner'] and
        support.natural(support.read(admission_dir/'owner.json')) and receipt['complete'] is True and
        receipt['reservations_created'] is True and receipt['first_claim_consumed'] is receipt['Native_executed'] is False,
        'actual_closed_central613_admission')
    rows=[]
    for span in (50,100,200):
        case=f'p8eval_span{span}_r01_same_o7_uniform_managed_seq'
        raw=ctx.blob(ctx.receiver/'Bin',own['bin_commit'],BASE+case+'.json')
        central=admission_dir/'raw'/case/'admission.json'
        need(raw==central.read_bytes(),'exact_Git_and_central_admission_bytes')
        row=json.loads(raw);control.semantics(row)
        need(row['complete'] is True and row['producer_root']==p['central_admission']['producer_root'] and
            support.record(cohort.mapped(root,row['capacity_ticket']['path']))==
            {k:row['capacity_ticket'][k] for k in ('bytes','sha256')},'immutable_original613_ticket')
        ticket=cohort.mapped(root,row['capacity_ticket']['path'])
        need(support.read(ticket)==row['central_capacity_admission']['ticket'] and
            row['central_capacity_admission']['ticket']['reserved_bytes']==8*GIB,'original_8GiB_allocation')
        claim=cohort.mapped(root,row['first_claim'])
        if unstarted and row['execution_node']==ctx.node:need(not claim.parent.exists(),'physical_claim_already_consumed')
        for item in row['data_inputs']:
            need(support.record(cohort.mapped(root,item['path']))=={k:item[k] for k in ('bytes','sha256')},'exact_original_frozen_input')
        rows.append(row)
    if ctx.node=='AQUA3060':
        from Scripts.StructTrain.AxoneTimeLearner.main_capacity import DiskCapacity
        pool=DiskCapacity(C/'p8-frozen-evaluation613-capacity-v1')
        for row in rows:
            if cohort.mapped(root,row['first_claim']).parent.exists():continue
            pool.admit(row['capacity_ticket']['path'],case_id=row['case_id'],
                root_commit=row['central_capacity_admission']['ticket']['root_commit'],
                storage_id='7d37d9df-beda-4bdd-9cc2-7068e364f154',minimum_bytes=8*GIB)
    return own,root,rows


def reason(p,memory,total,free,*,starting):
    if memory['total_physical_bytes']<29*GIB:return 'host_physical_capacity'
    if memory['available_physical_bytes']<(p['minimum_start_available_bytes'] if starting else p['minimum_run_available_bytes']):return 'minimum_available_memory'
    if free<p['minimum_disk_free_bytes']+(p['aggregate_primary_bytes']+p['old_primary_headroom_bytes'] if starting else 0):return 'minimum_disk_headroom'
    if total>=p['aggregate_primary_bytes']:return 'aggregate_primary_quota'
    return None


def old_actors(ctx,support,cohort):
    observations=cohort.existing_actors(ctx,support)
    helper=load('P8_frozen_old_cohort_actor',ctx.own/'p8_server15_cohost_resources.py')
    if ctx.node=='AQUA3060':
        directory=C/'p8-peer600-aqua3060-01/owned-job';identity=dict(pid=16448,creation_filetime='134414674018694138',job='Local\\AxoneWorker-8150eb87-774b-4d22-afe4-22964dfde3a2')
    else:
        directory=C/'p8-peer601-minipc-01/owned-job';identity=dict(pid=9628,creation_filetime='134414674029130719',job='Local\\AxoneWorker-ee98d8e3-9672-4988-bffb-8ed68bd7baaf')
    observations.append(helper.actor(directory,identity,dict(memory_bytes=12*GIB,maximum_processes=64,maximum_wall_seconds=120600)))
    return observations


def qualification(ctx,support,p,cohort,control):
    state=dict(complete=False,finished=False,Native_executed=False,new_tickets_created=False,first_claim_consumed=False)
    try:
        own,root,rows=admitted(ctx,support,p,cohort,control,unstarted=True)
        previous=p['previous_zero_Native']
        need(ctx.node=='MINIPC' and previous['directory']==str(C/'p8-peer617-minipc-01'),'explicit_pre_Native_successor')
        old=Path(previous['directory'])
        need(support.record(old/'result.json')==previous['result'] and support.record(old/'owner.json')==previous['owner'],
            'exact_preserved617_refusal')
        refused=support.read(old/'result.json');closed=support.read(old/'owner.json')
        need(refused['complete'] is refused['Native_executed'] is False and 'actual_host_preflight' in refused['error'] and
            closed['returncode']==1 and closed['validity']=='valid' and closed['all_processes_closed'] is True and
            closed['descendants_terminated'] is False and not list((old/'cases').iterdir()),'617_closed_before_any_case_or_Native')
        old_source=C/'p8-peer617-source-01';descriptor=support.read(old_source/'source.json')
        need(descriptor['root_commit']==previous['producer_root']=='4bf44566c4493cc559008257509cf756b4bd5b0f' and
            len(descriptor['files'])==14,'specific_original617_source')
        for item in descriptor['files']:
            need((old_source/item['name']).read_bytes()==ctx.blob(old_source/'git-receiver',
                descriptor['root_commit'],item['workspace_path']),'original617_actual_Git_source_bytes')
        need((old_source/'protocol.json').read_bytes()==ctx.blob(old_source/'git-receiver/Bin',
            descriptor['bin_commit'],descriptor['policy_workspace_path']),'original617_actual_Git_policy')
        probe=Path(r'D:\Nmsdk-AxoneTimeLearner-FrozenEvaluation618-Control.json')
        support.save(probe,dict(kind='axone_worker_volume_write_probe',node=ctx.node,models_executed=False,
            target_primary=p['primary_root'],final_authoritative_archive=str(D)))
        location=dict(primary_root=p['primary_root'],write_probe=support.ref(probe),
            local_free_bytes=shutil.disk_usage(Path(p['primary_root']).anchor).free,
            source_C_free_bytes=shutil.disk_usage(C).free,old617_refusal=previous)
        contracts=parent_contracts(ctx,support,rows) if ctx.node=='AQUA3060' else []
        cohort.runtime(ctx,support,root);actors=old_actors(ctx,support,cohort)
        faults=control.qualify(rows);checks=[]
        for label,memory,free,starting,expected in [
            ('start_exact',16*GIB,200*GIB,True,None),('start_low',16*GIB-1,200*GIB,True,'minimum_available_memory'),
            ('run_exact',2*GIB,64*GIB,False,None),('run_low',2*GIB-1,64*GIB,False,'minimum_available_memory'),
            ('disk_low',16*GIB,64*GIB-1,False,'minimum_disk_headroom')]:
            actual=reason(p,dict(total_physical_bytes=32*GIB,available_physical_bytes=memory),0,free,starting=starting)
            need(actual==expected,'resource_boundary_'+label);checks.append(dict(label=label,reason=actual))
        state.update(complete=True,producer_root=own['root_commit'],producer_bin=own['bin_commit'],
            actual_admissions_read=3,original_contracts=contracts,semantic_faults_rejected=faults,resource_controls=checks,
            explicit_local_storage=location,previous617_Native_started=False,original617_source_Git_verified=True,
            original_actors=actors,same_source_runtime_verified=True,
            critical_source_records={r['name']:support.record(ctx.own/r['name']) for r in own['files'] if r['name'] not in
                (ctx.entry.name,'Register-AxoneOwnedPipeline.ps1')})
    except Exception:state['error']=traceback.format_exc()
    state['finished']=True;support.save(ctx.out/'verification.json',state)
    return 0 if state['complete'] else 1


def case_worker(own,entry):
    directory=Path.cwd().parent;launch=json.loads((directory/'case-launch.json').read_bytes())
    ctx,support,p,cohort,control=context(own,launch['stage'],socket.gethostname().upper(),'dispatch')
    state=dict(kind='axone_P8_frozen_Evaluation_case',schema_version=1,complete=False,finished=False,
        first_claim_consumed=False,Native_executed=False,Train_executed=False,Cal_executed=False,full_P8_accepted=False)
    monitor=None
    try:
        descriptor,root,rows=admitted(ctx,support,p,cohort,control,unstarted=False)
        row=next(r for r in rows if r['case_id']==launch['case_id']);claim=cohort.mapped(root,row['first_claim'])
        need(row['execution_node']==ctx.node and not claim.parent.exists() and directory.name==row['attempt_id'] and
            str(directory)==launch['primary'] and descriptor['root_commit']==launch['source_root'],'exact_new_owned_case')
        manifest=cohort.runtime(ctx,support,root);support.save(directory/'runtime.json',manifest)
        inputs=directory/'inputs';inputs.mkdir(exist_ok=False);data=[]
        for item in row['data_inputs']:
            source=cohort.mapped(root,item['path']);target=inputs/item['name'];shutil.copyfile(source,target)
            need(support.record(target)=={k:item[k] for k in ('bytes','sha256')},'exact_staged_frozen_bytes')
            data.append(dict(name=item['name'],**support.ref(target)))
        support.save(directory/'accepted-admission.json',row)
        guard=load('P8_frozen_guard',ctx.own/'p8_longwall_output_guard.py')
        monitor=guard.make_guard(directory,p,manifest);support.save(directory/'resource-preflight.json',monitor.preflight())
        need(cohort.resources()['available_physical_bytes']>=2*GIB,'case_start_memory_floor')
        from Scripts.StructTrain.TimeLearner.native_gate import run_native_gate,supported_specification,audit_junit
        spec=dict(kind='timelearner_native_test_gate',schema_version=8,runtime_manifest=str(directory/'runtime.json'),source_root=str(SDK),
            expected_test_ids=[ID],maximum_wall_seconds=159600,asan_options='',cooperative_runtime_capture=True,
            process_limits=dict(memory_bytes=6*GIB,maximum_processes=16),worker_lock=str(directory/'native-worker.lock'),
            artifact_directories={},data_inputs=data)
        need(supported_specification(spec),'qualified_scientific_gate');support.save(directory/'gate-specification.json',spec)
        ownership=load('P8_frozen_case_owner',ctx.own/'p8_private_claim_ownership.py')
        observed=ownership.current_owner(directory/'owned-job',entry,CHILD)
        need(not (directory/'cohort-cancel.json').exists(),'aggregate_not_cancelled')
        first=dict(kind='axone_P8_frozen_Evaluation_first_physical_claim',schema_version=2,
            physical_execution_sha256=row['physical_execution_sha256'],case_id=row['case_id'],attempt_id=row['attempt_id'],
            execution_node=ctx.node,producer_root=descriptor['root_commit'],producer_bin=descriptor['bin_commit'],
            original_coordinator=observed,original_gate_specification=support.ref(directory/'gate-specification.json'),
            runtime_fingerprint=FP,capacity_admission=row['central_capacity_admission'],data_inputs=data,
            original_parent_inputs=row['data_inputs'],accepted_parent_scope=row['accepted_parent_scope'],
            exact_admission=support.ref(directory/'accepted-admission.json'),aggregate_cohort_binding=launch['aggregate_binding'],
            automatic_native_retry_allowed=False,Train_allowed=False,Cal_allowed=False,full_P8_accepted=False)
        claim.parent.mkdir(parents=True,exist_ok=False);state['first_claim_consumed']=True
        support.save(claim,first);shutil.copyfile(claim,directory/'first-native-claim.json')
        state.update(case_id=row['case_id'],attempt_id=row['attempt_id'],physical_execution_sha256=row['physical_execution_sha256'],
            producer_root=descriptor['root_commit'],producer_bin=descriptor['bin_commit'])
        def watch(sample):
            if (directory/'cohort-cancel.json').exists():
                if not monitor.cancel.exists():support.save(monitor.cancel,support.read(directory/'cohort-cancel.json'))
                return
            monitor(sample)
            if not monitor.cancel.exists() and cohort.resources()['available_physical_bytes']<2*GIB:
                support.save(monitor.cancel,dict(reason='minimum_available_physical_memory',only_own_case=True))
        gate=run_native_gate(directory/'gate-specification.json',directory/'native-gate',monitor=watch,cancel_file=monitor.cancel)
        closed=support.read(directory/'native-gate/process/result.json');state.update(gate=gate,native_process=closed,
            Native_executed=(directory/'native-gate/process/owned-process.json').is_file())
        need(closed['all_processes_closed'] is True and gate['validity']=='valid' and gate['assertion_status'] in ('passed','failed'),
            'natural_gate_closure_including_scientific_negative')
        need(audit_junit(directory/'native-gate/native.xml',[ID],full_names=True)==gate['inventory'],'one_exact_Evaluation_body')
        cohort.runtime(ctx,support,root)
        need(support.record(claim)==support.record(directory/'first-native-claim.json') and
            all(support.record(item['path'])=={k:item[k] for k in ('bytes','sha256')} for item in data),'immutable_claim_and_staged_inputs')
        state.update(complete=True,native_checks_passed=gate['assertion_status']=='passed',scientific_reading_complete=False)
    except Exception:state['error']=traceback.format_exc()
    if monitor is not None:state['resource_report']=monitor.report()
    state['finished']=True;support.save(directory/'result.json',state)
    return 0 if state['complete'] else 1


def dispatch(ctx,support,p,cohort,control):
    state=dict(complete=False,finished=False,Native_executed=False,full_P8_accepted=False)
    try:
        own,root,all_rows=admitted(ctx,support,p,cohort,control,unstarted=True)
        q=p['qualification'];qdir=cohort.mapped(root,q['directory'])
        verified=support.read(qdir/'verification.json')
        need(support.record(qdir/'verification.json')==q['proof'] and support.record(qdir/'owner.json')==q['owner'] and
            support.natural(support.read(qdir/'owner.json')) and verified['complete'] is True and
            verified['Native_executed'] is False and verified['actual_admissions_read']==3 and
            len(verified['semantic_faults_rejected'])==9 and len(verified['resource_controls'])==5,'closed_actual_node_qualification')
        need(verified['critical_source_records']=={r['name']:support.record(ctx.own/r['name']) for r in own['files'] if r['name'] not in
            (ctx.entry.name,'Register-AxoneOwnedPipeline.ps1')},'same_qualified_dispatch_code')
        central=p['central_contracts'];central_dir=cohort.mapped(root,central['directory'])
        contracts=support.read(central_dir/'verification.json')
        need(support.record(central_dir/'verification.json')==central['proof'] and
            support.record(central_dir/'owner.json')==central['owner'] and support.natural(support.read(central_dir/'owner.json')) and
            contracts['complete'] is True and len(contracts['original_contracts'])==3 and
            all(r['original_contract_revalidated'] and r['sealed_inventory_verified'] for r in contracts['original_contracts']),
            'all_original_contracts_centrally_revalidated')
        rows=[r for r in all_rows if r['execution_node']==ctx.node]
        need([r['span_ms'] for r in rows]==p['spans_ms'],'exact_host_queue')
        cohort.runtime(ctx,support,root);actors=old_actors(ctx,support,cohort)
        primary=Path(p['primary_root'])
        primary.mkdir(parents=True,exist_ok=False)
        need(reason(p,cohort.resources(),0,shutil.disk_usage(primary).free,starting=True) is None,'actual_host_preflight')
        ownership=load('P8_frozen_aggregate_owner',ctx.own/'p8_private_claim_ownership.py')
        aggregate=support.save(ctx.out/'aggregate-preflight.json',dict(complete=True,
            current_owned_aggregate=ownership.current_owner(ctx.job,ctx.entry,p['limits']),original_actors=actors,
            existing_cohort_budget_bytes=12*GIB,original_slot_budget_bytes=8*GIB,new_aggregate_budget_bytes=8*GIB,
            old_limits_modified=False,maximum_parallel=1))
        core=load('P8_frozen_owned_queue',ctx.own/'p8_owned_cohort.py')
        bounded=load('P8_frozen_bounded_membership',ctx.own/'bounded_windows_job_membership.py')
        from Scripts.StructTrain.AxoneTimeLearner.windows_owned_worker import OwnedWorker
        from Scripts.StructTrain.AxoneTimeLearner.run_main_evaluation_pipeline import exclusive_dispatch
        specs=[];completed=set();observations={};last=[0.]
        for row in rows:
            directory=primary/row['attempt_id'];directory.mkdir(exist_ok=False)
            support.save(directory/'case-launch.json',dict(stage=ctx.stage,case_id=row['case_id'],primary=str(directory),
                source_root=own['root_commit'],source_bin=own['bin_commit'],aggregate_binding=aggregate))
            specs.append(dict(id=row['case_id'],worker=dict(python=sys.executable,
                entry=ctx.own/'execute-frozen-evaluation-case.py',arguments=['--worker'],output=directory/'owned-job',**CHILD)))
        def factory(**arguments):
            job=OwnedWorker(**arguments);obs=[];bounded.install(job,obs);observations[str(job.output)]=obs;return job
        def cancel(spec,why):
            path=Path(spec['worker']['output']).parent/'cohort-cancel.json'
            if not path.exists():support.save(path,dict(reason=why,only_own_case=True))
        def tick(active,finished):
            for value in finished:
                if value['id'] in completed:continue
                completed.add(value['id']);spec=next(s for s in specs if s['id']==value['id']);directory=Path(spec['worker']['output']).parent
                support.save(directory/'owner.json',value['result'])
                execution=directory/'execution-context';execution.mkdir(exist_ok=False)
                for name in [r['name'] for r in own['files']]+['source.json','protocol.json','source-packet-verification.json']:
                    shutil.copyfile(ctx.own/name,execution/name)
                    need(support.record(execution/name)==support.record(ctx.own/name),'closed_execution_context_bytes')
                support.save(directory/'closed-controller.json',dict(complete=value['result']['all_processes_closed'],
                    producer_root=own['root_commit'],producer_bin=own['bin_commit'],actual_closed_owner=value['result'],
                    case_result=support.ref(directory/'result.json') if (directory/'result.json').is_file() else None,
                    Native_replayed=False,scientific_reading_complete=False,original_primary=str(directory)))
            if time.monotonic()-last[0]<1.:return {}
            last[0]=time.monotonic();memory=cohort.resources();total=cohort.bytes_in(primary);free=shutil.disk_usage(primary).free
            why=reason(p,memory,total,free,starting=False)
            return {key:why for key in active} if why else {}
        with exclusive_dispatch(C/('p8-frozen-evaluation613-'+ctx.node.lower()+'.lock')):
            result=core.OwnedCohort(root=primary,maximum_parallel=1,maximum_wall_seconds=len(rows)*170400,
                cancellation_grace_seconds=30.,poll_seconds=.25,factory=factory,on_tick=tick,request_cancel=cancel).run(specs)
        tick({},tuple(result['results']));support.save(ctx.out/'orchestration.json',result)
        support.save(ctx.out/'case-membership-query.json',observations)
        state.update(complete=result['execution_complete'],producer_root=own['root_commit'],producer_bin=own['bin_commit'],
            all_cases_closed=result['all_started_jobs_closed'],all_case_controllers_success=result['all_case_success'],
            Native_executed=any((Path(s['worker']['output']).parent/'native-gate/process/owned-process.json').exists() for s in specs),
            original_primary_root=str(primary),publication_and_independent_reading_still_required=True)
    except Exception:state['error']=traceback.format_exc()
    state['finished']=True;support.save(ctx.out/'result.json',state)
    return 0 if state['complete'] else 1


def main(own,stage,node,mode):
    ctx,support,p,cohort,control=context(own,stage,node,mode)
    if sys.argv[1:]==['--worker']:
        return qualification(ctx,support,p,cohort,control) if mode=='qualify' else dispatch(ctx,support,p,cohort,control)
    return ctx.run()

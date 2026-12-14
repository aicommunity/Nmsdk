"""Qualify real nested1/10-worker containment; Python metadata fixtures only."""
import importlib.util
import os
from pathlib import Path
import sys
import traceback

sys.dont_write_bytecode=True
C=Path(r'C:\Projects\nmsdk-axone-control')
OWN=C/'p8-peer592-source-01'


def load(name,path):
    spec=importlib.util.spec_from_file_location(name,path);module=importlib.util.module_from_spec(spec)
    sys.modules[name]=module;spec.loader.exec_module(module);return module


support=load('P8_peer592_support',OWN/'p8_peer_control_support.py')
need,read,save,ref,natural=(getattr(support,n) for n in ('need','read','save','ref','natural'))
MIB,GIB=support.MIB,support.GIB
POLICY=dict(kind='axone_P8_owned_cohort592_controls',schema_version=1,node='AQUA3060',
    scenarios=['single','ten','nonzero','cancel','before_resume','memory_limit'],
    maximum_concurrent_case_jobs=10,expected_maximum_nested_processes=42,expected_logical_python_processes=21,
    console_image=dict(path=r'C:\Windows\System32\conhost.exe',bytes=867840,
        sha256='b02ee54fb2ec69673386d41119ee8ed083a6eab3bfca6aa2155d20ce68ef8963'),
    expected_console_helpers_per_python=1,fixture_document_maximum_bytes=262144,
    case_memory_bytes=256*MIB,leaf_memory_bytes=128*MIB,allocation_control_case_bytes=64*MIB,
    actual_allocation_attempt_bytes=96*MIB,Native_allowed=False,models_allowed=False,
    scientific_claims_allowed=False,new_capacity_reservations_allowed=False,
    scientific_dispatch_admitted=False,P7_accepted=False,full_P8_accepted=False,
    limits=dict(memory_bytes=2*GIB,maximum_processes=64,maximum_wall_seconds=1800))
ctx=support.PeerControl(592,Path(__file__),POLICY,source_files=6)


def verify_aggregate(observation,python_identities):
    records={row['pid']:row['identity'] for row in observation['member_identities']}
    need(set(records)==set(observation['members']) and set(python_identities)<=set(records),'every_actual_member_identity')
    for pid,expected in python_identities.items():
        need(records[pid]['creation_filetime']==expected['creation_filetime'] and
            os.path.samefile(records[pid]['executable'],expected['executable']),'every_exact_expected_python_actor')
    consoles=set(records)-set(python_identities)
    need(observation['console_image']==POLICY['console_image'] and len(consoles)==len(python_identities),
        'exact_per_node_console_profile_and_cardinality')
    need(all(os.path.samefile(records[pid]['executable'],POLICY['console_image']['path']) for pid in consoles),
        'no_unknown_process_admitted_by_broader_count')
    need(observation['limits']['flags']==8712 and observation['limits']['memory_bytes']==2*GIB and
        observation['limits']['maximum_processes']==64 and observation['current_process_is_member'] is True,
        'actual_aggregate_parent_kernel_limits')
    return dict(logical_python_processes=len(python_identities),console_helpers=len(consoles),
        physical_members=len(records),all_python_filetimes_checked=True,all_helper_images_checked=True)


def scenario(name,core,probe,bounded):
    root=ctx.out/'controls'/name;root.mkdir(parents=True,exist_ok=False)
    count=1 if name=='single' else 2 if name=='memory_limit' else 10
    aggregate_request=read(ctx.job/'request.json');aggregate_name=aggregate_request['job_name']
    specifications=[];query_observations={};registered=[]
    for index in range(count):
        case_id='case'+str(index);case=root/case_id;case.mkdir(exist_ok=False)
        mode=('oom' if name=='memory_limit' and index==0 else 'nonzero' if name=='nonzero' and index==0 else 'normal')
        configuration=case/'configuration.json';probe.save(configuration,dict(aggregate_job_name=aggregate_name,mode=mode))
        output=case/'owned-job'
        def register(identity,*,destination=output,fail=(name=='before_resume' and index==0)):
            probe.save(destination/'before-resume.json',identity);registered.append(identity)
            if fail:raise RuntimeError('synthetic_before_resume_refusal')
        specifications.append(dict(id=case_id,worker=dict(python=sys.executable,entry=OWN/'cohort-probe592.py',
            arguments=['--probe',str(configuration)],output=output,memory_bytes=64*MIB if mode=='oom' else 256*MIB,
            maximum_processes=4,maximum_wall_seconds=360,before_resume=register)))
    def factory(**arguments):
        from Scripts.StructTrain.AxoneTimeLearner.windows_owned_worker import OwnedWorker
        job=OwnedWorker(**arguments);observations=[];bounded.install(job,observations)
        query_observations[str(job.output)]=observations;return job
    state=dict(released=False,ready=False,cancel_requested=False,cancel_subset=None,aggregate=None)
    ready_records={}
    def tick(active,finished):
        if state['released']:return {}
        if not state['ready']:
            if len(active)+len(finished)!=count:return {}
            if any(not (Path(row['output'])/'ready.json').is_file() for row in active.values()):return {}
            expected={}
            for case_id,row in active.items():
                value=probe.read(Path(row['output'])/'ready.json');ready_records[case_id]=value
                need(value['identity']['pid']==row['identity']['pid'] and value['identity']['creation_filetime']==
                    row['identity']['creation_filetime'] and value['identity']['job_name']==row['identity']['job_name'],
                    'actual_live_fixture_identity_bound_to_retained_handle')
                expected[value['identity']['pid']]=value['identity']
                expect_leaf=not (name=='memory_limit' and case_id=='case0')
                need(('leaf' in value) is expect_leaf,'expected_three_level_fixture_structure')
                if expect_leaf:
                    leaf=value['leaf'];need(leaf['own']['limits']['memory_bytes']==128*MIB and
                        leaf['own']['limits']['maximum_processes']==2 and leaf['parent']['current_process_is_member'] is True and
                        leaf['aggregate']['current_process_is_member'] is True,'actual_leaf_limits_and_two_ancestor_memberships')
                    expected[leaf['identity']['pid']]=leaf['identity']
            observation=probe.job_observation(aggregate_name)
            expected[os.getpid()]=observation['current_identity'];counts=verify_aggregate(observation,expected)
            if name=='ten':need(counts['logical_python_processes']==21 and counts['physical_members']==42,
                'ten_jobs_twenty_python_children_and_all_console_helpers')
            save(root/'aggregate-ready-observation.json',dict(complete=True,counts=counts,observation=observation))
            state.update(ready=True,aggregate=observation)
            if name=='cancel':state['cancel_requested']=True;return {'case0':'deliberate_owned_subset_cancel_control'}
        if name=='cancel' and state['cancel_subset'] is None:
            if not any(row['id']=='case0' for row in finished):return {}
            need(len(active)==9 and all(row['cancellation_requested'] is False for row in active.values()),'nine_siblings_untouched')
            observation=probe.job_observation(aggregate_name)
            expected={os.getpid():observation['current_identity']}
            for case_id in active:
                value=ready_records[case_id];expected[value['identity']['pid']]=value['identity']
                leaf=value['leaf'];expected[leaf['identity']['pid']]=leaf['identity']
            counts=verify_aggregate(observation,expected)
            need(counts['logical_python_processes']==19 and counts['physical_members']==38,'cancel_only_one_exact_owned_subtree')
            state['cancel_subset']=observation
        for row in active.values():probe.save(Path(row['output'])/'release.json',dict(release=True))
        state['released']=True;return {}
    runner=core.OwnedCohort(root=root,maximum_parallel=10,maximum_wall_seconds=420,
        cancellation_grace_seconds=0.,factory=factory,on_tick=tick)
    result=runner.run(specifications)
    save(root/'orchestration-result.json',result)
    save(root/'qualifier-state.json',state)
    need(result['execution_complete'] is result['all_started_jobs_closed'] is True and
        result['case_retries_performed']==0 and result['process_start_strategy']=='sequential_handle_safe' and state['ready'],
        'complete_finite_orchestration_without_replay')
    rows={row['id']:row for row in result['results']};need(set(rows)=={s['id'] for s in specifications},'every_declared_case_accounted')
    for case_id,row in rows.items():
        closed=row['result'];need(closed['all_processes_closed'] is True,'every_held_case_job_closed')
        if case_id=='case0' and name=='before_resume':
            need(row['started'] is False and row['start_cleanup_proven'] is True and closed['child_resumed'] is False and
                not (root/case_id/'owned-job/ready.json').exists(),'failed_pre_resume_cannot_execute_fixture_body')
        elif case_id=='case0' and name=='cancel':need(closed['execution']=='cancelled','explicit_owned_cancel_recorded')
        else:
            expected=7 if name=='nonzero' and case_id=='case0' else 43 if name=='memory_limit' and case_id=='case0' else 0
            need(closed['returncode']==expected and closed['validity']=='valid' and closed['descendants_terminated'] is False,
                'expected_closed_positive_or_negative_fixture')
    if name=='memory_limit':need(probe.read(root/'case0/owned-job/memory-limit-observation.json')['expected_allocation_refused'] is True,
        'actual_kernel_memory_limit_rejected96MiB_in64MiB_case')
    need(result['all_case_success'] is (name in ('single','ten')),'negative_control_not_reported_as_success')
    need(result['maximum_simultaneous_owned_cases']==(count-1 if name=='before_resume' else count),'actual_parallel_case_count')
    save(root/'control-result.json',dict(complete=True,scenario=name,orchestration=result,aggregate_observation=state['aggregate'],
        cancelled_subset_observation=state['cancel_subset'],registered_before_resume=registered,
        bounded_query_observations=query_observations,Native_executed=False,scientific_claims_created=False))
    return ref(root/'control-result.json')


def worker():
    value=dict(complete=False,finished=False,Native_executed=False,models_executed=False,scientific_claims_created=False,
        new_capacity_reservations_created=False,scientific_dispatch_admitted=False,P7_accepted=False,full_P8_accepted=False)
    try:
        own,p=ctx.declaration()
        core=load('P8_cohort592_core',OWN/'p8_owned_cohort.py')
        probe=load('P8_cohort592_probe',OWN/'cohort-probe592.py')
        bounded=load('P8_cohort592_bounded',OWN/'bounded_windows_job_membership.py')
        results=[scenario(name,core,probe,bounded) for name in p['scenarios']]
        inventory=[];total=0
        for path in sorted((ctx.out/'controls').rglob('*')):
            need(not path.is_symlink() and not path.is_junction(),'no_fixture_reparse_members')
            if not path.is_file():continue
            record=support.record(path);total+=record['bytes']
            need(len(inventory)<2000 and record['bytes']<=MIB and total<=16*MIB,'bounded_full_technical_fixture_archive')
            inventory.append(dict(name=path.relative_to(ctx.out).as_posix(),**record))
        audit=save(ctx.out/'fixture-inventory.json',dict(files=inventory,total_bytes=total,scientific_results=False))
        value.update(complete=True,producer_root=own['root_commit'],producer_bin=own['bin_commit'],
            scenarios=results,actual_scenarios=len(results),ten_simultaneous_owned_cases_verified=True,
            aggregate_nested_processes_verified=42,logical_python_processes_verified=21,technical_fixture_inventory=audit,
            scientific_parent_memory_budget_still_requires_its_own_admission=True)
    except Exception:value['error']=traceback.format_exc()
    value['finished']=True;save(ctx.out/'verification.json',value);return 0 if value['complete'] else 1


if __name__=='__main__':raise SystemExit(worker() if sys.argv[1:]==['--worker'] else ctx.run())

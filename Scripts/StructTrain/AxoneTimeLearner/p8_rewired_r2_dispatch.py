"""Explicit fixed-payload technical repeat of pre-Train failures652.

Qualification reads real admissions and resources but cannot create claims.
Production requires the closed qualification and exact critical source bytes.
"""
import json
import os
from pathlib import Path
import shutil
import socket
import sys
import time
import traceback

sys.dont_write_bytecode = True
from p8_local_cohort_dispatch import (load, need, shared, mapped, resources,
                                    resource_reason, bytes_in, C, D, SDK, GIB)
from p8_native_rewire_repeat import NATIVE, CHILD, PRIMARY, FP, ID

BASE = 'Configs/SpikeSamples/StructTrain/AxoneTimeLearner/P8/actual-TrainCal-inputs-v1/'
RAW647 = 'Docs/StructTrain/AxoneTimeLearner/Attempts/p8-pair679/'
RAW646 = 'Docs/StructTrain/AxoneTimeLearner/Attempts/p8-context646/'


def context(own, stage, mode):
    own = Path(own); sys.path.insert(0, str(own))
    support = load('P8_r2_support_'+str(os.getpid()), own/'p8_peer_control_support.py')
    descriptor = support.read(own/'source.json'); p = support.read(own/'protocol.json')
    need(mode in ('qualify', 'dispatch') and p['kind'] == 'axone_P8_rewired_R2_dispatch' and
         p['schema_version'] == 1 and p['stage'] == stage and p['mode'] == mode and p['node'] == 'AQUA3060' and
         p['native_limits'] == NATIVE and p['case_owner_limits'] == CHILD and p['primary_limits'] == PRIMARY and
         p['minimum_start_available_bytes'] == 16*GIB and p['minimum_run_available_bytes'] == 2*GIB and
         p['aggregate_primary_bytes'] == 12*GIB and p['minimum_disk_free_bytes'] == 64*GIB and
         p['old_scientific_output_headroom_bytes'] == 24*GIB and p['maximum_parallel'] == 2 and
         p['limits'] == (dict(memory_bytes=2*GIB, maximum_processes=16, maximum_wall_seconds=1800)
                        if mode == 'qualify' else
                        dict(memory_bytes=12*GIB, maximum_processes=64, maximum_wall_seconds=199800)) and
         p['Native_allowed'] is (mode == 'dispatch') and p['new_tickets_allowed'] is False and
         p['automatic_retry_allowed'] is p['independent_Test_allowed'] is p['full_P8_accepted'] is False,
         'rewired_R2_finite_policy')
    need((mode == 'qualify' and p['qualification'] is None) or
         (mode == 'dispatch' and type(p['qualification']) is dict), 'explicit_R2_qualification')
    ctx = support.PeerControl(stage, Path(descriptor['entry_record']['path']), p, source_files=13)
    need(ctx.node == 'AQUA3060' and ctx.own == own, 'rewired_R2_owned_source')
    return ctx, support, p


def git_record(ctx, support, own, path, workspace):
    need(Path(path).read_bytes() == ctx.blob(ctx.receiver/'Bin', own['bin_commit'], workspace),
         'rewired_R2_actual_proof_matches_Git')
    return support.read(path)


def runtime(ctx,support,root):
    own=support.read(ctx.own/'source.json')
    proof=git_record(ctx,support,own,C/'p8-peer676-aqua3060-01/verification.json',
        'Docs/StructTrain/AxoneTimeLearner/Attempts/p8-longwall676/verification.json')
    owner=git_record(ctx,support,own,C/'p8-peer676-aqua3060-01/owner.json',
        'Docs/StructTrain/AxoneTimeLearner/Attempts/p8-longwall676/owner.json')
    need(proof['complete'] is proof['longwall_candidate_verified'] is True and support.natural(owner), 'rewired_R2_closed676_runtime')
    from Scripts.StructTrain.TimeLearner.process_runner import verify_runtime
    from Scripts.StructTrain.TimeLearner.runtime import source_closure
    ref=proof['runtime_manifest'];need(support.record(ref['path'])=={k:ref[k] for k in ('bytes','sha256')},'rewired_R2_exact_runtime_manifest')
    manifest=support.read(ref['path']);verify_runtime(manifest)
    need(manifest['runtime_fingerprint']==FP and source_closure(SDK)==manifest['source_closure'],'rewired_R2_actual_payload_and_clean_SDK')
    fixture=manifest['compiled_fixture_context']
    need(source_closure(Path(fixture['compiled_fixture_source_root']))==fixture['compiled_fixture_closure'] and
        fixture['fixture_is_alias'] is False and fixture['INI_bytes_unchanged'] is True,'rewired_R2_real_compiled_fixture_SDK')
    return manifest


def admitted_cases(ctx,support,p,root,*,require_unstarted):
    own=support.read(ctx.own/'source.json');prefix=C/'p8-peer679-aqua3060-01'
    proof=git_record(ctx,support,own,prefix/'verification.json','Docs/StructTrain/AxoneTimeLearner/Attempts/p8-pair679/verification.json')
    owner=git_record(ctx,support,own,prefix/'owner.json','Docs/StructTrain/AxoneTimeLearner/Attempts/p8-pair679/owner.json')
    need(proof['complete'] is proof['reservations_created'] is True and proof['cases']==2 and proof['controls_rejected']==10 and
        proof['retained_original_files_verified']==367 and proof['first_claim_consumed'] is proof['Native_executed'] is False and
        support.natural(owner),'rewired_R2_closed678_admission')
    binding=load('rewired_R2_pure_binding_'+str(os.getpid()),ctx.own/'p8_native_rewire_repeat.py')
    manifest=runtime(ctx,support,root);rows=[];values=[]
    context_root=C/'p8-reader646-context-frozen-01';inventory=context_root/'module-inventory.json'
    records=git_record(ctx,support,own,inventory,
        'Configs/SpikeSamples/StructTrain/AxoneTimeLearner/P8/interleaved-reader-context-v1/context646.json')['records']
    need(len(records)==25 and all(support.record(context_root/'modules'/name)==ref for name,ref in records.items()),'rewired_R2_unchanged_frozen646_readers')
    from Scripts.StructTrain.AxoneTimeLearner.main_capacity import DiskCapacity
    pool=DiskCapacity(C/'bound-runtime-control-primary-capacity-v1');need(pool.capability['capacity_bytes']==96*GIB,'rewired_R2_original_capacity')
    for label in ('seq','roundrobin'):
        case='p8s_span25_r02_cyclic_o0_uniform_managed_'+label;path=prefix/case/'admission.json'
        a=git_record(ctx,support,own,path,'Docs/StructTrain/AxoneTimeLearner/Attempts/p8-pair679/'+label+'-admission.json')
        raw=ctx.blob(ctx.receiver/'Bin',own['bin_commit'],BASE+case+'-679.json')
        need(raw==Path(a['runtime_case']['path']).read_bytes() and support.record(a['runtime_case']['path'])=={k:a['runtime_case'][k] for k in ('bytes','sha256')},'rewired_R2_exact_published_case')
        original=ctx.blob(ctx.receiver/'Bin',own['bin_commit'],BASE+case+'-647.json')
        claim=Path(a['first_claim']);value=json.loads(raw)
        binding.validate(value,original,label,a['runtime_authority'],a['technical_repeat_lineage'],manifest,a['central_capacity_admission'],
                         claim_exists=claim.parent.exists() if require_unstarted else False)
        need(a['physical_execution_sha256']==value['planned_physical_execution_sha256'] and
            claim==D/'PrimaryClaims/P8PrivateTrainCal'/a['physical_execution_sha256']/'first-native-claim.json' and
            a['native_limits']==NATIVE and a['outer_limits']==CHILD and a['primary_limits']==PRIMARY and a['native_ID']==ID and
            a['scientific_runtime_fingerprint']==FP and a['execution_node']=='AQUA3060' and
            a['first_claim_consumed'] is a['automatic_retry_allowed'] is a['independent_Test_admitted'] is False,'rewired_R2_exact_admission_scope')
        old=a['technical_repeat_lineage']['original_claim'];need(support.record(old['path'])=={k:old[k] for k in ('bytes','sha256')},'rewired_R2_old_consumed_claim_unchanged')
        ticket=Path(a['capacity_ticket']['path']);need(support.record(ticket)=={k:a['capacity_ticket'][k] for k in ('bytes','sha256')},'rewired_R2_same_new_ticket')
        admitted=pool.admit(ticket,case_id=case,root_commit=binding.REALM,storage_id=pool.capability['storage_id'],minimum_bytes=8*GIB)
        need(admitted['ticket']==a['central_capacity_admission']['ticket'] and admitted['ticket_record']==a['central_capacity_admission']['ticket_record'],'rewired_R2_current_capacity_admission')
        receiver=Path(a['receiver_reference']['path']);need(support.record(receiver)=={k:a['receiver_reference'][k] for k in ('bytes','sha256')},'rewired_R2_exact_receiver_archive')
        rows.append(dict(admission=a,configuration_raw=raw,configuration=value,claim=claim,receiver=receiver,admission_path=path));values.append(value)
    for field in ('training_binding','calibration_declaration','source_evaluation_record'):
        need(binding.canonical(values[0][field])==binding.canonical(values[1][field]),'rewired_R2_identical_pair_'+field)
    need(rows[0]['claim']!=rows[1]['claim'],'rewired_R2_distinct_new_claims')
    return rows

def critical(ctx, support, own):
    return {r['name']:support.record(ctx.own/r['name']) for r in own['files']
            if r['name'] not in (ctx.entry.name, 'Register-AxoneOwnedPipeline.ps1')}


def qualification_worker(ctx, support, p):
    state = dict(complete=False, Native_executed=False, first_claim_consumed=False, full_P8_accepted=False)
    try:
        own, _ = ctx.declaration(); root = shared(support, ctx.node)
        rows = admitted_cases(ctx, support, p, root, require_unstarted=True)
        manifest = runtime(ctx, support, root)
        controls = []
        for label, available, total, free, start, expected in [
            ('start_exact',16*GIB,0,100*GIB,True,None),
            ('start_low',16*GIB-1,0,100*GIB,True,'minimum_available_physical_memory'),
            ('run_exact',2*GIB,0,64*GIB,False,None),
            ('run_low',2*GIB-1,0,64*GIB,False,'minimum_available_physical_memory'),
            ('disk_start_low',16*GIB,0,100*GIB-1,True,'minimum_disk_headroom'),
            ('disk_run_low',16*GIB,0,64*GIB-1,False,'minimum_disk_headroom'),
            ('quota',16*GIB,12*GIB,100*GIB,False,'aggregate_primary_quota')]:
            reason = resource_reason(p,dict(total_physical_bytes=32*GIB,available_physical_bytes=available),total,free,starting=start)
            need(reason == expected,'rewired_R2_resource_'+label); controls.append(dict(label=label,reason=reason))
        guard = load('r2_qualification_guard', ctx.own/'p8_rewired_longwall_output_guard.py')
        sample = ctx.out/'guard-control'; sample.mkdir(exist_ok=False)
        instance = guard.make_guard(sample, p, manifest)
        memory = load('r2_qualification_memory', ctx.own/'p8_server15_cohost_resources.py')
        memory.LANE = dict(name='P8_rewired_R2_pair679_AQUA3060', minimum_available_before_start_bytes=2*GIB,
                           minimum_available_during_run_bytes=2*GIB, only_own_cancel_file_written=True)
        monitor = memory.MemoryGuard(instance, memory_provider=resources)
        preflight = monitor.preflight()
        need(instance.limits['maximum_wall_seconds'] == 187200 and
             instance.wall_ownership['legacy_constructor_wall_projection'] == 86400,
             'rewired_R2_actual52h_not_legacy_projection')
        state.update(complete=True, producer_root=own['root_commit'], producer_bin=own['bin_commit'],
                     actual_configurations_read=len(rows), resource_controls=controls,
                     critical_source_records=critical(ctx,support,own), actual_resource_snapshot=resources(),
                     longwall_guard=instance.report(), actual_combined_memory_guard_preflight=preflight,
                     combined_guard_report=monitor.report(), new_tickets_created=False, scientific_dispatch_admitted=False)
    except Exception: state['error'] = traceback.format_exc()
    state['finished'] = True; support.save(ctx.out/'verification.json',state)
    return 0 if state['complete'] else 1


def require_qualification(ctx, support, p, root):
    q = p['qualification']; directory = Path(q['directory'])
    need(directory == C/'p8-peer680-aqua3060-01', 'rewired_R2_exact_qualification_directory')
    need(support.record(directory/'verification.json') == q['proof'] and
         support.record(directory/'owner.json') == q['owner'], 'rewired_R2_qualified_receipts')
    proof = support.read(directory/'verification.json'); owner = support.read(directory/'owner.json')
    need(proof['complete'] is True and proof['producer_root'] == q['producer_root'] and
         proof['actual_configurations_read'] == 2 and len(proof['resource_controls']) == 7 and
         proof['actual_combined_memory_guard_preflight']['lane']['minimum_available_before_start_bytes'] == 2*GIB and
         proof['Native_executed'] is proof['first_claim_consumed'] is False and support.natural(owner) and
         proof['critical_source_records'] == critical(ctx,support,support.read(ctx.own/'source.json')),
         'rewired_R2_closed_qualification_and_same_actual_code')


def main(own, stage, mode):
    ctx, support, p = context(own, stage, mode)
    if sys.argv[1:] == ['--worker']:
        return qualification_worker(ctx,support,p) if mode == 'qualify' else dispatch_worker(ctx,support,p)
    need(not sys.argv[1:], 'rewired_R2_explicit_entry')
    return ctx.run()


def case_worker(own,entry):
    # OwnedWorker deliberately sets cwd to this unique job directory.
    directory=Path.cwd().parent;launch=json.loads((directory/'case-launch.json').read_bytes())
    ctx,support,p=context(own,launch['stage'],'dispatch')
    state=dict(kind='axone_P8_rewired_R2_case',schema_version=1,complete=False,finished=False,
        Native_executed=False,first_claim_consumed=False,independent_Test_executed=False,full_P8_accepted=False)
    monitor=None
    try:
        descriptor,_=ctx.declaration();root=shared(support,ctx.node)
        rows=admitted_cases(ctx,support,p,root,require_unstarted=False)
        matches=[r for r in rows if r['admission']['case_id']==launch['case_id']];need(len(matches)==1,'one_declared_child')
        row=matches[0];a=row['admission'];claim=row['claim'];need(not claim.parent.exists(),'claim_absent_immediately_before_launch')
        need(directory==Path(launch['primary']) and directory.name==a['attempt_id'] and
            launch['source_root']==descriptor['root_commit'] and launch['source_bin']==descriptor['bin_commit'],'exact_owned_case_directory_and_source')
        state.update(case_id=a['case_id'],attempt_id=a['attempt_id'],producer_root=descriptor['root_commit'],
            producer_bin=descriptor['bin_commit'],physical_execution_sha256=a['physical_execution_sha256'])
        manifest=runtime(ctx,support,root);support.save(directory/'runtime.json',manifest)
        inputs=directory/'inputs';inputs.mkdir(exist_ok=False);data=[]
        for name,filename in [('P8_private_train_cal_case','runtime-case.json'),('P8_receiver_reference','receiver-reference.json')]:
            target=inputs/filename
            if filename=='runtime-case.json':target.write_bytes(row['configuration_raw'])
            else:shutil.copyfile(row['receiver'],target)
            data.append(dict(name=name,**support.ref(target)))
        guard=load('P8_cohort_guard_'+str(os.getpid()),ctx.own/'p8_rewired_longwall_output_guard.py')
        memory=load('P8_cohort_memory_'+str(os.getpid()),ctx.own/'p8_server15_cohost_resources.py')
        memory.LANE=dict(name='P8_rewired_R2_pair679_'+ctx.node,minimum_available_before_start_bytes=2*GIB,
            minimum_available_during_run_bytes=2*GIB,only_own_cancel_file_written=True)
        monitor=memory.MemoryGuard(guard.make_guard(directory,p,manifest),memory_provider=resources)
        support.save(directory/'resource-preflight.json',monitor.preflight())
        from Scripts.StructTrain.TimeLearner.native_gate import run_native_gate,supported_specification,audit_junit
        specification=dict(kind='timelearner_native_test_gate',schema_version=8,runtime_manifest=str(directory/'runtime.json'),
            source_root=str(SDK),expected_test_ids=[ID],maximum_wall_seconds=187200,asan_options='',
            cooperative_runtime_capture=True,process_limits=dict(memory_bytes=6*GIB,maximum_processes=16),
            worker_lock=str(directory/'native-worker.lock'),artifact_directories={},data_inputs=data)
        need(supported_specification(specification),'unchanged_supported_scientific_gate');support.save(directory/'gate-specification.json',specification)
        ownership=load('P8_cohort_child_owner_'+str(os.getpid()),ctx.own/'p8_private_claim_ownership.py')
        observed=ownership.current_owner(directory/'owned-job',entry,CHILD)
        need(not (directory/'cohort-cancel.json').exists() and not (directory/'resource-cancel.json').exists(),
            'cohort_has_not_cancelled_this_child')
        first=dict(kind='axone_P8_private_TrainCal_first_physical_claim',schema_version=2,
            physical_execution_sha256=a['physical_execution_sha256'],case_id=a['case_id'],attempt_id=a['attempt_id'],
            execution_node=ctx.node,producer_root=descriptor['root_commit'],producer_bin=descriptor['bin_commit'],
            original_coordinator=observed,original_gate_specification=support.ref(directory/'gate-specification.json'),
            runtime_fingerprint=FP,capacity_admission=a['central_capacity_admission'],data_inputs=data,
            exact_Git_configuration=a['runtime_case'],central679_admission=support.ref(row['admission_path']),
            aggregate_cohort_binding=launch['aggregate_binding'],technical_repeat_lineage=a['technical_repeat_lineage'],automatic_native_retry_allowed=False,
            independent_Test_available_to_training=False,actual_parent_archive=None,full_P8_accepted=False)
        claim.parent.mkdir(parents=True,exist_ok=False);state['first_claim_consumed']=True
        support.save(claim,first);shutil.copyfile(claim,directory/'first-native-claim.json')
        def watch(sample):
            # The parent writes a separate request. Only this child's Native
            # monitor writes resource-cancel, avoiding a two-writer race with
            # the qualified file/memory guard's exclusive-create operation.
            if (directory/'cohort-cancel.json').exists():
                if not monitor.cancel.exists():support.save(monitor.cancel,support.read(directory/'cohort-cancel.json'))
                return
            monitor(sample)
        gate=run_native_gate(directory/'gate-specification.json',directory/'native-gate',monitor=watch,cancel_file=monitor.cancel)
        closed=support.read(directory/'native-gate/process/result.json');state.update(gate=gate,native_process=closed,
            Native_executed=(directory/'native-gate/process/owned-process.json').is_file())
        need(closed['all_processes_closed'] is True and gate['validity']=='valid' and gate['assertion_status'] in ('passed','failed'),
            'closed_Native_including_scientific_negative')
        need(audit_junit(directory/'native-gate/native.xml',[ID],full_names=True)==gate['inventory'],'one_exact_case_body')
        runtime(ctx,support,root)
        need(support.record(claim)==support.record(directory/'first-native-claim.json') and
            all(support.record(r['path'])=={k:r[k] for k in ('bytes','sha256')} for r in data),'unchanged_claim_and_inputs')
        state.update(complete=True,native_checks_passed=gate['assertion_status']=='passed',
            scientific_reading_complete=False,publication_and_independent_reading_still_required=True)
    except Exception:state['error']=traceback.format_exc()
    if monitor is not None:
        try:state['resource_report']=monitor.report()
        except Exception:state.update(complete=False,resource_report_error=traceback.format_exc())
    state['finished']=True;support.save(directory/'result.json',state);return 0 if state['complete'] else 1



def dispatch_worker(ctx,support,p):
    state=dict(complete=False,finished=False,Native_executed=False,full_P8_accepted=False)
    try:
        own,_=ctx.declaration();root=shared(support,ctx.node);rows=admitted_cases(ctx,support,p,root,require_unstarted=True)
        require_qualification(ctx,support,p,root)
        runtime(ctx,support,root)
        primary=D/'Cohorts/p8-rewired-R2-pair679-aqua3060-01'
        primary.mkdir(parents=True,exist_ok=False)
        reason=resource_reason(p,resources(),0,shutil.disk_usage(primary).free,starting=True);need(reason is None,'host_preflight_'+str(reason))
        ownership=load('P8_cohort_parent_owner',ctx.own/'p8_private_claim_ownership.py')
        aggregate=ownership.current_owner(ctx.job,ctx.entry,p['limits'])
        aggregate_ref=support.save(ctx.out/'aggregate-preflight.json',dict(complete=True,current_owned_aggregate=aggregate,
            memory=resources(),new_aggregate_budget_bytes=12*GIB,
            primary_root=str(primary),new_lane_lock=str(C/('p8-rewired-R2-pair679-'+ctx.node.lower()+'.lock')),
            old_locks_or_limits_modified=False,qualification=support.ref(Path(p['qualification']['directory'])/'verification.json')))
        core=load('P8_cohort_scheduler',ctx.own/'p8_owned_cohort.py')
        bounded=load('P8_cohort_membership',ctx.own/'bounded_windows_job_membership.py')
        from Scripts.StructTrain.AxoneTimeLearner.windows_owned_worker import OwnedWorker
        from Scripts.StructTrain.AxoneTimeLearner.run_main_evaluation_pipeline import exclusive_dispatch
        specifications=[];observations={};completed=set();last=[0.]
        for row in rows:
            a=row['admission'];directory=primary/a['attempt_id'];directory.mkdir(exist_ok=False)
            support.save(directory/'case-launch.json',dict(stage=ctx.stage,case_id=a['case_id'],primary=str(directory),
                source_root=own['root_commit'],source_bin=own['bin_commit'],aggregate_binding=aggregate_ref))
            specifications.append(dict(id=a['case_id'],worker=dict(python=sys.executable,entry=ctx.own/'execute-rewired-r2-case.py',
                arguments=['--worker'],output=directory/'owned-job',**CHILD)))
        def factory(**arguments):
            job=OwnedWorker(**arguments);obs=[];bounded.install(job,obs);observations[str(job.output)]=obs;return job
        def request_cancel(spec,reason):
            path=Path(spec['worker']['output']).parent/'cohort-cancel.json'
            if not path.exists():support.save(path,dict(kind='axone_P8_owned_cohort_cancel',reason=reason,only_own_case=True))
        def tick(active,finished):
            for record in finished:
                if record['id'] in completed:continue
                completed.add(record['id']);case=next(s for s in specifications if s['id']==record['id'])
                directory=Path(case['worker']['output']).parent
                support.save(directory/'owner.json',record['result'])
                result=support.read(directory/'result.json') if (directory/'result.json').is_file() else None
                execution=directory/'execution-context';execution.mkdir(exist_ok=False)
                for name in [r['name'] for r in own['files']]+['source.json','protocol.json','source-packet-verification.json']:
                    before=support.record(ctx.own/name);shutil.copyfile(ctx.own/name,execution/name)
                    need(support.record(execution/name)==before,'exact_closed_child_execution_context')
                support.save(directory/'closed-controller.json',dict(complete=record['result']['all_processes_closed'],
                    producer_root=own['root_commit'],producer_bin=own['bin_commit'],actual_closed_owner=record['result'],
                    case_result=support.ref(directory/'result.json') if result is not None else None,
                    case_complete=result is not None and result['complete'],Native_replayed=False,
                    scientific_reading_complete=False,original_primary=str(directory)))
            if time.monotonic()-last[0]<1.:return {}
            last[0]=time.monotonic();memory=resources();total=bytes_in(primary);free=shutil.disk_usage(primary).free
            reason=resource_reason(p,memory,total,free,starting=False)
            # A cohort heartbeat is bounded metadata, never a proof of exit.
            if not hasattr(tick,'last_heartbeat') or time.monotonic()-tick.last_heartbeat>=60 or reason:
                tick.last_heartbeat=time.monotonic();raw=(json.dumps(dict(utc_unix=time.time(),active=active,
                    finished=list(completed),memory=memory,total_primary_bytes=total,free_bytes=free,stop_reason=reason))+'\n').encode()
                need(len(raw)<=16384,'bounded_heartbeat')
                with (ctx.out/'progress.jsonl').open('ab') as stream:stream.write(raw)
            return {key:reason for key in active} if reason else {}
        with exclusive_dispatch(C/('p8-rewired-R2-pair679-'+ctx.node.lower()+'.lock')):
            result=core.OwnedCohort(root=primary,maximum_parallel=len(rows),maximum_wall_seconds=198000,
                cancellation_grace_seconds=30.,poll_seconds=.25,factory=factory,on_tick=tick,request_cancel=request_cancel).run(specifications)
        tick({},tuple(result['results']))
        support.save(ctx.out/'orchestration.json',result)
        support.save(ctx.out/'case-membership-query.json',observations)
        state.update(complete=result['execution_complete'],producer_root=own['root_commit'],producer_bin=own['bin_commit'],
            Native_executed=any((Path(s['worker']['output']).parent/'native-gate/process/owned-process.json').exists() for s in specifications),
            original_primary_root=str(primary),all_cases_closed=result['all_started_jobs_closed'],
            all_case_controllers_success=result['all_case_success'],publication_and_independent_reading_still_required=True)
    except Exception:state['error']=traceback.format_exc()
    state['finished']=True;support.save(ctx.out/'result.json',state);return 0 if state['complete'] else 1



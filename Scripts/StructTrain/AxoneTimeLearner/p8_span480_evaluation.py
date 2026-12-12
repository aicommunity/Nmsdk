"""One frozen480 Evaluation, with a separate model-free admission audit."""
from contextlib import redirect_stdout
import copy
import io
import json
from pathlib import Path
import shutil
import sys
import traceback
from types import SimpleNamespace

C=Path(r'C:\Projects\nmsdk-axone-control')
D=Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
GIB=1024**3
CASE='p8eval_span480_r01_same_o7_uniform_managed_seq'
ATTEMPT='p8-evaluation705-n15-span480-r01-seq-01'
CONFIG='Configs/SpikeSamples/StructTrain/AxoneTimeLearner/P8/actual-frozen-evaluation-v1/'+CASE+'-705.json'
RAW='Docs/StructTrain/AxoneTimeLearner/Attempts/p8-admission705/'
FP='c1a0ad778f91b386f3f33a463221dd321473da9ab97d4fbd2b1fcc85edbf8d6c'
KEY='b80e8011c93a9c3e8a2e3e0709b31c2d69cb1368eb1eb13540fd23749b9a369f'
ID='AxoneP8ScientificEvaluation.ImportsFrozenModelAndCapturesDeclaredPhases'
NATIVE=dict(memory_bytes=6*GIB,maximum_processes=16,maximum_wall_seconds=159600)
OWNER=dict(memory_bytes=8*GIB,maximum_processes=32,maximum_wall_seconds=170400)
PRIMARY=D/'Cohorts/p8-frozen-evaluation705-aqua3060-01'/ATTEMPT


def need(condition,reason):
    if not condition:raise ValueError('p8_frozen480_'+reason)


def semantics(row):
    need(row['case_id']==CASE and row['attempt_id']==ATTEMPT and row['span_ms']==480 and
        row['execution_node']=='AQUA3060' and row['physical_execution_sha256']==KEY and
        row['scientific_runtime_fingerprint']==FP and row['native_ID']==ID,'exact_scientific_condition')
    need(row['expected_windows']==266 and row['expected_fresh_imports']==2 and
        row['native_limits']==NATIVE and row['owner_limits']==OWNER,'complete_phases_and_budgets')
    need(row['primary_limits']==dict(maximum_primary_bytes=6*GIB,maximum_log_bytes=64*1024**2,
        minimum_free_bytes=64*GIB,guard_poll_seconds=1.),'exact_primary_output_budget')
    need(row['Train_allowed'] is row['Cal_allowed'] is row['automatic_native_retry_allowed'] is False,
        'frozen_only_no_retraining_or_replay')
    need(row['first_claim']==str(D/'PrimaryClaims/P8PostCalEvaluation'/KEY/'first-native-claim.json') and
        [v['name'] for v in row['data_inputs']]==['P8_export_manifest','P8_external_freeze','P8_frozen_archive',
            'P8_calibration_report','P8_evaluation_phase_packet'],'exact_claim_and_five_inputs')


def resources_reason(memory,free,*,starting):
    if memory['total_physical_bytes']<29*GIB:return 'host_physical_capacity'
    if memory['available_physical_bytes']<(12*GIB if starting else 2*GIB):return 'minimum_available_memory'
    if free<(64*GIB+(6*GIB if starting else 0)):return 'minimum_disk_headroom'
    return None


def gather(ctx,support,p):
    own,_=ctx.declaration();base=C/'p8-peer705-aqua3060-01'
    for name in ('verification.json','owner.json','admission.json'):
        need((base/name).read_bytes()==ctx.blob(ctx.receiver/'Bin',own['bin_commit'],RAW+name),'exact_closed705_'+name)
    receipt=support.read(base/'verification.json')
    need(support.natural(support.read(base/'owner.json')) and receipt['complete'] is receipt['reservations_created'] is True and
        receipt['Native_executed'] is receipt['models_executed'] is receipt['first_claim_consumed'] is False,
        'actual_model_free705_reservation')
    raw=ctx.blob(ctx.receiver/'Bin',own['bin_commit'],CONFIG)
    need(raw==(base/'admission.json').read_bytes(),'exact_published_runtime_admission')
    row=json.loads(raw);semantics(row)
    need(p['native_limits']==row['native_limits'] and p['primary_limits']==row['primary_limits'],
        'policy_matches_admitted_execution_budgets')
    need(not Path(row['first_claim']).parent.exists(),'first_physical_claim_unconsumed')
    for item in row['data_inputs']:
        need(support.record(item['path'])=={k:item[k] for k in ('bytes','sha256')},'exact_original_frozen_input')
    ticket=row['capacity_ticket'];need(support.record(ticket['path'])=={k:ticket[k] for k in ('bytes','sha256')},'exact_output_ticket')
    from Scripts.StructTrain.AxoneTimeLearner.main_capacity import DiskCapacity
    pool=DiskCapacity(C/'p8-frozen-evaluation705-capacity-v1')
    actual=pool.admit(ticket['path'],case_id=CASE,root_commit='686dbaf1267f2844f9eab939038617f0e9f7ae5c',
        storage_id='7d37d9df-beda-4bdd-9cc2-7068e364f154',minimum_bytes=8*GIB)
    need(actual['ticket']==row['central_capacity_admission']['ticket'],'same_original705_allocation')
    from Scripts.StructTrain.TimeLearner.process_runner import verify_runtime
    from Scripts.StructTrain.TimeLearner.runtime import source_closure
    manifest=support.read(D/'Reviews/p8-longwall-runtime519-01/runtime.json');verify_runtime(manifest)
    need(manifest['runtime_fingerprint']==FP and source_closure(support.SDK)==manifest['source_closure'],'unchanged_scientific_runtime')
    return own,row,manifest


def parent_archive(ctx,support,row):
    import p8_minipc_traincal480_archive as archive
    primary=Path(row['accepted_TrainCal_reading']['original_primary'])
    status=archive.terminal(primary)
    need(status['positive_closed_Native_evidence_complete'] is True,'original_positive_closed_TrainCal_archive')
    sealer=support.load('frozen480_original_sealer',ctx.own/'Seal-Server15Attempt.py')
    pointer=Path(row['accepted_TrainCal_reading']['pointer']['path'])
    need(support.record(pointer)=={k:row['accepted_TrainCal_reading']['pointer'][k] for k in ('bytes','sha256')},'same_accepted645_pointer')
    with redirect_stdout(io.StringIO()):
        sealer.verify(SimpleNamespace(data_root=D,archive_id='7d37d9df-beda-4bdd-9cc2-7068e364f154',
            maximum_bytes=8*GIB,maximum_files=50000,verify_pointer=pointer))
    return dict(original_contract_revalidated=True,sealed_inventory_verified=True,
        pointer=support.ref(pointer),status=status,TrainCal_reexecuted=False)


def critical(ctx,support,own):
    return {r['name']:support.record(ctx.own/r['name']) for r in own['files'] if r['name'] not in
        (ctx.entry.name,'Register-AxoneOwnedPipeline.ps1')}


def qualification(ctx,support,p):
    value=dict(complete=False,models_executed=False,Native_executed=False,first_claim_consumed=False,
        new_reservations_created=False,scientific_dispatch_admitted=False)
    try:
        own,row,manifest=gather(ctx,support,p);original=parent_archive(ctx,support,row)
        import p8_private_claim_ownership as ownership
        import p8_server15_cohost_resources as host
        actor=ownership.current_owner(ctx.job,ctx.entry,p['limits']);memory=host.memory_status()
        free=shutil.disk_usage(D).free
        need(resources_reason(memory,free,starting=True) is None,'actual_host_preflight')
        faults=[]
        for key,bad in [('case_id','other'),('span_ms',25),('execution_node','MINIPC'),('native_ID','Other.Test'),
            ('expected_windows',265),('expected_fresh_imports',1),('Train_allowed',True),('Cal_allowed',True),
            ('automatic_native_retry_allowed',True),('first_claim','different')]:
            changed=copy.deepcopy(row);changed[key]=bad
            try:semantics(changed)
            except ValueError:faults.append(key)
            else:raise ValueError('invalid_frozen480_condition_accepted_'+key)
        boundaries=[]
        for label,available,disk,starting,expected in [
            ('start_exact',12*GIB,70*GIB,True,None),('start_low',12*GIB-1,70*GIB,True,'minimum_available_memory'),
            ('run_exact',2*GIB,64*GIB,False,None),('run_low',2*GIB-1,64*GIB,False,'minimum_available_memory'),
            ('disk_low',12*GIB,70*GIB-1,True,'minimum_disk_headroom')]:
            actual=resources_reason(dict(total_physical_bytes=32*GIB,available_physical_bytes=available),disk,starting=starting)
            need(actual==expected,'resource_boundary_'+label);boundaries.append(dict(label=label,reason=actual))
        value.update(complete=True,producer_root=own['root_commit'],producer_bin=own['bin_commit'],
            original_contract=original,actual_available_memory=memory,actual_free_bytes=free,
            current_qualified_owner=actor,semantic_faults_rejected=faults,resource_controls=boundaries,
            critical_source_records=critical(ctx,support,own),exact_admission=support.ref(C/'p8-peer705-aqua3060-01/admission.json'))
    except Exception:value['error']=traceback.format_exc()
    value['finished']=True;support.save(ctx.out/'verification.json',value)
    return 0 if value['complete'] else 1


def execute(ctx,support,p):
    """The current OwnedWorker is the case owner, with its Job files on E:."""
    value=dict(kind='axone_P8_frozen480_Evaluation_case',schema_version=1,complete=False,
        first_claim_consumed=False,Native_executed=False,Train_executed=False,Cal_executed=False,
        full_P8_accepted=False,scientific_reading_complete=False)
    monitor=None
    try:
        need(ctx.job==PRIMARY/'owned-job' and p['limits']==OWNER and p['Native_allowed'] is True,
            'exact_single_owned_scientific_case')
        own,row,manifest=gather(ctx,support,p)
        q=p['qualification'];directory=Path(q['directory'])
        for name,key in [('verification.json','proof'),('owner.json','owner')]:
            need(support.record(directory/name)==q[key],'exact_closed_qualification')
        verified=support.read(directory/'verification.json')
        need(support.natural(support.read(directory/'owner.json')) and verified['complete'] is True and
            verified['Native_executed'] is verified['models_executed'] is verified['first_claim_consumed'] is False and
            verified['critical_source_records']==critical(ctx,support,own) and
            len(verified['semantic_faults_rejected'])==10 and len(verified['resource_controls'])==5,
            'same_qualified_code_and_exact_actual_controls')
        need(set(p.name for p in PRIMARY.iterdir())=={'owned-job'},'fresh_primary_with_only_current_Job')
        original=parent_archive(ctx,support,row)
        import p8_private_claim_ownership as ownership
        import p8_server15_cohost_resources as host
        from Scripts.StructTrain.AxoneTimeLearner.run_main_evaluation_pipeline import exclusive_dispatch
        from Scripts.StructTrain.TimeLearner.native_gate import run_native_gate,supported_specification,audit_junit
        from p8_longwall_output_guard import make_guard
        with exclusive_dispatch(D/'Locks/p8-frozen480-705-owner.lock'):
            memory=host.memory_status()
            need(resources_reason(memory,shutil.disk_usage(D).free,starting=True) is None,'actual_host_preflight')
            actor=ownership.current_owner(ctx.job,ctx.entry,OWNER)
            support.save(PRIMARY/'parent-archive-preflight.json',original)
            support.save(PRIMARY/'wrapper-resource-preflight.json',dict(memory=memory,current_owner=actor,
                old_processes_or_limits_modified=False,new_case_only=True))
            support.save(PRIMARY/'runtime.json',manifest);support.save(PRIMARY/'accepted-admission.json',row)
            execution=PRIMARY/'execution-context';execution.mkdir(exist_ok=False)
            for name in [r['name'] for r in own['files']]+['source.json','protocol.json','source-packet-verification.json']:
                shutil.copyfile(ctx.own/name,execution/name)
                need(support.record(execution/name)==support.record(ctx.own/name),'retained_actual_source_bytes')
            inputs=PRIMARY/'inputs';inputs.mkdir(exist_ok=False);data=[]
            for item in row['data_inputs']:
                target=inputs/item['name'];shutil.copyfile(item['path'],target)
                need(support.record(target)=={k:item[k] for k in ('bytes','sha256')},'exact_staged_frozen_bytes')
                data.append(dict(name=item['name'],**support.ref(target)))
            monitor=make_guard(PRIMARY,p,manifest)
            support.save(PRIMARY/'resource-preflight.json',monitor.preflight())
            specification=dict(kind='timelearner_native_test_gate',schema_version=8,runtime_manifest=str(PRIMARY/'runtime.json'),
                source_root=str(support.SDK),expected_test_ids=[ID],maximum_wall_seconds=NATIVE['maximum_wall_seconds'],
                asan_options='',cooperative_runtime_capture=True,
                process_limits={k:NATIVE[k] for k in ('memory_bytes','maximum_processes')},
                worker_lock=str(PRIMARY/'native-worker.lock'),artifact_directories={},data_inputs=data)
            need(supported_specification(specification),'qualified_scientific_gate')
            support.save(PRIMARY/'gate-specification.json',specification)
            claim=Path(row['first_claim'])
            first=dict(kind='axone_P8_frozen480_first_physical_claim',schema_version=1,
                physical_execution_sha256=KEY,case_id=CASE,attempt_id=ATTEMPT,execution_node='AQUA3060',
                producer_root=own['root_commit'],producer_bin=own['bin_commit'],original_coordinator=actor,
                original_gate_specification=support.ref(PRIMARY/'gate-specification.json'),runtime_fingerprint=FP,
                capacity_admission=row['central_capacity_admission'],data_inputs=data,original_parent_inputs=row['data_inputs'],
                accepted_parent_scope=row['accepted_parent_scope'],exact_admission=support.ref(PRIMARY/'accepted-admission.json'),
                qualification=q,Train_allowed=False,Cal_allowed=False,automatic_native_retry_allowed=False)
            claim.parent.mkdir(parents=True,exist_ok=False);value['first_claim_consumed']=True
            support.save(claim,first);shutil.copyfile(claim,PRIMARY/'first-native-claim.json')
            value.update(case_id=CASE,attempt_id=ATTEMPT,physical_execution_sha256=KEY,
                producer_root=own['root_commit'],producer_bin=own['bin_commit'])
            def watch(sample):
                monitor(sample)
                if not monitor.cancel.exists() and resources_reason(host.memory_status(),shutil.disk_usage(D).free,starting=False):
                    support.save(monitor.cancel,dict(reason='own_case_resource_floor',only_own_case=True))
            gate=run_native_gate(PRIMARY/'gate-specification.json',PRIMARY/'native-gate',monitor=watch,cancel_file=monitor.cancel)
            closed=support.read(PRIMARY/'native-gate/process/result.json')
            value.update(gate=gate,native_process=closed,Native_executed=True)
            need(closed['all_processes_closed'] is True and gate['validity']=='valid' and
                gate['assertion_status'] in ('passed','failed'),'natural_gate_closure_including_scientific_negative')
            need(audit_junit(PRIMARY/'native-gate/native.xml',[ID],full_names=True)==gate['inventory'],
                'one_exact_frozen_Evaluation_body')
            from Scripts.StructTrain.TimeLearner.process_runner import verify_runtime
            verify_runtime(manifest)
            need(support.record(claim)==support.record(PRIMARY/'first-native-claim.json') and all(
                support.record(item['path'])=={k:item[k] for k in ('bytes','sha256')} for item in data),
                'immutable_first_claim_and_staged_inputs')
            value.update(complete=True,native_checks_passed=gate['assertion_status']=='passed')
    except Exception:value['error']=traceback.format_exc()
    if monitor is not None:value['resource_report']=monitor.report()
    value['Native_executed']=(PRIMARY/'native-gate/process/owned-process.json').is_file()
    value['finished']=True;support.save(PRIMARY/'result.json',value);support.save(ctx.out/'verification.json',value)
    return 0 if value['complete'] else 1

"""MINIPC I/O adapter for unchanged activity science and original691 tickets."""
from pathlib import Path
import json
import shutil
import traceback

from p8_activity_case_execution import validate_case,FP,ID,NATIVE,OWNER,GIB
from p8_activity_capacity_rpc import request_active

CENTRAL=Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
MARKER=dict(bytes=417,sha256='0a116b89ea17f8a716f306960a3f6eb8f2945cb3a4a5281dca43c5caa731f7b4')


def need(condition,reason):
    if not condition:raise ValueError('p8_activity_peer_execution_'+reason)


def mapped(root,path):
    path=Path(path)
    need(path.is_absolute() and path.is_relative_to(CENTRAL),'original_central_reference_only')
    return Path(root)/path.relative_to(CENTRAL)


def execute(ctx,support,*,row,source_raw,configuration_raw,admission,shared_root,runtime_manifest,monitor,
            qualification_only=False,qualification=None):
    """One permanent claim after a fresh central reply; qualification stops first."""
    directory=ctx.out
    state=dict(kind='axone_P8_activity_case',schema_version=1,execution_node='MINIPC',complete=False,
        Native_executed=False,first_claim_consumed=False,independent_Test_executed=False,full_P8_accepted=False)
    try:
        own,policy=ctx.declaration()
        need(ctx.node=='MINIPC' and type(qualification_only) is bool,'explicit_MINIPC_role')
        if qualification_only:
            need(policy['kind']=='axone_P8_activity_peer_preclaim' and policy['Native_allowed'] is
                policy['first_claim_consumption_allowed'] is False and
                policy['limits']==dict(memory_bytes=GIB,maximum_processes=16,maximum_wall_seconds=600),
                'qualification_stops_before_claim_and_Native')
        else:
            need(policy['kind']=='axone_P8_activity_peer_case_wrapper' and policy['Native_allowed'] is True and
                policy['automatic_retry_allowed'] is False and policy['limits']==OWNER,'one_owned_production_role')
            proof=support.read(qualification['proof']['path']);closed=support.read(qualification['owner']['path'])
            need(support.record(qualification['proof']['path'])=={k:qualification['proof'][k] for k in ('bytes','sha256')} and
                support.record(qualification['owner']['path'])=={k:qualification['owner'][k] for k in ('bytes','sha256')} and
                support.natural(closed) and proof['complete'] is proof['actual_peer_preclaim_controlplane_qualified'] is True and
                proof['Native_executed'] is False and proof['peer_executor_source_record']==support.record(Path(__file__)) and
                proof['capacity_rpc_source_record']==support.record(ctx.own/'p8_activity_capacity_rpc.py'),
                'actual_closed_qualification_for_exact_peer_adapter')
        validate_case(row,source_raw,configuration_raw,admission,node='MINIPC')
        published=json.loads(ctx.blob(ctx.receiver/'Bin',own['bin_commit'],
            'Docs/StructTrain/AxoneTimeLearner/Attempts/p8-activity691/cases/'+row['case_id']+'/admission.json'))
        canonical=lambda value:json.dumps(value,sort_keys=True,separators=(',',':'),allow_nan=False).encode()
        need(canonical(published)==canonical(admission),'entire_original691_admission_including_receiver_and_ticket')
        state.update(case_id=row['case_id'],attempt_id=admission['attempt_id'],
            physical_execution_sha256=admission['physical_execution_sha256'],
            producer_root=own['root_commit'],producer_bin=own['bin_commit'])
        need(directory.name==admission['attempt_id'] and admission['span_ms']==50 and admission['initial']=='uniform',
            'one_original50_uniform_case')
        root=Path(shared_root);need(support.record(root/'archive.root.json')==MARKER,'identified_central_archive')
        claim=mapped(root,admission['first_claim'])
        need(Path(admission['first_claim'])==CENTRAL/'PrimaryClaims/P8PrivateTrainCal'/
            admission['physical_execution_sha256']/'first-native-claim.json' and not claim.parent.exists(),
            'same_unconsumed_central_physical_claim')
        receiver=admission['receiver_reference'];receiver_path=mapped(root,receiver['path'])
        need(support.record(receiver_path)=={k:receiver[k] for k in ('bytes','sha256')},'exact_shared_receiver_reference')
        from Scripts.StructTrain.TimeLearner.process_runner import verify_runtime
        from Scripts.StructTrain.TimeLearner.runtime import source_closure
        from Scripts.StructTrain.TimeLearner.native_gate import run_native_gate,supported_specification,audit_junit
        from p8_private_claim_ownership import current_owner
        verify_runtime(runtime_manifest)
        need(runtime_manifest['runtime_fingerprint']==FP and source_closure(support.SDK)==runtime_manifest['source_closure'],
            'unchanged_peer_runtime_and_SDK')
        owner=current_owner(ctx.job,ctx.entry,policy['limits'])
        active=request_active(root,admission,owner,service_root=policy['capacity_service_root'],
            role='qualification' if qualification_only else 'dispatch')
        support.save(directory/'active-capacity-preflight.json',active)
        need(not claim.parent.exists(),'claim_absent_after_fresh_central_check')
        support.save(directory/'runtime.json',runtime_manifest)
        inputs=directory/'inputs';inputs.mkdir(exist_ok=False)
        with (inputs/'runtime-case.json').open('xb') as stream:stream.write(configuration_raw)
        shutil.copyfile(receiver_path,inputs/'receiver-reference.json')
        data=[dict(name=name,**support.ref(inputs/filename)) for name,filename in
            [('P8_private_train_cal_case','runtime-case.json'),('P8_receiver_reference','receiver-reference.json')]]
        need(support.record(inputs/'receiver-reference.json')=={k:receiver[k] for k in ('bytes','sha256')},'exact_local_receiver_copy')
        support.save(directory/'resource-preflight.json',monitor.preflight())
        specification=dict(kind='timelearner_native_test_gate',schema_version=8,runtime_manifest=str(directory/'runtime.json'),
            source_root=str(support.SDK),expected_test_ids=[ID],maximum_wall_seconds=NATIVE['maximum_wall_seconds'],
            asan_options='',cooperative_runtime_capture=True,
            process_limits={k:NATIVE[k] for k in ('memory_bytes','maximum_processes')},
            worker_lock=str(directory/'native-worker.lock'),artifact_directories={},data_inputs=data)
        need(supported_specification(specification),'unchanged_supported_scientific_gate')
        support.save(directory/'gate-specification.json',specification)
        if qualification_only:
            need(not claim.parent.exists(),'no_qualification_claim_created')
            state.update(complete=True,actual_peer_preclaim_controlplane_qualified=True,permanent_claim_created=False,
                original_coordinator=owner,qualification_owner_limits=policy['limits'],production_owner_limits_still_required=OWNER,
                native_gate_execution_qualified=False,peer_executor_source_record=support.record(Path(__file__)),
                capacity_rpc_source_record=support.record(ctx.own/'p8_activity_capacity_rpc.py'),
                fresh_central_capacity_readback=active)
        else:
            first=dict(kind='axone_P8_activity_TrainCal_first_physical_claim',schema_version=2,
                case_id=row['case_id'],attempt_id=admission['attempt_id'],execution_node='MINIPC',
                producer_root=own['root_commit'],producer_bin=own['bin_commit'],original_coordinator=owner,
                physical_execution_sha256=admission['physical_execution_sha256'],runtime_fingerprint=FP,
                capacity_admission=admission['central_capacity_admission'],data_inputs=data,
                original_gate_specification=support.ref(directory/'gate-specification.json'),source_case=row['source'],
                automatic_native_retry_allowed=False,independent_Test_available_to_training=False,
                fresh_central_capacity_readback=active,canonical_central_claim=admission['first_claim'])
            claim.parent.mkdir(parents=True,exist_ok=False);state['first_claim_consumed']=True
            support.save(claim,first);shutil.copyfile(claim,directory/'first-native-claim.json')
            state['gate']=run_native_gate(directory/'gate-specification.json',directory/'native-gate',
                monitor=monitor,cancel_file=monitor.cancel)
            state['Native_executed']=(directory/'native-gate/process/owned-process.json').is_file()
            native=support.read(directory/'native-gate/process/result.json');state['native_process']=native
            need(native['all_processes_closed'] is True and state['gate']['validity']=='valid' and
                state['gate']['assertion_status'] in ('passed','failed'),'closed_positive_or_negative_capture')
            need(audit_junit(directory/'native-gate/native.xml',[ID],full_names=True)==state['gate']['inventory'],
                'one_exact_declared_TrainCal_body')
            verify_runtime(runtime_manifest)
            need(source_closure(support.SDK)==runtime_manifest['source_closure'] and
                support.record(claim)==support.record(directory/'first-native-claim.json') and all(
                    support.record(r['path'])=={k:r[k] for k in ('bytes','sha256')} for r in data),
                'unchanged_SDK_claim_and_inputs_after_Native')
            state.update(complete=True,native_checks_passed=state['gate']['assertion_status']=='passed',
                publication_and_independent_reading_still_required=True)
    except Exception:state['error']=traceback.format_exc()
    state['Native_executed']=(directory/'native-gate/process/owned-process.json').is_file()
    try:state['resource_report']=monitor.report()
    except Exception:state.update(complete=False,resource_report_error=traceback.format_exc())
    state['finished']=True;support.save(directory/'result.json',state)
    return 0 if state['complete'] else 1

"""One admitted activity Train/Cal in its own bounded worker; no retries.

No entry point is supplied here. A production caller must separately qualify
this exact source, publish its admission/configuration, and own its Windows
Job. Importing the module neither creates a claim nor starts a process.
"""
import json
from pathlib import Path
import re
import shutil
import traceback

from p8_activity_semantics import validate_runtime_science

GIB=1024**3
FP='c1a0ad778f91b386f3f33a463221dd321473da9ab97d4fbd2b1fcc85edbf8d6c'
ID='AxoneP8ScientificTrainCal.ExecutesPublishedTrainingAndJointCalibration'
NATIVE=dict(memory_bytes=6*GIB,maximum_processes=16,maximum_wall_seconds=108000)
OWNER=dict(memory_bytes=8*GIB,maximum_processes=32,maximum_wall_seconds=118800)


def need(value,reason):
    if not value:raise ValueError('p8_activity_execution_'+reason)


def validate_case(row,source_raw,configuration_raw,admission,*,node):
    """Science and declared limits only; caller must verify actual authority."""
    import hashlib
    value=json.loads(configuration_raw);validate_runtime_science(row,source_raw,value)
    case=row['case_id'];attempt=admission['attempt_id'];key=admission['physical_execution_sha256']
    need(admission['complete'] is True and admission['execution_node']==node and
         admission['case_id']==case and value['native_case_id']==case and
         value['native_attempt_id']==attempt and value['planned_physical_execution_sha256']==key and
         re.fullmatch('[0-9a-f]{64}',key) is not None,'specific_actual_case')
    need(dict(bytes=len(configuration_raw),sha256=hashlib.sha256(configuration_raw).hexdigest())==
         {k:admission['runtime_case'][k] for k in ('bytes','sha256')},'exact_published_runtime_case')
    need(admission['scientific_runtime_fingerprint']==value['repaired_runtime_fingerprint']==FP and
         admission['native_ID']==ID and admission['native_limits']==NATIVE and
         admission['outer_limits']==OWNER and admission['first_claim_consumed'] is
         admission['independent_Test_admitted'] is admission['automatic_retry_allowed'] is False,
         'bounded_first_TrainCal_only')
    ticket=admission['central_capacity_admission']['ticket']
    need(value['actual_resource_ticket']==admission['central_capacity_admission'] and
         ticket['attempt_id']==attempt and ticket['case_id']==case and
         ticket['reserved_bytes']==8*GIB and ticket['purpose']=='native','one_original_native_ticket')
    return value


def execute(ctx,support,*,row,source_raw,configuration_raw,admission,pool,runtime_manifest,
            receiver_reference,monitor,qualification=None,qualification_only=False):
    """Execute after exact-source qualification and live resource preflight.

    This function never reserves a ticket. It verifies the already published
    ticket against the actual central registry, then consumes a permanent
    claim exactly once immediately before the single Native gate.
    """
    state=dict(kind='axone_P8_activity_case',schema_version=1,complete=False,finished=False,
               Native_executed=False,first_claim_consumed=False,independent_Test_executed=False,
               full_P8_accepted=False)
    directory=ctx.out
    try:
        own,policy=ctx.declaration()
        need(type(qualification_only) is bool,'explicit_execution_role')
        if qualification_only:
            need(policy['kind']=='axone_P8_activity_real_preclaim_qualification' and
                 policy['Native_allowed'] is policy['first_claim_consumption_allowed'] is False and
                 policy['limits']==dict(memory_bytes=GIB,maximum_processes=16,maximum_wall_seconds=600),
                 'qualification_must_stop_before_claim_and_native')
        else:
            need(policy['Native_allowed'] is True and policy['automatic_retry_allowed'] is False and
                 policy['limits']==OWNER,'separate_explicit_production_role')
            proof=support.read(qualification['proof']['path']);closed=support.read(qualification['owner']['path'])
            need(support.record(qualification['proof']['path'])=={k:qualification['proof'][k] for k in ('bytes','sha256')} and
                 support.record(qualification['owner']['path'])=={k:qualification['owner'][k] for k in ('bytes','sha256')} and
                 support.natural(closed) and proof['complete'] is True and proof['Native_executed'] is False and
                 proof['actual_preclaim_controlplane_qualified'] is True and
                 proof['activity_executor_source_record']==support.record(Path(__file__)),
                 'actual_closed_qualification_for_exact_executor')
        value=validate_case(row,source_raw,configuration_raw,admission,node=ctx.node)
        need(directory.name==admission['attempt_id'],'case_specific_primary_directory')
        ticket=admission['central_capacity_admission']['ticket']
        accepted=pool.admit(admission['capacity_ticket']['path'],case_id=row['case_id'],
            root_commit=ticket['root_commit'],storage_id=ticket['storage_id'],minimum_bytes=8*GIB)
        need(all(accepted[k]==admission['central_capacity_admission'][k] for k in ('ticket','ticket_record')),
             'actual_active_central_allocation')
        # Other completed/started cases legitimately change pool quantities.
        # Keep the published admission immutable and retain the fresh check.
        support.save(directory/'active-capacity-preflight.json',accepted)
        from Scripts.StructTrain.TimeLearner.process_runner import verify_runtime
        from Scripts.StructTrain.TimeLearner.runtime import source_closure
        from Scripts.StructTrain.TimeLearner.native_gate import run_native_gate,supported_specification,audit_junit
        verify_runtime(runtime_manifest)
        need(runtime_manifest['runtime_fingerprint']==FP and
             source_closure(support.SDK)==runtime_manifest['source_closure'],'unchanged_scientific_runtime')
        claim=Path(admission['first_claim'])
        need(claim==Path(pool.capability['disk_root'])/'PrimaryClaims/P8PrivateTrainCal'/
             admission['physical_execution_sha256']/'first-native-claim.json' and not claim.parent.exists(),
             'unconsumed_permanent_physical_claim')
        need(support.record(receiver_reference['path'])=={k:receiver_reference[k] for k in ('bytes','sha256')},
             'exact_receiver_reference')
        support.save(directory/'runtime.json',runtime_manifest)
        inputs=directory/'inputs';inputs.mkdir(exist_ok=False)
        (inputs/'runtime-case.json').write_bytes(configuration_raw)
        shutil.copyfile(receiver_reference['path'],inputs/'receiver-reference.json')
        data=[dict(name=name,**support.ref(inputs/filename)) for name,filename in
              (('P8_private_train_cal_case','runtime-case.json'),('P8_receiver_reference','receiver-reference.json'))]
        support.save(directory/'resource-preflight.json',monitor.preflight())
        specification=dict(kind='timelearner_native_test_gate',schema_version=8,
            runtime_manifest=str(directory/'runtime.json'),source_root=str(support.SDK),expected_test_ids=[ID],
            maximum_wall_seconds=NATIVE['maximum_wall_seconds'],asan_options='',cooperative_runtime_capture=True,
            process_limits={k:NATIVE[k] for k in ('memory_bytes','maximum_processes')},
            worker_lock=str(directory/'native-worker.lock'),artifact_directories={},data_inputs=data)
        need(supported_specification(specification),'supported_single_body_gate')
        support.save(directory/'gate-specification.json',specification)
        ownership=support.load('activity_actual_owner',ctx.own/'p8_private_claim_ownership.py')
        owner=ownership.current_owner(ctx.job,ctx.entry,policy['limits'])
        if qualification_only:
            # Deliberately stop at the permanent-claim boundary. Everything
            # above used the real ticket, runtime and current owned Job.
            need(not claim.parent.exists(),'qualification_created_no_claim')
            state.update(complete=True,finished=True,actual_preclaim_controlplane_qualified=True,
                original_coordinator=owner,qualification_owner_limits=policy['limits'],
                production_owner_limits_still_required=OWNER,permanent_claim_created=False,
                native_gate_execution_qualified=False,resource_report=monitor.report(),
                activity_executor_source_record=support.record(Path(__file__)))
            support.save(directory/'result.json',state)
            return 0
        first=dict(kind='axone_P8_activity_TrainCal_first_physical_claim',schema_version=2,
            case_id=row['case_id'],attempt_id=admission['attempt_id'],execution_node=ctx.node,
            producer_root=own['root_commit'],producer_bin=own['bin_commit'],original_coordinator=owner,
            physical_execution_sha256=admission['physical_execution_sha256'],runtime_fingerprint=FP,
            capacity_admission=admission['central_capacity_admission'],data_inputs=data,
            original_gate_specification=support.ref(directory/'gate-specification.json'),
            source_case=row['source'],automatic_native_retry_allowed=False,independent_Test_available_to_training=False)
        claim.parent.mkdir(parents=True,exist_ok=False);state['first_claim_consumed']=True
        support.save(claim,first);shutil.copyfile(claim,directory/'first-native-claim.json')
        state['gate']=run_native_gate(directory/'gate-specification.json',directory/'native-gate',
            monitor=monitor,cancel_file=monitor.cancel)
        state['Native_executed']=(directory/'native-gate/process/owned-process.json').is_file()
        native=support.read(directory/'native-gate/process/result.json');state['native_process']=native
        need(native['all_processes_closed'] is True and state['gate']['validity']=='valid' and
             state['gate']['assertion_status'] in ('passed','failed'),'closed_positive_or_negative_capture')
        need(audit_junit(directory/'native-gate/native.xml',[ID],full_names=True)==state['gate']['inventory'],
             'one_exact_declared_body')
        verify_runtime(runtime_manifest)
        need(source_closure(support.SDK)==runtime_manifest['source_closure'],'unchanged_SDK_after_native')
        need(support.record(claim)==support.record(directory/'first-native-claim.json') and
             all(support.record(v['path'])=={k:v[k] for k in ('bytes','sha256')} for v in data),
             'unchanged_claim_and_all_inputs')
        state.update(complete=True,native_checks_passed=state['gate']['assertion_status']=='passed',
                     publication_and_independent_reading_still_required=True)
    except Exception:state['error']=traceback.format_exc()
    state['Native_executed']=(directory/'native-gate/process/owned-process.json').is_file()
    try:state['resource_report']=monitor.report()
    except Exception:state.update(complete=False,resource_report_error=traceback.format_exc())
    state['finished']=True;support.save(directory/'result.json',state)
    return 0 if state['complete'] else 1

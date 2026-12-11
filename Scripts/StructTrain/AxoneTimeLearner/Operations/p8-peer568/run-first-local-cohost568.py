"""First local P8 teacher Train/Cal, in a separate qualified14 cohost lane.

Original physical identity and central566 ticket are consumed only after peer
preflight. No compiler, repeated25ms Train, independent Test or automatic retry.
Closed positive or negative outputs remain for central publication and reading.
"""
import copy
import ctypes
from contextlib import ExitStack
import importlib.util
import json
import os
from pathlib import Path
import shutil
import sys
import time
import traceback

sys.dont_write_bytecode=True
C=Path(r'C:\Projects\nmsdk-axone-control')
D=Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
OWN=C/'p8-peer568-source-01'
spec=importlib.util.spec_from_file_location('P8_peer568_support',OWN/'p8_peer_control_support.py')
support=importlib.util.module_from_spec(spec);sys.modules[spec.name]=support;spec.loader.exec_module(support)
PeerControl,need,record,ref,read,save,load,natural=(getattr(support,n) for n in ('PeerControl','need','record','ref','read','save','load','natural'))
SDK=support.SDK;MIB,GIB=support.MIB,support.GIB
sys.path.insert(0,str(OWN))
cohost=load('P8_peer568_cohost',OWN/'p8_server14_cohost_resources.py')
CASE='p8s_span25_r01_same_o7_uniform_teacher_plastic_seq'
ATTEMPT='p8-local567-n14-span25-r01-teacher-plastic-01'
PHYSICAL='805326341f0c6ef0c94a86bfff36ca574b2ce33b49b076aa83c1d05e2debf0d9'
CONFIG='Configs/SpikeSamples/StructTrain/AxoneTimeLearner/P8/actual-TrainCal-inputs-v1/'+CASE+'-567-n14.json'
FP='c1a0ad778f91b386f3f33a463221dd321473da9ab97d4fbd2b1fcc85edbf8d6c'
ID='AxoneP8ScientificTrainCal.ExecutesPublishedTrainingAndJointCalibration'
POLICY=dict(kind='axone_P8_peer568_first_local25_cohost_TrainCal',schema_version=1,node='RYZEN7-5825U',case_id=CASE,attempt_id=ATTEMPT,
    actual_configuration=dict(bytes=39981,sha256='0e7f1442e63948f369b73bfe2822faab591aa416f0f1c23524d64409af19b75c'),
    configuration_workspace_path=CONFIG,physical_execution_sha256=PHYSICAL,runtime_fingerprint=FP,native_ID=ID,
    source566_root='44d34a82cb165bd0e864d0d3826dc05924021581',native_limits=dict(memory_bytes=6*GIB,maximum_processes=16,maximum_wall_seconds=108000),
    first_claim_schema_version=2,current_owner_kernel_binding_required=True,
    cohost_lane=cohost.LANE,actual_cohost_controls_before_claim=7,original_unstarted567_failure_required=True,
    primary_limits=dict(maximum_primary_bytes=6*GIB,maximum_log_bytes=64*MIB,minimum_free_bytes=64*GIB,guard_poll_seconds=1.),
    minimum_available_memory_bytes=12*GIB,maximum_host_wait_seconds=7200,
    Native_allowed=True,only_declared_first_TrainCal_allowed=True,compiler_allowed=False,independent_Test_allowed=False,
    Train25_reexecution_allowed=False,automatic_native_retry_allowed=False,P7_results_required=False,full_P8_accepted=False,
    limits=dict(memory_bytes=8*GIB,maximum_processes=32,maximum_wall_seconds=118800))
ctx=PeerControl(568,Path(__file__),POLICY,source_files=8)


def progress(phase,**fields):
    value=dict(phase=phase,utc_unix=time.time(),**fields);raw=(json.dumps(value,sort_keys=True,allow_nan=False)+'\n').encode()
    need(len(raw)<=8192,'small_progress_line')
    with (ctx.out/'progress.jsonl').open('ab') as stream:stream.write(raw);stream.flush()


def shared_root():
    failures=[]
    for candidate in (r'Y:\Nmsdk-AxoneTimeLearner-Data',r'\\10.245.1.15\E\Nmsdk-AxoneTimeLearner-Data'):
        root=Path(candidate)
        try:
            need(record(root/'archive.root.json')==dict(bytes=417,sha256='0a116b89ea17f8a716f306960a3f6eb8f2945cb3a4a5281dca43c5caa731f7b4'),
                'identified_actual15E')
            need(read(root/'archive.root.json')['archive_id']=='7d37d9df-beda-4bdd-9cc2-7068e364f154','identified_archive')
            return root
        except Exception:failures.append(dict(candidate=candidate,error=traceback.format_exc()))
    save(ctx.out/'shared-access-refusal.json',dict(complete=False,candidates=failures));raise ValueError('P8_peer568_shared15E_unavailable')


def shared_path(root,original):
    path=Path(original);need(path.is_absolute() and path.is_relative_to(D),'declared15E_only');return root/path.relative_to(D)


def shared_ref(root,value):
    path=shared_path(root,value['path']);need(record(path)=={k:value[k] for k in ('bytes','sha256')},'exact_shared_reference');return path


def basis(root,own,*,claim_absent=True):
    prep=root/'Reviews/p8-local25-peer566-admission-01';proof=read(prep/'verification.json');owner=read(prep/'owner.json')
    need(record(prep/'verification.json')==dict(bytes=1522,sha256='590c690857cb6ecd43efb750032ed8cea5214a2edd5be885b8e2660a14762ac6') and
        proof['complete'] is True and proof['first_physical_claim_consumed'] is False and natural(owner) and
        owner['process_times']['creation_filetime']=='134414388524865094' and owner['process_times']['exit_filetime']=='134414389168552659' and
        proof['producer_root']==POLICY['source566_root'],'actual_natural_closed566')
    admission=read(shared_ref(root,proof['admission']));config_path=shared_ref(root,proof['actual_runtime_case']);condition=read(config_path)
    need(record(config_path)==POLICY['actual_configuration'] and config_path.read_bytes()==ctx.blob(ctx.receiver/'Bin',own['bin_commit'],CONFIG),
        'exact_Git_published_runtime_case')
    need(admission['complete'] is True and admission['case_id']==condition['id']==condition['native_case_id']==CASE and
        admission['attempt_id']==condition['native_attempt_id']==ATTEMPT and admission['execution_node']==ctx.node and
        admission['physical_execution_sha256']==condition['planned_physical_execution_sha256']==PHYSICAL and
        admission['scientific_runtime_fingerprint']==FP and admission['native_ID']==ID and admission['execution_SDK_root']==support.SDK_ROOT and
        condition['kind']=='axone_p8_private_train_cal_case' and condition['runtime_execution_allowed'] is True and
        condition['independent_Test_available_to_training'] is False and condition['schedule']=='complete_sessions' and
        condition['training_binding']['method']=='teacher_plastic' and condition['factors']['receiver_count']==1 and
        condition['factors']['span_ms']==25 and condition['training_binding']['receiver_targets'][0]['target_sample_id']=='matrix_7',
        'one_unchanged_prespecified_case')
    need(admission['native_limits']==POLICY['native_limits'] and admission['outer_limits']==POLICY['limits'] and
        admission['primary_limits']==POLICY['primary_limits'] and admission['independent_Test_admitted'] is False and
        admission['automatic_native_retry_allowed'] is False,'exact_case_scope_and_budgets')
    ticket_path=shared_ref(root,proof['capacity_ticket']);ticket=read(ticket_path);admitted=admission['central_capacity_admission']
    need(admitted==condition['actual_resource_ticket'] and admitted['ticket']==ticket and admitted['ticket_record']==record(ticket_path) and
        ticket['attempt_id']==ATTEMPT and ticket['case_id']==CASE and ticket['purpose']=='native' and ticket['reserved_bytes']==8*GIB and
        ticket['root_commit']=='686dbaf1267f2844f9eab939038617f0e9f7ae5c' and ticket['storage_id']=='7d37d9df-beda-4bdd-9cc2-7068e364f154',
        'same_reserved_central_quantity_no_peer_SQLite')
    qualification=shared_ref(root,admission['peer_numerical_qualification']);q=read(qualification)
    need(record(qualification)==dict(bytes=1201,sha256='309c38fc9a33aa8683fc91db7a8d40ca6fb3e0de09f5c2d7e239bc54e6a5c52e') and
        q['complete'] is q['numerical_equivalence_for_one_window'] is q['quantity_settled'] is True,'independent539_peer_qualification')
    receiver=shared_ref(root,admission['receiver_reference']);claim=shared_path(root,admission['first_claim'])
    need(claim==root/'PrimaryClaims/P8PrivateTrainCal'/PHYSICAL/'first-native-claim.json','original_private_TrainCal_claim_namespace')
    if claim_absent:need(not claim.parent.exists(),'this_physical_TrainCal_has_not_started')
    return admission,condition,config_path,receiver,claim


def deploy():
    from Scripts.StructTrain.TimeLearner.runtime import source_closure,file_record,runtime_content_identity,digest_json
    from Scripts.StructTrain.TimeLearner.process_runner import verify_runtime
    basis=C/'p8-peer532-ryzen7-5825u-01';old=read(basis/'runtime.json')
    proof=read(C/'p8-peer533-ryzen7-5825u-01/verification.json')
    need(record(C/'p8-peer533-ryzen7-5825u-01/verification.json')==dict(bytes=896,
        sha256='e631e7cf18f6d1e56e9538187ef248082c9532c83471e0a389e39dab9e3beaf6') and
        proof['complete'] is proof['peer_runtime_qualified'] is True and old['runtime_fingerprint']==FP,
        'accepted_original_scientific_runtime532533_not_control_EXE')
    verify_runtime(old);closure=source_closure(SDK);need(closure==old['source_closure'] and len(closure)==8,'exact_clean_peer_SDK')
    runtime=ctx.out/'runtime';runtime.mkdir(exist_ok=False)
    rows=[old['executable'],old['app_ini'],*old['resolved_libraries'],*old['runtime_auxiliary_files'].values()]
    need(len(rows)==len({Path(row['path']).name for row in rows})==20,'exact_twenty_assets')
    for row in rows:
        source=Path(row['path']);need(source.parent==basis/'runtime' and record(source)==dict(bytes=row['size'],sha256=row['sha256']),
            'actual_original_scientific_asset');shutil.copyfile(source,runtime/source.name)
        need(record(runtime/source.name)==record(source),'exact_private_asset_copy')
    manifest=copy.deepcopy(old);manifest.update(executable=file_record(runtime/Path(old['executable']['path']).name),
        app_ini=file_record(runtime/Path(old['app_ini']['path']).name),
        resolved_libraries=[file_record(runtime/Path(r['path']).name) for r in old['resolved_libraries']],
        runtime_auxiliary_files={k:file_record(runtime/Path(r['path']).name) for k,r in old['runtime_auxiliary_files'].items()})
    manifest['loader_environment']['PATH']=str(runtime)+os.pathsep+str(support.GIT.parent)+r';C:\Windows\System32'
    need(manifest['build_flags']==old['build_flags'] and runtime_content_identity(manifest)==old['runtime_identity'],'locations_only')
    manifest['runtime_identity']=runtime_content_identity(manifest);manifest['runtime_fingerprint']=digest_json(manifest['runtime_identity'])
    need(manifest['runtime_fingerprint']==FP,'same_scientific_content_identity');verify_runtime(manifest)
    save(ctx.out/'runtime.json',manifest);return manifest


def guard_adapter(root,manifest):
    path=OWN/'p8_longwall_output_guard.py'
    need(path.read_bytes()==ctx.blob(ctx.receiver,read(OWN/'source.json')['root_commit'],
        'Scripts/StructTrain/AxoneTimeLearner/p8_longwall_output_guard.py'),'published_adapter_source')
    proof_path=root/'Reviews/p8-longwall-output-guard524-01/verification.json';proof=read(proof_path)
    need(record(proof_path)==dict(bytes=1040,sha256='836dbf2e3ac25b7f63b65729c1fd6b4108dcd111e7466ff3f1cb89421e059645') and
        proof['complete'] is True and proof['source_tests']==dict(tests_run=8,failures=0,errors=0,skipped=0) and
        proof['actual_file_quota_controls']==2,'qualified524_file_guard')
    guard=load('P8_peer568_longwall_guard',path);base=Path(sys.modules[guard.OutputBudgetGuard.__module__].__file__)
    need(base.resolve()==(SDK/'Scripts/StructTrain/AxoneTimeLearner/main_execution_budget.py').resolve() and
        record(base)=={k:proof['original_guard'][k] for k in ('bytes','sha256')} and
        base.read_bytes()==ctx.blob(SDK,support.SDK_ROOT,'Scripts/StructTrain/AxoneTimeLearner/main_execution_budget.py'),
        'unchanged_actual_base_guard_in_clean_peer_SDK')
    return cohost.MemoryGuard(guard.make_guard(ctx.out,POLICY,manifest))


def qualify_cohost(manifest):
    observed=cohost.snapshot();faults=[];subject=cohost.ORIGINALS[1]
    for label,identity,limits in [('pid',dict(subject['identity'],pid=14597),subject['limits']),
        ('creation',dict(subject['identity'],creation_filetime='134414275486211377'),subject['limits']),
        ('wall',subject['identity'],dict(subject['limits'],maximum_wall_seconds=107999))]:
        try:cohost.actor(subject['directory'],identity,limits)
        except ValueError as error:faults.append(dict(field=label,rejected=True,reason=str(error)))
        else:raise ValueError('P8_peer568_wrong_original_actor_accepted_'+label)
    guard=sys.modules['P8_peer568_longwall_guard'];controls=[]
    for label,available in [('sufficient_memory',12*GIB),('below_2GiB',GIB)]:
        folder=ctx.out/label;folder.mkdir(exist_ok=False);calls=[]
        def provider():
            calls.append(1)
            return dict(total_physical_bytes=32*GIB,available_physical_bytes=12*GIB if len(calls)==1 else available,logical_processors=16)
        monitor=cohost.MemoryGuard(guard.make_guard(folder,POLICY,manifest),memory_provider=provider)
        monitor.preflight();monitor(dict(pid=os.getpid(),wall_seconds=0.))
        result=monitor.report();stopped=label=='below_2GiB'
        need(result['stop_requested'] is stopped and monitor.cancel.exists() is stopped and
            result['process_termination_performed_by_this_guard'] is False and
            result['cohost_memory_guard']['actual_OS_provider'] is False,'fixture_only_own_cancellation_request')
        if stopped:need(read(monitor.cancel)['reason']=='minimum_available_physical_memory','explicit_low_memory_reason')
        controls.append(dict(label=label,injected_memory_fixture=True,Native_executed=False,report=result))
    need(len(observed['original551_actors'])+len(faults)+len(controls)==7,'seven_actual_actor_and_guard_controls')
    save(ctx.out/'cohost-helper-checks.json',dict(complete=True,original551=observed,negative_actor_controls=faults,
        memory_guard_controls=controls,actual_checks=7,models_executed=False,processes_created_or_stopped_by_controls=False))
    return cohost.snapshot()


def resources():
    class Memory(ctypes.Structure):
        _fields_=[('length',ctypes.c_ulong),('load',ctypes.c_ulong),*[(v,ctypes.c_ulonglong) for v in
            ('total_physical','available_physical','total_pagefile','available_pagefile','total_virtual','available_virtual','available_extended')]]
    value=Memory();value.length=ctypes.sizeof(value)
    need(bool(ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(value))),'actual_memory')
    return dict(total_physical_bytes=value.total_physical,available_physical_bytes=value.available_physical,
        logical_processors=os.cpu_count(),private_output_free_bytes=shutil.disk_usage(ctx.out).free)


def host_slots(root):
    from Scripts.StructTrain.AxoneTimeLearner.run_main_evaluation_pipeline import exclusive_dispatch
    start=time.monotonic();deadline=start+POLICY['maximum_host_wait_seconds']
    while True:
        need(time.monotonic()<deadline,'host_wait_exhausted_before_first_claim')
        current=resources();progress('waiting_for_peer_host_slots_and_resources',elapsed_seconds=time.monotonic()-start,**current)
        locks=ExitStack()
        try:
            locks.enter_context(exclusive_dispatch(Path(POLICY['cohost_lane']['owner_lock'])))
        except OSError:locks.close();time.sleep(10);continue
        if (current['available_physical_bytes']<POLICY['minimum_available_memory_bytes'] or
            current['private_output_free_bytes']<70*GIB or shutil.disk_usage(root).free<72*GIB):
            locks.close();time.sleep(10);continue
        current['original551_and_cohost_observation']=cohost.snapshot()
        return locks,current


def worker():
    state=dict(kind='axone_windows_peer_cohost_p8_local_traincal_native_gate',schema_version=1,execution_node=ctx.node,
        execution_scope='P8_first_private_span25_teacher_plastic_cohost_TrainCal',case_id=CASE,attempt_id=ATTEMPT,expected_cases=1,selected_test_id=ID,
        complete=False,finished=False,native_launch_consumed=False,native_checks_passed=False,models_executed=False,
        training_requested=True,calibration_requested=True,independent_Test_executed=False,Train25_reexecuted=False,
        compiler_executed=False,scientific_reading_complete=False,full_P8_accepted=False,scientific_verdict=None)
    locks=monitor=None
    try:
        own,p=ctx.declaration();state.update(producer_root=own['root_commit'],producer_bin=own['bin_commit'])
        failed=C/'p8-peer567-ryzen7-5825u-01';previous=read(failed/'result.json');closed=read(failed/'owner.json')
        need(previous['producer_root']=='3158400b0462ddcc2a152705d478765ea0f18bad' and previous['case_id']==CASE and
            previous['attempt_id']==ATTEMPT and previous['finished'] is True and previous['complete'] is False and
            previous['native_launch_consumed'] is previous['models_executed'] is False and
            'p8_server14_cohost_physical_capacity_for_two_scientific_slots' in previous['error'] and
            closed['all_processes_closed'] is True and closed['returncode']==1 and closed['descendants_terminated'] is False and
            closed['process_times']['creation_filetime']=='134414396419036444' and
            closed['process_times']['exit_filetime']=='134414396495517677' and
            closed==read(failed/'owned-job/result.json'),'preserved_unstarted567_refusal_no_Native_to_replay')
        root=shared_root();admission,condition,case_path,receiver,claim=basis(root,own);manifest=deploy()
        from Scripts.StructTrain.TimeLearner.process_runner import verify_runtime
        from Scripts.StructTrain.TimeLearner.runtime import source_closure
        from Scripts.StructTrain.TimeLearner.native_gate import run_native_gate,supported_specification,audit_junit
        inputs=ctx.out/'inputs';inputs.mkdir(exist_ok=False);data=[]
        for name,source in (('P8_private_train_cal_case',case_path),('P8_receiver_reference',receiver)):
            target=inputs/('runtime-case.json' if name=='P8_private_train_cal_case' else 'receiver-reference.json')
            shutil.copyfile(source,target);need(record(source)==record(target),'exact_private_input_copy');data.append(dict(name=name,**ref(target)))
        monitor=guard_adapter(root,manifest);locks,current=host_slots(root)
        checked=qualify_cohost(manifest)
        save(ctx.out/'resource-preflight.json',dict(resources=current,output=monitor.preflight(),own_cohost_lane_held=True,
            fresh_original551_observation=checked,original551_locks_or_limits_modified=False,
            original551_peer_native_lock_acquired=False,central15_Native_lock_acquired=False,qualified_longwall_guard=monitor.wall_ownership))
        basis(root,own);verify_runtime(manifest)
        specification=dict(kind='timelearner_native_test_gate',schema_version=8,runtime_manifest=str(ctx.out/'runtime.json'),source_root=str(SDK),
            expected_test_ids=[ID],maximum_wall_seconds=108000,asan_options='',cooperative_runtime_capture=True,
            process_limits=dict(memory_bytes=6*GIB,maximum_processes=16),worker_lock=POLICY['cohost_lane']['native_lock'],
            artifact_directories={},data_inputs=data)
        need(supported_specification(specification),'supported_exact_scientific_data_gate');save(ctx.out/'gate-specification.json',specification)
        ownership=load('P8_peer568_current_owner',OWN/'p8_private_claim_ownership.py')
        owner_observation=ownership.current_owner(ctx.job,Path(__file__),p['limits'])
        first=dict(kind='axone_P8_private_TrainCal_first_physical_claim',schema_version=2,physical_execution_sha256=PHYSICAL,
            case_id=CASE,attempt_id=ATTEMPT,execution_node=ctx.node,producer_root=own['root_commit'],producer_bin=own['bin_commit'],
            original_coordinator=owner_observation,original_gate_specification=ref(ctx.out/'gate-specification.json'),
            runtime_fingerprint=FP,capacity_admission=admission['central_capacity_admission'],data_inputs=data,
            exact_Git_configuration=POLICY['actual_configuration'],central566_admission=ref(root/'Reviews/p8-local25-peer566-admission-01/peer-admission.json'),
            cohost_helper_checks=ref(ctx.out/'cohost-helper-checks.json'),
            automatic_native_retry_allowed=False,independent_Test_available_to_training=False,actual_parent_archive=None,full_P8_accepted=False)
        claim.parent.mkdir(parents=True,exist_ok=False);state.update(native_launch_consumed=True,first_claim_directory_created=True,models_executed=None)
        save(claim,first);shutil.copyfile(claim,ctx.out/'first-native-claim.json');state.update(first_claim_record=ref(claim),physical_execution_sha256=PHYSICAL,
            central_capacity_ticket=admission['central_capacity_admission']['ticket'])
        progress('first_TrainCal_claim_consumed_Native_gate_entered',physical_execution_sha256=PHYSICAL)
        gate=run_native_gate(ctx.out/'gate-specification.json',ctx.out/'native-gate',monitor=monitor,cancel_file=monitor.cancel)
        closed=read(ctx.out/'native-gate/process/result.json');state.update(gate=gate,native_process=closed,
            models_executed=(ctx.out/'native-gate/process/owned-process.json').is_file())
        need(closed['all_processes_closed'] is True and gate['validity']=='valid' and gate['assertion_status'] in ('passed','failed'),
            'actual_closed_Native_even_if_assertions_failed')
        need(audit_junit(ctx.out/'native-gate/native.xml',[ID],full_names=True)==gate['inventory'],'one_exact_scientific_test_body')
        basis(root,own,claim_absent=False);verify_runtime(manifest)
        need(record(claim)==record(ctx.out/'first-native-claim.json') and source_closure(SDK)==manifest['source_closure'] and
            all(record(row['path'])=={k:row[k] for k in ('bytes','sha256')} for row in data),'unchanged_claim_inputs_and_SDK')
        state.update(complete=True,native_checks_passed=gate['assertion_status']=='passed',runtime_fingerprint=FP,
            actual_export_manifest_exists=(ctx.out/'native-gate/native/P8ScientificTrainCal/export-manifest.json').is_file(),
            closed_publication_seal_quantity_and_independent_TrainCal_reading_still_required=True)
    except Exception:state['error']=traceback.format_exc()
    finally:
        if locks is not None:locks.close()
        if monitor is not None:
            try:state['resource_report']=monitor.report()
            except Exception:state.update(complete=False,resource_report_error=traceback.format_exc())
        state['finished']=True;save(ctx.out/'result.json',state)
    return 0 if state['complete'] else 1


def close_controller():
    owner=read(ctx.out/'owner.json');result=read(ctx.out/'result.json')
    need(owner==read(ctx.job/'result.json') and owner['all_processes_closed'] is True and result['finished'] is True,
        'whole_closed_owner_before_publication')
    source=read(OWN/'source.json');target=ctx.out/'execution-context';target.mkdir(exist_ok=False)
    for name in [r['name'] for r in source['files']]+['source.json','protocol.json','source-packet-verification.json']:
        before=record(OWN/name);shutil.copyfile(OWN/name,target/name)
        need(record(OWN/name)==record(target/name)==before,'exact_closed_execution_source_copy')
    save(ctx.out/'closed-controller.json',dict(complete=True,producer_root=source['root_commit'],producer_bin=source['bin_commit'],
        actual_closed_owner=owner,case_result=ref(ctx.out/'result.json'),case_complete=result['complete'],
        Native_replayed=False,scientific_reading_complete=False,seal_quantity_and_independent_reading_still_required=True))


def main():
    if sys.argv[1:]==['--worker']:return worker()
    code=ctx.run();close_controller();return code


if __name__=='__main__':raise SystemExit(main())

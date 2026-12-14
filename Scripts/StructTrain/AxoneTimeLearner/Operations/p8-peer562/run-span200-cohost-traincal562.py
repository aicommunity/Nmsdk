"""One first Train/Cal of the unchanged prespecified200ms P8 condition.

Original physical identity and central561 ticket are consumed only after peer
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
OWN=C/'p8-peer562-source-01'
spec=importlib.util.spec_from_file_location('P8_peer562_support',OWN/'p8_peer_control_support.py')
support=importlib.util.module_from_spec(spec);sys.modules[spec.name]=support;spec.loader.exec_module(support)
PeerControl,need,record,ref,read,save,load,natural=(getattr(support,n) for n in ('PeerControl','need','record','ref','read','save','load','natural'))
SDK=support.SDK;MIB,GIB=support.MIB,support.GIB
sys.path.insert(0,str(OWN))
cohost=load('P8_peer562_cohost',OWN/'p8_server15_cohost_resources.py')
CASE='p8s_span200_r01_same_o7_uniform_managed_seq'
ATTEMPT='p8-traincal562-n15-span200-r01-cohost-01'
PHYSICAL='1bdd7498889960dd58f818fe57da3fe773fe9325294d97033df2b9a0209c0ecb'
CONFIG='Configs/SpikeSamples/StructTrain/AxoneTimeLearner/P8/actual-TrainCal-inputs-v1/'+CASE+'-562-n15-cohost.json'
FP='c1a0ad778f91b386f3f33a463221dd321473da9ab97d4fbd2b1fcc85edbf8d6c'
ID='AxoneP8ScientificTrainCal.ExecutesPublishedTrainingAndJointCalibration'
POLICY=dict(kind='axone_P8_peer562_first_span200_cohost_TrainCal',schema_version=1,node='AQUA3060',case_id=CASE,attempt_id=ATTEMPT,
    actual_configuration=dict(bytes=39950,sha256='542d1b73bddc9ff37f4083d1ae168b5a92eaf6cbc3f90558de6a9845b4902031'),
    configuration_workspace_path=CONFIG,physical_execution_sha256=PHYSICAL,runtime_fingerprint=FP,native_ID=ID,
    source561_root='0759968c07876f75ff49c97569fb3482bd42f8a1',native_limits=dict(memory_bytes=6*GIB,maximum_processes=16,maximum_wall_seconds=108000),
    first_claim_schema_version=2,current_owner_kernel_binding_required=True,
    cohost_lane=cohost.LANE,closed_source561_required=True,
    primary_limits=dict(maximum_primary_bytes=6*GIB,maximum_log_bytes=64*MIB,minimum_free_bytes=64*GIB,guard_poll_seconds=1.),
    minimum_available_memory_bytes=12*GIB,maximum_host_wait_seconds=7200,
    Native_allowed=True,only_declared_first_TrainCal_allowed=True,compiler_allowed=False,independent_Test_allowed=False,
    Train25_reexecution_allowed=False,automatic_native_retry_allowed=False,P7_results_required=False,full_P8_accepted=False,
    limits=dict(memory_bytes=8*GIB,maximum_processes=32,maximum_wall_seconds=118800))
ctx=PeerControl(562,Path(__file__),POLICY,source_files=8)
ctx.out=D/'NativeChecks'/ATTEMPT;ctx.job=ctx.out/'owned-job'


def progress(phase,**fields):
    value=dict(phase=phase,utc_unix=time.time(),**fields);raw=(json.dumps(value,sort_keys=True,allow_nan=False)+'\n').encode()
    need(len(raw)<=8192,'small_progress_line')
    with (ctx.out/'progress.jsonl').open('ab') as stream:stream.write(raw);stream.flush()


def shared_root():
    need(record(D/'archive.root.json')==dict(bytes=417,sha256='0a116b89ea17f8a716f306960a3f6eb8f2945cb3a4a5281dca43c5caa731f7b4') and
        read(D/'archive.root.json')['archive_id']=='7d37d9df-beda-4bdd-9cc2-7068e364f154','identified_local15E')
    return D


def shared_path(root,original):
    path=Path(original);need(path.is_absolute() and path.is_relative_to(D),'declared15E_only');return root/path.relative_to(D)


def shared_ref(root,value):
    path=shared_path(root,value['path']);need(record(path)=={k:value[k] for k in ('bytes','sha256')},'exact_shared_reference');return path


def basis(root,own,*,claim_absent=True):
    prep=root/'Reviews/p8-span200-cohost561-admission-01';proof=read(prep/'verification.json');owner=read(prep/'owner.json')
    need(record(prep/'verification.json')==dict(bytes=1525,sha256='d8d46d73b32cb469a2d5130e24037304c7ac2d2c52f9e6498532ed21511c9ab2') and
        proof['complete'] is True and proof['first_physical_claim_consumed'] is False and natural(owner) and
        owner['process_times']['creation_filetime']=='134414348896584747' and owner['process_times']['exit_filetime']=='134414349157633075' and
        proof['producer_root']==POLICY['source561_root'],'actual_natural_closed561')
    admission=read(shared_ref(root,proof['admission']));config_path=shared_ref(root,proof['actual_runtime_case']);condition=read(config_path)
    need(record(config_path)==POLICY['actual_configuration'] and config_path.read_bytes()==ctx.blob(ctx.receiver/'Bin',own['bin_commit'],CONFIG),
        'exact_Git_published_runtime_case')
    need(admission['complete'] is True and admission['case_id']==condition['id']==condition['native_case_id']==CASE and
        admission['attempt_id']==condition['native_attempt_id']==ATTEMPT and admission['execution_node']==ctx.node and
        admission['physical_execution_sha256']==condition['planned_physical_execution_sha256']==PHYSICAL and
        admission['scientific_runtime_fingerprint']==FP and admission['native_ID']==ID and admission['execution_SDK_root']==support.SDK_ROOT and
        condition['kind']=='axone_p8_private_train_cal_case' and condition['runtime_execution_allowed'] is True and
        condition['independent_Test_available_to_training'] is False and condition['schedule']=='complete_sessions',
        'one_unchanged_prespecified_case')
    need(admission['native_limits']==POLICY['native_limits'] and admission['outer_limits']==POLICY['limits'] and
        admission['primary_limits']==POLICY['primary_limits'] and admission['independent_Test_admitted'] is False and
        admission['automatic_native_retry_allowed'] is False and admission['cohost_lane']==POLICY['cohost_lane'],
        'exact_case_scope_budgets_and_new_cohost_lane')
    ticket_path=shared_ref(root,proof['capacity_ticket']);ticket=read(ticket_path);admitted=admission['central_capacity_admission']
    need(admitted==condition['actual_resource_ticket'] and admitted['ticket']==ticket and admitted['ticket_record']==record(ticket_path) and
        ticket['attempt_id']==ATTEMPT and ticket['case_id']==CASE and ticket['purpose']=='native' and ticket['reserved_bytes']==8*GIB and
        ticket['root_commit']=='686dbaf1267f2844f9eab939038617f0e9f7ae5c' and ticket['storage_id']=='7d37d9df-beda-4bdd-9cc2-7068e364f154',
        'same_reserved_central_quantity_no_peer_SQLite')
    from Scripts.StructTrain.AxoneTimeLearner.main_capacity import DiskCapacity
    DiskCapacity(C/'bound-runtime-control-primary-capacity-v1').admit(ticket_path,case_id=CASE,
        root_commit=ticket['root_commit'],storage_id=ticket['storage_id'],minimum_bytes=8*GIB)
    qualification=shared_ref(root,admission['server15_runtime_qualification']);q=read(qualification)
    need(record(qualification)==dict(bytes=1140,sha256='5c9dabfe9df7e06894fc3d34fb97e157bac909673619303c162e28c62a5dc762') and
        q['complete'] is q['platform_capability_qualified'] is q['closed_actual_Native_independently_read'] is True and
        q['runtime_fingerprint']==FP,'independent520_server15_runtime_qualification')
    helper=shared_ref(root,admission['cohost_helper_checks']);checks=read(helper)
    need(record(helper)==dict(bytes=10989,sha256='2759ea8658775d91e7da5ef0c49e0b1872ad58686edb58eaf2814c32cc5d7e7c') and
        checks['complete'] is True and checks['actual_checks']==7,'accepted_actual561_cohost_checks')
    receiver=shared_ref(root,admission['receiver_reference']);claim=shared_path(root,admission['first_claim'])
    need(claim==root/'PrimaryClaims/P8PrivateTrainCal'/PHYSICAL/'first-native-claim.json','original_private_TrainCal_claim_namespace')
    if claim_absent:need(not claim.parent.exists(),'this_physical_TrainCal_has_not_started')
    return admission,condition,config_path,receiver,claim


def deploy():
    from Scripts.StructTrain.TimeLearner.runtime import source_closure,file_record,runtime_content_identity,digest_json
    from Scripts.StructTrain.TimeLearner.process_runner import verify_runtime
    basis=D/'Reviews/p8-longwall-runtime519-01';old=read(basis/'runtime.json')
    path=D/'Reviews/p8-longwall-readback520-01/verification.json';proof=read(path)
    need(record(path)==dict(bytes=1140,sha256='5c9dabfe9df7e06894fc3d34fb97e157bac909673619303c162e28c62a5dc762') and
        proof['complete'] is proof['platform_capability_qualified'] is True and old['runtime_fingerprint']==FP,
        'accepted_original_scientific_runtime519520_not_control_EXE')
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
    guard=load('P8_peer562_longwall_guard',path);base=Path(sys.modules[guard.OutputBudgetGuard.__module__].__file__)
    need(base.resolve()==(SDK/'Scripts/StructTrain/AxoneTimeLearner/main_execution_budget.py').resolve() and
        record(base)=={k:proof['original_guard'][k] for k in ('bytes','sha256')} and
        base.read_bytes()==ctx.blob(SDK,support.SDK_ROOT,'Scripts/StructTrain/AxoneTimeLearner/main_execution_budget.py'),
        'unchanged_actual_base_guard_in_clean_peer_SDK')
    return cohost.MemoryGuard(guard.make_guard(ctx.out,POLICY,manifest))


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
        need(time.monotonic()<deadline,'cohost_wait_exhausted_before_first_claim')
        current=resources();progress('waiting_for_new_cohost_lane_and_resources',elapsed_seconds=time.monotonic()-start,**current)
        locks=ExitStack()
        try:locks.enter_context(exclusive_dispatch(Path(POLICY['cohost_lane']['owner_lock'])))
        except OSError:locks.close();time.sleep(10);continue
        if (current['available_physical_bytes']<POLICY['minimum_available_memory_bytes'] or
            current['private_output_free_bytes']<72*GIB or shutil.disk_usage(root).free<72*GIB):
            locks.close();time.sleep(10);continue
        try:current['original525_and_cohost_observation']=cohost.snapshot()
        except Exception:locks.close();raise
        return locks,current


def worker():
    state=dict(kind='axone_windows_cohost_p8_traincal_native_gate',schema_version=1,execution_node=ctx.node,
        execution_scope='P8_first_private_span200_TrainCal_server15_cohost',case_id=CASE,attempt_id=ATTEMPT,expected_cases=1,selected_test_id=ID,
        complete=False,finished=False,native_launch_consumed=False,native_checks_passed=False,models_executed=False,
        training_requested=True,calibration_requested=True,independent_Test_executed=False,Train25_reexecuted=False,
        compiler_executed=False,scientific_reading_complete=False,full_P8_accepted=False,scientific_verdict=None)
    locks=monitor=None
    try:
        own,p=ctx.declaration();state.update(producer_root=own['root_commit'],producer_bin=own['bin_commit'])
        root=shared_root();admission,condition,case_path,receiver,claim=basis(root,own);manifest=deploy()
        from Scripts.StructTrain.TimeLearner.process_runner import verify_runtime
        from Scripts.StructTrain.TimeLearner.runtime import source_closure
        from Scripts.StructTrain.TimeLearner.native_gate import run_native_gate,supported_specification,audit_junit
        inputs=ctx.out/'inputs';inputs.mkdir(exist_ok=False);data=[]
        for name,source in (('P8_private_train_cal_case',case_path),('P8_receiver_reference',receiver)):
            target=inputs/('runtime-case.json' if name=='P8_private_train_cal_case' else 'receiver-reference.json')
            shutil.copyfile(source,target);need(record(source)==record(target),'exact_private_input_copy');data.append(dict(name=name,**ref(target)))
        monitor=guard_adapter(root,manifest);locks,current=host_slots(root)
        save(ctx.out/'resource-preflight.json',dict(resources=current,output=monitor.preflight(),own_cohost_lane_held=True,
            original525_locks_or_limits_modified=False,original525_global_native_lock_acquired=False,
            qualified_longwall_guard=monitor.wall_ownership))
        basis(root,own);verify_runtime(manifest)
        specification=dict(kind='timelearner_native_test_gate',schema_version=8,runtime_manifest=str(ctx.out/'runtime.json'),source_root=str(SDK),
            expected_test_ids=[ID],maximum_wall_seconds=108000,asan_options='',cooperative_runtime_capture=True,
            process_limits=dict(memory_bytes=6*GIB,maximum_processes=16),worker_lock=POLICY['cohost_lane']['native_lock'],
            artifact_directories={},data_inputs=data)
        need(supported_specification(specification),'supported_exact_scientific_data_gate');save(ctx.out/'gate-specification.json',specification)
        ownership=load('P8_peer562_current_owner',OWN/'p8_private_claim_ownership.py')
        owner_observation=ownership.current_owner(ctx.job,Path(__file__),p['limits'])
        first=dict(kind='axone_P8_private_TrainCal_first_physical_claim',schema_version=2,physical_execution_sha256=PHYSICAL,
            case_id=CASE,attempt_id=ATTEMPT,execution_node=ctx.node,producer_root=own['root_commit'],producer_bin=own['bin_commit'],
            original_coordinator=owner_observation,original_gate_specification=ref(ctx.out/'gate-specification.json'),
            runtime_fingerprint=FP,capacity_admission=admission['central_capacity_admission'],data_inputs=data,
            exact_Git_configuration=POLICY['actual_configuration'],central561_admission=ref(root/'Reviews/p8-span200-cohost561-admission-01/cohost-admission.json'),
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

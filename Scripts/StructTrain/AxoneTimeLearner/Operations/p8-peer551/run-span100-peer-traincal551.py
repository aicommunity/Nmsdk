"""One first Train/Cal of the unchanged prespecified100ms P8 condition.

Original physical identity and central550 ticket are consumed only after peer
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
OWN=C/'p8-peer551-source-01'
spec=importlib.util.spec_from_file_location('P8_peer551_support',OWN/'p8_peer_control_support.py')
support=importlib.util.module_from_spec(spec);sys.modules[spec.name]=support;spec.loader.exec_module(support)
PeerControl,need,record,ref,read,save,load,natural=(getattr(support,n) for n in ('PeerControl','need','record','ref','read','save','load','natural'))
SDK=support.SDK;MIB,GIB=support.MIB,support.GIB
CASE='p8s_span100_r01_same_o7_uniform_managed_seq'
ATTEMPT='p8-traincal551-n14-span100-r01-seq-01'
PHYSICAL='870f37cde1839b812905fd3590a657d36edccb53cdb5d8e6a2a1d3efecf6725c'
CONFIG='Configs/SpikeSamples/StructTrain/AxoneTimeLearner/P8/actual-TrainCal-inputs-v1/'+CASE+'-551-n14.json'
FP='c1a0ad778f91b386f3f33a463221dd321473da9ab97d4fbd2b1fcc85edbf8d6c'
ID='AxoneP8ScientificTrainCal.ExecutesPublishedTrainingAndJointCalibration'
POLICY=dict(kind='axone_P8_peer551_first_span100_TrainCal',schema_version=1,node='RYZEN7-5825U',case_id=CASE,attempt_id=ATTEMPT,
    actual_configuration=dict(bytes=39902,sha256='d253cbcedc796750b388ea230c615110ed29791dad62c46b5936d1729f7ee19d'),
    configuration_workspace_path=CONFIG,physical_execution_sha256=PHYSICAL,runtime_fingerprint=FP,native_ID=ID,
    source550_root='c5f888511f89a7d236322bee07c1eebcc89f10df',native_limits=dict(memory_bytes=6*GIB,maximum_processes=16,maximum_wall_seconds=108000),
    first_claim_schema_version=2,current_owner_kernel_binding_required=True,
    closed_predecessor_owner=dict(pid=19784,creation_filetime='134414188900277007',job='Local\\AxoneWorker-f34baf29-6b8e-46fb-813b-69572e2d2bc8'),
    primary_limits=dict(maximum_primary_bytes=6*GIB,maximum_log_bytes=64*MIB,minimum_free_bytes=64*GIB,guard_poll_seconds=1.),
    minimum_available_memory_bytes=10*GIB,maximum_host_wait_seconds=7200,
    Native_allowed=True,only_declared_first_TrainCal_allowed=True,compiler_allowed=False,independent_Test_allowed=False,
    Train25_reexecution_allowed=False,automatic_native_retry_allowed=False,P7_results_required=False,full_P8_accepted=False,
    limits=dict(memory_bytes=8*GIB,maximum_processes=32,maximum_wall_seconds=118800))
ctx=PeerControl(551,Path(__file__),POLICY,source_files=6)


def progress(phase,**fields):
    value=dict(phase=phase,utc_unix=time.time(),**fields);raw=(json.dumps(value,sort_keys=True,allow_nan=False)+'\n').encode()
    need(len(raw)<=8192,'small_progress_line')
    with (ctx.out/'progress.jsonl').open('ab') as stream:stream.write(raw);stream.flush()


def closed_predecessor():
    """The long wait belongs to552, before this scientific owner is created."""
    directory=C/'p8-peer541-ryzen7-5825u-01';expected=POLICY['closed_predecessor_owner']
    owner=read(directory/'owner.json');identity=read(directory/'owned-job/owned-process.json')
    need(owner==read(directory/'owned-job/result.json') and owner['all_processes_closed'] is True and
        identity['pid']==expected['pid'] and identity['creation_filetime']==owner['process_times']['creation_filetime']==expected['creation_filetime'] and
        identity['job_name']==owner['job_name']==expected['job'] and
        int(owner['process_times']['exit_filetime'])>int(expected['creation_filetime']),'specific_predecessor541_already_closed_no_wait_inside551')
    case=read(directory/'result.json')
    need(case['finished'] is True and case['producer_root']=='b0a66e59586232e873ff528879006a0fbfc07d26' and
        case['physical_execution_sha256']=='88446329c280f6cb0e7c41889cef9b824184d49ebcf36f1be1851d7a524b1591',
        'original_predecessor541_outcome_preserved_even_if_negative')
    save(ctx.out/'closed-predecessor541.json',dict(complete=True,owner=ref(directory/'owner.json'),case=ref(directory/'result.json'),
        original_outcome_replayed=False,previous_scientific_success_required=False))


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
    save(ctx.out/'shared-access-refusal.json',dict(complete=False,candidates=failures));raise ValueError('P8_peer551_shared15E_unavailable')


def shared_path(root,original):
    path=Path(original);need(path.is_absolute() and path.is_relative_to(D),'declared15E_only');return root/path.relative_to(D)


def shared_ref(root,value):
    path=shared_path(root,value['path']);need(record(path)=={k:value[k] for k in ('bytes','sha256')},'exact_shared_reference');return path


def basis(root,own,*,claim_absent=True):
    prep=root/'Reviews/p8-span100-peer550-admission-01';proof=read(prep/'verification.json');owner=read(prep/'owner.json')
    need(record(prep/'verification.json')==dict(bytes=1507,sha256='563fbd6539f39601577d9ec45d79d10330156c92237e5a8468158f9f5a587e6b') and
        proof['complete'] is True and proof['first_physical_claim_consumed'] is False and natural(owner) and
        owner['process_times']['creation_filetime']=='134414259621585938' and owner['process_times']['exit_filetime']=='134414259891195937' and
        proof['producer_root']==POLICY['source550_root'],'actual_natural_closed550')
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
    guard=load('P8_peer551_longwall_guard',path);base=Path(sys.modules[guard.OutputBudgetGuard.__module__].__file__)
    need(base.resolve()==(SDK/'Scripts/StructTrain/AxoneTimeLearner/main_execution_budget.py').resolve() and
        record(base)=={k:proof['original_guard'][k] for k in ('bytes','sha256')} and
        base.read_bytes()==ctx.blob(SDK,support.SDK_ROOT,'Scripts/StructTrain/AxoneTimeLearner/main_execution_budget.py'),
        'unchanged_actual_base_guard_in_clean_peer_SDK')
    return guard.make_guard(ctx.out,POLICY,manifest)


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
            locks.enter_context(exclusive_dispatch(C/'main-peer-queue-node-n14.lock'))
            locks.enter_context(exclusive_dispatch(C/'local-evaluation-admission-worker.lock'))
        except OSError:locks.close();time.sleep(10);continue
        if (current['available_physical_bytes']<POLICY['minimum_available_memory_bytes'] or
            current['private_output_free_bytes']<70*GIB or shutil.disk_usage(root).free<72*GIB):
            locks.close();time.sleep(10);continue
        return locks,current


def worker():
    state=dict(kind='axone_windows_peer_p8_traincal_native_gate',schema_version=1,execution_node=ctx.node,
        execution_scope='P8_first_private_span100_TrainCal',case_id=CASE,attempt_id=ATTEMPT,expected_cases=1,selected_test_id=ID,
        complete=False,finished=False,native_launch_consumed=False,native_checks_passed=False,models_executed=False,
        training_requested=True,calibration_requested=True,independent_Test_executed=False,Train25_reexecuted=False,
        compiler_executed=False,scientific_reading_complete=False,full_P8_accepted=False,scientific_verdict=None)
    locks=monitor=None
    try:
        own,p=ctx.declaration();state.update(producer_root=own['root_commit'],producer_bin=own['bin_commit']);closed_predecessor()
        root=shared_root();admission,condition,case_path,receiver,claim=basis(root,own);manifest=deploy()
        from Scripts.StructTrain.TimeLearner.process_runner import verify_runtime
        from Scripts.StructTrain.TimeLearner.runtime import source_closure
        from Scripts.StructTrain.TimeLearner.native_gate import run_native_gate,supported_specification,audit_junit
        inputs=ctx.out/'inputs';inputs.mkdir(exist_ok=False);data=[]
        for name,source in (('P8_private_train_cal_case',case_path),('P8_receiver_reference',receiver)):
            target=inputs/('runtime-case.json' if name=='P8_private_train_cal_case' else 'receiver-reference.json')
            shutil.copyfile(source,target);need(record(source)==record(target),'exact_private_input_copy');data.append(dict(name=name,**ref(target)))
        monitor=guard_adapter(root,manifest);locks,current=host_slots(root)
        save(ctx.out/'resource-preflight.json',dict(resources=current,output=monitor.preflight(),own_peer_host_slots_held=True,
            central15_Native_lock_acquired=False,qualified_longwall_guard=monitor.wall_ownership))
        basis(root,own);verify_runtime(manifest)
        specification=dict(kind='timelearner_native_test_gate',schema_version=8,runtime_manifest=str(ctx.out/'runtime.json'),source_root=str(SDK),
            expected_test_ids=[ID],maximum_wall_seconds=108000,asan_options='',cooperative_runtime_capture=True,
            process_limits=dict(memory_bytes=6*GIB,maximum_processes=16),worker_lock=str(C/'p8-peer-model-native-worker.lock'),
            artifact_directories={},data_inputs=data)
        need(supported_specification(specification),'supported_exact_scientific_data_gate');save(ctx.out/'gate-specification.json',specification)
        ownership=load('P8_peer551_current_owner',OWN/'p8_private_claim_ownership.py')
        owner_observation=ownership.current_owner(ctx.job,Path(__file__),p['limits'])
        first=dict(kind='axone_P8_private_TrainCal_first_physical_claim',schema_version=2,physical_execution_sha256=PHYSICAL,
            case_id=CASE,attempt_id=ATTEMPT,execution_node=ctx.node,producer_root=own['root_commit'],producer_bin=own['bin_commit'],
            original_coordinator=owner_observation,original_gate_specification=ref(ctx.out/'gate-specification.json'),
            runtime_fingerprint=FP,capacity_admission=admission['central_capacity_admission'],data_inputs=data,
            exact_Git_configuration=POLICY['actual_configuration'],central550_admission=ref(root/'Reviews/p8-span100-peer550-admission-01/peer-admission.json'),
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


if __name__=='__main__':raise SystemExit(worker() if sys.argv[1:]==['--worker'] else ctx.run())
